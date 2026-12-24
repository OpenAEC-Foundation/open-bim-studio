# SPDX-License-Identifier: MPL-2.0
"""Exercise the platform loader without a customer profile or Blueprint."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
CC = shutil.which(os.environ.get("CC", "cc"))


@unittest.skipUnless(CC, "Set CC to a GCC-compatible C compiler")
class StyleSessionTest(unittest.TestCase):
    def test_only_desktop_sessions_use_the_local_adapter(self):
        windows = sys.platform == "win32"
        mac = sys.platform == "darwin"
        lib = "obs_huisstijl.dll" if windows else (
            "libobs_huisstijl.dylib" if mac else "libobs_huisstijl.so"
        )
        libs = ["-lshell32", "-lole32", "-luuid", "-luser32"] if windows else (
            [] if mac else ["-ldl", "-pthread"]
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            probe = path / ("probe.exe" if windows else "probe")
            source = path / "probe.c"
            source.write_text("""
#include <stdint.h>
#include <stdio.h>
extern int64_t obs_platform_style(int64_t, char *, int64_t);
int main(void) {
    for (int i = 0; i < 4; ++i)
        printf("%d ", (int)obs_platform_style(i, NULL, 0));
    return 0;
}
""", encoding="utf-8")
            subprocess.run([CC, "-std=c11", source, ROOT / "platform/obs_platform.c",
                            *libs, "-o", probe], check=True)

            def read_style(managed):
                env = os.environ.copy()
                env.pop("OPENAEC_BEHEERD", None)
                if managed is not None:
                    env["OPENAEC_BEHEERD"] = managed
                return subprocess.check_output([probe], env=env, text=True).split()

            self.assertEqual(read_style(None), ["0"] * 4)
            source.write_text("""
#include <stdint.h>
#ifdef _WIN32
__declspec(dllexport)
#endif
int64_t obs_style_v1(int64_t slot, char *bytes, int64_t capacity) {
    return slot + 1;
}
""", encoding="utf-8")
            shared = ["-dynamiclib"] if mac else ["-shared"]
            if not windows:
                shared.append("-fPIC")
            subprocess.run([CC, *shared, source, "-o", path / lib], check=True)
            for value in (None, "", "0", "1", "10", "01", "true", "1 "):
                with self.subTest(managed=value):
                    expected = ["0"] * 4 if value == "1" else ["1", "2", "3", "4"]
                    self.assertEqual(read_style(value), expected)
