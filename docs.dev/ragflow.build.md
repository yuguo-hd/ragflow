# RAGFlow v0.26.4 从源码构建并安装

本文以当前 `v0_26_4` 分支为准，在 Linux x86_64 主机上构建本地镜像，用 Docker Compose 启动 **CPU 版 Python 服务**，最后上传文档并验证问答。默认使用 Elasticsearch、MySQL、Silo 和 Valkey，四个依赖服务的镜像版本与 `v0_27_3` 一致。只想运行官方镜像可直接看[快速开始](ragflow.quickstart.md)。

首次安装按第 1～9 步执行。每一步成功后再继续。已有当前分支源码的读者直接进入仓库根目录。

## 1. 检查主机环境

按 [v0.26.4 的环境要求](../README.md)，准备至少 4 核 CPU、16 GB 内存、50 GB 磁盘，安装 Docker Engine 24.0.0+ 和 Docker Compose 2.26.1+。源码构建还要为下载资源、镜像和构建缓存预留空间。以下命令使用 Bash、Git、uv、Docker Buildx 和 curl。

```bash
uname -m
nproc
free -h
df -h .
git --version
uv --version
curl --version
docker version
docker compose version
docker buildx ls
sysctl vm.max_map_count
```

确认架构为 `x86_64`，Docker 能连接服务端，默认 builder 使用 `docker` 驱动并支持 `linux/amd64`。后面两次构建要使用同一个能读取本地镜像的 builder。

如果 Docker 主机上的 `vm.max_map_count` 小于 `262144`，执行以下命令满足 Elasticsearch 的要求。已有更高值时保持原值。

```bash
sudo sysctl -w vm.max_map_count=262144
```

该设置重启后失效。需要持久化时，在主机的 `/etc/sysctl.conf` 中设置 `vm.max_map_count=262144`，重启后复查。

## 2. 获取并核对源码

进入当前分支的仓库根目录。主 Dockerfile 会复制 `.git` 并运行 `git describe`，请保留 Git 元数据。**第 3～6 步都在这个目录执行。**

```bash
git branch --show-current
git describe --tags --match="v*" --first-parent --always
```

当前分支应为 `v0_26_4`，版本描述可包含 `v0.26.4` 及后续提交信息。

## 3. 下载基础资源和分词器

运行[基础下载脚本](../ragflow_deps/download_deps.py)，下载浏览器、Tika、uv、Stagehand、NLTK、`cl100k_base.tiktoken` 和 DeepDoc 等资源。脚本会把文件放在 `ragflow_deps/` 下。

```bash
uv run ragflow_deps/download_deps.py
```

如果无法直连 Hugging Face，可在对应命令的 `uv run` 前加 `HF_ENDPOINT=https://hf-mirror.com`。基础下载脚本还可在文件名后加 `--china-mirrors` 切换部分下载源。

## 4. 检查下载结果

NLTK 下载失败时，脚本仍可能返回成功。按照[依赖 Dockerfile](../ragflow_deps/Dockerfile) 和[主 Dockerfile](../Dockerfile) 检查关键资源；当前 Python 镜像使用 `cl100k_base.tiktoken` 及两个 InfiniFlow 模型目录。

```bash
(
  cd ragflow_deps || exit 1
  missing=0
  for file in \
    chromedriver-linux64-121-0-6167-85 \
    chrome-linux64-121-0-6167-85 \
    cl100k_base.tiktoken \
    libssl1.1_1.1.1f-1ubuntu2_{amd64,arm64}.deb \
    tika-server-standard-3.3.0.jar{,.md5} \
    uv-{x86_64,aarch64}-unknown-linux-gnu.tar.gz \
    stagehand-server-v3-linux-{x64,arm64} \
    nltk_data/corpora/wordnet.zip \
    nltk_data/tokenizers/{punkt,punkt_tab}.zip
  do
    if [ ! -s "$file" ]; then
      echo "缺失或为空：$file"
      missing=1
    fi
  done
  for dir in huggingface.co/InfiniFlow/{deepdoc,text_concat_xgb_v1.0}; do
    if [ ! -d "$dir" ] || [ -z "$(find "$dir" -type f -size +0c -print -quit)" ]; then
      echo "缺失或为空：$dir"
      missing=1
    fi
  done
  [ "$missing" -eq 0 ] || exit 1
  echo "构建资源检查通过"
)
```

看到“构建资源检查通过”后继续。资源缺失时重试第 3 步。NLTK 缺失时按文末的 [NLTK 补下载步骤](#依赖镜像找不到-nltk_data) 处理，再重新检查。

## 5. 构建依赖镜像

[依赖 Dockerfile](../ragflow_deps/Dockerfile) 会复制第 3 步下载的文件。注意命令末尾的构建目录是 `ragflow_deps`。

```bash
docker build --platform linux/amd64 \
  -f ragflow_deps/Dockerfile -t infiniflow/ragflow_deps:v0_26_4 ragflow_deps
docker image inspect infiniflow/ragflow_deps:v0_26_4 --format '{{.Id}}'
```

第二条命令应输出以 `sha256:` 开头的镜像 ID。后续只要补过资源，就要重新执行本步，将新文件打入镜像。

## 6. 构建应用镜像

这次构建目录是仓库根目录 `.`。`--build-context` 将 Dockerfile 中的 `infiniflow/ragflow_deps:latest` 指向第 5 步的本地镜像。日志中应出现 `infiniflow/ragflow_deps:v0_26_4`。

```bash
docker build --platform linux/amd64 \
  --build-context "infiniflow/ragflow_deps:latest=docker-image://infiniflow/ragflow_deps:v0_26_4" \
  -f Dockerfile -t ragflow:v0_26_4 .
docker image inspect ragflow:v0_26_4 --format '{{.Os}}/{{.Architecture}} {{.Id}}'
```

确认输出以 `linux/amd64` 开头。构建过程已经执行 `npm run build`，并把网页放入镜像的 `/ragflow/web/dist`，宿主机无需再编译前端。

## 7. 配置 Compose 使用本地镜像

进入部署目录。**从这里开始，所有 Compose 命令都在 `docker/` 下执行。** 本文以 `-p ragflow-dev-0264` 为例，使用该项目自己的容器和数据卷。

```bash
cd docker
```

用编辑器修改当前目录的 [`.env`](../docker/.env)，保留文件里的其他配置。首次启动前完成以下设置。

| 配置项 | 操作 |
| --- | --- |
| `RAGFLOW_IMAGE` | 将整行改为 `RAGFLOW_IMAGE=ragflow:v0_26_4`，与第 6 步一致 |
| `DEVICE`、`API_PROXY_SCHEME` | 保持默认的 `cpu` 和 `python` |
| `DOC_ENGINE` | 保持默认的 `elasticsearch`，业务元数据库默认使用 MySQL |
| `SVR_WEB_HTTP_PORT` | 默认 `80`。若已占用，可改为 `8080`，后续访问地址也要加 `:8080` |

检查[各服务占用的端口](ragflow.deps.md)，尤其是已有 MySQL 或 Redis 的主机。首次部署还应修改各依赖服务的示例密码，限制管理端口和数据库端口的访问范围。

```bash
docker compose -p ragflow-dev-0264 config --quiet
docker compose -p ragflow-dev-0264 config --services
docker compose -p ragflow-dev-0264 config --images ragflow-cpu
```

服务列表应包含 `es01`、`mysql`、`minio`、`redis` 和 `ragflow-cpu`。镜像列表应包含 `ragflow:v0_26_4`。若仍显示发行镜像，检查当前目录和 `.env`，并用 `printenv RAGFLOW_IMAGE` 查看是否有已导出的同名变量覆盖配置。确认不需要该变量后，执行 `unset RAGFLOW_IMAGE` 再检查。

## 8. 启动并检查服务

```bash
docker compose -p ragflow-dev-0264 up -d
docker compose -p ragflow-dev-0264 ps
docker compose -p ragflow-dev-0264 images ragflow-cpu
curl -sS -i http://localhost/api/v1/system/healthz
```

首次启动需要拉取依赖服务镜像并初始化数据库。使用不同 Compose 项目名为各分支保留独立数据卷，启动前停止占用相同端口的另一项目。确认应用容器使用 `ragflow:v0_26_4`。健康接口应返回 **HTTP 200**，响应里的 `status`、`db`、`redis`、`doc_engine` 和 `storage` 均为 `ok`。

如果暂时无法连接或收到 502，查看启动日志，等待初始化完成后重试。若返回 500，按响应中的 `nok` 定位服务。

```bash
docker compose -p ragflow-dev-0264 ps -a
docker compose -p ragflow-dev-0264 logs --tail=100 ragflow-cpu
docker compose -p ragflow-dev-0264 logs --tail=50 mysql redis es01 minio
```

## 9. 登录并验证首次问答

1. 打开 [管理页面](http://localhost/admin)，使用默认邮箱 `admin@ragflow.io` 和初始密码 `admin` 登录，然后修改密码。远程部署时将 `localhost` 换成服务器地址。
2. 创建普通用户，或在[业务页面](http://localhost/)注册。使用普通用户登录。
3. 按[模型设置](ragflow.model-setting.md)配置并测试聊天模型和 Embedding 模型，设置默认模型。
4. 创建知识库，上传一份内容已知的文档，等待解析完成。创建聊天助手并绑定该知识库。
5. 提一个能从文档中找到答案的问题，核对回答和引用片段。健康检查验证基础服务，这一步验证模型、解析和检索能一起工作。

## 故障排查

### 依赖镜像找不到 `nltk_data`

如果第 3 步出现 `[pathsec.urlopen]: SSRF attempt to restricted IP`，或第 5 步在 `COPY nltk_data /nltk_data` 失败，回到**源码根目录**，使用 curl 和 unzip 从 [NLTK 官方仓库](https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/index.xml) 补齐数据。

```bash
(
  set -e
  nltk_dir=ragflow_deps/nltk_data
  nltk_url=https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages
  for package in corpora/wordnet tokenizers/punkt tokenizers/punkt_tab; do
    mkdir -p "$nltk_dir/${package%/*}"
    curl -fL --retry 3 "$nltk_url/$package.zip" -o "$nltk_dir/$package.zip"
    unzip -oq "$nltk_dir/$package.zip" -d "$nltk_dir/${package%/*}"
  done
)
```

完成后从第 4 步继续。如果下载器提示目录可被其他用户写入，先将源码和资源放到只有当前用户可写的目录。

### 应用镜像提示资源缺失

| 第 6 步报错 | 处理方法 |
| --- | --- |
| `cl100k_base.tiktoken` 或模型目录缺失 | 回到第 4 步检查资源，补齐后依次重做第 5、6 步。 |
| `"/chromedriver-linux64-121-0-6167-85": not found` | 确认第 3 步已下载该文件，核对第 6 步日志中的依赖镜像标签和 builder，再从第 5 步重建。 |

宿主机补齐文件后，只重试第 6 步仍会挂载旧镜像。通常可以保留 Docker 构建缓存。

## 后续维护

### 更新已有部署

同版本更新前先备份数据和配置，沿用原 Compose 项目名、数据卷及 `-p`、`-f`、`--env-file` 等参数。跨分支调试时使用对应分支的 Compose 项目名，例如 `ragflow-dev-0264`、`ragflow-dev-0273`，详见[分支切换与数据卷](ragflow.dev.md#分支切换与数据卷)。应用容器的源码版本和镜像要对应各自分支。应用容器会挂载宿主机的 `entrypoint.sh` 和 `service_conf.yaml.template`，更新版本时要合并这两个文件的本地修改。

依赖服务已正常运行时，可先执行 `docker compose -p ragflow-dev-0264 stop ragflow-cpu` 停止旧分支应用，再重新构建本地应用镜像，在原部署的 `docker/.env` 中确认镜像名，然后在该目录执行以下命令。若使用官方发行镜像，先把镜像名改成对应发行标签，再执行 `docker compose -p ragflow-dev-0264 pull ragflow-cpu`。

```bash
docker compose -p ragflow-dev-0264 config --images ragflow-cpu
docker compose -p ragflow-dev-0264 up -d --no-deps ragflow-cpu
docker compose -p ragflow-dev-0264 images ragflow-cpu
```

重复第 8、9 步的检查。已有管理员的密码通过账号管理修改。若仍看到旧网页，在浏览器开发者工具中禁用缓存并刷新，对比页面请求的 JS 文件名与容器内 `/ragflow/web/dist/index.html` 的引用，再检查自定义挂载、反向代理和 CDN 缓存。

### Go 与 hybrid 运行模式

当前分支包含 Go 模块和 `build.sh`。本文构建的镜像及默认 Compose 使用 Python 路径。Go 和 hybrid 模式需准备对应的 Go 二进制，并按 [Go 开发说明](../internal/development.md)、[构建脚本](../build.sh) 和 [容器入口](../docker/entrypoint.sh) 核对启动方式。NATS 在基础 Compose 的 `ragflow-go` profile 中定义。
