"""Explicit synthetic HTTP smoke; binds only loopback, never a real model server."""
import json
from pathlib import Path
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Support execution by path from repository root without installing anything.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adapters.local_model import LocalModelAdapter, LocalModelConfig, PILOT_MODE


class Stub(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        size = int(self.headers["Content-Length"])
        assert 0 < size <= 16384
        data = json.loads(self.rfile.read(size))
        assert self.path == "/v1/chat/completions"
        assert data["model"] == "fixture-local"
        assert data["response_format"]["json_schema"]["strict"] is True
        assert "tools" not in data and "Authorization" not in self.headers
        body = json.dumps({"choices": [{"finish_reason": "stop", "message": {
            "role": "assistant", "content": '{"ids":["A","B"]}'}}],
            "usage": {"total_tokens": 55}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), Stub) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            adapter = LocalModelAdapter(LocalModelConfig(
                enabled=True, model="fixture-local", port=server.server_port))
            payload = json.dumps({"environment": "offline_synthetic",
                "execution": False, "action": "normalize_ids",
                "fixture": {"ids": ["B", "A", "A"]}})
            result = adapter.execute(payload, mode=PILOT_MODE)
            assert result.passed and result.output == {"ids": ["A", "B"]}
            assert result.local_tokens == 55
            print("LOOPBACK_STUB_HTTP_PASS; no real inference or external request")
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
