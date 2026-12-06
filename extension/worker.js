import { videoSource } from "./video.mjs";

let activePort;
const installer = navigator.platform.startsWith("Win") ? "install.cmd" : "install.sh";
const save = job => chrome.storage.session.set({ job });
const ready = chrome.storage.session.get("job").then(({ job }) => {
  if (job?.phase === "busy") {
    return save({ ...job, phase: "error", message: "연결이 끊겼습니다. 다시 다운로드해 주세요." });
  }
});

async function start(expectedUrl) {
  await ready;
  const [tab] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
  const video = videoSource(tab?.url);
  if (!video) throw new Error("YouTube 영상 또는 Threads·X 게시물 탭에서 실행해 주세요.");
  const { url, platform } = video;
  if (url !== expectedUrl) throw new Error("현재 영상이 바뀌었습니다. 팝업을 다시 열어 주세요.");
  if (activePort) throw new Error("진행 중인 다운로드가 있습니다.");
  const port = chrome.runtime.connectNative("com.local.youtube_downloader");
  activePort = port;
  const job = { url, title: tab.title?.replace(/\s*[-–]\s*YouTube$/, "") || `${platform} 영상` };
  const busy = (message, percent) => save({ ...job, phase: "busy", message, percent: percent ?? null });
  busy("영상 정보를 가져오는 중…");
  port.onMessage.addListener(msg => {
    if (port !== activePort) return;
    if (msg.phase === "busy") {
      busy(msg.message, msg.percent);
    } else if (msg.phase === "done" || msg.phase === "error") {
      activePort = null;
      save({ ...job, phase: msg.phase, message: msg.message });
      port.disconnect();
    }
  });
  port.onDisconnect.addListener(() => {
    const reason = chrome.runtime.lastError?.message || "";
    if (port !== activePort) return;
    activePort = null;
    const message = /not found|forbidden|failed to start/i.test(reason)
      ? `다운로드 도우미를 연결할 수 없습니다. 프로젝트의 ${installer}를 실행해 주세요.`
      : "다운로드 도우미 연결이 끊겼습니다. 다시 시도해 주세요.";
    save({ ...job, phase: "error", message });
  });
  port.postMessage({ url });
}

chrome.runtime.onMessage.addListener((msg, sender, reply) => {
  if (msg.type !== "start" || sender.url !== chrome.runtime.getURL("popup.html")) return;
  start(msg.url).then(() => reply({}), err => reply({ error: err.message }));
  return true;
});
