"""
check_setup.py — АЛХАМ 0: төслийн бүх хэсэг бэлэн эсэхийг нэг дор шалгана.

Шалгах зүйл: Python, номын сангууд, opencv-ийн цонх (imshow), Excel загвар, dataset
(other/, unknown_test/ орно), features.npz, model.pkl, CNN (embedding-ийн урт D, хурд), камер.
Алдаа гарвал зогсохгүй — ✗ тэмдэгтэй мөрөнд юу хийхийг бичнэ.

Ажиллуулах:  python check_setup.py               (бүгд)
             python check_setup.py --no-camera   (камергүй компьютер дээр)
"""
import os
import sys
import time
import numpy as np

results = []


def check(name, fn):
    """fn() -> тайлбар текст (амжилттай) эсвэл Exception (алдаа + засах зөвлөгөө)."""
    try:
        msg = fn()
        results.append(True)
        print(f"  ✓ {name}: {msg}")
    except Exception as e:                    # noqa: BLE001 — бүх алдааг хэрэглэгчид харуулна
        results.append(False)
        print(f"  ✗ {name}: {e}")


def py_version():
    v = sys.version_info
    if not (3, 9) <= (v.major, v.minor) <= (3, 13):
        raise RuntimeError(f"Python {v.major}.{v.minor} — 3.9–3.13 байх ёстой (энэ төсөл 3.9 venv)")
    return f"Python {v.major}.{v.minor}.{v.micro}"


def libraries():
    import cv2, sklearn, openpyxl, joblib, matplotlib, PIL
    return (f"numpy {np.__version__}, scikit-learn {sklearn.__version__}, opencv {cv2.__version__}, "
            f"openpyxl {openpyxl.__version__}, matplotlib {matplotlib.__version__}, pillow {PIL.__version__}")


def opencv_gui():
    """opencv-python-headless (fiftyone суулгахад орж ирдэг) бол cv2.imshow ажиллахгүй."""
    import cv2
    info = cv2.getBuildInformation()
    gui = info[info.find("GUI:"):].splitlines()[0].split(":", 1)[1].strip()
    if gui in ("", "NONE"):
        raise RuntimeError("цонх (imshow) ажиллахгүй — засах: pip uninstall -y opencv-python-headless "
                           "opencv-python, дараа нь pip install opencv-python")
    return f"цонх ажиллана (GUI = {gui})"


def torch_lib():
    try:
        import torch, torchvision
    except ImportError as e:
        raise RuntimeError(f"{e} — суулгах: python -m pip install torch torchvision "
                           "--index-url https://download.pytorch.org/whl/cpu") from e
    return f"torch {torch.__version__}, torchvision {torchvision.__version__}"


def excel():
    from openpyxl import load_workbook
    from common import EXCEL_FILE
    from excel_io import validate
    if not os.path.exists(EXCEL_FILE):
        raise RuntimeError(f"{EXCEL_FILE} алга — EXCEL_TEMPLATE.md-ийн дагуу гараар бэлдэнэ")
    errs = validate(load_workbook(EXCEL_FILE))
    if errs:
        raise RuntimeError(f"{len(errs)} алдаа, эхнийх: {errs[0]}  (python excel_io.py)")
    return "загвар зөв (4 хуудас)"


def dataset():
    from common import DATASET_DIR, CLASSES, CAM_PREFIX, list_images
    parts, low = [], []
    for c, mn, _ in CLASSES:
        files = list_images(os.path.join(DATASET_DIR, c))
        cam = sum(os.path.basename(f).startswith(CAM_PREFIX) for f in files)
        parts.append(f"{c} {len(files)}({cam})")
        if len(files) < 50:
            low.append(c)
    text = ", ".join(parts) + "   [нийт(камер)]"
    from common import OTHER, UNKNOWN_TEST_DIR
    n_other = len(list_images(os.path.join(DATASET_DIR, OTHER)))
    n_unk = len(list_images(UNKNOWN_TEST_DIR)) if os.path.isdir(UNKNOWN_TEST_DIR) else 0
    text += f"\n      other (Тодорхойгүй) {n_other}, unknown_test {n_unk}"
    if low:
        raise RuntimeError(text + f"\n      -> 50-аас цөөн: {', '.join(low)} (зорилт анги бүрт 100–200)")
    return text


def features():
    from common import FEATURES_FILE, BACKBONE
    if not os.path.exists(FEATURES_FILE):
        raise RuntimeError("features.npz алга — python extract.py")
    d = np.load(FEATURES_FILE)
    bb = str(d["backbone"])
    if bb != BACKBONE:
        raise RuntimeError(f"features.npz = {bb}, common.BACKBONE = {BACKBONE} — extract.py-г дахин ажиллуулна")
    return f"{len(d['y'])} зураг, D = {d['X'].shape[1]}, backbone = {bb}"


def model():
    import joblib
    from common import MODEL_FILE, FEATURES_FILE
    if not os.path.exists(MODEL_FILE):
        raise RuntimeError("model.pkl алга — python train.py")
    pack = joblib.load(MODEL_FILE)
    if os.path.exists(FEATURES_FILE) and os.path.getmtime(FEATURES_FILE) > os.path.getmtime(MODEL_FILE):
        raise RuntimeError("features.npz нь model.pkl-ээс шинэ — python train.py-г дахин ажиллуулна")
    return f"{len(pack['clf'].classes_)} анги, backbone = {pack['backbone']}, T = {pack['threshold']}"


def cnn():
    from common import BACKBONE, load_backbone, embed
    t0 = time.time()
    m = load_backbone()
    t_load = time.time() - t0
    dummy = np.full((480, 640, 3), 128, np.uint8)
    embed(m, dummy)                                    # эхний дуудлага удаан байдаг
    t0 = time.time()
    x = embed(m, dummy)
    return (f"'{BACKBONE}' ачааллаа ({t_load:.1f} с), D = {x.size}, ||x|| = {np.linalg.norm(x):.3f}, "
            f"нэг зураг {1000 * (time.time() - t0):.0f} мс")


def camera():
    from common import open_camera
    cap = open_camera()
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise RuntimeError("кадр уншигдсангүй (өөр програм камер ашиглаж байна уу?)")
    return f"OK {frame.shape[1]}x{frame.shape[0]}"


def main():
    print("Малчны хамгаалагч — бэлэн байдлын шалгалт\n")
    check("Python", py_version)
    check("Номын сан", libraries)
    check("opencv цонх", opencv_gui)
    check("PyTorch", torch_lib)
    check("Excel", excel)
    check("Dataset", dataset)
    check("features.npz", features)
    check("model.pkl", model)
    check("CNN", cnn)
    if "--no-camera" not in sys.argv:
        check("Камер", camera)
    print(f"\n{sum(results)}/{len(results)} бэлэн." +
          ("" if all(results) else "  ✗ мөрийн зөвлөгөөг дагаад дахин ажиллуулна уу."))


if __name__ == "__main__":
    main()
