import assert from "node:assert/strict";
import { videoSource } from "../extension/video.mjs";

const id = "-ab_CD12345";
for (const url of [
  `https://www.youtube.com/watch?v=${id}&list=test`, `https://youtu.be/${id}?t=10`,
  `https://m.youtube.com/shorts/${id}`, `https://youtube.com/live/${id}/`,
]) assert.deepEqual(videoSource(url), {
  platform: "YouTube",
  url: `https://www.youtube.com/watch?v=${id}`,
  thumbnail: `https://i.ytimg.com/vi/${id}/mqdefault.jpg`,
});

assert.deepEqual(videoSource("https://mobile.twitter.com/example/status/123456/video/2?s=20"), {
  platform: "X", url: "https://x.com/i/web/status/123456/video/2",
});
assert.deepEqual(videoSource("https://x.com/i/status/123456"), {
  platform: "X", url: "https://x.com/i/web/status/123456",
});
assert.deepEqual(videoSource("https://www.threads.net/@example.name/post/Abcde-1/?x=1"), {
  platform: "Threads", url: "https://www.threads.com/@example.name/post/Abcde-1",
});
assert.deepEqual(videoSource("https://www.threads.com/@example.name/post/Abcde-1/media/?x=1"), {
  platform: "Threads", url: "https://www.threads.com/@example.name/post/Abcde-1",
});
assert.deepEqual(videoSource("https://threads.com/t/Abcde-1"), {
  platform: "Threads", url: "https://www.threads.com/t/Abcde-1",
});
for (const url of [
  undefined, "chrome://extensions", "https://youtube.com/", "https://youtube.com/watch?v=x",
  `https://youtube.com.example/watch?v=${id}`, `https://youtube.com@evil.test/shorts/${id}`,
  `https://youtube.com:123/watch?v=${id}`, `https://youtu.be/${id}/extra`,
  "http://x.com/example/status/123456", "https://x.com/x", "https://x.com/example/status/123456/video/5",
  "https://x.com.example/example/status/123456", "https://name@x.com/example/status/123456",
  "https://threads.com/@example", "https://threads.net:123/@example/post/Abcde-1",
  "https://threads.net.example/@example/post/Abcde-1", "https://threads.com/@example/post/Abcde-1/extra",
]) assert.equal(videoSource(url), null);
