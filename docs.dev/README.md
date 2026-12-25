# RAGFlow v0.27.3 文档导航

以 [上游 v0.27.3](https://github.com/infiniflow/ragflow/releases/tag/v0.27.3) 的 `8090ffd8ba6098813d7f7ec2c4b8774f36c8423a` 为校对基线，覆盖默认 Python 后端。

| 文档 | 内容 |
| --- | --- |
| [快速开始](ragflow.quickstart.md) | 部署、管理员、首次知识库问答 |
| [构建与部署](ragflow.build.md) | 镜像构建、运行方式与升级入口 |
| [本地源码调试](ragflow.dev.md) | 宿主机 Python 后端、运行资源和 Vite 前端 |
| [服务与依赖](ragflow.deps.md) | 默认 Compose 服务、镜像与端口 |
| [下载依赖与模型](ragflow.ragflow_deps.md) | `ragflow_deps/` 中的软件、模型和分词器文件 |
| [架构与代码分析](ragflow.analysis.md) | 后端、入库、检索与 Agent |
| [模型设置](ragflow.model-setting.md) | 模型供应商实例、类型和默认模型 |
| [问答 API 与流式输出](ragflow.api.md) | 认证、会话、SSE 和接口兼容 |
| [Excel 切片、召回与统计](ragflow.algo.table.md) | 按行或子表切片、召回与 SQL 聚合 |

验证覆盖固定 tag 源码、默认 Compose 配置解析、文档链接和 Bash 示例语法。未构建镜像、启动实例、执行数据迁移或调用真实模型。
