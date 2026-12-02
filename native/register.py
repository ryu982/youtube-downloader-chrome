import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import winreg

root = Path(__file__).resolve().parents[1]
runtime = root / ".runtime"
node = shutil.which("node.exe")
if not node or int(subprocess.check_output([node, "-p", "process.versions.node.split('.')[0]"])) < 22:
    sys.exit("Node.js 22 or later is required: https://nodejs.org/")

name = "com.local.youtube_downloader"
key = json.loads((root / "extension/manifest.json").read_text(encoding="utf-8"))["key"]
digest = hashlib.sha256(base64.b64decode(key, validate=True)).hexdigest()[:32]
extension_id = "".join(chr(ord("a") + int(c, 16)) for c in digest)
manifest = {
    "name": name,
    "description": "Local YouTube video downloader",
    "path": str(root / "native/host.cmd"),
    "type": "stdio",
    "allowed_origins": [f"chrome-extension://{extension_id}/"],
}
host_manifest = runtime / "native-host.json"
host_manifest.write_text(json.dumps(manifest), encoding="utf-8")
(runtime / "node-path.txt").write_text(node, encoding="utf-8")
with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Google\Chrome\NativeMessagingHosts\{name}") as entry:
    winreg.SetValueEx(entry, "", 0, winreg.REG_SZ, str(host_manifest))
print("Ready. In chrome://extensions choose Load unpacked and select:")
print(root / "extension")
