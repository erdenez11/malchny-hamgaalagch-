# Өөрчлөлтийн бүртгэл (CHANGELOG)

Шинэ өөрчлөлт хамгийн дээр бичигдэнэ.

## 2026-12-09 — 2. check_setup.py нэмсэн
- **Юу:** `animal_guard/check_setup.py`. `malchny-hamgaalagch-engiin/`-ийн хувилбарыг үндэс болгож хуулсан,
  дээр нь 2 зүйл нэмсэн:
  1. **opencv цонх** — `cv2.imshow` ажиллах эсэх (fiftyone-оос болж headless opencv орж ирвэл барина).
  2. **Dataset** мөрөнд `other/` (Тодорхойгүй) болон `unknown_test/`-ийн зургийн тоо.
- Python-ы хувилбарын мессежийг засав (3.9 venv зөв гэж үзнэ).
- **Яагаад:** бүх зүйл бэлэн эсэхийг нэг командаар шалгах (CLAUDE.md, зорилт 1).
- **Үр дүн:** `python check_setup.py --no-camera` → **9/9 бэлэн** (камерыг тусад нь шалгах хэрэгтэй).
  other = 0, unknown_test = 0 (хараахан бэлдээгүй).

## 2026-12-09 — 1. Git ба .gitignore
- **Юу:** `animal_guard/` хавтаст `git init` хийж, эхний commit хийсэн.
- **Яагаад:** дараагийн өөрчлөлт бүрийг буцааж болохуйц байлгахын тулд.
- `.gitignore`-д `dataset_extra/` нэмж, `features.npz`, `model.pkl`-ийн оронд `*.npz`, `*.pkl` болгосон
  (`camera_calib.npz` ч мөн орно). Зураг (`dataset/`, `downloads/`, `alerts/`) git-д орохгүй.
- **Тоо:** өөрчлөгдөөгүй (код, загвар хөндөгдөөгүй).
