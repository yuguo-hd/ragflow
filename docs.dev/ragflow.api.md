# RAGFlow v0.26.4 问答 API 与流式输出

问答和 Office 导出接口均以当前 `v0_26_4` 分支的 Python 实现为准。以下 RAGFlow 请求示例使用 `Authorization: Bearer <RAGFlow API Key>` 和 `Content-Type: application/json`。

## 原生问答

`POST /api/v1/chat/completions`。知识库问答传入聊天助手 `chat_id`，续聊传回同一助手下返回的 `session_id`，也可使用别名 `conversation_id`。

| 字段 | 行为 |
| --- | --- |
| `question`、`messages` | 优先使用 `messages`，否则用 `question` 构造用户消息，可附 `files`。消息过滤后最后一条必须来自用户 |
| `pass_all_history_messages` | 默认 false，使用服务端会话历史并追加最后一条用户消息。设为 true（也可用 `pass_all_history`）时以客户端提交的完整消息列表替换会话历史。带 `chat_id` 的请求会创建或更新会话 |
| `stream`、`legacy` | 默认 SSE 增量。设 `stream:false` 返回 JSON，设 `legacy:true` 改为累计输出 |
| `llm_id`、`temperature`、`top_p`、`max_tokens`、`frequency_penalty`、`presence_penalty` | 显式指定 `llm_id` 时覆盖模型及生成配置；助手未指定模型时使用租户默认模型并合并生成参数。已有助手指定模型而请求省略 `llm_id` 时沿用助手生成配置 |
| `reasoning` | 请求或助手的 `reasoning` 为真时启用深度检索，使用问题分解和递归检索。普通 RAG 由知识库及提示词配置决定 |

```bash
: "${RAGFLOW_API_KEY:?请设置 RAGFlow API Key}"
: "${RAGFLOW_CHAT_ID:?请设置聊天助手 ID}"
curl -N --fail-with-body "${RAGFLOW_URL:-http://localhost}/api/v1/chat/completions" \
  -H "Authorization: Bearer $RAGFLOW_API_KEY" \
  -H 'Content-Type: application/json' \
  -d "{\"chat_id\":\"$RAGFLOW_CHAT_ID\",\"question\":\"请总结这些资料\",\"stream\":true}"
```

按 SSE 空行分帧，检查 JSON `code`。中间事件追加 `data.answer`，累计模式则替换。收到 `data.final:true` 时读取最终答案与引用，避免把完整答案重复追加。`data` 为 `true` 的 JSON 事件标记流结束。流中异常会先发送 `code:500` 的错误事件，随后仍可能发送结束事件，因此必须检查每帧 `code`。[Python 原生路由](../api/apps/restful_apis/chat_api.py) · [问答服务](../api/db/services/dialog_service.py)

## OpenAI 兼容和 Agent 工作流

`POST /api/v1/openai/{chat_id}/chat/completions` 使用同一认证。传入 `model` 和 `messages`，`model:"model"` 使用助手配置的模型。默认返回 JSON，`stream:true` 时以 `data: [DONE]` 结束。按需设置 `extra_body.reference:true`。该路由使用归一化后的消息历史。Agent 工作流使用 `POST /api/v1/agents/chat/completions` 和 `agent_id`，可通过 `openai-compatible:true` 选择 OpenAI 风格的消息格式。[OpenAI 兼容实现](../api/apps/restful_apis/openai_api.py) · [Agent 实现](../api/apps/restful_apis/agent_api.py)

旧路径 `/api/v1/chats/{chat_id}/completions` 和 `/api/v1/chats_openai/{chat_id}/chat/completions` 在本版仍有转接。新调用直接使用上述正式路径。[兼容路由](../api/apps/backward_compat.py)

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

成功返回 HTTP `200` 和 `application/octet-stream`，按 `Content-Disposition` 下载附件。请求保持连接直到文件生成，调用方直接读取二进制响应。RAGFlow 通过 `CMD_PI_BASE_URL` 连接 cmd.pi，使用当前租户的默认聊天模型，支持 DeepSeek 和 OpenAI-API-Compatible。后端等待 cmd.pi 最多 630 秒，网页超时为 660 秒。[RAGFlow 导出路由](../api/apps/restful_apis/chat_api.py) · [导出服务](../api/apps/services/chat_export_service.py)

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

### cmd.pi 调用协议

在宿主机调试时，启动 API 前设置 `CMD_PI_BASE_URL` 为可访问的 cmd.pi HTTP 地址；Compose 部署时将该环境变量加入 `docker/.env`。RAGFlow 向 `/api/v1/skills/m/{skill}` 发送 `multipart/form-data`，其中 `provider` 是序列化的 Pi `models.json`（一个 provider、一个 model），`prompt` 是清理后的 Markdown。服务必须返回 HTTP 200 和 `application/octet-stream`，RAGFlow 将其作为附件流式转发。[调用实现](../api/apps/services/chat_export_service.py)
