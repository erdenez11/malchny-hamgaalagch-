"""
make_pptx.py — танилцуулгын слайд (presentation/Malchny_hamgaalagch.pptx) үүсгэнэ.

Ажиллуулах:  python tools/make_pptx.py
Шаардлага:   python-pptx, qrcode (venv-д суусан)
Бүх тоо results_log.md / STATUS.md-ээс (5-fold group CV × 3 seed, нэг test 390, det_eval, unknown_eval).
7-р слайдын жишээ тооцоо = model/lr.json + features.npz (EXAMPLE_IMAGE) — доорх EXAMPLE_* дээр.
[ ] доторх текст = хэрэглэгч нөхөх нүд (сургууль, нэр, багш, огноо, тоо — эх сурвалж, дэлгэцийн зураг).
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # animal_guard/
sys.path.insert(0, ROOT); os.chdir(ROOT)   # common.py-г олж, dataset/ зэрэг замыг root-оос уншина
import os
from qrcode.main import QRCode   # qrcode/__init__.py хоосон (өөр багц дарсан) тул main-аас шууд
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# ===================== ТОХИРГОО =====================
OUT_FILE = "presentation/Malchny_hamgaalagch.pptx"
FIG_DIR = "presentation"
QR_FILE = "presentation/qr_web.png"
WEB_SHOT = "presentation/web_results.png"    # вэбийн «Үр дүн» хуудас (headless Edge, 1440×900 ×2, зүүн тал 1900×1800)
WEB_URL = "https://erdenez11.github.io/malchny-hamgaalagch-/"
EXAMPLE_IMAGE = "dataset/wolf/archive3_0078.jpg"   # train.py-ийн group TEST хэсэг (загвар хараагүй), 640 × 426
FONT = "Calibri"                      # Office-д үргэлж байдаг, кирилл (Ө, Ү) бүрэн

# Вэбийн өнгө (index.html :root)
OYU = RGBColor(0x17, 0x8F, 0x8B)      # аюулгүй
SHUR = RGBColor(0xE0, 0x50, 0x3A)     # аюултай
SLATE = RGBColor(0x1E, 0x2D, 0x36)    # бараан шифер
SILVER = RGBColor(0xEE, 0xF1, 0xF3)   # мөнгөлөг дэвсгэр
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x1B, 0x27, 0x30)
INK2 = RGBColor(0x5B, 0x68, 0x73)
GREY = RGBColor(0x8C, 0x98, 0xA3)     # тодорхойгүй
OYU_SOFT = RGBColor(0xDD, 0xF1, 0xF0)
SHUR_SOFT = RGBColor(0xFC, 0xE6, 0xE2)
LINE = RGBColor(0xD8, 0xDE, 0xE3)

SW, SH = 13.333, 7.5                  # 16:9 слайд (инч)
MX = 0.6                              # хажуугийн зай

# 7-р слайд: бодит тооцоо (lr.json · x, EXAMPLE_IMAGE) — (анги, z, p, аюултай эсэх)
EXAMPLE_ROWS = [("Чоно", "5.26", 0.900, True), ("Ямаа", "2.71", 0.070, False),
                ("Хонь", "1.24", 0.016, False), ("Баавгай", "−1.10", 0.002, True),
                ("Ирвэс", "−1.25", 0.001, True), ("Бусад 5 анги", "≤ 0.44", 0.011, False)]
EXAMPLE_X = "[0.014, 0.003, 0.043, …]"
EXAMPLE_PD = "0.900 + 0.002 + 0.001 = 0.90"

# 9-р слайд: dataset (STATUS.md)
DATASET = [("Адуу", 201, "safe"), ("Үхэр", 200, "safe"), ("Хонь", 200, "safe"), ("Ямаа", 200, "safe"),
           ("Тэмээ", 200, "safe"), ("Нохой", 200, "safe"), ("Чоно", 183, "bad"), ("Баавгай", 124, "bad"),
           ("Ирвэс", 200, "bad"), ("Тодорхойгүй (other)", 250, "unk")]
KIND_COLOR = {"safe": OYU, "bad": SHUR, "unk": GREY}


# ===================== ЖИЖИГ ФУНКЦУУД =====================
def rgb_hex(c):
    return "%02X%02X%02X" % (c[0], c[1], c[2])


def new_slide(prs, dark=False):
    """Хоосон слайд, дэвсгэр өнгөтэй"""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = SLATE if dark else SILVER
    return s


def style_run(run, size=20, color=INK, bold=False, italic=False, base=None):
    """base: 'sub' = доод индекс, 'sup' = дээд индекс"""
    f = run.font
    f.name, f.size, f.bold, f.italic = FONT, Pt(size), bold, italic
    f.color.rgb = color
    if base:
        run.font._element.set("baseline", "-25000" if base == "sub" else "30000")


def set_bullet(p, color, size):
    """Цэгтэй мөр (bullet) — XML-ээр"""
    pPr = p._p.get_or_add_pPr()
    indent = int(Pt(size) * 1.1)
    pPr.set("marL", str(indent))
    pPr.set("indent", str(-indent))
    clr = pPr.makeelement(qn("a:buClr"), {})
    clr.append(clr.makeelement(qn("a:srgbClr"), {"val": rgb_hex(color)}))
    pPr.append(clr)
    pPr.append(pPr.makeelement(qn("a:buChar"), {"char": "•"}))


def text(slide, x, y, w, h, paras, size=20, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, bullet=False, space=8, line=None):
    """paras: мөр бүр = str эсвэл [(текст, {size, color, bold, italic, base}), ...]"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space)
        if line:
            p.line_spacing = line
        runs = [(para, {})] if isinstance(para, str) else para
        for t, o in runs:
            r = p.add_run()
            r.text = t
            style_run(r, o.get("size", size), o.get("color", color), o.get("bold", bold),
                      o.get("italic", False), o.get("base"))
        if bullet:
            set_bullet(p, OYU, size)
    return tb


def box(slide, x, y, w, h, fill=WHITE, radius=0.06, line=None, dash=False, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    """Дугуй булантай карт (хүрээгүй) — бүх слайдын давтагдах хээ"""
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(2)
        if dash:
            s.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def label_box(slide, x, y, w, h, lines, fill, color=WHITE, size=20, bold=True, radius=0.12, wrap=True):
    """Дотроо төвлөрсөн тексттэй карт (схемийн хайрцаг, chip)"""
    s = box(slide, x, y, w, h, fill, radius)
    tf = s.text_frame
    tf.word_wrap = wrap                  # chip: үгийг тасалж болохгүй
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.04)
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        runs = [(ln, {})] if isinstance(ln, str) else ln
        for t, o in runs:
            r = p.add_run()
            r.text = t
            style_run(r, o.get("size", size), o.get("color", color), o.get("bold", bold), False, o.get("base"))
    return s


def arrow(slide, x1, y1, x2, y2, color=INK2, width=2.5):
    """Сумтай шулуун шугам"""
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
    return c


def title(slide, t, dark=False):
    """Агуулгын слайдын гарчиг — бүх слайдад ижил байрлал, хэмжээ"""
    text(slide, MX, 0.42, SW - 2 * MX, 0.85, [t], size=38, bold=True,
         color=WHITE if dark else SLATE, anchor=MSO_ANCHOR.MIDDLE)


def figure(slide, name, x, y, w):
    """presentation/ доторх 1920×1080 графикийг цагаан картан дээр тавина"""
    h = w * 1080 / 1920
    box(slide, x - 0.12, y - 0.12, w + 0.24, h + 0.24, WHITE, 0.03)
    slide.shapes.add_picture(os.path.join(FIG_DIR, name), Inches(x), Inches(y), Inches(w), Inches(h))
    return h


def stat(slide, x, y, w, h, value, label, color):
    """Том тоо + доор нь тайлбар"""
    box(slide, x, y, w, h)
    text(slide, x + 0.25, y + 0.12, w - 0.5, h * 0.55, [value], size=44, bold=True, color=color,
         anchor=MSO_ANCHOR.BOTTOM)
    text(slide, x + 0.25, y + h * 0.62, w - 0.5, h * 0.35, [label], size=17, color=INK2)


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t


def make_qr(path):
    qr = QRCode(border=1)
    qr.add_data(WEB_URL)
    img = qr.make_image()
    img.save(path)


# ===================== СЛАЙДУУД =====================
def s01_title(prs):
    s = new_slide(prs, dark=True)
    text(s, MX + 0.2, 1.35, 8.2, 1.3, ["Малчны хамгаалагч"], size=60, bold=True, color=WHITE)
    text(s, MX + 0.2, 2.65, 7.6, 1.2, ["Камераар махчин амьтныг таньж, малчинд дохио өгөх систем"],
         size=26, color=RGBColor(0xC9, 0xD4, 0xDA))
    text(s, MX + 0.2, 4.05, 7.6, 0.5, ["I.ETC320 · Эрчим хүчний мэдээллийн систем ба хиймэл оюун ухаан"],
         size=18, color=RGBColor(0x9F, 0xB2, 0xBC))
    text(s, MX + 0.2, 4.95, 7.6, 1.9, ["[Сургууль]", "[Оюутны нэр, код]", "[Багш]", "[Огноо]"],
         size=20, color=WHITE, space=4)
    # баруун тал: гурван төрлийн хариу
    for i, (t1, t2, c) in enumerate([("Аюулгүй", "адуу · үхэр · хонь · ямаа · тэмээ · нохой", OYU),
                                     ("Аюултай → ДОХИО", "чоно · баавгай · ирвэс", SHUR),
                                     ("Тодорхойгүй", "хүн · эд зүйл · бусад", GREY)]):
        y = 1.55 + i * 1.6
        label_box(s, 8.9, y, 3.85, 1.3, [t1, (t2 and [(t2, {"size": 15, "bold": False})])], c, size=24)
    notes(s, "Сайн байна уу. Миний төслийн нэр «Малчны хамгаалагч». Энэ бол ноутбук эсвэл утасны камераар "
             "мал болон махчин амьтныг таньж, чоно, баавгай, ирвэс ирвэл дохио өгдөг систем. "
             "Эхлээд асуудал, арга, үр дүнгээ 13 минут орчим танилцуулаад, дараа нь шууд демо үзүүлнэ.")


def s02_problem(prs):
    s = new_slide(prs)
    title(s, "Асуудал: махчин амьтан малд хохирол учруулдаг")
    text(s, MX, 1.75, 6.6, 4.8, [
        "Чоно, ирвэс, баавгай малд халдаж, малчны орлогод шууд хохирол учруулдаг",
        "Малчин бэлчээрийг өдөр, шөнөгүй байнга харж чадахгүй",
        "Махчин ирснийг эрт мэдвэл нохой, гэрэл, хашаагаар сэргийлж болно",
        "Санаа: энгийн камер махчныг таньж, малчинд шууд дохио өгөх"],
        size=24, bullet=True, space=18)
    box(s, 7.75, 1.75, 4.98, 4.6, WHITE, 0.05, line=GREY, dash=True)
    text(s, 8.05, 2.2, 4.4, 3.7, [[("[Тоо — эх сурвалж]", {"size": 32, "bold": True, "color": SHUR})],
                                  [("Жишээ нь: жилд алдсан малын тоо, хохирлын хэмжээ", {"size": 20, "color": INK2})]],
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, space=16)
    notes(s, "Монголд чоно, ирвэс зэрэг махчин амьтан малд халдаж, малчдад хохирол учруулдаг. "
             "Малчин бэлчээрээ өдөр, шөнөгүй харж чадахгүй. Махчин ирснийг эрт мэдвэл нохой, гэрэл, хашаагаар "
             "сэргийлэх боломжтой — энэ бол миний төслийн гол санаа.\n\n"
             "Боломжит эх сурвалж: Баян-Өлгийн малын хохирлын судалгаа (GECCO 2020) — тоог эх баримтаас шалгаж нөхөх.")


def s03_goal(prs):
    s = new_slide(prs)
    title(s, "Зорилго")
    cards = [("1", "Таних", "Камерын кадраас 9 амьтан + «Тодорхойгүй»", OYU),
             ("2", "Дохио өгөх", "Махчин амьтан бол дуу, улаан дэлгэц", SHUR),
             ("3", "Бүртгэх", "Илэрсэн амьтан бүр Excel / вэбийн бүртгэлд, тоолол", SLATE)]
    w = (SW - 2 * MX - 2 * 0.4) / 3
    for i, (n, t1, t2, c) in enumerate(cards):
        x = MX + i * (w + 0.4)
        box(s, x, 1.75, w, 2.55)
        label_box(s, x + 0.3, 2.0, 0.75, 0.75, [n], c, size=26, radius=0.5)
        text(s, x + 0.3, 2.9, w - 0.6, 0.5, [t1], size=26, bold=True, color=SLATE)
        text(s, x + 0.3, 3.45, w - 0.6, 0.8, [t2], size=19, color=INK2)
    text(s, MX, 4.75, 6, 0.45, ["10 анги"], size=22, bold=True, color=SLATE)
    chips = [(n, KIND_COLOR[k]) for n, _, k in DATASET[:9]] + [("Тодорхойгүй", GREY)]
    x, y = MX, 5.3
    for n, c in chips:
        cw = 0.5 + 0.15 * len(n)
        if x + cw > SW - MX:
            x, y = MX, y + 0.75
        label_box(s, x, y, cw, 0.58, [n], c, size=18, radius=0.5, wrap=False)
        x += cw + 0.18
    notes(s, "Зорилго маань гурав. Нэгдүгээрт, камераас 9 амьтныг таних: адуу, үхэр, хонь, ямаа, тэмээ, нохой "
             "аюулгүй; чоно, баавгай, ирвэс аюултай. Хүн, эд зүйл гэх мэт өөр юм бол «Тодорхойгүй» гэж хариулна. "
             "Хоёрдугаарт, махчин амьтан бол дохио өгөх, гуравдугаарт, илэрсэн амьтан бүрийг бүртгэж тоолох.")


def s04_related(prs):
    s = new_slide(prs)
    title(s, "Төстэй ажлууд")
    items = [("mAInZaun / «Detecting Wolves»", "J. Dede, Bremen, 2024", "Хашааны камераар чоно илрүүлэх"),
             ("Vision-Based Module for Herding with a Sheepdog Robot", "Sensors 2022, DOI 10.3390/s22145321",
              "Чоно ↔ нохой ялгах"),
             ("Snow Leopard Trust + Microsoft", "", "Ирвэсийн камер-хавхны зураг ангилах"),
             ("MegaDetector / Pytorch-Wildlife", "", "Зэрлэг амьтны камерт өргөн хэрэглэгддэг детектор")]
    w, h = (SW - 2 * MX - 0.4) / 2, 1.75
    for i, (t1, t2, t3) in enumerate(items):
        x, y = MX + (i % 2) * (w + 0.4), 1.6 + (i // 2) * (h + 0.3)
        box(s, x, y, w, h)
        paras = [[(t1, {"size": 21, "bold": True, "color": SLATE})]]
        if t2:
            paras.append([(t2, {"size": 16, "color": INK2})])
        paras.append([(t3, {"size": 19, "color": INK})])
        text(s, x + 0.3, y + 0.2, w - 0.6, h - 0.35, paras, space=5)
    y = 1.6 + 2 * (h + 0.3)
    box(s, MX, y, SW - 2 * MX, 1.05, OYU_SOFT)
    text(s, MX + 0.3, y, SW - 2 * MX - 0.6, 1.05,
         [[("Манай ялгаа:  ", {"bold": True, "color": OYU}),
           ("ноутбук / утасны камер  ·  LR-ийг тайлбарлаж болох  ·  вэбэд ажилладаг", {})]],
         size=22, anchor=MSO_ANCHOR.MIDDLE)
    text(s, MX, y + 1.15, 6, 0.35, ["Эх сурвалжийг шалгах"], size=12, color=INK2)
    notes(s, "Ийм төстэй ажлууд байдаг. Германд хашааны камераар чоно илрүүлэх mAInZaun төсөл, хоньчин нохой "
             "роботод чоно, нохой ялгах судалгаа, Snow Leopard Trust болон Microsoft-ын ирвэсийн зураг ангилах ажил, "
             "мөн зэрлэг амьтны камерт өргөн хэрэглэгддэг MegaDetector. Манай ялгаа нь энгийн ноутбук, утасны "
             "камераар ажилладаг, загвар нь тайлбарлахад хялбар, вэб хөтөч дээр шууд ажилладаг.\n\n"
             "(Эх сурвалжийн нэр, он, DOI-г илтгэхээс өмнө шалгах.)")


def s05_pipeline(prs):
    s = new_slide(prs)
    title(s, "Системийн схем")
    w, gap, h = 2.55, 0.6, 1.2
    xs = [MX + 0.07 + i * (w + gap) for i in range(4)]
    y1, y2 = 1.75, 4.45
    row1 = [(["Камер"], "Ноутбук / утас", SLATE), (["Детектор / ROI"], "Амьтны хүрээ эсвэл төв", SLATE),
            (["CNN"], "MobileNetV3-Small", SLATE), ([[("x", {"italic": True}), ("  (576 тоо)", {"size": 18})]],
                                                    "‖x‖ = 1", OYU)]
    row2 = [([[("z = W·x + b", {})]], "Логистик регресс", OYU), (["softmax → p"], "10 ангийн магадлал", OYU),
            (["P(аюул) ≥ T ?"], "T = 0.45", SLATE), (["ДОХИО + бүртгэл"], "Дуу, улаан, Excel / вэб", SHUR)]
    for i, (ln, cap, c) in enumerate(row1):
        label_box(s, xs[i], y1, w, h, ln, c, size=22)
        text(s, xs[i], y1 + h + 0.12, w, 0.5, [cap], size=16, color=INK2, align=PP_ALIGN.CENTER)
        if i < 3:
            arrow(s, xs[i] + w + 0.06, y1 + h / 2, xs[i + 1] - 0.06, y1 + h / 2)
    # 2-р мөр: баруунаас зүүн тийш (могой хэлбэр)
    for j, (ln, cap, c) in enumerate(row2):
        i = 3 - j
        label_box(s, xs[i], y2, w, h, ln, c, size=22)
        text(s, xs[i], y2 + h + 0.12, w, 0.5, [cap], size=16, color=INK2, align=PP_ALIGN.CENTER)
        if j < 3:
            arrow(s, xs[i] - 0.06, y2 + h / 2, xs[i - 1] + w + 0.06, y2 + h / 2)
    arrow(s, xs[3] + w / 2, y1 + h + 0.6, xs[3] + w / 2, y2 - 0.06)
    notes(s, "Системийн ерөнхий схем ийм. Камерын кадраас детектор амьтныг олж хүрээлнэ, олдохгүй бол кадрын "
             "төвийг авна. CNN зургийг 576 тоотой x вектор болгоно. Логистик регресс x-ээс 10 ангийн магадлал p-г "
             "гаргана. Аюултай гурван ангийн магадлалын нийлбэр босго T-ээс их бол дохио өгч, бүртгэлд бичнэ.")


def s06_cnn(prs):
    s = new_slide(prs)
    title(s, "CNN: зургийг 576 тоо болгох")
    # зүүн: зураг → CNN → x
    ph = 2.5 * 426 / 640                         # EXAMPLE_IMAGE 640 × 426
    box(s, MX, 1.75, 2.9, ph + 0.85)
    s.shapes.add_picture(EXAMPLE_IMAGE, Inches(MX + 0.2), Inches(1.95), Inches(2.5), Inches(ph))
    text(s, MX + 0.2, 1.95 + ph + 0.12, 2.5, 0.4, ["Зураг → 224 × 224"], size=16, color=INK2,
         align=PP_ALIGN.CENTER)
    yc = 1.75 + (ph + 0.85) / 2                  # картын голын өндөр
    arrow(s, MX + 3.0, yc, MX + 3.55, yc)
    label_box(s, MX + 3.65, yc - 0.75, 2.3, 1.5, ["CNN", [("MobileNetV3-Small", {"size": 15, "bold": False})]],
              SLATE, size=26)
    arrow(s, MX + 6.05, yc, MX + 6.6, yc)
    label_box(s, MX + 6.7, yc - 0.75, 5.43, 1.5,
              [[("x", {"italic": True}), (" = " + EXAMPLE_X, {"bold": False})],
               [("576 тоо, ‖x‖ = 1", {"size": 17, "bold": False})]], OYU, size=24)
    text(s, MX, 5.0, SW - 2 * MX, 2.0, [
        [("Frozen: ", {"bold": True}), ("ImageNet-ээр сурсан жинг өөрчлөхгүй — зөвхөн «нүд» болгон ашиглана", {})],
        [("Transfer learning: ", {"bold": True}), ("бэлэн CNN + өөрсдийн сургасан ганц шугаман давхарга", {})],
        [("Сургах параметр: ", {"bold": True}), ("10 × 576 + 10 = 5770 — 1958 зурагт хангалттай", {})]],
        size=21, bullet=True, space=10)
    notes(s, "Зургийг тоо болгохдоо MobileNetV3-Small гэдэг бэлэн CNN ашигласан. Энэ сүлжээ ImageNet-ийн маш "
             "олон зураг дээр аль хэдийн сурсан тул жинг нь өөрчлөхгүй, зөвхөн ашиглана — үүнийг transfer learning "
             "гэдэг. Нэг зураг 576 тоонд хувирч, уртыг нь 1 болгож нормчилно. Ингэснээр бид ердөө 5770 параметр "
             "сургана, энэ нь 2000 орчим зурагт тохиромжтой.")


def s07_lr(prs):
    s = new_slide(prs)
    title(s, "Логистик регресс: z = W·x + b → softmax")
    box(s, MX, 1.6, 5.3, 5.25)
    it = {"italic": True}
    text(s, MX + 0.35, 1.85, 4.7, 3.0, [
        [("z", it), ("k", {"base": "sub"}), (" = w", {}), ("k", {"base": "sub"}), (" · x + b", {}),
         ("k", {"base": "sub"})],
        [("p", it), ("k", {"base": "sub"}), (" = exp(z", {}), ("k", {"base": "sub"}), (") / Σ", {}),
         ("j", {"base": "sub"}), (" exp(z", {}), ("j", {"base": "sub"}), (")", {})]],
        size=32, bold=True, color=SLATE, space=18)
    text(s, MX + 0.35, 3.75, 4.7, 3.0, [
        "W: 10 × 576,  b: 10 тоо",
        "z — анги бүрийн оноо",
        "p — нийлбэр нь 1 байх магадлал",
        "Сургах: scikit-learn, C = 10"], size=19, color=INK, bullet=True, space=8)
    # баруун: жишээ тооцоо
    x0 = MX + 5.7
    text(s, x0, 1.6, 6.4, 0.5, [[("Жишээ: test-ийн чонын зураг (загвар хараагүй)", {"bold": True, "color": SLATE})]], size=21)
    text(s, x0, 2.12, 6.4, 0.4, [[("анги", {}), ("", {})]], size=15, color=INK2)
    text(s, x0 + 1.9, 2.12, 0.9, 0.4, ["z"], size=15, color=INK2, align=PP_ALIGN.RIGHT)
    text(s, x0 + 5.3, 2.12, 0.9, 0.4, ["p"], size=15, color=INK2, align=PP_ALIGN.RIGHT)
    bw = 2.2
    for i, (n, z, p, bad) in enumerate(EXAMPLE_ROWS):
        y = 2.5 + i * 0.53
        text(s, x0, y, 1.9, 0.5, [n], size=19, bold=bad, color=SHUR if bad else INK, anchor=MSO_ANCHOR.MIDDLE)
        text(s, x0 + 1.75, y, 1.05, 0.5, [z], size=19, color=INK, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
        box(s, x0 + 3.0, y + 0.14, bw, 0.22, LINE, 0.5)
        if p >= 0.01:
            box(s, x0 + 3.0, y + 0.14, max(bw * p, 0.06), 0.22, SHUR if bad else OYU, 0.5)
        text(s, x0 + 5.3, y, 0.9, 0.5, ["%.3f" % p], size=19, bold=True, color=INK, align=PP_ALIGN.RIGHT,
             anchor=MSO_ANCHOR.MIDDLE)
    box(s, x0, 5.8, 6.43, 1.05, SHUR_SOFT)
    text(s, x0 + 0.25, 5.8, 6.0, 1.05,
         [[("P(аюул) = " + EXAMPLE_PD + " ≥ 0.45", {})],
          [("→ ", {}), ("ДОХИО", {"bold": True, "color": SHUR})]],
         size=20, anchor=MSO_ANCHOR.MIDDLE, space=2)
    notes(s, "Сүүлийн давхарга бол логистик регресс. Анги бүрийн оноо z нь жин w-ийг x-ээр үржүүлж, b нэмсэн "
             "тоо. Softmax нь эдгээр оноог нийлбэр нь 1 болох магадлал болгоно. Өмнөх слайдын чонын зургийг загвар "
             "сургалтын үеэр хараагүй — test хэсгээс авсан. Чонын оноо 5.26 хамгийн их тул магадлал нь 0.90, "
             "хоёрдугаарт ямаа 0.07 гарсан. Аюултай гурван ангийн нийлбэр 0.90 нь 0.45-аас их тул дохио гарна.\n\n"
             "(Тоо: model/lr.json ба features.npz, " + EXAMPLE_IMAGE + " — train.py-ийн group test хэсэг (390 зураг), загвар сураагүй; "
             "make_pptx.py-д бичсэн.)")


def s08_rule(prs):
    s = new_slide(prs)
    title(s, "Дохионы дүрэм ба яагаад recall чухал вэ")
    box(s, MX, 1.6, SW - 2 * MX, 1.45, SLATE)
    text(s, MX, 1.6, SW - 2 * MX, 1.45,
         [[("P(аюул) = p", {}), ("чоно", {"base": "sub"}), (" + p", {}), ("баавгай", {"base": "sub"}),
           (" + p", {}), ("ирвэс", {"base": "sub"}), ("  ≥  T = 0.45  →  ДОХИО", {})]],
         size=32, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    w = (SW - 2 * MX - 0.4) / 2
    y = 3.4
    box(s, MX, y, w, 2.45, SHUR_SOFT)
    text(s, MX + 0.35, y + 0.25, w - 0.7, 2.0, [
        [("Махчныг алгасах", {"bold": True, "color": SHUR, "size": 26})],
        "Чоно ирсэн ч дохио гарахгүй → мал алдана",
        [("Хэмжүүр: аюултай recall", {"bold": True})]], size=20, space=10)
    box(s, MX + w + 0.4, y, w, 2.45, WHITE)
    text(s, MX + w + 0.75, y + 0.25, w - 0.7, 2.0, [
        [("Худал дохио", {"bold": True, "color": INK2, "size": 26})],
        "Малчин дэмий босно → тэвчиж болно",
        [("Хэмжүүр: false alarm (FA)", {"bold": True})]], size=20, space=10)
    text(s, MX, 6.15, SW - 2 * MX, 0.9, [
        [("Нийлбэр авах шалтгаан: ", {"bold": True}), ("чоныг ирвэстэй андуурсан ч дохио гарна", {})],
        [("T = 0.45 үед (CV): ", {"bold": True}), ("аюултай recall 95.6%, худал дохио 0.9%", {})]],
        size=19, color=INK)
    notes(s, "Дохио өгөх дүрэм энгийн: чоно, баавгай, ирвэсийн магадлалыг нэмээд T = 0.45-аас их бол дохио. "
             "Нэмж байгаа шалтгаан нь загвар чоныг ирвэстэй андуурсан ч аюултай хэвээр тул дохио гарна. Махчныг "
             "алгасах нь худал дохионоос хамаагүй үнэтэй — мал алдана. Тиймээс accuracy-гаас гадна аюултай "
             "ангийн recall-ийг гол үзүүлэлт болгосон.")


def s09_dataset(prs):
    s = new_slide(prs)
    title(s, "Dataset: 1958 зураг, 10 анги")
    cd = CategoryChartData()
    cd.categories = [n for n, _, _ in DATASET]
    cd.add_series("Зураг", [v for _, v, _ in DATASET])
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(MX), Inches(1.5), Inches(7.6), Inches(5.6), cd)
    ch = gf.chart
    ch.has_legend = False
    ch.has_title = False
    ch.font.name, ch.font.size = FONT, Pt(16)
    ch.font.color.rgb = INK
    plot = ch.plots[0]
    plot.gap_width = 45
    plot.has_data_labels = True
    plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    plot.data_labels.font.size = Pt(16)
    plot.data_labels.font.bold = True
    for i, (_, _, k) in enumerate(DATASET):
        pt = plot.series[0].points[i]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = KIND_COLOR[k]
    ca, va = ch.category_axis, ch.value_axis
    ca.reverse_order = True
    ca.format.line.color.rgb = LINE
    ca.has_major_gridlines = False
    va.visible = False
    va.has_major_gridlines = False
    va.maximum_scale = 290
    x0 = MX + 8.0
    box(s, x0, 1.6, SW - MX - x0, 5.3)
    text(s, x0 + 0.3, 1.85, SW - MX - x0 - 0.6, 4.9, [
        [("Эх сурвалж", {"bold": True, "color": SLATE, "size": 22})],
        "Kaggle: Animals-10, 15 Animal, Cats in the Wild гэх мэт",
        "Open Images V7: хүн, эд зүйл 190",
        "Муур 30, тахиа 30 → other",
        "Өөрийн камер",
        [("Аюулгүй 1201 · аюултай 507 · other 250", {"bold": True, "size": 18})]],
        size=18, space=10)
    notes(s, "Dataset нь 1958 зурагтай, 10 анги. Ихэнх анги 200 орчим, баавгай хуулбар хассаны дараа 124 үлдсэн. "
             "Зургийг Kaggle-ийн нээлттэй dataset-үүд, Open Images болон өөрийн камераас цуглуулсан. Other буюу "
             "«Тодорхойгүй» ангид хүн, эд зүйл, муур, тахиа орсон.")


def s10_clean(prs):
    s = new_slide(prs)
    title(s, "Өгөгдөл цэвэрлэгээ")
    figure(s, "dataset_before_after.png", MX + 0.12, 1.72, 7.7)
    x0 = MX + 8.3
    items = [("audit.py", "Сэжигтэй зургийг жагсааж, хүн нүдээр шалгав", SLATE),
             ("Чоно −17", "Буруу шошготой, давхардсан", SHUR),
             ("Баавгай −76", "md5-аар яг ижил хуулбар", SHUR),
             ("Устгаагүй", "dataset_extra/ руу зөөсөн", OYU)]
    for i, (t1, t2, c) in enumerate(items):
        y = 1.6 + i * 1.33
        box(s, x0, y, SW - MX - x0, 1.15)
        text(s, x0 + 0.3, y + 0.12, SW - MX - x0 - 0.5, 0.95,
             [[(t1, {"bold": True, "color": c, "size": 23})], [(t2, {"size": 17, "color": INK2})]], space=2)
    notes(s, "Сургахаас өмнө өгөгдлөө цэвэрлэсэн. audit.py скрипт сэжигтэй зургуудыг жагсаагаад, би нүдээр "
             "шалгасан. Чонын 17 буруу эсвэл давхардсан зураг, баавгайн 76 яг ижил хуулбарыг хассан. Зургийг "
             "устгаагүй, тусдаа хавтас руу зөөсөн.")


def s11_leak(prs):
    s = new_slide(prs)
    title(s, "Data leakage ба group split")
    w = 4.3
    box(s, MX, 1.6, w, 2.35, SHUR_SOFT)
    text(s, MX + 0.3, 1.75, w - 0.6, 2.1, [
        [("88.5% → 85.9%", {"bold": True, "color": SHUR, "size": 40})],
        [("Accuracy: бүх test → хуулбаргүй хэсэг (291 / 357)", {"size": 17, "color": INK})]], space=6)
    text(s, MX, 4.2, w, 2.8, [
        "Хуулбар train, test-д зэрэг орвол загвар «цээжилсэн» зургаа шалгуулна",
        [("Group split: ", {"bold": True}), ("cos ≥ 0.97 = нэг бүлэг → StratifiedGroupKFold", {})],
        "Тоо бага зэрэг буурсан ч шударга"], size=19, bullet=True, space=10)
    figure(s, "compare_cv.png", MX + w + 0.5, 1.72, SW - 2 * MX - w - 0.62)
    notes(s, "Хуулбар зураг train ба test-д зэрэг орвол загвар цээжилсэн зургаа шалгуулж, тоо хэт сайн харагддаг — "
             "үүнийг data leakage гэдэг. Ижил test-ээс ихэр зурагтай хэсгийг хасахад accuracy 88.5%-аас 85.9% болж "
             "буурсан. Тиймээс бараг ижил зургуудыг нэг бүлэг болгож, бүлгээрээ хуваадаг group split ашигласан. "
             "Баруун графикт аюултай recall 96.8%-аас 95.2% болсон ч чонын recall 93% орчим хэвээр — тоо шударга болсон.")


def s12_results(prs):
    s = new_slide(prs)
    title(s, "Үр дүн")
    w, h = 2.25, 1.75
    tiles = [("89.2%", "Accuracy", SLATE), ("95.6%", "Аюултай recall", SHUR),
             ("93.1%", "Чонын recall", SHUR), ("0.9%", "Худал дохио (FA)", OYU)]
    for i, (v, l, c) in enumerate(tiles):
        stat(s, MX + (i % 2) * (w + 0.3), 1.6 + (i // 2) * (h + 0.3), w, h, v, l, c)
    text(s, MX, 5.75, 2 * w + 0.3, 1.3, ["5-fold group CV × 3 seed-ийн дундаж, T = 0.45, C = 10",
                                         "Матриц: нэг test, 390 зураг"], size=15, color=INK2, space=4)
    x0 = MX + 2 * w + 0.75
    figure(s, "confusion_matrix_mn.png", x0, 1.72, SW - MX - x0 - 0.12)
    notes(s, "Эцсийн үр дүн: 5-fold group cross-validation-ийг 3 өөр seed-ээр давтаж дундажласан. Accuracy "
             "89.2%, аюултай амьтны recall 95.6%, чонын recall 93.1%, аюулгүй амьтанд худал дохио ердөө 0.9%. "
             "Баруун талд нэг test-ийн будлиантай матриц: мөр нь жинхэнэ анги, багана нь загварын хариу.")


def s13_curve(prs):
    s = new_slide(prs)
    title(s, "Яагаад илүү олон зураг цуглуулаагүй вэ?")
    figure(s, "learning_curve.png", MX + 0.12, 1.72, 7.7)
    x0 = MX + 8.3
    box(s, x0, 1.6, SW - MX - x0, 4.6)
    text(s, x0 + 0.3, 1.85, SW - MX - x0 - 0.6, 4.2, [
        [("Train 25% → 100%", {"bold": True, "color": SLATE})],
        [("Accuracy 85.0% → 90.3%", {})],
        [("75% → 100%: +0.8 пункт л", {"bold": True, "color": SHUR})],
        [("Аюултай recall", {})], [("91.7% → 95.4% (өссөөр)", {})],
        [("→ Ижил төрлийн зураг олноор нэмэх нь бага тус", {})],
        [("→ Шинэ нөхцлийн (хол, шөнө) зураг хэрэгтэй", {})]], size=20, space=10)
    text(s, x0, 6.35, SW - MX - x0, 0.6, ["3 seed, ижил group test"], size=14, color=INK2)
    notes(s, "Сургалтын муруй: сургалтын өгөгдлийг 25%-иас 100% хүртэл нэмэхэд accuracy 85.0%-иас 90.3% болсон. "
             "Сүүлийн 75%-иас 100% хүртэл ердөө 0.8 пункт нэмэгдсэн — тэгширч байна. Аюултай recall бага зэрэг "
             "өссөөр байгаа. Иймээс ижил төрлийн зураг олноор нэмэхээс илүү хол зай, шөнө гэх мэт шинэ нөхцлийн "
             "зураг хэрэгтэй гэж дүгнэсэн. Ангиудыг 200 болгож тэнцвэржүүлэх туршилт хийхэд аюултай recall "
             "95.6 → 94.9% буурсан тул өмнөх хувилбараа хадгалсан — тоо биш, чанар чухал."
             "\n\n(Тоо: results_log (5), 3 seed, learning_curve.png-тэй ижил; тэнцвэржүүлэлт — results_log (9).)")


def s14_unknown(prs):
    s = new_slide(prs)
    title(s, "«Тодорхойгүй»: хүн, эд зүйл, танихгүй амьтан")
    w = 4.3
    text(s, MX, 1.65, w, 2.9, [
        [("other анги: ", {"bold": True}), ("хүн, эд зүйл 190 (Open Images) + муур 30 + тахиа 30", {})],
        [("Төстэй байдал: ", {"bold": True}), ("s", {}), ("k", {"base": "sub"}), (" = c", {}),
         ("k", {"base": "sub"}), ("·x босгоос бага бол татгалзана", {})]], size=19, bullet=True, space=12)
    box(s, MX, 4.35, w, 2.55)
    text(s, MX + 0.3, 4.5, w - 0.6, 2.3, [
        [("Танихгүй 36 амьтан", {"bold": True, "color": SLATE, "size": 20})],
        [("Татгалзсан  ", {}), ("42% → 64%", {"bold": True, "color": OYU})],
        [("Худал дохио  ", {}), ("44% → 36%", {"bold": True, "color": SHUR})],
        [("Үлдсэн: цоохор том муур → ирвэс", {"size": 16, "color": INK2})]], size=20, space=6)
    figure(s, "unknown_test_after.png", MX + w + 0.5, 1.72, SW - 2 * MX - w - 0.62)
    notes(s, "Камер руу хүн, сандал гэх мэт амьтан биш юм орж ирдэг. Үүнд зориулж «other» анги нэмсэн: Open "
             "Images-аас хүн, эд зүйлийн 190 зураг, муур 30, тахиа 30. Мөн ангийн төвтэй төстэй байдал бага бол "
             "«Тодорхойгүй» гэнэ. Сургалтад ороогүй 36 амьтны зураг дээр татгалзсан хувь 42%-иас 64% болж, худал "
             "дохио 44%-иас 36% болж буурсан. Үлдсэн худал дохио ихэвчлэн гепард, бар зэрэг цоохор том муур.")


def s15_detector(prs):
    s = new_slide(prs)
    title(s, "Детектор: хол, жижиг амьтан")
    figure(s, "detector_far.png", MX + 0.12, 1.72, 7.7)
    x0 = MX + 8.3
    label_box(s, x0, 1.6, SW - MX - x0, 0.75, ["СИМУЛЯЦ — бодит бичлэг биш"], SHUR, size=19)
    text(s, x0, 2.6, SW - MX - x0, 3.0, [
        [("Хол 35%: чоно ", {}), ("33% → 86%", {"bold": True, "color": SHUR})],
        [("Ойр: чоно 94% хэвээр", {})], [("FA: 2.0% → 2.9%", {})],
        [("≈ 185–215 мс/кадр (CPU)", {})],
        [("Вэб = COCO-SSD (хөнгөн, нарийвчлал хэмжээгүй)", {})]], size=19, bullet=True, space=10)
    text(s, x0, 5.85, SW - MX - x0, 1.1, ["Test зургийг саарал дэвсгэрт кадрын өндрийн 35% / 20% болгож тавьсан"],
         size=14, color=INK2)
    notes(s, "Амьтан хол, жижиг байвал төвийн шар хүрээнд дэвсгэр давамгайлдаг. Иймээс FasterRCNN детектор нэмж "
             "туршсан. Энэ туршилт симуляц: test зургийг саарал дэвсгэр дээр жижигрүүлж тавьсан. Кадрын өндрийн "
             "35% хэмжээтэй үед чонын recall 33%-иас 86% болсон, ойр үед өөрчлөгдөөгүй. Вэб хувилбарт илүү хөнгөн "
             "COCO-SSD детектор ашигласан, түүний нарийвчлалыг хэмжээгүй.")


def s16_web(prs):
    s = new_slide(prs)
    title(s, "Вэб програм")
    box(s, MX, 1.6, 3.3, 4.15)
    s.shapes.add_picture(QR_FILE, Inches(MX + 0.4), Inches(1.85), Inches(2.5), Inches(2.5))
    text(s, MX + 0.2, 4.5, 2.9, 1.1, ["erdenez11.github.io/", "malchny-hamgaalagch-"], size=15, color=SLATE,
         bold=True, align=PP_ALIGN.CENTER, space=0)
    text(s, MX, 5.95, 3.3, 1.0, ["Загвар хөтөч дотор ажиллана (ONNX), утсанд ч"], size=15, color=INK2)
    pages = [("Самбар", "өнөөдрийн тойм"), ("Камер", "детектор, дохио, бүтэн дэлгэц"),
             ("Бүртгэл", "илэрсэн амьтны хүснэгт"), ("Тоолол", "анги бүрийн тоо"),
             ("Үр дүн", "CV-ийн тоо"), ("Хэрхэн ажилладаг", "схем, томьёо"), ("Тухай", "төслийн мэдээлэл")]
    x0 = MX + 3.7
    for i, (n, d) in enumerate(pages):
        y = 1.6 + i * 0.6
        label_box(s, x0, y, 2.3, 0.48, [n], OYU if n == "Камер" else SLATE, size=16, radius=0.5)
        text(s, x0 + 2.45, y, 2.0, 0.48, [d], size=15, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    x1 = x0 + 4.65
    w1 = SW - MX - x1
    box(s, x1, 1.6, w1, 4.15, WHITE, 0.04)
    iw = w1 - 0.3
    s.shapes.add_picture(WEB_SHOT, Inches(x1 + 0.15), Inches(1.75), Inches(iw), Inches(iw * 1800 / 1900))
    text(s, x1, 1.75 + iw * 1800 / 1900 + 0.1, w1, 0.4, ["«Үр дүн» хуудас"], size=15, color=INK2,
         align=PP_ALIGN.CENTER)
    label_box(s, x1, 6.0, SW - MX - x1, 0.85, ["Одоо: ДЕМО"], SHUR, size=24)
    notes(s, "Систем вэб програм болж GitHub Pages дээр ажиллаж байгаа — QR кодоор утсаараа нээж болно. Загвар "
             "хөтөч дотор ажилладаг тул зураг сервер рүү явахгүй. Долоон хуудастай: самбар, камер, бүртгэл, тоолол, "
             "үр дүн, хэрхэн ажилладаг, тухай. Одоо демо үзүүлье.")


def s17_limits(prs):
    s = new_slide(prs)
    title(s, "Хязгаарлалт")
    items = [("Цоохор том муур, панда → «аюултай»", "Сургалтад ороогүй амьтныг хамгийн төстэй ангид оруулна"),
             ("Хэрэм, муур заримдаа чоно", "Танихгүй 36 амьтны 36%-д худал дохио хэвээр"),
             ("Test-д чоно 36", "1 зураг = 2.7% — нэг test-ийн тоо ±5 пункт хэлбэлзэнэ"),
             ("Камер: 30 см-т зөв, 1 м+ зайд танигдаагүй", "Хол, жижиг амьтан — FasterRCNN-320-ийн хязгаар"),
             ("Вэб детекторын нарийвчлал хэмжээгүй", "COCO-SSD-г зөвхөн нүдээр шалгасан")]
    for i, (t1, t2) in enumerate(items):
        y = 1.6 + i * 1.05
        box(s, MX, y, SW - 2 * MX, 0.88)
        label_box(s, MX + 0.25, y + 0.17, 0.54, 0.54, [str(i + 1)], SHUR, size=20, radius=0.5)
        text(s, MX + 1.05, y, 5.6, 0.88, [t1], size=21, bold=True, color=SLATE, anchor=MSO_ANCHOR.MIDDLE)
        text(s, MX + 6.8, y, SW - 2 * MX - 7.0, 0.88, [t2], size=18, color=INK2, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "Хязгаарлалт: сургалтад ороогүй цоохор том муур, пандаг аюултай гэж андуурдаг. Test-д чоно 36 л "
             "байгаа тул нэг зураг 2.7% нөлөөлнө. Камераар 30 см-т зөв таньсан ч 1 метрээс хол зургийг таньсангүй.")


def s18_future(prs):
    s = new_slide(prs)
    title(s, "Цаашдын ажил: бодит хашаанд")
    steps = [("Бодит бичлэг", "5 / 20 / 50 м, өдөр / шөнө → video_eval: FA/минут, илрүүлэх хугацаа"),
             ("MegaDetector", "хол, жижиг, шөнийн IR амьтныг олдог детектор → манай LR"),
             ("CLIP / DINOv2 + LR", "x-ийг сайжруулна, z = W·x + b хэвээр"),
             ("Хол, шөнийн өгөгдөл", "scale augmentation, camera trap dataset, хар цагаан augmentation"),
             ("Tracking", "нэг амьтныг олон кадраар дагаж дундажлах → худал дохио буурна"),
             ("Active learning", "эргэлзээтэй кадрыг хадгалж, долоо хоног бүр дахин сургах")]
    for i, (t1, t2) in enumerate(steps):
        y = 1.6 + i * 0.88
        box(s, MX, y, SW - 2 * MX, 0.74)
        label_box(s, MX + 0.22, y + 0.12, 0.5, 0.5, [str(i + 1)], OYU, size=19, radius=0.5)
        text(s, MX + 0.95, y, SW - 2 * MX - 1.2, 0.74,
             [[(t1 + "  ", {"bold": True, "color": SLATE}), ("— " + t2, {"color": INK})]],
             size=19, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "Цаашид бодит хашаанд ашиглахын тулд зургаан алхам төлөвлөсөн. Эхлээд 5, 20, 50 метрт өдөр, шөнийн "
             "бичлэг хийж, минут тутмын худал дохио, илрүүлэх хугацааг хэмжинэ. Дараа нь хол, шөнийн амьтныг олдог "
             "MegaDetector, илүү хүчтэй CLIP эсвэл DINOv2 embedding туршина — LR нь хэвээр. Мөн хол, шөнийн "
             "өгөгдөл нэмж, амьтныг олон кадраар дагаж, эргэлзээтэй кадраар долоо хоног бүр дахин сургана.")


def s19_system(prs):
    s = new_slide(prs)
    title(s, "Бодит систем")
    y0, h = 1.75, 1.5
    label_box(s, MX, y0, 2.6, h, ["Камер", [("нарийн өнцөг / 4K", {"size": 15, "bold": False})],
                                  [("+ шөнийн IR", {"size": 15, "bold": False})]], SLATE, size=22)
    arrow(s, MX + 2.7, y0 + h / 2, MX + 3.2, y0 + h / 2)
    label_box(s, MX + 3.3, y0, 3.3, h, ["Edge компьютер",
                                        [("детектор → CNN → LR", {"size": 16, "bold": False})]], OYU, size=22)
    outs = [("Сирен / гэрэл", SHUR), ("Утсанд SMS / 4G мэдэгдэл", SLATE), ("Бүртгэл", GREY)]
    xo, wo, ho = MX + 7.5, SW - 2 * MX - 7.5, 0.44
    for i, (t, c) in enumerate(outs):
        yo = y0 + i * (ho + 0.09)
        label_box(s, xo, yo, wo, ho, [t], c, size=17, radius=0.25)
        arrow(s, MX + 6.7, y0 + h / 2, xo - 0.06, yo + ho / 2)
    # тэжээл
    yp = 3.85
    label_box(s, MX, yp, 6.6, 0.75, [[("Тэжээл:  ", {}), ("нарны панель → MPPT → халаагууртай LiFePO4",
                                                         {"bold": False})]], OYU_SOFT, color=SLATE, size=18)
    arrow(s, MX + 1.3, yp - 0.04, MX + 1.3, y0 + h + 0.06)
    arrow(s, MX + 4.95, yp - 0.04, MX + 4.95, y0 + h + 0.06)
    # доод: пикселийн тооцоо + гол хэмжүүр
    yb = 4.95
    box(s, MX, yb, 8.0, 1.95)
    text(s, MX + 0.3, yb + 0.15, 7.5, 1.7, [
        [("Чоно 50 м-т хэдэн пиксел вэ?", {"bold": True, "color": SLATE})],
        [("px = N · L / (2D · tan(HFOV/2)),  N = 1920 px, L = 1 м", {"size": 16, "color": INK2})],
        [("90° камер: ≈ 19 px", {"bold": True, "color": SHUR}), ("  — хэт жижиг", {})],
        [("30° камер: ≈ 72 px", {"bold": True, "color": OYU}), ("  — 3.7 дахин том", {})]],
        size=19, space=4)
    box(s, MX + 8.4, yb, SW - 2 * MX - 8.4, 1.95, SLATE)
    text(s, MX + 8.7, yb + 0.2, SW - 2 * MX - 9.0, 1.6, [
        [("Гол хэмжүүр", {"size": 17, "color": RGBColor(0xC9, 0xD4, 0xDA)})],
        [("Худал дохио", {"size": 28, "bold": True, "color": WHITE})],
        [("шөнө тутамд", {"size": 28, "bold": True, "color": WHITE})]], space=2)
    notes(s, "Бодит систем ийм байна. Нарийн өнцөгтэй, шөнийн IR камер edge компьютерт зураг өгнө, тэнд детектор, "
             "CNN, LR ажиллаж, махчин бол сирен, гэрэл асааж, утсанд мэдэгдэл илгээж, бүртгэнэ. Тэжээлийг нарны "
             "панель, MPPT, хүйтэнд халаагууртай LiFePO4 батарей өгнө. Камерын өнцөг чухал: 90 градусын камерт "
             "50 метрт чоно ердөө 19 пиксел, 30 градуст 72 пиксел болно. Гол хэмжүүр нь шөнөд хэдэн худал дохио "
             "өгч байгаа вэ гэдэг.")


def s20_thanks(prs):
    s = new_slide(prs, dark=True)
    text(s, MX + 0.2, 2.2, 8.0, 1.4, ["Баярлалаа"], size=66, bold=True, color=WHITE)
    text(s, MX + 0.2, 3.65, 8.0, 0.8, ["Асуулт?"], size=36, color=RGBColor(0x7F, 0xD1, 0xCC))
    text(s, MX + 0.2, 5.0, 8.0, 0.5, [WEB_URL], size=18, color=RGBColor(0xC9, 0xD4, 0xDA))
    box(s, 9.35, 1.95, 3.2, 3.2, WHITE, 0.04)
    s.shapes.add_picture(QR_FILE, Inches(9.55), Inches(2.15), Inches(2.8), Inches(2.8))
    notes(s, "Анхаарал хандуулсанд баярлалаа. Вэб хуудсыг энэ QR кодоор утсаараа нээж туршиж болно. "
             "Асуулт байвал хариулахад бэлэн байна.")


SLIDES = [s01_title, s02_problem, s03_goal, s04_related, s05_pipeline, s06_cnn, s07_lr, s08_rule, s09_dataset,
          s10_clean, s11_leak, s12_results, s13_curve, s14_unknown, s15_detector, s16_web, s17_limits,
          s18_future, s19_system, s20_thanks]


def main():
    make_qr(QR_FILE)
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(SW), Inches(SH)
    for f in SLIDES:
        f(prs)
    prs.save(OUT_FILE)
    print("Хадгалсан:", OUT_FILE, "—", len(prs.slides), "слайд")


if __name__ == "__main__":
    main()
