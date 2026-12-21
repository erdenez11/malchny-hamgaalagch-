// Хөтөч дээрх тест: үр дүнг <pre id="results">-д бичнэ (headless Edge --dump-dom)
(async () => {
  const out = [], sleep = (ms) => new Promise(r => setTimeout(r, ms));
  const check = (name, cond, extra = "") => out.push((cond ? "PASS " : "FAIL ") + name + (cond ? "" : "  → " + extra));
  const vis = (id) => !$(id).hidden;
  const navVisible = (h) => !document.querySelector(`nav.menu a[href="#${h}"]`).hidden;
  const submit = async (wait = 300) => { $("loginForm").requestSubmit(); await sleep(wait); };
  try {
    await sleep(200);
    check("1 эхлэхэд нэвтрэх дэлгэц", vis("login") && $("app").inert);

    // хэрэглэгч, зөвшөөрөөгүй
    $("lUser").value = "Bat"; $("lPass").value = "secret1";
    window.__delay = 400; $("loginForm").requestSubmit(); await sleep(100);
    check("2 хүлээх үед 'Шалгаж байна' + эргэлдэх дүрс + товч идэвхгүй",
      $("lMsgT").textContent.startsWith("Шалгаж байна") && !$("lSpin").hidden && $("lGo").disabled, $("lMsgT").textContent);
    await sleep(500); window.__delay = 30;
    check("3 pending → алдааны мэдээ", $("lMsgT").textContent === "Admin зөвшөөрөөгүй байна" && vis("login"), $("lMsgT").textContent);

    // бүртгүүлэх
    $("lSwitch").click();
    check("4 бүртгүүлэх горим: нууц үг 2 талбар", vis("lPass2F") && $("lGo").textContent === "Бүртгүүлэх");
    $("lUser").value = "tuya"; $("lPass").value = "abc123"; $("lPass2").value = "abc124"; await submit(50);
    check("5 нууц үг таарахгүй → сервер дуудахгүй", $("lMsgT").textContent.includes("таарахгүй") && !__calls.some(c => c.action === "register"));
    $("lPass2").value = "abc123"; await submit();
    check("6 бүртгүүлсэн → pending мэдээ, нэвтрэх горимд буцсан", __M.users.tuya && __M.users.tuya.status === "pending" && $("lGo").textContent === "Нэвтрэх" && $("lMsg").classList.contains("ok"), $("lMsgT").textContent);

    // admin
    document.querySelector('[data-lrole="admin"]').click();
    check("7 admin горим: нэрийн талбар нуугдсан", !vis("lUserF"));
    $("lPass").value = "wrong"; await submit();
    check("8 admin буруу нууц үг", $("lMsgT").textContent === "Нэр эсвэл нууц үг буруу");
    $("lPass").value = "adminpw"; await submit(600);
    check("9 admin нэвтэрсэн: апп нээгдсэн", !vis("login") && !$("app").inert && sess.role === "admin");
    check("10 admin цэс: Самбар, Хэрэглэгчид, Тоолол, Үр дүн, Хэрхэн харагдана",
      ["dashboard", "users", "counts", "results", "how"].every(navVisible) && !$("fCam").hidden);
    check("11 серверийн өгөгдөл татсан (list, users, stats)", ["list", "users", "stats"].every(a => __calls.some(c => c.action === a && c.token)));
    check("12 XSS: серверийн <img onerror> ажиллаагүй", window.__xss === undefined);
    check("13 XSS: текстээр харагдана (бүртгэл, хэрэглэгч, тоолол)",
      $("logBody").textContent.includes("<img src=x") && $("userBody").textContent.includes("<img src=x") && $("camBody").textContent.includes("<img src=x")
      && !document.querySelector("#logBody img, #userBody img, #camBody img, #recent img, #fCam img"));
    check("14 Самбар: өнөөдрийн 2, дохио 1", $("tToday").textContent === "2" && $("tBad").textContent === "1", $("tToday").textContent + "/" + $("tBad").textContent);
    check("15 хүлээгдэж буй badge = 3 (bat, tuya, xss)", $("userBadge").textContent === "3" && !$("userBadge").hidden, $("userBadge").textContent);

    // зөвшөөрөх
    document.querySelector('#userBody button[data-act="approve"][data-u="bat"]').click(); await sleep(200);
    check("16 bat зөвшөөрсөн", __M.users.bat.status === "approved" && users.find(u => u.username === "bat").status === "approved");
    // шүүлтүүр
    $("fUser").value = "dorj"; $("fUser").onchange(); await sleep(200);
    check("17 хэрэглэгчээр шүүх → серверт user=dorj", __calls.at(-1).action === "list" && __calls.at(-1).user === "dorj" && logRows.length === 1 && logRows[0].user === "dorj");
    $("fUser").value = ""; $("fCam").value = "Камер-2"; $("fCam").onchange(); await sleep(200);
    check("18 камераар шүүх", __calls.at(-1).camera === "Камер-2" && logRows.length === 1);
    $("fCam").value = "";

    // гарах
    $("btnLogout").click(); await sleep(150);
    check("19 гарах: нэвтрэх дэлгэц, токен устсан, өгөгдөл цэвэрлэгдсэн",
      vis("login") && !localStorage.getItem(SESSION_KEY) && __calls.at(-1).action === "logout" && logRows.length === 0 && users.length === 0);

    // хэрэглэгч
    document.querySelector('[data-lrole="user"]').click();
    $("lUser").value = "bat"; $("lPass").value = "secret1"; await submit(500);
    check("20 bat нэвтэрсэн (user)", sess && sess.role === "user" && sess.username === "bat");
    check("21 user цэс: зөвхөн Камер + Бүртгэл", navVisible("camera") && navVisible("log") && !["dashboard", "users", "counts", "results", "how", "about"].some(navVisible) && $("fCam").hidden);
    location.hash = "#counts"; await sleep(50);
    check("22 user #counts → Камер хуудас", document.querySelector(".page.active").id === "page-camera");
    check("23 user stats/users дуудаагүй", !__calls.slice(-3).some(c => c.action === "stats" || c.action === "users"));
    check("24 user зөвхөн өөрийн мөр", logRows.every(r => r.user === "bat"));

    // дараалал: арын горим
    window.__logDelay = 1500;
    alarm = true; $("camName").value = "Хотон-1";
    const t0 = performance.now(); addLog("wolf", 0.93, 1.0000002); const dt = performance.now() - t0;
    check(`25 addLog шууд буцна (${dt.toFixed(1)} мс, сервер 1500 мс)`, dt < 20);
    check("26 дараалал localStorage-д", JSON.parse(localStorage.getItem(QUEUE_KEY)).length === 1);
    await sleep(1700); window.__logDelay = 0;
    const last = __calls.filter(c => c.action === "log").at(-1);
    check("27 илгээсэн: камер, анги, pd ≤ 1, дохио", last.camera === "Хотон-1" && last.cls === "wolf" && last.pd === 1 && last.alarm === true, JSON.stringify(last));
    check("28 илгээсний дараа дараалал хоосон, хүснэгтэд нэмэгдсэн", queue.length === 0 && logRows[0].camera === "Хотон-1" && logRows[0].cls === "Чоно");

    // сүлжээгүй
    window.__net = false; alarm = false;
    addLog("sheep", 0.8, 0.02); await sleep(150);
    check("29 сүлжээгүй: дараалалд үлдсэн + анхааруулга", queue.length === 1 && document.querySelector(".qstat").textContent.includes("сүлжээ алга"), document.querySelector(".qstat").textContent);
    window.__net = true; dispatchEvent(new Event("online")); await sleep(200);
    check("30 сүлжээ сэргэхэд илгээсэн", queue.length === 0 && __calls.filter(c => c.action === "log").at(-1).cls === "sheep");

    // засагдахгүй алдаа → хасна
    addLog("unicorn", 0.8, 0.1); await sleep(200);
    check("31 үл мэдэх анги → дарааллаас хасагдсан", queue.length === 0 && document.querySelector(".qstat").textContent.includes("хасагдсан"));

    // өөр хэрэглэгчийн дараалал
    queue.push({ u: "someoneelse", camera: "x", cls: "dog", prob: 0.5, pd: 0.1, alarm: false, at: "2026-12-19 10:00:00" });
    const nLog = __calls.filter(c => c.action === "log").length; flushQueue(); await sleep(150);
    check("32 өөр хэрэглэгчийн мөрийг bat-ийн нэрээр илгээхгүй", __calls.filter(c => c.action === "log").length === nLog && queue.length === 1);
    queue = []; saveJson(QUEUE_KEY, queue);

    // токен дууссан
    window.__expire = true; $("btnReload").click(); await sleep(200);
    check("33 токен дууссан → нэвтрэх дэлгэц + мэдээ", vis("login") && $("lMsgT").textContent.includes("хугацаа дууссан") && !sess);
    window.__expire = false;

    // хуучин токен (6 цагаас өмнө)
    out.push("INFO 34-р шалгалтыг дахин ачаалсан хуудсанд (STALE) хийнэ");
  } catch (e) { out.push("FAIL exception: " + e.stack); }
  const pass = out.filter(s => s.startsWith("PASS")).length, fail = out.filter(s => s.startsWith("FAIL")).length;
  out.push(`Дүн: ${pass} PASS, ${fail} FAIL`);
  const pre = document.createElement("pre"); pre.id = "results"; pre.textContent = out.join("\n"); document.body.append(pre);
})();
