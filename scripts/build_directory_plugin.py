"""
Build `plugin/`: the script-free edition of the plugin for Claude's plugin directory.

The directory accepts only Markdown, text, JSON and YAML from organizations that are
not Verified, and its policy check refuses images and fonts the plugin does not need (the listing
icon included), so the repository root (Python, SQL, CSV seeds) cannot be submitted as it is.
This script copies the skills, prompts and reference documents into `plugin/`, rewrites every
instruction that runs a script into one that points at the written rules in
`plugin/skills/customer-360/references/by-hand.md`, and exports the default catalogs as JSON.

    python scripts/build_directory_plugin.py           # rebuild plugin/
    python scripts/build_directory_plugin.py --check   # fail if plugin/ is stale or breaks a directory rule

Everything in `plugin/` is generated except the files in HAND_MAINTAINED. Edit the sources at
the repository root, then rebuild. Submit the folder `plugin` as the plugin path.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Dict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "plugin"

from src.catalogs import CATALOGS  # noqa: E402

# Written for the directory edition and kept in plugin/ itself. plugin.json's version is synced.
HAND_MAINTAINED = {
    ".claude-plugin/plugin.json",
    "README.md",
    "PRIVACY.md",
    "skills/customer-360/references/by-hand.md",
}

COPY_AS_IS = [
    "LICENSE",
    "config/health_weights.json",
    "examples/sample_customer_360.json",
    "src/schemas/customer_360.json",
    "src/schemas/playbook_action.json",
    "skills/humanizer/LICENSE",
]
REFERENCE_DOCS = [
    "CONNECTORS.md",
    "docs/02_METRICS_TAXONOMY.md",
    "docs/03_PLAYBOOKS_MASTER_INDEX.md",
    "playbooks/enterprise_at_risk_turnaround.md",
    "playbooks/low_touch_digital_expansion.md",
]

BY_HAND = "${CLAUDE_PLUGIN_ROOT}/skills/customer-360/references/by-hand.md"
CATALOG_FILE = "${CLAUDE_PLUGIN_ROOT}/config/default_catalogs.json"
REPO_URL = "https://github.com/kyle-olmstead/cs-claude-engine"

BANNER = (
    "> This copy ships with the script-free edition of the plugin. Paths under `src/` (other than\n"
    "> `src/schemas/`), `dbt/`, `scripts/` and `tests/`, and any command that runs them, belong to the\n"
    f"> full repository at {REPO_URL}. In Claude, ask for a playbook by name and the\n"
    "> matching skill runs it.\n"
)

CATALOG_KEYS = {
    "DEFAULT_BENCHMARKS": "benchmarks",
    "DEFAULT_VALUE_MILESTONES": "value_milestones",
    "DEFAULT_FEATURE_CATALOG": "feature_catalog",
    "DEFAULT_PRICING_CATALOG": "pricing",
    "DEFAULT_ROI_INPUTS": "roi_inputs",
}

# Exact replacements per file. Each `old` must occur, so a change to a source skill that would
# leave a script instruction in the directory edition fails the build instead of slipping through.
REPLACEMENTS: Dict[str, list] = {
    "skills/customer-360/SKILL.md": [
        ("""Write the document, then run:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/src/validate.py c360 cs-engine/accounts/<account_id>/customer_360.json
python3 ${CLAUDE_PLUGIN_ROOT}/src/models/health_score.py cs-engine/accounts/<account_id>/customer_360.json --json
```

Fix validation errors (they name the path) and re-run. Merge the scorer's `score`, `band`,
`trend_adjustment`, `components[]`, and `overrides_applied[]` back into the document's `health`
block. If `health.mart_score` came from a warehouse mart and the scorer disagrees by more than
0.5, report the drift; do not average them.

If Python is not available in the session, compute the score by hand from
`docs/02_METRICS_TAXONOMY.md` §B1 (the normalizers are tabulated there), show the arithmetic,
and set `data_quality_flags: ["health_scored_manually"]`.""",
         f"""Write the document, then check it and score it by following
`{BY_HAND}`: section 1 for the
document check and section 2 for the health score. Fix each problem the check finds and check
again. Show the arithmetic for each component, then write `score`, `band`, `coverage`,
`trend_adjustment`, `raw_weighted_sum`, `components[]` and `overrides_applied[]` into the
document's `health` block and add `health_scored_manually` to `data_quality_flags`. If
`health.mart_score` came from a warehouse mart and your score disagrees by more than 0.5, report
the drift; do not average them."""),
        ("a plain table from the scorer's `explain()` output, one row per", "a plain table from the component arithmetic, one row per"),
        ("(check with\n   `python3 ${CLAUDE_PLUGIN_ROOT}/src/orchestrator.py --input <file> --triggers-only`)",
         f"(check which\n   playbooks apply with section 4 of `{BY_HAND}`)"),
    ],
    "skills/customer-360/references/playbook-protocol.md": [
        ("""Validate:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/src/validate.py action cs-engine/accounts/<account_id>/<file>.action.json --c360 cs-engine/accounts/<account_id>/customer_360.json
```

The validator checks the schema;""",
         f"""Validate the action against the Customer 360 by following section 3 of `{BY_HAND}`.

The check covers the schema;"""),
        ("Fix what it reports and re-validate. Without Python, check these by hand and say explicitly that validation was manual.",
         "Fix what it finds and check again. Say in the details that validation was done by hand."),
    ],
    "skills/customer-360/references/field-sources.md": [
        ("Computed by `src/models/health_score.py` after all other blocks exist.", f"Computed per section 2 of `{BY_HAND}` after all other blocks exist."),
        ("| scorer output |", "| the health score arithmetic |"),
        ("Segment defaults from `src/orchestrator.py::DEFAULT_BENCHMARKS`", f"Segment defaults from `benchmarks` in `{CATALOG_FILE}`"),
        ("else from the plugin default catalog in `src/catalogs.py::DEFAULT_FEATURE_CATALOG` (`is_core: true`)", f"else from `feature_catalog` in `{CATALOG_FILE}` (`is_core: true`)"),
        (". Use `src/models/metrics_calculator.py::champion_risk_index` when Python is available", ""),
        (" (`metrics_calculator.multithreading_depth`)", ""),
    ],
    "skills/cs-setup/SKILL.md": [
        ("""Run the bundled sample through the deterministic scorer and show the result:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/src/models/health_score.py ${CLAUDE_PLUGIN_ROOT}/examples/sample_customer_360.json
```

If Python is unavailable in this session, read `${CLAUDE_PLUGIN_ROOT}/examples/sample_customer_360.json`
and explain the health score from its `health.components` instead. Either way, present it the way""",
         """Read `${CLAUDE_PLUGIN_ROOT}/examples/sample_customer_360.json` and explain the health score
from its `health.components`. Present it the way"""),
    ],
    "skills/book-review/SKILL.md": [
        ("""Score and evaluate triggers on these:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/src/orchestrator.py --input cs-engine/accounts/ --triggers-only --out cs-engine/runs/<today>
```

(`--input` accepts a directory; it reads every `customer_360.json` beneath it.) This pass is seconds, not minutes.""",
         f"""Score each one per section 2 of `{BY_HAND}` and find which playbooks apply per section 4. Keep the working for each account under `cs-engine/runs/<today>/`."""),
        ("Compute with `src/models/metrics_calculator.py` (or by hand):", "Compute by hand:"),
        ("Without Python, score and evaluate by hand using `docs/02_METRICS_TAXONOMY.md` §B1 and\n`docs/03_PLAYBOOKS_MASTER_INDEX.md` §H, and say so.", "Say in the digest's details that the scores were worked by hand."),
    ],
    "skills/retention-report/SKILL.md": [
        ("""build two ARR snapshots (t0, t1) per account with segment, write them as JSON, and run:
   ```bash
   python3 - <<'EOF'
   # see src/models/metrics_calculator.py::cohort_retention_by_segment for the exact call
   EOF
   ```
   (Write a short script to the working folder that loads the snapshots into `ARRSnapshot` objects and prints `cohort_retention_by_segment(...)`; keep the script with the run's outputs.)""",
         """build two ARR snapshots (t0, t1) per account with segment, write them as JSON to the working folder, and apply the cohort formulas in `docs/02_METRICS_TAXONOMY.md` §A1 to §A3 to them, per segment."""),
        ("| Ask | Function (`src/models/metrics_calculator.py`) | Needs |", "| Ask | Formula (`docs/02_METRICS_TAXONOMY.md`) | Needs |"),
        ("`cohort_retention_by_segment(t0, t1, ...)`", "§A1 to §A3"),
        ("`expansion_pipeline_velocity(opps, as_of, remaining_quota)`", "§A4"),
        ("`arr_per_csm(accounts, segment_targets)`", "§D1"),
        ("`customer_retention_cost(total_cs_cost, customers, grr, start_arr)`", "§D2"),
        ("`ltv_cac(arpa, gross_margin, grr_ttm, cac)`", "§D3"),
        ("`qbr_completion_velocity(qbrs)`", "§D4"),
        ("Run the functions with Python when available (write the input JSON and a five-line script into `cs-engine/runs/<today>/`); otherwise compute by hand and show the arithmetic.",
         f"Compute each one by hand as section 5 of `{BY_HAND}` describes, save the input JSON in `cs-engine/runs/<today>/`, and show the arithmetic."),
    ],
}

_PY_BLOCK = re.compile(r"```bash\n(?:(?!```).)*?python(?:(?!```).)*?```\n", re.DOTALL)
_DEFAULT_REF = re.compile(r"(?:the )?plugin default `(DEFAULT_[A-Z_]+)`(?: in `\$\{CLAUDE_PLUGIN_ROOT\}/src/orchestrator\.py`)?")
_PROMPT_PATH = re.compile(r"(prompts/[a-z_]+/[a-z_]+)\.prompt\b")


def _skill_text(rel: str, text: str) -> str:
    for old, new in REPLACEMENTS.get(rel, []):
        if old not in text:
            raise SystemExit(f"build_directory_plugin: expected text not found in {rel}:\n{old[:120]}...")
        text = text.replace(old, new)
    text = _DEFAULT_REF.sub(lambda m: f"the default `{CATALOG_KEYS[m.group(1)]}` in `{CATALOG_FILE}`", text)
    return _PROMPT_PATH.sub(r"\1.prompt.md", text)


def _reference_doc(text: str) -> str:
    text = _PY_BLOCK.sub("In Claude, ask for this playbook by name; the matching skill runs it.\n", text)
    head, sep, rest = text.partition("\n")
    return head + sep + "\n" + BANNER + rest


def build() -> Dict[str, bytes]:
    files: Dict[str, bytes] = {}
    for rel in COPY_AS_IS:
        files[rel] = (ROOT / rel).read_bytes()
    for rel in REFERENCE_DOCS:
        files[rel] = _reference_doc((ROOT / rel).read_text(encoding="utf-8")).encode()
    for p in sorted((ROOT / "skills").rglob("*.md")):
        rel = p.relative_to(ROOT).as_posix()
        files[rel] = _skill_text(rel, p.read_text(encoding="utf-8")).encode()
    for p in sorted((ROOT / "prompts").rglob("*.prompt")):
        rel = p.relative_to(ROOT).as_posix() + ".md"
        files[rel] = p.read_text(encoding="utf-8").encode()
    catalogs = {"_note": "Placeholders, generated from src/catalogs.py. Replace with your own values; never quote these to a customer.", **CATALOGS}
    files["config/default_catalogs.json"] = (json.dumps(catalogs, indent=2, ensure_ascii=False) + "\n").encode()
    clash = HAND_MAINTAINED & set(files)
    if clash:
        raise SystemExit(f"build_directory_plugin: generated file would overwrite a hand-maintained one: {sorted(clash)}")
    return files


def _synced_manifest() -> bytes:
    root_version = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]
    path = OUT / ".claude-plugin/plugin.json"
    manifest = json.loads(path.read_text())
    manifest["version"] = root_version
    return (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode()


# What the directory refuses from an organization that is not Verified, as far as a file check can tell.
_ALLOWED_SUFFIXES = {".md", ".json"}
_SCRIPT_TEXT = re.compile(r"[Pp]ython|metrics_calculator|pip install|\bcurl\b|\bwget\b|git clone|_API_KEY|_TOKEN|src/(?!schemas/)[a-z_/]+\.py")
# Reference documents keep their mentions of the full repository (the banner explains them), and the
# two hand-written files name Python only to say this edition has none.
_SCRIPT_TEXT_EXEMPT = ("docs/", "playbooks/", "CONNECTORS.md", "skills/customer-360/references/tools/", "skills/humanizer/",
                       "README.md", "PRIVACY.md", "skills/customer-360/references/by-hand.md")


def lint() -> list:
    problems = []
    paths = [p for p in OUT.rglob("*") if p.is_file()]
    if len(paths) > 512:
        problems.append(f"{len(paths)} files; the directory holds anything over 512 for a reviewer")
    for p in paths:
        rel = p.relative_to(OUT).as_posix()
        data = p.read_bytes()
        if p.suffix not in _ALLOWED_SUFFIXES and p.name != "LICENSE":
            problems.append(f"{rel}: file type the directory refuses")
        if data.startswith(b"#!"):
            problems.append(f"{rel}: starts with #!")
        if len(data) > 256 * 1024:
            problems.append(f"{rel}: over 256 KiB")
        if p.suffix == ".md" and not rel.startswith(_SCRIPT_TEXT_EXEMPT):
            for m in _SCRIPT_TEXT.finditer(data.decode()):
                problems.append(f"{rel}: mentions a script, install or credential ({m.group(0)!r})")
        if p.suffix == ".md":
            for ref in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([A-Za-z0-9_./-]+)", data.decode()):
                ref = ref.rstrip(".")
                if not (OUT / ref).exists():
                    problems.append(f"{rel}: points at ${{CLAUDE_PLUGIN_ROOT}}/{ref}, which is not in plugin/")
    for rel in HAND_MAINTAINED:
        if not (OUT / rel).exists():
            problems.append(f"{rel}: hand-maintained file is missing")
    return problems


def main(argv: list) -> int:
    check = "--check" in argv
    files = build()
    files[".claude-plugin/plugin.json"] = _synced_manifest()
    expected = set(files) | HAND_MAINTAINED
    stale = []
    for rel, data in files.items():
        path = OUT / rel
        if not path.exists() or path.read_bytes() != data:
            stale.append(rel)
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.relative_to(OUT).as_posix() not in expected:
            stale.append(p.relative_to(OUT).as_posix() + " (not generated; remove)")
            if not check:
                p.unlink()
    problems = lint()
    if check and stale:
        print("plugin/ is out of date; run `python scripts/build_directory_plugin.py`:\n  " + "\n  ".join(stale))
    for line in problems:
        print("directory rule: " + line)
    if not check:
        print(f"plugin/: {len(expected)} files, {len(stale)} written or removed")
    return 1 if problems or (check and stale) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
