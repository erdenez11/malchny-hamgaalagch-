"""
fetch_other.py — "Тодорхойгүй" (other) ангийн зургийг Open Images V7-оос татаж, объектыг ТАЙРЧ
dataset/other/-д хадгална. fetch_openimages.py-ийн аргыг (crop_box, detections_field) дахин ашиглана.

Яагаад: камер хүн, сандал, өрөөг харах үед загвар 9 амьтны аль нэгийг (ихэвчлэн нохой) хүчээр
сонгодог. "Тодорхойгүй" анги сурвал тийм кадрт p_other өндөр гарч, худал тооллого/дохио багасна.

Дүрэм:
  * Анги бүрээс PER_CLASS тайралт (жигд), нэг зургаас 1 л тайралт (олон янз байлгах).
  * Зурагт АМЬТАН (ANIMAL_LABELS) хайрцаг байвал бүхэлд нь алгасна.
  * Тайралт MAX_SIDE-аас том бол жижигрүүлнэ (import_dataset.py-тай ижил).
  * Хадгалсан бүрийг sources.csv-д бичнэ (file, class, source, original_path, md5 = тайралтын md5).
  * dataset/other/-д яг ижил (md5) зураг байвал алгасна.

Анхаар: fiftyone суусан байх ёстой (дахин суулгахгүй). Интернэт хэрэгтэй.
Ажиллуулах: python tools/fetch_other.py
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # animal_guard/
sys.path.insert(0, ROOT); os.chdir(ROOT)   # common.py-г олж, dataset/ зэрэг замыг root-оос уншина
import csv
import hashlib
import os
import cv2
from common import DATASET_DIR, OTHER, read_image, list_images
from fetch_openimages import crop_box, detections_field

# ===================== ТОХИРГОО =====================
OI_CLASSES = ["Person", "Chair", "Table", "Door", "Mobile phone", "Book", "Mug", "Backpack", "Bed", "Window"]
PER_CLASS = 19                  # 10 × 19 = 190 тайралт
MAX_IMAGES = 80                 # анги бүрээс татах зураг (шүүлтүүрийн дараа хүрэлцэхүйц байх)
SPLIT = "validation"            # train-ээс жижиг, хурдан татагдана
MIN_BOX_SIDE = 100              # пиксел
MAX_SIDE = 640
SEED = 42
SOURCE = "openimages"
SOURCES_CSV = "sources.csv"
ANIMAL_LABELS = {               # эдгээрийн аль нэг нь зурагт байвал алгасна
    "Animal", "Mammal", "Carnivore", "Dog", "Cat", "Horse", "Cattle", "Bull", "Sheep", "Goat", "Camel",
    "Bear", "Brown bear", "Polar bear", "Teddy bear", "Panda", "Red panda", "Fox", "Leopard", "Cheetah",
    "Lion", "Tiger", "Jaguar", "Lynx", "Deer", "Pig", "Rabbit", "Mouse", "Hamster", "Squirrel", "Monkey",
    "Elephant", "Giraffe", "Zebra", "Kangaroo", "Raccoon", "Mule", "Alpaca", "Antelope", "Otter",
    "Bird", "Chicken", "Duck", "Goose", "Owl", "Parrot", "Fish", "Reptile", "Turtle", "Snake", "Insect",
}
# ====================================================


def md5_bytes(b):
    return hashlib.md5(b).hexdigest()


def load_dataset(oi_name):
    import fiftyone as fo
    import fiftyone.zoo as foz
    name = f"oi-other-{oi_name.lower().replace(' ', '_')}"
    if fo.dataset_exists(name):
        fo.delete_dataset(name)                    # зураг устахгүй, кэшээс дахин ачаална
    # only_matching=False: зурагт байгаа БҮХ хайрцгийг ачаална -> амьтан байгаа эсэхийг шалгаж чадна
    return foz.load_zoo_dataset("open-images-v7", split=SPLIT, label_types=["detections"],
                                classes=[oi_name], max_samples=MAX_IMAGES, only_matching=False,
                                shuffle=True, seed=SEED, dataset_name=name)


def fetch_class(oi_name, out_dir, have, writer):
    ds = load_dataset(oi_name)
    saved = animal = small = dup = 0
    field = None
    for sample in ds:
        if saved >= PER_CLASS:
            break
        field = field or detections_field(sample)
        dets = sample[field] if field else None
        if dets is None:
            continue
        labels = {d.label for d in dets.detections}
        if labels & ANIMAL_LABELS:
            animal += 1
            continue
        boxes = sorted((d for d in dets.detections if d.label == oi_name),
                       key=lambda d: -d.bounding_box[2] * d.bounding_box[3])
        img = read_image(sample.filepath)
        if img is None or not boxes:
            continue
        crop = crop_box(img, boxes[0].bounding_box)                # хамгийн том нэг объект
        if min(crop.shape[:2]) < MIN_BOX_SIDE:
            small += 1
            continue
        s = MAX_SIDE / max(crop.shape[:2])
        if s < 1:
            crop = cv2.resize(crop, (int(crop.shape[1] * s), int(crop.shape[0] * s)), interpolation=cv2.INTER_AREA)
        buf = cv2.imencode(".jpg", crop)[1]
        h = md5_bytes(buf.tobytes())
        if h in have:
            dup += 1
            continue
        have.add(h)
        tag = oi_name.lower().replace(" ", "_")
        name = f"oi_{tag}_{os.path.splitext(os.path.basename(sample.filepath))[0]}.jpg"
        buf.tofile(os.path.join(out_dir, name))
        writer.writerow([f"{OTHER}/{name}", OTHER, f"{SOURCE}:{oi_name}", sample.filepath, h])
        saved += 1
    print(f"  {oi_name:<13} {len(ds):>3} зураг -> {saved:>2} хадгалсан  "
          f"(амьтантай {animal}, жижиг {small}, давхардсан {dup})")
    return saved


def main():
    out_dir = os.path.join(DATASET_DIR, OTHER)
    os.makedirs(out_dir, exist_ok=True)
    have = {md5_bytes(open(p, "rb").read()) for p in list_images(out_dir)}
    print(f"Open Images V7 ({SPLIT}) -> {out_dir}  (одоо {len(have)} зураг)")
    total = 0
    new_csv = not os.path.exists(SOURCES_CSV)
    with open(SOURCES_CSV, "a", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        if new_csv:
            writer.writerow(["file", "class", "source", "original_path", "md5"])
        for oi_name in OI_CLASSES:
            total += fetch_class(oi_name, out_dir, have, writer)
    print(f"\nНийт {total} шинэ тайралт. {out_dir}: {len(list_images(out_dir))} зураг")


if __name__ == "__main__":
    main()
