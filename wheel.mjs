// node wheel.mjs <cdp ws url> <x> <y> <dy> <times>
const [,, url, x, y, dy, times] = process.argv;
const ws = new WebSocket(url);
let id = 0; const wait = new Map();
const send = (method, params = {}, sessionId) => new Promise((ok) => { const i = ++id; wait.set(i, ok); ws.send(JSON.stringify({ id: i, method, params, ...(sessionId ? { sessionId } : {}) })); });
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && wait.has(m.id)) { wait.get(m.id)(m.result ?? m.error); wait.delete(m.id); } };
await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
const { targetInfos } = await send("Target.getTargets");
const want = process.env.PAGE_URL;
const pages = targetInfos.filter((t) => t.type === "page" && !t.url.startsWith("devtools"));
const page = pages.find((t) => t.url === want) ?? pages[0];
const { sessionId } = await send("Target.attachToTarget", { targetId: page.targetId, flatten: true });
for (let i = 0; i < Number(times); i++) {
  await send("Input.dispatchMouseEvent", { type: "mouseWheel", x: Number(x), y: Number(y), deltaX: 0, deltaY: Number(dy), pointerType: "mouse" }, sessionId);
  await new Promise((r) => setTimeout(r, 40));
}
await send("Target.detachFromTarget", { sessionId });
ws.close();
