"""
candidates.py — шинэ зураг нэмэхээс ӨМНӨ нэр дэвшигч бэлдэж, хүн нүдээр шалгах HTML хийнэ.

!!! dataset/-д юу ч нэмэхгүй, эх зураг устгахгүй. !!!
Нэр дэвшигч -> dataset_extra/candidates_<анги>/new_<анги>_NNN.jpg  (+ candidates_<анги>.csv)
HTML       -> audit_new_<анги>.html  (checkbox "Хасах" + "Жагсаалт хуулах", audit_html.py-тэй ижил)

Шүүлт (давхардалгүй):
  1) эх файлын md5 sources.csv-д байхгүй (өмнө импортлоогүй)
  2) хадгалах хэлбэрийн (640 px JPEG) md5 dataset/, dataset_extra/-ийн аль ч файлтай давхцахгүй
     (dataset_extra/rejected_wolf, duplicate_bear орно)
  3) embedding cos < GROUP_COS (0.97) — dataset-ийн зураг болон бусад нэр дэвшигчтэй бараг ижил биш
  4) богино тал ≥ MIN_SIDE

Ажиллуулах:  python tools/candidates.py wolf      (downloads/archive3/data/wolves, 25)
             python tools/candidates.py bear      (downloads/openimages/bear, 90)
Дараа нь  :  python tools/candidates.py add <анги> <тоо> <хасах.txt>  (хэрэглэгчийн хасах жагсаалт, үлдсэнээс нэмнэ)
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # animal_guard/
sys.path.insert(0, ROOT); os.chdir(ROOT)   # common.py-г олж, dataset/ зэрэг замыг root-оос уншина
import csv
import hashlib
import html
import json
import os
import sys
import cv2
import numpy as np
from audit_html import PAGE, thumb_b64
from common import (DATASET_DIR, FEATURES_FILE, IMG_EXT, MN_NAME, BATCH_SIZE,
                    load_backbone, embed_batch, read_image)
from import_dataset import MAX_SIDE, MIN_SIDE, SOURCES_CSV

# ===================== ТОХИРГОО =====================
SOURCES = {"wolf": (os.path.join("downloads", "archive3", "data", "wolves"), "archive3", 25),
           "bear": (os.path.join("downloads", "openimages", "bear"), "openimages", 90)}
EXTRA_DIR = "dataset_extra"
GROUP_COS = 0.97                 # train.py-тэй ижил: үүнээс их = бараг ижил зураг
LR_FILE = os.path.join("model", "lr.json")
SEED = 42
# ====================================================


def md5_bytes(b):
    return hashlib.md5(b).hexdigest()


def list_files(folder):
    return sorted(f for f in os.listdir(folder) if f.lower().endswith(IMG_EXT))


def known_md5():
    """sources.csv-ийн эх md5 + dataset/, dataset_extra/-ийн бүх файлын md5."""
    src, have = set(), set()
    with open(SOURCES_CSV, encoding="utf-8-sig") as fh:
        src = {r["md5"] for r in csv.DictReader(fh) if r.get("md5")}
    for root in (DATASET_DIR, EXTRA_DIR):
        for dirpath, _, files in os.walk(root):
            for f in files:
                if f.lower().endswith(IMG_EXT):
                    with open(os.path.join(dirpath, f), "rb") as fh:
                        have.add(md5_bytes(fh.read()))
    return src, have


def to_saved_form(img):
    """import_dataset.py-тэй ижил: том тал ≤ MAX_SIDE, JPEG."""
    s = MAX_SIDE / max(img.shape[:2])
    if s < 1:
        img = cv2.resize(img, (int(img.shape[1] * s), int(img.shape[0] * s)))
    return img, cv2.imencode(".jpg", img)[1].tobytes()


def extra_embeddings(model):
    """dataset_extra/ доторх (хассан, хуулбар) зургийн embedding — тэдэнтэй бараг ижил зургийг дахин оруулахгүй."""
    paths = [os.path.join(dp, f) for dp, _, fs in os.walk(EXTRA_DIR)
             for f in fs if f.lower().endswith(IMG_EXT)]
    imgs = [read_image(p) for p in paths]
    ok = [i for i, im in enumerate(imgs) if im is not None]
    if not ok:
        return np.zeros((0, 576), np.float32), []
    X = np.vstack([embed_batch(model, [imgs[i] for i in ok[j:j + BATCH_SIZE]])
                   for j in range(0, len(ok), BATCH_SIZE)])
    return X, [paths[i] for i in ok]


def predict(X):
    """model/lr.json (одоогийн загвар): p = softmax(W·x + b)."""
    m = json.load(open(LR_FILE, encoding="utf-8"))
    z = X @ np.array(m["W"]).T + np.array(m["b"])
    p = np.exp(z - z.max(1, keepdims=True))
    return p / p.sum(1, keepdims=True), m["classes"]


def collect(cls, n_want=None):
    folder, tag, n_def = SOURCES[cls]
    n_want = n_want or n_def
    src_md5, have_md5 = known_md5()
    rng = np.random.default_rng(SEED)
    files = list_files(folder)
    rng.shuffle(files)
    print(f"{folder}: {len(files)} файл")

    # 1–2, 4: md5, хэмжээ
    keep, skip = [], {"sources.csv-д": 0, "dataset/extra-д": 0, "жижиг/уншигдахгүй": 0, "давхардсан эх": 0}
    seen = set()
    for f in files:
        path = os.path.join(folder, f)
        with open(path, "rb") as fh:
            h = md5_bytes(fh.read())
        if h in src_md5:
            skip["sources.csv-д"] += 1
            continue
        if h in seen:
            skip["давхардсан эх"] += 1
            continue
        img = read_image(path)
        if img is None or min(img.shape[:2]) < MIN_SIDE:
            skip["жижиг/уншигдахгүй"] += 1
            continue
        img, buf = to_saved_form(img)
        if md5_bytes(buf) in have_md5 or h in have_md5:
            skip["dataset/extra-д"] += 1
            continue
        seen.add(h)
        keep.append({"path": path, "md5_src": h, "img": img, "buf": buf})
    print("  алгассан:", skip, "| md5 шүүлтийн дараа:", len(keep))

    # 3: embedding-ээр бараг ижил зураг
    model = load_backbone()
    X = np.vstack([embed_batch(model, [k["img"] for k in keep[i:i + BATCH_SIZE]])
                   for i in range(0, len(keep), BATCH_SIZE)])
    d = np.load(FEATURES_FILE)
    Xd, pd_ = d["X"], [str(p) for p in d["paths"]]
    xe, pe = extra_embeddings(model)                 # хассан/хуулбар зураг ч бас тооцогдоно
    Xd, pd_ = np.vstack([Xd, xe]), pd_ + pe
    S = X @ Xd.T
    chosen, near = [], 0
    for i, k in enumerate(keep):
        j = int(S[i].argmax())
        k["nearest"], k["nearest_cos"] = pd_[j], float(S[i, j])
        if k["nearest_cos"] >= GROUP_COS or any(float(X[i] @ X[c]) >= GROUP_COS for c in chosen):
            near += 1
            continue
        chosen.append(i)
        if len(chosen) == n_want:
            break
    print(f"  бараг ижил (cos ≥ {GROUP_COS}) тул алгассан: {near} | сонгосон: {len(chosen)}")

    P, classes = predict(X[chosen])
    ci = classes.index(cls)
    out_dir = os.path.join(EXTRA_DIR, f"candidates_{cls}")
    os.makedirs(out_dir, exist_ok=True)
    start = len([f for f in os.listdir(out_dir) if f.startswith(f"new_{cls}_")])   # өмнөх ээлж
    rows = []
    for n, (i, p) in enumerate(zip(chosen, P), start + 1):
        k = keep[i]
        name = f"new_{cls}_{n:03d}.jpg"
        with open(os.path.join(out_dir, name), "wb") as fh:
            fh.write(k["buf"])
        top = int(p.argmax())
        rows.append({"file": os.path.join(out_dir, name), "original_path": k["path"], "source": tag,
                     "md5_src": k["md5_src"], "md5_saved": md5_bytes(k["buf"]),
                     "model_pred": classes[top], "p_pred": f"{p[top]:.2f}", f"p_{cls}": f"{p[ci]:.2f}",
                     "nearest": k["nearest"], "nearest_cos": f"{k['nearest_cos']:.3f}"})
    csv_path = os.path.join(out_dir, f"candidates_{cls}.csv")
    first = not os.path.exists(csv_path)
    with open(csv_path, "a", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        if first:
            w.writeheader()
        w.writerows(rows)
    print(f"  -> {out_dir}/ ({len(rows)} зураг), {csv_path}")
    return rows


def card(no, r, cls):
    e = html.escape
    pred = r["model_pred"]
    bad = pred != cls
    note = (f"<li><b>Загвар '{e(MN_NAME.get(pred, pred))}' гэж харсан</b></li>" if bad else "") + \
           f"<li>dataset-ийн хамгийн ойр: cos = {e(r['nearest_cos'])}</li>" \
           f"<li>эх: {e(os.path.basename(r['original_path']))}</li>"
    return f"""
  <div class="card">
    <img src="data:image/jpeg;base64,{thumb_b64(r['file'])}" alt="{e(r['file'])}">
    <label class="rm"><input type="checkbox" value="{e(os.path.basename(r['file']))}"> Хасах</label>
    <div class="no">#{no}</div>
    <div class="fn">{e(os.path.basename(r['file']))}</div>
    <div class="pred">Загвар: <b>{e(MN_NAME.get(pred, pred))}</b> {e(r['p_pred'])}, p_{e(cls)} = {e(r['p_' + cls])}</div>
    <ul>{note}</ul>
  </div>"""


def make_html(cls, rows, suffix=""):
    rows = sorted(rows, key=lambda r: float(r["p_" + cls]))          # эргэлзээтэй нь дээрээ
    body = "".join(card(n, r, cls) for n, r in enumerate(rows, 1))
    page = PAGE.replace("Сэжигтэй зургууд — {title}", "Шинэ нэр дэвшигч — {title}") \
               .replace("{n_sus} сэжигтэй зураг (нийт {n_groups} бүлэг). Хамгийн сэжигтэй нь дээрээ.",
                        "{n_sus} шинэ зураг, dataset-д ОДООХОНДОО нэмээгүй. Загварт хамгийн эргэлзээтэй нь "
                        "дээрээ (одоогийн загвар, p бага). Буруу шошго, хуулбар, муу зургийг «Хасах»-аар чагтал.")
    out = f"audit_new_{cls}{suffix}.html"
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page.format(title=f"{MN_NAME[cls]} ({cls})", cls=f"new_{cls}", n_sus=len(rows),
                             n_groups=len(rows), body=body))
    print(f"  -> {out} ({os.path.getsize(out) // 1024} KB)")


def add(cls, n_add, remove_file):
    """
    Хэрэглэгчийн хасах жагсаалтыг (remove_file, мөр бүрт нэг нэр) тооцож, үлдсэнээс эхний n_add-ийг
    dataset/<анги>/<эх>_NNNN.jpg болгон ХУУЛНА (нэр дэвшигч dataset_extra-д хэвээр), sources.csv-д бичнэ.
    """
    folder, tag, _ = SOURCES[cls]
    out_dir = os.path.join(EXTRA_DIR, f"candidates_{cls}")
    with open(os.path.join(out_dir, f"candidates_{cls}.csv"), encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    with open(remove_file, encoding="utf-8-sig") as fh:
        removed = {line.strip() for line in fh if line.strip()}
    unknown = removed - {os.path.basename(r["file"]) for r in rows}
    if unknown:
        raise SystemExit(f"жагсаалтад байхгүй нэр: {sorted(unknown)}")
    left = [r for r in rows if os.path.basename(r["file"]) not in removed]
    if len(left) < n_add:
        raise SystemExit(f"хассаны дараа {len(left)} үлдсэн < {n_add} — нэмэлт нэр дэвшигч хэрэгтэй")
    dst_dir = os.path.join(DATASET_DIR, cls)
    used = [int(f.rsplit("_", 1)[1].split(".")[0]) for f in list_files(dst_dir) if f.startswith(tag + "_")]
    nxt = max(used, default=-1) + 1
    with open(SOURCES_CSV, "a", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        for r in left[:n_add]:
            name = f"{tag}_{nxt:04d}.jpg"
            dst = os.path.join(dst_dir, name)
            assert not os.path.exists(dst), dst
            with open(r["file"], "rb") as a, open(dst, "wb") as b:
                b.write(a.read())
            w.writerow([f"{cls}/{name}", cls, tag, r["original_path"], r["md5_src"]])
            nxt += 1
    print(f"{cls}: хассан {len(removed)}, нэмсэн {n_add} -> dataset/{cls}: {len(list_files(dst_dir))} зураг")


def main():
    if len(sys.argv) >= 5 and sys.argv[1] == "add":           # python tools/candidates.py add wolf 17 hasah.txt
        return add(sys.argv[2], int(sys.argv[3]), sys.argv[4])
    cls = sys.argv[1] if len(sys.argv) > 1 else "wolf"
    if cls not in SOURCES:
        raise SystemExit(f"анги: {list(SOURCES)}")
    n_want = int(sys.argv[2]) if len(sys.argv) > 2 else None       # python tools/candidates.py bear 70
    out_dir = os.path.join(EXTRA_DIR, f"candidates_{cls}")
    rnd = 1 + (os.path.isdir(out_dir) and any(f.startswith("new_") for f in os.listdir(out_dir)))
    make_html(cls, collect(cls, n_want), suffix="" if rnd == 1 else "_2")


if __name__ == "__main__":
    main()
