"""
unknown_eval.py — unknown_test/ (сургалтад ороогүй зүйл) дээр загвар хэрхэн ажиллахыг 3 бүлгээр хэмжинэ.

Зураг бүрт (live.py-тай ИЖИЛ дүрэм):
  * Татгалзсан  = decide_label() -> "unknown"  (argmax = other, эсвэл max p < UNKNOWN_P, эсвэл s_k < босго)
  * Худал дохио = P(аюул) = p_wolf + p_bear + p_snow_leopard ≥ T

Ажиллуулах:
  python tools/unknown_eval.py before          -> unknown_eval_before.json + presentation/unknown_test_before.png
  python tools/unknown_eval.py after           -> unknown_eval_after.json  + presentation/unknown_test_after.png
                                            (after нь before-тэй ИЖИЛ зургууд дээр харьцуулна)
Бүлэг, амьтны нэрийг unknown_test/unknown_list.csv-ээс уншина.
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # animal_guard/
sys.path.insert(0, ROOT); os.chdir(ROOT)   # common.py-г олж, dataset/ зэрэг замыг root-оос уншина
import csv
import json
import os
import sys
import joblib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import (MODEL_FILE, UNKNOWN_TEST_DIR, load_backbone, embed_batch, read_image,
                    decide_label, danger_prob)

UNKNOWN_P = 0.5                    # live.py-тай ижил
LIST_FILE = os.path.join(UNKNOWN_TEST_DIR, "unknown_list.csv")
GROUPS = ["бодит орчин", "хэцүү", "хялбар"]
GROUP_TITLE = {"бодит орчин": "Бодит орчин", "хэцүү": "Хэцүү", "хялбар": "Хялбар"}
OUT_DIR = "presentation"
REJ, FA = "#257de0", "#f47230"     # татгалзсан (сайн) = цэнхэр, худал дохио (муу) = улбар шар
BEFORE, AFTER = "#9c9c9c", "#257de0"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"


# ------------------------------- Хэмжилт ------------------------------------
def evaluate():
    """-> зураг бүрийн dict: file, animal, mn, group, rejected, alarm, pred."""
    pack = joblib.load(MODEL_FILE)
    clf, T = pack["clf"], pack["threshold"]
    cls = list(clf.classes_)
    C, thr = np.array(pack["centroids"]), np.array(pack["sim_thr"])
    with open(LIST_FILE, encoding="utf-8-sig") as fh:
        rows = [r for r in csv.DictReader(fh) if os.path.exists(os.path.join(UNKNOWN_TEST_DIR, r["file"]))]
    X = embed_batch(load_backbone(), [read_image(os.path.join(UNKNOWN_TEST_DIR, r["file"])) for r in rows])
    P = clf.predict_proba(X.astype(np.float64))
    out = []
    for r, p, x in zip(rows, P, X):
        name, _ = decide_label(p, x, cls, C, thr, UNKNOWN_P)
        out.append({"file": r["file"], "animal": r["animal"], "mn": r["mn"], "group": r["group"],
                    "rejected": name == "unknown", "alarm": bool(danger_prob(p[None], cls)[0] >= T),
                    "pred": cls[int(np.argmax(p))]})
    return out, float(T)


def summary(items, files=None):
    """Бүлэг бүрийн (n, татгалзсан тоо, дохио тоо); files өгвөл зөвхөн тэр зургууд."""
    sel = [i for i in items if files is None or i["file"] in files]
    res = {}
    for g in GROUPS + ["Нийт"]:
        s = [i for i in sel if g == "Нийт" or i["group"] == g]
        res[g] = (len(s), sum(i["rejected"] for i in s), sum(i["alarm"] for i in s))
    return res


def pct(k, n):
    return 100.0 * k / n if n else 0.0


def print_table(title, res):
    print(f"\n{title}\n{'бүлэг':<14}{'n':>4}  {'татгалзсан':>14}  {'худал дохио':>14}")
    for g, (n, r, a) in res.items():
        print(f"{g:<14}{n:>4}  {r:>4} ({pct(r, n):>3.0f}%)    {a:>4} ({pct(a, n):>3.0f}%)")


# -------------------------------- Графикууд ---------------------------------
def style():
    plt.rcParams.update({"font.family": ["Arial", "Segoe UI", "DejaVu Sans"], "font.size": 22,
                         "text.color": TEXT, "xtick.color": TEXT, "ytick.color": TEXT2})


def clean(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(length=0)
    ax.grid(axis="y", color=GRID, zorder=0)
    ax.set_ylim(0, 110)
    ax.set_yticks(range(0, 101, 25), [f"{v}%" for v in range(0, 101, 25)])


def bar_labels(ax, bars, vals, counts, bold=True):
    for b, v, (k, n) in zip(bars, vals, counts):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.0f}%\n({k}/{n})", ha="center", va="bottom",
                fontsize=19, fontweight="bold" if bold else "normal", color=TEXT)


def bar_labels_compact(ax, bars, vals, counts, bold=True):
    """Нарийн баганад: хувь нь дээр, (k/n) нь баганын дотор (давхцахгүй)."""
    for b, v, (k, n) in zip(bars, vals, counts):
        cx = b.get_x() + b.get_width() / 2
        ax.text(cx, v + 1.5, f"{v:.0f}%", ha="center", va="bottom", fontsize=19,
                fontweight="bold" if bold else "normal", color=TEXT)
        if v >= 10:
            ax.text(cx, v - 2, f"{k}/{n}", ha="center", va="top", fontsize=15, color="white")


def xticks(res):
    return [f"{GROUP_TITLE.get(g, g)}\n({res[g][0]} зураг)" for g in res]


def plot_single(res, T, path):
    """Нэг загварын 3 бүлэг + нийт: татгалзсан % ба худал дохио %."""
    style()
    fig, ax = plt.subplots(figsize=(16, 9))
    fig.subplots_adjust(left=0.07, right=0.98, top=0.78, bottom=0.15)
    x, w = np.arange(len(res)), 0.36
    for off, idx, col, lab in [(-w / 2 - 0.01, 1, REJ, "Тодорхойгүй гэж татгалзсан (их = сайн)"),
                               (w / 2 + 0.01, 2, FA, "Худал аюулын дохио (бага = сайн)")]:
        vals = [pct(v[idx], v[0]) for v in res.values()]
        bars = ax.bar(x + off, vals, w, color=col, label=lab, zorder=2)
        bar_labels(ax, bars, vals, [(v[idx], v[0]) for v in res.values()])
    ax.set_xticks(x, xticks(res))
    clean(ax)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, fontsize=20)
    fig.suptitle("Танихгүй амьтад (unknown_test) — өмнө", fontsize=34, fontweight="bold", x=0.02, ha="left")
    fig.text(0.02, 0.875, f"Сургалтад ороогүй {res['Нийт'][0]} зураг · live.py-ийн дүрэм · T = {T}",
             fontsize=20, color=TEXT2)
    fig.savefig(path, dpi=120, facecolor="white")
    plt.close(fig)


def plot_compare(res_b, res_a, T_b, T_a, n_removed, path):
    """Хуучин ↔ шинэ, ИЖИЛ зургууд дээр: 2 жижиг график (татгалзсан, худал дохио)."""
    style()
    fig, axes = plt.subplots(1, 2, figsize=(16, 9))
    fig.subplots_adjust(left=0.06, right=0.99, top=0.74, bottom=0.15, wspace=0.12)
    x, w = np.arange(len(res_b)), 0.38
    for ax, idx, title in [(axes[0], 1, "Тодорхойгүй гэж татгалзсан (их = сайн)"),
                           (axes[1], 2, "Худал аюулын дохио (бага = сайн)")]:
        for off, res, col, bold in [(-w / 2 - 0.01, res_b, BEFORE, False), (w / 2 + 0.01, res_a, AFTER, True)]:
            vals = [pct(v[idx], v[0]) for v in res.values()]
            bars = ax.bar(x + off, vals, w, color=col, zorder=2)
            bar_labels_compact(ax, bars, vals, [(v[idx], v[0]) for v in res.values()], bold)
        ax.set_xticks(x, xticks(res_b), fontsize=18)
        ax.set_title(title, fontsize=22, fontweight="bold", loc="left", pad=12)
        clean(ax)
    handles = [plt.Rectangle((0, 0), 1, 1, color=BEFORE), plt.Rectangle((0, 0), 1, 1, color=AFTER)]
    fig.legend(handles, [f"Өмнө: other = хүн, эд зүйл (T = {T_b})", f"Дараа: other + муур, тахиа (T = {T_a})"],
               loc="upper center", bbox_to_anchor=(0.5, 0.86), ncol=2, frameon=False, fontsize=20)
    fig.suptitle("Танихгүй амьтад: өмнө ↔ дараа", fontsize=34, fontweight="bold", x=0.02, ha="left")
    fig.text(0.02, 0.905, f"Ижил {res_b['Нийт'][0]} зураг дээр · муур, тахиа ({n_removed}) сургалтад орсон тул хассан",
             fontsize=20, color=TEXT2)
    fig.savefig(path, dpi=120, facecolor="white")
    plt.close(fig)


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else "before"
    items, T = evaluate()
    with open(f"unknown_eval_{stage}.json", "w", encoding="utf-8") as fh:
        json.dump({"T": T, "items": items}, fh, ensure_ascii=False, indent=1)
    os.makedirs(OUT_DIR, exist_ok=True)
    res = summary(items)
    print_table(f"{stage}: бүх {len(items)} зураг", res)
    if stage == "before":
        plot_single(res, T, os.path.join(OUT_DIR, "unknown_test_before.png"))
        print(f"-> {OUT_DIR}/unknown_test_before.png")
        return
    with open("unknown_eval_before.json", encoding="utf-8") as fh:
        before = json.load(fh)
    files = {i["file"] for i in items}                       # одоо unknown_test-д үлдсэн зургууд
    res_b = summary(before["items"], files)
    print_table(f"before: ижил {len(files)} зураг", res_b)
    n_removed = len(before["items"]) - len(files)
    plot_compare(res_b, res, before["T"], T, n_removed, os.path.join(OUT_DIR, f"unknown_test_{stage}.png"))
    print(f"-> {OUT_DIR}/unknown_test_{stage}.png")


if __name__ == "__main__":
    main()
