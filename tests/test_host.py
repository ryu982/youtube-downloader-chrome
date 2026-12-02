import functools
import http.server
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

import imageio_ffmpeg
from yt_dlp.extractor.youtube import YoutubeIE

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "native"))
from host import download, read_id

VIDEO_ID = "Test_1234-x"


class HostTests(unittest.TestCase):
    def test_native_frames(self):
        body = json.dumps({"id": VIDEO_ID}).encode()
        self.assertEqual(read_id(io.BytesIO(struct.pack("<I", len(body)) + body)), VIDEO_ID)
        for frame in (b"", struct.pack("<I", 513), struct.pack("<I", 2) + b"{", b"\x02\0\0\0{}"):
            with self.assertRaises(ValueError):
                read_id(io.BytesIO(frame))

        proc = subprocess.run([str(ROOT / "native/host.cmd")], input=b"\x02\0\0\0{}",
                              capture_output=True, timeout=15, check=True)
        size, = struct.unpack("<I", proc.stdout[:4])
        self.assertEqual(len(proc.stdout), size + 4)
        self.assertEqual(json.loads(proc.stdout[4:])["phase"], "error")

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
                        path = download(VIDEO_ID, folder, lambda **msg: stages.append(msg))
                        self.assertEqual(path, folder / f"테스트 영상 [{VIDEO_ID}].mp4")
                        mtime = path.stat().st_mtime_ns
                        self.assertEqual(download(VIDEO_ID, folder, lambda **msg: None), path)
                        self.assertEqual(mtime, path.stat().st_mtime_ns)
                    self.assertTrue(stages)
                    subprocess.run([ffmpeg, "-loglevel", "error", "-i", str(path), "-map", "0:v:0",
                                    "-map", "0:a:0", "-f", "null", "-"], check=True)
                finally:
                    server.shutdown()


if __name__ == "__main__":
    unittest.main()
