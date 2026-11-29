# Generation and chat

The chat route uses the shared Qdrant retriever and the configurable Groq chat model. It packs complete, ranked passages under the context budget and validates citation IDs and links. A separate Groq call checks each substantive claim against the cited passages before publication. The app uses fixed text for abstentions and focused clarification questions. Scheme metadata and URLs come from the retrieved records. The response follows the [chat contract](api-contract.md). Clarification, unrelated questions, and insufficient evidence are returned as `success` with explanatory text. Empty retrieval returns `no_results`. The opt-in mock still returns `placeholder`.

## Run the app

From the repository root, use the [backend and frontend setup](../README.md#local-development). For real chat, set the following in `backend/.env` and provision the matching Qdrant collection and catalog using the [retrieval setup](knowledge-retrieval.md#setup-and-ingestion).

| Setting | Purpose |
| --- | --- |
| `GROQ_API_KEY` | Required for real answers and for translation fallback |
| `GROQ_MODEL` | Defaults to `openai/gpt-oss-20b`. Use a Groq model that supports JSON output |
| `QDRANT_URL`, `QDRANT_COLLECTION`, `CATALOG_DB_PATH` | Connect to the shared retrieval index and its matching catalog |
| `QDRANT_API_KEY` | Supply when the configured cluster requires authentication |
| `MAX_CONTEXT_TOKENS`, `MAX_OUTPUT_TOKENS` | Default to 2,500 and 600 |
| `LLM_INPUT_PRICE_PER_MILLION`, `LLM_OUTPUT_PRICE_PER_MILLION` | Optional USD rates for estimated equivalent inference cost |
| `ENABLE_JSONL_LOGGING` | Enable local JSONL at `backend/data/chat-usage.jsonl` |

Open `/chat` in Vite. Chat history stays in the open browser tab and sends the four most recent turns, up to eight messages. The model receives up to four recent messages in intact turns, with each message capped at 700 characters. The application skips translation for English. It tries the legacy Google translation flow first, then uses Groq if translation fails. Non-English translation protects citation markers, scheme names supplied by the context, numeric values and URLs. Voice input and read-aloud use the browser's speech capabilities, whose languages depend on the browser and operating system.

The API terminal logs per-stage latency, retrieval strategy and counts, response status, and actual Groq usage across generation, evidence verification, and translation fallback. Set `CHAT_JSONL_PATH` in the API process environment to override the default JSONL path. The answer prompt estimate excludes provider formatting. Runtime requirements install `tiktoken` for its `o200k_base` tokenizer. If the encoding cannot load offline, an estimate rounds up each word using three ASCII characters or two non-ASCII UTF-8 bytes per token and counts punctuation separately. Both prices and provider token counts are required for a cost estimate. These estimates represent equivalent inference cost. Billing remains with the provider. Request logs contain metadata only.

For a local dummy response, set `APP_ENV=development` and `RETRIEVAL_MODE=mock`. The UI labels its sources as synthetic. Production settings reject this mode.

## Evaluate generation

The [15 generation cases](../backend/evaluation/generation_cases.json) use manually checked answers tied to the catalog snapshot. Case IDs are separate from the retrieval cases. Records link matching retrieval cases through `knowledge_id`. The corpus dates are unknown, so a reference answer establishes what the snapshot supports.

From `backend/`, point the runtime configuration at the section-aware index. Build both collections from the same scheme snapshot following the [controlled retrieval setup](knowledge-retrieval.md#controlled-evaluation). Run the generator using the backend environment.

```powershell
.\.venv\Scripts\python.exe -m evaluation.generation_eval run --legacy-collection civinsight_eval_legacy --legacy-catalog data/eval-legacy.sqlite3 --limit 3
.\.venv\Scripts\python.exe -m evaluation.generation_eval combine
```

A uses legacy character chunks with dense retrieval. B uses section-aware chunks with dense retrieval. C uses section-aware chunks with hybrid retrieval. The run records matching corpus hashes, a fixed model and prompt, decoding parameters, full passages, the English and localized answers, custom checks and measured telemetry. The runner records skipped configurations and failed calls. Remove `--limit` to run all cases, repeat `--case ID` to select specific cases, or add `--configuration C` to exercise an existing section index independently.

Score recorded runs using the separate evaluator environment. This keeps Ragas dependencies separate from the voice runtime.

```powershell
python -m venv evaluation/.venv
.\evaluation\.venv\Scripts\python.exe -m pip install -r evaluation/requirements.txt "fastembed==0.9.1" "huggingface-hub<2"
.\evaluation\.venv\Scripts\python.exe -m evaluation.generation_eval score evaluation/results/generation-ablation.json --limit 1
```

Ragas 0.4 collections use a Groq judge with `RAGAS_GROQ_API_KEY` or the runtime key and `RAGAS_GROQ_MODEL` or the configured chat model. Answer relevancy uses local FastEmbed with `RAGAS_EMBEDDING_MODEL` defaulting to `BAAI/bge-small-en-v1.5`. `RAGAS_EMBEDDING_CACHE` can point at a populated model cache. The same model family can favor its own style or errors, so treat judge scores as directional. The scorer evaluates the English answer before localization. Human language review remains separate.

The JSON summary includes score means and denominators for faithfulness, answer relevancy, factual correctness, context recall, citation validity, abstention accuracy, and required facts. Missing evidence, a failed provider, or an intentional score limit leaves the applicable score unavailable. Use `--delay-seconds` to pace generation cases or individual Ragas metrics when provider limits are tight. To retry missing scores, pass the scored report to `score --resume` with the same judge and embeddings. The cost in the summary covers generation and its translation fallback. It does not include Ragas judge calls.

## Verify the implementation

```powershell
# From backend/
.\.venv\Scripts\python.exe -m pytest -q

# From frontend/
npm.cmd run build
npm.cmd install --no-save --package-lock=false playwright
node tests/chat.smoke.mjs
```

The smoke test uses an installed Microsoft Edge by default, or set `CHAT_TEST_BROWSER=chrome`. It intercepts API calls to check drafts, language and filters, loading, failure and retry, source navigation, safe Markdown and mobile layout. The fixtures verify behavior with synthetic inputs.
