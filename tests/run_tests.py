# -*- coding: utf-8 -*-
"""Бүх mock тест (Google, камергүй) — headless Edge дээр ажиллаж PASS/FAIL тоолно.

Ажиллуулах (animal_guard/ хавтаснаас):
    "D:\\Documents\\3р курс\\EIS and AI\\.venv\\Scripts\\python.exe" tests\\run_tests.py

1) Code.gs  — tests/gs/harness.html: Apps Script-ийн SpreadsheetApp, Cache г.м-ийг хуурамчаар хийж Code.gs-ийг шууд ажиллуулна.
2) index.html — tests/web/: fetch-ийг хуурамч сервер (mock.js)-ээр сольж, тестийн скриптийг хуудсанд нэмнэ:
     main  = нэвтрэх, эрх, бүртгэл, дараалал (33)      stale = 7 цагийн өмнөх токен (1)
     t3    = камерын карт, 15 сек stats, ДОХИО banner, Илэрсэн цаг (26)
     guide = Заавар хуудас, анх нэвтрэхэд 3 алхмын танилцуулга, «?» товч (14)
   Тестийн хуудсыг index.html-ийн хажууд түр үүсгэнэ (_test_*.html) — зам (model/, fonts/, img/) зөв байхын тулд. Дараа нь устгана.
"""
import io, os, re, shutil, subprocess, sys, tempfile

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # animal_guard/
WEB = os.path.join(HERE, "web")

# нэр: (head-д нэмэх js, body төгсгөлд нэмэх js, virtual time (мс))
WEB_TESTS = {
    "main":  (["mock.js"], ["tests_main.js"], 60000),
    "stale": (["mock.js", "stale_head.js"], ["stale_tail.js"], 20000),
    "t3":    (["mock.js"], ["tests3.js"], 400000),   # тест өөрөө ~3 мин хүлээдэг → virtual time хурдан гүйлгэнэ
    "guide": (["mock.js"], ["tests_guide.js"], 30000),   # 5-р шат: Заавар, танилцуулга, «?» товч
}


def read(path):
    return io.open(path, encoding="utf-8").read()


def build_page(name, head_js, tail_js):
    """index.html + хуурамч сервер + тест → _test_<name>.html (index.html-ийн хажууд)."""
    html = read(os.path.join(ROOT, "index.html"))
    assert html.count("<head>") == 1 and html.count("</body>") == 1
    head = "".join("<script>" + read(os.path.join(WEB, f)) + "</script>" for f in head_js)
    tail = "".join("<script>" + read(os.path.join(WEB, f)) + "</script>" for f in tail_js)
    html = html.replace("<head>", "<head>" + head).replace("</body>", tail + "</body>")
    out = os.path.join(ROOT, "_test_" + name + ".html")
    io.open(out, "w", encoding="utf-8").write(html)
    return out


def dump_dom(path, budget_ms):
    """Хуудсыг headless Edge-д нээж, virtual time дууссаны дараах DOM-ийг буцаана."""
    prof = tempfile.mkdtemp(prefix="edge_test_")
    try:
        url = "file:///" + path.replace("\\", "/")
        r = subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-first-run", "--user-data-dir=" + prof,
                            "--allow-file-access-from-files", "--virtual-time-budget=%d" % budget_ms, "--dump-dom", url],
                           capture_output=True, timeout=600)
        return r.stdout.decode("utf-8", "replace")
    finally:
        shutil.rmtree(prof, ignore_errors=True)


def count(name, dom):
    """DOM дахь 'PASS ...' / 'FAIL ...' мөрүүдийг тоолж, FAIL-уудыг хэвлэнэ."""
    text = re.sub(r"<[^>]+>", "\n", dom)
    text = text.replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&").replace("&quot;", '"')
    lines = [l.strip() for l in text.splitlines()]
    failed = [l for l in lines if l.startswith("FAIL ")]
    # Тест өөрөө «ДҮН: N PASS, M FAIL» бичдэг бол түүнийг ашиглана (Code.gs-ийн selfTest-ийн мөрийг давхар тоолохгүй)
    m = re.search(r"(?:ДҮН|Дүн): (\d+) PASS, (\d+) FAIL", text)
    p, f = (int(m.group(1)), int(m.group(2))) if m else (sum(l.startswith("PASS ") for l in lines), len(failed))
    print(f"{name:12s} {p:3d} PASS, {f} FAIL")
    for l in failed:
        print("     ", l)
    if not p and not f:
        print("      (үр дүн олдсонгүй — хуудас ачаалагдсан уу?)")
    return p, f


def main():
    total_p = total_f = 0
    p, f = count("Code.gs", dump_dom(os.path.join(HERE, "gs", "harness.html"), 20000))
    total_p += p; total_f += f
    for name, (head_js, tail_js, budget) in WEB_TESTS.items():
        page = build_page(name, head_js, tail_js)
        try:
            p, f = count("index " + name, dump_dom(page, budget))
        finally:
            os.remove(page)
        total_p += p; total_f += f
    print(f"НИЙТ: {total_p} PASS, {total_f} FAIL")
    sys.exit(1 if total_f or not total_p else 0)


if __name__ == "__main__":
    main()
