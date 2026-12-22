"""
audit.py — dataset/ доторх БУРУУ ШОШГОТОЙ байж болзошгүй зургийг олж жагсаана.

!!! Зураг УСТГАХГҮЙ, ЗӨӨХГҮЙ — зөвхөн CSV жагсаалт гаргана. Шийдвэрийг хүн гаргана. !!!

Зураг бүрт 5 шалгалт хийнэ (аль нэг нь таарвал "сэжигтэй"):
  1) Загварын таамаг  — 5-fold cross-validation: зураг өөрөө сургалтад ороогүй үед
                        загвар өөр анги гэж таамагласан бол (жишээ: чоно -> адуу).
  2) Төстэй байдал    — s = c·x (ангийн төвтэй cos). Ангийнхаа бусад зурагтай хамгийн
                        бага төстэй SIM_PCT% (outlier) бол.
  3) ImageNet таамаг  — MobileNetV3-ийн анхны 1000 ангийн top-1 нь EXPECTED_IMAGENET мужид
                        ороогүй бол (чонын хувьд: нохой/чоно төрлийн биш — үнэг, баавгай,
                        тоглоом, огт өөр зүйл).
  4) Давхардал        — өөр зурагтай cos >= DUP_COS (бараг ижил зураг).
  5) Жижиг зураг      — богино тал нь MIN_SIDE пикселээс бага.

Оролт : features.npz (extract.py), dataset/<анги>/*.jpg
Гаралт: audit_<анги>.csv  (сэжигтэй нь эхэнд, "шалтгаан" баганад Монгол тайлбар)

Ажиллуулах:  python tools/audit.py              (чоно — анхдагч)
             python tools/audit.py goat         (нэг анги)
             python tools/audit.py --all        (бүх анги)
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # animal_guard/
sys.path.insert(0, ROOT); os.chdir(ROOT)   # common.py-г олж, dataset/ зэрэг замыг root-оос уншина
import csv
import os
import sys
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from common import (FEATURES_FILE, MODEL_FILE, BACKBONE, BATCH_SIZE, CLASS_NAMES, MN_NAME,
                    read_image)

DEFAULT_CLASS = "wolf"
N_FOLDS = 5
SIM_PCT = 5            # ангийнхаа хамгийн бага төстэй 5% -> сэжигтэй
DUP_COS = 0.98         # үүнээс их cos = бараг ижил зураг
MIN_SIDE = 100         # пиксел
EXPECTED_IMAGENET = {  # ImageNet-ийн хүлээгдэх ангийн дугаарууд; top-1 үүнээс гадна бол сэжигтэй
    "wolf": range(151, 276),   # 151 Chihuahua ... 268 нохойнууд, 269–275 чоно, цөөвөр, dingo, dhole
}                              # (277–280 үнэг, 294–297 баавгай -> мужаас гадна)
OUT_PATTERN = "audit_{}.csv"


# ------------------------------- Өгөгдөл -----------------------------------
def load_features():
    """features.npz -> X, y, paths. Хуучирсан бол (dataset-тэй таарахгүй) зогсооно."""
    if not os.path.exists(FEATURES_FILE):
        raise SystemExit("features.npz алга — эхлээд python extract.py")
    d = np.load(FEATURES_FILE)
    if str(d["backbone"]) != BACKBONE:
        raise SystemExit("features.npz өөр backbone-оор хийгдсэн — python extract.py")
    paths = [str(p) for p in d["paths"]]
    missing = [p for p in paths if not os.path.exists(p)]
    if missing:
        raise SystemExit(f"features.npz-д байгаа {len(missing)} зураг dataset-д алга — python extract.py")
    return d["X"], d["y"], paths


def classifier_c():
    """train.py-ийн сонгосон C-г model.pkl-ээс авна (байхгүй бол 10)."""
    if os.path.exists(MODEL_FILE):
        import joblib
        return float(joblib.load(MODEL_FILE).get("C", 10.0))
    return 10.0


# ------------------------------ Шалгалтууд ---------------------------------
def oof_proba(X, y, classes, C):
    """1) 5-fold: зураг бүрийн p-г тэр зураг СУРГАЛТАД ОРООГҮЙ загвараар бодно."""
    P = np.zeros((len(y), len(classes)))
    folds = StratifiedKFold(N_FOLDS, shuffle=True, random_state=42)
    for tr, te in folds.split(X, y):
        clf = LogisticRegression(C=C, max_iter=3000, class_weight="balanced").fit(X[tr], y[tr])
        P[np.ix_(te, [classes.index(c) for c in clf.classes_])] = clf.predict_proba(X[te])
    return P


def loo_similarity(X, idx):
    """2) s_i = c·x_i, c = i-р зургийг ОРУУЛАХГҮЙГЭЭР бодсон ангийн төв (нормчилсон)."""
    total = X[idx].sum(axis=0)
    s = np.empty(len(idx))
    for j, i in enumerate(idx):
        c = total - X[i]
        s[j] = c @ X[i] / np.linalg.norm(c)
    return s


def nearest_duplicate(X, i):
    """4) i-р зурагтай хамгийн төстэй ӨӨР зураг -> (индекс, cos)."""
    cos = X @ X[i]
    cos[i] = -1.0
    j = int(np.argmax(cos))
    return j, float(cos[j])


def imagenet_top1(paths):
    """3), 5) MobileNetV3-ийн ImageNet top-1 нэр, магадлал, зургийн хэмжээ."""
    import torch
    from torchvision import models
    from common import _to_tensor
    weights = models.MobileNet_V3_Small_Weights.DEFAULT
    net = models.mobilenet_v3_small(weights=weights).eval()
    names, prep = weights.meta["categories"], weights.transforms()
    out = []
    for k in range(0, len(paths), BATCH_SIZE):
        imgs = [read_image(p) for p in paths[k:k + BATCH_SIZE]]
        batch = torch.stack([_to_tensor(im, prep) for im in imgs])
        with torch.no_grad():
            pr = torch.softmax(net(batch), dim=1).numpy()     # (B, 1000), мөр бүр нийлбэр 1
        for im, p in zip(imgs, pr):
            t = int(np.argmax(p))
            out.append((t, names[t], float(p[t]), im.shape[1], im.shape[0]))
    return out


# -------------------------------- Тайлан -----------------------------------
def audit_class(cls, X, y, paths, P, classes):
    """Нэг ангийн зураг бүрт мөр (dict) -> сэжигтэй нь эхэнд."""
    idx = np.where(y == cls)[0]
    s = loo_similarity(X, idx)
    s_thr = np.percentile(s, SIM_PCT)
    inet = imagenet_top1([paths[i] for i in idx])
    expected = EXPECTED_IMAGENET.get(cls)
    k_cls = classes.index(cls)
    rows = []
    for j, i in enumerate(idx):
        reasons = []
        k_pred = int(np.argmax(P[i]))
        if k_pred != k_cls:
            reasons.append(f"загвар '{MN_NAME[classes[k_pred]]}' гэж таамагласан "
                           f"(p={P[i, k_pred]:.2f}, p_{cls}={P[i, k_cls]:.2f})")
        if s[j] < s_thr:
            reasons.append(f"ангийнхаа бусад зурагтай бага төстэй (s={s[j]:.2f} < {s_thr:.2f})")
        t, name, p_in, w, h = inet[j]
        if expected is not None and t not in expected:
            reasons.append(f"ImageNet '{name}' гэж харсан ({100 * p_in:.0f}%)")
        jd, cos = nearest_duplicate(X, i)
        if cos >= DUP_COS:
            reasons.append(f"давхардал байж магадгүй: {paths[jd]} (cos={cos:.3f})")
        if min(w, h) < MIN_SIDE:
            reasons.append(f"жижиг зураг ({w}x{h})")
        rows.append({"file": paths[i], "class": cls, "suspicious": int(bool(reasons)),
                     "n_reasons": len(reasons), "reasons": "; ".join(reasons),
                     "model_pred": classes[k_pred], "p_label": round(P[i, k_cls], 3),
                     "similarity": round(s[j], 3), "imagenet_top1": name,
                     "imagenet_p": round(p_in, 3), "nearest": paths[jd],
                     "nearest_cos": round(cos, 3), "width": w, "height": h})
    rows.sort(key=lambda r: (-r["n_reasons"], r["p_label"]))
    return rows


def write_csv(rows, path):
    """Excel Монгол үсгийг зөв харуулахын тулд utf-8-sig."""
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)


def print_summary(cls, rows, path):
    sus = [r for r in rows if r["suspicious"]]
    print(f"\n{MN_NAME[cls]} ({cls}): {len(rows)} зурагнаас {len(sus)} сэжигтэй -> {path}")
    for key, label in [("загвар", "загвар өөр анги гэсэн"), ("бага төстэй", "outlier (бага төстэй)"),
                       ("ImageNet", "ImageNet өөр зүйл гэсэн"), ("давхардал", "давхардал"),
                       ("жижиг", "жижиг зураг")]:
        print(f"   {label:<28} {sum(key in r['reasons'] for r in rows):>4}")
    for r in sus[:10]:
        print(f"   - {r['file']}: {r['reasons']}")
    if len(sus) > 10:
        print(f"   ... үлдсэн {len(sus) - 10} нь CSV-д")


def main():
    args = sys.argv[1:]
    targets = CLASS_NAMES if "--all" in args else [a for a in args if not a.startswith("-")] or [DEFAULT_CLASS]
    for c in targets:
        if c not in CLASS_NAMES:
            raise SystemExit(f"'{c}' гэсэн анги алга. Сонголт: {', '.join(CLASS_NAMES)}")

    X, y, paths = load_features()
    classes = sorted(set(y))
    C = classifier_c()
    print(f"{len(y)} зураг, {N_FOLDS}-fold cross-validation (C = {C}) ...")
    P = oof_proba(X, y, classes, C)

    for cls in targets:
        rows = audit_class(cls, X, y, paths, P, classes)
        path = OUT_PATTERN.format(cls)
        write_csv(rows, path)
        print_summary(cls, rows, path)
    print("\nЗураг устгагдаагүй, зөөгдөөгүй. CSV-г нээж зургуудыг өөрөө хараад шийднэ үү.")


if __name__ == "__main__":
    main()
