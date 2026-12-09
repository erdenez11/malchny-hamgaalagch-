"""
live.py — Камераар (эсвэл бичлэгийн файлаар) амьтан таних, аюулын дохио, Excel 'log' ба 'toollogo' бичих.

Алхам (кадр бүрт биш, EVERY_N кадр тутамд):
    кадр -> гажилт засах (camera_calib.npz байвал) -> ХАЙРЦАГ (хөдөлгөөнтэй хэсэг эсвэл төв)
    -> CNN -> x (D)  [TTA: эх + тольдсон 2 хувилбар]
    -> p = softmax(W·x + b);  TTA үед 2 p-ийн дундаж
    p ба x-г сүүлийн SMOOTH удаагийнхаар ТОДРОЛООР ЖИНЛЭЖ дундажлана (бүдэг кадр бага нөлөөтэй)
    P(аюултай) = p_wolf + p_bear + p_snow_leopard ≥ T  ->  УЛААН + дуут дохио
    "Тодорхойгүй" (юу ч байхгүй, эсвэл танихгүй зүйл: хүн, сандал, ширээ ...) — 3 нөхцлийн АЛЬ НЭГ:
        1) "Тодорхойгүй" анги (dataset/other/) хамгийн их магадлалтай
        2) max p < UNKNOWN_P                     (загвар итгэлгүй)
        3) s_k = c_k · x < босго_k (cos төстэй)   (сургалтын аль ч амьтантай төсөөгүй)
    Тодорхойгүй үед тоологдохгүй, Excel-д бичигдэхгүй, top-3 саарал өнгөөр харагдана.

Хөдөлгөөнтэй бичлэг дээр сайжруулсан 3 зүйл:
    MOTION_ROI   — хөдөлж буй хэсгийг (background subtraction, MOG2) олж түүнийг ангилна.
                   Амьтан төвд биш байсан ч хайрцаг дагана. Хөдөлгөөн алга бол төвийн хайрцаг.
    Жинлэсэн дундаж — бүдэг (motion blur) кадрын p бага жинтэй (тодрол / SHARP_REF).
    VIDEO_SOURCE — камерын оронд .mp4 бичлэг дээр турших боломж.

Танилтын бусад арга:
    TTA, QUALITY (бүдэг/харанхуйг тоолохгүй), CONFIRM_N (дараалан N удаа), HYSTERESIS (анивчихгүй)

Товч:  Q = гарах,  S = одоогийн таамгийг log-д бичих,  F = хайрцаг / бүтэн кадр,
       M = хөдөлгөөн дагах асаах/унтраах,  U = гажилт засах,  [ ] = босго T-г 0.05-аар өөрчлөх
Анхаар: detection (YOLO) биш — хайрцаг доторх зургийг НЭГ амьтан гэж ангилна.
"""
import os
import time
from collections import deque
from datetime import datetime
import cv2
import joblib
import numpy as np
from common import (ROI_FRAC, MODEL_FILE, MN_NAME, DANGER, CLASS_NAMES, OTHER, USE_UNDISTORT,
                    load_backbone, embed_batch, open_camera, danger_prob, decide_label, similarity,
                    put_texts, Undistorter)
from excel_io import log_detection, require_template

VIDEO_SOURCE = 0       # 0 = камер;  "video.mp4" гэх мэт файлын нэр = бичлэг дээр турших
EVERY_N = 3            # хэдэн кадр тутамд таних (ноутбук удаан бол 5)
SMOOTH = 5             # сүүлийн хэдэн таамгийг (жинлэж) дундажлах
UNKNOWN_P = 0.5        # хамгийн их p үүнээс бага бол "Тодорхойгүй"
COOLDOWN = 3.0         # ижил анги 3 сек-ээс удаан алга болж байж дахин тоологдоно
BEEP_EVERY = 1.5       # аюултай үед хэдэн секунд тутам дуугаргах
ALERT_DIR = "alerts"   # аюултай үеийн кадрыг энд зураг болгон хадгална

TTA = True             # эх + тольдсон кадрын p-г дундажлах (2 дахин удаан)
CONFIRM_N = 3          # тоолохоос өмнө ижил анги дараалан хэдэн удаа гарах ёстой
HYSTERESIS = 0.05      # дохио унтрах босго = T − HYSTERESIS
MIN_BRIGHT = 40        # дундаж гэрэл (0–255) үүнээс бага = "хэт харанхуй"
MIN_SHARP = 40         # Laplacian variance үүнээс бага = "бүдэг" (тоолохгүй)

# Хөдөлгөөнтэй бичлэг
MOTION_ROI = True      # хөдөлж буй хэсгийг дагах хайрцаг
MOTION_MIN_AREA = 0.01 # хөдөлгөөнт хэсэг кадрын ≥ 1% байх (жижиг чимээг тоохгүй)
MOTION_MARGIN = 1.3    # олсон хэсгээс 30% том дөрвөлжин тайрна (амьтан бүтэн багтах)
MOTION_MIN_SIDE = 0.35 # хайрцгийн хамгийн бага тал = кадрын богино талын 35%
MOTION_HOLD = 1.0      # хөдөлгөөн зогссоноос хойш хэдэн сек сүүлийн хайрцгийг барих
BOX_SMOOTH = 0.4       # хайрцгийн байрлалыг зөөлрүүлэх (1 = шууд үсэрнэ, бага = зөөлөн)
SHARP_REF = 150        # энэ тодролтой кадр бүтэн жинтэй (1.0); бүдэг кадр бага жинтэй
MIN_WEIGHT = 0.2       # хамгийн бүдэг кадрын жин

GREEN, RED, YELLOW, WHITE, GRAY = (0, 200, 0), (0, 0, 255), (0, 255, 255), (255, 255, 255), (160, 160, 160)
CYAN = (255, 200, 0)

try:
    import winsound                      # зөвхөн Windows дээр байдаг
except ImportError:
    winsound = None


def beep():
    if winsound:
        winsound.Beep(1500, 200)
    else:
        print("\a", end="", flush=True)


def open_source():
    """VIDEO_SOURCE = тоо бол камер, текст бол бичлэгийн файл."""
    if isinstance(VIDEO_SOURCE, str):
        cap = cv2.VideoCapture(VIDEO_SOURCE)
        if not cap.isOpened():
            raise SystemExit(f"Бичлэг нээгдсэнгүй: {VIDEO_SOURCE}")
        return cap
    return open_camera(VIDEO_SOURCE)


def roi_box(frame, use_roi):
    """Төвийн дөрвөлжин хайрцаг (collect.py-тай ижил)."""
    h, w = frame.shape[:2]
    if not use_roi:
        return 0, 0, w, h
    s = int(min(h, w) * ROI_FRAC)
    x0, y0 = (w - s) // 2, (h - s) // 2
    return x0, y0, x0 + s, y0 + s


def motion_box(frame, bg):
    """
    Хөдөлж буй хэсгийн дөрвөлжин хайрцаг, хөдөлгөөн алга бол None.
    MOG2 (background subtraction): пиксел бүрийн "ердийн" өнгийг сурч, түүнээс өөр болсон
    пикселийг хөдөлгөөн гэж тэмдэглэнэ -> хамгийн том хэсгийг (contour) авна.
    """
    h, w = frame.shape[:2]
    sw = 320                                               # хурдны төлөө жижиг хувилбар дээр
    small = cv2.resize(frame, (sw, int(sw * h / w)))
    mask = bg.apply(small)                                 # 255 = хөдөлсөн пиксел
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))   # жижиг цэгийг арилгах
    mask = cv2.dilate(mask, np.ones((9, 9), np.uint8))     # тасархай хэсгүүдийг нийлүүлэх
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return None
    c = max(cnts, key=cv2.contourArea)
    if cv2.contourArea(c) < MOTION_MIN_AREA * mask.size:
        return None
    x, y, bw, bh = cv2.boundingRect(c)
    k = w / sw                                             # жижиг -> анхны хэмжээ
    cx, cy = (x + bw / 2) * k, (y + bh / 2) * k
    s = min(max(max(bw, bh) * k * MOTION_MARGIN, MOTION_MIN_SIDE * min(h, w)), min(h, w))
    x0 = int(np.clip(cx - s / 2, 0, w - s))
    y0 = int(np.clip(cy - s / 2, 0, h - s))
    return x0, y0, x0 + int(s), y0 + int(s)


def blend_box(old, new):
    """Хайрцгийг шинэ байрлал руу аажмаар шилжүүлнэ (чичрэхгүй)."""
    if old is None:
        return new
    return tuple(int(a + BOX_SMOOTH * (b - a)) for a, b in zip(old, new))


def image_quality(crop):
    """Кадрын чанар: (дундаж гэрэл, тодрол). Тодрол = Laplacian-ийн variance (ирмэг их = тод)."""
    gray = cv2.cvtColor(cv2.resize(crop, (256, 256)), cv2.COLOR_BGR2GRAY)
    return float(gray.mean()), float(cv2.Laplacian(gray, cv2.CV_64F).var())


def predict(model, clf, crop):
    """
    (p, x): p (K) — TTA үед эх ба тольдсон кадрын магадлалын дундаж,
            x (D) — 2 embedding-ийн дундаж, урт нь 1 (танихгүй зүйл шалгахад).
    """
    views = [crop, cv2.flip(crop, 1)] if TTA else [crop]
    xs = embed_batch(model, views)                    # (1 эсвэл 2, D), ||x|| = 1
    p = clf.predict_proba(xs).mean(axis=0)            # p = softmax(W·x + b)
    x = xs.mean(axis=0)
    return p, x / np.linalg.norm(x)


def weighted_mean(hist):
    """hist = [(p, x, жин), ...] -> жинлэсэн дундаж p, x.  p = Σ wᵢ pᵢ / Σ wᵢ"""
    w = np.array([h[2] for h in hist])
    p = np.sum([h[0] * wi for h, wi in zip(hist, w)], axis=0) / w.sum()
    x = np.sum([h[1] * wi for h, wi in zip(hist, w)], axis=0)
    return p, x / np.linalg.norm(x)


def label_of(name):
    return "Тодорхойгүй" if name in ("unknown", OTHER) else f"{MN_NAME[name]} ({name})"


def draw(frame, box, classes, p, p_d, T, shown, alarm, fps, use_roi, info, warn, moving):
    h, w = frame.shape[:2]
    unknown = shown == "unknown"
    color = RED if alarm else (GRAY if unknown else GREEN)
    # Дээд талын хар зурвас (хагас тунгалаг)
    top = frame[:205].copy()
    cv2.rectangle(top, (0, 0), (w, 205), (0, 0, 0), -1)
    frame[:205] = cv2.addWeighted(top, 0.7, frame[:205], 0.3, 0)
    cv2.rectangle(frame, (0, 0), (w - 1, h - 1), color, 10)
    if use_roi:
        cv2.rectangle(frame, box[:2], box[2:], CYAN if moving else YELLOW, 2)
    texts = [
        (("АЮУЛТАЙ! " if alarm else "") + label_of(shown), (20, 50), color, 38),
        (f"P(аюултай) = {100 * p_d:.0f}%    босго T = {100 * T:.0f}%", (20, 95), YELLOW, 26),
        (info, (20, 195), WHITE, 20),
        (f"FPS {fps:.0f}   Q=гарах S=бичих F=ROI M=хөдөлгөөн U=засвар [ ]=T", (w - 600, h - 15), WHITE, 20),
    ]
    if warn:
        texts.append((warn + " — тоолохгүй", (20, h - 45), RED, 24))
    # P(аюултай)-ийн зурвас ба T-ийн тэмдэг
    x0, x1, yb = 20, 420, 112
    cv2.rectangle(frame, (x0, yb), (x1, yb + 16), GRAY, 1)
    cv2.rectangle(frame, (x0, yb), (x0 + int((x1 - x0) * p_d), yb + 16), RED if alarm else GREEN, -1)
    xt = x0 + int((x1 - x0) * T)
    cv2.line(frame, (xt, yb - 5), (xt, yb + 21), YELLOW, 2)

    # Top-3 магадлал
    for i, k in enumerate(np.argsort(-p)[:3]):
        xb = 460 + 260 * i
        if xb + 240 > w:
            break
        c = GRAY if unknown else (RED if classes[k] in DANGER else GREEN)   # Тодорхойгүй үед саарал
        cv2.rectangle(frame, (xb, 120), (xb + int(230 * p[k]), 132), c, -1)
        texts.append((f"{MN_NAME[classes[k]]} {100 * p[k]:.0f}%", (xb, 165), GRAY if unknown else WHITE, 24))
    put_texts(frame, texts)


def save_alert(frame, name):
    os.makedirs(ALERT_DIR, exist_ok=True)
    path = os.path.join(ALERT_DIR, f"{datetime.now():%Y%m%d_%H%M%S}_{name}.jpg")
    cv2.imencode(".jpg", frame)[1].tofile(path)


def main():
    require_template(["log", "toollogo"])     # гараар бэлдсэн Excel-ийг эхэнд шалгана
    pack = joblib.load(MODEL_FILE)
    clf, T = pack["clf"], pack["threshold"]
    classes = list(clf.classes_)
    cents, sim_thr = pack.get("centroids"), pack.get("sim_thr")   # хуучин model.pkl-д байхгүй
    model = load_backbone(pack["backbone"])     # сургасантай ИЖИЛ CNN байх ёстой
    print(f"Загвар: {len(classes)} анги, backbone = {pack['backbone']}, T = {T}")
    if cents is None:
        print("[i] model.pkl-д ангийн төв алга — train.py-г дахин ажиллуулбал танихгүй зүйлийг илүү сайн шүүнэ")

    is_camera = not isinstance(VIDEO_SOURCE, str)
    undist = Undistorter() if (USE_UNDISTORT and is_camera) else None   # бичлэгт калибровк хамаарахгүй
    undist_on = bool(undist and undist.ok)

    cap = open_source()
    bg = cv2.createBackgroundSubtractorMOG2(history=200, varThreshold=32, detectShadows=False)
    hist = deque(maxlen=SMOOTH)                 # сүүлийн (p, x, жин)
    recent = deque(maxlen=CONFIRM_N)            # сүүлийн таамгийн нэрс (баталгаажуулах)
    p = np.full(len(classes), 1 / len(classes))
    p_d, shown, alarm, warn, s_txt = 0.0, "unknown", False, "", ""
    last_seen, hidden_seen, last_beep = {}, {}, 0.0
    use_roi, use_motion, frame_no, prev, fps = True, MOTION_ROI, 0, time.time(), 0.0
    mbox, last_motion, moving = None, -1e9, False

    while True:
        ok, frame = cap.read()
        if not ok:
            print("Бичлэг дууслаа." if not is_camera else "Камераас кадр ирсэнгүй.")
            break
        if undist_on:
            frame = undist(frame)                        # линзний гажилтыг засна
            undist_on = undist.ok                        # нягтрал таараагүй бол унтарна
        frame_no += 1
        now = time.time()

        # Хайрцаг: хөдөлгөөнтэй хэсэг -> (саяхан хөдөлсөн бол) сүүлийн хайрцаг -> төв
        mb = motion_box(frame, bg) if (use_roi and use_motion) else None
        if mb is not None:
            mbox, last_motion = blend_box(mbox, mb), now
        moving = use_roi and use_motion and mbox is not None and now - last_motion < MOTION_HOLD
        box = mbox if moving else roi_box(frame, use_roi)

        if frame_no % EVERY_N == 0:
            crop = frame[box[1]:box[3], box[0]:box[2]]
            bright, sharp = image_quality(crop)
            warn = ("Хэт харанхуй" if bright < MIN_BRIGHT else
                    "Бүдэг (хөдөлгөөнгүй барина уу)" if sharp < MIN_SHARP else "")
            weight = MIN_WEIGHT if bright < MIN_BRIGHT else float(np.clip(sharp / SHARP_REF, MIN_WEIGHT, 1.0))
            hist.append((*predict(model, clf, crop), weight))
            p, x = weighted_mean(hist)
            p_d = float(danger_prob(p, classes))
            shown, k = decide_label(p, x, classes, cents, sim_thr, UNKNOWN_P)
            if cents is not None:
                s_txt = f"төстэй байдал s = {similarity(x, cents)[k]:.2f} (босго {sim_thr[k]:.2f})"
            recent.append(shown)

            # Тооллого: зөвхөн 9 амьтан + чанар сайн + CONFIRM_N удаа ижил + COOLDOWN
            stable = len(recent) == CONFIRM_N and len(set(recent)) == 1
            if shown in CLASS_NAMES and stable and not warn:
                if now - last_seen.get(shown, -1e9) > COOLDOWN:
                    if not log_detection(shown, float(p.max()), p_d, "шинээр илэрсэн"):
                        print("!! Excel-д бичиж чадсангүй (Excel нээлттэй байна уу?)")
                    print(f"{datetime.now():%H:%M:%S}  +1 {shown}")
                    if shown in DANGER:
                        save_alert(frame, shown)
                last_seen[shown] = now

        # Аюулын шийдвэр: зөвхөн P(аюултай)-гаар (recall-ийг чухалчилна — "Тодорхойгүй" үед ч
        # махчдын магадлал өндөр бол дохио өгнө; "Тодорхойгүй" анги сурсан бол хүнд P(аюул) бага гарна).
        alarm = p_d >= (T - HYSTERESIS if alarm else T)
        if alarm:
            if now - last_beep > BEEP_EVERY:
                beep()
                last_beep = now
            name = shown if shown in DANGER else max((c for c in classes if c in DANGER),
                                                     key=lambda c: p[classes.index(c)])
            counted = now - last_seen.get(name, -1e9) < 0.5      # дөнгөж тоологдсон бол давхар бичихгүй
            if not counted and now - hidden_seen.get(name, -1e9) > COOLDOWN:
                if not log_detection(name, float(p[classes.index(name)]), p_d,
                                     "P(аюултай) ≥ T", count=False):
                    print("!! Excel-д бичиж чадсангүй (Excel нээлттэй байна уу?)")
                save_alert(frame, name)
            hidden_seen[name] = now

        fps = 0.9 * fps + 0.1 / max(now - prev, 1e-6)
        prev = now
        view = frame.copy()
        undist_txt = ("асаалттай" if undist_on else
                      ("унтраалттай" if undist and undist.ok else "алга"))
        info = (f"Хайрцаг: {'хөдөлгөөн дагаж байна' if moving else 'төв'}   "
                f"Гажилт засвар: {undist_txt}   {s_txt}")
        draw(view, box, classes, p, p_d, T, shown, alarm, fps, use_roi, info, warn, moving)
        cv2.imshow("Malchny hamgaalagch", view)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        elif key == ord("s") and shown in CLASS_NAMES:
            if log_detection(shown, float(p.max()), p_d, "S товч", count=False):
                print("Бичлээ:", shown)
        elif key in (ord("f"), ord("m"), ord("u")):
            if key == ord("f"):
                use_roi = not use_roi
            elif key == ord("m"):
                use_motion, mbox = not use_motion, None
            elif undist and undist.ok:
                undist_on = not undist_on
            hist.clear()                                 # хуучин таамаг холилдохгүй
            recent.clear()
        elif key == ord("["):
            T = round(max(0.05, T - 0.05), 2)
        elif key == ord("]"):
            T = round(min(0.95, T + 0.05), 2)

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
