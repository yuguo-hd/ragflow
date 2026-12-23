# RAGFlow v0.26.4 本地源码调试

本文以 RAGFlow `v0_26_4` 分支的源码为基础，用 Docker Compose 运行四个依赖服务，在宿主机运行 Python API Server、Task Executor（Worker）和 Vite 前端。除特别说明外，所有命令都从 RAGFlow 源码根目录执行。

## 检查环境

准备 Bash 4+、Docker Compose（支持 `up --wait`）、curl 和 uv。[Python 项目](../pyproject.toml) 要求 Python 3.13，可由 uv 安装。前端建议使用 Node.js 22.12 以上的 22.x 版本和 npm。Linux 上按 [仓库说明](../README.md) 检查 Elasticsearch 所需的 `vm.max_map_count`，至少为 `262144`。

```bash
git describe --tags --always
git branch --show-current
docker compose version
uv --version
sysctl vm.max_map_count
```

## 配置依赖服务

[Compose 配置](../docker/docker-compose-base.yml) 使用 Elasticsearch 8.11.3、MySQL 8.0.40、Silo（`pgsty/silo:RELEASE.2026-08-06T00-00-00Z`）和 Valkey 8，与 `v0_27_3` 的四个后台镜像一致。Silo 提供 MinIO 兼容的 S3 接口，Compose 服务名仍为 `minio`。Go 部署使用的 NATS 服务属于 `ragflow-go` profile。本地 Python API 和 Worker 通过 Redis 调度任务。

核对 [docker/.env](../docker/.env) 中的默认值，使用 `DOC_ENGINE=elasticsearch` 和 `API_PROXY_SCHEME=python`。[Python 配置](../common/settings.py) 中的 `DB_TYPE` 默认为 `mysql`，`STORAGE_IMPL` 默认为 `MINIO`。下列凭据只用于本机调试。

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

**启动前确认数据库地址。** [Python 配置加载器](../common/config_utils.py) 用 `conf/local.service_conf.yaml` 的同名段整体覆盖基础配置，而启动脚本调用 [mysql_migration.py](../tools/scripts/mysql_migration.py) 时通过 `--config conf/service_conf.yaml` 指定基础配置。使用下文启动脚本时，把 MySQL 连接写在基础配置中，避免本地覆盖指向另一个库。启动 API 前确认 MySQL 库名为 `rag_flow`。

## 分支切换与数据卷

四个依赖服务在两个分支使用相同的镜像版本和默认连接参数。通过 Compose 项目名（`-p`）管理独立的容器、网络和数据卷，例如 `v0_26_4` 使用 `ragflow-dev-0264`，`v0_27_3` 使用 `ragflow-dev-0273`。两个项目均使用 `rag_flow` 数据库、Redis DB 1、默认对象存储桶配置和默认 Elasticsearch 索引命名规则。

切换分支前停止当前 API、Worker、前端和依赖服务，用目标分支对应的项目名启动依赖服务。若已有其他项目保存目标分支的开发数据，可以继续使用该项目名。两个项目的默认宿主机端口相同，因此同一时间启动其中一套即可。Compose 的 `down`（省略 `-v`）会保留数据卷，下次启动同一项目可以复用。

## 启动四个依赖服务

本文使用 Compose 项目名 `ragflow-dev-0264`，四个依赖服务会使用各自的项目数据卷。下方端口绑定到 `0.0.0.0`，允许从其他网络接口访问。仅进行本机调试时，可将绑定地址改为 `127.0.0.1`。项目名不能隔离宿主机端口。如有冲突，先停止占用同一端口的其他项目，或修改端口和宿主机配置。

```bash
ES_PORT=0.0.0.0:1200 \
EXPOSE_MYSQL_PORT=0.0.0.0:3306 \
MINIO_PORT=0.0.0.0:9000 \
MINIO_CONSOLE_PORT=0.0.0.0:9001 \
REDIS_PORT=0.0.0.0:6379 \
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow-dev-0264 \
  up -d --wait es01 mysql minio redis
```

## 验证启动和登录

```bash
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow-dev-0264 ps

# 输入 ELASTIC_PASSWORD，成功时返回集群信息
curl -fsS -u elastic http://127.0.0.1:1200/

# 输入 MYSQL_PASSWORD，成功时返回 rag_flow
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow-dev-0264 exec mysql \
  mysql -h 127.0.0.1 -u root -p -D rag_flow -e 'SELECT DATABASE();'

# 输入 REDIS_PASSWORD，成功时返回 PONG
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow-dev-0264 exec redis redis-cli --askpass -n 1 ping
```

用 `MINIO_USER` 和 `MINIO_PASSWORD` 登录 [对象存储控制台](http://127.0.0.1:9001)。Python 使用 `9000` 端口访问 S3 API。

## 准备 Python 环境和运行资源

```bash
uv sync --python 3.13 --frozen
mkdir -p nltk_data

curl -fL --retry 3 \
  https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken \
  -o ragflow_deps/cl100k_base.tiktoken

export NLTK_DATA="$PWD/nltk_data"
uv run --no-sync python -m nltk.downloader -d "$NLTK_DATA" \
  wordnet punkt punkt_tab
```

- [分词模块](../common/token_utils.py) 在导入时检查项目根目录的缓存，缺失时复制预下载的文件，随后立即初始化 `cl100k_base` 编码器。
- 三个 NLTK 数据包与[资源下载脚本](../ragflow_deps/download_deps.py)一致。启动脚本会设置 `NLTK_DATA=./nltk_data`。若已运行资源下载脚本，可将 `ragflow_deps/nltk_data/` 中的数据复制到项目根目录的 `nltk_data/`。
- 调试 PDF、OCR、版面分析或表格识别时，[PDF 解析器](../deepdoc/parser/pdf_parser.py)和 [OCR 模块](../deepdoc/vision/ocr.py)会从 `rag/res/deepdoc/` 加载模型，缺少时尝试从 Hugging Face 下载。若已运行过 `ragflow_deps/download_deps.py`，可将 `ragflow_deps/huggingface.co/InfiniFlow/` 下 `deepdoc/` 和 `text_concat_xgb_v1.0/` 两个目录的内容合并到 `rag/res/deepdoc/`。

## 启动后端

当前分支的[后端启动脚本](../docker/launch_backend_service.sh) 在解析启动参数前通过 `pkg-config` 查找 jemalloc，所有后端进程的启动都依赖这一检查。Ubuntu 上先安装依赖，再确认能够查到库目录。

```bash
sudo apt-get install pkg-config libjemalloc-dev
pkg-config --variable=libdir jemalloc
```

Task Executor 进程启动时会通过 `LD_PRELOAD` 加载该目录下的 `libjemalloc.so`。

### 后端进程与职责

Python 后端由 [启动脚本](../docker/launch_backend_service.sh) 管理，日常知识库开发默认启动 API Server 和 Task Executor 两个进程，分别观察 HTTP 请求和异步入库任务。

| 进程 | 启动参数 | 端口 | 职责 |
| --- | --- | --- | --- |
| [API Server](../api/ragflow_server.py) | `ragflow` | 9380 | 登录、文件上传、知识库管理、提交解析任务、检索与问答 |
| [Task Executor](../rag/svr/task_executor.py) | `task_executor` | 无 HTTP 端口 | 从 Redis 消费任务，执行文档解析、切片、向量化和索引写入 |
| [Admin Server](../admin/server/admin_server.py) | `admin` | 9381 | 管理后台、管理员初始化及用户管理 |
| [Data Sync](../rag/svr/sync_data_source.py) | `data_sync` | 无 HTTP 端口 | 从外部数据源同步文档，按配置提交解析任务 |

根据调试场景启动相应进程。

| 调试场景 | 需要启动的后端进程 |
| --- | --- |
| 登录、知识库配置、检索已有知识库 | API Server |
| 新文档入库、表格解析与切片、向量化 | API Server + Task Executor |
| 管理后台 | API Server + Admin Server |
| 外部数据源同步并自动入库 | API Server + Data Sync + Task Executor |

文档入库时，API 将文件保存到 Silo、将文档信息保存到 MySQL。触发解析后，API 创建任务记录并将任务提交到 Redis。Worker 从队列取出任务，完成解析、切片、向量化及索引写入，并更新任务进度。

```text
Vite 前端 (:9222)
    │ HTTP
    ▼
API Server (:9380)
    ├── 保存原始文件 → Silo
    ├── 保存文档和任务记录 → MySQL
    └── 提交解析任务 → Redis
                         │
                         ▼
                   Task Executor
                         ├── 从 Silo 读取文件
                         ├── 文档解析与切片（Parsing / Chunking）
                         ├── 文本向量化（Embedding）
                         ├── 写入 Elasticsearch
                         └── 更新 MySQL 中的任务进度
```

解析、切片和向量化均在 Worker 进程中执行。表格切片断点、解析异常及 Embedding 调用日志都应在 Worker 中观察。

默认任务执行模式为 `TE_RUN_MODE=0`。使用内置解析模板时，主要代码入口如下。

| 阶段 | 源码 |
| --- | --- |
| API 提交任务 | [document_service.py](../api/db/services/document_service.py) 的 `DocumentService.run()`、[task_service.py](../api/db/services/task_service.py) 的 `queue_tasks()` |
| Worker 消费任务 | [task_executor.py](../rag/svr/task_executor.py) 的 `collect()` 和 `handle_task()` |
| 标准入库流程 | [task_handler.py](../rag/svr/task_executor_refactor/task_handler.py) 的 `TaskHandler._run_standard_chunking_impl()` |
| 解析与切片 | [chunk_service.py](../rag/svr/task_executor_refactor/chunk_service.py) 的 `ChunkService.build_chunks()`、[chunk_builder.py](../rag/svr/task_executor_refactor/chunk_builder.py) 的 `run_chunking()` |
| Table / General 解析器 | [table.py](../rag/app/table.py)、[naive.py](../rag/app/naive.py) |
| 向量化 | [embedding_service.py](../rag/svr/task_executor_refactor/embedding_service.py) 的 `EmbeddingService.embed_chunks()` |
| 索引写入 | [chunk_service.py](../rag/svr/task_executor_refactor/chunk_service.py) 的 `ChunkService.insert_chunks()` |

Excel 表格的列角色、切片和检索行为可在当前分支的 [Table 解析器](../rag/app/table.py)、[General 解析器](../rag/app/naive.py) 和 [检索模块](../rag/nlp/search.py) 中查看。

### 终端 1 启动 API

```bash
uv run --no-sync bash docker/launch_backend_service.sh ragflow
```

启动脚本读取 `docker/.env`，设置 `PYTHONPATH` 和 `NLTK_DATA=./nltk_data`，清空 HTTP 和 HTTPS 代理变量。它先初始化数据库表，再通过 [mysql_migration.py](../tools/scripts/mysql_migration.py) 执行 `tenant_model_provider`、`tenant_model_instance`、`tenant_model` 和 `model_id_config` 四个迁移阶段，成功后写入 `v0.26.1` 数据库迁移版本标记，最后启动 [Python API](../api/ragflow_server.py)。首次启动或升级时，直接运行 `api/ragflow_server.py` 会跳过这段独立迁移。

API 默认监听 `0.0.0.0:9380`。只允许本机访问时，将 `conf/service_conf.yaml` 中的 `ragflow.host` 改为 `127.0.0.1`。在另一终端检查[系统接口](../api/apps/restful_apis/system_api.py)。

```bash
curl -fsS http://127.0.0.1:9380/api/v1/system/ping
curl -i http://127.0.0.1:9380/api/v1/system/healthz
```

`ping` 返回 `pong` 表示 API 能响应。`healthz` 返回 HTTP 200 且 `status`、`db`、`redis`、`doc_engine`、`storage` 均为 `ok`，表示四个依赖均可用。若返回 HTTP 500，按 `nok` 字段检查对应服务和连接配置。该[健康检查](../api/utils/health_utils.py)不检查 Worker。

### 终端 2 启动 Task Executor

等 API 就绪并完成数据库初始化后，启动 Worker。

```bash
uv run --no-sync bash docker/launch_backend_service.sh task_executor
```

默认启动一个 Worker（`WS=1`）。终端出现 `RAGFlow ingestion is ready after ... initialization.` 表示初始化完成。普通知识库解析任务通过 Redis 的 `te.0.common` 和 `te.1.common` 队列调度，Worker 空闲时会等待新任务。

Worker 启动后，每 30 秒向 Redis 报告心跳。可在另一个终端执行以下命令确认默认的第一个 Worker 已注册，再查看最近一次心跳。按提示输入 `REDIS_PASSWORD`。

```bash
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow-dev-0264 exec redis \
  redis-cli --askpass -n 1 SMEMBERS TASKEXE

docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow-dev-0264 exec redis \
  redis-cli --askpass -n 1 ZREVRANGE task_executor_common_0 0 0 WITHSCORES
```

第一条命令应列出 `task_executor_common_0`，第二条应返回包含 `now`、`pid`、`current`、`done` 和 `failed` 等字段的心跳 JSON 及 Unix 时间戳。隔 30 秒左右再次执行第二条，确认时间更新。历史心跳可能在 Worker 退出后仍然保留。Worker 终端及 `logs/task_executor_common_0.log` 可用于查看具体任务执行情况。

若只调登录、知识库管理等 HTTP 接口或检索已有知识库，可省略 Worker。调试上传后的文档解析、切片或向量化时，API 和 Worker 都需要运行。

也可在一个终端同时启动 API 和 Worker，脚本会先初始化数据库、执行迁移，再启动两个进程。

```bash
uv run --no-sync bash docker/launch_backend_service.sh
```

选择这种启动方式后，直接使用同一个终端观察两者日志。修改 Python 代码后，用 `Ctrl+C` 停止对应进程并重新运行。

### 可选的 Admin Server 和 Data Sync

调试管理后台时，在独立终端启动 Admin Server。

```bash
uv run --no-sync bash docker/launch_backend_service.sh admin
```

管理页通过前端 `/admin` 访问，管理 API 监听 `9381`。当数据库中没有管理员时，[初始化函数](../admin/server/auth.py) 会创建默认管理员 `admin@ragflow.io`，密码为 `admin`，登录后应修改密码。

调试外部数据源连接与定时同步时，再启动 Data Sync。

```bash
uv run --no-sync bash docker/launch_backend_service.sh data_sync
```

同步服务将外部文档导入知识库，开启自动解析后会提交入库任务，由 Worker 执行解析和切片。需要同时调试四个后端进程时，也可使用 `uv run --no-sync bash docker/launch_backend_service.sh all`。

## 启动前端并接入后端

保持 API 和 Worker 运行，在新终端进入 [web](../web/package.json) 目录。

### 开发模式

```bash
cd web
npm install
API_PROXY_SCHEME=python npm run dev -- --host 0.0.0.0 --port 9222 --strictPort
```

浏览器打开 `http://127.0.0.1:9222`。Vite 的 `python` 代理已将 `/api` 和 `/v1` 转发到 `127.0.0.1:9380`。管理接口 `/api/v1/admin` 转发到 `127.0.0.1:9381`，需要 Admin Server 运行。[Vite 代理配置](../web/vite.config.ts)

在另一个终端分别验证后端和前端代理，两条命令均应返回 `pong`。第一条直接请求 API，即使 Vite 尚未启动也能使用。第二条经由 Vite 转发，需要前后端同时运行。

```bash
curl -fsS http://127.0.0.1:9380/api/v1/system/ping
curl -fsS http://127.0.0.1:9222/api/v1/system/ping
```

### 构建并预览

安装依赖后，在 `web/` 目录执行以下命令。产物位于 `web/dist/`。[镜像构建命令](../Dockerfile)

```bash
API_PROXY_SCHEME=python NODE_OPTIONS=--max-old-space-size=8192 \
  VITE_BUILD_SOURCEMAP=false VITE_MINIFY=esbuild npm run build

API_PROXY_SCHEME=python npm run preview -- \
  --host 0.0.0.0 --port 4173 --strictPort
```

浏览器打开 `http://127.0.0.1:4173` 预览。预览服务器沿用开发模式的 API 代理规则，保持 Python API 运行即可联调。用 `curl -fsS http://127.0.0.1:4173/api/v1/system/ping` 验证代理。

## 配置模型并验证文档入库

验证从新文档上传到切片、向量化及检索的完整流程，需要 API 和 Worker 正常运行，并能调用知识库所需的模型。

### 配置 Embedding 模型

1. 打开 `http://127.0.0.1:9222`，注册或登录普通用户。默认 `REGISTER_ENABLED=1`，可直接注册。
2. 进入 **用户设置 → 模型提供商**，配置 Embedding 模型供应商实例的 API Key 和 Base URL，验证连接并添加模型。
3. 在 **设置默认模型** 中选定可用的 Embedding 模型。需要调试问答时，同时配置聊天模型（LLM）。按解析模板和附加功能的要求配置 OCR、VLM、Rerank 等模型。详细步骤见当前分支的 [模型配置指南](../docs/guides/models/llm_api_key_setup.md)。
4. 创建新知识库，在 **知识库配置** 中确认实际选择的 Embedding 模型和切片方法。新知识库会采用租户的默认 Embedding 模型，也可以明确选择其他可用模型。

本文的 API 和 Worker 均运行在宿主机，模型服务的 Base URL 应从宿主机可访问。如果模型服务运行在容器中，应使用已映射到宿主机的端口。若模型运行在远端，应填写其可访问的地址。

### 端到端验证

先使用内置解析模板 General（通用）和一个小文本文件，依次检查文件上传、任务调度、切片、向量化、索引写入与检索。为避免额外模型调用，可先关闭自动提取关键词、问题、RAPTOR 等增强功能。

从源码根目录创建测试文件。

```bash
cat > /tmp/ragflow-smoke.txt <<'EOF'
RAGFlow 本地入库测试。
蓝鲸项目的验收日期为 2026 年 6 月 15 日。
该项目的负责人为张三。
EOF
```

1. 创建一个测试知识库，使用 General（通用）切片方法、中文文档语言及已配置的 Embedding 模型。
2. 上传 `/tmp/ragflow-smoke.txt`，在文件列表中选择 **解析文件** 触发任务。
3. 在 Worker 终端观察 `run refactor-ed task executor`、`Generate ... chunks`、`Embedding chunks`、`Indexing done` 和 `handle_task done for task` 等日志或进度消息，等待文档状态变为已完成。
4. 打开文档查看解析块，确认切片数量大于 0，内容包含验收日期和负责人。
5. 在知识库的 **检索测试** 中查询“蓝鲸项目的验收日期是什么？”，核对召回内容是否包含测试文件中的日期。若要继续验证问答，可创建聊天助手并绑定该知识库，检查生成答案和引用。

表格切片调试时，创建使用 Table 切片方法的测试知识库，将下表保存为 XLSX 文件并上传解析。

| 产品 | 地区 | 销售额 |
| --- | --- | ---: |
| 产品 A | 上海 | 100 |
| 产品 B | 北京 | 200 |
| 产品 A | 上海 | 300 |

查看解析块，确认各行的产品、地区、销售额对应正确。使用检索测试查询“上海的产品 A”，核对召回的行及原始值。调试结构化检索或 SQL 聚合时，再核对列角色、索引字段、数值类型和聚合范围。以上测试数据中，上海的产品 A 销售额合计为 400。当前分支普通 Chat 的 SQL 查询入口为 [dialog_service.py](../api/db/services/dialog_service.py) 中的 `use_sql()`。

### 常见故障定位

| 现象 | 检查方法 |
| --- | --- |
| `9380` 无法连接 | 查看 API 终端中的数据库初始化、迁移和服务启动日志，等待 API 就绪 |
| `9380` 返回 `pong`，`9222` 无法访问 | 检查 Vite 是否启动及 `API_PROXY_SCHEME=python` 是否生效 |
| 上传成功，解析任务一直等待 | 确认已触发文档解析、Worker 已启动，且 Redis 心跳持续更新。确认 API 和 Worker 使用同一套 Redis 和 MySQL 配置 |
| 后端启动时报 jemalloc 错误 | 安装 `pkg-config` 和 `libjemalloc-dev`，检查 `pkg-config --variable=libdir jemalloc` |
| 导入模块时分词资源下载失败或解析时缺少 NLTK 数据 | 检查 `ragflow_deps/cl100k_base.tiktoken` 和根目录的 `nltk_data/`，按资源准备章节补齐 |
| 解析报错或切片数量为 0 | 查看文档的处理进度及 Worker 日志，检查文件格式、解析模板、切片配置和所需解析模型资源 |
| Embedding 调用失败 | 核对知识库绑定的向量模型、供应商 API Key、Base URL 和宿主机到模型服务的连通性 |
| 索引写入失败或检索无结果 | 检查 Elasticsearch 连通性、Worker 的索引日志、文档是否完成解析且有有效解析块，并检查检索条件 |

`healthz` 验证的是 API 和四个基础依赖的连通性。Worker 活跃性需查看心跳，入库与检索是否正常需通过上述完整流程确认。

## 停止调试

在前端和后端终端分别按 `Ctrl+C`，再从源码根目录停止依赖服务。以下命令保留数据卷，下次使用同一项目名启动即可复用。切换到另一分支后，使用其对应的 Compose 项目名启动服务。

```bash
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow-dev-0264 down
```
