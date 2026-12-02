export function videoId(address) {
  let url;
  try { url = new URL(address); } catch { return null; }
  if (url.protocol !== "https:" || url.username || url.password || url.port) return null;
  let id;
  if (url.hostname === "youtu.be") {
    id = /^\/([^/]+)\/?$/.exec(url.pathname)?.[1];
  } else if (["www.youtube.com", "youtube.com", "m.youtube.com", "music.youtube.com"].includes(url.hostname)) {
    id = url.pathname === "/watch" ? url.searchParams.get("v")
      : /^\/(?:shorts|live|embed)\/([^/]+)\/?$/.exec(url.pathname)?.[1];
  }
  return /^[\w-]{11}$/.test(id ?? "") ? id : null;
}
