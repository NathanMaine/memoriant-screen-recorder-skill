# Audit and plan: memoriant-screen-recorder

## 1. Platform intent and definition of successful completion

A Claude Code plugin (skill, agent, `scripts/record.sh`, `scripts/demo-all.sh`) that records the screen or a chosen window on macOS/Linux and saves video and/or GIF.

- **Outcome:** the plugin loads; the chosen area is recorded; `stop` finalizes the file and copies the chosen formats to the save directory.
- **Failure semantics:** success is only reported for a recorder that is actually running or has actually finished; unanswered prompts take their documented defaults.
- **Boundaries:** local only; records only what the user chose.
- **Verification:** `claude plugin validate .`, `bash -n scripts/*.sh`, `python3 -m unittest discover -s tests -v`. Tests stub `uname`, `ffmpeg`, `screencapture` and `osascript`; nothing real is recorded.

## 2. Baseline health

| Check | Result |
|---|---|
| Tests | none existed (0/0/0) |
| `claude plugin validate .` (2.1.207) | failed, 1 error: `agents: Invalid input` |
| `bash -n scripts/*.sh` | passed |
| Linter / typechecker | none configured; `shellcheck` not available |

## 3. Findings

Line numbers refer to the original files.

| ID | Severity | Status | Category | Location | Gap / failure mode | Proposed fix | Verification |
|---|---|---|---|---|---|---|---|
| F1 | P0 | COMPLETED | Manifest | `.claude-plugin/plugin.json` `agents` | `"./agents/"` is rejected, so the plugin fails to load | Remove the key; `agents/` is discovered by default | `test_manifest_is_valid` |
| F2 | P0 | COMPLETED | Correctness | `scripts/record.sh:328-329`, `:342` | The window table function runs in `$(...)`, so its arrays are lost. Picking any window ends with `WIN_POSITIONS[$pick_num]: unbound variable`; pick mode is the default | Run it in the current shell and return the count in a variable | `test_pick_mode_records_the_chosen_window` |
| F3 | P1 | COMPLETED | Install docs | `README.md` Install and Cross-Platform sections | `/install` is not a Claude Code plugin command; the marketplace route depends on a manifest that fails `claude plugin validate` in a local checkout of that repository | Clone into `~/.claude/skills/` | `test_documented_clone_destination_loads_plugin` |
| F4 | P1 | COMPLETED | Correctness | `scripts/record.sh:359`, `:481` | With no interactive input, `read` returns non-zero and `set -e` exits: `start fullscreen` never records, and `stop` ends the recording but saves nothing to the destination | Treat end of input as the documented default | `test_unanswered_prompts_take_the_documented_defaults` |
| F5 | P1 | COMPLETED | Silent failure | `scripts/record.sh:420-426` | A recorder that dies at launch (output is discarded) is still reported as recording | Check the process after one second | `test_recorder_that_dies_at_launch_is_reported` |
| F6 | P1 | COMPLETED | Contract | `skills/screen-recorder/SKILL.md` Step 1 vs "CRITICAL RULES" | Step 1 gives a `screencapture -x` permission test that the same file says never to use because it always fails in Claude Code; following it blocks recording | Replace with the ffmpeg test the script uses | `tests/test_p1_regressions.py` |
| F7 | P2 | OPEN | Reliability / privacy | `scripts/record.sh:452-456` | `stop` removes the PID file after 2 s without checking that the process exited; a recorder that ignores SIGINT keeps recording while reported stopped. Not observed with real tools | Poll, escalate to SIGTERM, keep the PID file on failure | Stub that ignores SIGINT |
| F8 | P2 | OPEN | Correctness | `scripts/record.sh:503` | Linux `.mp4` recordings are copied with a `.mov` name | Keep the source extension | Stub test with `uname` = Linux |
| F9 | P2 | OPEN | Half-wired | `agents/screen-recorder-agent.md`, `gemini-extension.json` | `/screen-record ...` commands and a `demo` subcommand are described; neither exists. The agent prefers `screencapture`, the skill says prefer ffmpeg | Align with the script | Review |
| F10 | P2 | OPEN | Stub | `scripts/demo-all.sh:118` | `--record` records a placeholder line, not a plugin demo | Document as a title-card script or implement | Review |
| F11 | P2 | OPEN | Paths | `skills/screen-recorder/SKILL.md` `./scripts/record.sh` | The relative path does not exist in the user's project | Use `${CLAUDE_PLUGIN_ROOT}/scripts/record.sh` | Run from another directory |
| F12 | P3 | OPEN | Docs | `skills/screen-recorder/SKILL.md` Overview | The CRITICAL RULES section was inserted mid-sentence | Move it | Review |
| F13 | P3 | OPEN | Robustness | `scripts/record.sh:58-65` | `ffmpeg -list_devices` exits non-zero, so under `pipefail` the fallback `5` is appended on a second line to the detected index. ffmpeg's parsing was not verified | Capture output first, then default when empty | Stub test |

## 4. Remediation batch, backlog and open decisions

**Batch (executed):** F1 to F5.

**Second pass (P1):** F6 completed. Step 1 now tests the permission with `ffmpeg`, as `scripts/record.sh` does, and deletes the test file. No open P1 findings.

**Deferred:** F7 to F13.

**Open questions (need a real macOS session, not run here):**
- Retina: the crop filter is given point coordinates. `SKILL.md` says scaling is automatic; README "Known Limitations" says they may need doubling. A wrong crop could record neighbouring windows.
- Whether background `screencapture -v` records and stops correctly on SIGINT.

**Open product decision:** restore the marketplace install instructions once that marketplace manifest validates.

## 5. Final health

| Check | Baseline | Final |
|---|---|---|
| Tests (pass/fail/error) | 0/0/0 | 8/0/0 (includes 2 second-pass tests) |
| `claude plugin validate` errors | 1 | 0 |
| `bash -n` | pass | pass |
