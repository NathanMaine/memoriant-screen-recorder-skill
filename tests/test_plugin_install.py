"""Plugin loads and the documented Claude Code install commands work.

Runs the local `claude` CLI against a throwaway config directory. Nothing is
cloned: the working tree is copied to the destination the docs name.
"""
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())["name"]


def install_lines():
    text = (ROOT / "README.md").read_text()
    lines = [line.strip() for line in text.splitlines()]
    gemini = json.loads((ROOT / "gemini-extension.json").read_text())
    command = gemini.get("install", {}).get("claude_code", "")
    return lines + [command.strip()]


@unittest.skipUnless(shutil.which("claude"), "claude CLI not on PATH")
class PluginInstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.env = dict(os.environ, HOME=tmp.name,
                        CLAUDE_CONFIG_DIR=str(self.home / ".claude"))

    def claude(self, *args):
        return subprocess.run(["claude", *args], env=self.env, cwd=self.home,
                              capture_output=True, text=True, timeout=60)

    def test_manifest_is_valid(self):
        result = self.claude("plugin", "validate", str(ROOT))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_documented_mcp_add_commands_run(self):
        for line in install_lines():
            if line.startswith("claude mcp add "):
                result = self.claude(*shlex.split(line)[1:])
                self.assertEqual(result.returncode, 0,
                                 f"{line!r}: {result.stderr}")

    def test_documented_clone_destination_loads_plugin(self):
        destinations = [shlex.split(line)[-1] for line in install_lines()
                        if re.match(r"git clone \S+ ~/\.claude/", line)]
        self.assertTrue(destinations, "no Claude Code clone command documented")
        for destination in destinations:
            target = self.home / destination[2:]
            shutil.rmtree(self.home / ".claude", ignore_errors=True)
            shutil.copytree(ROOT, target,
                            ignore=shutil.ignore_patterns(".git"))
            result = self.claude("plugin", "list", "--json")
            loaded = [p for p in json.loads(result.stdout or "[]")
                      if p["id"].split("@")[0] == NAME and p.get("enabled")
                      and not p.get("errors")]
            self.assertTrue(loaded, f"{destination}: {result.stdout}")


if __name__ == "__main__":
    unittest.main()
