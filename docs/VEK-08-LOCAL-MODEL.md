# VEK-08 — local model adapter, separate synthetic pilot

**DRAFT / implementation candidate only / activation HOLD** — 2027-01-02.
Baseline `0e41c4f63bf61535dc95b9df632257e01e84f07a` (`feature/vek-orchestrator`).
Owner authorized development and a Draft PR with the adapter disabled by default.
Actual activation, operation on real data, real Codex, production, merge and deployment
are not authorized. The VEK-07 offline/final acceptance and the existing isolation
gates remain OPEN / HOLD. This is not a security certification.

## Prior evidence (independent exploratory inference, not VEK-08 runtime evidence)

A transient, local llama-server was tested on a 24 GiB GPU using only synthetic inputs,
then the processes were stopped and GPU memory returned to baseline:

| Model / format | Result |
|---|---|
| Qwen 3.5 4B Q4, JSON-object request | 2/3 (incorrect arithmetic) |
| Qwen 3.8 27B Q4, JSON-object request | 6/8 exact raw JSON; two correct contents wrapped in fences |
| Qwen 3.8 27B Q4, schema-constrained response | 8/8 exact; 706 local tokens, 4.98 s request time (excluding model load) |

Four out-of-scope synthetic envelopes were denied by a deterministic preflight
before inference in the exploration. This proves local feasibility, not security
isolation, general accuracy, cost savings or acceptance of the new code. Gemma 26B
is another candidate; no comparative result is claimed. Use a configured local
alias, not a hardcoded family; measure effective context, GPU/CPU/RAM use, accuracy
and time. Do not select a 160k context for short tasks without a benchmark.

## Architecture / trust boundary

- `adapters/local_model.py`: a standard-library client using fixed HTTP host
  `127.0.0.1`, operator-configured nonprivileged port, fixed POST path
  `/v1/chat/completions`, and an explicit short local model alias. No DNS,
  system proxy, redirects, authorization headers, model download, subprocess,
  shell, tool calls, file access or automatic provider fallback.
- `LocalModelConfig()` has `enabled=False`. Even an enabled config requires the
  explicit `synthetic-pilot` invocation mode. Neither is owner-approval proof;
  the external activation gate still applies. No environment-variable activation.
- Closed, typed envelope: `environment="offline_synthetic"`,
  `execution=false`, allowlisted action and tightly bounded fixture.
  No URLs, commands, credentials, real data or model selection inside tasks.
  Unknown or malformed tasks are BLOCKED before HTTP. Only these narrow fixture
  categories are implemented: extract_ci, normalize_ids, calculate_fixture,
  classify_log and route_advice (an advisory result, never permission to execute).
- Strict JSON-schema request; strict parse and independent deterministic
  verification against the fixture, including exact types/keys. Reject duplicates,
  nonfinite values, extra fields, tool calls, truncated output, Markdown fences,
  semantic mismatch, unsupported HTTP status and over-limit response. Do not
  downgrade verification because a model is plausible. Calculations themselves
  should be implemented deterministically in real systems.
- `orchestrator/local_pilot.py`: explicitly opt-in single bounded batch,
  new private temporary SQLite Queue, one attempt per synthetic task, existing
  lease transitions and fencing. No reuse of an existing queue, auto fallback,
  background scheduler or permanent daemon. Never modify/reclassify the accepted
  mock Scheduler or CodexAdapter; tests prove they still deny real executors.
  Only terminal states/attempts/reason codes/reported token counts leave the pilot;
  failure text and raw model output do not enter evidence.
- Limits: 16 tasks; UTF-8 input 8192 B, request 16384 B, response 65536 B,
  max completion tokens 256, configurable 1–30 s socket timeout and cooperative
  response deadline; queue lease 180 s. HTTP timeout/lease are not independent
  OS-enforced wall time or process-tree supervision. A deliberately malicious
  endpoint may hold response headers open; no hard-deadline claim.
- Trust the explicitly approved endpoint only after independently checking that
  it hosts the intended model locally and cannot relay data to an external
  provider. A loopback address, code checks, a schema and a prompt cannot establish
  OS isolation, endpoint identity, provider behavior or an absence of egress.
  No secret/user data even for synthetic-pilot activation; independent reviewer
  must verify containment and endpoint identity. See ISOLATION-DESIGN.md.

## Candidate acceptance criteria

1. Exact baseline and one Draft PR; no changes to main, existing mock modules/tests,
   policies or existing VEK-07 evidence. New adapter defaults disabled; no I/O
   and no queue creation without both technical opt-ins.
2. Scope/input validation occurs before inference, including malformed JSON, unknown
   action, non-synthetic environment, execution flag, extra fields, size limits.
3. Fixed loopback endpoint and path, selected local alias, no proxy/redirect,
   credentials or tool execution, bounded schema request and response.
4. Independent strict verification rejects unexpected shapes, duplicate keys,
   wrong types, wrong answers, tool or function results, Markdown fences, partial
   output and transport errors. Unknown results never DONE.
5. Disposable synthetic queue preserves one attempt/terminal state, reports
   rejection or failure, refuses lost fence and never consumes a production or mock queue.
6. Existing 20 tests unchanged and pass; new tests include the above,
   fake HTTP connection only (no model server, external network or real Codex).
   Run static verifier and complete unittest discovery on the exact candidate. A separate opt-in smoke uses a synthetic loopback HTTP stub, never a real model.
7. Document exact evidence and limitations. Before live use, separate owner approval,
   independent security review, verified local endpoint/model provenance and
   OS containment (network, credentials, limits, supervisor/termination) are required.
   No auto-start or activation by implementation.

## Proposed subsequent benchmark (HOLD until separately approved)

After approval, use a fresh isolated workspace and loopback server whose settings
and exact model identity are verified. Test the same held-out synthetic set
(30–50 diverse fixtures and adversarial cases) against Qwen 4B, Qwen 27B and
Gemma 26B where weights are present; record exact model/version, context settings,
input/completion tokens, peak VRAM/RAM, elapsed time (load separately), strict
schema/semantic pass, deterministic verifier failures, refusal and escalation.
Compare cost/quality to a separately authorized cloud baseline; do not infer savings
from local token count alone. Escalate failed verification for human review, never
auto-execute a model-suggested action. Activation and any future wider task types
need separate approval. No real data, cloud fallback, external credentials or
other repository writes in the pilot.

## Reproduce mock-backed verification

```sh
python -B scripts/verify.py
python -B -m unittest discover -s tests -v
python -B scripts/vek08_loopback_stub.py
```

The default unit tests neither start nor contact a server. The separate smoke explicitly starts a disposable loopback HTTP stub; it neither starts nor contacts an actual model. The isolated exploratory 27B
tests predate this candidate. A full checkout and target Windows runtime acceptance
are pending; VEK-08 remains a Draft until independently reviewed.

## Implementation candidate evidence

2027-01-02: isolated cloud scratch, Python 3.12.16; pinned baseline text files
materialized via repository connector (not a full checkout). Verified Git blob SHA
for both existing executors, queue, all three original test files, verify script
and upstream lock against baseline; unchanged. Static verifier PASS (11 locked
items) on the materialized files; all 46 tests OK, 20 original + 26 added, last
run 3.580 s; explicit loopback stub smoke PASS. No real model/server activation,
no external network from tests, no paid API. Exact candidate Git content is to be
verified after publishing; full-checkout and Windows runtime review remain OPEN.
