# RAGFlow v0.26.4 Compose 服务与依赖

以下为当前 `v0_26_4` 分支的默认 CPU、Elasticsearch 和 MySQL 配置。端口按宿主机到容器列出。[Compose 入口](../docker/docker-compose.yml) · [基础服务](../docker/docker-compose-base.yml) · [环境变量](../docker/.env)

| Compose 服务 | 镜像 | 默认端口 | 职责 |
| --- | --- | --- | --- |
| `es01` | `elasticsearch:8.11.3` | 1200 → 9200 | 文档索引、全文与向量检索 |
| `mysql` | `mysql:8.0.40` | 3306 → 3306 | 用户、知识库、会话等业务元数据 |
| `minio` | `pgsty/silo:RELEASE.2026-08-06T00-00-00Z` | 9000、9001 | S3 兼容对象存储与管理界面 |
| `redis` | `valkey/valkey:8` | 6379 → 6379 | 默认 Python 路径的缓存和任务队列 |
| `ragflow-cpu` | `infiniflow/ragflow:v0.26.4` | 80、443、9380–9384 | Nginx、应用 API、Admin、任务执行及预留监听端口 |

服务名沿用 `redis`，发行配置使用 Valkey 镜像。默认 Web 走 80/443，应用 API 是 9380，Admin 是 9381。端口映射只表示 Compose 发布了端口，实际监听取决于启动参数。

`COMPOSE_PROFILES` 默认由 `DOC_ENGINE` 和 `DEVICE` 组成，MySQL、Silo 和 Valkey 始终属于基础服务。NATS 属于 `ragflow-go` profile（4222、8222），可选服务还有 OpenSearch、Infinity、OceanBase、SeekDB、TEI、Sandbox、Kibana 和 DeepDoc。Python 使用 Redis 队列。切换运行模式前，使用 `docker compose config --services` 核对实际启用的服务。[基础服务](../docker/docker-compose-base.yml)

## 跨分支开发

四个后台镜像及默认端口与 `v0_27_3` 一致。通过 Compose `-p` 参数为各分支创建独立数据卷，应用配置继续使用 MySQL `rag_flow`、Redis DB 1 和默认对象存储配置。具体切换流程见[本地源码调试](ragflow.dev.md#分支切换与数据卷)。
