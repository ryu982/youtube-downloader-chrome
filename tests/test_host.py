import functools
import http.server
import io
import json
import os
from pathlib import Path
import shlex
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

import imageio_ffmpeg
from yt_dlp.extractor.twitter import TwitterBroadcastIE, TwitterIE
from yt_dlp.extractor.youtube import YoutubeIE

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "native"))
from host import YOUTUBE_URL, download, downloads_folder, read_video, threads_video
from register import register

VIDEO_ID = "Test_1234-x"


class HostTests(unittest.TestCase):
    def test_native_frames(self):
        def read(data):
            body = json.dumps(data).encode()
            return read_video(io.BytesIO(struct.pack("<I", len(body)) + body))

        url = YOUTUBE_URL + VIDEO_ID
        self.assertEqual(read({"id": VIDEO_ID}), ("YouTube", url))
        self.assertEqual(read({"url": url}), ("YouTube", url))
        for platform, url in [
            ("Threads", "https://www.threads.com/@sample/post/Abcde-1"),
            ("X", "https://x.com/i/web/status/123456/video/2"),
        ]:
            self.assertEqual(read({"url": url}), (platform, url))
        for url in [
            "https://x.com.evil.test/i/web/status/123456", "https://x.com/i/web/status/123456?redirect=evil.test",
            "https://www.threads.com/@sample/post/Abcde-1/extra", "https://www.threads.com:443/t/Abcde-1",
            "file:///C:/example.mp4",
        ]:
            with self.assertRaises(ValueError):
                read({"url": url})
        for frame in (b"", struct.pack("<I", 513), struct.pack("<I", 2) + b"{", b"\x02\0\0\0{}"):
            with self.assertRaises(ValueError):
                read_video(io.BytesIO(frame))

        launcher = ROOT / "win/host.cmd" if sys.platform == "win32" else Path(sys.prefix) / "host.sh"
        proc = subprocess.run([str(launcher)], input=b"\x02\0\0\0{}",
                              capture_output=True, timeout=15, check=True)
        size, = struct.unpack("<I", proc.stdout[:4])
        self.assertEqual(len(proc.stdout), size + 4)
        self.assertEqual(json.loads(proc.stdout[4:])["phase"], "error")

    def test_unix_registration(self):
        with tempfile.TemporaryDirectory(prefix="Video saver's test ") as temp:
            root = Path(temp) / "project"
            extension = root / "extension"
            extension.mkdir(parents=True)
            (extension / "manifest.json").write_bytes((ROOT / "extension/manifest.json").read_bytes())
            home = Path(temp) / "home"
            config = home / "custom config"
            node = home / "bin/node"
            for system, platform, chrome in [
                ("darwin", "mac", home / "Library/Application Support/Google/Chrome"),
                ("linux", "linux", config / "google-chrome"),
            ]:
                with self.subTest(platform=platform):
                    runtime = root / platform / ".runtime"
                    runtime.mkdir(parents=True)
                    with patch("register.sys.platform", system), patch("register.Path.home", return_value=home), \
                         patch.dict(os.environ, {"XDG_CONFIG_HOME": str(config)}, clear=True), \
                         patch("register.shutil.which", return_value=str(node)), \
                         patch("register.subprocess.check_output", return_value=b"22\n"):
                        register(root)
                    manifest = chrome / "NativeMessagingHosts/com.local.youtube_downloader.json"
                    data = json.loads(manifest.read_text(encoding="utf-8"))
                    launcher = runtime / "host.sh"
                    self.assertEqual(data["path"], str(launcher))
                    self.assertEqual(data["type"], "stdio")
                    self.assertEqual(data["allowed_origins"], ["chrome-extension://pofknmfdfpfbjcmcjokcgmkjbipgajod/"])
                    self.assertEqual((runtime / "node-path.txt").read_text(encoding="utf-8"), str(node))
                    self.assertIn(shlex.quote(str(runtime / "bin/python")), launcher.read_text(encoding="utf-8"))

    def test_unix_downloads_folder(self):
        home = Path.home()
        with patch("host.sys.platform", "darwin"):
            self.assertEqual(downloads_folder("YouTube"), home / "Downloads/YouTube")
        with patch("host.sys.platform", "linux"):
            custom = home / "내 영상"
            with patch("host.subprocess.check_output", return_value=f"{custom}\n"):
                self.assertEqual(downloads_folder("Threads"), custom / "Threads")
            with patch("host.subprocess.check_output", side_effect=FileNotFoundError):
                self.assertEqual(downloads_folder("X"), home / "Downloads/X")

    def test_threads_matches_requested_post_and_skips_photos(self):
        video = {"url": "https://scontent.cdninstagram.com/media/wanted.mp4?token=test", "height": 720}
        unrelated = {"code": "Other-1", "video_versions": [video]}
        post = {"code": "Abcde-1", "caption": {"text": "Caption\nSecond line"}, "carousel_media": [
            {"image_versions2": {}},
            {"video_versions": [{"url": "https://scontent.cdninstagram.com.evil.test/video.mp4"}, video]},
        ]}
        page = '<script type="application/json">' + json.dumps({"posts": [unrelated, post]}) + "</script>"
        result = threads_video(page, "Abcde-1")
        self.assertEqual(result["id"], "Abcde-1")
        self.assertEqual(result["title"], "Caption")
        self.assertEqual([item["url"] for item in result["formats"]], [video["url"]])
        with self.assertRaises(ValueError):
            threads_video(page, "Missing-1")

    def test_threads_falls_back_to_linked_and_quoted_videos(self):
        def media(name):
            return {"video_versions": [{"url": f"https://scontent.cdninstagram.com/media/{name}.mp4", "height": 720}]}

        def found(post):
            page = '<script type="application/json">' + json.dumps({"post": {"code": "Abcde-1", **post}}) + "</script>"
            result = threads_video(page, "Abcde-1")
            self.assertEqual(result["id"], "Abcde-1")
            return [item["url"].rsplit("/", 1)[1] for item in result["formats"]]

        linked = {"linked_inline_media": media("linked")}
        quoted = {"share_info": {"quoted_post": {"code": "Quote-1", **media("quoted")}}}
        self.assertEqual(found({"text_post_app_info": linked}), ["linked.mp4"])
        self.assertEqual(found({"text_post_app_info": quoted}), ["quoted.mp4"])
        attachment = {"share_info": {"can_quote_attachment": "author_limited_quote", "quoted_attachment_post": media("attachment")}}
        self.assertEqual(found({"text_post_app_info": attachment}), ["attachment.mp4"])
        self.assertEqual(found({"text_post_app_info": {**linked, **quoted}}), ["linked.mp4"])
        self.assertEqual(found({**media("own"), "text_post_app_info": {**linked, **quoted}}), ["own.mp4"])
        self.assertEqual(found({"carousel_media": [{}, media("slide")], "text_post_app_info": linked}), ["slide.mp4"])
        self.assertEqual(found({"text_post_app_info": {"linked_inline_media": {"carousel_media": [{}, media("reel")]}}}), ["reel.mp4"])
        self.assertEqual(found({"text_post_app_info": {"share_info": {"quoted_post": {"text_post_app_info": linked}}}}), ["linked.mp4"])
        self.assertEqual(found({"text_post_app_info": {"share_info": {"quoted_post": {"text_post_app_info": attachment}}}}), ["attachment.mp4"])
        with self.assertRaises(ValueError):
            found({"text_post_app_info": {"linked_inline_media": {"image_versions2": {}}, "share_info": None}})

    def test_download_and_merge(self):
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            for source, codec, filename in [
                ("color=s=32x32:r=5", "libx264", "video.mp4"), ("sine=frequency=440", "aac", "audio.m4a")
            ]:
                subprocess.run([ffmpeg, "-loglevel", "error", "-f", "lavfi", "-i", source,
                                "-t", "0.4", "-c", codec, str(directory / filename)], check=True)
            handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=temp)
            with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
                threading.Thread(target=server.serve_forever, daemon=True).start()
                url = f"http://127.0.0.1:{server.server_port}/"
                info = {"id": VIDEO_ID, "title": "테스트 영상", "formats": [
                    {"format_id": "v", "url": url + "video.mp4", "vcodec": "avc1", "acodec": "none"},
                    {"format_id": "a", "url": url + "audio.m4a", "vcodec": "none", "acodec": "mp4a"},
                ]}
                try:
                    stages = []
                    with patch.object(YoutubeIE, "_real_extract", return_value=info):
                        folder = directory / "다운로드"
                        path = download("YouTube", YOUTUBE_URL + VIDEO_ID, folder, lambda **msg: stages.append(msg))
                        self.assertEqual(path, folder / f"테스트 영상 [{VIDEO_ID}].mp4")
                        mtime = path.stat().st_mtime_ns
                        self.assertEqual(download("YouTube", YOUTUBE_URL + VIDEO_ID, folder, lambda **msg: None), path)
                        self.assertEqual(mtime, path.stat().st_mtime_ns)
                    self.assertTrue(stages)
                    subprocess.run([ffmpeg, "-loglevel", "error", "-i", str(path), "-map", "0:v:0",
                                    "-map", "0:a:0", "-f", "null", "-"], check=True)

                    entries = [
                        {"id": name, "title": name, "url": url + "video.mp4"}
                        for name in ("first", "second")
                    ]
                    playlist = {"_type": "playlist", "id": "123456", "title": "Post", "entries": entries}
                    with patch.object(TwitterIE, "_real_extract", return_value=playlist):
                        folder = directory / "X"
                        path = download("X", "https://x.com/i/web/status/123456", folder, lambda **msg: None)
                        self.assertEqual(path, folder / "first [first].mp4")
                        self.assertEqual(list(folder.iterdir()), [path])

                    broadcast_url = "https://x.com/i/broadcasts/Test123"
                    replay = {"id": "Test123", "title": "Replay", "url": url + "video.mp4", "live_status": "was_live"}
                    post_url = "https://x.com/i/web/status/123456"
                    redirect = TwitterIE.url_result(broadcast_url, TwitterBroadcastIE)
                    with patch.object(TwitterIE, "_real_extract", return_value=redirect):
                        with patch.object(TwitterBroadcastIE, "_real_extract", return_value=replay):
                            path = download("X", post_url, folder, lambda **msg: None)
                            self.assertEqual(path, folder / "Replay [Test123].mp4")
                        with patch.object(TwitterBroadcastIE, "_real_extract", return_value={**replay, "live_status": "is_live"}):
                            with self.assertRaisesRegex(ValueError, "방송이 끝나고"):
                                download("X", post_url, folder, lambda **msg: None)
                finally:
                    server.shutdown()


if __name__ == "__main__":
    unittest.main()
