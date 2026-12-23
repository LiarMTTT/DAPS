import unittest
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from study_steps import select


def simple():
    return {"caseStudy":{"chapters":[{"id":"C02","time":"1–3","title":"layers"}],
            "steps":[{"id": "V00"+str(i), "chapter":"C02", "start":i, "end":i+1,
                      "time":str(i), "title":"layer", "observed":"two surfaces",
                      "operation":"inspect spacing", "check":"side", "repair":"depth"}
                     for i in (1,2)]}}


class TeachingRecord(unittest.TestCase):
    def test_pipe_is_utf8_even_under_legacy_encoding(self):
        data = simple()
        title = "留一束鬓发 · 根到梢 — 额角"
        data["caseStudy"]["steps"][0]["title"] = title
        with tempfile.TemporaryDirectory() as folder:
            study = Path(folder) / "测试片段.json"
            study.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8-sig")
            run = subprocess.run([sys.executable, "-B", Path(__file__).with_name("study_steps.py"), study, "V001"],
                                 capture_output=True, check=True, env={**os.environ, "PYTHONIOENCODING":"cp936"})
            self.assertEqual(json.loads(run.stdout.decode("utf-8"))["steps"][0]["title"], title)

    def test_order_and_scope(self):
        x = simple()
        self.assertNotIn("steps", select(x, []))
        rows = select(x, ["V002","V001-V002","C02"])["steps"]
        self.assertEqual([q["id"] for q in rows], ["V001", "V002"])
        self.assertEqual(rows[0]["recorded_visual"], "two surfaces")
        self.assertEqual(rows[0]["suggested_operation"], "inspect spacing")

    def test_bad_or_empty_selection(self):
        for selector in ("C01","V002-V001","V005","v","V001-V003"):
            with self.assertRaises(ValueError):
                select(simple(), [selector])
        x = simple()
        x["caseStudy"]["steps"][0]["observed"] = ""
        with self.assertRaises(ValueError):
            select(x, ["V001"])


if __name__ == "__main__":
    unittest.main()
