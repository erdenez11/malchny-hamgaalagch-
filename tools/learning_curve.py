"""
learning_curve.py — сургалтын өгөгдлийг нэмэхэд үр дүн хэрхэн өөрчлөгдөхийг харуулна.

Асуулт: "Илүү олон зураг цуглуулбал сайжрах уу?"
  * Шугам өгсөж байвал -> зураг нэмэх нь тустай.
  * Шугам тэгширсэн бол -> зураг нэмэх нь бага тус болно (өөр арга хэрэгтэй).

Арга (seed бүрт):
  1) train.py-тэй ижил group split: бараг ижил зураг (cos ≥ GROUP_COS) нэг бүлэг, 1 fold = test (~20%).
  2) Train-ийн 25 / 50 / 75 / 100%-ийг БҮЛГЭЭР нь, анги бүрээс тэнцүү хувиар санамсаргүй авна.
  3) LR (C = model.pkl-ийн C) сургаж, ИЖИЛ test дээр хэмжинэ:
     accuracy, аюултай recall (P(аюул) ≥ T, T = model.pkl-ийн T), чонын recall.
  3 seed-ийн дундаж = шугам, хамгийн бага–их = сүүдэр.

Оролт : features.npz, model.pkl
Гаралт: presentation/learning_curve.png + хүснэгт дэлгэцэнд
Ажиллуулах: python tools/learning_curve.py
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # animal_guard/
sys.path.insert(0, ROOT); os.chdir(ROOT)   # common.py-г олж, dataset/ зэрэг замыг root-оос уншина
import os
import joblib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import StratifiedGroupKFold
from common import FEATURES_FILE, MODEL_FILE, DANGER, danger_prob
from train import make_groups, make_lr, fit, TEST_SIZE

FRACTIONS = [0.25, 0.5, 0.75, 1.0]
SEEDS = [42, 1, 2]
OUT_FILE = os.path.join("presentation", "learning_curve.png")
SERIES = [("acc", "Accuracy (бүх анги)", "#257de0"),        # ангилал: ялгаатай 3 өнгө
          ("danger", "Аюултай recall", "#f47230"),
          ("wolf", "Чонын recall", "#00b894")]
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
LABEL_GAP = 0.035          # төгсгөлийн шошгуудын хоорондох хамгийн бага зай (y тэнхлэгийн нэгжээр)


def subsample(tr, y, groups, frac, rng):
    """Train-ээс frac хувийг бүлгээр авна; анги бүрээс тэнцүү хувь (бүлгийн эхний зургийн ангиар)."""
    if frac >= 1.0:
        return tr
    keep = []
    for c in np.unique(y[tr]):
        g_c = np.unique(groups[tr][y[tr] == c])
        n = max(1, int(round(frac * len(g_c))))
        keep.extend(rng.choice(g_c, n, replace=False))
    return tr[np.isin(groups[tr], keep)]


def evaluate(clf, X, y, T):
    p = clf.predict_proba(X)
    cls = list(clf.classes_)
    pred = np.array(cls)[p.argmax(1)]
    dang = np.isin(y, list(DANGER))
    wolf = y == "wolf"
    return {"acc": np.mean(pred == y),
            "danger": np.mean(danger_prob(p, cls)[dang] >= T),
            "wolf": np.mean(pred[wolf] == "wolf")}


def run(X, Xf, y, groups, C, T):
    """-> res[frac] = seed бүрийн үр дүн, n_train[frac] = дундаж train зураг, дундаж test зураг."""
    res = {f: [] for f in FRACTIONS}
    n_train = {f: [] for f in FRACTIONS}
    n_test = []
    for seed in SEEDS:
        skf = StratifiedGroupKFold(n_splits=round(1 / TEST_SIZE), shuffle=True, random_state=seed)
        tr, te = next(skf.split(X, y, groups))
        n_test.append(len(te))
        rng = np.random.default_rng(seed)
        for f in FRACTIONS:
            sub = subsample(tr, y, groups, f, rng)
            clf = fit(make_lr(C), X[sub], Xf[sub], y[sub])
            res[f].append(evaluate(clf, X[te], y[te], T))
            n_train[f].append(len(sub))
    return res, {f: int(np.mean(v)) for f, v in n_train.items()}, int(np.mean(n_test))


def print_table(res, n_train):
    print(f"\n{'train':>7} {'зураг':>6}  " + "  ".join(f"{lab:>18}" for _, lab, _ in SERIES))
    for f in FRACTIONS:
        cells = []
        for key, _, _ in SERIES:
            v = np.array([r[key] for r in res[f]])
            cells.append(f"{v.mean():.3f} ({v.min():.2f}–{v.max():.2f})")
        print(f"{100 * f:>6.0f}% {n_train[f]:>6}  " + "  ".join(f"{c:>18}" for c in cells))


def spread(ys, gap=LABEL_GAP):
    """Шошгуудын y-г давхцахгүй болгоно: дээрээс доош эрэмбэлж, gap-аас ойр бол доош түлхэнэ."""
    order = np.argsort(ys)[::-1]
    out = np.array(ys, dtype=float)
    for a, b in zip(order, order[1:]):
        out[b] = min(out[b], out[a] - gap)
    return out


def plot(res, n_train, T, n_test):
    plt.rcParams.update({"font.family": ["Arial", "Segoe UI", "DejaVu Sans"], "font.size": 22})
    fig, ax = plt.subplots(figsize=(16, 9))
    fig.subplots_adjust(left=0.07, right=0.76, top=0.8, bottom=0.14)
    x = [100 * f for f in FRACTIONS]
    ends = []
    for key, lab, col in SERIES:
        V = np.array([[r[key] for r in res[f]] for f in FRACTIONS])     # (frac, seed)
        m = V.mean(1)
        ax.fill_between(x, V.min(1), V.max(1), color=col, alpha=0.12, lw=0)
        ax.plot(x, m, color=col, lw=3, marker="o", ms=11, mec="white", mew=2, label=lab, zorder=3)
        ends.append((m[-1], lab, col))
    for y_lab, (m_end, lab, col) in zip(spread([e[0] for e in ends]), ends):
        ax.text(x[-1] + 2.5, y_lab, f"{lab}  {100 * m_end:.1f}%", color=TEXT, va="center",
                fontsize=20, fontweight="bold")
    ax.set_xticks(x, [f"{p:.0f}%\n({n_train[f]} зураг)" for p, f in zip(x, FRACTIONS)], fontsize=20)
    ax.set_xlim(20, 105)
    ax.set_ylim(0.6, 1.0)
    ax.set_yticks(np.arange(0.6, 1.01, 0.1), [f"{v:.0f}%" for v in np.arange(60, 101, 10)],
                  color=TEXT2, fontsize=20)
    ax.set_xlabel("Сургалтын өгөгдлийн хэмжээ (train-ийн хувь)", fontsize=22)
    ax.grid(axis="y", color=GRID)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(length=0)
    ax.legend(loc="lower right", frameon=False, fontsize=20)
    fig.suptitle("Сургалтын муруй (learning curve)", fontsize=34, fontweight="bold", x=0.02, ha="left")
    fig.text(0.02, 0.87, f"Group split · ижил test (≈{n_test} зураг) · 3 seed-ийн дундаж, сүүдэр = хамгийн бага–их"
             f" · T = {T}", fontsize=20, color=TEXT2)
    fig.text(0.02, 0.025, "Тэнхлэг 60%-иас эхэлнэ.", fontsize=16, color=TEXT2)
    os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
    fig.savefig(OUT_FILE, dpi=120, facecolor="white")
    plt.close(fig)
    print(f"\n-> {OUT_FILE}")


def main():
    d = np.load(FEATURES_FILE)
    X, Xf, y = d["X"], d["X_flip"], d["y"]
    pack = joblib.load(MODEL_FILE)
    C, T = pack["C"], pack["threshold"]
    groups = make_groups(X)
    print(f"{len(y)} зураг, {groups.max() + 1} бүлэг, C = {C}, T = {T}, seed = {SEEDS}")
    res, n_train, n_test = run(X, Xf, y, groups, C, T)
    print_table(res, n_train)
    plot(res, n_train, T, n_test)


if __name__ == "__main__":
    main()
