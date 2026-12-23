"""Synthetic checks. Use an isolated DAPS_TEST_ROOT outside the source tree."""
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ta_check import check, FACTORS, FIXED, OPTIONS


def image(width, gray):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data)))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, 1, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes([0] + [gray] * width))) + chunk(b"IEND", b""))


class Comparison(unittest.TestCase):
    def save(self, name, data):
        (self.root / name).write_bytes(data)
        return {"file": name, "sha256": hashlib.sha256(data).hexdigest()}

    def setUp(self):
        test_root = Path(os.environ["DAPS_TEST_ROOT"]).resolve(strict=True)
        tmp = tempfile.TemporaryDirectory(dir=test_root)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = self.root / "复核.json"
        settings = dict.fromkeys(FIXED + FACTORS, "A")
        self.data = dict(schema="daps.ta.pair.1", option="TA04", factor="shader",
                         project=self.save("scene.bin", b"synthetic"),
                         inputs=[self.save("mask.bin", b"mask")],
                         before=dict(image=self.save("A.png", image(2, 50)), settings=settings),
                         after=dict(image=self.save("B.png", image(2, 72)), settings=dict(settings, shader="B")))

    def verify(self, data):
        self.plan.write_text(json.dumps(data), encoding="utf-8")
        return check(self.plan)

    def test_each_factor_and_option(self):
        for option in OPTIONS:
            for factor in FACTORS:
                d = copy.deepcopy(self.data)
                d.update(option=option, factor=factor)
                d["after"]["settings"] = {**d["before"]["settings"], factor: "B"}
                result = self.verify(d)
                self.assertEqual(result["status"], "records_consistent")
                self.assertEqual(result["checked_files"], 4)
                self.assertIsNone(result["signoff"])
                self.assertIsNone(result["visual"])

    def test_bad_or_missing_controls(self):
        for field, value in (("camera", "changed"), ("light", "changed"), ("shader", "A"),
                             ("pose", None), ("color", {}), ("extra", 1)):
            d = copy.deepcopy(self.data)
            d["after"]["settings"][field] = value
            with self.assertRaises(ValueError):
                self.verify(d)

    def test_changed_files(self):
        for name in ("mask.bin", "scene.bin", "A.png", "B.png"):
            path = self.root / name
            original = path.read_bytes()
            path.write_bytes(original + b"changed")
            with self.assertRaises(ValueError):
                self.verify(self.data)
            path.write_bytes(original)

    def test_paths_and_alias(self):
        for name in ("../outside", "A.png", "x:/temp", "/root", "folder\\file"):
            d = copy.deepcopy(self.data)
            d["after"]["image"] = dict(d["before"]["image"], file=name)
            with self.assertRaises(ValueError):
                self.verify(d)

    def test_alias_between_inputs_and_output(self):
        try:
            os.link(self.root / "A.png", self.root / "input.png")
        except OSError as exc:
            self.skipTest(str(exc))
        self.data["inputs"].append(dict(self.data["before"]["image"], file="input.png"))
        with self.assertRaises(ValueError):
            self.verify(self.data)

    def test_dimensions_and_header(self):
        for bad in (image(3, 50), b"not png"):
            self.data["after"]["image"] = self.save("B.png", bad)
            with self.assertRaises(ValueError):
                self.verify(self.data)

    def test_duplicate_settings_rejected(self):
        text = json.dumps(self.data).replace('"shader": "B"', '"shader": "C", "shader": "B"')
        self.plan.write_text(text, encoding="utf8")
        with self.assertRaises(ValueError):
            check(self.plan)

    def test_equal_files_flagged(self):
        self.data["after"]["image"] = self.save("B.png", image(2, 50))
        self.assertEqual(self.verify(self.data)["status"], "identical_bytes")


if __name__ == "__main__":
    unittest.main(verbosity=2)
