"""
import_dataset.py — Kaggle-ээс татсан dataset-үүдээс dataset/<анги>/ руу зураг ялгаж хуулах.

Ажиллах зарчим:
  1. downloads/ доторх БҮХ хавтсыг (дэд хавтастай нь) шалгана.
  2. Хавтасны нэр SYNONYMS-ийн аль нэгтэй таарвал тэр ангийнх гэж үзнэ
     (жишээ: "cane" -> dog, "cavallo" -> horse, "SNOW LEOPARD" -> snow_leopard).
  3. Анги бүрээс хамгийн ихдээ MAX_PER_CLASS зургийг санамсаргүйгээр сонгоно.
     Олон dataset-ээс ирсэн бол тэнцүү хувааж авна (нэг эх сурвалжид хэт
     хамаарахаас сэргийлнэ).
  4. Давхардсан (ижил агуулгатай) болон хэт жижиг зургийг алгасна.
  5. dataset/<анги>/<эх сурвалж>_0001.jpg гэж хадгалж, sources.csv-д
     зураг бүрийн эх сурвалж, md5-ийг бичнэ (тайланд хэрэгтэй; дахин
     ажиллуулахад өмнө хуулсан зургийг давхар хуулахгүй).

Хэрэглээ:
  1) Dataset бүрийг downloads/<нэр>/ хавтсанд задлана, жишээ нь:
       downloads/animals10/raw-img/cane/...
       downloads/bigcats/train/SNOW LEOPARD/...
  2) python tools/import_dataset.py           -> зөвхөн юу олдсоныг харуулна (DRY_RUN)
  3) DRY_RUN = False болгоод дахин ажиллуулна -> хуулна
Kaggle CLI байвал:  python tools/import_dataset.py --download  (KAGGLE_DATASETS-ийг татна)
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # animal_guard/
sys.path.insert(0, ROOT); os.chdir(ROOT)   # common.py-г олж, dataset/ зэрэг замыг root-оос уншина
import csv
import hashlib
import os
import random
import subprocess
import sys
from collections import defaultdict
import cv2
from common import DATASET_DIR, CLASS_NAMES, IMG_EXT, MN_NAME, read_image

# ===================== ТОХИРГОО =====================
DOWNLOAD_DIR = "downloads"     # татсан dataset-үүдийн эх хавтас
MAX_PER_CLASS = 200            # анги бүрт хамгийн ихдээ хэдэн зураг
MIN_SIDE = 100                 # үүнээс жижиг (пиксел) зургийг алгасна
MAX_SIDE = 640                 # хадгалахдаа том талыг үүнээс хэтрүүлэхгүй
SEED = 42
DRY_RUN = False                # True = зөвхөн тоолж харуулна, хуулахгүй
SOURCES_CSV = "sources.csv"

# Хавтасны нэр -> манай анги. Нэрийг жижиг үсэг болгож, "_", "-", "+" -> зай.
SYNONYMS = {
    "horse": ["horse", "horses", "cavallo"],
    "cattle": ["cow", "cows", "cattle", "ox", "mucca"],
    "sheep": ["sheep", "pecora"],
    "goat": ["goat", "goats"],
    "camel": ["camel", "camels", "bactrian camel", "dromedary"],
    "dog": ["dog", "dogs", "cane"],
    "wolf": ["wolf", "wolves", "grey wolf", "gray wolf"],
    "bear": ["bear", "bears", "brown bear", "grizzly bear", "grizzly", "black bear"],
    "snow_leopard": ["snow leopard", "snow leopards"],
}

# --download-д ашиглах Kaggle slug (хуудсыг нээж шалгаад өөрчилж болно)
KAGGLE_DATASETS = {
    "animals10": "alessiocorrado99/animals10",
    "bigcats": "gpiosenka/cats-in-the-wild-image-classification",
    "animal15": "likhon148/animal-data",
    # "animal90": "<хэрэглэгч>/animal-image-dataset-90-different-animals",  # slug-ийг Kaggle-ээс шалгана
}
# ====================================================

_LOOKUP = {name: cls for cls, names in SYNONYMS.items() for name in names}


def normalize(folder_name):
    s = folder_name.lower()
    for ch in "_-+.":
        s = s.replace(ch, " ")
    return " ".join(s.split())


def download():
    """Kaggle CLI-ээр татна (pip install kaggle, ~/.kaggle/kaggle.json хэрэгтэй)."""
    for name, slug in KAGGLE_DATASETS.items():
        out = os.path.join(DOWNLOAD_DIR, name)
        if os.path.isdir(out) and os.listdir(out):
            print(f"  {name}: аль хэдийн байна, алгаслаа")
            continue
        print(f"  {name}: {slug} татаж байна ...")
        subprocess.run(["kaggle", "datasets", "download", "-d", slug,
                        "-p", out, "--unzip"], check=False)


def find_sources():
    """{анги: {эх_сурвалж: [зургийн зам, ...]}} буцаана."""
    found = defaultdict(lambda: defaultdict(list))
    if not os.path.isdir(DOWNLOAD_DIR):
        raise SystemExit(f"'{DOWNLOAD_DIR}/' хавтас алга. Dataset-ээ тэнд задална уу.")
    for root, dirs, files in os.walk(DOWNLOAD_DIR):
        cls = _LOOKUP.get(normalize(os.path.basename(root)))
        if cls is None:
            continue
        rel = os.path.relpath(root, DOWNLOAD_DIR)
        source = rel.split(os.sep)[0]                 # downloads/<энэ>/...
        for sub_root, _, sub_files in os.walk(root):  # дэд хавтсыг ч оруулна
            for f in sub_files:
                if f.lower().endswith(IMG_EXT):
                    found[cls][source].append(os.path.join(sub_root, f))
        dirs.clear()                                  # дотогш давхар орохгүй
    for cls in found:                                 # давхардсан замыг хасна
        for s in found[cls]:
            found[cls][s] = sorted(set(found[cls][s]))
    return found


def balanced_order(by_source, rng):
    """Эх сурвалж бүрээс ээлжлэн нэг нэг зураг авах дараалал (round-robin)."""
    lists = [rng.sample(v, len(v)) for v in by_source.values()]
    names = list(by_source.keys())
    order, i = [], 0
    while any(lists):
        k = i % len(lists)
        if lists[k]:
            order.append((names[k], lists[k].pop()))
        i += 1
    return order


def load_seen():
    """Өмнө хуулсан эх файлуудын md5 (sources.csv-ээс) — дахин ажиллуулахад давхардахгүй."""
    seen = set()
    if os.path.exists(SOURCES_CSV):
        with open(SOURCES_CSV, encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                if row.get("md5"):
                    seen.add(row["md5"])
    return seen


def copy_class(cls, by_source, rng, writer, seen):
    """seen = эх файлуудын md5 олонлог (бүх ангид нийтлэг: нэг зураг 2 ангид орохгүй)."""
    out_dir = os.path.join(DATASET_DIR, cls)
    os.makedirs(out_dir, exist_ok=True)
    n_have = len(list_files(out_dir))
    have = {hashlib.md5(open(os.path.join(out_dir, f), "rb").read()).hexdigest() for f in list_files(out_dir)}
    saved, skipped = 0, 0

    for source, path in balanced_order(by_source, rng):
        if n_have + saved >= MAX_PER_CLASS:
            break
        with open(path, "rb") as fh:
            h = hashlib.md5(fh.read()).hexdigest()
        if h in seen:
            skipped += 1
            continue
        img = read_image(path)
        if img is None or min(img.shape[:2]) < MIN_SIDE:
            skipped += 1
            continue
        seen.add(h)
        s = MAX_SIDE / max(img.shape[:2])
        if s < 1:
            img = cv2.resize(img, (int(img.shape[1] * s), int(img.shape[0] * s)))
        name = f"{source}_{n_have + saved:04d}.jpg"
        buf = cv2.imencode(".jpg", img)[1]
        if hashlib.md5(buf.tobytes()).hexdigest() in have:   # dataset-д яг ижил зураг аль хэдийн байна
            skipped += 1
            continue
        buf.tofile(os.path.join(out_dir, name))
        writer.writerow([f"{cls}/{name}", cls, source, path, h])
        saved += 1
    return saved, skipped


def list_files(folder):
    return [f for f in os.listdir(folder) if f.lower().endswith(IMG_EXT)]


def main():
    if "--download" in sys.argv:
        download()
    found = find_sources()
    rng = random.Random(SEED)

    print(f"\n{'анги':<13}{'монгол':<9}{'олдсон':>7}  эх сурвалж")
    for cls in CLASS_NAMES:
        total = sum(len(v) for v in found[cls].values())
        detail = ", ".join(f"{s}:{len(v)}" for s, v in found[cls].items()) or "—"
        flag = "  <-- ОЛДСОНГҮЙ, гараар цуглуулна" if total == 0 else \
               ("  <-- цөөн" if total < MAX_PER_CLASS // 2 else "")
        print(f"{cls:<13}{MN_NAME[cls]:<9}{total:>7}  {detail}{flag}")

    if DRY_RUN:
        print("\nDRY_RUN = True — юу ч хуулаагүй. Шалгаад DRY_RUN = False болгоно уу.")
        return

    seen = load_seen()
    new_csv = not os.path.exists(SOURCES_CSV)
    with open(SOURCES_CSV, "a", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        if new_csv:
            writer.writerow(["file", "class", "source", "original_path", "md5"])
        print()
        for cls in CLASS_NAMES:
            if found[cls]:
                saved, skipped = copy_class(cls, found[cls], rng, writer, seen)
                have = len(list_files(os.path.join(DATASET_DIR, cls)))
                print(f"  {cls:<13} +{saved} хуулсан, {skipped} алгассан -> нийт {have}")
    print(f"\nЭх сурвалжийн жагсаалт -> {SOURCES_CSV}")


if __name__ == "__main__":
    main()
