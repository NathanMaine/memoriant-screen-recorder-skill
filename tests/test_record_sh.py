"""scripts/record.sh flows, with stubbed recorder tools.

`uname`, `ffmpeg`, `screencapture` and `osascript` are all replaced by stubs
placed first on PATH, so nothing on the real screen is read or recorded.
"""
import os
import signal
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "record.sh"

# Stands in for both recorders. Like ffmpeg, it installs its own SIGINT handler.
RECORDER = """
import os, signal, sys, time
args = sys.argv[1:]
home = os.environ["HOME"]
if "-version" in args:
    print("ffmpeg version 0.0-stub"); sys.exit(0)
if "-list_devices" in args:
    print("[AVFoundation indev @ 0x0] [1] Capture screen 0", file=sys.stderr)
    sys.exit(1)
recording = "-v" in args or ("-framerate" in args and "30" in args)
if recording:
    if os.environ.get("STUB_RECORDER_FAILS"):
        sys.exit(1)
    signal.signal(signal.SIGINT, lambda *a: sys.exit(0))
    with open(os.path.join(home, "recorder-args"), "w") as f:
        f.write(" ".join(args))
with open(args[-1], "w") as f:
    f.write("stub video")
if recording:
    null = os.open(os.devnull, os.O_RDWR)
    for fd in (0, 1, 2):
        os.dup2(null, fd)
    time.sleep(30)
"""

OSASCRIPT = """
import sys
if "every application process" in " ".join(sys.argv):
    print("Terminal|zsh|10|20|600|400")
    print("Editor|notes|30|40|801|601")
else:
    print("Terminal")
"""


class RecordScriptTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.record_dir = self.home / "rec"
        bin_dir = self.home / "bin"
        bin_dir.mkdir()
        for name, body in (("ffmpeg", RECORDER), ("screencapture", RECORDER),
                           ("osascript", OSASCRIPT),
                           ("uname", "print('Darwin')")):
            stub = bin_dir / name
            stub.write_text(f"#!{sys.executable}\n{textwrap.dedent(body)}")
            stub.chmod(0o755)
        self.env = {"HOME": str(self.home), "RECORD_DIR": str(self.record_dir),
                    "PATH": f"{bin_dir}:/usr/bin:/bin"}
        self.addCleanup(self.kill_recorder)

    def kill_recorder(self):
        pid_file = self.record_dir / ".recording.pid"
        if pid_file.exists():
            try:
                os.kill(int(pid_file.read_text()), signal.SIGKILL)
            except ProcessLookupError:
                pass

    def record(self, *args, answers="", **env):
        return subprocess.run(
            ["/bin/bash", str(SCRIPT), *args], input=answers, cwd=self.home,
            env={**self.env, **env}, capture_output=True, text=True,
            timeout=60)

    def test_pick_mode_records_the_chosen_window(self):
        result = self.record("start", "pick", answers="2\n\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        args = (self.home / "recorder-args").read_text()
        self.assertIn("crop=800:600:30:40", args)

    def test_unanswered_prompts_take_the_documented_defaults(self):
        started = self.record("start", "fullscreen")
        self.assertEqual(started.returncode, 0, started.stdout + started.stderr)
        stopped = self.record("stop")
        self.assertEqual(stopped.returncode, 0, stopped.stdout + stopped.stderr)
        saved = sorted(p.suffix for p in (self.home / "Desktop").iterdir())
        self.assertEqual(saved, [".gif", ".mov"])

    def test_recorder_that_dies_at_launch_is_reported(self):
        result = self.record("start", "fullscreen", answers="\n",
                             STUB_RECORDER_FAILS="1")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse((self.record_dir / ".recording.pid").exists())


if __name__ == "__main__":
    unittest.main()
