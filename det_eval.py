"""
det_eval.py — live_det.py-ийн детекторыг камергүй хэмжих: ROI (live.py) ↔ детектор + CNN.

Test = train.py-ийн ИЖИЛ group test (model.pkl эдгээр зургийг сураагүй).
Горим:
    ойр      — эх зураг (амьтан кадрыг дүүргэнэ). ROI = бүтэн зураг (train.py-ийн test-тэй ижил).
    хол 35%  — зургийг 1280×720 саарал дэвсгэрт өндрийн 35% болгож санамсаргүй байрлалд тавина (симуляц).
    хол 20%  — мөн адил, 20% (илүү хол).  Хол горимд ROI = live.py-ийн төвийн шар хайрцаг.
Детектор хүрээ олохгүй бол ROI руу буцна (live_det.py-тэй ижил).
Зургийн шийдвэр: таамаг = итгэл хамгийн их хүрээний argmax анги; дохио = хүрээнүүдийн max P(аюул) ≥ T.

Хэмжүүр: детектор хүрээ олсон хувь (анги тус бүр), accuracy, аюултай recall, чонын recall,
         FA (6 аюулгүй амьтан), other-д дохио, детектор/CNN-ийн мс -> FPS.
Ажиллуулах:  python det_eval.py            (2 детектор)
             python det_eval.py ssdlite    (нэг)
             python det_eval.py plot       (det_eval_results.json -> presentation/detector_far.png)
"""
import json
import sys
import time
import cv2
import joblib
import numpy as np
from common import (FEATURES_FILE, MODEL_FILE, CLASS_NAMES, DANGER, OTHER, MN_NAME,
                    load_backbone, read_image)
from train import make_groups, group_folds, TEST_SIZE
from live import roi_box
from live_det import load_detector, detect, square_crop, classify

DETECTORS = ["ssdlite", "frcnn"]
MODES = [("ойр", None), ("хол 35%", 0.35), ("хол 20%", 0.20)]
CANVAS_W, CANVAS_H, BG = 1280, 720, 114      # хол горимын дэвсгэр (саарал)
SEED = 0
OUT_FILE = "det_eval_results.json"


def test_paths():
    """train.py-тэй яг ижил group test хуваалт -> (замууд, жинхэнэ анги)."""
    d = np.load(FEATURES_FILE)
    X, y, paths = d["X"].astype(np.float64), d["y"], d["paths"]
    _, te = next(group_folds(X, y, make_groups(X), round(1 / TEST_SIZE)))
    return list(paths[te]), list(y[te])


def far_frame(img, frac, rng):
    """Зургийг өндрийн frac болгож саарал 1280×720 кадрын санамсаргүй газар тавина (хол амьтны симуляц)."""
    h, w = img.shape[:2]
    nh = int(CANVAS_H * frac)
    nw = min(int(w * nh / h), CANVAS_W)
    small = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
    canvas = np.full((CANVAS_H, CANVAS_W, 3), BG, np.uint8)
    x0, y0 = rng.integers(0, CANVAS_W - nw + 1), rng.integers(0, CANVAS_H - nh + 1)
    canvas[y0:y0 + nh, x0:x0 + nw] = small
    return canvas


def roi_crop(frame, frac):
    if frac is None:
        return frame                                        # ойр: бүтэн зураг
    b = roi_box(frame, True)
    return frame[b[1]:b[3], b[0]:b[2]]


def metrics(rows, T, classes):
    """rows = [(жинхэнэ, argmax анги, P(аюул), олсон эсэх)] -> хэмжүүрүүд."""
    y = np.array([r[0] for r in rows])
    pred = np.array([r[1] for r in rows])
    pd = np.array([r[2] for r in rows])
    found = np.array([r[3] for r in rows])
    dang = np.isin(y, list(DANGER))
    safe = np.isin(y, [c for c in CLASS_NAMES if c not in DANGER])
    wolf = y == "wolf"
    m = {"acc": float(np.mean(pred == y)),
         "danger_recall": float(np.mean(pd[dang] >= T)),
         "wolf_recall": float(np.mean(pred[wolf] == "wolf")), "wolf_n": int(wolf.sum()),
         "fa": float(np.mean(pd[safe] >= T)), "fa_n": int(safe.sum()),
         "other_alarm": float(np.mean(pd[y == OTHER] >= T)) if OTHER in y else None,
         "found": float(np.mean(found)),
         "found_by_class": {c: float(np.mean(found[y == c])) for c in classes if np.any(y == c)}}
    return m


def run(paths, ys, model, clf, cents, sim_thr, T, det_name=None):
    """Нэг pipeline (det_name = None бол ROI) бүх горимоор. -> {горим: хэмжүүр}"""
    classes = list(clf.classes_)
    det = load_detector(det_name) if det_name else None
    imgs = [read_image(p) for p in paths]
    res = {}
    for mode, frac in MODES:
        rng = np.random.default_rng(SEED)                   # горим бүрт ИЖИЛ байрлал (pipeline-ууд харьцуулагдана)
        rows, t_det, t_cnn = [], [], []
        for img, y in zip(imgs, ys):
            frame = img if frac is None else far_frame(img, frac, rng)
            t0 = time.time()
            boxes = detect(det, frame) if det else []
            t1 = time.time()
            crops = [square_crop(frame, b) for b in boxes] or [roi_crop(frame, frac)]
            preds = classify(model, clf, crops, cents, sim_thr)
            t2 = time.time()
            top = preds[0]                                  # итгэл хамгийн их хүрээ (эсвэл ROI)
            rows.append((y, classes[int(np.argmax(top[1]))], max(p[2] for p in preds), bool(boxes)))
            t_det.append(t1 - t0)
            t_cnn.append(t2 - t1)
        m = metrics(rows, T, classes)
        m["det_ms"], m["cnn_ms"] = 1000 * float(np.mean(t_det)), 1000 * float(np.mean(t_cnn))
        res[mode] = m
        print(f"  {det_name or 'ROI':<8} {mode:<8} acc {m['acc']:.3f}  аюул recall {m['danger_recall']:.3f}  "
              f"чоно {m['wolf_recall']:.3f}  FA {m['fa']:.3f}  олсон {m['found']:.2f}  "
              f"дет {m['det_ms']:.0f} мс  CNN {m['cnn_ms']:.0f} мс", flush=True)
    return res


def print_tables(allres):
    names = list(allres)
    for mode, _ in MODES:
        print(f"\n### {mode}")
        print("| Pipeline | Accuracy | Аюултай recall | Чонын recall | FA (аюулгүй) | other-д дохио | Хүрээ олсон | "
              "Детектор мс | CNN мс | FPS (дет+CNN) |")
        print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for n in names:
            m = allres[n][mode]
            ms = m["det_ms"] + m["cnn_ms"]
            oa = "—" if m["other_alarm"] is None else f"{m['other_alarm']:.3f}"
            print(f"| {n} | {m['acc']:.3f} | {m['danger_recall']:.3f} | {m['wolf_recall']:.3f} "
                  f"({round(m['wolf_recall'] * m['wolf_n'])}/{m['wolf_n']}) | {m['fa']:.3f} | {oa} | "
                  f"{m['found']:.2f} | {m['det_ms']:.0f} | {m['cnn_ms']:.0f} | {1000 / ms:.1f} |")
    dets = [n for n in names if n != "ROI"]
    if dets:
        print("\n### Детектор хүрээ олсон хувь, анги тус бүр")
        cols = [(d, mode) for d in dets for mode, _ in MODES]
        print("| Анги | " + " | ".join(f"{d} {mode}" for d, mode in cols) + " |")
        print("| --- |" + " --- |" * len(cols))
        for c in allres[dets[0]][MODES[0][0]]["found_by_class"]:
            vals = [f"{allres[d][mode]['found_by_class'][c]:.2f}" for d, mode in cols]
            print(f"| {MN_NAME[c]} | " + " | ".join(vals) + " |")


def plot_far(det="frcnn", path="presentation/detector_far.png"):
    """PPT-ийн график: 3 горим × (шар хүрээ ↔ детектор), чонын ба аюултай recall. Тоо = OUT_FILE."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from make_figures import SIZE, DPI, BEFORE, AFTER, TEXT, TEXT2, GRID, clean_axes   # ижил хэв маяг
    with open(OUT_FILE, encoding="utf-8") as f:
        res = json.load(f)
    modes = [m for m, _ in MODES]
    x, w = np.arange(len(modes)), 0.36
    fig, axes = plt.subplots(1, 2, figsize=SIZE, sharey=True)
    for ax, key, title in zip(axes, ["wolf_recall", "danger_recall"], ["Чонын recall", "Аюултай recall"]):
        for off, name, col, lab in [(-w / 2, "ROI", BEFORE, "Шар хүрээ (live.py)"),
                                    (w / 2, det, AFTER, "FasterRCNN детектор + CNN")]:
            vals = [res[name][m][key] for m in modes]
            bars = ax.bar(x + off, vals, w - 0.02, color=col, label=lab, zorder=2)
            for b, v in zip(bars, vals):
                ax.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{100 * v:.0f}%",
                        ha="center", va="bottom", fontsize=22, fontweight="bold", color=TEXT)
        ax.set_title(title, fontsize=28, loc="left", pad=16)
        ax.set_xticks(x, modes)
        ax.set_ylim(0, 1.08)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0], ["0%", "25%", "50%", "75%", "100%"], color=TEXT2)
        ax.grid(axis="y", color=GRID, zorder=0)
        clean_axes(ax)
    handles, labels = axes[0].get_legend_handles_labels()       # legend графикийн гадна (баганатай давхцахгүй)
    fig.legend(handles, labels, frameon=False, ncol=2, loc="upper left", bbox_to_anchor=(0.012, 0.865))
    n_wolf = res["ROI"][modes[0]]["wolf_n"]
    fig.suptitle("Ойр ба хол амьтан: шар хүрээ ↔ FasterRCNN детектор", x=0.02, ha="left",
                 fontsize=34, fontweight="bold")
    fig.text(0.02, 0.875, f"Ижил test 390 зураг (чоно {n_wolf}), босго T = 0.45", fontsize=22, color=TEXT2)
    fig.text(0.02, 0.03, "Хол горим = симуляц (саарал дэвсгэр): зургийг кадрын өндрийн 35% / 20% болгож "
             "1280×720 кадрт тавьсан.", fontsize=18, color=TEXT2)
    fig.subplots_adjust(left=0.05, right=0.98, top=0.70, bottom=0.12, wspace=0.08)
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    print("  ->", path)


def main():
    if sys.argv[1:] == ["plot"]:                    # python det_eval.py plot — зөвхөн график (хэмжилтгүй)
        return plot_far()
    dets = sys.argv[1:] or DETECTORS
    pack = joblib.load(MODEL_FILE)
    clf, T = pack["clf"], pack["threshold"]
    cents, sim_thr = pack.get("centroids"), pack.get("sim_thr")
    model = load_backbone(pack["backbone"])
    paths, ys = test_paths()
    print(f"Test: {len(paths)} зураг, T = {T}, детектор: {', '.join(dets)}")
    allres = {"ROI": run(paths, ys, model, clf, cents, sim_thr, T)}
    for d in dets:
        allres[d] = run(paths, ys, model, clf, cents, sim_thr, T, d)
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(allres, f, ensure_ascii=False, indent=1)
    print_tables(allres)


if __name__ == "__main__":
    main()
