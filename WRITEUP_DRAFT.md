# Kaggle Writeup Draft — ple-hermes-opus

> COMMIT SHA (40 chars, `git rev-parse HEAD`): `REPLACE_WITH_HEAD_SHA`
> Repo: `REPLACE_WITH_GITHUB_REPO_URL` (under Project Links on Kaggle)
>
> Constraints: ≤ 2,000 words; must cover all 5 Stage-1 rubric criteria;
> Media Gallery cover image + exactly 3 figures:
>   Fig 1 = architecture diagram, Fig 2 = score-vs-cost plot,
>   Fig 3 = dev-set failure breakdown (29 dev tasks).
> Deadline: 2027-01-05 23:59 UTC. Un-submitted drafts are not judged.

---

## Headline finding
<!-- Put the one non-obvious insight about engineering agents at the very top. -->
TODO: e.g. "On PLE dev tasks, failure is dominated not by domain knowledge but by
X (misread drawing callouts / wrong code clause / unit errors / early stop);
adding Y raised dev score from A to B."

## 1. Insight & Failure Analysis (25 pts)
- Real dev-set failures from our `artifacts/` (misreading a drawing callout,
  wrong code clause, unit errors, stopping early) with task names.
- Controlled ablations: "We added X, dev score went from A to B" — each
  ablation must be a real `eval/run.py` run committed in artifacts or repo.
- Ideas that failed and why.

## 2. Engineering Reasoning (25 pts)
- Walk through one concrete dev-set task end to end; compare the agent's
  trajectory against a licensed engineer's workflow (CAD/PDF reading, code
  tables, solvers). Where did reasoning hold up, where did it take shortcuts?

## 3. Cross-Model Generalizability (15 pts)
- Dev-set results (29 tasks) with ≥ 2 models (incl. any local open-weight /
  personal API model), ideally across families; comparison table here.
- Which changes help every model vs. only one; how model choice shifts
  accuracy and token cost. Single target `model_api` committed in
  `submission.yaml`: `google-cloud/claude-opus-5-5`.

## 4. Efficiency & Scaling (20 pts)
- Fig 2: dev score vs. compute budget (calls / tokens / runtime / parallel
  verification attempts). Mark the plateau; estimate remaining headroom.

## 5. Clarity & Visuals (15 pts)
- Fig 1: architecture diagram (evaluator → serve.py → Pi → taskbridge relay
  → task container + MCP servers → model proxy). Fig 3: failure breakdown.
- Written for an ML researcher without civil/mechanical/electrical background.

## Appendix: reproduction
- `uv run python -m kit check <repo>`, `uv run python -m kit artifacts <repo>`,
  `uv run python eval/run.py <repo>`; judge model used for local dev scores
  (state it if not the frontier LLM judge, per Submission Requirements #3).
