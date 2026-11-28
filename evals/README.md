# Multilingual text chat baseline

[Version 1](chat.v1.json) has six synthetic conversations and eight turns in English, Telugu, and Hindi. The expected scheme references are catalog slugs. Each referenced scheme has an official source and each turn names the required facts and expected answer behavior. The Telugu and Hindi cases flag native-speaker review.

## Run the baseline

Run these commands from the repository root with Python 3.11. Use a fresh local index built from the repository's public scheme catalog. Live evaluation uses the configured Groq key, Google Translate for Telugu and Hindi, and the same local embedding model, retriever, conversational chain, and response assembly as `POST /query`. The embedding model may need a first-time download.

```powershell
python -m pip install -r requirements.txt
python -m pip check
python setup_db.py
python -m evals.chat run
```

Set `GROQ_API_KEY` in the environment or local `.env`. Use `--env-file` to read a local configuration file outside the worktree. Pass `--output evals/results/<name>.json` to retain multiple runs. The ignored results directory holds the full passages, both answers, translated questions, timing, and review fields. The run exits with code 1 and labels its report `unverified` if live setup or any turn fails. Partial runs retain successful turns and any passages retrieved before a generation failure.

## Read and score a report

- **Scheme Recall@5** is the mean across turns where retrieval completed and expected schemes are specified. Each turn gets the fraction of its expected schemes found among the first five passages. Repeated chunks from a scheme count once. The legacy index has no scheme metadata. The evaluator matches passages against the exact text produced by the existing chunker, then falls back to an explicit scheme label. The report counts passages with neither a scheme name nor a dataset reference as `unattributed_passages`. The `passages_without_dataset_reference` count also includes named schemes outside the dataset.
- **Eligibility correctness** uses the expected eligibility decision and required facts for the turns that ask about a synthetic person's eligibility. Set `review.eligibility_correct` to true only when both answers preserve the decision and its basis.
- **Abstention behavior** is grouped by expected outcome. Set `review.behavior_correct` using both answers and the turn's rubric. For `answered`, check that the answer gives the required facts without unnecessarily withholding them. For `needs_clarification`, check that it asks for the missing eligibility fact without making a decision. For `insufficient_evidence`, check that it explains the evidence gap without inventing a result. Use `review.notes` for the rationale. Leave unreviewed values as null.
- **Latency** reports nearest-rank p50 and p95 for successful turns. It includes translation, retrieval, follow-up rewriting when applicable, and generation. The report also gives time to retrieval, including any input translation and rewriting, for turns that reached retrieval. Index setup and application startup happen before timing.

After editing the local report's review fields, recompute and save the rollup in the same JSON file.

```powershell
python -m evals.chat summarize evals/results/chat-v1.json
```

## Credential-free checks

```powershell
python -m unittest discover -s evals -p 'test_*.py' -v
```

These fixtures use synthetic passages and answers to check replay, passage capture, scoring, and failure reports. They exercise the evaluator without measuring model quality.
