import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import time


YOUTUBE_URL = "https://www.youtube.com/watch?v="


def read_video(stream):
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
    if isinstance(data, dict):
        url = data.get("url")
        video_id = data.get("id")
        if url is None and isinstance(video_id, str) and re.fullmatch(r"[\w-]{11}", video_id, re.ASCII):
            url = YOUTUBE_URL + video_id
        if isinstance(url, str):
            if re.fullmatch(re.escape(YOUTUBE_URL) + r"[\w-]{11}", url, re.ASCII):
                return "YouTube", url
            if re.fullmatch(r"https://x\.com/i/web/status/[0-9]{1,20}(?:/video/[1-4])?", url):
                return "X", url
            if re.fullmatch(r"https://www\.threads\.com/(?:@[\w.]{1,30}/post|t)/[\w-]{5,32}", url, re.ASCII):
                return "Threads", url
    raise ValueError("YouTube 영상 또는 Threads·X 게시물 주소를 확인해 주세요.")


def downloads_folder(platform):
    if sys.platform == "win32":
        import winreg

        key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as folders:
                path, _ = winreg.QueryValueEx(folders, "{374DE290-123F-4565-9164-39C4925E467B}")
            return Path(os.path.expandvars(path)) / platform
        except FileNotFoundError:
            pass
    elif sys.platform == "linux":
        try:
            path = Path(subprocess.check_output(["xdg-user-dir", "DOWNLOAD"], text=True, timeout=3).strip())
            if path.is_absolute():
                return path / platform
        except (OSError, subprocess.SubprocessError):
            pass
    return Path.home() / "Downloads" / platform


def attached_media(post):
    """Yield a post's own media, then whatever it embeds: Instagram media, quoted posts or quoted attachments."""
    from yt_dlp.utils.traversal import traverse_obj

    yield post
    yield from traverse_obj(post, ("carousel_media", ..., {dict}))
    for shared in traverse_obj(post, ("text_post_app_info", ("linked_inline_media", ("share_info", ...)), {dict})):
        yield from attached_media(shared)


def threads_video(page, code):
    from yt_dlp.utils import int_or_none
    from yt_dlp.utils.traversal import traverse_obj

    for script in re.finditer(r'<script\b[^>]*\stype=["\']application/json["\'][^>]*>(.*?)</script>', page, re.S):
        payload = script[1]
        if code not in payload:
            continue
        try:
            pending = [json.loads(payload)]
        except ValueError:
            continue
        while pending:
            post = pending.pop()
            if isinstance(post, list):
                pending.extend(reversed(post))
            if not isinstance(post, dict):
                continue
            pending.extend(reversed(post.values()))
            if post.get("code") != code:
                continue
            # shortcut: use progressive MP4 from the post, add DASH if Threads drops these renditions
            for media in attached_media(post):
                formats = [
                    {"url": url, "ext": "mp4", "height": int_or_none(item.get("height")),
                     "width": int_or_none(item.get("width"))}
                    for item in traverse_obj(media, ("video_versions", ..., {dict}))
                    if isinstance(url := item.get("url"), str) and re.fullmatch(
                        r"https://(?:[a-z0-9-]+\.)+(?:cdninstagram\.com|fbcdn\.net)/[^?#\s]+\.mp4(?:\?[^#\s]*)?",
                        url,
                    )
                ]
                if formats:
                    caption = traverse_obj(post, ("caption", "text", {str})) or ""
                    title = caption.split("\n", 1)[0].strip() or "Threads 영상"
                    return {"id": code, "title": title, "formats": formats}
    raise ValueError("이 Threads 게시물에서 다운로드할 수 있는 공개 동영상을 찾지 못했습니다.")


def download(platform, url, folder, send):
    import imageio_ffmpeg
    from yt_dlp import YoutubeDL
    from yt_dlp.networking import Request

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
    if platform == "X":
        options.update(allowed_extractors=["twitter", "twitter:broadcast"], playlistend=1)
    with YoutubeDL(options) as ydl:
        if platform == "Threads":
            request = Request(url, headers={
                "User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
            })
            with ydl.urlopen(request) as response:
                page = response.read(8 * 1024 * 1024).decode("utf-8", errors="replace")
            info = ydl.process_ie_result(threads_video(page, url.rsplit("/", 1)[1]))
        else:
            info = ydl.extract_info(url)
    if platform == "X" and (info or {}).get("_type") == "playlist":
        info = next(iter(info["entries"]), None)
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
        platform, url = read_video(sys.stdin.buffer)
        path = download(platform, url, downloads_folder(platform), send)
        send(phase="done", message=str(path))
    except Exception as exc:
        reason = str(exc).removeprefix("ERROR: ").strip() or type(exc).__name__
        send(phase="error", message=reason[:600])


if __name__ == "__main__":
    main()
