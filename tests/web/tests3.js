// 3-р шатны хөтөч дээрх тест: самбарын камерын карт, 15 сек тутмын stats, admin-ий дохио, Илэрсэн цаг
(async () => {
  const out = [], sleep = (ms) => new Promise(r => setTimeout(r, ms));
  const check = (name, cond, extra = "") => out.push((cond ? "PASS " : "FAIL ") + name + (cond ? "" : "  → " + extra));
  const vis = (id) => !$(id).hidden;
  const submit = async (wait = 400) => { $("loginForm").requestSubmit(); await sleep(wait); };
  const nStats = () => __calls.filter(c => c.action === "stats").length;
  const cards = () => [...document.querySelectorAll("#camCards .camcard")];
  window.__beeps = 0; window.beep = () => { window.__beeps++; };          // дууг тоолно
  const D = dateStr(new Date());
  const XSS2 = '<img src=x onerror="window.__xss=2">';
  __M.cams = [
    { camera: "Хотон-1", user: "bat", cls: "Хонь", pd: 2, alarm: false, seen: D + " 12:00:00", age: 30, alarm_age: 60,
      alarm_time: D + " 11:59:30", alarm_cls: "Чоно", alarm_pd: 95, alarm_detected: D + " 11:59:28" },
    { camera: "Хашаа-2", user: "dorj", cls: "Үхэр", pd: 1, alarm: false, seen: "2026-12-18 08:00:00", age: 400, alarm_age: null },
    { camera: XSS2, user: XSS2, cls: XSS2, pd: 10, alarm: false, seen: XSS2, age: 10, alarm_age: 500,
      alarm_time: D + " 11:50:00", alarm_cls: XSS2, alarm_pd: 90, alarm_detected: XSS2 },
  ];
  try {
    await sleep(200);
    document.querySelector('[data-lrole="admin"]').click();
    $("lPass").value = "adminpw"; await submit(900);
    check("3.1 admin нэвтэрсэн, stats дуудсан", isAdmin() && nStats() >= 1);
    const c = cards();
    check("3.2 3 камерын карт", c.length === 3, c.length);
    check("3.3 Хотон-1: улаан (2 мин дотор ДОХИО), Чоно харагдана", c[0].classList.contains("alarm") && c[0].textContent.includes("ДОХИО") && c[0].textContent.includes("Чоно"), c[0].className);
    check("3.4 Хотон-1: нэр, хэрэглэгч, сүүлийн анги, P(аюул), хэзээ", ["Хотон-1", "bat", "Хонь", "0.02", "12:00:00", "сек өмнө"].every(t => c[0].textContent.includes(t)), c[0].textContent);
    check("3.5 Хашаа-2: саарал «Холбоогүй» (400 сек > 5 мин), огноотой", c[1].classList.contains("offline") && c[1].textContent.includes("Холбоогүй") && c[1].textContent.includes("2026-12-18 08:00:00") && c[1].textContent.includes("6 мин өмнө"), c[1].textContent);
    check("3.6 XSS камер: хэвийн (дохио 500 сек өмнө → улаан биш), «Холбоотой»", !c[2].classList.contains("alarm") && !c[2].classList.contains("offline") && c[2].textContent.includes("Холбоотой"));
    check("3.7 XSS: карт, banner-т img үүсээгүй, ажиллаагүй", !document.querySelector("#camCards img, #adminAlarm img") && window.__xss === undefined && c[2].textContent.includes("<img src=x"));
    check("3.8 admin banner харагдана: Хотон-1, Чоно, серверийн цаг, илэрсэн цаг", vis("adminAlarm") && ["Хотон-1: Чоно", "11:59:30", "илэрсэн 11:59:28"].every(t => $("adminAlarmText").textContent.includes(t)), $("adminAlarmText").textContent);
    await sleep(900);
    check("3.9 дуу: 3 дуут дохио", __beeps === 3, __beeps);

    // 15 сек тутам
    let n0 = nStats(); await sleep(15500);
    check("3.10 15 сек дараа stats дахин дуудсан", nStats() === n0 + 1, nStats() - n0);
    check("3.11 ижил дохио → дахин дуугарахгүй, banner хэвээр", __beeps === 3 && vis("adminAlarm"), __beeps);
    check("3.12 «Сүүлд шинэчилсэн» мөр", $("camsSub").textContent.includes("Сүүлд шинэчилсэн") && $("camsSub").textContent.includes("15 сек"), $("camsSub").textContent);

    // хуудас солиход ч banner харагдана
    location.hash = "#log"; await sleep(100);
    check("3.13 Бүртгэл хуудсанд ч banner харагдана", vis("adminAlarm") && document.querySelector(".page.active").id === "page-log");
    check("3.14 Бүртгэлд «Илэрсэн цаг» багана: утга ба хоосон бол —", $("logBody").textContent.includes("2026-12-19 09:59:58") && $("logBody").textContent.includes("—"));

    // 2 мин өнгөрсөн (сервер alarm_age = 130) → улаан арилна, banner нуугдана
    __M.cams[0].alarm_age = 130; __M.cams[0].age = 100;
    await sleep(15200);
    check("3.15 2 мин өнгөрсөн → улаан биш, banner нуугдсан", !cards()[0].classList.contains("alarm") && !vis("adminAlarm"), cards()[0].className);

    // шинэ дохио өөр камерт → улаан + дуу
    Object.assign(__M.cams[1], { cls: "Чоно", pd: 97, alarm: true, seen: D + " 12:05:00", age: 3, alarm_age: 3,
      alarm_time: D + " 12:05:00", alarm_cls: "Чоно", alarm_pd: 97, alarm_detected: D + " 12:04:59" });
    await sleep(15200 + 900);
    check("3.16 шинэ дохио (Хашаа-2): улаан карт, banner, +3 дуу", cards()[1].classList.contains("alarm") && $("adminAlarmText").textContent.includes("Хашаа-2: Чоно") && __beeps === 6, `${cards()[1].className} / ${__beeps}`);
    // Ойлголоо
    $("adminAlarmOk").click();
    check("3.17 «Ойлголоо» → banner нуугдсан", !vis("adminAlarm"));
    await sleep(15200);
    check("3.18 дараагийн шинэчлэлд ижил дохио → banner дахин гарахгүй, дуугүй (карт улаан хэвээр)", !vis("adminAlarm") && __beeps === 6 && cards()[1].classList.contains("alarm"));

    // сүлжээ тасарсан: сервер шинэ хариу өгөхгүй ч хөтөч хугацааг нэмж тооцно
    window.__net = false;
    await sleep(31000);
    check("3.19 сүлжээгүй 31 сек: Хашаа-2 (3+31 сек... ) хугацаа ахисан, алдааны мэдээ", cards()[1].textContent.includes("сек өмнө") && $("camsSub").textContent.includes("Шинэчилж чадсангүй"), $("camsSub").textContent);
    await sleep(95000);
    check("3.20 сүлжээгүй 2 мин+: Хашаа-2 улаан биш болсон (хөтчийн цагаар)", !cards()[1].classList.contains("alarm"), cards()[1].className);
    window.__net = true;

    // удаан сервер: давхар хүсэлт илгээхгүй
    window.__delay = 20000; n0 = nStats();
    await sleep(31000);
    check("3.21 сервер 20 сек удаан → 31 сек-д stats ≤ 2 (давхарлаагүй)", nStats() - n0 <= 2 && statsBusy !== undefined, nStats() - n0);
    window.__delay = 30; await sleep(21000);

    // гарах → банер, карт цэвэрлэгдэж, stats дуудахгүй
    $("btnLogout").click(); await sleep(200);
    n0 = nStats();
    check("3.22 гарсны дараа banner нуугдсан, карт хоосон", !vis("adminAlarm") && cards().length === 0);
    await sleep(16000);
    check("3.23 гарсны дараа stats дуудахгүй", nStats() === n0, nStats() - n0);

    // хэрэглэгч: stats дуудахгүй, Илэрсэн цаг илгээнэ
    __M.users.bat.status = "approved";
    document.querySelector('[data-lrole="user"]').click();
    $("lUser").value = "bat"; $("lPass").value = "secret1"; await submit(600);
    n0 = nStats(); await sleep(16000);
    check("3.24 user: 16 сек-д stats дуудаагүй, banner алга", sess.role === "user" && nStats() === n0 && !vis("adminAlarm"));
    alarm = true; addLog("wolf", 0.93, 0.97); await sleep(300);
    const last = __calls.filter(c => c.action === "log").at(-1);
    check("3.25 log-д at = илэрсэн цаг (YYYY-MM-DD HH:MM:SS)", last && /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(last.at), JSON.stringify(last));
    check("3.26 хүснэгтэд шинэ мөрийн Илэрсэн цаг", logRows[0].detected === last.at && $("logBody").textContent.includes(last.at));
  } catch (e) { out.push("FAIL exception: " + e.stack); }
  const pass = out.filter(s => s.startsWith("PASS")).length, fail = out.filter(s => s.startsWith("FAIL")).length;
  out.push(`Дүн: ${pass} PASS, ${fail} FAIL`);
  const pre = document.createElement("pre"); pre.id = "results"; pre.textContent = out.join("\n"); document.body.append(pre);
})();
