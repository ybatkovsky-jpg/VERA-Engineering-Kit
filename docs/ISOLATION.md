# VEK-06 isolation boundary

The adapter is a mock-only stub, not an operating-system sandbox.
No subprocess, shell, network, credentials, repository writes or external tool calls.
Real mode always raises PermissionError. No environment flag or approval boolean can enable it.

Before any real adapter implementation or activation, require separate owner approval and evidence of:
- disposable workspace and synthetic fixtures; no mounted production or other repositories;
- least-privilege OS identity, no inherited secrets, default-deny network;
- independent process supervisor, bounded runtime, termination of process tree;
- lease fencing plus idempotent external effects and reconciliation;
- explicit allowlist of commands and paths, audit trail and independent acceptance.

These gates are not implemented or verified in VEK-06. Real execution remains HOLD.
