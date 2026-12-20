"""
Apps Script API-г бүхэлд нь шалгана (1–3-р шат). Зөвхөн Python-ий стандарт сан.

Ажиллуулах (PyCharm Terminal):
  "D:\\Documents\\3р курс\\EIS and AI\\.venv\\Scripts\\python.exe" apps_script\\test_api.py https://script.google.com/macros/s/XXXX/exec

Admin нууц үгийг getpass-аар асууна (дэлгэцэнд харагдахгүй, хаана ч хадгалахгүй).
Sheet-д "test_XXXX" хэрэглэгч, "TEST" камертай мөрүүд үлдэнэ — шалгасны дараа гараар устгаж болно.
Анхаар: admin-ий буруу нууц үгийн 1 оролдлого хийнэ (MAX_FAILS = 5-аас 1).
"""
import getpass
import json
import random
import sys
import time
import urllib.request

CAMERA = "TEST"
TIMEOUT = 60  # сек

passed, failed = 0, 0


def call(url, **body):
    """POST text/plain JSON → хариуны dict. Хугацааг (мс) нэмж буцаана."""
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "text/plain;charset=utf-8"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:  # 302 → googleusercontent (GET) автоматаар
        res = json.loads(r.read().decode("utf-8"))
    res["_ms"] = round(1000 * (time.time() - t0))
    return res


def check(name, cond, res=None):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS  {name}")
    else:
        failed += 1
        print(f"FAIL  {name}   → {res}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # Windows консолд кирилл хэвлэх
    if len(sys.argv) < 2 or not sys.argv[1].endswith("/exec"):
        print("Хэрэглээ: python apps_script/test_api.py https://script.google.com/macros/s/XXXX/exec")
        return
    url = sys.argv[1]
    admin_pw = getpass.getpass("Admin нууц үг: ")
    name = f"test_{random.randint(1000, 9999)}"
    pw = f"pw_{random.randint(100000, 999999)}"
    print(f"Тестийн хэрэглэгч: {name}\n")

    r = call(url, action="ping")
    check("ping", r.get("ok"), r)

    # --- Бүртгүүлэх ---
    r = call(url, action="register", username=name, password=pw)
    check("register → pending", r.get("ok") and r.get("status") == "pending", r)
    r = call(url, action="register", username=name, password=pw)
    check("ижил нэрээр дахин бүртгүүлэх → татгалзана", not r.get("ok"), r)
    r = call(url, action="register", username="admin", password=pw)
    check("'admin' нэр → татгалзана", not r.get("ok"), r)
    r = call(url, action="register", username="=1+1", password=pw)
    check("'=1+1' нэр → татгалзана", not r.get("ok"), r)
    r = call(url, action="login", role="user", username=name, password=pw)
    check("pending үед нэвтрэх → татгалзана", not r.get("ok"), r)

    # --- Admin ---
    r = call(url, action="login", role="admin", password=admin_pw + "_буруу")
    check("admin буруу нууц үг → татгалзана", not r.get("ok"), r)
    r = call(url, action="login", role="admin", password=admin_pw)
    check(f"admin нэвтрэх ({r['_ms']} мс)", r.get("ok") and r.get("role") == "admin", r)
    if not r.get("ok"):
        print("\nAdmin нэвтэрч чадсангүй — үлдсэн тестийг зогсоолоо.")
        return
    adm = r["token"]
    r = call(url, action="users", token=adm)
    me = [u for u in r.get("users", []) if u["username"] == name]
    check("users: шинэ хэрэглэгч pending, salt/hash буцаахгүй",
          me and me[0]["status"] == "pending" and "hash" not in me[0] and "salt" not in me[0], r)
    r = call(url, action="approve", token=adm, username=name)
    check("approve", r.get("ok") and r.get("status") == "approved", r)

    # --- Хэрэглэгч ---
    r = call(url, action="login", role="user", username=name.upper(), password=pw)
    check(f"user нэвтрэх, том үсгээр ч ({r['_ms']} мс)", r.get("ok") and r.get("role") == "user", r)
    tok = r.get("token", "")
    r = call(url, action="login", role="user", username=name, password=pw + "x")
    check("user буруу нууц үг → татгалзана", not r.get("ok"), r)
    at = time.strftime("%Y-%m-%d %H:%M:%S")   # 3-р шат: "Илэрсэн цаг" (хөтөч шиг локал цаг)
    r = call(url, action="log", token=tok, camera=CAMERA, cls="wolf", prob=0.91, pd=0.95, alarm=True, at=at)
    check(f"log: чоно ({r['_ms']} мс)", r.get("ok"), r)
    r = call(url, action="log", token=tok, camera=CAMERA, cls="sheep", prob=0.80, pd=0.03, alarm=False, at=at)
    check("log: хонь", r.get("ok"), r)
    r = call(url, action="log", token=tok, camera=CAMERA, cls="sheep", prob=0.80, pd=0.03, alarm=False, at="=1+1")
    check("log: буруу хэлбэрийн Илэрсэн цаг → мөр бичигдэнэ (цаг хоосон)", r.get("ok"), r)
    r = call(url, action="log", token=tok, camera=CAMERA, cls="lion", prob=0.5, pd=0.5, alarm=False)
    check("log: үл мэдэх анги → татгалзана", not r.get("ok"), r)
    r = call(url, action="log", token=tok, camera=CAMERA, cls="wolf", prob=91, pd=0.95, alarm=True)
    check("log: магадлал 0–1-ээс гадуур → татгалзана", not r.get("ok"), r)
    r = call(url, action="log", token="буруу_токен", camera=CAMERA, cls="wolf", prob=0.9, pd=0.9, alarm=True)
    check("log: буруу токен → татгалзана", not r.get("ok"), r)

    r = call(url, action="list", token=tok, user="")   # user шүүлтүүр өгөөгүй ч зөвхөн өөрийнх
    rows = r.get("rows", [])
    check("list (user): зөвхөн өөрийн мөр, ≥ 2",
          r.get("ok") and len(rows) >= 2 and all(x["user"] == name for x in rows), r)
    check("list: хамгийн сүүлийнх нь хонь, P(аюул) = 3.0%",
          rows and rows[0]["cls"] == "Хонь" and rows[0]["pd"] == 3.0, rows[:1])
    check("list: Илэрсэн цаг буцна (буруу → хоосон, зөв → илгээснээрээ)",
          len(rows) >= 3 and rows[0].get("detected") == "" and rows[1].get("detected") == at, rows[:3])
    r = call(url, action="stats", token=tok)
    check("stats (user) → татгалзана", not r.get("ok"), r)
    r = call(url, action="approve", token=tok, username=name)
    check("approve (user) → татгалзана", not r.get("ok"), r)

    # --- Admin харах ---
    r = call(url, action="list", token=adm, user=name, camera=CAMERA)
    check("list (admin, хэрэглэгч+камер шүүлтүүр) ≥ 2", r.get("ok") and len(r.get("rows", [])) >= 2, r)
    r = call(url, action="stats", token=adm)
    cam = [c for c in r.get("cameras", []) if c["camera"] == CAMERA]
    check("stats: TEST камерын сүүлийн төлөв = Хонь", r.get("ok") and cam and cam[0]["cls"] == "Хонь", r)
    c = cam[0] if cam else {}
    age, a_age = c.get("age"), c.get("alarm_age")
    check(f"stats: age = {age} сек (0–120; их гарвал Apps Script-ийн цагийн бүс буруу)",
          isinstance(age, int) and 0 <= age <= 120, c)
    check(f"stats: сүүлийн дохио = Чоно, alarm_age = {a_age} сек (0–120), илэрсэн = {at}",
          c.get("alarm_cls") == "Чоно" and isinstance(a_age, int) and 0 <= a_age <= 120
          and c.get("alarm_detected") == at, c)
    check("stats: now (серверийн цаг) буцна", isinstance(r.get("now"), str) and len(r.get("now", "")) == 19, r.get("now"))

    # --- Хаах ---
    r = call(url, action="block", token=adm, username=name)
    check("block", r.get("ok") and r.get("status") == "blocked", r)
    r = call(url, action="log", token=tok, camera=CAMERA, cls="wolf", prob=0.9, pd=0.9, alarm=True)
    check("хаагдсаны дараа хуучин токеноор log → татгалзана", not r.get("ok"), r)
    r = call(url, action="login", role="user", username=name, password=pw)
    check("хаагдсаны дараа нэвтрэх → татгалзана", not r.get("ok"), r)

    # --- Гарах ---
    call(url, action="logout", token=adm)
    r = call(url, action="stats", token=adm)
    check("logout-ын дараа admin токен → татгалзана", not r.get("ok"), r)

    print(f"\nДүн: {passed} PASS, {failed} FAIL")
    print(f"Sheet-д '{name}' хэрэглэгч, '{CAMERA}' камерын мөрүүд үлдсэн — хүсвэл гараар устгана.")


if __name__ == "__main__":
    main()
