# RAGFlow v0.27.3 本地源码调试

本文用 Docker Compose 运行四个依赖服务，在宿主机运行 Python API、入库 Worker 和 Vite 前端。除特别说明外，所有命令都从 RAGFlow `v0.27.3` 源码根目录执行。

## 检查环境

准备 Bash 4+、Docker Compose（支持 `up --wait`）、curl 和 uv。[Python 项目](../pyproject.toml) 要求 Python 3.13，可由 uv 安装。前端建议使用 Node.js 22.12 以上的 22.x 版本和 npm。Linux 上按 [仓库说明](../README.md) 检查 Elasticsearch 所需的 `vm.max_map_count`，至少为 `262144`。

```bash
git describe --tags --exact-match HEAD
docker compose version
uv --version
sysctl vm.max_map_count
```

## 配置依赖服务

[Compose 配置](../docker/docker-compose-base.yml) 中，`minio` 使用 `pgsty/silo` 镜像提供 S3 接口，`redis` 使用 Valkey 8 处理 Python 缓存和任务队列。本文只启动 Python 所需的服务，省略 Go 部署使用的 `kvrocks`。

核对 [docker/.env](../docker/.env) 中的默认值。保留 `DOC_ENGINE=elasticsearch`、`DB_TYPE=mysql`、`METADATA_DB_PROFILE=mysql` 和 `API_PROXY_SCHEME=python`。下列凭据只用于本机调试。

```dotenv
ELASTIC_PASSWORD=infini_rag_flow
MYSQL_PASSWORD=infini_rag_flow
MINIO_USER=rag_flow
MINIO_PASSWORD=infini_rag_flow
REDIS_PASSWORD=infini_rag_flow
```

| 服务 | Compose 服务名 | 宿主机连接地址 | 用户名 | 密码变量 | 宿主机配置段 |
| --- | --- | --- | --- | --- | --- |
| Elasticsearch | `es01` | `http://127.0.0.1:1200` | `elastic` | `ELASTIC_PASSWORD` | `es` |
| MySQL | `mysql` | `127.0.0.1:3306`，库名 `rag_flow` | `root` | `MYSQL_PASSWORD` | `mysql` |
| Silo（S3 对象存储） | `minio` | `127.0.0.1:9000`，管理台 `http://127.0.0.1:9001` | 由 `MINIO_USER` 设置，默认 `rag_flow` | `MINIO_PASSWORD` | `minio` |
| Valkey | `redis` | `127.0.0.1:6379`，DB `1` | 使用默认用户，`redis.username` 留空 | `REDIS_PASSWORD` | `redis` |

宿主机 Python 进程使用 [conf/service_conf.yaml](../conf/service_conf.yaml)，默认通过 `localhost` 连接上述端口。改动账号、密码或宿主机端口时，同步修改对应配置段。MySQL 对外端口由 `EXPOSE_MYSQL_PORT` 控制。[init.sql](../docker/init.sql) 会创建 `rag_flow` 库。

**启动前确认数据库地址。** [Python 配置加载器](../common/config_utils.py) 用 `conf/local.service_conf.yaml` 的同名段整体覆盖基础配置，而[迁移脚本](../tools/scripts/run_migrations.sh)默认只读 `conf/service_conf.yaml`。使用下文启动脚本时，把 MySQL 连接写在基础配置中，避免本地覆盖指向另一个库。复用已有数据库前先备份，并核对实际密码。

## 启动四个服务

命令使用独立的 Compose 项目名 `ragflow0273-dev`，为四个依赖服务创建独立的数据卷，端口仅绑定到本机回环地址。项目名不能隔离宿主机端口。如有冲突，修改下方相应端口和宿主机配置。

```bash
ES_PORT=127.0.0.1:1200 \
EXPOSE_MYSQL_PORT=127.0.0.1:3306 \
MINIO_PORT=127.0.0.1:9000 \
MINIO_CONSOLE_PORT=127.0.0.1:9001 \
REDIS_PORT=127.0.0.1:6379 \
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow0273-dev \
  up -d --wait es01 mysql minio redis
```

## 验证启动和登录

```bash
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow0273-dev ps

# 输入 ELASTIC_PASSWORD，成功时返回集群信息
curl -fsS -u elastic http://127.0.0.1:1200/

# 输入 MYSQL_PASSWORD，成功时返回 rag_flow
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow0273-dev exec mysql \
  mysql -h 127.0.0.1 -u root -p -D rag_flow -e 'SELECT DATABASE();'

# 输入 REDIS_PASSWORD，成功时返回 PONG
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow0273-dev exec redis redis-cli --askpass -n 1 ping
```

用 `MINIO_USER` 和 `MINIO_PASSWORD` 登录 [对象存储控制台](http://127.0.0.1:9001)。Python 使用 `9000` 端口访问 S3 API。

## 准备 Python 环境和运行资源

[后端启动脚本](../docker/launch_backend_service.sh) 通过 `pkg-config` 查找 jemalloc，并为 Worker 预加载它。即使只启动 API，脚本也会执行这项检查。Ubuntu 上可用 `sudo apt-get install pkg-config libjemalloc-dev` 安装。先确认下方第一条命令输出库目录，否则启动脚本会在读取 `docker/.env` 后退出。

```bash
pkg-config --variable=libdir jemalloc
uv sync --python 3.13 --frozen
mkdir -p ragflow_deps/nltk_data

curl -fL --retry 3 \
  https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken \
  -o ragflow_deps/cl100k_base.tiktoken

export NLTK_DATA="$PWD/ragflow_deps/nltk_data"
uv run --no-sync python -m nltk.downloader -d "$NLTK_DATA" \
  omw-1.4 wordnet punkt punkt_tab
```

- [分词模块](../common/token_utils.py) 在导入时检查项目根目录的缓存，缺失时复制预下载的文件。首次使用时才构建 `cl100k_base` 编码器。
- 四个 NLTK 数据包与[资源下载脚本](../ragflow_deps/download_deps.py)一致。下载失败时可按[构建文档](ragflow.build.md#依赖镜像找不到-nltk_data)手动补齐。
- 调试 PDF、OCR、版面分析或表格识别时，[PDF 解析器](../deepdoc/parser/pdf_parser.py)和 [OCR 模块](../deepdoc/vision/ocr.py)会从 `rag/res/deepdoc/` 加载模型，缺少时尝试从 Hugging Face 下载。若已运行过 `ragflow_deps/download_deps.py`，可将 `ragflow_deps/huggingface.co/InfiniFlow/` 下 `deepdoc/` 和 `text_concat_xgb_v1.0/` 两个目录的内容合并到 `rag/res/deepdoc/`。

## 启动后端

### 终端 1 启动 API

```bash
uv run --no-sync bash docker/launch_backend_service.sh ragflow
```

启动脚本读取 `docker/.env`，设置 `PYTHONPATH` 和 `NLTK_DATA`，清空 HTTP 和 HTTPS 代理变量。它先初始化数据库表，再执行[模型供应商表迁移](../tools/scripts/run_migrations.sh)，最后启动 [Python API](../api/ragflow_server.py)。首次启动或升级时，直接运行 `api/ragflow_server.py` 会跳过这段独立迁移。

API 默认监听 `0.0.0.0:9380`。只允许本机访问时，将 `conf/service_conf.yaml` 中的 `ragflow.host` 改为 `127.0.0.1`。在另一终端检查[系统接口](../api/apps/restful_apis/system_api.py)。

```bash
curl -fsS http://127.0.0.1:9380/api/v1/system/ping
curl -i http://127.0.0.1:9380/api/v1/system/healthz
```

`ping` 返回 `pong` 表示 API 能响应。`healthz` 返回 HTTP 200 且 `status`、`db`、`redis`、`doc_engine`、`storage` 均为 `ok`，表示四个依赖均可用。若返回 HTTP 500，按 `nok` 字段检查对应服务和连接配置。该[健康检查](../api/utils/health_utils.py)不检查 Worker。

### 终端 2 按需启动 Worker

调试上传后的解析、切片或向量化时，等 API 就绪后启动 [Worker](../rag/svr/task_executor.py)。只调接口或查询已有知识库时可跳过。

```bash
uv run --no-sync bash docker/launch_backend_service.sh task_executor
```

默认启动一个 Worker。希望在同一终端启动 API 和 Worker 时，省略启动脚本的服务名即可，无需再单独启动这两个进程。修改 Python 代码后，用 `Ctrl+C` 停止对应进程并重新运行。

## 启动前端并接入后端

保持 API 运行，在新终端进入 [web](../web/package.json) 目录。

### 开发模式

```bash
cd web
npm install
API_PROXY_SCHEME=python npm run dev -- --host 127.0.0.1 --port 9222 --strictPort
```

浏览器打开 `http://127.0.0.1:9222`。Vite 的 `python` 代理已将 `/api` 和 `/v1` 转发到 `127.0.0.1:9380`。管理接口 `/api/v1/admin` 转发到 `127.0.0.1:9381`，调试管理页时可从源码根目录运行 `uv run --no-sync bash docker/launch_backend_service.sh admin`。[Vite 代理配置](../web/vite.config.ts)

在另一个终端验证代理。返回 `pong` 表示请求已通过 Vite 到达 Python API。

```bash
curl -fsS http://127.0.0.1:9222/api/v1/system/ping
```

### 构建并预览

安装依赖后，在 `web/` 目录执行以下命令。产物位于 `web/dist/`。[镜像构建命令](../Dockerfile)

```bash
API_PROXY_SCHEME=python NODE_OPTIONS=--max-old-space-size=8192 \
  VITE_BUILD_SOURCEMAP=false VITE_MINIFY=esbuild npm run build

API_PROXY_SCHEME=python npm run preview -- \
  --host 127.0.0.1 --port 4173 --strictPort
```

浏览器打开 `http://127.0.0.1:4173` 预览。预览服务器沿用开发模式的 API 代理规则，保持 Python API 运行即可联调。用 `curl -fsS http://127.0.0.1:4173/api/v1/system/ping` 验证代理。

## 停止调试

在前端和后端终端分别按 `Ctrl+C`，再从源码根目录停止依赖服务。以下命令保留数据卷，下次使用同一项目名启动即可复用。

```bash
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow0273-dev down
```
