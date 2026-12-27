"""Static delivery/decision contracts; human equivalence review uses the ledger.

These checks exercise generated delivery and canonical scenario branches. They
do not claim to simulate an agent or the Mobile runtime.
"""
import json
import hashlib
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = Path(__file__).with_name("fixtures")
ORG = ROOT / "plugins/gestalt/skills/org-plan"
SOURCES = {
    "startup": ROOT / "plugins/gestalt/startup/README.md",
    "org": ORG / "SKILL.md",
    "self-debug": ORG.parent / "self-debug/SKILL.md",
    "supervision": ORG / "references/supervised-execution.md",
    "leases": ORG / "references/autopilot-waits.md",
    "targets": ORG / "references/test-targets.md",
    "goal": ORG / "references/codex-goal.md",
    "writer-tests": ORG / "references/writer-tests.md",
    "writer-events": ORG / "references/writer-events.md",
    "evidence": ORG / "references/evidence-report.md",
    "visual": ORG / "references/visual-evidence.md",
    "visual-comparison": ORG / "references/visual-comparison.md",
    "routing": ROOT / "plugins/gestalt/skills/context-mode/SKILL.md",
    "retrieval": ROOT / "plugins/gestalt/skills/context-mode/references/bounded-retrieval.md",
    "coordinated": ROOT / "plugins/gestalt/skills/context-mode/references/coordinated-tools.md",
    "continuity": ORG / "references/continuity-ledger.md",
    "format": ORG / "references/plan-format.md",
    "policy": ORG / "references/model-policy-workflow.md",
    "selection": ORG / "references/model-selection.md",
    "serena": ROOT / "plugins/gestalt/skills/serena/SKILL.md",
    "coding": ROOT / "plugins/gestalt/skills/coding/SKILL.md",
    "debugging": ROOT / "plugins/gestalt/skills/systematic-debugging/SKILL.md",
}


def sections(text):
    return {part.split("\n", 1)[0].strip(): part.split("\n", 1)[1]
            for part in text.split("\n## ")[1:]}


def scenario_text(documents, case):
    text = sections(documents[case["source"]])[case["section"]]
    if "outcome" in case:
        rows = [line.split("|")[1:-1] for line in text.splitlines()
                if line.startswith("|")]
        rows = [" | ".join(row[1:]) for row in rows
                if re.search(r"(?<![\w])" + re.escape(case["outcome"]) + r"(?![\w])", row[0])]
        assert len(rows) == 1, (case["id"], "missing/ambiguous decision row")
        text = rows[0]
    return re.sub(r"\s+", " ", text.replace("`", ""))


def check_scenarios(documents):
    fixture = json.loads((FIXTURES / "org-plan-instruction-scenarios.json").read_text())
    assert fixture["schemaVersion"] == 1
    ids = set()
    for case in fixture["scenarios"]:
        assert case["id"] not in ids
        ids.add(case["id"])
        text = scenario_text(documents, case)
        for pattern in case["requires"]:
            assert re.search(pattern, text, re.I), (case["id"], pattern)
    return len(ids)


def check_links(paths=None):
    for path in paths if paths is not None else [*SOURCES.values(), ROOT / "AGENTS.md"]:
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
            if "://" in target:
                continue
            relative, _, anchor = target.partition("#")
            destination = path.parent / relative if relative else path
            assert destination.is_file(), (path, target)
            if anchor:
                anchors = {re.sub(r"[^\w\- ]", "", line.lstrip("# ").lower()).replace(" ", "-")
                           for line in destination.read_text().splitlines() if line.startswith("#")}
                assert anchor in anchors, (path, target)


def check_profiles(directory):
    for role in ("reviewer", "executor"):
        profile = tomllib.loads((directory / f"org-plan-{role}.toml").read_text())
        text = profile["developer_instructions"]
        assert "codex-goal.md" not in text and "wait_agent" not in text
        assert "Follow the org-plan skill and supervised-execution reference" in text
        assert "First tool call: read the org-plan skill completely and do nothing else" in text
        assert "Then read its supervised-execution reference and governing AGENTS.md before inspecting the plan or repository" in text
        assert "Gestalt skills may be declared in L1 Skills or loaded on demand when relevant" in text
        assert "Conditional capabilities require runtime readiness" in text
        assert "Follow the context-mode routing contract for source discovery, native reads/writes and evidence analysis" in text
        assert "GitHub routing and authorized host commits" in text
        assert "Use native tools for instructions, bounded reads, edits, mutations" not in text
        assert "direct state edits are forbidden" in text
        assert "inspect git diff --cached --name-only" in text and ".gestalt/*.org" in text
        assert "Context-mode never mutates Org state" in text
        assert text.count("gestalt_org_plan_attention") == 1
        if role == "reviewer":
            assert profile["sandbox_mode"] == "read-only"
            assert "org-plan role-settings PLAN --terminal" in text
            for rule in ("Your roster name is l0", "durable Mobile replacement authorization",
                         "before milestone or roster recovery", "preserves explicit manual Off",
                         "failed/result-less calls require same-turn supervision",
                         "End that turn even without checkpoint support", "only P0/P1 corrections"):
                assert rule.lower() in text.lower(), rule
        else:
            assert "sandbox_mode" not in profile
            for rule in ("only code writer", "Own the entire assigned L1", "report only to the root",
                         "load the declared L1 Skills", "stop without edits",
                         "Additional relevant skills may be loaded without a plan revision",
                         "At each DONE L2", "remain assigned", "Keep changes uncommitted through L1 review",
                         "On REJECT, correct the same diff", "After ACCEPT"):
                assert rule in text, rule


def check_writer_delivery():
    suite = runpy.run_path(str(Path(__file__).with_name("writer-event-delivery-test.py")))
    with tempfile.TemporaryDirectory(prefix="writer-instruction-replay-") as directory:
        manifest = suite["M"]["compare"](Path(directory) / "replay")
        suite["verify"](manifest)
    print("writer delivery: 4 ordered pairs; 42 -> 18 messages, all 18 decisions immediate; synthetic only")


def main():
    documents = {key: path.read_text() for key, path in SOURCES.items()}
    # Neither a default role nor a shared read may opt a legacy thread into goal mode.
    for source in ("startup", "org", "supervision", "evidence", "routing", "continuity"):
        assert "codex-goal.md" not in documents[source]
        assert "wait_agent" not in documents[source]
    assert "Plans may declare `$gestalt:context-mode` when relevant" in documents["routing"]
    assert all("gestalt_autopilot_wait_lease" not in documents[key] for key in ("org", "supervision", "goal"))
    count = check_scenarios(documents)
    check_links()
    check_writer_delivery()
    assert "use scoped `rg` and current source reads" in documents["coding"]
    assert "use scoped native text search and current source reads" in documents["debugging"]
    for source in ("routing", "coding", "debugging", "serena", "org", "format", "coordinated"):
        assert "xerj" not in documents[source].lower(), source
    for source, before, after in (
            ("routing", "Continue the task using verified findings", "Stop after choosing a route"),
            ("routing", "Native discovery needs no optional service or index", "Require a service and index before native discovery"),
            ("serena", "Local extraction suffices; unrelated callers are not a prerequisite",
             "Require unrelated callers before every body lookup"),
            ("serena", "Reuse successful observations with their original time",
             "Repeat all successful probes before each operation"),
            ("coordinated", "local extraction for definition/body; verified references for callers/interface impact",
             "a bounded overview and a known definition/caller relationship for every operation")):
        damaged = dict(documents)
        damaged[source] = documents[source].replace(before, after)
        try:
            check_scenarios(damaged)
        except AssertionError:
            pass
        else:
            raise AssertionError(f"scenario contract accepted nonoperational {source} guidance")
    damaged = dict(documents)
    damaged["startup"] = documents["startup"].replace(
        "Retain durable instruction bytes", "Replace durable instruction bytes")
    try:
        check_scenarios(damaged)
    except AssertionError:
        pass
    else:
        raise AssertionError("scenario contract accepted silent retained-thread migration")
    for before, after in (
            ("use `wait_agent`", "poll the writer"),
            ("changes during review, invalidate", "changes during review, keep"),
            ("Batch all known findings", "Send individual findings"),
            ("reuse unchanged evidence", "retrieve all evidence again")):
        damaged = dict(documents)
        assert before in documents["goal"]
        damaged["goal"] = documents["goal"].replace(before, after)
        try:
            check_scenarios(damaged)
        except AssertionError:
            pass
        else:
            raise AssertionError("scenario contract accepted goal guidance regression")
    for before, after in (
            ("pass `sinceRevision` on subsequent reads", "omit revisions on subsequent reads"),
            ("reuse accepted ownership until current control", "repeat takeover regardless of control"),
            ("Lifecycle\nmutations still require projection and host `update_plan`", "Lifecycle mutations skip projection")):
        damaged = dict(documents)
        assert before in documents["supervision"]
        damaged["supervision"] = documents["supervision"].replace(before, after)
        try:
            check_scenarios(damaged)
        except AssertionError:
            pass
        else:
            raise AssertionError("scenario contract accepted revision/takeover/projection regression")
    for source, before, after in (
            ("routing", "before fetching failed-job logs", "after fetching every job log"),
            ("routing", "separate, never sum them", "sum them for total savings"),
            ("leases", "Expiry\nalone is not a bug", "Expiry alone proves a bug")):
        assert before in documents[source]
        damaged = dict(documents)
        damaged[source] = documents[source].replace(before, after)
        try:
            check_scenarios(damaged)
        except AssertionError:
            pass
        else:
            raise AssertionError("scenario contract accepted evidence/wait economy regression")
    # Required references fail closed; a plausible link label is insufficient.
    with tempfile.TemporaryDirectory(prefix="instruction-missing-reference-") as directory:
        entrypoint = Path(directory) / "SKILL.md"
        entrypoint.write_text("Read [required lifecycle](references/supervised-execution.md).\n")
        try:
            check_links([entrypoint])
        except AssertionError:
            pass
        else:
            raise AssertionError("missing required reference accepted")
    # A lost critical action must fail even if its outcome key survives.
    damaged = dict(documents)
    damaged["leases"] = documents["leases"].replace("Do not retry the lease", "Retry the lease")
    try:
        check_scenarios(damaged)
    except AssertionError:
        pass
    else:
        raise AssertionError("scenario contract accepted reversed lease action")
    for pattern, replacement in (
        (r"No repeated\s+health/list/status loops", "Create repeated health/list/status loops"),
        (r"before the first agent or process poll", "after three agent or process polls"),
    ):
        damaged = dict(documents)
        damaged["supervision"], replacements = re.subn(pattern, replacement, documents["supervision"])
        assert replacements == 1, "running-worker polling mutation did not match"
        try:
            check_scenarios(damaged)
        except AssertionError:
            pass
        else:
            raise AssertionError("scenario contract accepted a running-worker polling loop")
    damaged = dict(documents)
    damaged["selection"] = documents["selection"].replace("explicit pair", "inherited settings")
    try:
        check_scenarios(damaged)
    except AssertionError:
        pass
    else:
        raise AssertionError("scenario contract lost plan precedence")
    for replacement in ("Use a tool-call quota and blanket grep ban", "Require Serena for every source search"):
        damaged = dict(documents)
        damaged["routing"] = re.sub(r"For broad or repeated source discovery.*?unchanged readiness probes\.",
                                      replacement, documents["routing"], flags=re.S)
        try:
            check_scenarios(damaged)
        except AssertionError:
            pass
        else:
            raise AssertionError("scenario contract accepted routing regression")
    damaged = dict(documents)
    damaged["retrieval"] = documents["retrieval"].replace(
        "Changed bytes or candidate inputs invalidate current claims",
        "Changed bytes or candidate inputs preserve current claims")
    try:
        check_scenarios(damaged)
    except AssertionError:
        pass
    else:
        raise AssertionError("scenario contract accepted stale artifact reuse")
    for before, after in (
            ("terminal duplicate retrieves history without starting work", "terminal duplicate starts fresh work"),
            ("Immutable terminal evidence cannot be replaced", "Immutable terminal evidence may be replaced"),
            ("Persist each run's deadline and last reconciled wake across reconnect", "Discard run bounds on reconnect")):
        damaged = dict(documents)
        assert before in documents["writer-tests"]
        damaged["writer-tests"] = documents["writer-tests"].replace(before, after)
        try:
            check_scenarios(damaged)
        except AssertionError:
            pass
        else:
            raise AssertionError("scenario contract accepted writer-run regression")
    for source, before in (
            ("supervision", "Load [writer delivery](writer-events.md) before progress or handoffs."),
            ("writer-events", "Unknown or mixed events are actionable"),
            ("writer-events", "Never delay these events"),
            ("writer-events", "retain bounded\nvisible commentary"),
            ("writer-events", "an urgent decision is\ndelivered immediately")):
        damaged = dict(documents)
        assert before in documents[source]
        damaged[source] = documents[source].replace(before, "Discard these events")
        try:
            check_scenarios(damaged)
        except AssertionError:
            pass
        else:
            raise AssertionError("scenario contract accepted writer communication regression")
    if "--profiles" in sys.argv:
        check_profiles(Path(sys.argv[sys.argv.index("--profiles") + 1]))
    else:
        with tempfile.TemporaryDirectory(prefix="instruction-contract-") as directory:
            subprocess.run([str(ORG / "scripts/org-plan"), "prepare-supervision", "--agents-dir", directory],
                           check=True, capture_output=True)
            check_profiles(Path(directory))
    baseline = runpy.run_path(str(Path(__file__).with_name("instruction-baseline.py")))
    current = baseline["inventory"]()
    l5 = json.loads((FIXTURES / "instruction-l5-baseline.json").read_text())
    assert l5["version"] == 1
    assert hashlib.sha256((FIXTURES / "supervisor-role-inputs.json").read_bytes()).hexdigest() == l5["roleInputsSha256"]
    # Historical reduction experiments remain evidence, not permanent release limits.
    budgets = json.loads((ROOT / "plugins/context-mode/benchmark/fixtures/overhead-budgets.json").read_text())
    for role, data in current["roles"].items():
        for unit in ("words", "bytes"):
            assert data[unit] <= budgets["roles"][role][unit], (role, unit, "instruction ceiling exceeded")
    for name, limits in budgets["profiles"].items():
        for unit in ("words", "bytes"):
            assert current["sources"][name][unit] <= limits[unit], (name, unit, "profile ceiling exceeded")
    delivery = current["delivery"]
    assert delivery["hostInstructions"] is None and delivery["toolSchemas"] is None
    assert delivery["discoveryCatalog"]["count"] == 19
    categories = delivery["categories"]
    assert categories["required-references"]["sources"] == ["supervision", "evidence"]
    assert categories["inactive-vendor-example"]["sources"] == ["vendor-codex-guidance-inactive"]
    # Inactive vendor guidance cannot be counted as delivered savings.
    for data in current["roles"].values():
        assert "vendor-codex-guidance-inactive" not in data["sources"]
    for role, data in current["roles"].items():
        assert "evidence" in data["sources"], (role, "mandatory evidence read omitted")
        assert current["sources"]["evidence"]["path"] == "plugins/gestalt/skills/org-plan/references/evidence-report.md"
    print(f"instruction contracts: {count} scenarios, bootstrap delivery, links, negative control, shared instruction ceilings")


if __name__ == "__main__":
    main()
