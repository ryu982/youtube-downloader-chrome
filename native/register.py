import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

WINDOWS = os.name == "nt"
root = Path(__file__).resolve().parents[1]
runtime = root / ".runtime"
node = shutil.which("node.exe" if WINDOWS else "node")
if not node or int(subprocess.check_output([node, "-p", "process.versions.node.split('.')[0]"])) < 22:
    sys.exit("Node.js 22 or later is required: https://nodejs.org/")

name = "com.local.youtube_downloader"
key = json.loads((root / "extension/manifest.json").read_text(encoding="utf-8"))["key"]
digest = hashlib.sha256(base64.b64decode(key, validate=True)).hexdigest()[:32]
extension_id = "".join(chr(ord("a") + int(c, 16)) for c in digest)
host = root / "native" / ("host.cmd" if WINDOWS else "host.sh")
manifest = json.dumps({
    "name": name,
    "description": "Local YouTube video downloader",
    "path": str(host),
    "type": "stdio",
    "allowed_origins": [f"chrome-extension://{extension_id}/"],
})
(runtime / "node-path.txt").write_text(node, encoding="utf-8")
if WINDOWS:
    import winreg

    host_manifest = runtime / "native-host.json"
    host_manifest.write_text(manifest, encoding="utf-8")
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Google\Chrome\NativeMessagingHosts\{name}") as entry:
        winreg.SetValueEx(entry, "", 0, winreg.REG_SZ, str(host_manifest))
else:
    host.chmod(0o755)  # ZIP downloads can drop the executable bit
    if sys.platform == "darwin":
        config = Path.home() / "Library/Application Support"
        browsers = ["Google/Chrome", "Chromium", "Microsoft Edge", "BraveSoftware/Brave-Browser"]
    else:
        config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
        browsers = ["google-chrome", "chromium", "microsoft-edge", "BraveSoftware/Brave-Browser"]
    # Chrome always; other Chromium browsers only when they are installed for this user.
    for browser in browsers:
        if browser == browsers[0] or (config / browser).is_dir():
            hosts = config / browser / "NativeMessagingHosts"
            hosts.mkdir(parents=True, exist_ok=True)
            (hosts / f"{name}.json").write_text(manifest, encoding="utf-8")
print("Ready. In chrome://extensions choose Load unpacked and select:")
print(root / "extension")
