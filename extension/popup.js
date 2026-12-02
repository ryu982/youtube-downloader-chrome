import { videoId } from "./video.mjs";

const el = id => document.getElementById(id);
const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
const id = videoId(tab?.url);
const title = id ? tab.title?.replace(/\s*[-–]\s*YouTube$/, "") || "유튜브 영상" : "유튜브 영상을 열어 주세요";
el("title").textContent = el("title").title = title;
if (id) {
  const img = el("thumbnail");
  img.onload = () => { img.hidden = false; };
  img.src = `https://i.ytimg.com/vi/${id}/mqdefault.jpg`;
}

function render(job) {
  const busy = job?.phase === "busy";
  const visible = !!job && (busy || job.id === id);
  el("download").disabled = !id || busy;
  el("status").hidden = !visible;
  el("progress").hidden = !busy;
  if (!visible) return;
  el("status").dataset.phase = job.phase;
  el("stage").textContent = { busy: "다운로드 중", done: "저장 완료", error: "저장 실패" }[job.phase];
  const percent = typeof job.percent === "number" ? ` · ${job.percent}%` : "";
  el("detail").textContent = (busy && job.id !== id ? job.title + "\n" : "") + job.message + percent;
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
    const result = await chrome.runtime.sendMessage({ type: "start", id });
    if (result.error) throw new Error(result.error);
  } catch (err) {
    render({ id, phase: "error", message: err.message });
  }
});
