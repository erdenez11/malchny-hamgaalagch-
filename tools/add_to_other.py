"""
add_to_other.py — downloads/-аас 9 ангид ОРООГҮЙ амьтны зургийг "Тодорхойгүй" (other) ангид нэмнэ.

Яагаад: other анги зөвхөн хүн, эд зүйлтэй байхад муур, тахиаг загвар нохой/чоно/хонь гэж андуурч,
худал дохио өгч байсан (results_log.md, 2026-12-09 (4)).

Дүрэм:
  * SOURCES-ийн хавтас бүрээс заасан тоогоор санамсаргүй (SEED) сонгоно.
  * unknown_test/ ба unknown_test_removed/-д байгаа зурагтай md5 ижил бол АЛГАСНА (шалгалт сургалтад орохгүй).
  * dataset/other/-д ижил md5 байвал алгасна. Жижиг (< MIN_SIDE) зургийг алгасна.
  * MAX_SIDE хүртэл жижигрүүлж хадгална; sources.csv-д бичнэ (md5 = ЭХ файлын md5).
Эх файл downloads/-д хэвээр үлдэнэ (хуулна).
Ажиллуулах: python tools/add_to_other.py
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # animal_guard/
sys.path.insert(0, ROOT); os.chdir(ROOT)   # common.py-г олж, dataset/ зэрэг замыг root-оос уншина
import csv
import hashlib
import os
import random
import cv2
from common import DATASET_DIR, OTHER, UNKNOWN_TEST_DIR, list_images, read_image

SOURCES = [   # (хавтас, шошго, тоо)
    ("downloads/archive/raw-img/gatto", "cat", 15),
    ("downloads/archive1/animal_data/Cat", "cat", 15),
    ("downloads/archive/raw-img/gallina", "chicken", 30),
]
EXCLUDE_DIRS = [UNKNOWN_TEST_DIR, "unknown_test_removed"]
MIN_SIDE = 100
MAX_SIDE = 640
SEED = 42
SOURCES_CSV = "sources.csv"


def md5_file(path):
    with open(path, "rb") as fh:
        return hashlib.md5(fh.read()).hexdigest()


def excluded_md5():
    """unknown_test (+ хасагдсан) ба dataset/other-ийн md5 — эдгээртэй ижлийг сонгохгүй."""
    out = set()
    for d in EXCLUDE_DIRS + [os.path.join(DATASET_DIR, OTHER)]:
        out |= {md5_file(p) for p in list_images(d)}
    return out


def add_from(folder, tag, n, rng, skip, writer, out_dir):
    files = list_images(folder)
    rng.shuffle(files)
    saved = excl = small = 0
    src = folder.replace("\\", "/").split("/")[-1]
    for p in files:
        if saved >= n:
            break
        h = md5_file(p)
        if h in skip:
            excl += 1
            continue
        img = read_image(p)
        if img is None or min(img.shape[:2]) < MIN_SIDE:
            small += 1
            continue
        s = MAX_SIDE / max(img.shape[:2])
        if s < 1:
            img = cv2.resize(img, (int(img.shape[1] * s), int(img.shape[0] * s)), interpolation=cv2.INTER_AREA)
        name = f"{tag}_{src}_{os.path.splitext(os.path.basename(p))[0]}.jpg"
        cv2.imencode(".jpg", img)[1].tofile(os.path.join(out_dir, name))
        skip.add(h)
        writer.writerow([f"{OTHER}/{name}", OTHER, f"{src}:{tag}", p, h])
        saved += 1
    print(f"  {folder:<40} {tag:<8} +{saved}  (unknown_test/давхардсан тул алгассан {excl}, жижиг {small})")
    return saved


def main():
    out_dir = os.path.join(DATASET_DIR, OTHER)
    skip = excluded_md5()
    rng = random.Random(SEED)
    print(f"Хасах md5: {len(skip)} (unknown_test + other)")
    with open(SOURCES_CSV, "a", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        total = sum(add_from(f, t, n, rng, skip, writer, out_dir) for f, t, n in SOURCES)
    print(f"Нийт +{total}. {out_dir}: {len(list_images(out_dir))} зураг")


if __name__ == "__main__":
    main()
