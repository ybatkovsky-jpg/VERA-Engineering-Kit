# State

VEK-03B COMPLETE — sanitized audited kit v0.2 imported via owner-assisted transfer (commit 202fba7).
Source archive SHA256 591174a813d631503985e8a9513f55c7b975dd4264efb3b34c8c2d5b07ae4242. Sanitized deliverable VERA-v0.2-sanitized-import.zip SHA256 A7E21789B05788390E4521E1EB18B20E84BCC3EEE3018EB88F1A9EC179ED4C95.
Imported 19/19 sanitized files at repo root; manifest hashes verified 17/19. ROADMAP.md and STATE.md intentionally kept as repository project docs; AGENTS.md preserved. README.md is the sanitized kit README. No secrets, customer data or private identifiers found in the sanitized files.
Verification: `python scripts/verify.py` PASS (11 locked tools, 0 errors; static package checks only). `git diff --check` reports only trailing whitespace in imported AUDIT.md and PILOT.md, preserved byte-for-byte from the sanitized archive. Runtime tests and external tool execution not started.
Next: VEK-04 — SQLite queue (PENDING/RUNNING/VERIFYING/DONE/FAILED/BLOCKED), atomic claim, lease, recovery of interrupted tasks, double-run guard, retry limit, runtime tests and evidence. No merge to main, no production or other-repo changes.

## VEK-04 candidate — HOLD
Remote readback of STATE.md, AUDIT.md, upstream-lock.json and scripts/verify.py confirmed import presence; no independent full manifest rerun. Queue implementation commit 34e800264c2680c4791d6756ed12df57898e338d; six unittest cases commit 2ff40376b054c22b4a27f4a00b3b26d2a732bc2f. Changed files: orchestrator/task_queue.py, tests/test_task_queue.py. Runtime tests NOT RUN in this cycle. Run `python -m unittest discover -s tests -v` on exact candidate. Lease fencing protects database transitions only; expired workers may still execute external effects. Before real executor integration require process termination/containment and idempotent effects. Next: runtime verification, multiprocess crash recovery and stale VERIFYING tests; no acceptance or merge yet.

## VEK-04B — HOLD pending runtime
Owner-reported Windows Python 3.12.10 run on 93c27cb701074b9857192df9d09c6fe9069ef620: `python -m unittest discover -s tests -v` -> Ran 6 tests, FAILED (errors=1), WinError 32 during temporary database cleanup in test_recovery_and_fencing. Fix: explicit closing around SQLite transaction in expire helper. Test-only candidate db2bd87a0ab10aa817feb6408a81cb3991d78c51 adds spawn multiprocess contention, terminated worker with real lease expiry, stale VERIFYING fencing. Nine tests expected; NOT RUN by reviewer. Run exact candidate on Windows and report full output and exit code. VEK-05 remains HOLD. No product code changes in remediation.

## VEK-04B — ACCEPTED (mock scope)
Owner-reported runtime evidence, exact SHA 139a99ed27dcfd1c8ff8658af3594b550eabf13e, Windows 11 Pro NT 10.0.26100.0, Python 3.12.10. `python scripts/verify.py`: PASS, 11 locked tools, errors [], exit 0. `python -m unittest discover -s tests -v`: 9/9 OK in 4.637s, exit 0. Ten additional full runs: 9/9 each, 4.258–4.937s, all exit 0. `git diff --check`: exit 0; `git status --short`: only generated pycache reported. Evidence supplied by owner, not independently rerun. VEK-04B accepted for mock execution only; real external effects remain gated. Next VEK-05.

## VEK-05 — candidate HOLD
Implementation 10da6a02815c30002b8192c64ffb02cc80aec465: orchestrator/scheduler.py, synchronous mock executor, default 180-second monotonic idle watchdog, immediate draining, expired lease recovery, stop event. Tests 12b02a7fa1ae164abc4c8d1946923182f611f8f8: tests/test_scheduler.py, six additional cases. Expected total 15; runtime NOT RUN. Run `python scripts/verify.py`, `python -m unittest discover -s tests -v`, `git diff --check` on exact candidate. Limitations: watchdog is cooperative, not independent of a blocked executor; mock type check is not a security sandbox; no real executor, no external side effects. Next: runtime acceptance and independent watchdog/process containment before real Codex. No merge.

## VEK-05 — ACCEPTED (mock scope)
Owner-reported Windows 11 Pro / Python 3.12.10 evidence on exact 35edff58927a12c38afbdf61c2e5bfacfeb70963. `python scripts/verify.py`: PASS, 11 locked tools, errors [], exit 0. `python -m unittest discover -s tests -v`: 15/15 OK in 4.578s, exit 0; five repeats 15/15 each, 4.464–5.260s, exit 0. `git diff --check`: exit 0. `git status --short`: generated pycache only. Not independently rerun. Cooperative watchdog limitation remains. Next VEK-06 mock E2E and fail-closed Codex adapter stub; real execution prohibited.

## VEK-06 — candidate HOLD
Published adapters/codex.py c53046d85eed2543a98faa089f52e025bbc03741; docs/ISOLATION.md 6bea0f6a0ea5a1a954473504d7972df2d067a302; scheduler integration bc797c6efdb2f5be2d7f00f2e78340d2917735fb; tests/test_acceptance.py fb797cad598bbb7b35238594af18788e4f8927ab. Five new E2E tests, expected total 20. Runtime NOT RUN. Commands: `python scripts/verify.py`; `python -m unittest discover -s tests -v`; `git diff --check`; `git status --short`. Mock adapter denies all non-mock modes, no subprocess/network implementation. OS isolation and independent supervisor not implemented or verified; no real Codex authorization. Next: exact candidate runtime acceptance, then mock pilot planning. No merge.

## VEK-06 — ACCEPTED (mock scope)
Owner-reported runtime on exact SHA 62906ce093a915152f15610e10d2531cfd442239, Windows 11 Pro, Python 3.12.10. `python scripts/verify.py`: PASS, exit 0. `python -m unittest discover -s tests -v`: 20/20 OK (5 acceptance, 6 scheduler, 9 queue), 4.986s, exit 0. Ten repeat runs: 20/20 each, 4.605–4.905s, all exit 0. `git diff --check`: exit 0; `git status --short`: generated pycache only. Evidence supplied by owner, not independently rerun. No OS isolation or real Codex authorization established. VEK-07 planning only; execution HOLD pending owner decision. No scope expansion or merge.

## VEK-07 — DRAFT / OWNER HOLD
Plan docs/VEK-07-MOCK-PILOT.md published in bf2b074aa2ae4fe7659710d875c022acc7c32075. Proposed synthetic workload, acceptance criteria, scope boundaries and explicit owner decisions. No pilot executed; no runtime evidence for VEK-07. No code changes, mock scope expansion, real Codex, merge or deployment. Next action: wait for explicit owner decision on mock pilot plan. Real execution separately HOLD until verified isolation and explicit approval.

## VEK-07 — OWNER APPROVED / CANDIDATE PUBLISHED / RUNTIME OPEN (2026-12-31)
Owner approved the mock pilot in docs/VEK-07-MOCK-PILOT.md and isolation design only.
This candidate (the commit containing this entry) adds scripts/vek07_mock_pilot.py and
docs/ISOLATION-DESIGN.md, updates the mock plan/runbook and this state. Parent
5de71c2268ecf367333ad092f40273614d5957f9; accepted VEK-06 runtime baseline
62906ce093a915152f15610e10d2531cfd442239. Read-only comparison before publication:
queue, scheduler, adapter, verify script, and three existing test files match baseline.
No product code, test suite, CI, real executor or actual isolation changes authorized.
Expected runtime: static verify PASS, 20 tests initial + ten repeats, workload
80 DONE / 20 FAILED with one attempt each, separate RUNNING/VERIFYING recovery and
fencing, two real 180s watchdog intervals, clean stop and evidence hashes.
Runtime NOT RUN by reviewer; no results, no VEK-07 acceptance. Owner will run exact
candidate on clean disposable clone using plan runbook and return report/summary,
regression logs, SHA256 evidence and status. Any failure or missing proof = HOLD.
Isolation design is not implementation or security assurance; all implementation and
real-pilot gates OPEN. Real Codex, main merge, production, secrets and other repositories
remain HOLD and require separate explicit owner approval.

## VEK-07 — FUNCTIONAL PASS — OWNER-REPORTED / OFFLINE GATE — OPEN / FINAL ACCEPTANCE — HOLD (2026-12-31)
Candidate d8da5caf28d6af2c95e3574354dc6d093685af01 (clean clone, detached HEAD; HEAD unchanged after run; working tree clean). Windows 11 Pro NT 10.0.26100.0, Python 3.12.10, PYTHONDONTWRITEBYTECODE=1. Run by owner/operator using the approved runbook: `python -B scripts/verify.py` PASS (11 locked tools, errors [], exit 0); initial + 10 repeat `python -B -m unittest discover -s tests -v` each Ran 20 tests OK exit 0; baseline diff 62906ce093a915152f15610e10d2531cfd442239..HEAD for orchestrator/adapters/tests/scripts/verify.py exit 0; candidate diff check exit 0; `python -B scripts/vek07_mock_pilot.py --candidate-sha d8da… --output pilot` exit 0, elapsed 365.593 s, errors [], phases workload/recovery/watchdog PASS, DONE 80 / FAILED 20, 100 unique claims, 200 successful transitions, attempts=1 each. Recovery recovered_count=2 (RUNNING and VERIFYING), attempts=2, stale renew/transition rejected, distinct new tokens. Watchdog configured 180 s, waits 180.016 s and 180.000 s, observed tick intervals [180.016, 180.0] s, recover counts [0,0,1], abandoned lease recovered on next tick (attempts=2), clean_stop true. `git diff --check` exit 0; git status clean; pilot SHA256SUMS verified. Evidence published at evidence/VEK-07/ (report.json, summary.json, three SQLite files, logs, SHA256SUMS).
VEK-07 FUNCTIONAL PASS — OWNER-REPORTED. VEK-07 OFFLINE GATE — OPEN: the host network was not disconnected for this first run; the harness enforces only in-process Python socket/subprocess/os.system tripwires (guard_scope: tripwires only, not OS containment). No network calls or external effects observed, but the runbook's offline-runtime condition is not proven. VEK-07 FINAL ACCEPTANCE — HOLD pending a full runbook rerun on the same candidate d8da5caf28d6af2c95e3574354dc6d093685af01 with the network disabled, recorded in a separate evidence directory, and review of primary evidence. Initial results preserved. Isolation design docs/ISOLATION-DESIGN.md published; implementation/activation HOLD. Real Codex, main merge, production, secrets and other repositories remain HOLD and require separate explicit owner approval.

## VEK-08 — DRAFT / IMPLEMENTATION CANDIDATE / ACTIVATION HOLD (2027-01-02)
Owner authorized development of a disabled-by-default local inference adapter and
separate Draft PR on the VEK orchestrator feature stack; main, production and
existing mock mode are unchanged. Baseline 0e41c4f63bf61535dc95b9df632257e01e84f07a.
Added adapters/local_model.py, orchestrator/local_pilot.py, tests/test_local_model.py
scripts/vek08_loopback_stub.py and docs/VEK-08-LOCAL-MODEL.md; roadmap records the proposed stage. Existing
mock queue/scheduler/Codex adapter and 20 tests are not modified. Fixed loopback
endpoint, strict synthetic gate, independent typed verification, bounded inputs
and responses, disposable queue; no automatic executor, server start, external
tool use or provider fallback. This does not establish OS isolation or activate
the adapter. Prior separate exploratory local tests: Qwen 4B 2/3, Qwen 27B 6/8 raw
JSON, 8/8 with schema, 4 denied out-of-scope fixtures before inference; Gemma 26B
comparison remains open. See VEK-08 specification for acceptance and explicit
gates. Existing VEK-07 offline-runtime/final acceptance remains HOLD; arbitrary
real execution, real Codex, production, credentials, other repositories, merge
and deployment remain HOLD. No real client activation or target-host acceptance
claimed. Next: independent review and exact-candidate evidence; separate owner
approval of constrained live synthetic pilot only after required isolation checks.

Implementation candidate evidence: cloud scratch Python 3.12.16; pinned source
text subset, not a full checkout. Original modules/tests/verify/lock Git blob SHA
match baseline. Static verifier PASS (11 tools); 46/46 unittest PASS (20 existing
+ 26 new, last run 3.580 s); explicit loopback stub HTTP PASS; no real inference
via the adapter and no external network from tests. Full checkout, Windows and
independent review remain OPEN.
