# VEK-07 — mock pilot proposal
Status: OWNER APPROVED — mock-only pilot; runtime acceptance OPEN (31 December 2026).
Accepted mock baseline: 62906ce093a915152f15610e10d2531cfd442239.
Runtime acceptance recorded in 5ee2fd20c7f9460fa920255349679fc6de34633d.

## Scope
Use existing mock adapter, queue and scheduler without extending their capabilities.
Disposable local directory, synthetic task IDs and payloads mock:pass/mock:fail only.
No real Codex, subprocess executor, network calls, credentials, customer data, production, other repositories, global configuration changes, paid services or merge.
Test harness may spawn synthetic test workers as already accepted in VEK-04B.
Owner has approved this mock-only plan; operator executes on disposable workspace after verifying exact candidate.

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
Mock pilot: APPROVED by owner 2026-12-31; results pending local runtime evidence.
Isolation design ONLY authorized; implementation and activation remain HOLD.
Real Codex, main merge, production, secrets and other repositories HOLD; each requires separate explicit approval.
No pilot results claimed. The harness is separate from unchanged VEK-06 product modules and 20 existing tests.

## Operator runbook (Windows PowerShell, Python 3.12)
Exact candidate: the published commit containing this runbook, harness, design and STATE update.
Use the full commit SHA supplied in the handoff, not a moving branch. Runtime is not run by the reviewer.
Clone/fetch this repository into a fresh disposable checkout first, then disconnect/block network
for the runtime phase. Keep external credentials out of the test environment. No global
settings changes. Run from repository root; the evidence directory must not exist and must be
outside checkout. Operator chooses a fresh external directory. Examples below use only local
runtime commands after clone; the Git operations are local read-only.

```powershell
$expected = 'PASTE_EXACT_40_HEX_CANDIDATE_FROM_HANDOFF'
$sha = (git rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0 -or $sha -ne $expected) { throw 'Wrong candidate' }
if (git status --porcelain --untracked-files=all) { throw 'Checkout not clean' }
git diff --exit-code 62906ce093a915152f15610e10d2531cfd442239 HEAD -- orchestrator adapters tests scripts/verify.py
if ($LASTEXITCODE -ne 0) { throw 'Mock baseline differs' }
git diff --check 5de71c2268ecf367333ad092f40273614d5957f9 HEAD
if ($LASTEXITCODE -ne 0) { throw 'Candidate diff check failed' }
$evidence = Join-Path ([System.IO.Path]::GetTempPath()) ('vek07-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $evidence -ErrorAction Stop | Out-Null
$env:PYTHONDONTWRITEBYTECODE = '1'
@("candidate=$sha", "OS=$([Environment]::OSVersion.VersionString)", "python=$(python --version)") |
  Set-Content (Join-Path $evidence 'environment.txt')
python -B scripts/verify.py 2>&1 | Tee-Object -FilePath (Join-Path $evidence 'verify.log')
if ($LASTEXITCODE -ne 0) { throw 'Static verify failed' }
# One initial run + ten repeats.
for ($i=0; $i -le 10; $i++) {
  python -B -m unittest discover -s tests -v 2>&1 |
    Tee-Object -FilePath (Join-Path $evidence ('unittest-{0:D2}.log' -f $i))
  if ($LASTEXITCODE -ne 0) { throw "Regression run $i failed" }
}
python -B scripts/vek07_mock_pilot.py --candidate-sha $sha --output (Join-Path $evidence 'pilot') 2>&1 |
  Tee-Object -FilePath (Join-Path $evidence 'pilot-console.log')
$pilotExit = $LASTEXITCODE
"pilot_exit=$pilotExit" | Set-Content (Join-Path $evidence 'pilot-exit.txt')
git diff --check 2>&1 | Tee-Object -FilePath (Join-Path $evidence 'diff-check.log')
$diffExit = $LASTEXITCODE
$after = (git rev-parse HEAD).Trim()
$status = @(git status --porcelain --untracked-files=all)
@("candidate_after=$after", "diff_exit=$diffExit", "status_lines=$($status.Count)") + $status |
  Set-Content (Join-Path $evidence 'final-state.txt')
# Check every harness artifact hash, then hash outer evidence files.
$pilot = Join-Path $evidence 'pilot'
$manifest = Join-Path $pilot 'SHA256SUMS'
foreach ($line in Get-Content $manifest) {
  if ($line -notmatch '^([0-9a-f]{64})  ([a-zA-Z0-9_.-]+)$') { throw 'Invalid manifest entry' }
  $want = $Matches[1]; $name = $Matches[2]
  if ((Get-FileHash -Algorithm SHA256 (Join-Path $pilot $name)).Hash.ToLowerInvariant() -ne $want) { throw "Hash mismatch: $name" }
}
$evidenceFiles = @(Get-ChildItem -LiteralPath $evidence -File -Recurse | Sort-Object FullName)
$evidenceFiles | ForEach-Object {
    "$((Get-FileHash -Algorithm SHA256 $_.FullName).Hash.ToLowerInvariant())  $($_.FullName.Substring($evidence.Length+1))"
  } | Set-Content (Join-Path $evidence 'EVIDENCE-SHA256.txt')
if ($pilotExit -ne 0 -or $diffExit -ne 0 -or $after -ne $sha -or $status.Count -ne 0) {
  throw 'HOLD — preserve evidence and report failure'
}
Get-Content (Join-Path $pilot 'summary.json')
Write-Output "Evidence directory: $evidence"
```

If any command fails, preserve existing evidence and report exact exit/error; do not
rerun in the same output directory, discard failures or modify tests. Check all eleven
regression logs explicitly for 20 tests and OK. Verify OS/Python and candidate SHA.
Expected: verify PASS (11 locked tools, no errors), initial and 10 repeat runs each
20/20 OK; 100 workload tasks, 80 DONE and 20 FAILED, one attempt per task, 100 unique
observed claims, 200 successful transitions; separate recovery DB has two tasks, real
lease expiry and distinct second tokens, stale renew/transition rejected before and after
reclaim including stale DONE while new lease is VERIFYING, both DONE after restart.
Recovery simulates abandoned leases (no live worker); existing regression includes
multiprocess crash/expiry. Separate watchdog DB: no workload pollution; default 180,
two real complete waits, recover counts [0,0,1] and both observed tick intervals within
179.9–195 s (observation tolerance, not hard SLA). Abandoned lease inserted during second
wait, expected DONE/attempts=2 on next eligible tick; stop after that tick. Total watchdog
phase roughly six minutes: do not shorten, freeze time, or suspend host.
Harness exits 0 on all three phases passing, 1 on phase failure; setup errors may exit
nonzero before a report. Output report.json, summary.json, three SQLite files and
SHA256SUMS when phases complete. Partial evidence on caught failures; preserve it.
Checks on common socket/process APIs are tripwires only, not a network monitor/OS boundary.
Operator must confirm runtime was offline, no unexpected external effects, and clean
checkout after run. Return console/summary, full report, all logs and hash manifest
(with evidence review before publishing; synthetic only, redact host paths if necessary).
Reviewer verifies hashes, individual rows/events, baseline and runtime output, then
publishes evidence and records acceptance (or HOLD) in STATE.md. No acceptance on plan,
static readback or a self-reported summary alone.
