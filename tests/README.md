# tests/ — Mock тест (Google-гүй, камергүй)

Бодит Google Apps Script, камергүйгээр `apps_script/Code.gs` ба `index.html`-ийг шалгана. Headless Microsoft Edge ашиглана.

## Ажиллуулах
`animal_guard/` хавтсанд (PyCharm Terminal):
```
"D:\Documents\3р курс\EIS and AI\.venv\Scripts\python.exe" tests\run_tests.py
```
~20 секунд. Хүлээгдэх дүн (2026-12-21):
```
Code.gs       59 PASS, 0 FAIL
index main    33 PASS, 0 FAIL
index stale    1 PASS, 0 FAIL
index t3      26 PASS, 0 FAIL
index guide   14 PASS, 0 FAIL
НИЙТ: 133 PASS, 0 FAIL
```
FAIL гарвал мөр бүрийн доор шалтгааныг (`→ ...`) хэвлэнэ. Код 1-ээр дуусна.

## Юу шалгадаг вэ
| Файл | Тест | Агуулга |
| --- | --- | --- |
| `gs/harness.html` | Code.gs, 59 | SpreadsheetApp, Cache, Properties, Utilities (SHA-256, цаг UTC+8)-ийг хуурамчаар хийж `Code.gs`-ийг шууд ажиллуулна: бүртгэл, нэвтрэлт, эрх, log, stats, age / alarm_age, «Илэрсэн цаг» |
| `web/tests_main.js` | index main, 33 | Нэвтрэх дэлгэц, Admin / User эрх, бүртгүүлэх, хэрэглэгч зөвшөөрөх/хаах, бүртгэлийн шүүлтүүр, log дараалал (сүлжээгүй үед), XSS |
| `web/stale_head.js` + `stale_tail.js` | index stale, 1 | 7 цагийн өмнөх токен → нэвтрэх дэлгэц, сервер дуудахгүй (34-р тест) |
| `web/tests3.js` | index t3, 26 | Камерын карт (хэвийн / ДОХИО / Холбоогүй), 15 сек тутмын stats, admin banner + дуу, «Ойлголоо», «Илэрсэн цаг» |
| `web/tests_guide.js` | index guide, 14 | 5-р шат: Заавар цэс (user, admin), анх нэвтрэхэд 3 алхмын танилцуулга хэрэглэгч бүрт нэг удаа, «Дахин харах», Escape, Камерын «?» товч |
| `web/mock.js` | — | Хуурамч Apps Script сервер: `fetch(API_URL)`-ийг сольж хариулна |
| `web/shot_admin.js` | — | (тест биш) admin-аар нэвтэрч 3 камертай самбар харуулна — дэлгэцийн зураг авахад |

`run_tests.py` нь `index.html`-ийн хажууд `_test_*.html` түр хуудас үүсгээд (зам зөв байхын тулд), Edge-ээр `--dump-dom`
хийж PASS / FAIL тоолоод, хуудсаа устгана. `_test_*.html` нь `.gitignore`-д байгаа.

## Анхаарах
- Тестүүд `index.html`-ийн **id, class** (`login`, `loginForm`, `lPass`, `data-lrole`, `camcard`, `adminAlarm` г.м)-д тулгуурладаг —
  дизайн өөрчлөхөд эдгээрийг хэвээр үлдээ.
- Code.gs-ийн тест нь бодит Google-ийн оронд биш. Бодит шалгалт: `apps_script/test_api.py` (GOOGLE_SETUP_MN.md).
- Эх үүсвэр: 3-р шатны (2026-12-20) Claude сессийн түр хавтаснаас хуулсан; `harness.html`-д зөвхөн `code.js` → `../../apps_script/Code.gs` зам өөрчилсөн.
