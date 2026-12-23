# 本地模型与调试记录

以下模型服务启动命令为 OMEN 本机的环境记录，RAGFlow 依赖服务命令适用于 `v0_26_4` 分支。完整流程见[本地源码调试](ragflow.dev.md)。

启动OMEN本机的Qwen3.5-4b-q8

```sh
"$HOME/Works/llama.cpp/build-cuda/bin/llama-server" \
  -m "$HOME/Models/qwen/Qwen3.5-4B-Q8/Qwen3.5-4B-Q8_0.gguf" \
  -md "$HOME/Models/qwen/Qwen3.5-4B-Q8/mtp-Qwen3.5-4B-Q8_0.gguf" \
  --alias qwen35-4b-q8 \
  -ngl 99 \
  -ngld 99 \
  -c 131072 \
  -np 1 \
  -fa on \
  -ctk q8_0 \
  -ctv q8_0 \
  -b 2048 \
  -ub 512 \
  --spec-type draft-mtp \
  --spec-draft-n-max 3 \
  --reasoning off \
  --jinja \
  --host 0.0.0.0 \
  --port 18080
```

```sh
cd "$HOME/Models/google/embedding-gemma-2"
export GEMMA_API_KEY="123456"
uv run --locked server.py --host 0.0.0.0 --port 8000
```

## 启动依赖服务

在 RAGFlow 源码根目录执行。

```bash
ES_PORT=0.0.0.0:1200 \
EXPOSE_MYSQL_PORT=0.0.0.0:3306 \
MINIO_PORT=0.0.0.0:9000 \
MINIO_CONSOLE_PORT=0.0.0.0:9001 \
REDIS_PORT=0.0.0.0:6379 \
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow-dev-0264 \
  up -d --wait es01 mysql minio redis
```

## 停止依赖服务

在 RAGFlow 源码根目录执行，切换分支时使用各自的 Compose 项目名。

```bash
ES_PORT=0.0.0.0:1200 \
EXPOSE_MYSQL_PORT=0.0.0.0:3306 \
MINIO_PORT=0.0.0.0:9000 \
MINIO_CONSOLE_PORT=0.0.0.0:9001 \
REDIS_PORT=0.0.0.0:6379 \
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow-dev-0264 \
  down
```

## 待研究

仅抽取出关键词，低频关键字，进行向量化？
