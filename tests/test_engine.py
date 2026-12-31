import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("builder", ROOT / "engine/build.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class EngineTest(unittest.TestCase):
    def test_catalog_coverage(self):
        catalog = builder.read("libraries.json")
        lock = builder.read("source-lock.json")
        policy = builder.read("policy.json")
        self.assertEqual(len(policy["full"]), 47)
        self.assertEqual(len(policy["hardware"]), 10)
        for profile in builder.PROFILES:
            for feature in builder.features(profile):
                if feature in policy["not_applicable_linux"]:
                    continue
                self.assertIn(feature, catalog)
                row = catalog[feature]
                if row.get("source"):
                    self.assertIn(row["source"], lock)
                    self.assertRegex(lock[row["source"]]["sha256"], r"^[0-9a-f]{64}$")
                    self.assertTrue(lock[row["source"]]["url"].startswith("https://"))
                else:
                    self.assertTrue(row["packages"])

    def test_full_missing_20_are_covered(self):
        missing = "ladspa libastcenc libbs2b libcaca libcdio libcodec2 libflite libilbc liblc3 liblensfun libmodplug libmysofa libopencolorio libqrencode libquirc librabbitmq libshine libsvtjpegxs libxevd libxeve".split()
        self.assertEqual(len(missing), 20)
        for feature in missing:
            self.assertIn(feature, builder.read("libraries.json"))
            self.assertIn(feature, builder.features("nonfree"))

    def test_strict_audit(self):
        policy = builder.read("policy.json")
        macros = []
        for feature in builder.features("nonfree"):
            if feature in policy["not_applicable_linux"]:
                continue
            macros += policy["verification"].get(feature, ["CONFIG_" + feature.upper().replace("-", "_")])
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "config.h"
            path.write_text("\n".join(f"#define {m} 1" for m in macros))
            report = builder.audit("nonfree", [path])
            self.assertEqual(report["status"], "PASS")
            path.write_text(path.read_text().replace("#define CONFIG_LIBX264 1", "#define CONFIG_LIBX264 0"))
            self.assertEqual(builder.audit("nonfree", [path])["status"], "FAIL")

    def test_locked_releases(self):
        releases = builder.read("releases.json")
        self.assertEqual(releases["9.1"]["profiles"]["full"], "supported-flags")
        self.assertIn("libastcenc", releases["8.1.4"]["profiles"]["full"])
        for release in releases.values():
            self.assertRegex(release["sha256"], r"^[0-9a-f]{64}$")

    def test_no_unrequested_profile(self):
        with self.assertRaises(ValueError):
            builder.features("lgpl")

if __name__ == "__main__":
    unittest.main()
