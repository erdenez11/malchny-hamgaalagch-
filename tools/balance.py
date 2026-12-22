"""
balance.py — dataset/ доторх анги бүрийн зургийн тоог TARGET (200) болгож тэнцүүлнэ.

ЯАЖ:
    * TARGET-аас ОЛОН бол: илүүг dataset_extra/<анги>/ руу ЗӨӨНӨ (устгахгүй, буцааж болно).
        Зөөх дараалал: эхлээд aug_ зураг -> дараа нь интернетийн зураг -> cam_ зураг хамгийн сүүлд
        (камерын зураг domain shift-д хамгийн үнэтэй тул үлдээнэ).
    * TARGET-аас ЦӨӨН бол (--fill үед л): эх зургаас augment.camera_view-ээр шинэ зураг үүсгэнэ.
        Нэр: aug_<эх зургийн нэр>_<дугаар>.jpg  -> аль зургаас үүссэнийг train.py мэднэ.

АНХААР (data leakage):
    aug_ зураг эх зурагтайгаа бараг ижил. Эх нь test-д, хуулбар нь train-д орвол test "хуулж бичсэн"
    мэт хэт сайн гарна. Тиймээс train.py дотор link_aug_groups() ба test-ээс aug_ хасах мөр байх ёстой.

Ажиллуулах:
    python tools/balance.py              -> зөвхөн тоо харуулна (юу ч өөрчлөхгүй)
    python tools/balance.py --run        -> илүүг зөөнө (цөөн ангид хүрэлцээгүйг хэвлэнэ)
    python tools/balance.py --run --fill -> илүүг зөөж, дутууг aug_ зургаар нөхнө
    python tools/balance.py --undo       -> dataset_extra-г буцаан зөөж, aug_ зургийг устгана
Дараа нь: python extract.py -> python train.py
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # animal_guard/
sys.path.insert(0, ROOT); os.chdir(ROOT)   # common.py-г олж, dataset/ зэрэг замыг root-оос уншина
import os
import sys
import shutil
import numpy as np
from common import (DATASET_DIR, CLASSES, CAM_PREFIX, list_images, read_image, write_image)

# ===================== ТОХИРГОО =====================
TARGET = 200                    # анги бүрийн зорилтот тоо
EXTRA_DIR = "dataset_extra"     # илүү зургийг энд зөөнө
AUG_PREFIX = "aug_"             # balance.py-ийн үүсгэсэн зураг ингэж эхэлнэ
SEED = 42                       # ижил seed = ижил зургууд сонгогдоно
# ====================================================


def is_aug(path):
    """balance.py-ийн үүсгэсэн зураг уу."""
    return os.path.basename(str(path)).startswith(AUG_PREFIX)


def aug_parent_stem(path):
    """'aug_wolf_012_03.jpg' -> 'wolf_012' (эх зургийн нэр, өргөтгөлгүй). aug биш бол None."""
    name = os.path.basename(str(path))
    if not name.startswith(AUG_PREFIX):
        return None
    stem = os.path.splitext(name)[0][len(AUG_PREFIX):]
    return stem.rsplit("_", 1)[0]


def link_aug_groups(groups, paths):
    """
    train.py-д: aug_ зургийг эх зурагтай нь НЭГ бүлэгт оруулна.
    Ингэснээр эх ба хуулбар нь train/test-ийн хоёр талд хуваагдахгүй.
    """
    groups = np.asarray(groups).copy()
    index = {(os.path.dirname(str(p)), os.path.splitext(os.path.basename(str(p)))[0]): i
             for i, p in enumerate(paths)}
    for i, p in enumerate(paths):
        parent = aug_parent_stem(p)
        if parent is None:
            continue
        j = index.get((os.path.dirname(str(p)), parent))
        if j is not None:
            groups[groups == groups[i]] = groups[j]      # бүхэл бүлгийг нэгтгэнэ
    return np.unique(groups, return_inverse=True)[1]     # 0, 1, 2, ... дахин дугаарлах


def free_path(folder, name):
    """folder/name давхцвал name_1, name_2 ... гэж хоосон нэр олно."""
    os.makedirs(folder, exist_ok=True)
    stem, ext = os.path.splitext(name)
    path, k = os.path.join(folder, name), 1
    while os.path.exists(path):
        path = os.path.join(folder, f"{stem}_{k}{ext}")
        k += 1
    return path


def removal_order(files, rng):
    """Зөөх дараалал: aug_ -> интернет -> cam_ (бүлэг дотроо санамсаргүй)."""
    aug = [f for f in files if is_aug(f)]
    cam = [f for f in files if os.path.basename(f).startswith(CAM_PREFIX)]
    web = [f for f in files if f not in aug and f not in cam]
    out = []
    for part in (aug, web, cam):
        out += [part[i] for i in rng.permutation(len(part))]
    return out


def cap(cls, files, rng):
    """TARGET-аас илүүг dataset_extra/<анги>/ руу зөөнө. Буцаах: зөөсөн тоо."""
    extra = len(files) - TARGET
    for p in removal_order(files, rng)[:extra]:
        shutil.move(p, free_path(os.path.join(EXTRA_DIR, cls), os.path.basename(p)))
    return extra


def fill(cls, files, rng):
    """Дутууг эх зургаас (aug биш) camera_view хувилбараар нөхнө. Буцаах: үүсгэсэн тоо."""
    import cv2
    from augment import camera_view
    folder = os.path.join(DATASET_DIR, cls)
    sources = [f for f in files if not is_aug(f)]
    if not sources:
        return 0
    need, made, k = TARGET - len(files), 0, 0
    order = [sources[i] for i in rng.permutation(len(sources))]
    while made < need:
        src = order[k % len(order)]                      # эх зургуудыг ээлжлэн ашиглана
        k += 1
        img = read_image(src)
        if img is None:
            continue
        if rng.random() < 0.5:
            img = cv2.flip(img, 1)                       # хэвтээ толь
        out = camera_view(img, rng)
        stem = os.path.splitext(os.path.basename(src))[0]
        j = 0
        while os.path.exists(os.path.join(folder, f"{AUG_PREFIX}{stem}_{j:02d}.jpg")):
            j += 1
        if write_image(os.path.join(folder, f"{AUG_PREFIX}{stem}_{j:02d}.jpg"), out):
            made += 1
    return made


def undo():
    """dataset_extra-г буцааж зөөж, aug_ зургийг устгана (balance-аас өмнөх байдал)."""
    moved = removed = 0
    for cls, _, _ in CLASSES:
        for p in list_images(os.path.join(EXTRA_DIR, cls)):
            shutil.move(p, free_path(os.path.join(DATASET_DIR, cls), os.path.basename(p)))
            moved += 1
        for p in list_images(os.path.join(DATASET_DIR, cls)):
            if is_aug(p):
                os.remove(p)
                removed += 1
    print(f"Буцаасан: {moved} зураг, устгасан aug_: {removed}")


def main(args):
    if "--undo" in args:
        return undo()
    run, do_fill = "--run" in args, "--fill" in args
    rng = np.random.default_rng(SEED)
    print(f"{'анги':<13}{'монгол':<9}{'одоо':>6}{'aug_':>6}{'->':>4}{'дараа':>7}  үйлдэл")
    for cls, mn, _ in CLASSES:
        files = list_images(os.path.join(DATASET_DIR, cls))
        n, n_aug = len(files), sum(is_aug(f) for f in files)
        if n > TARGET:
            act = f"{n - TARGET} зураг -> {EXTRA_DIR}/{cls}/"
            after = TARGET
            if run:
                cap(cls, files, rng)
        elif n < TARGET and do_fill:
            act = f"{TARGET - n} aug_ зураг үүсгэнэ"
            after = TARGET
            if run:
                after = n + fill(cls, files, rng)
        elif n < TARGET:
            act = f"{TARGET - n} дутуу (--fill эсвэл бодит зураг нэмэх)"
            after = n
        else:
            act, after = "тэнцүү", n
        print(f"{cls:<13}{mn:<9}{n:>6}{n_aug:>6}{'':>4}{after:>7}  {act}")
    if not run:
        print("\n(Зөвхөн харуулав. Өөрчлөхийн тулд: python tools/balance.py --run [--fill])")


if __name__ == "__main__":
    main(sys.argv[1:])
