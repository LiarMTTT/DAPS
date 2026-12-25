"""Isolated checks for DAPS planning, handback and native installer boundaries."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "skills/daps/scripts")]
import art_rules
import bus
import install as installer
import project_receipts
import project_tracker as tracker


class ProductionRules(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=os.environ.get("DAPS_TEST_ROOT"))
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name).resolve()
        test_env = {name: str(self.home) for name in ("HOME", "USERPROFILE", "GEMINI_CLI_HOME")}
        test_env.update(CODEX_HOME=str(self.home / ".codex"),
                        CLAUDE_CONFIG_DIR=str(self.home / ".claude"), DSH_HOME=str(self.home / ".dsh"))
        env = patch.dict(os.environ, test_env)
        env.start()
        self.addCleanup(env.stop)

    def test_select_one(self):
        for alias in ("base-fit", "素体拟合", "Base Mesh Fitting", bus.FIT):
            result = bus.plan(alias)
            self.assertEqual(result["state"], "needs_fit_target")
            self.assertIsNone(result["fit_target"])
            self.assertIsNone(result["method"])
            self.assertIsNone(result["knowledge"])
            self.assertEqual(len(result["fit_options"]), 2)
            self.assertEqual(result["execution"], "plan_only")
            for target, other, task in (("head", "body", "base-identity"), ("body", "head", "base-stature")):
                selected = bus.plan(alias, fit_target=target)
                self.assertEqual((selected["task"], selected["fit_target"],
                                  selected["protected_target"]), (task, target, other))
                self.assertFalse(selected["auto_switch"])
                self.assertEqual(bus.plan(task)["fit_target"], target)
                self.assertRaises(ValueError, bus.plan, task, fit_target=other)
        for bad in ("", "head,body", "both", "full", ["head", "body"]):
            self.assertRaises(ValueError, bus.plan, "base-fit", fit_target=bad)
        for task in ("model", "mesh", "base-register", "base-check"):
            self.assertRaises(ValueError, bus.plan, task, fit_target="head")
        self.assertRaises(ValueError, bus.plan, "base-fit", fit_target="head", stage="P04")
        self.assertRaises(ValueError, bus.plan, "base-fit", fit_target="body", stage="P03")
        self.assertIn("禁止", bus.scope(view="blockout")["art_rule"])

    def test_language(self):
        for request in ("头部和身体一起拟合", "拟合全身", "帮我拟合一下", "Fit the head and body",
                        "把已有素体拟合到多视角设定", "拟合头和身子"):
            reply = bus.library.query(bus.OWNERS, request)
            self.assertEqual(reply["state"], "needs_fit_target", request)
            self.assertIsNone(reply["primary"]["fit_target"])
            self.assertFalse(reply["alternatives"])
        for request, target in (("只拟合头部，身体别动", "head"), ("锁住头只拟合身体", "body"),
                                ("拟合身体不要动头部", "body"), ("拟合眼睛", "head"),
                                ("Fit the head", "head"), ("Fit the body", "body")):
            reply = bus.library.query(bus.OWNERS, request)
            self.assertEqual(reply["primary"]["fit_target"], target, request)
            self.assertFalse(any(a.get("fit_target") for a in reply["alternatives"]))

    def test_cli(self):
        for opt in (["--fit-target", "head", "--fit-target", "body"],
                    ["--fit-target", "both"], ["--fit-t", "body"]):
            result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", bus.__file__,
                                     "plan", "base-fit", *opt], capture_output=True, timeout=25)
            self.assertEqual(result.returncode, 2, result.stderr)
        result = subprocess.check_output([sys.executable, "-I", "-B", "-X", "utf8", bus.__file__,
                                           "plan", "base-fit", "--fit-target", "head", "--lang", "en"],
                                          timeout=25, encoding="utf8")
        self.assertIn("Never script", json.loads(result)["art_rule"])

    def test_handback_requires_bound_scope(self):
        report = self.home / "report.json"
        for schema, target in bus.names.FIT_REPORTS.items():
            other = "body" if target == "head" else "head"
            for scope in (None, {}, {"fit_target": other}, {"fit_target": "both"}):
                report.write_text(json.dumps(dict(schema=schema, fit_scope=scope)), encoding="utf8")
                with self.assertRaisesRegex(ValueError, "保护记录"):
                    bus.handback(report, self.home / "untouched.blend")
            report.write_text(json.dumps(dict(schema=schema, fit_scope=dict(fit_target=target))), encoding="utf8")
            with self.assertRaisesRegex(ValueError, "报告类型"):
                bus.handback(report, self.home / "untouched.blend", fit_target=other)
            with patch.object(bus, "fit_handback", return_value={"fit_target": other,
                              "signoff": None, "child": bus.FIT}):
                with self.assertRaisesRegex(ValueError, "专项交回"):
                    bus.handback(report, self.home / "untouched.blend", fit_target=target)

    def test_project_requires_receipt(self):
        spec = dict(id="a", track="model", part="head", action="base-identity",
                    fit_target="head", skill=bus.FIT, gates=["visual"])
        self.assertRaises(ValueError, tracker.item_spec, dict(spec, fit_target="body"), bus.CHILDREN)
        row = tracker.item_spec(spec, bus.CHILDREN)
        state = dict(work={}, reviews={})
        files = tracker.Files(self.home)
        (self.home / "shot.png").write_bytes(b"test")
        event = dict(op="work", item="a", evidence=["shot.png"])
        with self.assertRaisesRegex(ValueError, "实测回执"):
            tracker._delivery(state, row, {}, event, files, bus.handback)
        self.assertFalse(state["work"])
        event.update(receipt={"source": "source.blend", "report": "report.json", "candidate": "candidate.blend"})
        receipt = dict(status="needs_visual_review", files={}, fit_target="body")
        with patch("project_receipts.collect_receipt", return_value=receipt):
            with self.assertRaisesRegex(ValueError, "部位不符"):
                tracker._delivery(state, row, {}, event, files, bus.handback)
        self.assertFalse(state["work"])

    def test_installers(self):
        for client in ("codex", "claude", "agy"):
            path = art_rules.rule_path(client)
            self.assertTrue(path.is_relative_to(self.home))
            path.parent.mkdir(exist_ok=True, parents=True)
            original = b"# existing\r\nuntouched"
            path.write_bytes(original)
            with patch.object(installer.shutil, "which", return_value=client), \
                    patch.object(installer.subprocess, "run") as native:
                installer.install(client, dry_run=True)
                native.assert_not_called()
                self.assertEqual(path.read_bytes(), original)
                native.side_effect = [None, subprocess.CalledProcessError(1, client)]
                self.assertRaises(subprocess.CalledProcessError, installer.install, client)
                self.assertEqual(path.read_bytes(), original)
                native.reset_mock()
                native.side_effect = None
                result = installer.install(client)
                self.assertEqual(result["rule"]["state"], "current")
                self.assertEqual([call.args[0] for call in native.call_args_list], installer.commands(client))
                self.assertTrue(all(c.kwargs["cwd"] == ROOT and c.kwargs["check"] for c in native.call_args_list))
                self.assertTrue(path.read_bytes().startswith(original))
                self.assertEqual(path.read_bytes().count(b"DAPS ART RULES BEGIN"), 1)
        plugin_rule = (ROOT / "rules/daps-art.md").read_text(encoding="utf8")
        self.assertEqual(plugin_rule.strip(), "---\ntrigger: always_on\n---\n\n" + art_rules.RULES)

    def test_body_study_keeps_pre_save_evidence(self):
        # Stub the already-tested handback boundary. Exercise the project file binding only.
        def put(name, payload):
            (self.home / name).write_bytes(payload)
            return hashlib.sha256(payload).hexdigest()
        paths = {"source": "source.blend", "candidate": "candidate.blend", "report": "report.json"}
        report = dict(schema="daps.base-fit.1", signoff=None,
                      input_sha256=put(paths["source"], b"original"),
                      candidate_sha256=put(paths["candidate"], b"candidate"),
                      files={"plan.json": put("plan.json", b"{}")},
                      fit_scope={"mode": "body_study", "build_sha256": put("scope.build.json", b"{}")})
        put(paths["report"], json.dumps(report).encode("utf8"))
        def checked(*_):
            return dict(child=bus.FIT, signoff=None, status="needs_visual_review", fit_target="body")
        result = project_receipts.collect_receipt(self.home, paths, bus.FIT, checked)
        self.assertEqual(result["files"]["scope.build.json"], report["fit_scope"]["build_sha256"])
        self.assertEqual(result["fit_target"], "body")
        put("scope.build.json", b"changed")
        with self.assertRaisesRegex(ValueError, "scope.build.json"):
            project_receipts.collect_receipt(self.home, paths, bus.FIT, checked)

    def test_partial_install_preserves_concurrent_edit(self):
        path = art_rules.rule_path("agy")
        def command(args, **_):
            if "install" in args:
                with path.open("ab") as stream:
                    stream.write(b"user amendment\n")
                raise subprocess.CalledProcessError(2, args[0])
        with patch.object(installer.shutil, "which", return_value="agy"), \
                patch.object(installer.subprocess, "run", side_effect=command):
            with self.assertRaisesRegex(ValueError, "refusing rollback"):
                installer.install("agy")
        self.assertTrue(path.read_bytes().endswith(b"user amendment\n"))


if __name__ == "__main__":
    unittest.main()
