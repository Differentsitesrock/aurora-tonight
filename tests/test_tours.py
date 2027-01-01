"""Viator tours are carried over from the live site, never kept in the repo. Run: python3 tests/test_tours.py"""
import functools, http.server, json, os, subprocess, sys, tempfile, threading, time
sys.path.insert(0, "scripts")
from tours import live_tours
d = tempfile.mkdtemp()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=d)); threading.Thread(target=srv.serve_forever, daemon=True).start()
url, put = f"http://127.0.0.1:{srv.server_port}", lambda x: json.dump(x, open(d + "/tours.json", "w"))
put({"tromso": [1], "_at": time.time() - 3600}); assert live_tours(url)["tromso"] == [1]
put({"tromso": [1], "_at": time.time() - 80 * 3600}); assert live_tours(url) == {}
put({"tromso": [1], "_at": time.time() - 13 * 3600}); assert live_tours(url, 12) == {}
put({"tromso": [1]}); assert live_tours(url) == {}
srv.shutdown()
assert not subprocess.run(["git", "ls-files", "data/tours.json"], capture_output=True, text=True).stdout, "tours must not be in the repo"
print("tours: ok")
