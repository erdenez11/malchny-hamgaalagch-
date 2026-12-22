"""
audit_html.py — audit_<анги>.csv-ээс зурагтай HTML хуудас хийнэ (хүн нүдээр шалгахад).

!!! Зураг УСТГАХГҮЙ, ЗӨӨХГҮЙ — зөвхөн уншиж, жижиг хуулбарыг HTML дотор хадгална. !!!

- Зөвхөн сэжигтэй зургууд, хамгийн сэжигтэй нь дээрээ (audit.py-ийн эрэмбээр).
- Давхардсан хос (cos >= DUP_COS) хажуу хажуудаа нэг хүрээнд.
- Зураг бүрт "Хасах" checkbox; доод талд "Жагсаалт хуулах" товч -> файлын нэрс clipboard-д.
- Зургууд base64 хэлбэрээр HTML дотор -> интернэт, өөр файл шаардахгүй, нэг файл.

Ажиллуулах:  python tools/audit_html.py          (чоно — анхдагч)
             python tools/audit_html.py goat
Гаралт    :  audit_<анги>.html
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # animal_guard/
sys.path.insert(0, ROOT); os.chdir(ROOT)   # common.py-г олж, dataset/ зэрэг замыг root-оос уншина
import base64
import csv
import html
import os
import sys
import cv2
from audit import DEFAULT_CLASS, DUP_COS, OUT_PATTERN
from common import MN_NAME, read_image

THUMB = 220            # жижиг зургийн урт тал, пиксел
JPEG_Q = 80
HTML_PATTERN = "audit_{}.html"


def thumb_b64(path):
    """Зургийг жижигрүүлж base64 JPEG болгоно (эх файл өөрчлөгдөхгүй)."""
    img = read_image(path)
    if img is None:
        return ""
    h, w = img.shape[:2]
    s = THUMB / max(h, w)
    if s < 1:
        img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, JPEG_Q])
    return base64.b64encode(buf).decode() if ok else ""


def read_rows(cls):
    path = OUT_PATTERN.format(cls)
    if not os.path.exists(path):
        raise SystemExit(f"{path} алга — эхлээд python tools/audit.py {cls}")
    with open(path, encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f) if r["suspicious"] == "1"]


def group_pairs(rows):
    """Эрэмбээ хадгалж, давхардсан хосыг нэг бүлэг болгоно -> [[мөр], [мөр, мөр], ...]."""
    by_file = {r["file"]: r for r in rows}
    used, groups = set(), []
    for r in rows:
        if r["file"] in used:
            continue
        g = [r]
        mate = by_file.get(r["nearest"])
        if float(r["nearest_cos"]) >= DUP_COS and mate and mate["file"] not in used:
            g.append(mate)
        used.update(x["file"] for x in g)
        groups.append(g)
    return groups


def card(no, r):
    e = html.escape
    src = thumb_b64(r["file"])
    pred = r["model_pred"]
    pred_txt = f"{MN_NAME.get(pred, pred)} ({pred})"
    reasons = "".join(f"<li>{e(x.strip())}</li>" for x in r["reasons"].split(";") if x.strip())
    return f"""
  <div class="card">
    <img src="data:image/jpeg;base64,{src}" alt="{e(r['file'])}">
    <label class="rm"><input type="checkbox" value="{e(r['file'])}"> Хасах</label>
    <div class="no">#{no} <span class="n">{r['n_reasons']} шалтгаан</span></div>
    <div class="fn">{e(r['file'])}</div>
    <div class="pred">Загвар: <b>{e(pred_txt)}</b>, p_{e(r['class'])} = {e(r['p_label'])}</div>
    <ul>{reasons}</ul>
  </div>"""


PAGE = """<!DOCTYPE html>
<html lang="mn"><head><meta charset="utf-8">
<title>Audit — {title}</title>
<style>
 body {{ font-family: Segoe UI, Arial, sans-serif; margin: 20px; background: #f4f4f4; color: #222; }}
 h1 {{ margin: 0 0 4px; }} .sub {{ color: #555; margin-bottom: 16px; }}
 .grid {{ display: flex; flex-wrap: wrap; gap: 14px; align-items: flex-start; }}
 .pair {{ display: flex; gap: 8px; padding: 8px; border: 3px dashed #d08000; border-radius: 10px;
          background: #fff4e0; position: relative; }}
 .pair::before {{ content: "Давхардсан хос"; position: absolute; top: -12px; left: 10px;
                  background: #d08000; color: #fff; font-size: 12px; padding: 1px 8px; border-radius: 8px; }}
 .card {{ width: 240px; background: #fff; border-radius: 8px; padding: 10px; box-shadow: 0 1px 3px #0003;
          font-size: 13px; }}
 .card.checked {{ outline: 3px solid #c62828; background: #ffebee; }}
 .card img {{ width: 220px; height: 220px; object-fit: contain; background: #ddd; display: block; margin: auto; }}
 .rm {{ display: block; margin: 6px 0; font-weight: bold; color: #c62828; cursor: pointer; }}
 .no {{ font-weight: bold; }} .n {{ color: #888; font-weight: normal; }}
 .fn {{ font-family: Consolas, monospace; word-break: break-all; color: #333; }}
 .pred {{ margin-top: 4px; }} ul {{ margin: 6px 0 0; padding-left: 18px; color: #444; }}
 .bar {{ position: sticky; bottom: 0; background: #263238; color: #fff; padding: 12px; margin-top: 20px;
         border-radius: 8px; display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }}
 button {{ font-size: 15px; padding: 8px 16px; cursor: pointer; }}
 textarea {{ width: 100%; height: 90px; font-family: Consolas, monospace; display: none; }}
</style></head><body>
<h1>Сэжигтэй зургууд — {title}</h1>
<div class="sub">{n_sus} сэжигтэй зураг (нийт {n_groups} бүлэг). Хамгийн сэжигтэй нь дээрээ.
Энэ хуудас зураг устгахгүй, зөөхгүй — зөвхөн жагсаалт хуулна. Чагт хөтөчид хадгалагдана.</div>
<div class="grid">{body}
</div>
<div class="bar">
 <button id="copy">Жагсаалт хуулах</button>
 <button id="clear">Чагтыг арилгах</button>
 <span id="count">0 файл чагтлагдсан</span> <span id="msg"></span>
 <textarea id="out" readonly></textarea>
</div>
<script>
const KEY = "audit_{cls}_checked";
const boxes = [...document.querySelectorAll('input[type=checkbox]')];
const saved = new Set(JSON.parse(localStorage.getItem(KEY) || "[]"));
function picked() {{ return boxes.filter(b => b.checked).map(b => b.value); }}
function update() {{
  boxes.forEach(b => b.closest('.card').classList.toggle('checked', b.checked));
  document.getElementById('count').textContent = picked().length + " файл чагтлагдсан";
  localStorage.setItem(KEY, JSON.stringify(picked()));
}}
boxes.forEach(b => {{ b.checked = saved.has(b.value); b.addEventListener('change', update); }});
update();
document.getElementById('copy').onclick = async () => {{
  const text = picked().join("\\n");
  const out = document.getElementById('out'), msg = document.getElementById('msg');
  out.value = text; out.style.display = "block";
  try {{ await navigator.clipboard.writeText(text); }}
  catch (e) {{ out.select(); document.execCommand('copy'); }}
  msg.textContent = picked().length + " нэр clipboard-д хуулагдлаа";
}};
document.getElementById('clear').onclick = () => {{ boxes.forEach(b => b.checked = false); update(); }};
</script>
</body></html>
"""


def main():
    cls = next((a for a in sys.argv[1:] if not a.startswith("-")), DEFAULT_CLASS)
    rows = read_rows(cls)
    groups = group_pairs(rows)
    parts, no = [], 0
    for g in groups:
        cards = []
        for r in g:
            no += 1
            cards.append(card(no, r))
        parts.append(f'\n <div class="pair">{"".join(cards)}\n </div>' if len(g) > 1 else cards[0])
    out = HTML_PATTERN.format(cls)
    with open(out, "w", encoding="utf-8") as f:
        f.write(PAGE.format(title=f"{MN_NAME[cls]} ({cls})", cls=cls, n_sus=len(rows),
                            n_groups=len(groups), body="".join(parts)))
    n_pairs = sum(len(g) > 1 for g in groups)
    print(f"{out}: {len(rows)} зураг, {n_pairs} давхардсан хос, {os.path.getsize(out) // 1024} KB")


if __name__ == "__main__":
    main()
