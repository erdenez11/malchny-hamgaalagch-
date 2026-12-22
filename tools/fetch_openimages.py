"""
fetch_openimages.py — Google Open Images V7-оос ямаа, тэмээний зургийг татаж, амьтныг ТАЙРЧ хадгална.

ЯАГААД ТАЙРАХ ВЭ:
    Open Images-ийн зураг олон объекттой, амьтан жижиг байх нь элбэг. Бүтэн зургийг сургавал загвар
    ар дэвсгэрийг (бэлчээр, хүн, машин) сурна. Хайрцгаар (bounding box) тайрвал амьтан зургийг
    дүүргэнэ — live.py-ийн шар ROI хайрцагт амьтан дүүрсэн үетэй ижил нөхцөл болно.

Гаралт: downloads/openimages/goat/*.jpg, downloads/openimages/camel/*.jpg
        -> дараа нь python tools/import_dataset.py (хавтасны нэр SYNONYMS-д таарна)

Суулгах:  pip install fiftyone       (том сан, нэг удаа)
Ажиллуулах: python tools/fetch_openimages.py                  (ямаа, тэмээ — анхдагч)
            python tools/fetch_openimages.py Bear bear 250     (нэг анги: Open Images нэр, хавтас, зургийн тоо)
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # animal_guard/
sys.path.insert(0, ROOT); os.chdir(ROOT)   # common.py-г олж, dataset/ зэрэг замыг root-оос уншина
import os
import sys
from common import read_image, write_image

# ===================== ТОХИРГОО =====================
OUT_DIR = os.path.join("downloads", "openimages")
CLASSES = {"Goat": "goat", "Camel": "camel"}   # Open Images нэр -> манай хавтасны нэр
MAX_IMAGES = 400                # анги бүрээс хэдэн зураг татах (тайралтын өмнө)
SPLIT = "train"                 # train хэсэг хамгийн их зурагтай
MIN_BOX_SIDE = 100              # тайрсан хэсгийн богино тал үүнээс бага бол алгасна (пиксел)
PAD = 0.10                      # хайрцгийг тал бүр рүү 10% томруулна (амьтны ирмэг тайрагдахгүй)
MAX_PER_IMAGE = 2               # нэг зургаас хамгийн ихдээ хэдэн амьтан тайрах (сүрэг давхардахгүй)
SEED = 42
# ====================================================


def crop_box(img, box):
    """
    FiftyOne-ийн bounding_box = [x, y, w, h], 0–1 хооронд (зургийн хэмжээнд харьцангуй).
    Пиксел рүү: x_px = x · W.  PAD-аар томруулж, зургийн хүрээнд багтаана.
    """
    H, W = img.shape[:2]
    x, y, w, h = box
    x0, y0 = (x - PAD * w) * W, (y - PAD * h) * H
    x1, y1 = (x + w + PAD * w) * W, (y + h + PAD * h) * H
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(W, int(x1)), min(H, int(y1))
    return img[y0:y1, x0:x1]


def detections_field(sample):
    """
    Хайрцагтай (Detections төрөлтэй) талбарын нэрийг олно.
    Нэр нь fiftyone-ийн хувилбараас хамаарч өөр байдаг тул таамаглахгүй, төрлөөр нь хайна.
    """
    import fiftyone.core.labels as fol
    for name in sample.field_names:
        if isinstance(sample[name], fol.Detections):
            return name
    return None


def fetch(oi_name, folder):
    import fiftyone as fo
    import fiftyone.zoo as foz
    name = f"oi-{folder}"
    if fo.dataset_exists(name):                    # өмнөх (алдаатай) ажиллагааны үлдэгдэл
        fo.delete_dataset(name)                    # зураг устахгүй, кэшээс дахин ачаална
    ds = foz.load_zoo_dataset(
        "open-images-v7", split=SPLIT, label_types=["detections"], classes=[oi_name],
        max_samples=MAX_IMAGES, only_matching=True, shuffle=True, seed=SEED,
        dataset_name=name,
    )
    out = os.path.join(OUT_DIR, folder)
    os.makedirs(out, exist_ok=True)
    saved = small = 0
    field = None
    for sample in ds:
        if field is None:
            field = detections_field(sample)
            if field is None:
                continue                           # энэ зурагт хайрцаг алга, дараагийнхыг үзнэ
            print(f"  хайрцагны талбар: '{field}'")
        img = read_image(sample.filepath)
        dets = sample[field]
        if img is None or dets is None:
            continue
        boxes = [d for d in dets.detections if d.label == oi_name]
        boxes.sort(key=lambda d: -d.bounding_box[2] * d.bounding_box[3])   # том нь эхэнд
        for k, d in enumerate(boxes[:MAX_PER_IMAGE]):
            crop = crop_box(img, d.bounding_box)
            if min(crop.shape[:2]) < MIN_BOX_SIDE:
                small += 1
                continue
            name = f"{os.path.splitext(os.path.basename(sample.filepath))[0]}_{k}.jpg"
            if write_image(os.path.join(out, name), crop):
                saved += 1
    print(f"  {oi_name:<6} -> {folder:<6} {len(ds)} зураг, {saved} тайралт хадгалсан, "
          f"{small} жижиг тул алгассан  ({out})")


def main():
    global MAX_IMAGES
    classes = CLASSES
    if len(sys.argv) >= 3:                         # python tools/fetch_openimages.py Bear bear [250]
        classes = {sys.argv[1]: sys.argv[2]}
        if len(sys.argv) >= 4:
            MAX_IMAGES = int(sys.argv[3])
    print(f"Open Images V7 ({SPLIT}) татаж байна — анх удаа удаан байж болно ...")
    for oi_name, folder in classes.items():
        fetch(oi_name, folder)
    print("\nДараа нь: python tools/import_dataset.py  (эхлээд DRY_RUN = True)"
          "  эсвэл  python tools/candidates.py <анги>  (шалгах нэр дэвшигч)")


if __name__ == "__main__":
    main()
