#!/usr/bin/env python3
"""Build the three writeup figures + cover image from committed artifacts only.

Inputs : artifacts/manifest.json, artifacts/*/trajectory.json, <kit>/eval/dev_set.yaml
Outputs: docs/figures/{fig1_architecture,fig2_score_vs_cost,fig3_failure_breakdown,cover}.png
         docs/figures/dev_summary.json  (all numbers quoted in the writeup)

Cost model: only 3 of 29 trajectories carry token metrics. Per-step averages from
those 3 are extrapolated to every task by its step count (clearly an estimate).
Dollar figures use an ASSUMED Opus-class list price (USD/M tokens): uncached input
5.00, cached input 0.50, output 25.00 -- override with --price.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import statistics as st

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOM_SHORT = {"Structural engineering": "Str", "Civil engineering": "Civ",
             "Electrical engineering": "Elec", "Mechanical engineering": "Mech"}
DOM_COLOR = {"Str": "#d1495b", "Civ": "#edae49", "Elec": "#00798c", "Mech": "#30638e"}


def load(kit: pathlib.Path):
  y = (kit / "eval" / "dev_set.yaml").read_text()
  meta = {i: dict(title=t, dom=DOM_SHORT[d], grading=g) for i, t, d, g in re.findall(
      r"- id: (\S+)\n  title: (.*)\n  domain: (.*)\n  grading: (\S+)", y)}
  man = json.loads((ROOT / "artifacts" / "manifest.json").read_text())
  rows = []
  for tid, rec in man["tasks"].items():
    traj = json.loads((ROOT / "artifacts" / tid / "trajectory.json").read_text())
    fm = traj.get("final_metrics") or {}
    steps = traj["steps"]
    final = steps[-1]
    rows.append(dict(id=tid, reward=float(rec["reward"]), ended=rec["ended"],
                     n_files=len(rec["files"]), steps=len(steps),
                     prompt=fm.get("total_prompt_tokens"), out=fm.get("total_completion_tokens"),
                     cached=fm.get("total_cached_tokens"),
                     final_is_text=bool(final.get("message")) and not final.get("tool_calls"),
                     **meta[tid]))
  return man, rows


def classify(r):
  if r["reward"] == 0 and r["n_files"] == 0:
    return "ended mid-run, no deliverable"
  if r["reward"] == 0:
    return "deliverable rejected (all-or-nothing checks)"
  if r["reward"] < 0.4:
    return "low partial (<0.4)"
  if r["reward"] < 0.7:
    return "partial (0.4-0.7)"
  return "strong (>=0.7)"


def fig_arch(out):
  fig, ax = plt.subplots(figsize=(12, 5.2))
  ax.set_xlim(0, 12); ax.set_ylim(0, 5.2); ax.axis("off")

  def box(x, y, w, h, text, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=fc, ec="#333", lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=9.2, wrap=True)

  def arrow(x1, y1, x2, y2, label="", both=True):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="<|-|>" if both else "-|>",
                                 mutation_scale=12, lw=1.2, color="#444"))
    if label:
      ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.15, label, ha="center", fontsize=8, color="#444")

  ax.add_patch(FancyBboxPatch((2.3, 0.3), 4.6, 4.4, boxstyle="round,pad=0.05", fc="#f4f4f4", ec="#999", ls="--"))
  ax.text(4.6, 4.5, "serve container (2 CPU / 4 GB, no internet)", ha="center", fontsize=9, color="#555")
  box(0.1, 2.0, 1.8, 1.2, "PLE evaluator\n(task + 6 h deadline,\ncancel)", "#fde2e4")
  box(2.6, 3.1, 4.0, 1.0, "serve.py  (WebSocket, $PORT)\ntaskbridge.Session: usage, logs, done", "#e2ece9")
  box(2.6, 1.7, 4.0, 1.1, "harness.py -> Pi agent loop (headless)\nthinking=max, auto-retry, auto-compaction,\nstop 90 s before deadline -> always send done", "#dfe7fd")
  box(2.6, 0.5, 4.0, 0.9, "task-tools.ts: read / write / edit / bash\n+ MCP proxy (CAD, email, docs, sheets)", "#fff1c1")
  box(7.6, 0.4, 2.3, 1.6, "task container\n/app, /filesystem\npython, ifcopenshell,\nPDF/DOCX/XLSX tools", "#e9f5db")
  box(7.6, 2.3, 2.3, 1.1, "world MCP servers\n(OpenProject, mail,\nCAD viewer ...)", "#e9f5db")
  box(9.4, 3.9, 2.5, 1.0, "model proxy: claude-opus-5-5\n(Anthropic Messages)", "#f1e3f3")
  arrow(1.9, 2.6, 2.6, 3.5)
  ax.text(1.55, 3.45, "WS protocol", fontsize=8, color="#444")
  arrow(4.6, 3.1, 4.6, 2.8)
  arrow(4.6, 1.7, 4.6, 1.4)
  arrow(6.6, 0.95, 7.6, 1.2, "relay exec/fs")
  arrow(6.6, 1.1, 7.6, 2.8, "relay MCP")
  arrow(6.6, 2.5, 9.4, 4.3)
  ax.text(7.2, 3.85, "HTTPS (egress-proxied)", fontsize=8, color="#444", rotation=8)
  ax.set_title("Fig. 1  ple-hermes-opus architecture: Pi agent loop driving the task container through the taskbridge relay",
               fontsize=10.5)
  fig.tight_layout(); fig.savefig(out, dpi=160); plt.close(fig)


def fig_cost(rows, price, out):
  meas = [r for r in rows if r["prompt"]]
  per_step_p = sum(r["prompt"] for r in meas) / sum(r["steps"] for r in meas)
  per_step_o = sum(r["out"] for r in meas) / sum(r["steps"] for r in meas)
  cache_frac = sum(r["cached"] for r in meas) / sum(r["prompt"] for r in meas)
  pin, pcache, pout = price

  def usd(p, o, c):
    return ((p - c) * pin + c * pcache + o * pout) / 1e6

  for r in rows:
    if r["prompt"]:
      r["usd"], r["usd_measured"] = usd(r["prompt"], r["out"], r["cached"]), True
    else:
      p = r["steps"] * per_step_p
      r["usd"], r["usd_measured"] = usd(p, r["steps"] * per_step_o, p * cache_frac), False
  fig, axs = plt.subplots(1, 2, figsize=(12, 4.8))
  ax = axs[0]
  for d, c in DOM_COLOR.items():
    xs = [r["usd"] for r in rows if r["dom"] == d]
    ys = [r["reward"] for r in rows if r["dom"] == d]
    ax.scatter(xs, ys, c=c, label=d, s=46, edgecolor="k", lw=0.4)
  for r in rows:
    if r["usd_measured"]:
      ax.scatter([r["usd"]], [r["reward"]], s=150, facecolor="none", edgecolor="k", lw=1.3)
  ax.set_xlabel(f"est. model cost per task (USD, assumed ${pin}/{pcache}/{pout} per M in/cached/out)")
  ax.set_ylabel("dev reward (0-1)")
  ax.set_title("Per task (ringed = token counts measured)", fontsize=10)
  ax.legend(fontsize=8)
  # cumulative: mean score if each task were capped at k steps (tasks needing more score 0)
  ax = axs[1]
  ks = sorted({r["steps"] for r in rows})
  caps = list(range(20, max(ks) + 10, 5))
  mean_at = [sum(r["reward"] for r in rows if r["steps"] <= k) / len(rows) for k in caps]
  cost_at = [sum(r["usd"] for r in rows if r["steps"] <= k) + sum(usd(k * per_step_p, k * per_step_o, k * per_step_p * cache_frac)
             for r in rows if r["steps"] > k) for k in caps]
  cost_at = [c / len(rows) for c in cost_at]
  ax.plot(cost_at, mean_at, "-o", ms=3, color="#30638e")
  full = sum(r["reward"] for r in rows) / len(rows)
  ax.axhline(full, ls="--", color="gray"); ax.text(cost_at[0], full + 0.01, f"full run mean {full:.3f}", fontsize=8)
  ax.axhline(0.138, ls=":", color="#d1495b"); ax.text(cost_at[0], 0.145, "prize floor 0.138", fontsize=8, color="#d1495b")
  k90 = next(c for c, m in zip(cost_at, mean_at) if m >= 0.9 * full)
  ax.axvline(k90, ls=":", color="k"); ax.text(k90, 0.03, " 90% of score", fontsize=8)
  ax.set_xlabel("est. mean cost per task (USD) under a step cap")
  ax.set_ylabel("dev mean reward (29 tasks)")
  ax.set_title("Budget curve: tasks beyond the step cap count 0 (lower bound)", fontsize=10)
  fig.suptitle("Fig. 2  Score vs. cost, ple-hermes-opus on claude-opus-5-5 (29 dev tasks, 1 run)", fontsize=11)
  fig.tight_layout(); fig.savefig(out, dpi=160); plt.close(fig)
  return dict(per_step_prompt=per_step_p, per_step_out=per_step_o, cache_frac=cache_frac,
              mean_usd=st.mean(r["usd"] for r in rows), usd_at_90pct=k90,
              measured_tasks=[r["id"] for r in meas])


def fig_fail(rows, out):
  cats = ["strong (>=0.7)", "partial (0.4-0.7)", "low partial (<0.4)",
          "deliverable rejected (all-or-nothing checks)", "ended mid-run, no deliverable"]
  colors = ["#2a9d8f", "#8ab17d", "#e9c46a", "#f4a261", "#9b2226"]
  doms = ["Str", "Civ", "Elec", "Mech"]
  fig, axs = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1.1, 1]})
  ax = axs[0]
  left = [0] * 4
  for c, col in zip(cats, colors):
    vals = [sum(1 for r in rows if r["dom"] == d and r["cat"] == c) for d in doms]
    ax.barh(doms, vals, left=left, color=col, label=c, edgecolor="white")
    left = [a + b for a, b in zip(left, vals)]
  for i, d in enumerate(doms):
    rs = [r["reward"] for r in rows if r["dom"] == d]
    ax.text(left[i] + 0.15, i, f"mean {st.mean(rs):.2f} (n={len(rs)})", va="center", fontsize=8.5)
  ax.set_xlim(0, 12); ax.set_xlabel("number of dev tasks"); ax.invert_yaxis()
  ax.legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2); ax.set_title("Outcome by discipline", fontsize=10)
  ax = axs[1]
  rs = sorted(rows, key=lambda r: r["reward"])
  ax.barh([f'{r["id"]} [{r["grading"]}]' for r in rs], [r["reward"] for r in rs],
          color=[colors[cats.index(r["cat"])] for r in rs])
  ax.tick_params(axis="y", labelsize=6.5); ax.set_xlim(0, 1); ax.set_xlabel("dev reward")
  ax.set_title("Per task, sorted (grader type in brackets)", fontsize=10)
  fig.suptitle("Fig. 3  Failure breakdown on the 29 dev tasks (template reference run, mean reward "
               f"{st.mean(r['reward'] for r in rows):.3f})", fontsize=11)
  fig.tight_layout(); fig.savefig(out, dpi=160); plt.close(fig)


def cover(rows, out):
  fig = plt.figure(figsize=(16, 9)); fig.patch.set_facecolor("#14213d")
  ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_xlim(0, 16); ax.set_ylim(0, 9)
  rs = sorted(rows, key=lambda r: -r["reward"])
  for i, r in enumerate(rs):
    ax.add_patch(plt.Rectangle((1 + i * 0.48, 1.0), 0.36, 4.6 * r["reward"] + 0.03,
                               color=DOM_COLOR[r["dom"]], alpha=0.95))
  ax.text(1, 7.6, "ple-hermes-opus", color="white", fontsize=46, weight="bold")
  ax.text(1, 6.7, "Engineering agents fail on process, not physics: no early draft,\n"
          "silent stops, all-or-nothing deliverables", color="#fca311", fontsize=20, va="top")
  ax.text(1, 0.4, "29 PLE dev tasks · Pi agent loop · claude-opus-5-5 · bars = per-task reward "
          "(Str / Civ / Elec / Mech)", color="#e5e5e5", fontsize=14)
  fig.savefig(out, dpi=100, facecolor=fig.get_facecolor()); plt.close(fig)


def main():
  ap = argparse.ArgumentParser()
  ap.add_argument("--kit", default=str(ROOT.parent / "ple_kit"))
  ap.add_argument("--out", default=str(ROOT / "docs" / "figures"))
  ap.add_argument("--price", default="5,0.5,25", help="USD/M uncached-in,cached-in,out (assumed)")
  a = ap.parse_args()
  out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
  man, rows = load(pathlib.Path(a.kit))
  for r in rows:
    r["cat"] = classify(r)
  fig_arch(out / "fig1_architecture.png")
  cost = fig_cost(rows, tuple(float(x) for x in a.price.split(",")), out / "fig2_score_vs_cost.png")
  fig_fail(rows, out / "fig3_failure_breakdown.png")
  cover(rows, out / "cover.png")
  summ = dict(mean=st.mean(r["reward"] for r in rows), n=len(rows),
              by_domain={d: dict(n=sum(r["dom"] == d for r in rows),
                                 mean=st.mean(r["reward"] for r in rows if r["dom"] == d)) for d in DOM_COLOR},
              by_grading={g: dict(n=sum(r["grading"] == g for r in rows),
                                  mean=st.mean(r["reward"] for r in rows if r["grading"] == g))
                          for g in sorted({r["grading"] for r in rows})},
              categories={c: sorted(r["id"] for r in rows if r["cat"] == c) for c in {r["cat"] for r in rows}},
              steps=dict(mean=st.mean(r["steps"] for r in rows), min=min(r["steps"] for r in rows),
                         max=max(r["steps"] for r in rows)),
              corr_steps_reward=st.correlation([r["steps"] for r in rows], [r["reward"] for r in rows]),
              cost=cost, manifest_created=man["created"], manifest_commit=man["harness"]["commit"],
              tasks=[{k: r[k] for k in ("id", "dom", "grading", "reward", "steps", "usd", "usd_measured", "cat")}
                     for r in sorted(rows, key=lambda r: r["id"])])
  (out / "dev_summary.json").write_text(json.dumps(summ, indent=1))
  print(json.dumps({k: v for k, v in summ.items() if k != "tasks"}, indent=1))


if __name__ == "__main__":
  main()
