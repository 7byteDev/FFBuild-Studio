"""Integration tests with a deliberately fake BtbN checkout and Docker CLI."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from test_capabilities import cap

ROOT=Path(__file__).resolve().parents[1]


class CLITests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.base=Path(self.tmp.name)
        self.src=self.base/"btbn"
        self.src.mkdir()
        for d in ("variants","addins","scripts.d"):
            (self.src/d).mkdir()
        (self.src/"variants"/"linux64-gpl.sh").write_text("# fixture\n")
        (self.src/"addins"/"8.1.sh").write_text("# fixture\n")
        (self.src/"addins"/"7.1.sh").write_text("# fixture\n")
        p=cap.policy()
        (self.src/"scripts.d"/"fixture.sh").write_text("".join(f"echo --enable-{x}\n" for x in cap.required("full",p)))
        (self.src/"makeimage.sh").write_text("#!/bin/bash\nset -e\necho fixture-image\n")
        (self.src/"build.sh").write_text("""#!/bin/bash
set -e
docker run --rm fixture bash /build.sh
mkdir -p artifacts
printf 'fixture, not a real FFmpeg binary' > artifacts/ffmpeg-fixture-linux64-gpl-8.1.tar.xz
rm -rf ffbuild
""")
        subprocess.run(["git","init","-q",str(self.src)],check=True)
        subprocess.run(["git","-C",str(self.src),"add","."],check=True)
        subprocess.run(["git","-C",str(self.src),"-c","user.name=Fixture","-c","user.email=test@example.invalid","commit","-qm","fake upstream"],check=True)
        self.mockbin=self.base/"bin"; self.mockbin.mkdir()
        docker=self.mockbin/"docker"
        docker.write_text("""#!/bin/bash
set -e
case "$1" in
 info|buildx) exit 0 ;;
 run)
    mkdir -p ffbuild/ffmpeg/ffbuild
    cp "$FIXTURE_CONFIG" ffbuild/ffmpeg/config.h
    git -C ffbuild/ffmpeg init -q
    git -C ffbuild/ffmpeg add .
    git -C ffbuild/ffmpeg -c user.name=Fixture -c user.email=test@example.invalid commit -qm 'fixture ffmpeg'
    ;;
 *) exit 1 ;;
esac
""")
        docker.chmod(0o755)
        self.configuration=self.base/"config.h"
        self.set_configuration()
        self.env=dict(os.environ,PATH=str(self.mockbin)+os.pathsep+os.environ["PATH"],FIXTURE_CONFIG=str(self.configuration),NO_COLOR="1")

    def tearDown(self): self.tmp.cleanup()

    def set_configuration(self, remove=None):
        p=cap.policy()
        macros={m for f in cap.required("full",p) for m in cap.macros_for(f,p)}
        if remove: macros.discard(remove)
        self.configuration.write_text("".join(f"#define {m} 1\n" for m in sorted(macros)))

    def cmd(self,*args):
        return subprocess.run([str(ROOT/"ffbuild"),"--workspace",str(self.base/"work"),"--upstream-dir",str(self.src),"--yes",*args],
                              env=self.env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)

    def test_plan(self):
        p=self.cmd("plan","--version","8.1","--os","multi","--arch","both")
        self.assertEqual(p.returncode,0,p.stdout)
        self.assertIn("winarm64",p.stdout)
        self.assertIn("BtbN default",p.stdout)
        p=self.cmd("plan","--version","7.1")
        self.assertNotEqual(p.returncode,0,p.stdout)

    def test_versions_excludes_old(self):
        p=self.cmd("versions")
        self.assertEqual(p.returncode,0,p.stdout)
        self.assertIn("8.1",p.stdout)
        self.assertNotIn("7.1",p.stdout)

    def test_build_default_name_then_custom(self):
        for args, filename in [((), "ffmpeg-fixture-linux64-gpl-8.1.tar.xz"),(("--name","medusa-ffmpeg"), "medusa-ffmpeg-fixture-linux64-gpl-8.1.tar.xz")]:
            p=self.cmd("build","--version","8.1","--profile","full",*args)
            self.assertEqual(p.returncode,0,p.stdout)
            manifests=[x for x in (self.base/"work"/"builds").glob("*/*/manifest.json") if (x.parent/"artifacts"/filename).exists()]
            self.assertEqual(len(manifests),1,p.stdout)
            data=json.loads(manifests[0].read_text())
            self.assertEqual(data["status"],"PASS")
            self.assertEqual(data["artifacts"][0]["file"],filename)
            self.assertEqual(data["custom_name"],args[-1] if args else None)
            self.assertFalse(data["hardware_runtime_verified"])

    def test_missing_compiled_feature_quarantined(self):
        self.set_configuration("CONFIG_LIBQUIRC")
        p=self.cmd("build","--version","8.1","--profile","full")
        self.assertNotEqual(p.returncode,0,p.stdout)
        m=next((self.base/"work"/"builds").glob("*/*/manifest.json"))
        self.assertEqual(json.loads(m.read_text())["status"],"FAIL")
        self.assertFalse(list((m.parent/"artifacts").iterdir()))
        self.assertTrue(list((m.parent/"quarantine").iterdir()))

    def test_reject_unsafe_name(self):
        p=self.cmd("plan","--version","8.1","--name","../escape")
        self.assertNotEqual(p.returncode,0,p.stdout)

if __name__=="__main__": unittest.main()
