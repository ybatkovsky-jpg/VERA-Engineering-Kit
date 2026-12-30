# VEK-07 — mock pilot proposal
Status: DRAFT / HOLD. Planning only. No pilot execution authorized.
Accepted mock baseline: 62906ce093a915152f15610e10d2531cfd442239.
Runtime acceptance recorded in 5ee2fd20c7f9460fa920255349679fc6de34633d.

## Scope
Use existing mock adapter, queue and scheduler without extending their capabilities.
Disposable local directory, synthetic task IDs and payloads mock:pass/mock:fail only.
No real Codex, subprocess executor, network calls, credentials, customer data, production, other repositories, global configuration changes, paid services or merge.
Test harness may spawn synthetic test workers as already accepted in VEK-04B.
No pilot run until owner approves this plan.

## Proposed acceptance
1. Exact approved candidate, clean checkout; record OS, Python, SHA and commands.
2. Run python scripts/verify.py and python -m unittest discover -s tests -v: exit 0, all 20 existing tests pass; repeat 10 times with no failures.
3. Proposed synthetic pilot: 100 unique tasks (80 mock:pass, 20 mock:fail), all terminal, exactly 80 DONE and 20 FAILED, one attempt each, no lost tasks or duplicate claims.
4. Separate synthetic recovery fixture: interrupted RUNNING and VERIFYING, lease expiry, recovery within configured retry budget, stale token rejected; verify durable state after restart.
5. Idle watchdog: default 180 seconds; observe at least two idle intervals and recovery on next eligible tick. Record observed timings; cooperative watchdog is not a hard deadline or independent supervisor.
6. Stop cleanly, preserve queue state, record counts, attempts, elapsed times, errors and evidence hashes. No unexpected external effects. Any violation => HOLD, no expansion.
7. git diff --check exit 0; record git status, generated artifacts and exact evidence commit. Independent reviewer checks evidence before acceptance.

## Owner decisions required
- Approve or reject mock pilot, exact baseline, proposed workload, duration and acceptance thresholds.
- Select disposable host/workspace and operator/reviewer; approve evidence retention and publication of synthetic results only.
- Separately decide whether to fund/authorize design and implementation of real execution isolation; mock approval does not grant this.
- Before any real pilot: approve specific project, task scope, repository/worktree, permitted commands/files, OS identity, credential policy, network allowlist, time/resource/cost limits, emergency stop and rollback owner.
- Require verified OS containment, independent supervisor and process-tree termination, no inherited secrets, default-deny network, fenced/idempotent external effects and reconciliation, audit trail and independent acceptance per docs/ISOLATION.md.
- Explicit separate owner approval of exact real adapter candidate and real pilot execution only after all isolation gates pass. No approval inferred from mock acceptance.
- Merge to main and production deployment require separate approval and are outside this plan.

## Decision
Mock pilot: HOLD awaiting owner approval.
Real Codex: HOLD; isolation not implemented or verified.
No pilot results claimed. No code changes proposed in this planning step.
