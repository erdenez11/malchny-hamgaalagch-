# STATUS — Малчны хамгаалагч (2026-12-22)

Дэлгэрэнгүй тоо: `results_log.md` · өөрчлөлт бүр: `CHANGELOG_MN.md` · git: `git log --oneline`.

## Одоогийн байдал
| Зүйл | Байдал |
| --- | --- |
| Хавтасны бүтэц (12/22) | Цэгцэлсэн (CHANGELOG 16): root = үндсэн код + вэб; `tools/` = dataset бэлдэх, тоо/график гаргах 13 скрипт (`python tools/<нэр>.py`); `archive/` = det_eval, live_det, design_preview, хуучин хуудас, audit_* (зөвхөн локалд). Буцах цэг `v6-before-cleanup` |
| Dataset | 1958 зураг: адуу 201, үхэр/хонь/ямаа/тэмээ/нохой/ирвэс 200, чоно 183, баавгай 124, other 250 (= `final-v1`; 200 болгож тэнцвэржүүлэх туршилт аюултай recall-ийг 0.956 → 0.949 бууруулсан тул буцаасан — CHANGELOG 13) |
| Үнэлгээ | Group split (cos ≥ 0.97 = нэг бүлэг), StratifiedGroupKFold |
| Загвар | MobileNetV3-Small (frozen) → LR, C = 10, T = 0.45, 10 анги (other орно) |
| Орчин | `check_setup.py` 9/9 (камергүй); opencv 5.1.0 GUI ажиллана; fiftyone хөндөөгүй |
| Вэб / GitHub | `model/lr.json`, `model/backbone.onnx` локал шинэчлэгдсэн; `index.html` = дизайн D (зүүн цэстэй програм, localStorage бүртгэл, локал фонт), хуучин нь `index_old.html`; хөтөч дээр шалгасан, ажиллана (хэрэглэгч); Камер хуудас COCO-SSD детектортой — localhost-д камераар шалгасан (хэрэглэгч): хүн/утас/гар саарал, утсан дээрх чоно шүр + ДОХИО, бүтэн дэлгэц ажиллана; утсан дээр бүтэн дэлгэц шууд хаагддаг байсныг засав — утсанд CSS горим (CHANGELOG 9), iPhone-оор дахин шалгах; GitHub `erdenez11/malchny-hamgaalagch-` `main` руу push хийсэн (2026-12-10, commit — доор «GitHub» хэсэгт) |
| Нэвтрэлт + Sheets (1-р шат) | **Бодит Google дээр шалгасан (12/19):** `test_api.py` 27/27 PASS; admin login 2.4 с, user login 3.6 с, log 2.7 с; hash 1162 мс (selfTest-ийн «< 1000 мс» FAIL — хэрэглэхэд болно); CORS GitHub Pages-ээс ажиллана (`pong`). results_log (10). Буцах цэг `v1-before-auth` |
| Нэвтрэлт 2-р шат (вэб) | `index.html`: нэвтрэх дэлгэц (Admin / Хэрэглэгч, бүртгүүлэх), Admin — бүх бүртгэл + шүүлтүүр, Хэрэглэгчид (зөвшөөрөх/хаах), Тоолол (stats); User — Камер + өөрийн бүртгэл; log арын дараалалтай. Хуурамч сервертэй тест 34/34 PASS (CHANGELOG 3). **Localhost + бодит Google дээр 8/8 алхам OK (хэрэглэгч шалгасан, 12/20, CHANGELOG 5).** `SHEET_VIEW_URL` бөглөсөн (admin-д «Google Sheet нээх» харагдана). Push хийгээгүй. Буцах цэг `v2-before-login` |
| 3-р шат: камерын карт (вэб + Code.gs) | Самбарт камер бүрийн карт, `stats` 15 сек тутам; 2 мин-д ДОХИО → улаан карт + admin banner + дуу; 5 мин+ мэдээгүй → саарал «Холбоогүй»; Logs-д I = «Илэрсэн цаг». Mock: Code.gs 59/59, вэб 34/34 + 26/26 PASS (CHANGELOG 6). **Бодит Google дээр шалгасан (12/21, CHANGELOG 7):** `test_api.py` 32/32 PASS (age 18 с, alarm_age 24 с); localhost: камерын карт, ДОХИО banner + дуу, «Ойлголоо», «Холбоогүй», «Илэрсэн цаг» — бүгд OK (хэрэглэгч шалгасан). Heartbeat нэмээгүй (дараа магадгүй). Push хийгээгүй. Буцах цэг `v3-before-cameras` |
| 4-р шат: дизайн «Тал нутаг» | Статик жишээ `design_preview/C_steppe.html` (Нэвтрэх, Самбар, Камер, Бүртгэл) — 1440 / 390 px-ээр шалгасан (CHANGELOG 8). Үнэлгээ 7/10 (зураг хүүхэд шиг) → нэвтрэх дэлгэцийн 3 хувилбар: `C_A_photo.html` (Unsplash зураг), `C_B_line.html` (нимгэн контур), `C_R_anim.html` (кодоор ландшафт); CPU 13–26% нэг цөм (CHANGELOG 9). **Сонгосон: C_A_photo** — 2560/1280 px зураг, доод градиент overlay, Ken Burns 1.0→1.08 (CHANGELOG 10). Лого: **3 — бамбай + өлзий** сонгосон, C_A_photo-д тавьсан (карт, цэс, favicon `img/logo_olzii.svg`, CHANGELOG 11). `index.html`-д хүрээгүй. Буцах цэг `v4-before-design` |
| 5-р шат: Заавар | «Заавар» хуудас (user, admin), анх нэвтрэхэд 3 алхмын танилцуулга (хэрэглэгч бүрт 1 удаа), Камерын «?»; mock 133/133 PASS (CHANGELOG 13). Push хийгээгүй. Буцах цэг `v5-before-guide` |
| 4б шат: дизайн → index.html | «Тал нутаг» (C_A_photo + лого 3) `index.html`-д шилжсэн; JS байтаар ижил; mock тест `tests/run_tests.py` 119/119 PASS (CHANGELOG 12). **Хэрэглэгч хийх:** localhost + бодит Google дээр шалгах. Push хийгээгүй. Буцах цэг `v4b-before-port` |
| Детектор (туршилт) | `live_det.py`: FasterRCNN MobileNetV3-320 (COCO) → хүрээ бүр CNN → LR. Ижил test 390: ойр — чоно 34/36 (ROI-тэй ижил), FA 0.020 → 0.029; хол 35% (симуляц) — чоно 12 → 31/36, аюултай recall 0.47 → 0.82; хол 20% — чоно 3 → 12/36. Детектор ≈ 185–215 мс/кадр (CPU); синтетик бичлэг дээр 9.8 FPS (FasterRCNN, DET_EVERY = 3, дэлгэцэнд зурах хугацаагүй). Камер (хэрэглэгч): ≈ 10 FPS, хүнийг хүрээлээгүй, 30 см-т чоно/ирвэс зөв, 1 м+ зайнаас танигдаагүй. Python туршилт ЗОГСООСОН |

## GitHub
| Зүйл | Утга |
| --- | --- |
| Repo | `erdenez11/malchny-hamgaalagch-`, салаа `main` (`animal_guard/`-ийн `origin`) |
| Push хийсэн commit | Анх `b41f5ca` (43 файл); дараа нь `38799e3`; 2026-12-22 — `b6b4a7a` (нэвтрэлт, камерын карт, «Тал нутаг», Заавар; xlsx/pptx git-ээс гарсан, 133/133 PASS) |
| Вэб | https://erdenez11.github.io/malchny-hamgaalagch-/ — Pages `main` салаанаас ("pages build and deployment") |

## Эцсийн тоо — 5-fold group CV × 3 seed дундаж (ГОЛ ТОО, тайланд үүнийг)
| Үзүүлэлт | Утга |
| --- | --- |
| Accuracy (10 анги) | **89.2%** |
| Аюултай recall (T = 0.45) | **95.6%** |
| Чонын recall | **93.1%** |
| False alarm (аюулгүй бүх зураг) | **0.9%** |
| Нохойд худал дохио | 200-аас 3.0 |

Нэг test (390 зураг) — нэмэлт: acc 89.5%, бүсийн acc 98.5%, аюултай recall 99.0%, чонын recall 94% (34/36), FA 1.7%.
Test-д чоно 36–37 л байдаг тул нэг test-ийн тоо ±5 пункт хэлбэлздэг — CV дундажийг ашигла.

**Танихгүй амьтан (unknown_test, сургалтад ороогүй 36 зураг, live.py-ийн дүрэм):**
| Бүлэг | Зураг | Татгалзсан | Худал дохио |
| --- | --- | --- | --- |
| Бодит орчин (шувуу, хэрэм, буга) | 11 | 73% | 18% |
| Хэцүү (ирвэс, гепард, бар, панда, каракал…) | 20 | 55% | 50% |
| Хялбар (заан, анааш, имж, эрвээхэй) | 5 | 80% | 20% |
| **Нийт** | **36** | **64%** | **36%** |

## Өнөөдөр хийсэн (2026-12-09)
1. `git init` + `.gitignore`; `check_setup.py` (opencv цонх, other/unknown_test шалгалт).
2. `audit.py` + `audit_html.py` — буруу шошготой зургийг жагсааж, checkbox-той HTML-ээр хүн шалгана (устгахгүй).
3. Чоно −17 буруу/давхардсан → `dataset_extra/rejected_wolf/`.
4. Баавгайн 76 md5-хуулбар илэрсэн → `dataset_extra/duplicate_bear/`; `import_dataset.py`-д md5 шалгалт (4 мөр).
5. `train.py`-д group split — хуулбараар "хөөрөгдсөн" тоог арилгав (аюултай recall ≈ −1.6 пункт, шударга).
6. `fetch_other.py` — Open Images-аас other 190; `add_to_other.py` — муур 30, тахиа 30.
7. `unknown_test/` 46 → 36 (муур, тахиа сургалтад орсон тул `unknown_test_removed/`); `unknown_eval.py`.
8. `learning_curve.py`, `make_figures.py` — PPT-ийн графикууд.
9. Нохой→чоно шалгалт: шинэ загвар тодорхой нэмэгдүүлээгүй (CV, results_log (6)).

## presentation/ доторх графикууд (1920×1080, цагаан, Монгол гарчиг)
| Файл | Агуулга | Дахин үүсгэх |
| --- | --- | --- |
| `confusion_matrix_mn.png` | Будлиантай матриц, 10 анги, test 390 | `python tools/make_figures.py` |
| `dataset_before_after.png` | Анги бүрийн зураг 1801 → 1958 | `python tools/make_figures.py` |
| `compare_test.png` | Цэвэрлэгээ өмнө ↔ дараа, нэг test | `python tools/make_figures.py` |
| `compare_cv.png` | Энгийн ↔ group 5-fold (найдвартай) | `python tools/make_figures.py` |
| `learning_curve.png` | Train 25/50/75/100%, 3 seed | `python tools/learning_curve.py` |
| `unknown_test_before.png` | Танихгүй амьтан, other 190 загвар (46 зураг) | `python tools/unknown_eval.py before` |
| `unknown_test_after.png` | Танихгүй амьтан өмнө ↔ дараа (ижил 36 зураг) | `python tools/unknown_eval.py after` |
| `detector_far.png` | Ойр / хол 35% / хол 20% (симуляц): шар хүрээ ↔ FasterRCNN, чонын ба аюултай recall | `python archive/det_eval.py` → `python archive/det_eval.py plot` |
| `Malchny_hamgaalagch.pptx` (+ `qr_web.png`) | Танилцуулга, 20 слайд, 16:9, тэмдэглэлтэй | `python tools/make_pptx.py` |

`compare_test.png`, `compare_cv.png` нь other ангигүй үеийн (9 анги) цэвэрлэгээний харьцуулалт.

## Маргаашийн ажил
- ⚠ Admin нууц үгийг бусдад холбоос өгөхөөс өмнө солих (ADMIN_PASSWORD → setupAdmin) — `apps_script/GOOGLE_SETUP_MN.md`.
- **Нэвтрэлт 1-р шат (хэрэглэгч):** GOOGLE_SETUP_MN.md А–Д алхмууд → `selfTest`-ийн hash мс, `test_api.py`-ийн гаралт,
  CORS (Д) үр дүнг Claude-д өгөх. CORS ажиллавал 2-р шат (вэбийн нэвтрэх дэлгэц).
0. ~~Детектор туршилт (12/10, Python)~~ — хийгдсэн, камераар шалгасан, зогсоосон (results_log (7), (8)).
   **Вэб Камер хуудас (12/10):** COCO-SSD (TF.js) детектор, бүтэн дэлгэц, детектор асаах/унтраах — код хийгдсэн,
   зураг дээр шалгасан (CHANGELOG 7); localhost-д камер, бүтэн дэлгэцээр шалгаж push хийсэн (CHANGELOG 8). Утасны бүтэн дэлгэцийг засаж push хийсэн (CHANGELOG 9). Үлдсэн: iPhone-оор (Pages) дахин шалгах.
1. **Вэб дизайн:** `index.html`-ийн тоог шинэчлэх (89.3% → 89.2%, 90.7% → 95.6%, чонын recall 93.1% нэмэх);
   `model/lr.json` 10 анги (other) зөв ачаалагдаж байгааг хөтөч дээр шалгах.
2. ~~GitHub push~~ — хийгдсэн (2026-12-10). GitHub Pages ачаалагдаж байгааг шалгах.
3. ~~**PPT**~~ — хийгдсэн (12/10): `presentation/Malchny_hamgaalagch.pptx`, 20 слайд (CHANGELOG 12), илтгэгчийн тэмдэглэлтэй
   (`python tools/make_pptx.py`, CHANGELOG 10). **Үлдсэн (хэрэглэгч):** [Сургууль], [Нэр, код], [Багш], [Огноо],
   2-р слайдын [Тоо — эх сурвалж]; 4-р слайдын эх сурвалжийг шалгах (7-р жишээ = test зураг, 16-р = вэбийн дэлгэцийн зураг — CHANGELOG 11).
4. Сонголттой: `TAILBAR_MN.md` (x, z = W·x + b, softmax p томьёо), README шинэчлэх; камераар `live.py` демо турших.
