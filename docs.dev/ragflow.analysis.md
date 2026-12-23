# RAGFlow v0.26.4 架构与代码分析

## 默认 Python 链路

| 阶段 | 入口或代码 | 作用 |
| --- | --- | --- |
| 前端与代理 | [web](../web) · [启动脚本](../docker/entrypoint.sh) | UI 经 Nginx 进入应用 API 或 Admin |
| 上传与任务执行 | [API](../api) · [task_executor.py](../rag/svr/task_executor.py) | 对象存储保存文件，任务队列驱动解析、切片、向量化与索引写入 |
| 解析与检索 | [DeepDoc](../deepdoc) · [RAG](../rag) | 文档解析与分块，按配置结合关键词、向量和重排 |
| 问答 | [dialog_service.py](../api/db/services/dialog_service.py) | 组装上下文、调用模型并返回答案与引用。表格 SQL 等路径有独立触发条件 |

## 深度检索、Agent 与知识编译

原生问答入口调用 `async_chat()`。常规知识库检索使用关键词与向量召回，并可配置重排。若请求或助手的 `reasoning` 为真，且提示词需要知识库上下文，则使用 `DeepResearcher` 分解问题并递归检索，默认深度为 3。表格 SQL 路径在此之前尝试执行。[问答入口](ragflow.api.md) · [深度检索实现](../rag/advanced_rag/tree_structured_query_decomposition_retrieval.py)

Agent 工作流在独立的 Python Agent 运行时执行。当前分支的 Worker 支持 RAPTOR、GraphRAG、Wiki 和 Skill 等任务，分别由任务处理器分派。GraphRAG 和 RAPTOR 仍有各自的配置和生成入口。知识编译产物与 Agent 工作流分别管理。hybrid 的代理配置会把 `/api/v1/skills` 送到 Go API 的 9384，使用时需确认镜像提供对应服务。[Agent 源码](../agent) · [hybrid 代理](../docker/nginx/ragflow.conf.hybrid) · [任务分派](../rag/svr/task_executor_refactor/task_handler.py) · [GraphRAG](../docs/guides/dataset/advanced/construct_knowledge_graph.md) · [RAPTOR](../docs/guides/dataset/advanced/enable_raptor.md)
