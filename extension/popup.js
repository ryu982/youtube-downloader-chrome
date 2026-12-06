import { videoSource } from "./video.mjs";

const el = id => document.getElementById(id);
const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
const video = videoSource(tab?.url);
const url = video?.url;
const title = video
  ? tab.title?.replace(/\s*[-–]\s*YouTube$/, "") || `${video.platform} 영상`
  : "YouTube 영상 또는 Threads·X 게시물을 열어 주세요";
el("title").textContent = el("title").title = title;
if (video) {
  el("location").hidden = false;
  el("destination").textContent = `다운로드 / ${video.platform}`;
}
if (video?.thumbnail) {
  const img = el("thumbnail");
  img.onload = () => { img.hidden = false; };
  img.src = video.thumbnail;
}

function render(job) {
  const busy = job?.phase === "busy";
  const visible = !!job && (busy || (video && job.url === url));
  el("download").disabled = !video || busy;
  el("status").hidden = !visible;
  el("progress").hidden = !busy;
  if (!visible) return;
  el("status").dataset.phase = job.phase;
  el("stage").textContent = { busy: "다운로드 중", done: "저장 완료", error: "저장 실패" }[job.phase];
  const percent = typeof job.percent === "number" ? ` · ${job.percent}%` : "";
  el("detail").textContent = (busy && job.url !== url ? job.title + "\n" : "") + job.message + percent;
  if (percent) el("progress").value = job.percent;
  else el("progress").removeAttribute("value");
}

chrome.storage.onChanged.addListener((changes, area) => {
  if (area === "session" && changes.job) render(changes.job.newValue);
});
render((await chrome.storage.session.get("job")).job);
el("download").addEventListener("click", async () => {
  el("download").disabled = true;
  try {
    const result = await chrome.runtime.sendMessage({ type: "start", url });
    if (result.error) throw new Error(result.error);
  } catch (err) {
    render({ url, phase: "error", message: err.message });
  }
});
