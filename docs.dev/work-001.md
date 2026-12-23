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


ES_PORT=0.0.0.0:1200 \
EXPOSE_MYSQL_PORT=0.0.0.0:3306 \
MINIO_PORT=0.0.0.0:9000 \
MINIO_CONSOLE_PORT=0.0.0.0:9001 \
REDIS_PORT=0.0.0.0:6379 \
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow-dev \
  up -d --wait es01 mysql minio redis

ES_PORT=0.0.0.0:1200 \
EXPOSE_MYSQL_PORT=0.0.0.0:3306 \
MINIO_PORT=0.0.0.0:9000 \
MINIO_CONSOLE_PORT=0.0.0.0:9001 \
REDIS_PORT=0.0.0.0:6379 \
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow-dev \
  down

仅抽取出关键词，低频关键字，进行向量化？