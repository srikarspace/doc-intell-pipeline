.PHONY: install data test lint fmt serve stats nb phoenix web-install web web-test app e2e clean

install:  ## install all deps (incl. dev) into .venv
	uv sync

data:  ## download CUAD into data/raw/ + load DuckDB (data/docintel.duckdb)
	uv run python -m docintel.evals.datasets

test:  ## run pytest
	uv run pytest

lint:  ## check style + common bugs (no changes)
	uv run ruff check .
	uv run ruff format --check .

fmt:  ## auto-fix lint + format
	uv run ruff check --fix .
	uv run ruff format .

serve:  ## run the API on http://localhost:8000
	uv run uvicorn docintel.api.app:app --reload --no-access-log

stats:  ## p50, p95, errors and cost of the app requests, and the review counts
	uv run python -m docintel.db.app_data

nb:  ## launch Jupyter Lab in notebooks/
	uv run jupyter lab notebooks/

phoenix:  ## run Phoenix on http://localhost:6006 (traces are kept in data/phoenix/)
	PHOENIX_WORKING_DIR=data/phoenix PHOENIX_TELEMETRY_ENABLED=false \
	PHOENIX_AGENTS_DISABLE_BASH=true PHOENIX_AGENTS_DISABLE_WEB_ACCESS=true \
	PHOENIX_AGENTS_DISABLE_GITHUB=true \
	uvx --python 3.12 --from arize-phoenix==22.2.0 phoenix serve

web-install:  ## install the UI's npm packages into web/node_modules (exact versions from the lockfile)
	cd web && npm ci

web:  ## run the UI on http://localhost:5173 (needs `make serve` in another terminal)
	cd web && npm run dev

web-test:  ## check the UI's types, then run its test
	cd web && npm run typecheck && npm test

app:  ## build the UI into web/dist, then serve the UI and the API on http://localhost:8000
	cd web && npm run build
	uv run uvicorn docintel.api.app:app --no-access-log

e2e:  ## build the UI, then run the Playwright test on a stored answer (no model call); VIDEO=1 records it
	cd web && npm run build && npx playwright test

clean:  ## delete caches and builds (keeps data/, .venv/ and web/node_modules/)
	find . -name __pycache__ -type d -not -path './.venv/*' -prune -exec rm -rf {} +
	rm -rf .pytest_cache .ruff_cache notebooks/.ipynb_checkpoints web/dist web/test-results web/playwright-report

LLM_HOME ?= $(HOME)/llm
LLAMA_TAG := b13719
LLAMA_COMMIT := 525dba5
LLAMA_SERVER ?= $(LLM_HOME)/engines/llama.cpp-$(LLAMA_TAG)/build/bin/llama-server
LLM_MODEL ?= $(LLM_HOME)/models/unsloth/Qwen3.8-27B-GGUF/Qwen3.8-27B-UD-Q4_K_XL.gguf
QWEN4_MODEL ?= $(LLM_HOME)/models/unsloth/Qwen4-35B-A3B-GGUF/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf
# chosen in 5a2, for both models: 96k context, one slot, q8_0 cache, full thinking
LLM_FLAGS := --host 127.0.0.1 --port 8080 -ngl 99 -fa on -c 98304 -np 1 -ctk q8_0 -ctv q8_0 \
  --reasoning on --reasoning-effort xhigh

llm-check:
	@$(LLAMA_SERVER) --version 2>&1 | grep -q "commit $(LLAMA_COMMIT)" || \
	  { echo "expected llama.cpp $(LLAMA_TAG) (commit $(LLAMA_COMMIT)) at $(LLAMA_SERVER)"; exit 1; }

llm: llm-check  ## serve Qwen3.8 on http://localhost:8080 (needs llama.cpp b13719 and the model file)
	$(LLAMA_SERVER) -m $(LLM_MODEL) --alias qwen3.8-27b-local $(LLM_FLAGS) \
	  --spec-type draft-mtp --spec-draft-n-max 3

llm-qwen4: llm-check  ## serve Qwen4 on http://localhost:8080 (stop `make llm` first)
	$(LLAMA_SERVER) -m $(QWEN4_MODEL) --alias qwen4-35b-local $(LLM_FLAGS) \
	  -lm mmap -lzm on -ot per_layer_token_embd=CPU