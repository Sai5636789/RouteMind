"""Local smoke test: load_test.run against a throwaway loopback server."""
import http.server, threading, unittest
import load_test

class LoadTestSmoke(unittest.TestCase):
    def test_run_against_local_server(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                body = b'{"status":"ok"}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            def log_message(self, *args):
                pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        port = server.server_address[1]
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            summary = load_test.run(f"http://127.0.0.1:{port}", "/api/v1/health",
                                    requests=50, concurrency=10, headers={})
        finally:
            server.shutdown()
        self.assertEqual(summary["statuses"], {200: 50})
        self.assertGreaterEqual(summary["p95_ms"], summary["p50_ms"])

if __name__ == "__main__":
    unittest.main()
