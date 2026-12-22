"""
cv_eval.py — 5-fold group CV × 3 seed (ГОЛ ТОО). Бүх зураг нэг удаа test болно.

Group: embedding cos ≥ 0.97 = нэг бүлэг (train.py-тэй ижил), StratifiedGroupKFold.
Загвар: LR (C = 10, class_weight balanced, тольдсон зураг зөвхөн сургалтад), босго T = 0.45.

Ажиллуулах:  python tools/cv_eval.py                        (features.npz)
             python tools/cv_eval.py хуучин.npz шинэ.npz    (хоёрыг харьцуулна)
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # animal_guard/
sys.path.insert(0, ROOT); os.chdir(ROOT)   # common.py-г олж, dataset/ зэрэг замыг root-оос уншина
import sys
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
from common import DANGER, FEATURES_FILE
from train import make_groups, make_lr, fit

C = 10.0
T = 0.45
SEEDS = [42, 1, 2]
N_FOLDS = 5


def oof(X, Xf, y, groups, seed):
    """Out-of-fold магадлал P (N × анги), нэг seed."""
    classes = sorted(set(y))
    P = np.zeros((len(y), len(classes)))
    folds = StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=seed).split(X, y, groups)
    for tr, va in folds:
        m = fit(make_lr(C), X[tr], Xf[tr], y[tr])
        P[np.ix_(va, [classes.index(c) for c in m.classes_])] = m.predict_proba(X[va])
    return P, classes


def metrics(P, classes, y):
    pred = np.array(classes)[P.argmax(1)]
    pd = P[:, [classes.index(c) for c in DANGER]].sum(1)          # P(аюул)
    alarm, danger = pd >= T, np.isin(y, list(DANGER))
    r = {"Accuracy": np.mean(pred == y),
         "Аюултай recall": np.mean(alarm[danger]),
         "FA (аюулгүй)": np.mean(alarm[~danger])}
    for c, mn in (("wolf", "Чоно"), ("bear", "Баавгай"), ("snow_leopard", "Ирвэс")):
        r[f"{mn} recall"] = np.mean(alarm[y == c])     # дохио өгсөн эсэх (P(аюул) ≥ T)
    r["Чоно recall (argmax)"] = np.mean(pred[y == "wolf"] == "wolf")   # "чоно" гэж зөв нэрлэсэн
    r["Нохой→чоно"] = np.sum((y == "dog") & (pred == "wolf"))
    return r


def evaluate(path):
    d = np.load(path)
    X, Xf, y = d["X"].astype(np.float64), d["X_flip"].astype(np.float64), d["y"].astype(str)
    groups = make_groups(X)
    runs = [metrics(*oof(X, Xf, y, groups, s), y) for s in SEEDS]
    keys = list(runs[0])
    return len(y), {k: (np.mean([r[k] for r in runs]), min(r[k] for r in runs), max(r[k] for r in runs))
                    for k in keys}


def main():
    paths = sys.argv[1:] or [FEATURES_FILE]
    res = [evaluate(p) for p in paths]
    print(f"5-fold group CV × {len(SEEDS)} seed {SEEDS}, C = {C}, T = {T}. Дундаж (min–max)")
    print("| Хэмжүүр | " + " | ".join(f"{p} ({n})" for p, (n, _) in zip(paths, res)) + " |")
    print("| --- |" + " --- |" * len(paths))
    for k in res[0][1]:
        cells = []
        for _, r in res:
            m, lo, hi = r[k]
            cells.append(f"{m:.1f} ({lo}–{hi})" if k == "Нохой→чоно" else f"{m:.3f} ({lo:.3f}–{hi:.3f})")
        print(f"| {k} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
