# RAGFlow v0.27.3 Compose 服务与依赖

以下为发行 tag 的默认 CPU、Elasticsearch 和 MySQL 配置。端口按宿主机到容器列出。[Compose 入口](https://github.com/infiniflow/ragflow/blob/v0.27.3/docker/docker-compose.yml) · [基础服务](https://github.com/infiniflow/ragflow/blob/v0.27.3/docker/docker-compose-base.yml) · [环境变量](https://github.com/infiniflow/ragflow/blob/v0.27.3/docker/.env)

| Compose 服务 | 镜像 | 默认端口 | 职责 |
| --- | --- | --- | --- |
| `es01` | `elasticsearch:8.11.3` | 1200 → 9200 | 文档索引、全文与向量检索 |
| `mysql` | `mysql:8.0.40` | 3306 → 3306 | 用户、知识库、会话等业务元数据 |
| `minio` | `pgsty/silo:RELEASE.2026-08-06T00-00-00Z` | 9000、9001 | S3 兼容对象存储与管理界面 |
| `redis` | `valkey/valkey:8` | 6379 → 6379 | 默认 Python 路径的缓存和任务队列 |
| `ragflow-cpu` | `infiniflow/ragflow:v0.27.3` | 80、443、9380–9384 | Nginx、应用 API、Admin、任务执行及预留监听端口 |

服务名沿用 `redis`，发行配置使用 Valkey 镜像。默认 Web 走 80/443，应用 API 是 9380，Admin 是 9381。端口映射只表示 Compose 发布了端口，实际监听取决于启动参数。

`DOC_ENGINE` 选择检索引擎，`DEVICE` 选择 CPU 或 GPU，元数据库和可选依赖由 Compose profile 控制。独立 Go 配置包含 NATS 和 Kvrocks。切换引擎、元数据库或运行方式前，先渲染对应配置确认依赖和卷挂载。[Go Compose](https://github.com/infiniflow/ragflow/blob/v0.27.3/docker/docker-compose-go.yml)
