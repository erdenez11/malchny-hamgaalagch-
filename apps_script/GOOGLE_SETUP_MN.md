# Google Sheets + Apps Script тохируулах (1–3-р шат)

Энэ бүх алхмыг **та өөрөө** Google дээр хийнэ. Нийт ≈ 20–30 минут.
Товчны нэрийг Google-ийн **англи** цэсээр бичлээ (Google таны хэлээр харагдвал утгаар нь ижил товчийг дарна).

> **Аюулгүй байдал — эхлээд унш**
> - Энэ Sheet-ийг **хэнтэй ч Share хийхгүй**, "Anyone with the link" **болгохгүй** (Users хуудсанд hash бий).
> - Таны Google данс бүх системийг ажиллуулна → дансандаа **2-Step Verification** асаа.
> - Admin нууц үгийг хаана ч (код, чат, файл) бичихгүй — зөвхөн Script Properties-д **түр** оруулна.

---

## А. Sheet үүсгэх

1. https://sheets.google.com → **Blank spreadsheet** (хоосон хүснэгт).
2. Зүүн дээд буланд "Untitled spreadsheet" дээр дараад нэр өг: `Malchny hamgaalagch – систем`.
3. Доод талд **Sheet1** таб дээр хулганы баруун товч → **Rename** → `Users`.
4. Доод зүүн буланд **+** (Add Sheet) 3 удаа дарж, шинэ табуудыг **Rename** хийж: `Logs`, `Cameras`, `Settings`.
   Нэр **яг** ийм байх ёстой (том, жижиг үсэг ч).
5. Таб бүрийн **1-р мөрөнд** толгойг нүд нүдээр бич (A1, B1, C1 …):

| Таб | A1 | B1 | C1 | D1 | E1 | F1 | G1 | H1 | I1 |
|---|---|---|---|---|---|---|---|---|---|
| **Users** | нэр | salt | hash | төлөв | үүссэн | сүүлд нэвтэрсэн | | | |
| **Logs** | огноо | цаг | хэрэглэгч | камер | анги | магадлал (%) | P(аюул) (%) | дохио | Илэрсэн цаг |
| **Cameras** | камер | хэрэглэгч | сүүлийн анги | P(аюул) (%) | дохио | сүүлд харсан | | | |
| **Settings** | түлхүүр | утга | | | | | | | |

(Logs-ийн I1 «Илэрсэн цаг» 3-р шатанд нэмэгдсэн — хуучин Sheet-д доорх «Code.gs шинэчлэх» хэсгийн 1-р алхмыг хий.)

6. **Settings** табын 2-р мөрөнд: A2 = `REGISTER_OPEN`, B2 = `TRUE`.
   (Хожим бүртгэлийг хаах бол B2-г `FALSE` болгоно — код өөрчлөх хэрэггүй.)

Зай, хаалт зэрэг нь яг хүснэгттэй ижил байх ёстой. Алдвал Б-8 алхмын `checkSheets` хаана алдсаныг хэлнэ.

---

## Б. Apps Script-д код оруулах

1. Sheet-ийн дээд цэс: **Extensions → Apps Script**. Шинэ таб нээгдэнэ.
   (Заавал Sheet **дотроос** нээнэ — тэгвэл скрипт энэ Sheet-тэй холбогдоно.)
2. Зүүн дээд буланд "Untitled project" дээр дараад нэр өг: `Malchny API` → **Rename**.
3. Зүүн талд `Code.gs` файл нээлттэй байна. Доторх бүх текстийг устга (Ctrl+A → Delete).
4. Компьютер дээрх `animal_guard\apps_script\Code.gs`-ийг PyCharm (эсвэл Notepad)-аар нээ → Ctrl+A → Ctrl+C →
   Apps Script-д Ctrl+V → **Save** (💾 дүрс, эсвэл Ctrl+S).
5. **Цагийн бүс:** зүүн талын ⚙ **Project Settings** → **Show "appsscript.json" manifest file in editor** нүдийг чагтал.
   Зүүн талын **< > Editor** руу буцаж, `appsscript.json` файлыг нээ. `"timeZone": "..."` мөрийг ингэж засаад Save:
   ```
   "timeZone": "Asia/Ulaanbaatar",
   ```
6. **Admin нууц үг (түр):** ⚙ **Project Settings** → доош гүйлгэж **Script Properties** → **Add script property**:
   - Property: `ADMIN_PASSWORD`
   - Value: таны түр нууц үг (6+ тэмдэгт)
   - **Save script properties**
7. **< > Editor** → `Code.gs` → дээд талын функцын сонголтоос (▶ Run товчны баруун талд) **`setupAdmin`** сонго → **▶ Run**.
   - Анх удаа **"Authorization required"** гарна → **Review permissions** → өөрийн дансаа сонго →
     "Google hasn't verified this app" гарвал **Advanced** → **Go to Malchny API (unsafe)** → **Allow**.
     (Энэ бол таны өөрийн скрипт тул "unsafe" гэдэг нь хэвийн.)
   - Доод талд **Execution log** нээгдэнэ: `OK: admin нууц үг тохирлоо, ADMIN_PASSWORD устгагдлаа` гарах ёстой.
   - Шалга: ⚙ **Project Settings → Script Properties**-д `ADMIN_PASSWORD` **алга**, харин `ADMIN_SALT`, `ADMIN_HASH`,
     `ADMIN_GEN` байх ёстой.
8. Функц сонголтоос **`checkSheets`** → **▶ Run**. Log-д `БҮГД OK` гарах ёстой. `АЛДАА` гарвал хэлсэн мөрийг засаад дахин Run.
9. Функц сонголтоос **`selfTest`** → **▶ Run**. Бүх мөр `PASS` байх ёстой.
   Сүүлийн мөр `нэг hash (1000 давталт) = ___ мс` — **энэ тоог надад хэлээрэй** (1000 мс-ээс бага байх ёстой).

---

## В. Web App болгож нийтлэх (Deploy)

1. Баруун дээд буланд цэнхэр **Deploy** → **New deployment**.
2. "Select type"-ийн хажуугийн ⚙ дүрс → **Web app**.
3. Бөглө:
   - Description: `v1`
   - Execute as: **Me (таны имэйл)**
   - Who has access: **Anyone**   ← "Only myself" биш!
4. **Deploy** → (зөвшөөрөл асуувал Б-7 шиг **Allow**).
5. **Web app URL**-ийг **Copy** хий. `https://script.google.com/macros/s/.../exec` гэж **/exec**-ээр төгсөх ёстой.
   (`/dev`-ээр төгссөн URL ашиглахгүй — "unauthorized" алдааны нэг шалтгаан.)
6. Шалгах: URL-ийг хөтчийн **Incognito** цонхонд нээ →
   `{"ok":true,"msg":"Малчны хамгаалагч API ажиллаж байна"}` гарах ёстой.

---

## Г. Тест ажиллуулах

1. PyCharm → **Terminal** → `animal_guard` хавтаст байгаа эсэхийг шалга, дараа нь:
   ```
   "D:\Documents\3р курс\EIS and AI\.venv\Scripts\python.exe" apps_script\test_api.py https://script.google.com/macros/s/XXXX/exec
   ```
   (XXXX-ийн оронд өөрийн URL.)
2. `Admin нууц үг:` гэж асуухад нууц үгээ бичиж Enter (бичихэд дэлгэцэнд харагдахгүй — хэвийн).
3. Төгсгөлд `Дүн: __ PASS, __ FAIL` гарна. Гаралтыг бүхэлд нь надад хуулж өгөөрэй
   (нууц үг гаралтад хэвлэгдэхгүй). **Login-ий мс** тоог тэндээс харна.
4. Sheet-ийг нээж харах: Users-д `test_XXXX` (hash нь урт 64 тэмдэгт, нууц үг ил **байхгүй**),
   Logs-д `TEST` камерын 2 мөр, Cameras-д `TEST` = Хонь. Хүсвэл эдгээр тестийн мөрийг гараар устга
   (мөрийн дугаар дээр баруун товч → **Delete row**). 1-р (толгой) мөрийг устгахгүй!

## Д. Хөтчөөс CORS шалгах (2-р шатаас өмнө заавал)

1. Хөтчөөр https://erdenez11.github.io/malchny-hamgaalagch-/ нээ → **F12** → **Console** таб.
2. Доорхыг хуулж (URL-ээ солиод) Enter:
   ```js
   fetch("https://script.google.com/macros/s/XXXX/exec", {method: "POST",
     headers: {"Content-Type": "text/plain;charset=utf-8"}, body: JSON.stringify({action: "ping"})})
     .then(r => r.json()).then(console.log).catch(console.error)
   ```
   (Console "allow pasting" гэж асуувал `allow pasting` гэж бичээд Enter.)
3. `{ok: true, msg: "pong"}` гарвал CORS ажиллаж байна. Улаан **CORS** алдаа гарвал надад хуулж өгөөрэй.

---

## Code.gs шинэчлэх (3-р шат: «Илэрсэн цаг», самбарын камерын карт) — ≈ 5 минут

Хуучин мөрүүд эвдрэхгүй: тэдний I нүд хоосон үлдэнэ. **Шинэ deployment ҮҮСГЭХГҮЙ** — тэгвэл URL солигдож вэб ажиллахаа болино.

1. **Sheet → Logs** таб → **I1** нүдэнд яг `Илэрсэн цаг` гэж бич (том «И», дунд нь нэг зай). Өөр нүдэнд хүрэхгүй.
2. **Extensions → Apps Script** → `Code.gs` → доторх бүх текстийг устга (Ctrl+A → Delete) →
   компьютер дээрх `animal_guard\apps_script\Code.gs`-ийг нээж Ctrl+A → Ctrl+C → Apps Script-д Ctrl+V → **Save** (Ctrl+S).
3. Функц сонголтоос **`checkSheets`** → **▶ Run** → log-д `БҮГД OK`. (`АЛДАА: 'Logs' 1-р мөр` гарвал 1-р алхмын I1-ийг шалга.)
4. Функц сонголтоос **`selfTest`** → **▶ Run** → шинэ мөр `ageSec(одоо) = 0 сек ... PASS` байх ёстой
   (FAIL бол appsscript.json-ийн `"timeZone"` нь `Asia/Ulaanbaatar` биш байна — Б-5).
5. **Deploy → Manage deployments** (New deployment **биш**!) → зүүн талд байгаа одоогийн deployment-ийг сонго →
   баруун дээд талын ✏ (**Edit**) → **Version** унждаг цэснээс **New version** → Description: `v3` → **Deploy**.
6. Гарч ирсэн **Web app URL** нь өмнөхтэйгээ **яг ижил** (`.../exec`) байх ёстой — ижил бол вэбийн `API_URL`-ийг өөрчлөх хэрэггүй.
   Өөр URL гарсан бол та New deployment хийсэн байна → тэр шинэ deployment-ийг **Archive** хийгээд 5-р алхмыг дахин.
7. Шалгах: Г хэсгийн `test_api.py`-г дахин ажиллуул → бүгд PASS (3-р шатны 5 шинэ шалгалттай).

Ерөнхий дүрэм: `Code.gs`-ийг өөрчлөх бүрт 2 ба 5-р алхмыг заавал хийнэ. 5-ыг хийхгүй бол хуучин код ажилласаар байна.

## ⚠ Admin нууц үг солих (бусдад холбоос өгөхөөс ӨМНӨ заавал)

Түр хялбар нууц үгээ хүчтэй нууц үгээр солих арга (нууц үгээ мартсан үед ч яг ийм):
1. Apps Script → ⚙ **Project Settings** → **Script Properties** → **Add script property** →
   `ADMIN_PASSWORD` = шинэ хүчтэй нууц үг (12+ тэмдэгт, үсэг + тоо + тэмдэг) → **Save script properties**.
2. **< > Editor** → функц **`setupAdmin`** → **▶ Run** → log: `OK: ... ADMIN_PASSWORD устгагдлаа`.
3. **Project Settings**-д `ADMIN_PASSWORD` алга болсныг шалга.
4. Үр дүн: хуучин нууц үг ажиллахаа больж, өмнө нэвтэрсэн бүх admin токен хүчингүй болно (дахин нэвтэрнэ).
   Deploy дахин хийх шаардлагагүй.

## Түгээмэл асуудал

| Асуудал | Шалтгаан / шийдэл |
|---|---|
| "unauthorized" / "You do not have permission" | Who has access ≠ **Anyone**; `/dev` URL; хөтчид хэд хэдэн Google данс нэвтэрсэн → Incognito-оор шалга |
| Код өөрчилсөн ч өөрчлөлт гарахгүй | **Manage deployments → Edit → New version** хийгээгүй |
| Deploy хийсний дараа вэб «Сервертэй холбогдож чадсангүй» | New deployment хийснээс URL солигдсон → «Code.gs шинэчлэх» 6-р алхам |
| Самбарт бүх камер «Холбоогүй», хугацаа хэдэн цаг зөрүүтэй | Apps Script-ийн цагийн бүс буруу (Б-5); `selfTest`-ийн `ageSec` мөрийг хар |
| `'Users' хуудас алга` | Табын нэр буруу (зай, том үсэг) |
| `Admin тохируулаагүй` | Б-7 (`setupAdmin`) хийгээгүй |
| `Олон удаа буруу оруулсан` | 5 удаа буруу → 10 минут хүлээ |
| Шинэ хэрэглэгч нэвтэрч чадахгүй | Admin зөвшөөрөөгүй (Users-ийн "төлөв" = pending) — тест эсвэл 2-р шатны самбараас approve |

## Аюулгүй байдлын хязгаар (курсын түвшин — шударгаар)

- SHA-256 × 1000 давталт + salt нь сурах түвшний арга. Мэргэжлийн системд bcrypt/Argon2 хэрэглэдэг (Apps Script-д байхгүй).
- API-ийн URL-ийг мэдсэн хэн ч бүртгүүлж чадна — admin зөвшөөрөхгүй бол нэвтэрч чадахгүй.
- Зөвшөөрөгдсөн хэрэглэгч хуурамч илрүүлэлт илгээж чадна (сервер камерыг шалгаж чадахгүй).
- Хэн нэгэн таны нэрээр 5 удаа буруу оруулбал 10 минут түгжигдэнэ.
- Имэйл баталгаажуулалт, нууц үг сэргээх байхгүй — admin Sheet-ээс гараар засна.
