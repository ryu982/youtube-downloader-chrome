import assert from "node:assert/strict";
import { videoId } from "../extension/video.mjs";

const id = "-ab_CD12345";
for (const url of [
  `https://www.youtube.com/watch?v=${id}&list=test`, `https://youtu.be/${id}?t=10`,
  `https://m.youtube.com/shorts/${id}`, `https://youtube.com/live/${id}/`,
]) assert.equal(videoId(url), id);
for (const url of [
  undefined, "chrome://extensions", "https://youtube.com/", "https://youtube.com/watch?v=x",
  `https://youtube.com.example/watch?v=${id}`, `https://youtube.com@evil.test/shorts/${id}`,
  `https://youtube.com:123/watch?v=${id}`, `https://youtu.be/${id}/extra`,
]) assert.equal(videoId(url), null);
