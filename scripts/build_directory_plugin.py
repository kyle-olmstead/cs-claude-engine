"""
Build `plugin/`: the script-free edition of the plugin for Claude's plugin directory.

The directory accepts only Markdown, text, JSON and YAML from organizations that are
not Verified, and its policy check refuses images and fonts the plugin does not need (the listing
icon included), so the repository root (Python, SQL, CSV seeds) cannot be submitted as it is.
This script copies the skills, prompts and reference documents into `plugin/`, rewrites every
instruction that runs a script into one that points at the written rules in
`plugin/skills/customer-360/references/by-hand.md`, and exports the default catalogs as JSON.

The directory also takes at most 500 KiB of text per plugin from organizations that are not
Verified, and the per-tool field maps alone are about 370 KiB. So the maps go into a second
folder, `plugin-tool-maps/`, the companion plugin `cs-engine-tool-maps`, and `plugin/` points at
that plugin's `tool-maps` skill wherever the full repository points at the maps' folder.

The directory's policy check also matches words. Outside the top-level README and LICENSE it
refuses web addresses, bare domains and email addresses, the word "install", `$NAME` variables,
`--option` flags and the names of settings files. REPLACEMENTS rewords each such passage for the
two folders, the maps' "Sources" sections (lists of vendor URLs) stay in the full repository only,
and lint() fails the build if any such text is left.

    python scripts/build_directory_plugin.py           # rebuild plugin/ and plugin-tool-maps/
    python scripts/build_directory_plugin.py --check   # fail if either is stale or breaks a directory rule

Everything in the two folders is generated except the files in HAND_MAINTAINED and
MAPS_HAND_MAINTAINED. Edit the sources at the repository root, then rebuild. Submit `plugin` and
`plugin-tool-maps` as the plugin paths of two submissions.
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
MAPS_OUT = ROOT / "plugin-tool-maps"
MAPS_PLUGIN = "cs-engine-tool-maps"
MAPS_SRC = "skills/customer-360/references/tools/"
MAPS_DST = "skills/tool-maps/references/"

from src.catalogs import CATALOGS  # noqa: E402

# Written for the directory edition and kept in plugin/ itself. plugin.json's version is synced.
HAND_MAINTAINED = {
    ".claude-plugin/plugin.json",
    "README.md",
    "PRIVACY.md",
    "skills/customer-360/references/by-hand.md",
}

# The same for the companion plugin that carries the per-tool maps.
MAPS_HAND_MAINTAINED = {
    ".claude-plugin/plugin.json",
    "README.md",
    "PRIVACY.md",
    "skills/tool-maps/SKILL.md",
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
    "> full repository, which this plugin's README links to. In Claude, ask for a playbook by name and\n"
    "> the matching skill runs it.\n"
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
        ("""tool that has its own map in
`${CLAUDE_PLUGIN_ROOT}/skills/customer-360/references/tools/` (for example `intercom.md`,
`amplitude.md`, `stripe.md`), read that map for the block:""",
         f"""tool that has its own map in the
companion plugin `{MAPS_PLUGIN}` (for example Intercom, Amplitude or Stripe) and this session
has that plugin, load its `tool-maps` skill and read that map for the block:"""),
        ("The tool map wins over the generic rule where they differ.",
         "The tool map wins over the generic rule where they differ. Without the companion plugin, use the generic rule."),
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
        ("has its own map in `tools/` beside this file (", f"has its own map in the companion plugin `{MAPS_PLUGIN}` ("),
        ("is `tools/gainsight.md` in this folder.", f"is `gainsight.md` in the companion plugin `{MAPS_PLUGIN}`."),
        ("Computed by `src/models/health_score.py` after all other blocks exist.", f"Computed per section 2 of `{BY_HAND}` after all other blocks exist."),
        ("| scorer output |", "| the health score arithmetic |"),
        ("Segment defaults from `src/orchestrator.py::DEFAULT_BENCHMARKS`", f"Segment defaults from `benchmarks` in `{CATALOG_FILE}`"),
        ("else from the plugin default catalog in `src/catalogs.py::DEFAULT_FEATURE_CATALOG` (`is_core: true`)", f"else from `feature_catalog` in `{CATALOG_FILE}` (`is_core: true`)"),
        (". Use `src/models/metrics_calculator.py::champion_risk_index` when Python is available", ""),
        (" (`metrics_calculator.multithreading_depth`)", ""),
    ],
    "skills/cs-setup/SKILL.md": [
        ("""For every connected tool that has a map in `${CLAUDE_PLUGIN_ROOT}/skills/customer-360/references/tools/`,
run the read""",
         f"""The per-tool maps ship in the companion plugin `{MAPS_PLUGIN}`. If this session does not
have it, say once that adding it brings a map for each of the tools it covers, skip this step,
and go on with the generic rules. If the session has it, load its `tool-maps` skill, and for
every connected tool that has a map there, run the read"""),
        ("proves the install by scoring a", "proves the setup by scoring a"),
        ("## Step 5: Prove the install", "## Step 5: Prove the setup"),
        ("no credentials, no customer data", "no sign-in details, no customer data"),
        ("- Never ask the user for API keys or tokens.", "- Never ask the user for a key or a sign-in to any tool."),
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
    "CONNECTORS.md": [
        ("The tools linked in the matrix have their own map in `skills/customer-360/references/tools/`:",
         f"Most other tools in that column of the matrix have their own map in the companion plugin `{MAPS_PLUGIN}` (its `tool-maps` skill lists them):"),
        ("**At install time**", "**When the plugin is added**"),
        ("Nothing requires an API key beyond", "Nothing requires access beyond"),
    ],
    "docs/02_METRICS_TAXONOMY.md": [
        ("the installed base is shrinking", "the existing customer base is shrinking"),
        ("(`dbt_project.yml` `vars.health_weights`, mirrored in", "(the dbt project's `vars.health_weights`, mirrored in"),
    ],
    "playbooks/enterprise_at_risk_turnaround.md": [
        ("(`--playbook PB-RET-01`)", "(playbook PB-RET-01)"),
        ("re-run with `--playbook PB-RET-01`", "re-run playbook PB-RET-01"),
    ],
    "skills/humanizer/SKILL.md": [
        ('["Signs of AI writing"](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing)', '"Signs of AI writing" page'),
        ("Most editors auto-curl, so", "Most editors convert them to curly quotes by themselves, so"),
    ],
    "prompts/core/sentiment_analyzer.prompt": [
        ('  "$schema": "https://json-schema.org/draft/2020-12/schema",\n', ""),
    ],
    MAPS_SRC + "bigquery.md": [("- Server URL `https://bigquery.googleapis.com/mcp`, sign-in", "- Google's BigQuery MCP server, sign-in")],
    MAPS_SRC + "chargebee.md": [("those need an API key.", "those need a key-based connection.")],
    MAPS_SRC + "fathom.md": [("(gmail.com, outlook.com and similar)", "(Gmail, Outlook and similar)")],
    MAPS_SRC + "fireflies.md": [
        ("(gmail.com, outlook.com and similar)", "(Gmail, Outlook and similar)"),
        ("MCP reference on docs.fireflies.ai lists", "MCP reference on its docs site lists"),
        ("says an API key reaches", "says a personal key reaches"),
    ],
    MAPS_SRC + "gainsight.md": [("own Gainsight credentials through OAuth", "own Gainsight sign-in through OAuth")],
    MAPS_SRC + "gmail.md": [
        ("(gmail.com, outlook.com and similar)", "(Gmail, Outlook and similar)"),
        ("`{from:ana@acme.com to:ana@acme.com cc:ana@acme.com from:li@acme.com to:li@acme.com cc:li@acme.com} newer_than:180d`.",
         "`{from:<a> to:<a> cc:<a> from:<b> to:<b> cc:<b>} newer_than:180d`, where `<a>` and `<b>` are two contacts' addresses."),
        ("with the connector installed.", "with the connector connected."),
    ],
    MAPS_SRC + "google-drive.md": [("with the connector installed.", "with the connector connected.")],
    MAPS_SRC + "microsoft-365.md": [(" at `https://microsoft365.mcp.claude.com/mcp`.", ".")],
    MAPS_SRC + "notion.md": [(", made by Notion, at `https://mcp.notion.com/mcp`:", ", made by Notion:")],
    MAPS_SRC + "pendo.md": [
        ("The install script passes", "The Pendo snippet passes"),
        ("If the install never passes", "If the snippet never passes"),
        ("(no Account IDs in install; usage_unavailable)", "(no Account IDs in snippet; usage_unavailable)"),
        ("if the install started passing", "if the snippet started passing"),
    ],
    MAPS_SRC + "slack.md": [
        (", made by Slack, at `https://mcp.slack.com/mcp`.", ", made by Slack."),
        ("with the connector installed.", "with the connector connected."),
    ],
    MAPS_SRC + "snowflake.md": [
        ("redirect URI `https://claude.ai/api/mcp/auth_callback`,", "the redirect URI Claude shows when the connector is added,"),
    ],
    MAPS_SRC + "stripe.md": [
        ("a free-mail domain such as gmail.com.", "a free-mail domain such as Gmail's."),
        ("(an account id, not a secret)", "(an account id, nothing private)"),
    ],
    MAPS_SRC + "databricks.md": [
        ("(the descriptions in `dbt/models/marts/schema.yml` and the field map below)", "(the descriptions in the dbt project's marts schema file and the field map below)"),
    ],
    MAPS_SRC + "zoho-desk.md": [
        ("Strip the protocol and `www.` first.", "Strip the protocol and a leading `www` label first."),
        ("(for example desk.zoho.com, desk.zoho.eu, desk.zoho.in, desk.zoho.com.cn)", "(for example the US, EU, India and China ones)"),
    ],
    MAPS_SRC + "zoominfo.md": [
        ("(GTM.ai self-serve or Enterprise)", "(GTM self-serve or Enterprise)"),
        ("(gtm.ai MCP docs) or 25 (docs.zoominfo.com MCP tools page and the API)", "(its GTM MCP docs) or 25 (its developer docs' MCP tools page and the API)"),
    ],
}

SOURCES_NOTE = (
    "## Sources\n\nThe vendor pages this map was written from are listed in the copy of this map in the full\n"
    "repository, which this plugin's README links to.\n"
)
_HOST_URL = re.compile(r"`https://<([a-z_-]+)>(/[^`]*)`")
_MAP_LINK = re.compile(r"\[([^\]]+)\]\(" + re.escape(MAPS_SRC) + r"[a-z0-9-]+\.md\)")
_SCHEMA_URL_LINE = re.compile(r'^\s*"\$(?:schema|id)": "[^"]*",\n', re.MULTILINE)

_PY_BLOCK = re.compile(r"```bash\n(?:(?!```).)*?python(?:(?!```).)*?```\n", re.DOTALL)
_DEFAULT_REF = re.compile(r"(?:the )?plugin default `(DEFAULT_[A-Z_]+)`(?: in `\$\{CLAUDE_PLUGIN_ROOT\}/src/orchestrator\.py`)?")
_PROMPT_PATH = re.compile(r"(prompts/[a-z_]+/[a-z_]+)\.prompt\b")


def _replace(rel: str, text: str) -> str:
    for old, new in REPLACEMENTS.get(rel, []):
        if old not in text:
            raise SystemExit(f"build_directory_plugin: expected text not found in {rel}:\n{old[:120]}...")
        text = text.replace(old, new)
    # A product name that reads as a bare domain to the policy check.
    return text.replace("Apollo.io", "Apollo")


def _map_text(rel: str, text: str) -> str:
    """A tool map without its list of vendor URLs, and with host-relative paths for endpoints."""
    head, sep, _ = text.partition("\n## Sources\n")
    if not sep:
        raise SystemExit(f"build_directory_plugin: no Sources section in {rel}")
    return _HOST_URL.sub(r"`\2` on the `<\1>` host", head + "\n" + SOURCES_NOTE)


def _skill_text(rel: str, text: str) -> str:
    text = _replace(rel, text)
    text = _DEFAULT_REF.sub(lambda m: f"the default `{CATALOG_KEYS[m.group(1)]}` in `{CATALOG_FILE}`", text)
    return _PROMPT_PATH.sub(r"\1.prompt.md", text)


def _reference_doc(text: str) -> str:
    text = _PY_BLOCK.sub("In Claude, ask for this playbook by name; the matching skill runs it.\n", text)
    head, sep, rest = text.partition("\n")
    return head + sep + "\n" + BANNER + rest


def build() -> tuple:
    """Return the generated files of plugin/ and of plugin-tool-maps/."""
    files: Dict[str, bytes] = {}
    maps: Dict[str, bytes] = {"LICENSE": (ROOT / "LICENSE").read_bytes()}
    for rel in COPY_AS_IS:
        data = (ROOT / rel).read_bytes()
        if rel.startswith("src/schemas/"):
            # "$schema" and "$id" are a variable-looking name and a web address to the policy check.
            data = _SCHEMA_URL_LINE.sub("", data.decode()).encode()
        files[rel] = data
    for rel in REFERENCE_DOCS:
        # The maps are not in plugin/, so a link to one becomes the tool's plain name.
        text = _MAP_LINK.sub(r"\1", _replace(rel, _reference_doc((ROOT / rel).read_text(encoding="utf-8"))))
        files[rel] = text.encode()
    for p in sorted((ROOT / "skills").rglob("*.md")):
        rel = p.relative_to(ROOT).as_posix()
        text = _skill_text(rel, p.read_text(encoding="utf-8"))
        if rel.startswith(MAPS_SRC):
            maps[MAPS_DST + rel[len(MAPS_SRC):]] = _map_text(rel, text).encode()
        else:
            files[rel] = text.encode()
    for p in sorted((ROOT / "prompts").rglob("*.prompt")):
        src = p.relative_to(ROOT).as_posix()
        files[src + ".md"] = _replace(src, p.read_text(encoding="utf-8")).encode()
    catalogs = {"_note": "Placeholders, generated from src/catalogs.py. Replace with your own values; never quote these to a customer.", **CATALOGS}
    files["config/default_catalogs.json"] = (json.dumps(catalogs, indent=2, ensure_ascii=False) + "\n").encode()
    clash = (HAND_MAINTAINED & set(files)) | (MAPS_HAND_MAINTAINED & set(maps))
    if clash:
        raise SystemExit(f"build_directory_plugin: generated file would overwrite a hand-maintained one: {sorted(clash)}")
    return files, maps


def _synced_manifest(out: Path) -> bytes:
    root_version = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]
    path = out / ".claude-plugin/plugin.json"
    manifest = json.loads(path.read_text())
    manifest["version"] = root_version
    return (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode()


# What the directory refuses from an organization that is not Verified, as far as a file check can tell.
_ALLOWED_SUFFIXES = {".md", ".json"}
_SCRIPT_TEXT = re.compile(r"[Pp]ython|metrics_calculator|pip install|\bcurl\b|\bwget\b|git clone|_API_KEY|_TOKEN|src/(?!schemas/)[a-z_/]+\.py")
# Reference documents keep their mentions of the full repository (the banner explains them), and the
# two hand-written files name Python only to say this edition has none.
_SCRIPT_TEXT_EXEMPT = ("docs/", "playbooks/", "CONNECTORS.md", MAPS_DST, "skills/humanizer/",
                       "README.md", "PRIVACY.md", "skills/customer-360/references/by-hand.md")


_MAX_TEXT_BYTES = 500 * 1024

# Text the directory's policy check refuses outside the top-level README and LICENSE. It matches
# words, so this does too. PostHog and Mixpanel name their own properties with a leading "$".
_POLICY_TEXT = {
    "web address": re.compile(r"https?://|\bwww\."),
    "bare domain": re.compile(r"(?<![\w/@.-])(?:[a-z0-9-]+\.)+(?:com|io|ai|org|net|dev|app|co|eu|in|cn)\b(?![\w/])", re.IGNORECASE),
    "email address": re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}"),
    "the word install": re.compile(r"\binstall", re.IGNORECASE),
    "$ variable": re.compile(r"\$\{?[A-Za-z_]\w*"),
    "-- option": re.compile(r"(?<![-\w|])--[a-z][\w-]*"),
    "settings file name": re.compile(r"\.mcp\.json|settings(?:\.local)?\.json|\.ya?ml\b|\.toml\b|\.env\b|CLAUDE\.md|AGENTS\.md"),
    "package manager or shell command": re.compile(r"\b(?:npm|npx|pip3?|uvx|brew|curl|wget|sudo|git clone)\b"),
}
_POLICY_EXEMPT_FILES = {"README.md", "LICENSE"}
_VENDOR_DOLLAR_NAMES = (MAPS_DST + "posthog.md", MAPS_DST + "mixpanel.md")
_LINK_FIELDS = re.compile(r'"(?:homepage|repository|url|privacyPolicyUrl)": "[^"]*"')


def _policy_problems(rel: str, text: str) -> list:
    if rel in _POLICY_EXEMPT_FILES:
        return []
    if rel == ".claude-plugin/plugin.json":
        text = _LINK_FIELDS.sub("", text)
    text = text.replace("${CLAUDE_PLUGIN_ROOT}", "")
    found = []
    for label, pattern in _POLICY_TEXT.items():
        if label == "$ variable" and rel in _VENDOR_DOLLAR_NAMES:
            continue
        hits = sorted({m.group(0) for m in pattern.finditer(text)})
        if hits:
            found.append(f"{rel}: {label} the directory's policy check refuses ({', '.join(hits[:4])})")
    return found


def lint(out: Path, hand_maintained: set) -> list:
    problems = []
    paths = [p for p in out.rglob("*") if p.is_file()]
    if len(paths) > 512:
        problems.append(f"{len(paths)} files; the directory holds anything over 512 for a reviewer")
    total = sum(p.stat().st_size for p in paths)
    if total > _MAX_TEXT_BYTES:
        problems.append(f"{total / 1024:.0f} KiB of text; the directory refuses over 500 KiB from an organization that is not Verified")
    for p in paths:
        rel = p.relative_to(out).as_posix()
        data = p.read_bytes()
        if p.suffix not in _ALLOWED_SUFFIXES and p.name != "LICENSE":
            problems.append(f"{rel}: file type the directory refuses")
        if data.startswith(b"#!"):
            problems.append(f"{rel}: starts with #!")
        if len(data) > 256 * 1024:
            problems.append(f"{rel}: over 256 KiB")
        problems += _policy_problems(rel, data.decode())
        if p.suffix == ".md" and not rel.startswith(_SCRIPT_TEXT_EXEMPT):
            for m in _SCRIPT_TEXT.finditer(data.decode()):
                problems.append(f"{rel}: mentions a script, install or credential ({m.group(0)!r})")
        if p.suffix == ".md":
            for ref in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([A-Za-z0-9_./-]+)", data.decode()):
                ref = ref.rstrip(".")
                if not (out / ref).exists():
                    problems.append(f"{rel}: points at ${{CLAUDE_PLUGIN_ROOT}}/{ref}, which is not in {out.name}/")
    for rel in hand_maintained:
        if not (out / rel).exists():
            problems.append(f"{rel}: hand-maintained file is missing")
    return [f"{out.name}/ {line}" for line in problems]


def main(argv: list) -> int:
    check = "--check" in argv
    core, maps = build()
    stale, problems = [], []
    for out, files, hand in ((OUT, core, HAND_MAINTAINED), (MAPS_OUT, maps, MAPS_HAND_MAINTAINED)):
        files[".claude-plugin/plugin.json"] = _synced_manifest(out)
        expected = set(files) | hand
        changed = []
        for rel, data in files.items():
            path = out / rel
            if not path.exists() or path.read_bytes() != data:
                changed.append(f"{out.name}/{rel}")
                if not check:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
        for p in sorted(out.rglob("*")):
            if p.is_file() and p.relative_to(out).as_posix() not in expected:
                changed.append(f"{out.name}/{p.relative_to(out).as_posix()} (not generated; remove)")
                if not check:
                    p.unlink()
        if not check:
            for d in sorted((d for d in out.rglob("*") if d.is_dir()), reverse=True):
                if not any(d.iterdir()):
                    d.rmdir()
            print(f"{out.name}/: {len(expected)} files, {len(changed)} written or removed")
        stale += changed
        problems += lint(out, hand)
    if check and stale:
        print("the directory editions are out of date; run `python scripts/build_directory_plugin.py`:\n  " + "\n  ".join(stale))
    for line in problems:
        print("directory rule: " + line)
    return 1 if problems or (check and stale) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
