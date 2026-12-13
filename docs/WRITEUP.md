# ple-hermes-opus: when an engineering agent says "all my checks pass", it scores lower

- Repo: https://github.com/agentzz1/ple-last-exam-harness
- Commit SHA: `{{COMMIT_SHA}}`
- Primary model_api: `google-cloud/claude-opus-5-5` (Pi agent loop, thinking = max)
- Other models tested: none yet (see §3)
- Dev score (29 tasks, 1 run): **0.491** | ≈ $14 per task (estimated, see §4) | 84 agent steps per task on average

**Headline finding.** On the 29 public dev tasks, the 8 runs whose final report claims that the
agent's own checks pass average **0.32**. The other 21 runs average **0.56**. Seven of those 8
"verified" deliverables score below 0.4, and both data-hall routing runs score 0 even though the
agent reported "0 clashes, 0 validation issues". The agent checks its deliverable against a model
it built itself, and that model shares its misreadings of the brief. Self-consistency is not
correctness. The other big loss is about process, not physics: 2 of the 29 runs ended with no
deliverable on disk. Our proposed changes target these two failure classes.

**Disclosure (please read).** The `artifacts/` in this commit come from the unchanged Pi + Claude
Opus 5.5 reference configuration of the official submission template. The run's `manifest.json` records
template commit `6ab05b9`, created 2026-10-20. We did not edit the artifacts. Our harness code on
`main` is identical to the code that produced them; we changed only the name, docs and scripts.
Every number in this writeup is computed from those committed files by `scripts/make_figures.py`.
The output is in `docs/figures/dev_summary.json`. The improvements in §1.2 live on branch
`exp/process-guards` and have **not** been run on the dev set yet. We label them as hypotheses,
not results.

## 1. Insights & Failures

### 1.1 Failure breakdown

![Fig. 3: failure breakdown](fig3_failure_breakdown.png)

*Figure 3. Outcomes by discipline and per task, with the grader type for each task.*

| Discipline | n | Mean | Grader type | n | Mean |
|:-|:-:|:-:|:-|:-:|:-:|
| Structural | 4 | 0.305 | `checks` (scripted) | 12 | 0.414 |
| Civil | 9 | 0.617 | `checks-judge` | 3 | 0.403 |
| Electrical | 9 | 0.482 | `rubric` (LLM judge) | 14 | 0.577 |
| Mechanical | 7 | 0.448 | **All** | **29** | **0.491** |

What broke, from reading the trajectories:

1. **False verification (8 tasks, mean 0.32).** In `data-hall-mep-routing` (and its offset-grid
   twin) the agent must write a script that models a data hall in IFC and routes cable tray,
   busway and chilled water around obstacles without clashes. It rebuilt the room from the drawings,
   wrote its own clash checker, and reported "my own checks all pass… the grader itself wasn't
   available". Both runs scored 0, because the scripted grader is all-or-nothing on its rules.
   The same pattern shows up in `roof-deck-design` (0.29) and `wind-diaphragm-shear` (0.32). The
   agent builds its own finite-element model, optimizes against it, and reports demand/capacity
   ratios ≤ 0.93 from that model. It even says "the grader's own model is unseen".
2. **No deliverable (2 tasks, both 0).** `foundation-strategy` spent 73 steps refining a cost
   optimizer for six building pads. The run was cut off mid tool call, and no file had been
   written, even though the brief itself says "write a first COMPLETE version within ~100 steps".
   `solar-witness-test-package` ended after 22 steps, right after the project-tracking (OpenProject)
   API returned `Unauthenticated`. The run stopped instead of falling back to the documents.
3. **Structural is the weakest discipline (0.30, all 4 tasks between 0.28 and 0.32).** These are
   diaphragm-shear and deck-design tasks. They need code tables (SDI diaphragm capacities,
   ASCE 7 load combinations), and the agent replaced those tables with its own solvers.
4. **More steps did not mean a better score.** Across tasks, the correlation between step count
   and reward is −0.35. Long runs are struggling runs, not careful ones. The six longest runs
   (115–160 steps) average 0.29.

What worked: the 7 strong runs (≥ 0.8) share one habit. They **reproduce a known reference value
before trusting a method**. For example, the agent checks that a vendor's heat-balance method
reproduces the vendor's own ampacity tables, then uses it (§2).

### 1.2 Ablations: honest status

| Config | Dev (29) | Str (4) | Civ (9) | Elec (9) | Mech (7) | $/task (est.) |
|:-|:-:|:-:|:-:|:-:|:-:|:-:|
| Baseline: Pi + Opus 5.5 (template), = **submitted `main`** | 0.491 | 0.305 | 0.617 | 0.482 | 0.448 | ≈ 14.2 |
| + process guards (`exp/process-guards`) | not run | | | | | |

We could not produce a controlled ablation. Local dev runs need Docker with about 16 GB per task
slot plus the 17 GB world images, and our development machine has a 7.7 GB Docker VM. A full run
also costs roughly $400 in Opus tokens (§4). We would rather report "not run" than invent a number.
The `exp/process-guards` branch makes three changes. Each one targets an observed failure class:

- **Requirements ledger.** Before any analysis, the agent writes `requirements.md`: every explicit
  requirement (paths, formats, fields, units, code edition, superseded documents), each with a
  citation. This targets false verification.
- **Draft-first rule.** The agent writes a schema-valid deliverable within the first quarter of
  its effort and never ends a turn on a plan. This targets the 2 runs with no deliverable.
- **Fresh-context review pass.** If at least 15% of the budget (and at least 15 minutes) remains,
  a second Pi session starts. It sees only the brief and the first session's summary, checks the
  ledger against the files on disk, and fixes defects in place. (Like the
  `plan-verify` sample, but the reviewer can edit files.)

Rejected idea: telling the agent to "verify more". It already verifies a lot; the verification
is circular, and more of it will not fix that.

## 2. Architecture & Engineering Reasoning

![Fig. 1: architecture](fig1_architecture.png)

*Figure 1. The evaluator connects to `serve.py` over WebSocket. `harness.py` runs Pi headless.
`task-tools.ts` replaces Pi's `read/write/edit/bash` tools with versions that act on the task
container through the taskbridge relay, which also proxies the task's MCP servers (CAD, mail,
documents, OpenProject).*

**Control loop and long runs.** Pi handles model calls, automatic retries (6 retries, up to 60 s
of delay) and automatic context compaction. On the three runs with token logs, 96% of prompt
tokens are served from cache. The harness stops Pi 90 s before the 6-hour deadline, so `done`
always goes out with the last message, and the deliverable on disk is graded. The model reads PDF/DOCX/XLSX/DXF/IFC files with
Python in the task container and reaches world applications through MCP.

**Walk-through: `lv-cable-sizing` (0.91) vs. a practicing electrical engineer.** The brief: size
the low-voltage feeders and branch circuits for a 32-circuit naval facility. The deliverables are
a wire schedule, a calculation book, a DXF schedule, a design basis and a constraint register.

| Engineer of record | Agent trajectory (76 steps) |
|:-|:-|
| Establish which codes and editions govern | Identified NFPA 70-2023 / IBC 2024 via UFC 1-200-01, applied "most restrictive governs", and explicitly excluded the superseded owner standard (EDS-26 Rev 2), one-line Rev A and an unrelated datasheet |
| Collect design conditions | Took the 42 °C outdoor / 46 °C roof ambient from the NOAA record, and set earth ambient to the annual mean + 3 K |
| Derate ampacity for duct banks | Built a Neher-McGrath heat-balance model (the standard method for cables in buried ducts), **after first checking that the vendor's method reproduces the vendor's own tables** |
| Voltage-drop budget | Treated drop as cumulative from the transformer secondary: 3% feeder, 3% branch, 5% total. Found that two branch circuits already at maximum lug size set the feeder budgets |
| Standardize sizes, then check cost | Optimized to a 4-size design costing $151,024 |
| Independent check | Wrote a fresh verifier that reads only the deliverables and the raw data, then hand-checked one duct (ΔT = 23.5 K, 302 A) |

Where it held up: choosing the governing documents, a calibrated method, and an explicit
voltage-drop chain. Where it took a judgement shortcut: it used the 0.60 K·m/W backfill
resistivity instead of the 0.95 native-soil value. That choice is defensible but unconfirmed.

**The contrast, `roof-deck-design` (0.29).** Here the agent built its own in-plane finite-element
diaphragm model and a dynamic-programming zoning optimizer, and verified the deck against them.
A deck designer would read diaphragm shear and uplift capacities from the published deck and
fastener tables cited in `library/`, which is what grader-side calculations are typically built
on. Our reading of the trajectories: the domain skill that separates passes from failures is
**anchoring each calculation to a published table, or to a reproduced reference value, before
optimizing**, not solver sophistication.

## 3. Cross-Model Generalizability

| model_api | Baseline | Ours | Delta | Tokens in / out / cached per task | $/task |
|:-|:-:|:-:|:-:|:-:|:-:|
| google-cloud/claude-opus-5-5 | 0.491 | not run | — | ≈ 12.3 M / 0.24 M / 11.8 M (est.) | ≈ 14.2 (est.) |
| second family (planned: gemini-4-argon or glm-5.2) | not run | not run | — | — | — |

We have not run a second model, so this criterion is unfulfilled. The harness is
model-agnostic. Claude and Gemini use their native APIs under Pi's built-in providers, and any
other sponsored model goes through the OpenAI-compatible `MODEL_BASE_URL`. Switching models only
means editing `model_api`. Our hypothesis, testable with this repo: the draft-first rule helps
every model, because it protects against timeouts. The fresh-context review helps weaker models
more, because their first drafts have more defects. Because Stage 2 ranks on a
performance-cost Pareto frontier, a cheaper model at ≥ 0.40 could rank above Opus.

## 4. Efficiency & Scaling

![Fig. 2: score vs cost](fig2_score_vs_cost.png)

*Figure 2. Left: dev reward vs. estimated cost for each task. Right: dev mean if each task were
capped at k agent steps, with capped tasks counted as 0 (a lower bound).*

Cost model: only 3 of the 29 trajectories record tokens. They average **146 k prompt tokens per
step (96% cached) and 2.8 k output tokens per step**. We extrapolate by step count, using
**assumed** Opus-class list prices of $5 / $0.50 / $25 per million uncached-input / cached-input /
output tokens. That gives about $0.17 per step, about $14 per task, and about $410 for the dev run.

| Step cap | 40 | 60 | 80 | 100 | 120 | none (max 160) |
|:-|:-:|:-:|:-:|:-:|:-:|:-:|
| Dev mean (lower bound) | 0.053 | 0.132 | 0.305 | 0.405 | 0.456 | 0.491 |
| Est. $/task | 6.9 | 9.7 | 11.8 | 13.1 | 13.9 | 14.2 |

Readings:

- Accuracy is **still rising at 100–120 steps**. With one run per task we see no plateau. The
  last 8% of spend (above 100 steps) buys 17% of the score.
- **Long runs are poor value per dollar.** The 8 runs over 100 steps average 0.31, against 0.56
  for the rest.
- **Headroom:** the 4 zero-score runs alone cost 0.138 of mean score (4/29 tasks). If draft-first
  turned them into ordinary partials of about 0.4, the dev mean would reach about 0.55. That is an
  estimate, not a measurement.
- **6-hour limit:** compaction plus stopping 90 s early meant every run returned a final message, and 27 of 29
  left a deliverable file. The 2 failures show that the real risk is not missing `done`. It is missing a deliverable when
  `done` arrives.

## 5. Reproducibility & notes for judges

- `uv run python -m kit validate` passes on this commit, and `uv run python -m kit artifacts`
  accepts `artifacts/` (28 tasks `ok`, 1 `empty`: `foundation-strategy`). Two warnings come up.
  First, the artifacts were made with an earlier dev-set revision. Second, non-code files (docs,
  scripts) changed after the run. The harness code (`harness.py`, `task-tools.ts`,
  `taskbridge.py`, `serve.py`, `package*.json`) is unchanged.
- `kit check` needs a model endpoint for its `model`/`smoke` stages. We did not have a
  google-cloud proxy, so those stages are not reproduced here.
- Reproduce the figures: `uv run --with matplotlib python scripts/make_figures.py --kit <ple-kit>`.
- Fair play: no task fingerprinting and no precomputed answers. `artifacts/` is the unaltered
  `eval/run.py` output.
