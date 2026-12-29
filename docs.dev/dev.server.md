# LLM Server for Test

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