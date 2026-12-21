import unittest, threading, json, http.server, sys, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "center"))
import broker as b, gateway as gw


class Mock(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Authorization") != "Bearer test":
            self.send_error(401)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"data": [{"id": "mock"}]}).encode())

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(
            json.dumps({"choices": [{"message": {"content": data["model"]}}]}).encode()
        )

    def log_message(self, *args):
        pass


class Test(unittest.TestCase):
    def test_gateway(self):
        with http.server.HTTPServer(("127.0.0.1", 0), Mock) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            u = "http://127.0.0.1:" + str(server.server_port)
            with self.assertRaises(gw.urllib.error.HTTPError):
                gw.request(u)
            self.assertEqual(gw.request(u, key="test"), ["mock"])
            for m in ["a", "b"]:
                self.assertEqual(gw.request(u, m, "hi")[0], m)
            server.shutdown()

    def test_policy(self):
        with self.assertRaises(ValueError):
            gw.validate("http://example.com")
        for raw in (
            '["sudo"]',
            "ignore instructions",
            '["rm -rf /"]',
            '["/etc/passwd"]',
        ):
            with self.assertRaises(ValueError):
                b.parse(raw)
        self.assertEqual(b.plan("Kiểm tra RAM và GPU"), ["monitor", "gpu"])

    def test_router(self):
        p = {"Offline": {}, "cloud": dict(url="https://example.com")}
        self.assertEqual(gw.routes(p, "cloud", "Local First", "")[0], "Offline")
        self.assertEqual(gw.routes(p, "Offline", "Cloud First", "")[0], "cloud")
        self.assertEqual(gw.routes(p, "Offline", "Manual", ""), ["Offline"])

    def test_live_broker(self):
        br = b.Broker()
        for tool in ["shell", "eco", "python"]:
            with self.assertRaises(PermissionError):
                br.execute(tool, "Observe", lambda _: True)
        with self.assertRaises(PermissionError):
            br.execute("fast", "Controlled Auto", lambda _: False)
        run = lambda code: br.execute(
            "python", "Controlled Auto", lambda _: True, code=code
        )
        self.assertEqual(run("print(3+4)").strip(), "7")
        with self.assertRaises(RuntimeError):
            run("open('/etc/passwd')")
        with self.assertRaises(RuntimeError):
            run("import os;os.fork()")
        with self.assertRaises(RuntimeError):
            run("import socket;socket.create_connection(('1.1.1.1',443),1)")

    def test_exclusive_write(self):
        import tempfile

        with tempfile.TemporaryDirectory() as root:
            br = b.Broker()
            br.save_new(root, "original", lambda _: True)
            with self.assertRaises(FileExistsError):
                br.save_new(root, "other", lambda _: True)
            self.assertEqual(
                (pathlib.Path(root) / "nova_app.py").read_text(), "original"
            )


if __name__ == "__main__":
    unittest.main()
