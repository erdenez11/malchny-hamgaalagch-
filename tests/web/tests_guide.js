// 5-р шатны хөтөч дээрх тест: «Заавар» хуудас, анх нэвтрэхэд 3 алхмын танилцуулга (хэрэглэгч бүрт нэг удаа), Камер хуудсын «?» товч
(async () => {
  const out = [], sleep = (ms) => new Promise(r => setTimeout(r, ms));
  const check = (name, cond, extra = "") => out.push((cond ? "PASS " : "FAIL ") + name + (cond ? "" : "  → " + extra));
  const vis = (id) => !$(id).hidden;
  const navVisible = (h) => !document.querySelector(`nav.menu a[href="#${h}"]`).hidden;
  const activePage = () => (document.querySelector(".page.active") || {}).id;
  const loginUser = async (u, pw) => {
    document.querySelector('[data-lrole="user"]').click();
    $("lUser").value = u; $("lPass").value = pw; $("loginForm").requestSubmit(); await sleep(600);
  };
  try {
    await sleep(200);
    __M.users.bat.status = "approved"; __M.users.dorj = { pw: "pw2", status: "approved" };
    localStorage.removeItem("malchny_intro_v1:bat"); localStorage.removeItem("malchny_intro_v1:dorj");

    // 1) user анх нэвтрэхэд танилцуулга
    await loginUser("bat", "secret1");
    check("G1 user нэвтэрсэн", !vis("login") && sess && sess.role === "user", $("lMsgT").textContent);
    check("G2 анх нэвтрэхэд танилцуулга гарсан (1 / 3)", vis("intro") && $("introN").textContent === "1 / 3" && $("introT").textContent.startsWith("1."));
    check("G3 цэсэнд Заавар (user)", navVisible("guide") && navVisible("camera") && navVisible("log") && !navVisible("dashboard"));
    $("introNext").click(); $("introNext").click();
    check("G4 «Дараа» 2 удаа → 3 / 3, «Дараа» нуугдсан", $("introN").textContent === "3 / 3" && !vis("introNext") && $("introOk").classList.contains("primary"));
    $("introOk").click();
    check("G5 «Ойлголоо» → хаагдсан, localStorage-д тэмдэглэсэн", !vis("intro") && localStorage.getItem("malchny_intro_v1:bat") === "1");

    // 2) «?» товч → Заавар, «Танилцуулгыг дахин харах»
    location.hash = "#camera"; await sleep(50);
    document.querySelector("#page-camera .help-btn").click(); await sleep(50);
    check("G6 Камер хуудсын «?» → Заавар хуудас", activePage() === "page-guide" && location.hash === "#guide", activePage());
    check("G7 Заавар: 9 карт, 0.45 ба 30 см – 1 м бичигдсэн", document.querySelectorAll("#page-guide .gcard").length === 9 &&
      $("page-guide").textContent.includes("0.45") && $("page-guide").textContent.includes("30 см – 1 м"));
    $("introAgain").click();
    check("G8 «Танилцуулгыг дахин харах» → 1 / 3-аас эхэлнэ", vis("intro") && $("introN").textContent === "1 / 3");
    $("intro").dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    check("G9 Escape → хаагдана", !vis("intro"));

    // 3) гараад дахин нэвтрэхэд гарахгүй; өөр хэрэглэгчид гарна
    $("btnLogout").click(); await sleep(100);
    await loginUser("bat", "secret1");
    check("G10 bat дахин нэвтрэхэд танилцуулга гарахгүй", !vis("login") && !vis("intro"));
    $("btnLogout").click(); await sleep(100);
    await loginUser("dorj", "pw2");
    check("G11 өөр хэрэглэгч (dorj) анх → танилцуулга гарна", !vis("login") && vis("intro"));
    $("introOk").click();
    check("G12 dorj «Ойлголоо» (1-р алхамд) → нэг удаа гэж тэмдэглэнэ", !vis("intro") && localStorage.getItem("malchny_intro_v1:dorj") === "1");

    // 4) admin: автоматаар гарахгүй, Заавар цэсэнд байна
    $("btnLogout").click(); await sleep(100);
    document.querySelector('[data-lrole="admin"]').click(); $("lPass").value = "adminpw"; $("loginForm").requestSubmit(); await sleep(600);
    check("G13 admin: танилцуулга автоматаар гарахгүй, Заавар цэсэнд", sess && sess.role === "admin" && !vis("intro") && navVisible("guide"));
    location.hash = "#guide"; await sleep(50);
    check("G14 admin Заавар хуудас нээгдэнэ", activePage() === "page-guide");
  } catch (e) { out.push("FAIL exception " + e.message); }
  const pass = out.filter(l => l.startsWith("PASS")).length, fail = out.filter(l => l.startsWith("FAIL")).length;
  out.push(`Дүн: ${pass} PASS, ${fail} FAIL`);
  const pre = document.createElement("pre"); pre.id = "results"; pre.textContent = out.join("\n"); document.body.append(pre);
})();
