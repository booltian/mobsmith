"""Talks to the Blockbench tool that needs no window (blockbench-mcp by Jason J. Gardner). `python mob.py setup` installs it into this folder.

with Blockbench(folder) as b:
    b("bbmodel_info", file="fox.bbmodel")          files are looked up in that folder, and it touches nothing outside
"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUN, SERVER = HERE / "node_modules/bun/bin/bun.exe", HERE / "node_modules/blockbench-mcp/headless/index.ts"      # npm calls it bun.exe on every system


def setup():
    """Installs what package-lock.json names, always the same version."""
    npm = shutil.which("npm") or sys.exit("Node.js is missing (23.6 or newer): https://nodejs.org")
    # npm 12 refuses packages from GitHub and their install scripts unless asked: --allow-git here, allowScripts in package.json
    subprocess.run([npm, "ci", "--allow-git=all"], cwd=HERE, check=True)


class Blockbench:
    def __init__(self, folder):
        self.folder, self.n = Path(folder).resolve(), 0

    def __enter__(self):
        if not SERVER.exists():
            sys.exit("Run this first, it downloads about 190 MB: python mob.py setup")
        self.folder.mkdir(parents=True, exist_ok=True)
        self.log = tempfile.TemporaryFile("w+", encoding="utf8")
        self.p = subprocess.Popen([BUN, SERVER, "--root", self.folder, "--render-home", HERE / "render", "--no-web-links"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log,
                                  text=True, encoding="utf8", cwd=HERE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.ask("initialize", protocolVersion="2025-06-18", capabilities={}, clientInfo={"name": "mob-tools", "version": "1"})
        self.send(method="notifications/initialized")
        return self

    def __exit__(self, *_):
        self.p.stdin.close()
        try:
            self.p.wait(20)
        except subprocess.TimeoutExpired:
            self.p.kill()
        self.log.close()

    def send(self, **message):
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
        self.p.stdin.flush()

    def ask(self, method, **params):
        self.n += 1
        self.send(id=self.n, method=method, params=params)
        for line in self.p.stdout:
            m = json.loads(line)
            if m.get("id") == self.n:
                if "error" in m:
                    raise RuntimeError(m["error"])
                return m["result"]
        self.log.seek(0)
        raise RuntimeError("the Blockbench tool stopped: " + self.log.read()[-2000:])

    def __call__(self, tool, /, **arguments):
        r = self.ask("tools/call", name=tool, arguments=arguments)
        text = "\n".join(c["text"] for c in r["content"] if c["type"] == "text")
        if r.get("isError"):
            raise RuntimeError(f"{tool}: {text}")
        return text
