import base64
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys


def register(root):
    platform = {"win32": "win", "darwin": "mac", "linux": "linux"}.get(sys.platform)
    if platform is None:
        sys.exit("This installer supports Windows, macOS and Linux.")

    node = shutil.which("node.exe" if platform == "win" else "node")
    if not node or int(subprocess.check_output([node, "-p", "process.versions.node.split('.')[0]"])) < 22:
        sys.exit("Node.js 22 or later is required: https://nodejs.org/")

    name = "com.local.youtube_downloader"
    runtime = root / platform / ".runtime"
    key = json.loads((root / "extension/manifest.json").read_text(encoding="utf-8"))["key"]
    digest = hashlib.sha256(base64.b64decode(key, validate=True)).hexdigest()[:32]
    extension_id = "".join(chr(ord("a") + int(c, 16)) for c in digest)
    if platform == "win":
        launcher = root / "win/host.cmd"
        host_manifest = runtime / "native-host.json"
    else:
        launcher = runtime / "host.sh"
        python = shlex.quote(str(runtime / "bin/python"))
        host = shlex.quote(str(root / "native/host.py"))
        launcher.write_text(f"#!/bin/sh\nexec {python} -I -B {host}\n", encoding="utf-8", newline="\n")
        launcher.chmod(0o700)
        # shortcut: register for Chrome Stable, use its profile path if adding other channels.
        if platform == "mac":
            chrome = Path.home() / "Library/Application Support/Google/Chrome"
        else:
            config = os.environ.get("CHROME_CONFIG_HOME") or os.environ.get("XDG_CONFIG_HOME")
            chrome = (Path(config) if config else Path.home() / ".config") / "google-chrome"
            if os.environ.get("CHROME_USER_DATA_DIR"):
                chrome = Path(os.environ["CHROME_USER_DATA_DIR"])
        host_manifest = chrome / "NativeMessagingHosts" / f"{name}.json"
        host_manifest.parent.mkdir(parents=True, exist_ok=True)

    (runtime / "node-path.txt").write_text(str(Path(node).absolute()), encoding="utf-8")
    host_manifest.write_text(json.dumps({
        "name": name,
        "description": "Local video downloader",
        "path": str(launcher),
        "type": "stdio",
        "allowed_origins": [f"chrome-extension://{extension_id}/"],
    }), encoding="utf-8")
    if platform == "win":
        import winreg

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Google\Chrome\NativeMessagingHosts\{name}") as entry:
            winreg.SetValueEx(entry, "", 0, winreg.REG_SZ, str(host_manifest))


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    register(root)
    print("Ready. In chrome://extensions choose Load unpacked and select:")
    print(root / "extension")
