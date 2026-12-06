export function videoSource(address) {
  let url;
  try { url = new URL(address); } catch { return null; }
  if (url.protocol !== "https:" || url.username || url.password || url.port) return null;
  const host = url.hostname;
  if (["x.com", "www.x.com", "twitter.com", "www.twitter.com", "mobile.twitter.com"].includes(host)) {
    const match = /^\/(?:i\/web|\w{1,15})\/status\/([0-9]{1,20})(\/video\/[1-4])?\/?$/.exec(url.pathname);
    return match ? { platform: "X", url: `https://x.com/i/web/status/${match[1]}${match[2] || ""}` } : null;
  }
  if (["threads.com", "www.threads.com", "threads.net", "www.threads.net"].includes(host)) {
    const match = /^\/(?:@[\w.]{1,30}\/post|t)\/[\w-]{5,32}\/?$/.exec(url.pathname);
    return match ? { platform: "Threads", url: `https://www.threads.com${url.pathname.replace(/\/$/, "")}` } : null;
  }
  let id;
  if (host === "youtu.be") {
    id = /^\/([^/]+)\/?$/.exec(url.pathname)?.[1];
  } else if (["www.youtube.com", "youtube.com", "m.youtube.com", "music.youtube.com"].includes(host)) {
    id = url.pathname === "/watch" ? url.searchParams.get("v")
      : /^\/(?:shorts|live|embed)\/([^/]+)\/?$/.exec(url.pathname)?.[1];
  }
  return /^[\w-]{11}$/.test(id ?? "") ? {
    platform: "YouTube",
    url: `https://www.youtube.com/watch?v=${id}`,
    thumbnail: `https://i.ytimg.com/vi/${id}/mqdefault.jpg`,
  } : null;
}
