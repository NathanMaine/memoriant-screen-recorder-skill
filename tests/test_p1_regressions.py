"""The skill's Step 1 permission test, run with stubbed recorder tools.

`ffmpeg` and `screencapture` are stubs placed first on PATH, so nothing on the
real screen is read or recorded. `screencapture` always fails, as the skill says
it does inside Claude Code.
"""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "skills" / "screen-recorder" / "SKILL.md"

FFMPEG = """#!/bin/bash
for a in "$@"; do
    if [[ "$a" == "-list_devices" ]]; then
        echo "[AVFoundation indev @ 0x0] [1] Capture screen 0" >&2
        exit 1
    fi
done
[[ -n "${STUB_DENIED:-}" ]] && exit 1
printf stub > "${@: -1}"
"""


class PermissionTestBlock(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        bin_dir = self.home / "bin"
        bin_dir.mkdir()
        for name, body in (("ffmpeg", FFMPEG), ("screencapture", "#!/bin/bash\nexit 1\n")):
            (bin_dir / name).write_text(body)
            (bin_dir / name).chmod(0o755)
        self.path = f"{bin_dir}:/bin:/usr/bin"

    def run_block(self, **env):
        text = SKILL.read_text()
        section = text.split("**Screen Recording permission test (macOS):**")[1]
        block = re.search(r"```bash\n(.*?)```", section, re.DOTALL).group(1)
        return subprocess.run(
            ["/bin/bash", "-c", block], cwd=self.home, capture_output=True,
            text=True, timeout=30, check=False,
            env={"HOME": str(self.home), "PATH": self.path, **env})

    def test_granted_permission_is_reported_as_granted(self):
        result = self.run_block()
        self.assertIn("Screen Recording permission granted", result.stdout,
                      result.stdout + result.stderr)
        leftovers = list((self.home / ".memoriant").rglob("*.mov"))
        self.assertEqual(leftovers, [])

    def test_denied_permission_is_reported_as_not_granted(self):
        result = self.run_block(STUB_DENIED="1")
        self.assertIn("permission NOT granted", result.stdout,
                      result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
