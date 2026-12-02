import json
import os
from pathlib import Path
import re
import struct
import sys
import time
import winreg


def read_id(stream):
    header = stream.read(4)
    if len(header) != 4:
        raise ValueError("다운로드 요청을 읽지 못했습니다.")
    length = struct.unpack("<I", header)[0]
    if not 0 < length <= 512:
        raise ValueError("잘못된 다운로드 요청입니다.")
    body = stream.read(length)
    if len(body) != length:
        raise ValueError("다운로드 요청이 중단되었습니다.")
    data = json.loads(body)
    video_id = data.get("id") if isinstance(data, dict) else None
    if not isinstance(video_id, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{11}", video_id):
        raise ValueError("유튜브 영상 주소를 확인해 주세요.")
    return video_id


def downloads_folder():
    key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as folders:
            path, _ = winreg.QueryValueEx(folders, "{374DE290-123F-4565-9164-39C4925E467B}")
        downloads = Path(os.path.expandvars(path))
    except FileNotFoundError:
        downloads = Path.home() / "Downloads"
    return downloads / "YouTube"


def download(video_id, folder, send):
    import imageio_ffmpeg
    from yt_dlp import YoutubeDL

    last_update = 0

    def progress(event):
        nonlocal last_update
        now = time.monotonic()
        if event["status"] != "downloading" or now - last_update < 0.4:
            return
        last_update = now
        total = event.get("total_bytes") or event.get("total_bytes_estimate")
        percent = min(100, int(event["downloaded_bytes"] * 100 / total)) if total else None
        audio = event["info_dict"].get("vcodec") == "none"
        send(phase="busy", message="오디오 받는 중" if audio else "영상 받는 중", percent=percent)

    def postprocess(event):
        if event["status"] == "started" and event["postprocessor"] == "Merger":
            send(phase="busy", message="영상과 오디오 합치는 중…")

    def only_recordings(info, *, incomplete):
        if info.get("live_status") in ("is_live", "is_upcoming", "post_live"):
            raise ValueError("방송이 끝나고 다시보기가 준비되면 다운로드할 수 있습니다.")

    node = (Path(sys.prefix) / "node-path.txt").read_text(encoding="utf-8")
    options = {
        "format": "bv[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv+ba/b",
        "paths": {"home": str(folder)},
        "outtmpl": {"default": "%(title).90B [%(id)s].%(ext)s"},
        "windowsfilenames": True,
        "overwrites": False,
        "noplaylist": True,
        "match_filter": only_recordings,
        "js_runtimes": {"node": {"path": node}},
        "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe(),
        "progress_hooks": [progress],
        "postprocessor_hooks": [postprocess],
        "quiet": True,
        "noprogress": True,
        "cachedir": False,
        "socket_timeout": 25,
    }
    with YoutubeDL(options) as ydl:
        info = ydl.extract_info("https://www.youtube.com/watch?v=" + video_id)
    for item in (info or {}).get("requested_downloads", []):
        if item.get("filepath"):
            path = Path(item["filepath"])
            if path.is_file() and path.stat().st_size:
                return path
    raise RuntimeError("저장된 영상 파일을 찾지 못했습니다.")


def main():
    output = sys.stdout.buffer
    # yt-dlp and its dependencies must never write text into Chrome's binary stream.
    sys.stdout = sys.stderr

    def send(**message):
        payload = json.dumps(message, ensure_ascii=False).encode("utf-8")
        output.write(struct.pack("<I", len(payload)) + payload)
        output.flush()

    try:
        video_id = read_id(sys.stdin.buffer)
        path = download(video_id, downloads_folder(), send)
        send(phase="done", message=str(path))
    except Exception as exc:
        reason = str(exc).removeprefix("ERROR: ").strip() or type(exc).__name__
        send(phase="error", message=reason[:600])


if __name__ == "__main__":
    main()
