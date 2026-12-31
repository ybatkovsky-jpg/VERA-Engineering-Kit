# VEK-07 — Real execution isolation DESIGN ONLY
Date: 2026-12-31. Status: DESIGN AUTHORIZED / NOT IMPLEMENTED / REAL CODEX HOLD.
This is a proposal, not a security certification or permission to create/activate an executor.
Existing mock adapter and scheduler remain unchanged. No real credentials, targets, commands,
network access, deployment or new configuration are authorized by this document.

## Threat model and goals
Treat task payloads, repository text, dependencies, hooks, tool output and model-generated
commands as hostile data. Threats: arbitrary execution; secret or source exfiltration;
path escape (symlinks, junctions, traversal, hardlinks); configuration poisoning; runaway
children; stale workers/replayed jobs; unexpected writes, costs or network traffic; host or
supervisor crash. Protect other repos, production, host identity and user files. A type check,
prompt, Python patch, SQLite lease or cooperative timer is not an OS security boundary.

## Proposed architecture and trust boundaries

```text
Owner approval (exact SHA, task and limits; deny by default)
         |
Trusted scheduler + durable queue (no worker DB access)
         |
Trusted supervisor + policy validator + independent timer
         |                  |-- append-only redacted evidence (outside sandbox)
         |                  |-- optional approved credential/egress broker (future, HOLD)
         v
Disposable VM + OS-restricted worker + isolated process group/job
         |-- read-only pinned inputs and approved tool binaries
         |-- fresh HOME/config/temp and writable single task workspace
         |-- bounded results via validated output channel
         v
Independent verifier -> stage only approved artifacts -> owner review
```

- Supervisor validates an immutable task envelope: task ID, unique attempt/generation, exact
  approved adapter and input SHA, project/allowed working directory, action scope, executable
  digest/argv schema, runtime/CPU/memory/disk/output/process limits, expiry and policy revision.
  Missing/mismatched authorization fails closed; no boolean/env switch enables real mode.
- Worker cannot read/write supervisor DB, approval store, broker credentials, other tasks
  or audit storage. No direct GitHub write, merge, production, messaging or deployment.
  Import/export via bounded, validated data channel; results staged outside original repo.
- Use an independently checked disposable VM per run/attempt as preferred first boundary on
  the owner's Windows host; no shared host folders, clipboard, browser sessions, drives,
  SSH agent, host sockets, or automatic forwarding. Input only via explicitly staged copy
  with hashes, verify provenance; no inherited user profile. Destroy after collection.
- Candidate Windows guest: non-admin dedicated low-privilege identity, ACL-isolated
  workspace/temp/profile; evaluate restricted token/AppContainer feasibility; separate desktop
  and deny service/scheduled task/COM broker escape routes. Job Objects for process containment,
  not a substitute for VM, file ACLs or egress controls. Verify supported Windows version,
  nested-job behavior and compatibility before approval.
- Candidate Linux guest: unprivileged user, user/mount/PID/network namespaces or comparable
  supported sandbox, read-only base, minimal mounts, no privilege escalation or host devices,
  seccomp/LSM as available. Dedicated cgroup v2 with CPU/memory/PID limits, no delegation
  permitting worker migration. Confirm actual kernel support and permissions. VM still bounds host.
- No reliance on text allowlists alone: deny shell interpolation, PATH search, user-controlled
  executables, unreviewed install hooks, MCP, plugins and network helpers. Canonicalize paths,
  reject reparse points/symlinks/hardlinks crossing boundary, protect against TOCTOU using
  handle-relative operations or equivalent verified OS mechanism. Enforce file policy with OS.
  Exact approved binary and argv; no automatic installation or upgrade.

## Supervisor, lifecycle and kill semantics
Separate process/security identity from worker, monotonic deadline independent of worker
progress and queue watchdog; bound output streaming, heartbeat, wall-time, CPU, RSS, disk,
process count and cost (if later applicable). Supervisor launches only after containment
created and proved; no startup race. On Windows proposed suspended launch, assign to
non-breakaway job with kill-on-close and resource limits, then resume; verify assignment
success and no inherited job handles. On Linux launch directly inside dedicated cgroup
before workload execution; use cgroup.kill where supported, verify empty cgroup.
No PID-only kill or reliance on cooperative signal. Stop/timeout/lease loss/parent death:
deny further broker calls, revoke attempt capability, terminate whole job/cgroup/guest,
wait for confirmed empty process tree and closed handles, record reason/exit code and
reconcile before retry. If termination cannot be verified, quarantine VM/task; no retry
or terminal success. Independent host-level watchdog must destroy/quarantine guest if
supervisor itself hangs/crashes. Test child, grandchild, detached child and parent death.
VM destruction is last resort, not a substitute for evidence of termination. No claimed
hard deadline from the 180s scheduler idle watchdog.

## Credentials and network
Default deny all egress/inbound incl. DNS, IPv6, loopback-to-host, metadata and local proxies.
No secrets in VM, env, argv, configs, logs or copied files. Fresh minimal explicit env,
dedicated HOME/CODEX_HOME; deny access to host credential stores, API tokens, SSH, Git
credential helpers and browser cookies. Prohibit global config mutation. Real model access
requires separate owner decision: a narrow broker outside sandbox with short-lived scoped
identity, rate/cost limits and allowlisted endpoint/method; never expose keys to worker.
Broker validates task/generation, refuses expired/revoked requests, rejects arbitrary URL,
redirect, DNS-rebinding, proxy/environment bypass, and all unapproved data. Network policy
enforced at guest and host gateway; measure traffic and test denied destinations. No network
when not needed. No secrets for initial mock/containment tests; no actual endpoint approved.
Consider feasibility of approved Codex authentication with broker; if unsupported, HOLD
rather than relax controls. Treat permitted model provider as external data transfer; explicit
data classification/owner approval required.

## Fencing, external effects and audit
Queue leases currently fence DB transitions only; they do not prove process death or
exactly-once effects. Supervisor owns lease renewal and generation-scoped capabilities.
If lease lost, stop before new attempt; external effects disabled by default. Where future
approved effects are necessary: broker only, deterministic operation key (task ID + logical
effect, not attempt token), durable intent/result journal, atomic dedup at receiver where
supported, reconcile unknown outcome before retry. If receiver cannot deduplicate or verify,
manual review/blocked, never blind retry. Never log lease tokens/credentials or raw sensitive
prompts. Audit: UTC timestamps + monotonic elapsed, policy digest, input/output SHA,
task/attempt ID, approval reference, start/stop/heartbeat, decision/denial, resource counters,
egress metadata, exit status, tree-empty check, reconciliation and verifier verdict.
Append-only outside sandbox, integrity hashes and retention/access policy; no claims of
tamper-proofing without independent validation. Export synthetic/redacted evidence only.

## Acceptance gates — all OPEN (design only)
| Gate | Required evidence before real candidate can be considered |
|---|---|
| I1 | Owner-approved threat model, platform, exact target/task, limits and implementation scope |
| I2 | Pinned build/runtime, dependency SBOM, security review, approved install artifacts |
| I3 | VM/OS identity + ACL/namespace adversarial negative tests: traversal, links, host/other repo, privilege, registry/config, credential access denied |
| I4 | Default-deny verified by traffic observations: DNS/IPv4/IPv6, host, metadata, alternate proxy; no inherited secrets; broker deny/expiry tests using mocks only |
| I5 | Independent supervisor real time test with synthetic process tree: hung, detached child, timeout, cancellation, lease loss, supervisor crash; no surviving descendants, resource bounds, confirmed quarantine on failure |
| I6 | Replay/concurrency, stale token, crash after intent/before result, idempotency/reconciliation; no duplicate external effects in mock receiver |
| I7 | Audit completeness, redaction, integrity, cleanup, rollback, failure retention; independent reviewer reproduces tests |
| I8 | Exact real adapter candidate approved separately; specific real test plan, approved data/endpoint, budget/time/identity, explicit start authorization; no main/production |

Proposed acceptance: zero unexpected external writes/network, zero credential exposure,
zero surviving tree members, zero unauthorized state transitions, complete audit for
every attempt. Set concrete hard time/CPU/memory/disk/process/output/budget ceilings and
kill grace only in owner-approved test plan. Any unexplained denial, bypass, survivor or
uncertain external effect -> HOLD. Containment test execution itself requires approval
of implementation and isolated environment; not authorized here.

## Risks, alternatives and owner decisions
- VM overhead vs local native sandbox: prefer disposable guest to avoid host file/identity
  exposure; native-only is not accepted unless independently demonstrated equivalent within
  agreed threat model. Neither eliminates kernel/hypervisor escape or side channels.
- Platform compatibility, unsupported Job Object/cgroup restrictions and worker launch race
  require testing; no weakening controls for convenience.
- Broker/provider may not support least privilege or bounded cost; keep real model HOLD.
- Clock/lease drift and interrupted writes require monotonic supervision, durable journal
  and reconciliation. Logs can leak data; redact and review before export.
- Owner must still select host/guest OS, operator/reviewer, fixture/target, retention,
  resource/time/budget limits, network and credential policy, rollback/emergency stop,
  and explicitly approve implementation. Then separate exact candidate and real pilot
  authorization; merge/main/production remain separately HOLD.

Official design references (read-only research, 2026-12-31):
- Microsoft Job Objects: https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects
- Microsoft job limits: https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_limit_information
- Microsoft restricted tokens: https://learn.microsoft.com/en-us/windows/win32/secauthz/restricted-tokens
- Linux cgroup v2: https://www.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html
These references establish platform mechanisms, not verification of our candidate.
