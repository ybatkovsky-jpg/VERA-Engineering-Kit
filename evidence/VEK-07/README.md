# VEK-07 mock pilot evidence (initial run)

Status: **VEK-07 FUNCTIONAL PASS — OWNER-REPORTED; OFFLINE GATE — OPEN; FINAL ACCEPTANCE — HOLD.**

- Candidate: `d8da5caf28d6af2c95e3574354dc6d093685af01` (clean clone, detached HEAD; HEAD unchanged after run; working tree clean).
- Environment: Windows 11 Pro, NT 10.0.26100.0; Python 3.12.10; `PYTHONDONTWRITEBYTECODE=1`.
- Scope: mock only. No real Codex, no external tools, no network calls, synthetic fixtures only.

## Commands and results

| Command | Result |
|---|---|
| `git checkout --detach d8da5caf28d6af2c95e3574354dc6d093685af01` | exact candidate, clean clone |
| `python -B scripts/verify.py` | PASS, 11 locked tools, errors [], exit 0 |
| `python -B -m unittest discover -s tests -v` | initial + 10 repeats: each Ran 20 tests, OK, exit 0 (logs `unittest-00.log` ... `unittest-10.log`) |
| `git diff --exit-code 62906ce093a915152f15610e10d2531cfd442239 HEAD -- orchestrator adapters tests scripts/verify.py` | exit 0 (mock baseline unchanged) |
| `git diff --check 5de71c2268ecf367333ad092f40273614d5957f9 HEAD` | exit 0 |
| `python -B scripts/vek07_mock_pilot.py --candidate-sha d8da5caf28d6af2c95e3574354dc6d093685af01 --output pilot` | exit 0, elapsed 365.593 s |
| `git diff --check`; `git status --porcelain --untracked-files=all` | exit 0; 0 lines (clean) |

## Harness results

- Overall: `status: PASS`, `errors: []`, phases `workload`, `recovery`, `watchdog` — all PASS.
- Workload: 100 synthetic tasks, DONE 80 / FAILED 20, one attempt each, 100 unique claims, 200 successful transitions.
- Recovery: recovered_count 2 (interrupted RUNNING and VERIFYING), attempts=2, stale renew/transition rejected, distinct new tokens; both DONE.
- Watchdog: configured interval 180 s; waits 180.016 s and 180.000 s; observed tick intervals [180.016, 180.0] s; recover counts [0, 0, 1]; abandoned lease injected during second wait, claimed and completed on the next tick (attempts=2); `clean_stop: true`.

## Artifact hashes

`pilot/SHA256SUMS` (produced by the harness):

- `b938f89c7a7a4348cb948f3112422c691a2b295adf2cc9510f2606e52706a5b8`  report.json
- `172393c0efa04a6e993129a61d27b65c1be2e76dfdb8054dcde58a906c86f28a`  summary.json
- `d28e1b97e5817e365d4e6f545e8933cf041364e15423c29fe9bb9f8a31805db9`  workload.sqlite3
- `128704a8746de0e01c446f9a5d36b90045317dd535052015c5d8409b73759150`  recovery.sqlite3
- `325abbc5089c3956dee3350065fa4b89a614b5918f30fb5de6489cf908db68ce`  watchdog.sqlite3

`SHA256SUMS` at this directory covers every published evidence file except itself.

## Offline gate (open)

The first run was executed with the host network **not disconnected**. The harness enforces only in-process Python tripwires for `socket.*`, `subprocess.Popen` and `os.system` (`guard_scope`: tripwires only; not OS containment). No network calls or external effects were observed and the checkout is clean, but the approved runbook's offline-runtime condition is **not proven** by this run.

Therefore:

- **VEK-07 FUNCTIONAL PASS — OWNER-REPORTED**
- **VEK-07 OFFLINE GATE — OPEN**
- **VEK-07 FINAL ACCEPTANCE — HOLD**

The initial results are preserved. A full runbook rerun on the same candidate `d8da5caf28d6af2c95e3574354dc6d093685af01` with the network disabled must be recorded in a separate evidence directory and reviewed before final acceptance.

## Publication note

In `unittest-*.log`, PowerShell error-record lines containing the local runner path were replaced with `<runner>`; the Python test output is unchanged. `verify.log` and `pilot-console.log` (originally PowerShell `Tee-Object` UTF-16LE) were converted to UTF-8 for publication; text content is unchanged. Pilot artifacts, `environment.txt` and the remaining files are unmodified copies of the initial run output.
