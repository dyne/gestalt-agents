"""Static instruction scenarios, not provider enforcement or model adherence."""
import hashlib
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[3]
SKILLS = ROOT / "plugins/gestalt/skills"
REFERENCE = SKILLS / "context-mode/references/account-routing.md"
FIXTURE = Path(__file__).with_name("fixtures") / "account-routing-scenarios.json"


def normalized(text):
    return re.sub(r"\s+", " ", text.replace("`", ""))


def assert_scenario(text, case):
    for requirement in case["requires"]:
        assert requirement in normalized(text), (case["id"], requirement)


class AccountRoutingContract(unittest.TestCase):
    def test_delivery_links(self):
        # Every active operation surface must load the same canonical rule.
        for relative in (
            "context-mode/SKILL.md", "org-plan/SKILL.md",
            "org-plan/references/supervised-execution.md",
            "org-plan/references/evidence-report.md",
            "org-plan/references/test-targets.md", "self-debug/SKILL.md",
        ):
            path = SKILLS / relative
            links = re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", path.read_text())
            self.assertIn(REFERENCE.resolve(), [(path.parent / target).resolve() for target in links])
        for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", REFERENCE.read_text()):
            if target.startswith("https://docs.github.com/"):
                continue
            self.assertTrue((REFERENCE.parent / target).is_file())

    def test_evidence_mode(self):
        text = normalized((SKILLS / "context-mode/SKILL.md").read_text())
        self.assertIn('Managed scoped captures use operation: "local"', text)
        self.assertIn("helper does not establish credential compatibility", text)
        self.assertIn("only when the contract permits", text)

    def test_individual_install_summaries(self):
        # Missing sibling content must fail closed even in a one-skill install.
        for relative in ("context-mode/SKILL.md", "org-plan/SKILL.md", "self-debug/SKILL.md"):
            text = normalized((SKILLS / relative).read_text())
            self.assertRegex(text, r"if unavailable.*stop those affected operations")
            self.assertIn("Unknown GitHub workspace authority stops all remote operations", text)
            self.assertIn("Authorized local host commits remain independent of GitHub selection, including offline", text)
            self.assertRegex(text, r"[Kk]nown managed scope.*independently authorized scoped operations")
            self.assertIn("without an alternate route", text)
            self.assertIn("legacy/scoped", text) if relative != "context-mode/SKILL.md" else self.assertIn("established legacy or verified scoped transport", text)

    def test_package_integrity(self):
        fixture = json.loads(FIXTURE.with_name("account-routing-package.json").read_text())
        self.assertEqual(fixture["schemaVersion"], 1)
        self.assertEqual(fixture["adaptationVersion"], "1.1.0")
        expected = {
            "context-mode/SKILL.md", "context-mode/references/account-routing.md",
            "context-mode/references/github-app-commit.md", "context-mode/scripts/github-index.mjs",
            "org-plan/SKILL.md", "org-plan/references/supervised-execution.md",
            "org-plan/references/evidence-report.md", "org-plan/references/test-targets.md",
            "org-plan/references/autopilot-waits.md",
            "self-debug/SKILL.md",
        }
        self.assertEqual(set(fixture["files"]), expected)
        for relative, recorded in fixture["files"].items():
            path = SKILLS / relative
            self.assertFalse(path.is_symlink(), relative)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), recorded["sha256"], relative)
            self.assertEqual("0755" if path.stat().st_mode & 0o111 else "0644", recorded["mode"], relative)
        self.assertEqual(set(fixture["deliveryFiles"]), {
            ".codex-plugin/plugin.json", "skills/org-plan/scripts/org-plan-profile-defaults.mjs",
        })
        for relative, recorded in fixture["deliveryFiles"].items():
            path = SKILLS.parent / relative
            self.assertFalse(path.is_symlink(), relative)
            data = path.read_bytes()
            if relative == ".codex-plugin/plugin.json":
                self.assertEqual(recorded["normalization"], "omit-top-level-version")
                metadata = json.loads(data)
                del metadata["version"]
                data = json.dumps(metadata, sort_keys=True, separators=(",", ":")).encode()
            self.assertEqual(hashlib.sha256(data).hexdigest(), recorded["sha256"], relative)
            self.assertEqual("0755" if path.stat().st_mode & 0o111 else "0644", recorded["mode"], relative)
        manifest = json.loads((SKILLS.parent / ".codex-plugin/plugin.json").read_text())
        self.assertIn("managed GitHub routing", manifest["description"])
        self.assertIn("host signing guidance", manifest["description"])
        self.assertIn("host enforcement and explicit permissions remain required", manifest["interface"]["longDescription"])
        usage = (ROOT / "USAGE.md").read_text()
        self.assertIn("| `self-debug` | `context-mode` |", usage)
        self.assertIn("Installation remains explicit", usage)


fixture = json.loads(FIXTURE.read_text())
assert fixture["schemaVersion"] == 1
sections = {part.split("\n", 1)[0]: part.split("\n", 1)[1]
            for part in REFERENCE.read_text().split("\n## ")[1:]}
ids = set()
for case in fixture["scenarios"]:
    assert case["id"] not in ids
    ids.add(case["id"])

    def test_case(self, case=case):
        text = normalized(sections[case["section"]])
        assert_scenario(text, case)
        # Every required guard has a reversed-rule negative control.
        for guard in case["requires"]:
            damaged = text.replace(guard, "Proceed using any available account", 1)
            with self.assertRaises(AssertionError, msg=(case["id"], guard)):
                assert_scenario(damaged, case)

    setattr(AccountRoutingContract, "test_" + case["id"].replace("-", "_"), test_case)

if __name__ == "__main__":
    unittest.main(verbosity=2)
