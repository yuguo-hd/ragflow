# RAGFlow v0.27.3 从源码构建并安装

本文在 Linux x86_64 主机上构建本地镜像，用 Docker Compose 启动 **CPU 版 Python 服务**，最后上传文档并验证问答。默认使用 Elasticsearch、MySQL、MinIO 和 Valkey。只想运行官方镜像可直接看[快速开始](ragflow.quickstart.md)。

首次安装按第 1～9 步执行。每一步成功后再继续。已有 v0.27.3 源码的读者可跳过克隆。若构建时已报 `tokenizer asset ... is missing`，从第 3 步的第二条命令继续。

## 1. 检查主机环境

按 [v0.27.3 的环境要求](https://github.com/infiniflow/ragflow/blob/v0.27.3/README.md#-get-started)，准备至少 4 核 CPU、16 GB 内存、50 GB 磁盘，安装 Docker Engine 24.0.0+ 和 Docker Compose 2.26.1+。源码构建还要为下载资源、镜像和构建缓存预留空间。以下命令使用 Bash、Git、uv、Docker Buildx 和 curl。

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

在存放项目的目录执行以下命令。主 Dockerfile 会挂载 `.git` 并运行 `git describe`，请保留 Git 元数据。

```bash
git clone --branch v0.27.3 --depth 1 https://github.com/infiniflow/ragflow.git ragflow-v0.27.3
cd ragflow-v0.27.3
```

如果已有源码，直接进入对应的仓库根目录。执行以下命令，确认输出为 `v0.27.3`。**第 3～6 步都在这个目录执行。**

```bash
git describe --tags --exact-match HEAD
```

## 3. 下载基础资源和分词器

先下载浏览器、Tika、NLTK 数据及 DeepDoc 等资源。脚本会把文件放在 `ragflow_deps/` 下。

```bash
uv run ragflow_deps/download_deps.py
```

再补齐分词器文件。v0.27.3 的 [基础下载脚本](../ragflow_deps/download_deps.py) 只下载两个 InfiniFlow 模型仓库，而 [主 Dockerfile](../Dockerfile) 在构建 Python 镜像时还会检查四个分词器文件。下面只调用 [Go 依赖脚本](../ragflow_deps/download_go_deps.py) 中的下载函数，无需安装 Go。

```bash
uv run --no-project --with requests --with huggingface-hub python -c \
  'from ragflow_deps.download_go_deps import download_tokenizer_assets; download_tokenizer_assets()'
```

如果无法直连 Hugging Face，可在对应命令的 `uv run` 前加 `HF_ENDPOINT=https://hf-mirror.com`。基础下载脚本还可在文件名后加 `--china-mirrors` 切换部分下载源。

## 4. 检查下载结果

NLTK 下载失败时，脚本仍可能返回成功。先检查四个分词器文件和四个 NLTK 数据包，避免等到构建或运行时才发现缺失。

```bash
(
  cd ragflow_deps || exit 1
  missing=0
  for file in \
    huggingface.co/BAAI/bge-m3/sentencepiece.bpe.model \
    huggingface.co/BAAI/bge-large-en-v1.5/vocab.txt \
    huggingface.co/Qwen/Qwen3-Embedding-0.6B/tokenizer.json \
    huggingface.co/intfloat/e5-mistral-7b-instruct/tokenizer.json \
    nltk_data/corpora/{wordnet,omw-1.4}.zip \
    nltk_data/tokenizers/{punkt,punkt_tab}.zip
  do
    if [ ! -s "$file" ]; then
      echo "缺失或为空：$file"
      missing=1
    fi
  done
  [ "$missing" -eq 0 ] || exit 1
  echo "8 个文件均已就绪"
)
```

看到“8 个文件均已就绪”后继续。分词器缺失时重试第 3 步的第二条命令。NLTK 缺失时按文末的 [NLTK 补下载步骤](#依赖镜像找不到-nltk_data) 处理，再重新检查。

## 5. 构建依赖镜像

[依赖 Dockerfile](../ragflow_deps/Dockerfile) 会复制第 3 步下载的文件。命令末尾的 `ragflow_deps` 是构建上下文，因此 `COPY nltk_data /nltk_data` 读取的是源码中的 `ragflow_deps/nltk_data/`。该目录也可用于[本地 Python 后端](ragflow.dev.md#准备-python-环境和运行资源)。

```bash
docker build --platform linux/amd64 \
  -f ragflow_deps/Dockerfile -t infiniflow/ragflow_deps:v0_27_3 ragflow_deps
docker image inspect infiniflow/ragflow_deps:v0_27_3 --format '{{.Id}}'
```

第二条命令应输出以 `sha256:` 开头的镜像 ID。后续只要补过资源，就要重新执行本步，将新文件打入镜像。

## 6. 构建应用镜像

这次构建目录是仓库根目录 `.`。`--build-context` 将 Dockerfile 中的 `infiniflow/ragflow_deps:latest` 指向第 5 步的本地镜像。日志中应出现 `infiniflow/ragflow_deps:v0_27_3`。

```bash
docker build --platform linux/amd64 \
  --build-context "infiniflow/ragflow_deps:latest=docker-image://infiniflow/ragflow_deps:v0_27_3" \
  -f Dockerfile -t ragflow:v0_27_3 .
docker image inspect ragflow:v0_27_3 --format '{{.Os}}/{{.Architecture}} {{.Id}}'
```

确认输出以 `linux/amd64` 开头。构建过程已经执行 `npm run build`，并把网页放入镜像的 `/ragflow/web/dist`，宿主机无需再编译前端。

## 7. 配置 Compose 使用本地镜像

进入部署目录。**从这里开始，所有 Compose 命令都在 `docker/` 下执行。**

```bash
cd docker
```

用编辑器修改当前目录的 [`.env`](../docker/.env)，保留文件里的其他配置。首次启动前完成以下设置。

| 配置项 | 操作 |
| --- | --- |
| `RAGFLOW_IMAGE` | 将整行改为 `RAGFLOW_IMAGE=ragflow:v0_27_3`，与第 6 步一致 |
| `ADMIN_DEFAULT_PASSWORD` | 将示例密码换成自己的管理员密码，保存好供首次登录使用 |
| `DEVICE`、`API_PROXY_SCHEME` | 保持默认的 `cpu` 和 `python` |
| `DOC_ENGINE`、`DB_TYPE` | 保持默认的 `elasticsearch` 和 `mysql` |
| `SVR_WEB_HTTP_PORT` | 默认 `80`。若已占用，可改为 `8080`，后续访问地址也要加 `:8080` |

检查[各服务占用的端口](ragflow.deps.md)，尤其是已有 MySQL 或 Redis 的主机。首次部署还应修改各依赖服务的示例密码，限制管理端口和数据库端口的访问范围。

```bash
docker compose config --quiet
docker compose config --services
docker compose config --images ragflow-cpu
```

服务列表应包含 `es01`、`mysql`、`minio`、`redis` 和 `ragflow-cpu`。镜像列表应包含 `ragflow:v0_27_3`。若仍显示发行镜像，检查当前目录和 `.env`，并用 `printenv RAGFLOW_IMAGE` 查看是否有已导出的同名变量覆盖配置。确认不需要该变量后，执行 `unset RAGFLOW_IMAGE` 再检查。

## 8. 启动并检查服务

```bash
docker compose up -d
docker compose ps
docker compose images ragflow-cpu
curl -sS -i http://localhost/api/v1/system/healthz
```

首次启动需要拉取依赖服务镜像并初始化数据库。确认应用容器使用 `ragflow:v0_27_3`。健康接口应返回 **HTTP 200**，响应里的 `status`、`db`、`redis`、`doc_engine` 和 `storage` 均为 `ok`。

如果暂时无法连接或收到 502，查看启动日志，等待初始化完成后重试。若返回 500，按响应中的 `nok` 定位服务。

```bash
docker compose ps -a
docker compose logs --tail=100 ragflow-cpu
docker compose logs --tail=50 mysql redis es01 minio
```

## 9. 登录并验证首次问答

1. 打开 [管理页面](http://localhost/admin)，使用默认邮箱 `admin@ragflow.io` 和第 7 步设置的密码登录。远程部署时将 `localhost` 换成服务器地址。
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
  for package in corpora/wordnet corpora/omw-1.4 tokenizers/punkt tokenizers/punkt_tab; do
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
| `tokenizer asset ... is missing` | 构建遇到第一个缺失文件就会退出。回到第 4 步检查全部文件，补齐后依次重做第 5、6 步。 |
| `"/chromedriver-linux64-121-0-6167-85": not found` | 确认第 3 步已下载该文件，核对第 6 步日志中的依赖镜像标签和 builder，再从第 5 步重建。 |

宿主机补齐文件后，只重试第 6 步仍会挂载旧镜像。通常可以保留 Docker 构建缓存。

## 后续维护

### 更新已有部署

先备份数据和配置，沿用原 Compose 项目名、数据卷及 `-p`、`-f`、`--env-file` 等参数。应用容器会挂载宿主机的 `entrypoint.sh` 和 `service_conf.yaml.template`，更新版本时要合并这两个文件的本地修改。

依赖服务已正常运行时，重新构建本地应用镜像，在原部署的 `docker/.env` 中确认镜像名，然后在该目录执行以下命令。若使用官方发行镜像，先把镜像名改成对应发行标签，再执行 `docker compose pull ragflow-cpu`。

```bash
docker compose config --images ragflow-cpu
docker compose up -d --no-deps ragflow-cpu
docker compose images ragflow-cpu
```

重复第 8、9 步的检查。已有管理员的密码通过账号管理修改。若仍看到旧网页，在浏览器开发者工具中禁用缓存并刷新，对比页面请求的 JS 文件名与容器内 `/ragflow/web/dist/index.html` 的引用，再检查自定义挂载、反向代理和 CDN 缓存。

### 其他版本与运行模式

构建 v0.26.4 或 v0.27.2 时，使用各自的源码、下载脚本和独立的镜像标签。这两个版本的主 Dockerfile 没有第 3 步的四项分词器检查。

v0.27.3 的 Python 发行源码缺少 `Dockerfile_go` 所需的 `cmd/` 目录。本文构建的镜像用于 Python 部署。若要启用 Go 或 hybrid，先确认镜像包含对应的 Go 二进制，并核对 [启动脚本](../docker/entrypoint.sh) 和 [Go Compose 配置](../docker/docker-compose-go.yml)。
