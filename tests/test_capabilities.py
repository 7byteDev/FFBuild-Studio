import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/"tools"/f"{name}.py")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

cap=load("capabilities")
capture=load("capture")
overlay=load("overlay")
recipe=load("recipe_init")


class CapabilityTests(unittest.TestCase):
    def test_policy_matches_user_list(self):
        p=cap.policy()
        self.assertEqual(len(p["full_additional"]),47)
        self.assertEqual(len(set(p["full_additional"])),47)
        self.assertEqual(set(p["hardware"]),set("amf cuda cuvid d3d11va d3d12va dxva2 libvpl nvdec nvenc vaapi".split()))
        for profile in cap.PROFILES:
            self.assertTrue(set(p["hardware"]).issubset(cap.required(profile,p)))

    def config(self, directory, profile, removed=()):
        p=cap.policy()
        expected=set()
        for feature in cap.required(profile,p):
            expected.update(cap.macros_for(feature,p))
        expected-=set(removed)
        (directory/"config.h").write_text("".join(f"#define {n} 1\n" for n in sorted(expected)))

    def test_full_success_and_missing_failure(self):
        with tempfile.TemporaryDirectory() as path:
            d=Path(path)
            self.config(d,"full")
            self.assertEqual(cap.audit("full","linux64",d,"compiled")["result"],"PASS")
            self.config(d,"full",["CONFIG_LIBQUIRC"])
            self.assertEqual(cap.audit("full","linux64",d,"compiled")["result"],"FAIL")

    def test_linux_direct3d_not_applicable(self):
        with tempfile.TemporaryDirectory() as path:
            d=Path(path)
            self.config(d,"essentials",["CONFIG_D3D11VA","CONFIG_D3D12VA","CONFIG_DXVA2"])
            rows=cap.audit("essentials","linux64",d,"compiled")["features"]
            self.assertTrue(all(r["status"]=="not-applicable" for r in rows if r["feature"] in ["d3d11va","d3d12va","dxva2"]))

    def test_gpu_concrete_encoder_is_required(self):
        with tempfile.TemporaryDirectory() as path:
            d=Path(path)
            self.config(d,"essentials",["CONFIG_H264_QSV_ENCODER"])
            self.assertEqual(cap.audit("essentials","linux64",d,"compiled")["result"],"FAIL")

    def test_arm64_exception_requires_opt_in(self):
        with tempfile.TemporaryDirectory() as path:
            d=Path(path)
            self.config(d,"full",["CONFIG_LIBDAVS2"])
            self.assertEqual(cap.audit("full","linuxarm64",d,"compiled")["result"],"FAIL")
            self.assertEqual(cap.audit("full","linuxarm64",d,"compiled",True)["result"],"PASS_WITH_EXCEPTIONS")

    def test_arbitrary_missing_library_never_waived(self):
        with tempfile.TemporaryDirectory() as path:
            d=Path(path)
            self.config(d,"full",["CONFIG_LIBQUIRC"])
            self.assertEqual(cap.audit("full","linuxarm64",d,"compiled",True)["result"],"FAIL")

    def test_recipe_scan_is_not_compiled_pass(self):
        with tempfile.TemporaryDirectory() as path:
            d=Path(path)
            (d/"scripts.d").mkdir()
            (d/"scripts.d"/"test.sh").write_text("echo --enable-libx264\n")
            report=cap.audit("full","linux64",d,"recipes")
            self.assertEqual(report["result"],"FAIL")
            row=next(r for r in report["features"] if r["feature"]=="libx264")
            self.assertEqual(row["status"],"recipe-found")

    def test_capture_adapter_guard(self):
        with tempfile.TemporaryDirectory() as path:
            f=Path(path)/"build.sh"
            f.write_text("#!/bin/bash\ndocker run --rm image bash /build.sh\nrm -rf ffbuild\n")
            capture.inject(f)
            self.assertLess(f.read_text().index(capture.MARK), f.read_text().index("rm -rf"))
            with self.assertRaises(ValueError): capture.inject(f)

    def test_overlay_replace_requires_explicit_flag(self):
        with tempfile.TemporaryDirectory() as path:
            p=Path(path); src=p/"o"; dst=p/"d"
            for x in (src,dst): (x/"scripts.d").mkdir(parents=True)
            (src/"scripts.d"/"test.sh").write_text("echo --enable-lcms2\n")
            (dst/"scripts.d"/"test.sh").write_text("echo upstream\n")
            with self.assertRaises(ValueError): overlay.apply(src,dst)
            self.assertNotEqual(overlay.apply(src,dst,True),"none")
            self.assertIn("lcms2",(dst/"scripts.d"/"test.sh").read_text())

    def test_recipe_must_be_pinned(self):
        with self.assertRaises(ValueError):
            recipe.generate("lcms2","https://github.com/mm2/Little-CMS.git","master","autotools",[],800,[])
        r=recipe.generate("lcms2","https://github.com/mm2/Little-CMS.git","a"*40,"autotools",[],800,[])
        self.assertIn("--enable-lcms2",r)
        self.assertIn("SCRIPT_COMMIT=",r)


if __name__=="__main__": unittest.main()
