from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import subprocess
import threading
from urllib.parse import parse_qs, urlparse

REPO_PATH = Path(__file__).resolve().parents[1]
PORT = 8765


def load_secret_token() -> str:
    env_file = Path(__file__).with_name(".env")
    if not env_file.exists():
        return ""
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() == "ALICE_GIT_TOKEN":
            return value.strip().strip("\"'")
    return ""


SECRET_TOKEN = load_secret_token()


def git_commit_and_push():
    kwargs = {
        "cwd": REPO_PATH,
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "creationflags": subprocess.CREATE_NO_WINDOW,
    }
    subprocess.run(["git", "add", "-A"], **kwargs)

    has_changes = (
        subprocess.run(["git", "diff", "--cached", "--quiet"], **kwargs).returncode != 0
    )
    if has_changes:
        subprocess.run(["git", "commit", "-m", "codespace"], **kwargs)

    subprocess.run(["git", "push"], **kwargs)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        token = parse_qs(parsed.query).get("token", [""])[0]

        if not SECRET_TOKEN or parsed.path != "/push" or token != SECRET_TOKEN:
            self.send_response(403)
            self.end_headers()
            return

        threading.Thread(target=git_commit_and_push, daemon=True).start()

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"value": 1}')

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()