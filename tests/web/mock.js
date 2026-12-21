// Хуурамч Apps Script сервер: window.fetch-ийг API_URL дээр солино
const TD = ((d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`)(new Date());
window.__calls = []; window.__net = true; window.__delay = 30; window.__expire = false;
const XSS = '<img src=x onerror="window.__xss=1">';
const M = {
  users: { bat: { pw: "secret1", status: "pending" } },
  tokens: {}, logs: [
    { date: TD, time: "10:00:00", user: "bat", camera: XSS, cls: "Чоно", prob: 91.2, pd: 95.0, alarm: true, detected: "2026-12-19 09:59:58" },
    { date: TD, time: "09:00:00", user: "dorj", camera: "Камер-2", cls: "Хонь", prob: 80, pd: 3, alarm: false },
  ],
};
function handle(r) {
  const fail = (e) => ({ ok: false, error: e });
  const sess = M.tokens[r.token];
  const need = (role) => {
    if (window.__expire || !sess) return "Нэвтрэх хугацаа дууссан. Дахин нэвтэрнэ үү";
    if (role === "admin" && sess.role !== "admin") return "Энэ үйлдэл зөвхөн admin-д";
    return null;
  };
  let e;
  switch (r.action) {
    case "register":
      if (M.users[r.username]) return fail("Энэ нэр бүртгэлтэй байна");
      M.users[r.username] = { pw: r.password, status: "pending" };
      return { ok: true, status: "pending", msg: "Бүртгэгдлээ. Admin зөвшөөрсний дараа нэвтэрнэ." };
    case "login": {
      if (r.role === "admin") { if (r.password !== "adminpw") return fail("Нэр эсвэл нууц үг буруу"); }
      else {
        const u = M.users[r.username];
        if (!u || u.pw !== r.password) return fail("Нэр эсвэл нууц үг буруу");
        if (u.status === "pending") return fail("Admin зөвшөөрөөгүй байна");
        if (u.status !== "approved") return fail("Энэ хэрэглэгч хаагдсан байна");
      }
      const t = "tok" + Math.random();
      M.tokens[t] = { u: r.role === "admin" ? "admin" : r.username, role: r.role === "admin" ? "admin" : "user" };
      return { ok: true, token: t, role: M.tokens[t].role, username: M.tokens[t].u, expires_in: 21600 };
    }
    case "logout": delete M.tokens[r.token]; return { ok: true };
    case "users": if ((e = need("admin"))) return fail(e);
      return { ok: true, users: [...Object.entries(M.users).map(([n, u]) => ({ username: n, status: u.status, created: "2026-12-19 08:00:00", last_login: "" })),
                                 { username: XSS, status: "pending", created: XSS, last_login: "" }] };
    case "approve": case "block": if ((e = need("admin"))) return fail(e);
      M.users[r.username].status = r.action === "approve" ? "approved" : "blocked";
      return { ok: true, username: r.username, status: M.users[r.username].status };
    case "log": if ((e = need("user"))) return fail(e);
      if (!["horse","cattle","sheep","goat","camel","dog","wolf","bear","snow_leopard"].includes(r.cls)) return fail("Үл мэдэх анги: " + r.cls);
      if (!(r.prob >= 0 && r.prob <= 1) || !(r.pd >= 0 && r.pd <= 1)) return fail("Магадлал 0–1 хооронд байна");
      M.logs.unshift({ date: TD, time: "11:00:00", user: sess.u, camera: r.camera, cls: r.cls, prob: r.prob * 100, pd: r.pd * 100, alarm: r.alarm, detected: r.at || "" });
      return { ok: true };
    case "list": if ((e = need("user"))) return fail(e);
      return { ok: true, rows: M.logs.filter(l => (sess.role === "admin" ? (!r.user || l.user === r.user) : l.user === sess.u) && (!r.camera || l.camera === r.camera)) };
    case "stats": if ((e = need("admin"))) return fail(e);
      return { ok: true, total: 2, alarms: 1, byClass: { "Чоно": 1, "Хонь": 1 }, byCamera: { [XSS]: 1, "Камер-2": 1 }, byUser: { bat: 1, dorj: 1 },
               cameras: M.cams || [{ camera: XSS, user: "bat", cls: "Чоно", pd: 95, alarm: true, seen: XSS }], now: "2026-12-20 12:00:00" };
  }
  return fail("Үл мэдэх action");
}
const realFetch = window.fetch;
window.fetch = async (url, opt) => {
  if (!String(url).startsWith("https://script.google.com/")) return realFetch(url, opt);
  const req = JSON.parse(opt.body);
  window.__calls.push(req);
  await new Promise(r => setTimeout(r, req.action === "log" ? window.__logDelay || window.__delay : window.__delay));
  if (!window.__net) throw new TypeError("Failed to fetch");
  return new Response(JSON.stringify(handle(req)), { status: 200 });
};
window.__M = M;
