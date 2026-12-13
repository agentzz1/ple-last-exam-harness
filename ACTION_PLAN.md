# ACTION PLAN — physical-engineerings-last-exam ($400k, deadline 2027-01-05 23:59 UTC)

Today: 2026-12-13 → ~23 days left. Stage 1 = writeup rubric (100 pts, top 100
advance). Stage 2 = 56 hidden tasks × 3 runs, mean score ≥ 0.138 required to be
on the prize-eligible performance-cost Pareto frontier; prizes to top 3 on the
frontier ranked by mean Stage-2 score ($250k/$100k/$50k).

## Status 2026-12-13 (session 2)
- Figures + cover generated from artifacts (`scripts/make_figures.py`), writeup in `docs/WRITEUP.md`.
- `exp/process-guards` branch: harness changes targeting observed failures; NOT dev-evaluated.
- Blockers: no google-cloud proxy; local Docker VM 7.7 GB (< 16.25 GB slot); Kaggle writeup needs browser login.

## Done (session 1)
- Full rules/evaluation/requirements extracted from Kaggle API pages.
- Official kit (`google-research/ple`) + submission template cloned; 5 sample
  harnesses inspected (minimal, plan-verify, custom-openai, node-protocol, pi-opus).
- `ple_harness/` built = template (Pi on claude-opus-5-5) + renamed
  (`ple-hermes-opus`) + LICENSE/README/preflight/writeup-draft/action-plan;
  committed `artifacts/` (26 MiB, 100 files, 29 dev tasks) copied from the
  template — submittable in shape as-is.

## Gap analysis — what is still missing for a PRIZE-WORTHY entry
1. **Real dev-set numbers for OUR harness.** The committed artifacts are the
   template's Pi/Opus run. Any code/prompt change requires regenerating
   `artifacts/` via `uv run python eval/run.py` (needs google-cloud proxy or a
   personal-key local model; evaluation allows switching `model_api` afterwards).
2. **Writeup (Stage 1 gate).** ≤2,000 words, 5 rubric criteria, 3 figures
   (architecture, score-vs-cost, failure breakdown), cover image, commit SHA
   at top, repo under Project Links. Without a submitted Writeup the entry is
   not judged at all.
3. **Cross-model comparison** (15 pts): dev-set runs with ≥2 models.
4. **Model choice for the cost pareto.** Stage 2 ranks on performance-COST
   Pareto — claude-opus-5-5 is strong but expensive; a cheaper model
   (gemini-4-argon / glm-5.2 / gpt-oss-120b) with close score may dominate the
   frontier. Needs dev-set score-vs-cost data per model.
5. **Harness improvements beyond the template** (each needs artifact
   regeneration + ablation): better engineering system prompt (units, code
   clauses, drawing-callout reading), plan-verify loop (see
   `sample_submissions/plan-verify`), MCP tool use for CAD/IFC/spreadsheets,
   self-check/verification passes, context compaction tuning.
6. **Reproducibility hardening:** no hard-coded outputs; `kit check` +
   `kit artifacts` must pass on the exact committed tree.

## Prioritized next steps (effort estimates)
| # | Action | Effort | Unblocks |
|---|---|---|---|
| 1 | Push repo to GitHub, create Kaggle Writeup skeleton (SHA + repo link + figures placeholders), submit early to be "in" | 1–2 h | Stage-1 eligibility; can edit until deadline |
| 2 | Run `uv run python -m kit check` + `kit artifacts` on `ple_harness` and fix anything | 1 h | Minimum requirements #4 |
| 3 | Get dev-set scores: either reuse template artifacts (valid for unchanged harness) or run `eval/run.py` with a local/personal model for our variant | 4–12 h (compute) | Writeup criteria 1,3,4; failure breakdown |
| 4 | Ablations + ≥2-model comparison table; pick target `model_api` on cost pareto | 1–3 days | Rubric pts 15+20+25; Stage-2 cost position |
| 5 | Improve harness (prompt, plan-verify, MCP, verification loops), regenerate artifacts, finalize Writeup ≤2,000 words with 3 figures, re-submit | remaining time | Prize competitiveness (Stage 2 mean ≥0.138 + pareto) |

## Realistic odds
- Baseline: frontier models score <50% on PLE per the competition description;
  the prize floor is mean 0.138 over 56 hidden tasks — reachable, but the
  $$$ go to the Pareto frontier among top-100 finalists, so the writeup
  quality (Stage 1 gate) plus cost-efficient model choice decide it, not raw
  score alone.
