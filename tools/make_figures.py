"""
make_figures.py — PPT-д зориулсан графикуудыг presentation/ хавтаст PNG болгож хадгална.

Цагаан дэвсгэр, том үсэг, Монгол гарчиг. 16:9 (1920×1080 пиксел).
  1) confusion_matrix_mn.png — одоогийн загварын будлиантай матриц (group split test)
  2) compare_test.png        — өмнө ↔ дараа: нэг test дээрх үзүүлэлтүүд
  3) compare_cv.png          — өмнө ↔ дараа: бүх зураг 5-fold, 3 seed дундаж (найдвартай)
  4) dataset_before_after.png — анги бүрийн зургийн тоо: цэвэрлэхээс өмнө ↔ дараа

Тоо: (1) нь model.pkl + features.npz-ээс шууд бодно. (2)–(4) нь results_log.md-д бичсэн,
скриптийн гаралтаас авсан утгууд (2026-12-09).
Ажиллуулах: python tools/make_figures.py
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
from sklearn.metrics import confusion_matrix
from common import FEATURES_FILE, MODEL_FILE, CLASS_NAMES, MN_NAME, DANGER, OTHER
from train import make_groups, group_folds, TEST_SIZE

OUT_DIR = "presentation"
SIZE, DPI = (16, 9), 120                 # 16×9 инч × 120 = 1920×1080
BEFORE, AFTER = "#9c9c9c", "#257de0"     # өмнө = саарал, дараа = цэнхэр (онцлох)
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
DANGER_RED = "#c62828"

plt.rcParams.update({
    "font.family": ["Arial", "Segoe UI", "DejaVu Sans"],
    "font.size": 22, "axes.titlesize": 34, "axes.titleweight": "bold",
    "axes.labelsize": 24, "xtick.labelsize": 22, "ytick.labelsize": 22, "legend.fontsize": 22,
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
    "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT, "ytick.color": TEXT,
    "axes.edgecolor": GRID,
})

# results_log.md-ээс (скриптийн гаралт)
TEST_METRICS = ["Accuracy\n(9 анги)", "Бүсийн\naccuracy", "Аюултай\nrecall", "Чонын\nrecall"]
TEST_BEFORE = [0.885, 0.986, 0.974, 0.95]    # 1784 зураг, энгийн хуваалт, test 357
TEST_AFTER = [0.865, 0.965, 0.902, 0.84]     # 1708 зураг, group split, test 341
CV_METRICS = ["Accuracy\n(9 анги)", "Чонын\nrecall", "Аюултай recall\n(T = 0.45)", "Аюултай recall\n(T = 0.6)"]
CV_BEFORE = [0.890, 0.927, 0.968, 0.956]     # энгийн 5-fold, 3 seed дундаж
CV_AFTER = [0.889, 0.929, 0.952, 0.939]      # group 5-fold, 3 seed дундаж
DS_BEFORE = {"horse": 201, "cattle": 200, "sheep": 200, "goat": 200, "camel": 200, "dog": 200,
             "wolf": 200, "bear": 200, "snow_leopard": 200}
DS_BEFORE[OTHER] = 0                         # "Тодорхойгүй" анги өмнө байгаагүй
DS_AFTER = {**DS_BEFORE, "wolf": 183, "bear": 124, OTHER: 250}
DS_CLASSES = CLASS_NAMES + [OTHER]


def mn(c):
    return MN_NAME[c]


def clean_axes(ax):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)


def save(fig, name):
    path = os.path.join(OUT_DIR, name)
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    print("  ->", path)


# ------------------------------- 1) Confusion -------------------------------
def fig_confusion():
    d = np.load(FEATURES_FILE)
    X, y = d["X"], d["y"]
    pack = joblib.load(MODEL_FILE)
    tr, te = next(group_folds(X, y, make_groups(X), round(1 / TEST_SIZE)))   # train.py-тэй ижил test
    pred = pack["clf"].predict(X[te])
    labels_en = CLASS_NAMES + ([OTHER] if OTHER in set(y) else [])
    cm = confusion_matrix(y[te], pred, labels=labels_en)
    acc = np.trace(cm) / cm.sum()
    rate = cm / cm.sum(axis=1, keepdims=True)              # мөр бүр = жинхэнэ ангийн хувь

    fig, ax = plt.subplots(figsize=SIZE)
    fig.subplots_adjust(left=0.2, right=0.97, top=0.86, bottom=0.17)
    ax.imshow(rate, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    for i in range(len(labels_en)):
        for j in range(len(labels_en)):
            if cm[i, j]:
                ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=22,
                        color="white" if rate[i, j] > 0.5 else TEXT,
                        fontweight="bold" if i == j else "normal")
    labels = [mn(c) for c in labels_en]
    ax.set_xticks(range(len(labels)), labels, rotation=30, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    for t in ax.get_xticklabels() + ax.get_yticklabels():   # аюултай анги = улаан
        if t.get_text() in {mn(c) for c in DANGER}:
            t.set_color(DANGER_RED)
            t.set_fontweight("bold")
    ax.set_xlabel("Загварын таамаг")
    ax.set_ylabel("Жинхэнэ анги")
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.suptitle("Будлиантай матриц (confusion matrix)", fontsize=34, fontweight="bold", x=0.02, ha="left")
    fig.text(0.02, 0.895, f"Test {cm.sum()} зураг, group split · Accuracy {acc:.1%} · "
             "улаан = аюултай анги", fontsize=22, color=TEXT2)
    save(fig, "confusion_matrix_mn.png")


# ------------------------------ 2), 3) Өмнө ↔ дараа -------------------------
def fig_compare(metrics, before, after, lab_b, lab_a, title, subtitle, name):
    fig, ax = plt.subplots(figsize=SIZE)
    fig.subplots_adjust(left=0.06, right=0.98, top=0.78, bottom=0.17)
    x, w = np.arange(len(metrics)), 0.36
    for off, vals, col, lab in [(-w / 2 - 0.01, before, BEFORE, lab_b), (w / 2 + 0.01, after, AFTER, lab_a)]:
        bars = ax.bar(x + off, vals, w, color=col, label=lab, zorder=2)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.012, f"{100 * v:.1f}%", ha="center",
                    va="bottom", fontsize=24, fontweight="bold", color=TEXT)
    ax.set_xticks(x, metrics)
    ax.set_ylim(0.5, 1.06)
    ax.set_yticks([0.5, 0.6, 0.7, 0.8, 0.9, 1.0], ["50%", "60%", "70%", "80%", "90%", "100%"], color=TEXT2)
    ax.grid(axis="y", color=GRID, zorder=0)
    clean_axes(ax)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False)
    fig.suptitle(title, fontsize=34, fontweight="bold", x=0.02, ha="left")
    fig.text(0.02, 0.875, subtitle, fontsize=22, color=TEXT2)
    fig.text(0.02, 0.03, "Тэнхлэг 50%-иас эхэлнэ.", fontsize=18, color=TEXT2)
    save(fig, name)


# ------------------------------ 4) Dataset ----------------------------------
def fig_dataset():
    fig, ax = plt.subplots(figsize=SIZE)
    fig.subplots_adjust(left=0.06, right=0.98, top=0.78, bottom=0.17)
    x, w = np.arange(len(DS_CLASSES)), 0.38
    b = [DS_BEFORE[c] for c in DS_CLASSES]
    a = [DS_AFTER[c] for c in DS_CLASSES]
    ax.bar(x - w / 2 - 0.01, b, w, color=BEFORE, label=f"Өмнө ({sum(b)} зураг)", zorder=2)
    ax.bar(x + w / 2 + 0.01, a, w, color=AFTER, label=f"Дараа ({sum(a)} зураг)", zorder=2)
    for i, c in enumerate(DS_CLASSES):
        if DS_BEFORE[c] != DS_AFTER[c]:                     # өөрчлөгдсөн ангид л тоо бичнэ
            ax.text(i + w / 2, DS_AFTER[c] + 4, DS_AFTER[c], ha="center", va="bottom",
                    fontsize=24, fontweight="bold")
            ax.text(i - w / 2, DS_BEFORE[c] + 4, DS_BEFORE[c], ha="center", va="bottom",
                    fontsize=20, color=TEXT2)
    ax.set_xticks(x, [mn(c) for c in DS_CLASSES], fontsize=19)
    for t, c in zip(ax.get_xticklabels(), DS_CLASSES):
        if c in DANGER:
            t.set_color(DANGER_RED)
            t.set_fontweight("bold")
    ax.set_ylim(0, max(DS_AFTER.values()) * 1.12)
    ax.set_yticks(range(0, 251, 50), [str(v) for v in range(0, 251, 50)], color=TEXT2)
    ax.grid(axis="y", color=GRID, zorder=0)
    clean_axes(ax)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False)
    fig.suptitle("Dataset цэвэрлэгээ: анги бүрийн зураг", fontsize=34, fontweight="bold", x=0.02, ha="left")
    fig.text(0.02, 0.875, "Чоно −17 буруу/давхардсан · Баавгай −76 хуулбар · "
             "Тодорхойгүй +250 (хүн, эд зүйл, муур, тахиа)", fontsize=20, color=TEXT2)
    save(fig, "dataset_before_after.png")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    print("Графикууд:")
    fig_confusion()
    fig_compare(TEST_METRICS, TEST_BEFORE, TEST_AFTER,
                "Өмнө: энгийн хуваалт, test 357", "Дараа: group split, test 341",
                "Өмнө ↔ дараа: нэг test дээрх үр дүн",
                "Дараа нь хуулбаргүй, шударга test · Нэг test-д 37 л чоно → 1 зураг = 2.7%",
                "compare_test.png")
    fig_compare(CV_METRICS, CV_BEFORE, CV_AFTER,
                "Өмнө: энгийн 5-fold", "Дараа: group 5-fold",
                "Өмнө ↔ дараа: бүх 1708 зураг, 5-fold (найдвартай)",
                "Зураг бүр нэг удаа test болно · 3 seed-ийн дундаж · Чонын recall ≈ 93% хэвээр",
                "compare_cv.png")
    fig_dataset()


if __name__ == "__main__":
    main()
