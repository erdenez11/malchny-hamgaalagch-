"""
live_det.py — ДЕТЕКТОР + манай CNN → LR: хол, хөдөлгөөнтэй, олон амьтан таних ТУРШИЛТ.

live.py кадрын НЭГ хайрцгийг ангилдаг. Энд эхлээд бэлэн COCO детектор амьтан ХААНА байгааг олно:
    кадр -> детектор (SSDlite320 эсвэл FasterRCNN-320, torchvision, COCO дээр сурсан)
         -> амьтны хүрээ (bird, cat, dog, horse, sheep, cow, elephant, bear, zebra, giraffe; score ≥ DET_SCORE)
         -> хүрээ бүрийг дөрвөлжин тайрна -> CNN -> x -> p = softmax(W·x + b) -> анги, P(аюултай)
    Аль нэг хүрээний P(аюултай) ≥ T  ->  ДОХИО (live.py-тэй ижил гистерезис, дуу, alerts/ зураг)
    Детектор юу ч олохгүй бол live.py-ийн шар төв хүрээг ангилна.
Детекторын ангийг (dog, sheep ...) таамаг болгож АШИГЛАХГҮЙ — зөвхөн "энд амьтан байна" гэдгийг авна.
COCO-д чоно, ямаа, тэмээ, ирвэс байхгүй: тэднийг dog / sheep / cow / cat гэж олох нь бидэнд хангалттай.

Excel бүртгэл live.py-ийн дүрмээр: анги CONFIRM_N удаа дараалан гарвал +1 ("шинээр илэрсэн"),
COOLDOWN сек ангиар; батлагдаагүй ч P(аюултай) ≥ T бол тоолохгүйгээр бичнэ. 3 чоно = 1 бүртгэл (ангиар).

Товч:  Q = гарах,  D = детектор асаах/унтраах (шар ROI-той харьцуулах),  [ ] = босго T-г 0.05-аар
live.py, index.html-ийг ӨӨРЧЛӨХГҮЙ — тэдгээрийн тогтмол, функцийг импортолж дүрмийг ижил байлгана.
"""
import time
from collections import deque
import cv2
import joblib
import numpy as np
from common import (MODEL_FILE, CLASS_NAMES, DANGER, MN_NAME, load_backbone, embed_batch,
                    danger_prob, decide_label, put_texts, open_camera)
from excel_io import log_detection, require_template
from live import (COOLDOWN, CONFIRM_N, HYSTERESIS, UNKNOWN_P, BEEP_EVERY, MIN_BRIGHT, MIN_SHARP,
                  beep, save_alert, roi_box, image_quality)

VIDEO_SOURCE = 0       # 0 = камер;  "video.mp4" = бичлэг дээр турших
DETECTOR = "frcnn"     # "frcnn" = FasterRCNN MobileNetV3-320 (det_eval: хол амьтанд сайн);  "ssdlite" = SSDlite320
DET_SCORE = 0.3        # детекторын итгэл үүнээс бага хүрээг хаяна
DET_EVERY = 3          # хэдэн кадр тутам детектор + CNN ажиллуулах (хооронд сүүлийн хүрээг зурна)
MAX_BOXES = 5          # нэг кадрт хамгийн ихдээ хэдэн хүрээ ангилах (хурдны төлөө)
BOX_MARGIN = 1.3       # хүрээнээс 30% том дөрвөлжин тайрна (сургалтын зураг шиг дэвсгэртэй)
MIN_BOX = 24           # үүнээс жижиг (пиксел) хүрээг хаяна — CNN-д мэдээлэл хэт бага
NMS_IOU = 0.5          # нэг амьтныг 2 өөр COCO ангиар (dog + sheep) олсон давхар хүрээг нэгтгэх
TTA = False            # эх + тольдсон тайралт (2 дахин удаан); det_eval.py-аар хэмжиж шийднэ

COCO_ANIMALS = {"bird", "cat", "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe"}

OYU, SHUR, GRAY = (165, 191, 0), (97, 111, 255), (160, 160, 160)   # BGR: оюу = аюулгүй, шүр = аюултай
YELLOW, WHITE, RED = (0, 255, 255), (255, 255, 255), (0, 0, 255)


# ------------------------------- Детектор ----------------------------------
def load_detector(name=DETECTOR):
    """torchvision-ийн бэлэн COCO детектор -> (сүлжээ, амьтан ангийн дугаарууд). Жин анх татагдана."""
    from torchvision.models import detection as D
    if name == "ssdlite":
        w = D.SSDLite320_MobileNet_V3_Large_Weights.DEFAULT
        net = D.ssdlite320_mobilenet_v3_large(weights=w)
    elif name == "frcnn":
        w = D.FasterRCNN_MobileNet_V3_Large_320_FPN_Weights.DEFAULT
        net = D.fasterrcnn_mobilenet_v3_large_320_fpn(weights=w)
    else:
        raise SystemExit(f"DETECTOR = '{name}' буруу. ssdlite / frcnn")
    net.eval()
    ids = {i for i, c in enumerate(w.meta["categories"]) if c in COCO_ANIMALS}
    return net, ids


def detect(det, frame, score=DET_SCORE):
    """Кадр -> амьтны хүрээнүүд [(x0, y0, x1, y1, score), ...], итгэлээр буурахаар, ≤ MAX_BOXES."""
    import torch
    from torchvision.ops import nms
    net, ids = det
    t = torch.from_numpy(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).permute(2, 0, 1).float() / 255
    with torch.no_grad():
        out = net([t])[0]
    keep = (out["scores"] >= score) & torch.tensor([int(l) in ids for l in out["labels"]], dtype=torch.bool)
    boxes, scores = out["boxes"][keep], out["scores"][keep]
    big = ((boxes[:, 2] - boxes[:, 0]) >= MIN_BOX) & ((boxes[:, 3] - boxes[:, 1]) >= MIN_BOX)
    boxes, scores = boxes[big], scores[big]
    order = nms(boxes, scores, NMS_IOU)[:MAX_BOXES]           # ангиас үл хамааран давхар хүрээ хасна
    return [(*boxes[i].int().tolist(), float(scores[i])) for i in order]


def square_crop(frame, box, margin=BOX_MARGIN):
    """Хүрээний төвөөр margin дахин том дөрвөлжин тайрна (кадраас гарвал дотогш шахна)."""
    h, w = frame.shape[:2]
    x0, y0, x1, y1 = box[:4]
    s = int(min(max(x1 - x0, y1 - y0) * margin, min(h, w)))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    sx = int(np.clip(cx - s / 2, 0, w - s))
    sy = int(np.clip(cy - s / 2, 0, h - s))
    return frame[sy:sy + s, sx:sx + s]


# ------------------------------- Ангилал -----------------------------------
def classify(model, clf, crops, cents=None, sim_thr=None, tta=TTA):
    """
    Олон тайралтыг НЭГ batch-аар CNN -> LR.  Тайралт бүрт (нэр, p, P(аюултай)).
    нэр = 9 амьтны нэг эсвэл "unknown" (common.decide_label — live.py-тэй ижил дүрэм).
    """
    classes = list(clf.classes_)
    views = crops + ([cv2.flip(c, 1) for c in crops] if tta else [])
    xs = embed_batch(model, views)                            # ||x|| = 1
    P = clf.predict_proba(xs)                                 # p = softmax(W·x + b)
    n = len(crops)
    if tta:                                                   # эх ба тольдсоны дундаж
        P = (P[:n] + P[n:]) / 2
        xs = xs[:n] + xs[n:]
        xs = xs / np.linalg.norm(xs, axis=1, keepdims=True)
    out = []
    for p, x in zip(P, xs):
        name, _ = decide_label(p, x, classes, cents, sim_thr, UNKNOWN_P)
        out.append((name, p, float(danger_prob(p, classes))))
    return out


def quality_ok(crop):
    """live.py-ийн дүрэм: хэт харанхуй эсвэл бүдэг тайралтыг тоолохгүй."""
    bright, sharp = image_quality(crop)
    return bright >= MIN_BRIGHT and sharp >= MIN_SHARP


def danger_name(name, p, classes):
    """Дохионы бүртгэлд бичих аюултай анги: таамаг аюултай бол түүнийг, үгүй бол p нь хамгийн их махчин."""
    if name in DANGER:
        return name
    return max((c for c in classes if c in DANGER), key=lambda c: p[classes.index(c)])


# ------------------------------- Дэлгэц ------------------------------------
def box_color(name, pd, T):
    if pd >= T or name in DANGER:
        return SHUR
    return GRAY if name not in CLASS_NAMES else OYU


def draw(frame, results, alarm, T, fps, det_ms, cnn_ms, use_det):
    """results = [(хүрээ, нэр, p, P(аюул), шар_эсэх), ...]"""
    h, w = frame.shape[:2]
    texts = []
    for box, name, p, pd, fallback in results:
        x0, y0, x1, y1 = box[:4]
        c = YELLOW if fallback else box_color(name, pd, T)
        cv2.rectangle(frame, (x0, y0), (x1, y1), c, 3)
        label = "Тодорхойгүй" if name not in CLASS_NAMES else f"{MN_NAME[name]} {100 * p.max():.0f}%"
        texts.append((f"{label} · P(аюул) {100 * pd:.0f}%", (x0 + 4, max(y0 - 6, 22)), c, 22))
    top = frame[:70].copy()
    cv2.rectangle(top, (0, 0), (w, 70), (0, 0, 0), -1)
    frame[:70] = cv2.addWeighted(top, 0.7, frame[:70], 0.3, 0)
    if alarm:
        cv2.rectangle(frame, (0, 0), (w - 1, h - 1), RED, 10)
    n_det = sum(1 for r in results if not r[4])
    head = "АЮУЛТАЙ! ДОХИО" if alarm else ("Аюулгүй" if results else "...")
    mode = f"детектор {DETECTOR}: {n_det} хүрээ" if use_det else "детектор унтраалттай (шар ROI)"
    texts += [(head, (20, 42), RED if alarm else OYU, 34),
              (f"FPS {fps:.1f}   детектор {det_ms:.0f} мс   CNN {cnn_ms:.0f} мс   {mode}   T = {100 * T:.0f}%",
               (400, 42), WHITE, 20),
              ("Q=гарах  D=детектор  [ ]=T", (w - 300, h - 15), WHITE, 20)]
    put_texts(frame, texts)


# ------------------------------- Үндсэн ------------------------------------
def open_source(src=None):
    """src = None бол VIDEO_SOURCE-ийг ДУУДАХ мөчид уншина (тестээс файлаар солиход вэбкамер нээгдэхгүй)."""
    src = VIDEO_SOURCE if src is None else src
    if isinstance(src, str):
        cap = cv2.VideoCapture(src)
        if not cap.isOpened():
            raise SystemExit(f"Бичлэг нээгдсэнгүй: {src}")
        return cap
    return open_camera(src)


def main():
    require_template(["log", "toollogo"])
    pack = joblib.load(MODEL_FILE)
    clf, T = pack["clf"], pack["threshold"]
    classes = list(clf.classes_)
    cents, sim_thr = pack.get("centroids"), pack.get("sim_thr")
    model = load_backbone(pack["backbone"])
    det = load_detector()
    print(f"Загвар: {len(classes)} анги, T = {T};  детектор = {DETECTOR}, score ≥ {DET_SCORE}")

    cap = open_source()
    results, recent = [], deque(maxlen=CONFIRM_N)       # recent: сүүлийн N удаагийн ангийн олонлог
    alarm, use_det, frame_no = False, True, 0
    last_seen, hidden_seen, last_beep = {}, {}, 0.0
    fps, det_ms, cnn_ms, stamps = 0.0, 0.0, 0.0, deque(maxlen=30)

    while True:
        ok, frame = cap.read()
        if not ok:
            print("Бичлэг дууслаа." if isinstance(VIDEO_SOURCE, str) else "Камераас кадр ирсэнгүй.")
            break
        frame_no += 1
        now = time.time()

        if frame_no % DET_EVERY == 0:
            t0 = time.time()
            boxes = detect(det, frame) if use_det else []
            t1 = time.time()
            if boxes:
                crops, fb = [square_crop(frame, b) for b in boxes], False
            else:                                             # юу ч олдсонгүй -> шар төв хүрээ
                b = roi_box(frame, True)
                boxes, crops, fb = [b], [frame[b[1]:b[3], b[0]:b[2]]], True
            preds = classify(model, clf, crops, cents, sim_thr)
            t2 = time.time()
            det_ms = 0.8 * det_ms + 0.2 * 1000 * (t1 - t0)
            cnn_ms = 0.8 * cnn_ms + 0.2 * 1000 * (t2 - t1)
            results = [(b, n, p, pd, fb) for b, (n, p, pd) in zip(boxes, preds)]

            # Тооллого: чанар сайн тайралтын анги CONFIRM_N удаа дараалан гарвал (live.py-ийн дүрэм)
            good = [(n, p, pd) for (n, p, pd), c in zip(preds, crops) if n in CLASS_NAMES and quality_ok(c)]
            recent.append({n for n, _, _ in good})
            stable = set.intersection(*recent) if len(recent) == CONFIRM_N else set()
            for name in stable:
                p_best, pd_best = max(((p.max(), pd) for n, p, pd in good if n == name), key=lambda v: v[0])
                if now - last_seen.get(name, -1e9) > COOLDOWN:
                    if not log_detection(name, float(p_best), pd_best, "шинээр илэрсэн"):
                        print("!! Excel-д бичиж чадсангүй (Excel нээлттэй байна уу?)")
                    print(f"{time.strftime('%H:%M:%S')}  +1 {name}")
                    if name in DANGER:
                        save_alert(frame, name)
                last_seen[name] = now

        # Дохио: аль нэг хүрээний P(аюултай) ≥ T (гистерезистэй)
        pd_max = max((r[3] for r in results), default=0.0)
        alarm = pd_max >= (T - HYSTERESIS if alarm else T)
        if alarm:
            if now - last_beep > BEEP_EVERY:
                beep()
                last_beep = now
            _, n, p, pd, _ = max(results, key=lambda r: r[3])
            name = danger_name(n, p, classes)
            counted = now - last_seen.get(name, -1e9) < 0.5
            if not counted and now - hidden_seen.get(name, -1e9) > COOLDOWN:
                if not log_detection(name, float(p[classes.index(name)]), pd, "P(аюултай) ≥ T", count=False):
                    print("!! Excel-д бичиж чадсангүй (Excel нээлттэй байна уу?)")
                save_alert(frame, name)
            hidden_seen[name] = now

        stamps.append(now)                                    # FPS = сүүлийн 30 кадрын бодит хурд
        fps = (len(stamps) - 1) / max(stamps[-1] - stamps[0], 1e-6) if len(stamps) > 1 else 0.0
        view = frame.copy()
        draw(view, results, alarm, T, fps, det_ms, cnn_ms, use_det)
        cv2.imshow("Malchny hamgaalagch - detector", view)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        elif key == ord("d"):
            use_det = not use_det
            recent.clear()
        elif key == ord("["):
            T = round(max(0.05, T - 0.05), 2)
        elif key == ord("]"):
            T = round(min(0.95, T + 0.05), 2)

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
