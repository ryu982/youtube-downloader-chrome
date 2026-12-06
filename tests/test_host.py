import functools
import http.server
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

import imageio_ffmpeg
from yt_dlp.extractor.twitter import TwitterIE
from yt_dlp.extractor.youtube import YoutubeIE

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "native"))
from host import YOUTUBE_URL, download, downloads_folder, read_video, threads_video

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

        launcher = "host.cmd" if os.name == "nt" else "host.sh"
        proc = subprocess.run([str(ROOT / "native" / launcher)], input=b"\x02\0\0\0{}",
                              capture_output=True, timeout=15, check=True)
        size, = struct.unpack("<I", proc.stdout[:4])
        self.assertEqual(len(proc.stdout), size + 4)
        self.assertEqual(json.loads(proc.stdout[4:])["phase"], "error")

    @unittest.skipIf(sys.platform in ("win32", "darwin"), "XDG user dirs apply to Linux desktops")
    def test_linux_downloads_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            for line, expected in [
                (None, home / "Downloads"),
                ('XDG_DOWNLOAD_DIR="$HOME/다운로드"', home / "다운로드"),
                ('XDG_DOWNLOAD_DIR="/mnt/data/dl"', Path("/mnt/data/dl")),
                ('XDG_DOWNLOAD_DIR="relative"', home / "Downloads"),
            ]:
                if line:
                    (home / "user-dirs.dirs").write_text(f'XDG_DESKTOP_DIR="$HOME/Desktop"\n{line}\n', encoding="utf-8")
                with patch.dict(os.environ, {"HOME": temp, "XDG_CONFIG_HOME": temp}):
                    self.assertEqual(downloads_folder("X"), expected / "X")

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
                finally:
                    server.shutdown()


if __name__ == "__main__":
    unittest.main()
