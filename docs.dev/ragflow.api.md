# RAGFlow v0.27.3 问答 API 与流式输出

问答接口针对 v0.27.3 的默认 Python 后端。Office 导出一节对应本仓库基于 v0.26.4 的 `v0_26_4` 分支。以下 RAGFlow 请求示例使用 `Authorization: Bearer <RAGFlow API Key>` 和 `Content-Type: application/json`。

## 原生问答

`POST /api/v1/chat/completions`。知识库问答传入聊天助手 `chat_id`，续聊传回同一助手下返回的 `session_id`，也可使用别名 `conversation_id`。

| 字段 | 行为 |
| --- | --- |
| `question`、`messages` | 优先使用 `messages`，否则用 `question` 构造用户消息，可附 `files`。消息过滤后最后一条必须来自用户 |
| `pass_all_history_messages` | 默认 false，使用服务端会话历史。设为 true 时使用客户端提交的完整历史 |
| `store_history_messages` | 默认 true。设为 false 时还需将 `pass_all_history_messages` 设为 true |
| `stream`、`legacy` | 默认 SSE 增量。设 `stream:false` 返回 JSON，设 `legacy:true` 改为累计输出 |
| `llm_id`、`temperature`、`top_p`、`max_tokens` | 覆盖聊天模型或生成参数，模型须已配置且可用 |
| `reasoning` | `0` 关闭 Agentic RAG，`1` 至 `4` 对应 Low、Medium、High、Ultra。取决于模型的工具调用能力 |

```bash
: "${RAGFLOW_API_KEY:?请设置 RAGFlow API Key}"
: "${RAGFLOW_CHAT_ID:?请设置聊天助手 ID}"
curl -N --fail-with-body "${RAGFLOW_URL:-http://localhost}/api/v1/chat/completions" \
  -H "Authorization: Bearer $RAGFLOW_API_KEY" \
  -H 'Content-Type: application/json' \
  -d "{\"chat_id\":\"$RAGFLOW_CHAT_ID\",\"question\":\"请总结这些资料\",\"stream\":true}"
```

按 SSE 空行分帧，检查 JSON `code`。中间事件追加 `data.answer`，累计模式则替换。收到 `data.final:true` 时读取最终答案与引用，避免把完整答案重复追加。`data:true` 表示正常结束，流中错误可能先于结束标记关闭连接。[Python 原生路由](https://github.com/infiniflow/ragflow/blob/v0.27.3/api/apps/restful_apis/chat_api.py#L1240-L1415) · [Agentic 分派](https://github.com/infiniflow/ragflow/blob/v0.27.3/api/db/services/dialog_service.py#L2032-L2098)

## OpenAI 兼容和 Agent 工作流

`POST /api/v1/openai/{chat_id}/chat/completions` 使用同一认证。传入 `model` 和 `messages`，`model:"model"` 使用助手配置的模型。默认返回 JSON，`stream:true` 时以 `data: [DONE]` 结束。按需设置 `extra_body.reference:true`。该路由使用归一化后的消息历史。Agent 工作流使用 `POST /api/v1/agents/chat/completions` 和 `agent_id`，按该路由处理响应。[OpenAI 兼容实现](https://github.com/infiniflow/ragflow/blob/v0.27.3/api/apps/restful_apis/openai_api.py) · [Agent 实现](https://github.com/infiniflow/ragflow/blob/v0.27.3/api/apps/restful_apis/agent_api.py)

旧路径 `/api/v1/chats/{chat_id}/completions` 和 `/api/v1/chats_openai/{chat_id}/chat/completions` 在本版仍有转接。新调用直接使用上述正式路径。[兼容路由](https://github.com/infiniflow/ragflow/blob/v0.27.3/api/apps/backward_compat.py#L91-L123)

## 聊天回答导出 Word、Excel 和 PowerPoint

### RAGFlow 下载接口

`POST /api/v1/chats/{chat_id}/sessions/{session_id}/exports` 是三种格式共用的下载接口。网页发送当前登录的 `Authorization` 令牌，脚本可以使用 RAGFlow API Key。后端检查当前租户拥有该聊天，并检查会话属于该聊天。

请求 JSON 仅包含 `format` 和 `markdown`。调用方传入要导出的回答正文。Markdown 按 UTF-8 编码最多 1 MiB，服务移除开头的 `<think>` 和 `<retrieving>` 区块，剩余正文须非空。

| `format` | cmd.pi 技能 | 下载文件名 |
| --- | --- | --- |
| `docx` | `mkc_makedocx` | `report.docx` |
| `xlsx` | `mkc_makexlsx` | `report.xlsx` |
| `pptx` | `mkc_makepptx` | `report.pptx` |

以下示例从 `answer.md` 读取正文。修改 `EXPORT_FORMAT` 即可切换格式。

```bash
: "${RAGFLOW_API_KEY:?请设置 RAGFlow API Key}"
: "${RAGFLOW_CHAT_ID:?请设置聊天助手 ID}"
: "${RAGFLOW_SESSION_ID:?请设置会话 ID}"
export_format=${EXPORT_FORMAT:-docx}
jq -n --arg format "$export_format" --rawfile markdown answer.md \
  '{format: $format, markdown: $markdown}' |
  curl --fail --max-time 660 --output "report.$export_format" \
    -H "Authorization: Bearer $RAGFLOW_API_KEY" \
    -H 'Content-Type: application/json' \
    --data-binary @- \
    "${RAGFLOW_URL:-http://localhost}/api/v1/chats/$RAGFLOW_CHAT_ID/sessions/$RAGFLOW_SESSION_ID/exports"
```

成功返回 HTTP `200` 和 `application/octet-stream`，按 `Content-Disposition` 下载附件。请求保持连接直到文件生成，调用方直接读取二进制响应。RAGFlow 通过 `CMD_PI_BASE_URL` 连接 cmd.pi，使用当前租户的默认聊天模型，支持 DeepSeek 和 OpenAI-API-Compatible。后端等待 cmd.pi 最多 630 秒，网页超时为 660 秒。[RAGFlow 导出路由](../../ragflow/api/apps/restful_apis/chat_api.py#L834) · [导出服务](../../ragflow/api/apps/services/chat_export_service.py) · [部署与联调](ragflow.cmdpi.int.md)

导出业务错误返回 HTTP 状态及 JSON，错误标识取 `message`，例如 `{"code":413,"message":"export_markdown_too_large","data":null}`。

| HTTP | `message` | 含义 |
| --- | --- | --- |
| 400 | `invalid_export_request`、`empty_export_markdown` | 字段或格式无效，或正文为空 |
| 401 | 通用认证错误 | 登录令牌或 API Key 缺失或无效 |
| 404 | `export_session_not_found` | 聊天不可用，或会话不存在或不属于该聊天 |
| 413 | `export_markdown_too_large` | 原始 Markdown 超过 1 MiB |
| 422 | `export_model_unavailable`、`unsupported_export_provider` | 默认聊天模型不可用，或模型供应商不受支持 |
| 502 | `export_service_unreachable`、`export_generation_failed` | cmd.pi 无法连接，或未返回有效的下载响应 |
| 503 | `export_service_unconfigured`、`export_service_busy` | 服务地址未配置或无效，或 cmd.pi 暂时不可用 |
| 504 | `export_timeout` | 请求、排队或生成超时 |

### cmd.pi 内部接口

| 路径 | 请求 | 成功响应 |
| --- | --- | --- |
| `POST /api/v1/skills/m/{skill}` | `multipart/form-data`，`provider` 是仅含一个 provider 和一个 model 的完整 Pi `models.json` 文本，`prompt` 是非空 Markdown。两个字段各最多 1 MiB | HTTP `200`，直接下载二进制附件。RAGFlow 使用此接口 |
| `POST /api/v1/skills/i/{skill}` | `application/json`，字段为 `provider`、`model`、`input`、`output`。前两个是 ID，后两个是挂载目录中的文件名 | HTTP `200`，返回 JSON，其中 `output_path` 指向输出卷中的文件 |

原挂载目录接口 `POST /api/v1/skills/{skill}` 已迁到 `/api/v1/skills/i/{skill}`。两条接口共用队列，默认同时执行 2 个任务，最多等待 10 个任务，排队和执行各限时 300 秒。[cmd.pi 完整接口规范与 curl 示例](../../cmd.pi/REQUEST.md)
