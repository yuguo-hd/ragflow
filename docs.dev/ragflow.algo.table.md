# RAGFlow v0.27.3 Excel 切片、召回与统计

本文针对默认 Python 后端的 XLSX 入库和普通 Chat。

## Table 解析与索引

Table 按工作表读取数据，识别列名并推断列类型，再按行构造索引记录。多工作表的列映射合并后写入知识库 `parser_config.field_map`。默认列角色是 `both`，同时进入文本和结构化索引。手工配置时，仅检索用列进入片段文本，仅元数据用列进入结构化索引。Elasticsearch 使用带 `_long`、`_flt` 等类型后缀的字段，Infinity 使用 `chunk_data` 存放列值。空值会被跳过，无法转换为列类型的值可能仍出现在文本中。[Table 实现](https://github.com/infiniflow/ragflow/blob/v0.27.3/rag/app/table.py#L532-L665)

General 走通用解析路径。本地 Excel 可以转成文本条目后按 token 预算合并，也可以通过 `html4excel` 生成 HTML 表格。若配置了外部解析方式，文件还可能进入入库解析组件。[General 的 Excel 分支](https://github.com/infiniflow/ragflow/blob/v0.27.3/rag/app/naive.py#L1294-L1335)

## 召回与 SQL 聚合

普通 RAG 可用关键词与向量召回，再按配置重排。模型根据实际召回的行计算时，样本范围受召回量和过滤条件限制。

普通 Chat 读到有 `field_map` 的知识库时，会在符合条件的知识库和文档范围内尝试生成并执行 SQL。比如“按地区汇总销售额”可由文档引擎在查询范围内聚合已索引的结构化字段。SQL 无可用结果时可继续常规检索。核对统计口径时，应检查实际查询范围、列角色及解析后的数据类型。[SQL 分支](https://github.com/infiniflow/ragflow/blob/v0.27.3/api/db/services/dialog_service.py#L682-L715) · [Go 版 Excel 对照](../v1.x/ragflow.algo.table.md)
