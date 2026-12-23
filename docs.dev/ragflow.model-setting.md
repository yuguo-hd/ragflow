# RAGFlow v0.26.4 模型设置

在普通用户的 **用户设置 → 模型供应商** 中选择供应商并创建实例。实例保存 API Key 和 Base URL，适合区分官方服务、本地服务和代理网关。验证连接后，从目录添加模型或按服务端暴露的模型 ID 添加自定义模型，再设置默认值。[上游配置指南](../docs/guides/models/llm_api_key_setup.md)

| 类型 | 用途 |
| --- | --- |
| LLM | 聊天生成、摘要、查询改写及支持工具调用时的 Agent 执行 |
| Embedding | 为文档片段和查询生成向量 |
| Rerank | 按相关性对初召回候选重排序 |
| VLM | 图像问答与依赖视觉模型的解析步骤 |
| ASR | 音频转写 |
| TTS | 语音合成 |
| OCR | 依配置调用外部 OCR 解析服务 |

知识库问答优先配置 LLM 和 Embedding，按需加 Rerank。知识库的 Embedding 配置决定索引和查询使用的向量空间。迁移到不同向量模型时，应规划重新入库，避免混用新旧向量。Base URL 要从 RAGFlow 进程所在环境可达，容器内的 `localhost` 指向容器自身。宿主机调试时应使用宿主机可达的访问地址。模型供应商密钥用于调用模型服务，RAGFlow API Key 用于认证 [RAGFlow 问答 API](ragflow.api.md)。

Python 运行时按租户和模型类型解析配置。Chat 的 `reasoning` 启用深度检索（问题分解与递归检索），具体行为见[问答 API](ragflow.api.md)。[Python 模型解析](../api/db/joint_services/tenant_model_service.py)
