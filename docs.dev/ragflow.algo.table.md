# RAGFlow v0.26.4 Excel 切片、召回与统计

本文针对默认 Python 后端的 XLSX 入库和普通 Chat。

## Table 解析与索引

Table 按工作表读取数据，识别列名并推断列类型，再按行构造索引记录。多工作表的列映射合并后写入知识库 `parser_config.field_map`。默认列角色是 `both`，同时进入文本和结构化索引。手工配置（`table_column_mode=manual`）时，`indexing` 或 `vectorize` 列进入片段文本，`metadata` 列进入结构化索引，`both` 同时进入两者。Elasticsearch 使用带 `_long`、`_flt`、`_tks` 等类型后缀的字段，文本列还保存 `_raw` 原始值；Infinity 和 OceanBase 使用 `chunk_data` 存放列值。空值会被跳过。片段文本为逐行的 `- 列名: 值`，内嵌图片还可能生成额外切片。[Table 实现](../rag/app/table.py)

General 走通用解析路径。本地 Excel 可以转成文本条目后按 token 预算合并，也可以通过 `html4excel` 生成 HTML 表格。选择 `TCADP Parser` 时使用腾讯云解析分支。[General 的 Excel 分支](../rag/app/naive.py)

## 召回与 SQL 聚合

普通 RAG 可用关键词与向量召回，再按配置重排。模型根据实际召回的行计算时，样本范围受召回量和过滤条件限制。

普通 Chat 读到有 `field_map` 的知识库时，会在常规检索前调用 `use_sql()` 生成并执行 SQL。该函数接收助手的 `kb_ids`，Elasticsearch 路径会处理知识库过滤条件。普通检索中的 `doc_ids` 附件过滤条件并未传给 `use_sql()`，调试时需核对实际 SQL。比如“按地区汇总销售额”可由文档引擎在查询范围内聚合已索引的结构化字段。SQL 无可用结果时可继续常规检索。核对统计口径时，应检查实际查询范围、列角色及解析后的数据类型。[SQL 分支](../api/db/services/dialog_service.py)
