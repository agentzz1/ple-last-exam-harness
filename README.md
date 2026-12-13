# ple-hermes-opus — PLE Last Exam submission harness

Entry for Kaggle competition **Google – Agent Harness on Physical-Engineering's
Last Exam** (`physical-engineerings-last-exam`, $400,000, deadline
**2027-01-05 23:59 UTC**).

Base: the official `physical-engineerings-last-exam/submission-template`
(Pi coding agent on `google-cloud/claude-opus-5-5`), including its committed
`artifacts/` dev-set run over all 29 public dev tasks (mean reward 0.491).
The harness code on `main` is unchanged from the run that produced
`artifacts/`. Proposed improvements (requirements ledger, draft-first rule,
fresh-context review pass) are on branch `exp/process-guards` and have not
been evaluated on the dev set yet.

## Repository layout (required at repo root)

| File | Purpose |
|---|---|
| `submission.yaml` | name, `model_api` (one of the 11 official `google-cloud/*` models), `install`, `serve` |
| `serve.py` | WebSocket entrypoint on `0.0.0.0:$PORT`; hands each task to `harness.solve` |
| `harness.py` | Runs one headless Pi session per task; tools relayed to the task container |
| `task-tools.ts` | Pi `read`/`write`/`edit`/`bash` tools operating on the task container via relay |
| `taskbridge.py` | PLE serve protocol (WebSocket) implementation |
| `package.json` / `package-lock.json` | pinned Pi 1.1.0 + deps (`npm ci` at install) |
| `requirements.txt` | pinned Python deps (`websockets`) |
| `LICENSE` | Apache-2.0 |
| `artifacts/` | unpacked dev-set outputs + `manifest.json` from `eval/run.py` (≤512 MiB, ≤10k files, no LFS/symlinks) |
| `scripts/preflight_check.py` | local formal-requirements check before submitting |
| `docs/WRITEUP.md` | Kaggle Writeup (≤2,000 words; SHA filled in on Kaggle) |
| `docs/figures/` | Fig. 1–3 + cover, and `dev_summary.json` with every quoted number |
| `scripts/make_figures.py` | rebuilds the figures from `artifacts/` (`uv run --with matplotlib python scripts/make_figures.py --kit <ple-kit>`) |
| `ACTION_PLAN.md` | gap analysis: what is still missing for a prize-worthy entry |

## Validate locally

```bash
# from a clone of github.com/google-research/ple
uv run python -m kit check ../ple_harness
uv run python -m kit artifacts ../ple_harness
# regenerate dev artifacts (needs model access; see kit docs/models.md)
uv run python eval/run.py ../ple_harness
# our own formal check
python3 scripts/preflight_check.py
```

## Submit

1. Commit everything (`git add -A && git commit`), push to this GitHub repo.
2. On Kaggle → Writeups → New Writeup: paste the Writeup, put the 40-char
   `git rev-parse HEAD` SHA at the top, add this repo URL under **Project
   Links**, attach cover image + 3 figures, Submit before 2027-01-05 23:59 UTC.
