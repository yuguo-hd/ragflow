# RAGFlow 下载依赖与模型

下表按当前检出目录 `ragflow_deps/` 中的文件整理。路径均相对于 `ragflow_deps/`。构建步骤见[构建与部署](ragflow.build.md)，宿主机启动步骤见[本地源码调试](ragflow.dev.md)。

## 软件、构建工具与分词数据

| 文件 | 功能 | RAGFlow 中的用途 |
| --- | --- | --- |
| `chrome-linux64-121-0-6167-85` | Chrome for Testing 浏览器，可加载和渲染网页。 | Python 镜像解压并安装浏览器，供 Selenium 使用。 |
| `chromedriver-linux64-121-0-6167-85` | Chrome 的 WebDriver 服务，接收 Selenium 发出的浏览器控制指令。 | Python 镜像安装与 Chrome 版本匹配的驱动。 |
| `tika-server-standard-3.3.0.jar`、`tika-server-standard-3.3.0.jar.md5` | Apache Tika 从文档中提取正文和元数据。`.md5` 是 JAR 的校验文件。 | 镜像通过 `TIKA_SERVER_JAR` 指向本地 JAR，供 Python 文档解析流程调用。 |
| `libssl1.1_1.1.1f-1ubuntu2_amd64.deb`、`libssl1.1_1.1.1f-1ubuntu2_arm64.deb` | OpenSSL 1.1 的共享库，提供 TLS 和密码学功能。 | Python 镜像按 CPU 架构安装对应的系统库。 |
| `uv-x86_64-unknown-linux-gnu.tar.gz`、`uv-aarch64-unknown-linux-gnu.tar.gz` | Python 环境和依赖管理工具，归档内含 `uv` 和 `uvx`。 | 镜像安装对应架构的工具，用 `uv sync` 安装 Python 依赖。 |
| `pdfium-linux-x64-static.tgz` | PDFium 静态库，用于读取 PDF 页面并渲染页面图像。 | 之前下载的 Go 构建资源，本分支的构建流程无需此文件。 |
| `cl100k_base.tiktoken` | OpenAI `cl100k_base` 的 BPE 编码数据。 | 通用 token 计数和按 token 上限截断文本。 |
| `nltk_data/corpora/wordnet/`、`wordnet.zip` | Princeton WordNet 英语词汇库，按词义组织同义词集合。 | Python 检索在自定义词典未命中时查询英语同义词。 |
| `nltk_data/corpora/omw-1.4/`、`omw-1.4.zip` | Open Multilingual Wordnet，将多个语言的词条关联到 Princeton WordNet 的词义。 | 随 WordNet 一起提供，供 NLTK 的 WordNet 接口加载。 |
| `nltk_data/tokenizers/punkt/`、`punkt.zip` | Punkt 预训练断句模型的 pickle 格式数据。 | 依赖脚本会准备该资源，CI 会检查其可用性。 |
| `nltk_data/tokenizers/punkt_tab/`、`punkt_tab.zip` | Punkt 断句模型的表格格式数据，记录缩写、搭配等用于判断句界的信息。 | 当前 NLTK 的 `word_tokenize()` 默认先用它断句，CI 会运行分词检查。 |

对应代码见 [Python 镜像构建](../Dockerfile) · [依赖下载](../ragflow_deps/download_deps.py) · [通用 token 工具](../common/token_utils.py) · [WordNet 同义词查找](../rag/nlp/synonym.py) · [CI 数据检查](../.github/workflows/sep-tests.yml)。

## DeepDoc 模型

OCR 和版面资源位于 `huggingface.co/InfiniFlow/deepdoc/`。Python DeepDoc 使用 `.onnx`。同一模型快照还可能包含其他格式的权重。

| 文件 | 功能 |
| --- | --- |
| `det.onnx`、`det.ort` | OCR 文本检测，定位页面图像里的文字区域。 |
| `rec.onnx`、`rec.ort` | OCR 文本识别，将检测到的文字区域转换成文本。 |
| `ocr.res` | OCR 字符字典，将识别模型输出的字符编号映射为文本。 |
| `layout.onnx`、`layout.ort` 及 `layout.laws.*`、`layout.manual.*`、`layout.paper.*` | 检测页面的标题、正文、图片和表格等区域。带后缀的文件对应法律文档、手册和论文解析模板使用的资源名。 |
| `tsr.onnx`、`tsr.ort` | 表格结构识别，定位行、列和跨行或跨列的单元格。 |
| `huggingface.co/InfiniFlow/text_concat_xgb_v1.0/updown_concat_xgb.model` | XGBoost 模型，帮助 Python PDF 解析器判断上下相邻的文本块是否应合并。 |

对应代码见 [DeepDoc 模型说明](../deepdoc/server/README.md#models) · [PDF 文本块合并](../deepdoc/parser/pdf_parser.py)。

## Embedding 分词器文件

这些文件位于 `huggingface.co/` 下，是此前下载的 Go 分词器资源。当前 Python 镜像构建无需这些文件。

| 文件（相对于 `huggingface.co/`） | 功能 |
| --- | --- |
| `BAAI/bge-m3/sentencepiece.bpe.model` | BGE-M3 使用的 SentencePiece 分词模型。 |
| `BAAI/bge-large-en-v1.5/vocab.txt` | BGE 英文模型使用的 WordPiece 词表。 |
| `Qwen/Qwen3-Embedding-0.6B/tokenizer.json` | Qwen3 Embedding 的字节级 BPE 分词规则和词表。 |
| `intfloat/e5-mistral-7b-instruct/tokenizer.json` | E5 Mistral 的 BPE 分词规则和词表。 |
| `BAAI/bge-m3/tokenizer.json`、`BAAI/bge-large-en-v1.5/tokenizer.json` | 用于生成测试参考结果，核对 Go 分词实现。 |

## 下载与构建文件

| 文件 | 功能 |
| --- | --- |
| `Dockerfile` | 以 `ragflow_deps/` 为构建上下文，将下载的资源打包成依赖镜像。 |
| `download_deps.py` | 下载应用镜像所需的浏览器、Tika、NLTK 数据、DeepDoc 模型等资源。 |
