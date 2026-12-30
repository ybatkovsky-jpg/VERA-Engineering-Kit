"""Fail-closed interface. No subprocess or network implementation."""
from dataclasses import dataclass

@dataclass(frozen=True)
class MockResult:
    passed: bool
    mode: str = "mock"

class CodexAdapter:
    def execute(self, payload: str, *, mode: str = "mock") -> MockResult:
        if mode != "mock":
            raise PermissionError("Real Codex execution is disabled")
        if type(payload) is not str:
            raise TypeError("payload must be a string")
        return MockResult(passed=payload == "mock:pass")
