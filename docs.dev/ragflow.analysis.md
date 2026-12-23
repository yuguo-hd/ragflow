# RAGFlow v0.27.3 架构与代码分析

## 默认 Python 链路

| 阶段 | 入口或代码 | 作用 |
| --- | --- | --- |
| 前端与代理 | [web](https://github.com/infiniflow/ragflow/tree/v0.27.3/web) · [启动脚本](https://github.com/infiniflow/ragflow/blob/v0.27.3/docker/entrypoint.sh) | UI 经 Nginx 进入应用 API 或 Admin |
| 上传与任务执行 | [API](https://github.com/infiniflow/ragflow/tree/v0.27.3/api) · [task_executor.py](https://github.com/infiniflow/ragflow/blob/v0.27.3/rag/svr/task_executor.py) | 对象存储保存文件，任务队列驱动解析、切片、向量化与索引写入 |
| 解析与检索 | [DeepDoc](https://github.com/infiniflow/ragflow/tree/v0.27.3/deepdoc) · [RAG](https://github.com/infiniflow/ragflow/tree/v0.27.3/rag) | 文档解析与分块，按配置结合关键词、向量和重排 |
| 问答 | [dialog_service.py](https://github.com/infiniflow/ragflow/blob/v0.27.3/api/db/services/dialog_service.py) | 组装上下文、调用模型并返回答案与引用。表格 SQL 等路径有独立触发条件 |

## Agentic RAG、Agent 与知识编译

原生问答入口调用 `rag_agent`。关闭推理时进入普通 RAG。启用后，支持工具调用的聊天模型可以通过 Agentic RAG 图执行多轮检索。普通 RAG 也是模型缺少工具调用能力或视觉问答需要消费图像时的回退路径。Low、Medium、High、Ultra 选择应用检索流程。[问答入口](ragflow.api.md) · [Agentic RAG 图](https://github.com/infiniflow/ragflow/blob/v0.27.3/rag/advanced_rag/agentic_rag_graph.py)

Agent 工作流在独立的 Python Agent 运行时执行。知识编译提供 Wiki、Graph、Tree 等知识产物，原 GraphRAG 和 RAPTOR 的配置入口已被替代，历史产物仍可检索。知识编译产生的 Skills、Skills API 和 Agent 执行是不同环节。hybrid 的代理配置会把 `/api/v1/skills` 送到 Go API 的 9384，使用时需确认镜像提供对应服务。[Agent 源码](https://github.com/infiniflow/ragflow/tree/v0.27.3/agent) · [hybrid 代理](https://github.com/infiniflow/ragflow/blob/v0.27.3/docker/nginx/ragflow.conf.hybrid#L43-L46) · [知识编译](https://github.com/infiniflow/ragflow/tree/v0.27.3/docs/guides/knowledge_compilation)
