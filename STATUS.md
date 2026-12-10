# STATUS — Малчны хамгаалагч (2026-12-10)

Дэлгэрэнгүй тоо: `results_log.md` · өөрчлөлт бүр: `CHANGELOG_MN.md` · git: `git log --oneline`.

## Одоогийн байдал
| Зүйл | Байдал |
| --- | --- |
| Dataset | 1958 зураг: адуу 201, үхэр/хонь/ямаа/тэмээ/нохой/ирвэс 200, чоно 183, баавгай 124, other 250 |
| Үнэлгээ | Group split (cos ≥ 0.97 = нэг бүлэг), StratifiedGroupKFold |
| Загвар | MobileNetV3-Small (frozen) → LR, C = 10, T = 0.45, 10 анги (other орно) |
| Орчин | `check_setup.py` 9/9 (камергүй); opencv 5.1.0 GUI ажиллана; fiftyone хөндөөгүй |
| Вэб / GitHub | `model/lr.json`, `model/backbone.onnx` локал шинэчлэгдсэн; `index.html` = дизайн D (зүүн цэстэй програм, localStorage бүртгэл, локал фонт), хуучин нь `index_old.html`; хөтөч дээр шалгасан, ажиллана (хэрэглэгч); GitHub `erdenez11/malchny-hamgaalagch-` `main` руу push хийсэн (2026-12-10, commit — доор «GitHub» хэсэгт) |

## GitHub
| Зүйл | Утга |
| --- | --- |
| Repo | `erdenez11/malchny-hamgaalagch-`, салаа `main` (`animal_guard/`-ийн `origin`) |
| Push хийсэн commit | **`b41f5ca`** (b41f5cadb4d4e0e98fd0c2149a4c59fd625c3392), 2026-12-10, 43 файл |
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
| `confusion_matrix_mn.png` | Будлиантай матриц, 10 анги, test 390 | `python make_figures.py` |
| `dataset_before_after.png` | Анги бүрийн зураг 1801 → 1958 | `python make_figures.py` |
| `compare_test.png` | Цэвэрлэгээ өмнө ↔ дараа, нэг test | `python make_figures.py` |
| `compare_cv.png` | Энгийн ↔ group 5-fold (найдвартай) | `python make_figures.py` |
| `learning_curve.png` | Train 25/50/75/100%, 3 seed | `python learning_curve.py` |
| `unknown_test_before.png` | Танихгүй амьтан, other 190 загвар (46 зураг) | `python unknown_eval.py before` |
| `unknown_test_after.png` | Танихгүй амьтан өмнө ↔ дараа (ижил 36 зураг) | `python unknown_eval.py after` |

`compare_test.png`, `compare_cv.png` нь other ангигүй үеийн (9 анги) цэвэрлэгээний харьцуулалт.

## Маргаашийн ажил
0. **Детектор туршилт (12/10):** `live_det.py` — COCO детектор (SSDlite320 / FasterRCNN-320, torchvision) →
   хүрээ бүрийг CNN → LR; `det_eval.py`-аар ойр/хол (симуляц) зураг дээр ROI ↔ детектор, чонын recall, FPS.
   `live.py`, `index.html`-д хүрэхгүй.
1. **Вэб дизайн:** `index.html`-ийн тоог шинэчлэх (89.3% → 89.2%, 90.7% → 95.6%, чонын recall 93.1% нэмэх);
   `model/lr.json` 10 анги (other) зөв ачаалагдаж байгааг хөтөч дээр шалгах.
2. ~~GitHub push~~ — хийгдсэн (2026-12-10). GitHub Pages ачаалагдаж байгааг шалгах.
3. **PPT:** `presentation/`-ийн 7 графикаар слайд; гол мессеж — цэвэрлэгээ + group split = шударга тоо,
   чонын recall ≈ 93%, other анги худал дохиог бууруулсан.
4. Сонголттой: `TAILBAR_MN.md` (x, z = W·x + b, softmax p томьёо), README шинэчлэх; камераар `live.py` демо турших.
