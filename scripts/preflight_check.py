#!/usr/bin/env python3
"""Pre-flight check for the PLE (physical-engineerings-last-exam) submission.

Validates the formal submission requirements from the Kaggle competition pages
(Submission Requirements / Evaluation / Rules) against this repository:

  1. Repo root contains: submission.yaml, serve.py, harness.py, LICENSE,
     README.md, unpacked artifacts/.
  2. submission.yaml parses, has exactly the allowed keys, a valid `name`,
     a `model_api` from the official google-cloud/* list, and install/serve
     commands using only the allowed {src}/{port} placeholders.
  3. LICENSE is Apache-2.0 or MIT.
  4. artifacts/ is an unpacked directory: <= 512 MiB, <= 10,000 files,
     no symlinks, no Git LFS pointers, and contains manifest.json.
  5. All Python files compile (syntax check).
  6. Git repo is initialized, everything is committed, and the 40-char HEAD
     SHA + GitHub URL placeholders for the Kaggle Writeup are recorded.

Exit code 0 = all checks passed. Run from anywhere:
    python3 scripts/preflight_check.py [repo_root]
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

# Official sponsored models (Kaggle Evaluation page, 11 models as of 2026-12).
GOOGLE_CLOUD_MODELS = {
    "google-cloud/gemini-4-carbon",
    "google-cloud/gemini-4-neon",
    "google-cloud/gemini-4-hydrogen",
    "google-cloud/gemini-4-argon",
    "google-cloud/gemini-3.8-flash",
    "google-cloud/gemini-3.1-pro-preview",
    "google-cloud/gemma-4-26b",
    "google-cloud/claude-opus-5-5",
    "google-cloud/gpt-oss-120b",
    "google-cloud/glm-5.2",
    "google-cloud/llama-4-maverick",
}
ALLOWED_KEYS = {"name", "model_api", "model_base_url", "install", "serve", "env"}
NAME_RE = re.compile(r"[a-z0-9][a-z0-9-]{1,38}")
MAX_ARTIFACT_BYTES = 512 * 1024 * 1024
MAX_ARTIFACT_FILES = 10_000
REQUIRED_FILES = [
    "submission.yaml", "serve.py", "harness.py", "LICENSE", "README.md",
]

problems: list[str] = []
notes: list[str] = []


def fail(msg: str) -> None:
    problems.append(msg)


def ok(msg: str) -> None:
    notes.append("OK  " + msg)


def parse_yaml_minimal(path: str) -> dict:
    """Parses the flat submission.yaml without external deps (PyYAML optional)."""
    try:
        import yaml  # type: ignore
        with open(path, encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        return data if isinstance(data, dict) else {}
    except ImportError:
        pass
    # Minimal fallback: top-level `key: value` and folded `>-` blocks.
    data: dict = {}
    key = None
    buf: list[str] = []
    def flush():
        nonlocal key, buf
        if key is not None:
            data[key] = " ".join(buf).strip() if buf else ""
        key, buf = None, []
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.rstrip("\n")
            if line.startswith("#") or not line.strip():
                continue
            m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
            if m and not line.startswith((" ", "\t")):
                flush()
                key = m.group(1)
                val = m.group(2).strip()
                if val in (">-", ">", "|-", "|"):
                    buf = []
                else:
                    data[key] = val
                    key = None
            elif key is not None and line.startswith((" ", "\t")):
                buf.append(line.strip())
        flush()
    return data


def main() -> int:
    # --- 1. required files -------------------------------------------------
    for rel in REQUIRED_FILES:
        if os.path.isfile(os.path.join(ROOT, rel)):
            ok(f"file present: {rel}")
        else:
            fail(f"missing required file: {rel}")
    art = os.path.join(ROOT, "artifacts")
    if os.path.isdir(art):
        ok("artifacts/ is an unpacked directory")
    else:
        fail("artifacts/ missing or not a directory (must be committed unpacked)")

    # --- 2. submission.yaml -------------------------------------------------
    spec_path = os.path.join(ROOT, "submission.yaml")
    if os.path.isfile(spec_path):
        spec = parse_yaml_minimal(spec_path)
        unknown = set(spec) - ALLOWED_KEYS
        if unknown:
            fail(f"submission.yaml unknown keys: {sorted(unknown)}")
        else:
            ok(f"submission.yaml keys: {sorted(spec)}")
        name = str(spec.get("name", ""))
        if NAME_RE.fullmatch(name):
            ok(f"name valid: {name}")
        else:
            fail(f"name invalid (2-39 chars a-z0-9-): {name!r}")
        model = str(spec.get("model_api", ""))
        if model in GOOGLE_CLOUD_MODELS:
            ok(f"model_api is an official sponsored model: {model}")
        else:
            fail(f"model_api not in official google-cloud/* list: {model!r}")
        for cmd_key in ("install", "serve"):
            cmd = str(spec.get(cmd_key, ""))
            if not cmd:
                fail(f"{cmd_key}: missing/empty")
                continue
            bad = [m for m in re.findall(r"(?<!\$)\{([a-z_]+)\}", cmd)
                   if m not in ("src", "port")]
            if bad:
                fail(f"{cmd_key}: unsupported placeholders {bad}")
            elif cmd_key == "serve" and "serve.py" not in cmd:
                fail("serve: does not reference serve.py")
            else:
                ok(f"{cmd_key}: {cmd[:120]}")
        env = spec.get("env", "")
        for reserved in ("PORT", "HOME", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
                         "NO_PROXY", "MODEL_API_KEY", "MODEL_BASE_URL",
                         "ANTHROPIC_API_KEY", "GEMINI_API_KEY"):
            if re.search(rf"^\s*{reserved}\s*:", env, re.M):
                fail(f"env: reserved variable {reserved} must not be set")

    # --- 3. license ----------------------------------------------------------
    lic = os.path.join(ROOT, "LICENSE")
    if os.path.isfile(lic):
        head = open(lic, encoding="utf-8", errors="replace").read(2000)
        if "Apache License" in head and "Version 2.0" in head:
            ok("LICENSE is Apache-2.0")
        elif "MIT License" in head or "Permission is hereby granted, free of charge" in head:
            ok("LICENSE is MIT")
        else:
            fail("LICENSE is neither Apache-2.0 nor MIT")

    # --- 4. artifacts limits --------------------------------------------------
    if os.path.isdir(art):
        total = 0
        nfiles = 0
        symlinks = 0
        lfs = 0
        for dirpath, _dirnames, filenames in os.walk(art):
            for fn in filenames:
                p = os.path.join(dirpath, fn)
                if os.path.islink(p):
                    symlinks += 1
                    continue
                nfiles += 1
                total += os.path.getsize(p)
                if os.path.getsize(p) < 200:
                    with open(p, "rb") as fh:
                        if fh.read(40).startswith(b"version https://git-lfs"):
                            lfs += 1
        if total > MAX_ARTIFACT_BYTES:
            fail(f"artifacts/ too big: {total/1024/1024:.1f} MiB > 512 MiB")
        else:
            ok(f"artifacts/ size {total/1024/1024:.1f} MiB <= 512 MiB")
        if nfiles > MAX_ARTIFACT_FILES:
            fail(f"artifacts/ too many files: {nfiles} > 10000")
        else:
            ok(f"artifacts/ file count {nfiles} <= 10000")
        if symlinks:
            fail(f"artifacts/ contains {symlinks} symlinks (forbidden)")
        else:
            ok("artifacts/ has no symlinks")
        if lfs:
            fail(f"artifacts/ contains {lfs} Git LFS pointer files (forbidden)")
        else:
            ok("artifacts/ has no Git LFS pointers")
        manifest = os.path.join(art, "manifest.json")
        if os.path.isfile(manifest):
            try:
                m = json.load(open(manifest, encoding="utf-8"))
                tasks = m.get("tasks", {})
                ok(f"artifacts/manifest.json valid, {len(tasks)} dev tasks recorded")
            except Exception as exc:  # noqa: BLE001
                fail(f"artifacts/manifest.json not valid JSON: {exc}")
        else:
            fail("artifacts/manifest.json missing (written by eval/run.py)")

    # --- 5. python syntax ------------------------------------------------------
    for rel in ("serve.py", "harness.py", "taskbridge.py"):
        p = os.path.join(ROOT, rel)
        if os.path.isfile(p):
            r = subprocess.run([sys.executable, "-m", "py_compile", p],
                               capture_output=True, text=True)
            if r.returncode == 0:
                ok(f"{rel} compiles")
            else:
                fail(f"{rel} syntax error: {r.stderr.strip()[:300]}")

    # --- 6. git state -----------------------------------------------------------
    def git(*args: str) -> str:
        r = subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""
    if git("rev-parse", "--is-inside-work-tree"):
        sha = git("rev-parse", "HEAD")
        if len(sha) == 40:
            ok(f"git HEAD commit SHA: {sha}  (put this at the top of the Kaggle Writeup)")
        else:
            fail("git repo has no commit yet (need 40-char HEAD SHA)")
        dirty = git("status", "--porcelain")
        if dirty:
            fail(f"uncommitted changes:\n{dirty[:500]}")
        else:
            ok("working tree clean (everything committed)")
        remote = git("remote", "get-url", "origin")
        if remote:
            ok(f"git remote origin: {remote}  (link this under Project Links on Kaggle)")
        else:
            fail("no git remote 'origin' configured (GitHub repo link required)")
    else:
        fail("not a git repository (git init + commit required)")

    print("=" * 72)
    print(f"PLE pre-flight check — repo root: {ROOT}")
    print("=" * 72)
    for n in notes:
        print(n)
    if problems:
        print("-" * 72)
        for p in problems:
            print("FAIL " + p)
        print("-" * 72)
        print(f"RESULT: {len(problems)} problem(s) — NOT submittable yet")
        return 1
    print("-" * 72)
    print("RESULT: all formal checks passed — repo is submittable in shape")
    print("Still required on Kaggle: Writeup (<=2000 words, 5 rubric criteria, "
          "3 figures, cover image), Project Links with repo URL + commit SHA, Submit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
