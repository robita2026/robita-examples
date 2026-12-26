"""Checks everything in this repository without an account.

    pip install -r examples/a2a/client/requirements.txt
    python -m unittest discover -s tests
"""

import json
import os
import re
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGINS = sorted(p.parent for p in (ROOT / "examples/plugins").glob("*/plugin.json"))
TEXT = {".md", ".py", ".mjs", ".json", ".txt", ".csv", ".toml", ".yml", ""}


def run(*command, stdin="", **env):
    return subprocess.run([str(c) for c in command], input=stdin, capture_output=True, text=True, timeout=60,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", **env})


def published_files():
    listed = run("git", "-C", ROOT, "ls-files", "-co", "--exclude-standard").stdout.splitlines()
    return [ROOT / name for name in listed if (ROOT / name).is_file()]


class Files(unittest.TestCase):
    def test_links_in_the_guides_lead_somewhere(self):
        for page in (f for f in published_files() if f.suffix == ".md"):
            for target in re.findall(r"\]\(([^)#]+)[^)]*\)", page.read_text(encoding="utf-8")):
                if "://" not in target:
                    self.assertTrue((page.parent / target).exists(), f"{page.relative_to(ROOT)} -> {target}")

    def test_every_picture_is_there_used_small_and_described(self):
        used = {"social-preview.png"}  # shown by GitHub when somebody shares the link
        for page in (f for f in published_files() if f.suffix == ".md"):
            text = page.read_text(encoding="utf-8")
            pictures = re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", text)
            pictures += [(alt, src) for src, alt in re.findall(r'<img src="([^"]+)" alt="([^"]*)"', text)]
            self.assertEqual(text.count("<img ") + text.count("!["), len(pictures), page.relative_to(ROOT))
            for alt, target in pictures:
                self.assertTrue(alt, f"{page.relative_to(ROOT)}: {target} has no description")
                if "://" not in target:
                    self.assertTrue((page.parent / target).is_file(), f"{page.relative_to(ROOT)} -> {target}")
                    used.add(Path(target).name)
        there = {f.name: f.stat().st_size for f in published_files() if f.parent == ROOT / "docs/images"}
        self.assertEqual(set(there), used)
        self.assertLess(max(there.values()), 700_000)

    def test_no_key_and_nothing_internal_is_published(self):
        bad = re.compile(r"rbk_[A-Za-z0-9]{8}|BEGIN [A-Z ]*PRIVATE KEY|gh[pousr]_\w{20}|192\.168\.|/srv/|/home/\w")
        for file in published_files():
            if file.suffix in TEXT and file != Path(__file__).resolve():
                self.assertIsNone(bad.search(file.read_text(encoding="utf-8")), file.relative_to(ROOT))

    def test_old_names_do_not_come_back(self):
        old = re.compile(r"pat_your|agent-plugins\.org/schemas/1\.0\.0|\"message/send\"|\"tasks/get\"")
        for file in published_files():
            if file.suffix in TEXT and file != Path(__file__).resolve():
                self.assertIsNone(old.search(file.read_text(encoding="utf-8")), file.relative_to(ROOT))


class Skills(unittest.TestCase):
    def test_every_skill_can_be_imported(self):
        result = run(sys.executable, ROOT / "tools/pack_skills.py", "--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.count("OK "), len(list((ROOT / "examples/skills").iterdir())))


class Plugins(unittest.TestCase):
    def test_every_plugin_passes_the_check(self):
        for plugin in PLUGINS:
            result = run(sys.executable, "-m", "robita_plugin_sdk.cli", "validate", plugin,
                         PYTHONPATH=str(ROOT / "tools/robita-plugin-sdk"))
            self.assertEqual(result.returncode, 0, f"{plugin.name}: {result.stderr}")

    def guard(self, tool, **tool_input):
        out = run(sys.executable, ROOT / "examples/plugins/mail-guard/hooks/mail_guard.py",
                  stdin=json.dumps({"tool_name": tool, "tool_input": tool_input})).stdout
        return json.loads(out)["decision"] if out else "no objection"

    def test_mail_guard(self):
        inside, outside = "Lena <lena@acmenova.example>", "x@other.example"
        self.assertEqual(self.guard("mail_send", to=[inside]), "no objection")
        self.assertEqual(self.guard("web_search", query="x"), "no objection")
        self.assertEqual(self.guard("mail_send", to=[inside], bcc=[outside]), "deny")
        self.assertEqual(self.guard("gmail_send_mail", to=outside), "deny")
        self.assertEqual(self.guard("mail_send", to=["x@acmenova.example.other.example"]), "deny")
        self.assertEqual(self.guard("mail_send", to=[]), "deny")
        self.assertEqual(self.guard("mail_send", to=7), "deny")
        self.assertEqual(self.guard("mail_reply", body="x"), "deny")


class A2A(unittest.TestCase):
    def setUp(self):
        self.agent = subprocess.Popen(
            [sys.executable, ROOT / "examples/a2a/server/sample_a2a_agent.py", "--port", "0", "--step-seconds", "0.4"],
            stdout=subprocess.PIPE, text=True, env={**os.environ, "A2A_BEARER_TOKEN": "secret"})
        self.url = self.agent.stdout.readline().split(": ")[1].split("/.well-known")[0]

    def tearDown(self):
        self.agent.kill()
        self.agent.wait()
        self.agent.stdout.close()

    def ask(self, *args, token="secret"):
        return run(sys.executable, ROOT / "examples/a2a/client/robita_a2a_client.py", "--agent", self.url, *args,
                   A2A_BEARER_TOKEN=token)

    def test_ask_follow_and_cancel(self):
        self.assertIn("arrives on Friday", self.ask("Where is order 1042?").stdout)
        followed = self.ask("--stream", "slow: order 1042").stdout
        self.assertLess(followed.index("Step 1"), followed.index("Step 4"))
        self.assertIn("arrives on Friday", followed)
        canceled = self.ask("--stream", "--cancel-after", "0.6", "slow: order 1042").stdout
        self.assertIn("[canceled]", canceled)
        self.assertNotIn("arrives on Friday", canceled)

    def test_wrong_token_is_refused(self):
        result = self.ask("Where is order 1042?", token="wrong")
        self.assertEqual(result.returncode, 1)
        self.assertIn("401", result.stderr)


class FakeRobita(BaseHTTPRequestHandler):
    """Refuses the first call as too many, then checks the headers of MCP 2026-07-28."""

    calls = 0

    def log_message(self, *_):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).calls += 1
        if type(self).calls == 1:
            self.send_response(429)
            self.send_header("Retry-After", "1")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        good = (self.headers["MCP-Protocol-Version"] == "2026-07-28" and self.headers["Mcp-Method"] == "tools/call"
                and self.headers["Mcp-Name"] == body["params"]["name"])
        answer = json.dumps({"jsonrpc": "2.0", "id": body["id"], "result": {
            "content": [], "isError": False, "structuredContent": {"good": good, **body["params"]["arguments"]}}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(answer)))
        self.end_headers()
        self.wfile.write(answer)


class Mcp(unittest.TestCase):
    def check(self, *command):
        FakeRobita.calls = 0
        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeRobita)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            result = run(*command, "drive_upload", '{"name": "a.txt"}', ROBITA_API_KEY="test",
                         ROBITA_MCP_URL=f"http://127.0.0.1:{server.server_port}")
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"good": True, "name": "a.txt"})

    def test_python_client(self):
        self.check(sys.executable, ROOT / "examples/mcp/python/robita_mcp_client.py")

    def test_node_client(self):
        self.check("node", ROOT / "examples/mcp/node/robita-mcp-client.mjs")


if __name__ == "__main__":
    unittest.main()
