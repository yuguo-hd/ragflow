启动OMEN本机的Qwen3.5-4b-q8




ES_PORT=0.0.0.0:1200 \
EXPOSE_MYSQL_PORT=0.0.0.0:3306 \
MINIO_PORT=0.0.0.0:9000 \
MINIO_CONSOLE_PORT=0.0.0.0:9001 \
REDIS_PORT=0.0.0.0:6379 \
docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow-dev \
  up -d --wait es01 mysql minio redis


仅抽取出关键词，低频关键字，进行向量化？


ragflow-dev-0264

docker compose --env-file docker/.env \
  -f docker/docker-compose-base.yml \
  -p ragflow-dev down -v


time curl -u "elastic:infini_rag_flow" \
  -X POST "http://192.168.0.100:1200/test_index/_doc" \
  -H 'Content-Type: application/json' \
  -d ‘{"id": "uuidgen", "content": "HOME/Works/Temp/v/2020-01-21__江苏安靠智能输电工程科技股份有限公司__300617__安靠智电__2019年__年度报告.md"}’