/**
 * Малчны хамгаалагч — Google Apps Script backend (1–3-р шат; 3: Илэрсэн цаг, stats-д камерын age / alarm_age)
 *
 * Вэб (GitHub Pages) → POST (text/plain, JSON) → doPost → Google Sheet
 *   {action: "register" | "login" | "logout" | "approve" | "block" | "users" | "log" | "list" | "stats" | "ping", ...}
 * Хариу: {ok: true, ...} эсвэл {ok: false, error: "Монгол тайлбар"}
 *
 * Нууц үг: hash = SHA-256 давталт (HASH_ROUNDS) — salt хэрэглэгч бүрт санамсаргүй. Нууц үгийг хэзээ ч хадгалахгүй.
 * Admin-ий hash: Script Properties (ADMIN_SALT, ADMIN_HASH) — кодонд нууц үг байхгүй. Тохируулах: setupAdmin().
 * Токен: CacheService, 6 цаг, хүсэлт бүрт дахин 6 цаг сунгана ("гулсах" хугацаа).
 * Sheet-ийн хуудсуудыг хэрэглэгч ГАРААР үүсгэнэ — код хуудас үүсгэхгүй (checkSheets() зөвхөн шалгана).
 */

// ===== Тогтмолууд =====
const HEAD = {                                   // хуудас бүрийн 1-р мөр (яг ийм байх ёстой)
  Users:    ["нэр", "salt", "hash", "төлөв", "үүссэн", "сүүлд нэвтэрсэн"],
  Logs:     ["огноо", "цаг", "хэрэглэгч", "камер", "анги", "магадлал (%)", "P(аюул) (%)", "дохио", "Илэрсэн цаг"],
  Cameras:  ["камер", "хэрэглэгч", "сүүлийн анги", "P(аюул) (%)", "дохио", "сүүлд харсан"],
  Settings: ["түлхүүр", "утга"],
};
const CLASS_MN = {                               // model/lr.json-ийн анги → Монгол нэр
  horse: "Адуу", cattle: "Үхэр", sheep: "Хонь", goat: "Ямаа", camel: "Тэмээ", dog: "Нохой",
  wolf: "Чоно", bear: "Баавгай", snow_leopard: "Ирвэс", other: "Тодорхойгүй",
};
const HASH_ROUNDS = 1000;        // SHA-256 давталт (өөрчилбөл хуучин бүх hash ажиллахгүй болно!)
const TOKEN_TTL = 21600;         // токены хугацаа, сек (6 цаг = CacheService-ийн дээд хязгаар)
const MAX_FAILS = 5;             // хэдэн удаа буруу нууц үг оруулбал түгжих
const LOCK_SEC = 600;            // түгжих хугацаа, сек (10 мин)
const PASS_MIN = 6, PASS_MAX = 64;
const NAME_RE = /^[\p{L}\p{N}_]{3,20}$/u;   // нэр: үсэг (кирилл ч болно), тоо, _ ; 3–20 тэмдэгт
const CAMERA_MAX = 30;           // камерын нэрийн урт
const LIST_DEFAULT = 100, LIST_MAX = 500;   // list-ийн буцаах мөр
const TIME_FMT = "yyyy-MM-dd HH:mm:ss";
const AT_RE = /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/;   // хөтчийн илгээсэн "Илэрсэн цаг"

// ===== Орох цэг =====
/** Хөтөчөөр URL нээхэд: API ажиллаж байгааг л харуулна (өгөгдөл өгөхгүй) */
function doGet() {
  return reply({ ok: true, msg: "Малчны хамгаалагч API ажиллаж байна" });
}

/** Бүх хүсэлт: JSON биеийг уншиж, action-аар салгана. Нэг зэрэг бичихгүйн тулд түгжинэ. */
function doPost(e) {
  let req;
  try { req = JSON.parse(e.postData.contents); } catch (err) { return fail("Хүсэлт JSON биш байна"); }
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(15000)) return fail("Сервер завгүй байна, дахин оролдоно уу");
  try {
    const fn = ACTIONS[req.action];
    if (!fn) return fail("Үл мэдэх action: " + req.action);
    return reply(fn(req));
  } catch (err) {
    return fail(String(err.message || err));     // throw new Error("...") → {ok:false, error:"..."}
  } finally {
    lock.releaseLock();
  }
}

const ACTIONS = {
  ping: () => ({ ok: true, msg: "pong" }),
  register: register, login: login, logout: logout,
  approve: (r) => setStatus(r, "approved"), block: (r) => setStatus(r, "blocked"),
  users: users, log: addLog, list: list, stats: stats,
};

// ===== Бүртгүүлэх, нэвтрэх =====
/** Шинэ хэрэглэгч — төлөв "pending" (admin зөвшөөрөх хүртэл нэвтэрч чадахгүй) */
function register(r) {
  if (String(setting("REGISTER_OPEN", "TRUE")).toUpperCase() === "FALSE") throw new Error("Бүртгэл түр хаалттай");
  const name = checkName(r.username);
  checkPassword(r.password);
  if (name === "admin") throw new Error("Энэ нэрийг ашиглах боломжгүй");
  if (findUser(name)) throw new Error("Энэ нэр бүртгэлтэй байна");
  const salt = Utilities.getUuid();
  sheet("Users").appendRow([txt(name), txt(salt), txt(hashPassword(salt, r.password)), "pending", txt(now().full), ""]);
  return { ok: true, status: "pending", msg: "Бүртгэгдлээ. Admin зөвшөөрсний дараа нэвтэрнэ." };
}

/** Нэвтрэх: r.role = "admin" (зөвхөн нууц үг) эсвэл "user" (нэр + нууц үг) → токен */
function login(r) {
  const isAdmin = r.role === "admin";
  const name = isAdmin ? "admin" : String(r.username || "").trim().toLowerCase();
  const cache = CacheService.getScriptCache(), failKey = "fail_" + name;
  if (Number(cache.get(failKey) || 0) >= MAX_FAILS) throw new Error("Олон удаа буруу оруулсан. 10 минутын дараа оролдоно уу");

  let ok = false, user = null;
  if (isAdmin) {
    const p = PropertiesService.getScriptProperties();
    const salt = p.getProperty("ADMIN_SALT"), hash = p.getProperty("ADMIN_HASH");
    if (!salt || !hash) throw new Error("Admin тохируулаагүй (setupAdmin ажиллуулна уу)");
    ok = hashPassword(salt, String(r.password || "")) === hash;
  } else {
    user = findUser(name);
    // Нэр байхгүй үед ч hash тооцно — хариуны хугацаагаар "нэр байгаа эсэх"-ийг таахааргүй
    const h = hashPassword(user ? user.salt : "x", String(r.password || ""));
    ok = !!user && h === user.hash;
  }
  if (!ok) {
    cache.put(failKey, String(Number(cache.get(failKey) || 0) + 1), LOCK_SEC);
    throw new Error("Нэр эсвэл нууц үг буруу");
  }
  cache.remove(failKey);
  if (user && user.status === "pending") throw new Error("Admin зөвшөөрөөгүй байна");
  if (user && user.status !== "approved") throw new Error("Энэ хэрэглэгч хаагдсан байна");
  if (user) sheet("Users").getRange(user.row, 6).setValue(txt(now().full));

  const token = Utilities.getUuid() + Utilities.getUuid();
  const sess = { u: name, role: isAdmin ? "admin" : "user", gen: adminGen() };
  cache.put("tok_" + token, JSON.stringify(sess), TOKEN_TTL);
  return { ok: true, token: token, role: sess.role, username: name, expires_in: TOKEN_TTL };
}

function logout(r) {
  CacheService.getScriptCache().remove("tok_" + String(r.token || ""));
  return { ok: true };
}

// ===== Admin: хэрэглэгч удирдах =====
/** approve / block — r.username-ийн төлөвийг солино (approve нь хаасныг дахин нээхэд ч ашиглагдана) */
function setStatus(r, status) {
  need(r, "admin");
  const user = findUser(String(r.username || "").trim().toLowerCase());
  if (!user) throw new Error("Хэрэглэгч олдсонгүй");
  sheet("Users").getRange(user.row, 4).setValue(status);
  return { ok: true, username: user.name, status: status };
}

/** Хэрэглэгчдийн жагсаалт (salt, hash-гүй) — admin самбарын "зөвшөөрөх" хэсэгт */
function users(r) {
  need(r, "admin");
  const rows = sheet("Users").getDataRange().getValues().slice(1);
  return { ok: true, users: rows.map(v => ({ username: String(v[0]), status: String(v[3]),
                                             created: String(v[4]), last_login: String(v[5]) })) };
}

// ===== Илрүүлэлт =====
/**
 * Нэг илрүүлэлт: Logs-д мөр нэмж, Cameras-д камерын сүүлийн төлөвийг шинэчилнэ.
 * "огноо", "цаг" = сервер хүлээн авсан цаг (өмнөх шигээ). "Илэрсэн цаг" (I багана) = хөтчийн r.at;
 * буруу хэлбэртэй эсвэл байхгүй (хуучин хөтөч) бол хоосон үлдээнэ — мөрийг татгалзахгүй.
 */
function addLog(r) {
  const s = need(r, "user");
  const camera = String(r.camera || "").trim();
  if (!camera || camera.length > CAMERA_MAX) throw new Error("Камерын нэр 1–" + CAMERA_MAX + " тэмдэгт байна");
  const mn = CLASS_MN[r.cls];
  if (!mn) throw new Error("Үл мэдэх анги: " + r.cls);
  const prob = percent(r.prob), pd = percent(r.pd), alarm = r.alarm === true ? "ДОХИО" : "";
  const at = AT_RE.test(String(r.at || "")) ? txt(r.at) : "";
  const t = now();
  sheet("Logs").appendRow([txt(t.date), txt(t.time), txt(s.u), txt(camera), mn, prob, pd, alarm, at]);

  const cam = sheet("Cameras"), names = cam.getDataRange().getValues().map(v => String(v[0]));
  const row = [txt(camera), txt(s.u), mn, pd, alarm, txt(t.full)];
  const i = names.indexOf(camera);
  if (i >= 1) cam.getRange(i + 1, 1, 1, row.length).setValues([row]);
  else cam.appendRow(row);
  return { ok: true };
}

/** Бүртгэл: admin бүгдийг (r.camera, r.user-ээр шүүнэ), user зөвхөн өөрийнхийг. Шинэ нь эхэнд. */
function list(r) {
  const s = need(r, "user");
  const who = s.role === "admin" ? String(r.user || "").trim().toLowerCase() : s.u;
  const camera = String(r.camera || "").trim();
  const limit = Math.min(Math.max(Number(r.limit) || LIST_DEFAULT, 1), LIST_MAX);
  const rows = sheet("Logs").getDataRange().getValues(), out = [];
  for (let i = rows.length - 1; i >= 1 && out.length < limit; i--) {
    const v = rows[i];
    if (who && String(v[2]) !== who) continue;
    if (camera && String(v[3]) !== camera) continue;
    out.push({ date: String(v[0]), time: String(v[1]), user: String(v[2]), camera: String(v[3]),
               cls: String(v[4]), prob: Number(v[5]), pd: Number(v[6]), alarm: v[7] === "ДОХИО",
               detected: v.length > 8 ? String(v[8]) : "" });   // хуучин мөрөнд I багана хоосон
  }
  return { ok: true, rows: out };
}

/**
 * Тоолол (admin): анги, камер, хэрэглэгч бүрийн тоо + камер бүрийн сүүлийн төлөв.
 * Камер бүрт: age = сүүлд мэдээ ирснээс хойш хэдэн секунд, alarm_age = сүүлийн ДОХИО-ноос хойш хэдэн секунд
 * (хоёулаа серверийн цагаар — хөтчийн цаг буруу байсан ч зөв). Самбар 15 сек тутам үүнийг татна.
 */
function stats(r) {
  need(r, "admin");
  const byClass = {}, byCamera = {}, byUser = {}, lastAlarm = {};
  let alarms = 0;
  const rows = sheet("Logs").getDataRange().getValues().slice(1);
  rows.forEach(v => {
    byClass[v[4]] = (byClass[v[4]] || 0) + 1;
    byCamera[v[3]] = (byCamera[v[3]] || 0) + 1;
    byUser[v[2]] = (byUser[v[2]] || 0) + 1;
    if (v[7] === "ДОХИО") { alarms++; lastAlarm[v[3]] = v; }   // мөр цагийн дарааллаар → сүүлийнх нь үлдэнэ
  });
  const cameras = sheet("Cameras").getDataRange().getValues().slice(1).map(v => {
    const c = { camera: String(v[0]), user: String(v[1]), cls: String(v[2]), pd: Number(v[3]),
                alarm: v[4] === "ДОХИО", seen: cellTime(v[5]), age: ageSec(v[5]), alarm_age: null };
    const a = lastAlarm[c.camera];
    if (a) {
      const when = cellTime(a[0]) + " " + cellTime(a[1]);
      c.alarm_age = ageSec(when); c.alarm_time = when; c.alarm_cls = String(a[4]); c.alarm_pd = Number(a[6]);
      c.alarm_detected = a.length > 8 ? String(a[8]) : "";
    }
    return c;
  });
  return { ok: true, total: rows.length, alarms: alarms, byClass: byClass, byCamera: byCamera,
           byUser: byUser, cameras: cameras, now: now().full };
}

/** Нүдний цаг → текст (бид ' -тэй текстээр бичдэг; хэрэв Sheet огноо болгож хувиргасан бол буцааж форматлана) */
function cellTime(v) {
  if (v instanceof Date) return Utilities.formatDate(v, Session.getScriptTimeZone(), TIME_FMT);
  return String(v);
}

/** "yyyy-MM-dd HH:mm:ss" (скриптийн цагийн бүс) → одооноос хэдэн секундын өмнө. Уншиж чадахгүй бол null. */
function ageSec(v) {
  try {
    const d = v instanceof Date ? v : Utilities.parseDate(String(v), Session.getScriptTimeZone(), TIME_FMT);
    const s = Math.round((Date.now() - d.getTime()) / 1000);
    return isFinite(s) ? Math.max(0, s) : null;
  } catch (err) { return null; }
}

// ===== Токен, эрх =====
/** Токеныг шалгана (гулсах хугацаа: хүчинтэй бол дахин 6 цаг). role = "admin" бол зөвхөн admin. */
function need(r, role) {
  const cache = CacheService.getScriptCache(), key = "tok_" + String(r.token || "");
  const raw = r.token ? cache.get(key) : null;
  if (!raw) throw new Error("Нэвтрэх хугацаа дууссан. Дахин нэвтэрнэ үү");
  const s = JSON.parse(raw);
  if (s.role === "admin" && s.gen !== adminGen()) throw new Error("Admin нууц үг солигдсон. Дахин нэвтэрнэ үү");
  if (role === "admin" && s.role !== "admin") throw new Error("Энэ үйлдэл зөвхөн admin-д");
  if (s.role === "user") {                       // хаагдсан хэрэглэгч шууд зогсоно (токен хүчинтэй ч)
    const u = findUser(s.u);
    if (!u || u.status !== "approved") { cache.remove(key); throw new Error("Энэ хэрэглэгч хаагдсан байна"); }
  }
  cache.put(key, raw, TOKEN_TTL);
  return s;
}

/** Admin нууц үг солих бүрт нэмэгдэх тоо — хуучин admin токенууд хүчингүй болно */
function adminGen() {
  return PropertiesService.getScriptProperties().getProperty("ADMIN_GEN") || "0";
}

// ===== Туслах функцууд =====
function sheet(name) {
  const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(name);
  if (!sh) throw new Error("'" + name + "' хуудас алга (GOOGLE_SETUP_MN.md-г үзнэ үү)");
  return sh;
}

/** Users-ээс нэрээр хайна → {row, name, salt, hash, status} эсвэл null */
function findUser(name) {
  const rows = sheet("Users").getDataRange().getValues();
  for (let i = 1; i < rows.length; i++) {
    if (String(rows[i][0]) === name) {
      return { row: i + 1, name: name, salt: String(rows[i][1]), hash: String(rows[i][2]), status: String(rows[i][3]) };
    }
  }
  return null;
}

/** Settings хуудаснаас утга уншина (байхгүй бол def) */
function setting(key, def) {
  const rows = sheet("Settings").getDataRange().getValues();
  for (let i = 1; i < rows.length; i++) if (String(rows[i][0]) === key) return rows[i][1];
  return def;
}

function checkName(name) {
  const n = String(name || "").trim().toLowerCase();
  if (!NAME_RE.test(n)) throw new Error("Нэр 3–20 тэмдэгт: үсэг, тоо, _ л байна");
  return n;
}
function checkPassword(p) {
  if (typeof p !== "string" || p.length < PASS_MIN || p.length > PASS_MAX) {
    throw new Error("Нууц үг " + PASS_MIN + "–" + PASS_MAX + " тэмдэгт байна");
  }
}

/** hash = SHA-256(salt + нууц үг), дараа нь 999 удаа SHA-256(өмнөх hash + salt) */
function hashPassword(salt, password) {
  let h = sha256Hex(salt + password);
  for (let i = 1; i < HASH_ROUNDS; i++) h = sha256Hex(h + salt);
  return h;
}
function sha256Hex(s) {
  const b = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, s, Utilities.Charset.UTF_8);
  let hex = "";
  for (let i = 0; i < b.length; i++) hex += ((b[i] + 256) % 256).toString(16).padStart(2, "0");   // byte −128…127 → 00…ff
  return hex;
}

/** 0–1 хоорондын магадлал → хувь (1 оронтой) */
function percent(x) {
  const v = Number(x);
  if (!(v >= 0 && v <= 1)) throw new Error("Магадлал 0–1 хооронд байна");
  return Math.round(v * 1000) / 10;
}

/** Текстийг Sheet-д яг текстээр нь бичнэ: эхэнд ' → томьёо (=, +, -, @) болохгүй, огноо/тоо болж хувирахгүй */
function txt(s) { return "'" + String(s); }

/** Одоогийн цаг (скриптийн цагийн бүс — Project Settings-д Ulaanbaatar) */
function now() {
  const d = new Date(), tz = Session.getScriptTimeZone();
  const date = Utilities.formatDate(d, tz, "yyyy-MM-dd"), time = Utilities.formatDate(d, tz, "HH:mm:ss");
  return { date: date, time: time, full: date + " " + time };
}

function reply(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
function fail(msg) { return reply({ ok: false, error: msg }); }

// ===== Editor-оос гараар ажиллуулах функцууд (вэбээс дуудагдахгүй) =====
/**
 * Admin нууц үг тохируулах / солих:
 * Script Properties-д ADMIN_PASSWORD нэмээд энэ функцыг Run → hash болгож, ADMIN_PASSWORD-ийг өөрөө устгана.
 */
function setupAdmin() {
  const p = PropertiesService.getScriptProperties();
  const pw = p.getProperty("ADMIN_PASSWORD");
  if (!pw) { Logger.log("АЛДАА: Script Properties-д ADMIN_PASSWORD алга"); return; }
  if (pw.length < PASS_MIN) { Logger.log("АЛДАА: нууц үг хамгийн багадаа " + PASS_MIN + " тэмдэгт"); return; }
  const salt = Utilities.getUuid();
  p.setProperties({ ADMIN_SALT: salt, ADMIN_HASH: hashPassword(salt, pw),
                    ADMIN_GEN: String(Number(adminGen()) + 1) });   // хуучин admin токен хүчингүй
  p.deleteProperty("ADMIN_PASSWORD");
  Logger.log("OK: admin нууц үг тохирлоо, ADMIN_PASSWORD устгагдлаа");
}

/** 4 хуудас байгаа, 1-р мөр нь HEAD-тэй яг ижил эсэхийг шалгана (юу ч үүсгэхгүй, өөрчлөхгүй) */
function checkSheets() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let ok = true;
  Object.keys(HEAD).forEach(name => {
    const sh = ss.getSheetByName(name);
    if (!sh) { Logger.log("АЛДАА: '" + name + "' хуудас алга"); ok = false; return; }
    const got = sh.getRange(1, 1, 1, HEAD[name].length).getValues()[0].map(String);
    if (got.join("|") !== HEAD[name].join("|")) {
      Logger.log("АЛДАА: '" + name + "' 1-р мөр: " + got.join(" | ") + "\n   байх ёстой: " + HEAD[name].join(" | "));
      ok = false;
    } else Logger.log("OK: " + name);
  });
  const tz = Session.getScriptTimeZone();
  if (tz !== "Asia/Ulaanbaatar") { Logger.log("АЛДАА: цагийн бүс " + tz + " (appsscript.json-д Asia/Ulaanbaatar)"); ok = false; }
  else Logger.log("OK: цагийн бүс " + tz);
  Logger.log(ok ? "БҮГД OK" : "Алдааг засаад дахин ажиллуулна уу");
}

/** Sheet-д хүрэхгүй шалгалт: hash, нэр, хувь + нэг hash-ийн хугацаа (login < 1 сек байх ёстой) */
function selfTest() {
  const res = [];
  const check = (name, cond) => res.push((cond ? "PASS " : "FAIL ") + name);
  check("hash тогтмол", hashPassword("s1", "нууц123") === hashPassword("s1", "нууц123"));
  check("өөр salt → өөр hash", hashPassword("s1", "нууц123") !== hashPassword("s2", "нууц123"));
  check("hash 64 hex", /^[0-9a-f]{64}$/.test(hashPassword("s1", "abc")));
  check("нэр: bat_01 зөв", NAME_RE.test("bat_01"));
  check("нэр: бат зөв (кирилл)", NAME_RE.test("бат"));
  check("нэр: '=1+1' буруу", !NAME_RE.test("=1+1"));
  check("нэр: 'ab' богино", !NAME_RE.test("ab"));
  check("хувь 0.873 → 87.3", percent(0.873) === 87.3);
  const a0 = ageSec(now().full);
  check("ageSec(одоо) = " + a0 + " сек (0–2 байх ёстой, цагийн бүс зөв)", a0 !== null && a0 <= 2);
  check("ageSec(буруу текст) = null", ageSec("=1+1") === null);
  check("Илэрсэн цаг: '2026-12-20 10:00:00' зөв, '=1+1' буруу", AT_RE.test("2026-12-20 10:00:00") && !AT_RE.test("=1+1"));
  const t0 = Date.now(); hashPassword(Utilities.getUuid(), "test_password"); const ms = Date.now() - t0;
  check("нэг hash (" + HASH_ROUNDS + " давталт) = " + ms + " мс < 1000 мс", ms < 1000);
  Logger.log(res.join("\n"));
}
