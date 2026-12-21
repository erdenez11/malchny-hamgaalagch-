# -*- coding: utf-8 -*-
# C_steppe.html -> C_A_photo / C_B_line / C_R_anim (зөвхөн нэвтрэх дэлгэцийн арын хэсэг ялгаатай)
# Ажиллуулах: python design_preview/make_variants.py  (C_steppe.html-ийг засаад дахин ажиллуулна)
import sys
import os
D = os.path.dirname(os.path.abspath(__file__)) + os.sep
base = open(D + 'C_steppe.html', encoding='utf-8').read()

def sub(s, a, b):
    assert s.count(a) == 1, ('NOT FOUND/NOT UNIQUE', a[:80])
    return s.replace(a, b)

# ---------- Нийтлэг өөрчлөлт ----------
s = base
# 1) Лого — энгийн геометр: тэнгэрийн хаяа + хагас нар
start = s.index('<symbol id="logo"'); end = s.index('</symbol>', start) + len('</symbol>')
s = s[:start] + '''<symbol id="logo" viewBox="0 0 40 40">
      <rect x="1" y="1" width="38" height="38" rx="9" fill="#1F4D3A"/>
      <path d="M12.5 24a7.5 7.5 0 0 1 15 0z" fill="#E0A21B"/>
      <path d="M8 24h24M12 29h16" stroke="#F3EEE4" stroke-width="2" stroke-linecap="round"/>
    </symbol>''' + s[end:]
s = sub(s, '<!-- Лого: нар (шар) + өлзий хээ (энгийнчилсэн) -->', '<!-- Лого: энгийн геометр — тэнгэрийн хаяа + нар -->')
# 2) Цэсний ирмэгийн хээг хасна (хээ зөвхөн нэвтрэх картын дээд ирмэгт)
s = sub(s, '''  /* Цэсний баруун ирмэгт нарийн алхан хээ */
  .side::after { content: ""; position: absolute; top: 0; bottom: 0; right: 0; width: 6px;
                 background: var(--meander) 0 0 / 6px 8px repeat-y; opacity: .45; }
''', '')
s = sub(s, '''    .side::after { top: auto; bottom: 0; left: 0; right: 0; width: auto; height: 5px; background-size: 8px 6px; background-repeat: repeat-x; transform: none; }
''', '')
s = sub(s, '/* Алхан хээ (меандр) — зөвхөн лого, цэсний ирмэг, нэвтрэх дэлгэцэнд */', '/* Алхан хээ (меандр) — зөвхөн нэвтрэх картын дээд ирмэгт, маш бүдэг */')
s = sub(s, 'background: var(--meander) 0 0 / 7px 9.3px repeat-x; opacity: .55; }', 'background: var(--meander) 0 0 / 7px 9.3px repeat-x; opacity: .22; }')
# 3) Typography, зай — чимэглэлгүйгээр
s = sub(s, ".head { display: flex; justify-content: space-between; align-items: flex-end; gap: 12px 20px; flex-wrap: wrap; margin-bottom: 22px; }\n  .head h1 { font-size: 1.75rem; font-weight: 700; letter-spacing: -.02em; }\n  .head p { margin: 4px 0 0; color: var(--ink2); }",
        ".head { display: flex; justify-content: space-between; align-items: flex-end; gap: 12px 20px; flex-wrap: wrap; margin-bottom: 28px; }\n  .head h1 { font-size: 2.1rem; font-weight: 700; letter-spacing: -.03em; line-height: 1.1; }\n  .head p { margin: 6px 0 0; color: var(--ink2); }")
s = sub(s, ".sec-title { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin: 28px 0 12px; }\n  .sec-title h2 { font-size: 1.05rem; font-weight: 700; }",
        ".sec-title { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin: 36px 0 14px; }\n  .sec-title h2 { font-size: .78rem; font-weight: 700; letter-spacing: .09em; text-transform: uppercase; color: var(--ink2); }")
s = sub(s, ".card > h2 { font-size: 1rem; font-weight: 700; margin-bottom: 4px; }", ".card > h2 { font-size: 1.05rem; font-weight: 700; letter-spacing: -.01em; margin-bottom: 4px; }")
s = sub(s, ".grid { display: grid; gap: 16px; }", ".grid { display: grid; gap: 20px; }")
s = sub(s, '<div class="grid g-wide" style="margin-top:16px">', '<div class="grid g-wide" style="margin-top:20px">')
s = sub(s, ".card { background: var(--paper); border: 1px solid var(--line); border-radius: var(--r); padding: 20px;", ".card { background: var(--paper); border: 1px solid var(--line); border-radius: var(--r); padding: 22px;")
s = sub(s, ".tile .v { font-size: 2.75rem;", ".tile .v { font-size: 3rem;")
s = sub(s, "main { padding: 28px clamp(16px, 3vw, 44px) 56px; min-width: 0; }", "main { padding: 32px clamp(16px, 3.2vw, 48px) 64px; min-width: 0; }")
s = sub(s, ".tile .k { color: var(--ink2); font-size: .9rem; font-weight: 500; }", ".tile .k { color: var(--ink2); font-size: .82rem; font-weight: 600; letter-spacing: .02em; }")
# 4) Нэвтрэх дэлгэцийн арын хэсгийг хувилбараар солих цэгүүд
lstart = s.index('  <svg class="land"'); lend = s.index('</svg>', s.index('<rect y="868"')) + len('</svg>')
s = s[:lstart] + '@@BG@@' + s[lend:]
s = sub(s, ".login { position: fixed; inset: 0; z-index: 100; display: grid; place-items: center; padding: 24px; overflow: auto; background: #EFE6D3; }\n  .login .land { position: absolute; inset: 0; width: 100%; height: 100%; }",
        ".login { position: fixed; inset: 0; z-index: 100; display: grid; place-items: center; padding: 24px; overflow: auto; background: #1E2A22; }\n  .bg { position: absolute; inset: 0; overflow: hidden; pointer-events: none; }\n  .bg > * { position: absolute; }\n  .login-foot { position: absolute; left: 0; right: 0; bottom: 0; display: flex; justify-content: space-between; gap: 12px; padding: 14px 20px;\n                color: rgba(255, 255, 255, .72); font-size: .78rem; pointer-events: none; }\n  .login-foot a { color: inherit; pointer-events: auto; }\n  @media (max-width: 520px) { .login-foot span:first-child { display: none; } .login-foot { justify-content: flex-end; } }\n  /* Удаан хөдөлгөөн steps(N): N ≈ шилжих зай (px) → 1 алхам ≈ 1 px, нүдэнд жигд, харин 60 биш ~2–13 кадр/сек → CPU бага */\n  /* Хөдөлгөөн: зөвхөн нэвтрэх дэлгэцэд. Нэвтэрсний дараа (.authed) болон reduced-motion үед зогсоно */\n  html.authed .login * { animation-play-state: paused !important; }\n  @media (prefers-reduced-motion: reduce) { .login *, .login *::before, .login *::after { animation: none !important; } }\n@@CSS@@")
s = sub(s, "    login.hidden = id !== 'login';", "    login.hidden = id !== 'login';\n    document.documentElement.classList.toggle('authed', id !== 'login');")
s = sub(s, '</body>', '@@JS@@\n</body>')

def build(name, title, css, bg, js=''):
    out = s.replace('@@CSS@@', css).replace('@@BG@@', bg).replace('@@JS@@', js)
    out = sub(out, '<title>Малчны хамгаалагч — дизайн C «Тал нутаг» (статик жишээ)</title>', f'<title>Малчны хамгаалагч — {title} (статик жишээ)</title>')
    assert '@@' not in out
    open(D + name, 'w', encoding='utf-8', newline='\n').write(out)
    print('wrote', name, len(out.encode()) // 1024, 'KB')

# Давхар ашиглах: tile хийх боломжтой манан/үүлний бүтэц (feTurbulence, нэг удаа raster болно)
def noise_url(w, h, fx, fy, oct, seed, a, b):
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}'><filter id='f' x='0' y='0' width='100%' height='100%'>"
           f"<feTurbulence type='fractalNoise' baseFrequency='{fx} {fy}' numOctaves='{oct}' seed='{seed}' stitchTiles='stitch'/>"
           f"<feColorMatrix values='0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  {a} 0 0 0 {b}'/></filter>"
           f"<rect width='100%' height='100%' filter='url(%23f)'/></svg>")
    return 'url("data:image/svg+xml,' + svg.replace('<', '%3C').replace('>', '%3E').replace('"', "'") + '")'

# ================= A: гэрэл зураг =================
A_CSS = '''  /* ===== A: гэрэл зураг + Ken Burns + манан ===== */
  .bg .photo { inset: 0; background: url(img/steppe_tsambagarav_2560.webp) center 70% / cover; transform-origin: 58% 62%;
               animation: kenburns 30s steps(120) infinite alternate; will-change: transform; }
  /* Утас: 1280 px хувилбар (≈ 3 дахин бага файл) */
  @media (max-width: 860px) { .bg .photo { background-image: url(img/steppe_tsambagarav_1280.webp); } }
  @keyframes kenburns { from { transform: scale(1); } to { transform: scale(1.08); } }
  /* Overlay: зургийг бүхэлд нь бүрхэхгүй — доод хэсэг бараан (footer), картын ард л зөөлөн бараан; тэнгэр, уул тод */
  .bg .shade { inset: 0; background:
      radial-gradient(520px 440px at 50% 50%, rgba(12, 28, 21, .42), transparent 72%),
      linear-gradient(0deg, rgba(12, 28, 21, .78) 0%, rgba(12, 28, 21, .38) 22%, transparent 48%); }
  .bg .mist { left: -100vw; width: 200vw; height: 46%; bottom: 8%; background: NOISE1 0 0 / 100vw 100% repeat-x;
              -webkit-mask-image: linear-gradient(transparent, #000 35%, #000 65%, transparent); mask-image: linear-gradient(transparent, #000 35%, #000 65%, transparent);
              opacity: .26; animation: drift 110s steps(1440) infinite; will-change: transform; }
  .bg .mist.m2 { bottom: 24%; height: 34%; opacity: .18; background-image: NOISE2; animation-duration: 160s; animation-direction: reverse; }
  @keyframes drift { from { transform: translate3d(0, 0, 0); } to { transform: translate3d(50%, 0, 0); } }
'''.replace('NOISE1', noise_url(1200, 400, .002, .005, 4, 4, 1.6, -.72)).replace('NOISE2', noise_url(1200, 400, .0018, .004, 4, 11, 1.6, -.74))
A_BG = '''  <div class="bg" aria-hidden="true">
    <div class="photo"></div>
    <div class="shade"></div>
    <div class="mist"></div>
    <div class="mist m2"></div>
  </div>
  <div class="login-foot"><span>Цамбагарав, Монгол</span><span>Зураг: <a href="https://unsplash.com/@ariungoo" target="_blank" rel="noopener">Ariungoo Batzorig</a> / Unsplash</span></div>
'''

# ================= Уулын нурууны үүсгүүр (B, R) — тогтмол seed, нэг удаа зурна =================
RIDGE_JS = '''
  // ===== Уулын нуруу: midpoint displacement (seed тогтмол → үргэлж ижил дүр) =====
  function rng(seed) { return () => (seed = (seed * 16807) % 2147483647) / 2147483647; }
  function ridge(seed, y, amp, rough, W = 1600) {
    const r = rng(seed), n = 128, pts = new Array(n + 1);
    pts[0] = y + (r() - .5) * amp; pts[n] = y + (r() - .5) * amp;
    for (let step = n, a = amp; step > 1; step /= 2, a *= rough)
      for (let i = step / 2; i < n; i += step) pts[i] = (pts[i - step / 2] + pts[i + step / 2]) / 2 + (r() - .5) * a;
    return pts.map((v, i) => [i * W / n, v]);
  }
  const line = p => 'M' + p.map(q => q[0].toFixed(1) + ' ' + q[1].toFixed(1)).join('L');
'''

# ================= B: нимгэн контур =================
B_CSS = '''  /* ===== B: нимгэн уулын контур + өндрийн шугам ===== */
  .login { background: linear-gradient(180deg, #E9EEE9 0%, #F2EEE4 48%, #E8E1D1 100%); }
  .bg .glow { inset: 0; background: radial-gradient(60% 45% at 72% 30%, rgba(224, 162, 27, .16), transparent 70%); }
  .bg svg { left: -3%; width: 106%; height: 100%; }
  .bg .topo { animation: topo 60s steps(30) infinite alternate; will-change: transform; }
  .bg .r1 { animation: pan 48s steps(36) infinite alternate; will-change: transform; }
  .bg .r2 { animation: pan 64s steps(36) infinite alternate-reverse; will-change: transform; }
  @keyframes topo { from { transform: translate3d(-1%, 0, 0); } to { transform: translate3d(1%, -1%, 0); } }
  @keyframes pan { from { transform: translate3d(-1.2%, 0, 0); } to { transform: translate3d(1.2%, 0, 0); } }
  .login-foot { color: var(--ink2); }
'''
B_BG = '''  <div class="bg" aria-hidden="true">
    <div class="glow"></div>
    <svg class="topo" id="bgTopo" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice"></svg>
    <svg class="r1" id="bgR1" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMax slice"></svg>
    <svg class="r2" id="bgR2" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMax slice"></svg>
  </div>
  <div class="login-foot"><span>Малчны хамгаалагч · Тал нутгийн хяналт</span><span>Өндрийн шугам — жишээ, бодит газрын зураг биш</span></div>
'''
B_JS = '<script>' + RIDGE_JS + '''
  // ===== B: өндрийн шугам (оргилын эргэн тойронд гажуудсан цагираг) + нимгэн нуруу =====
  (function () {
    const G = '#1F4D3A';
    function rings(cx, cy, n, gap, seed) {
      const r = rng(seed), ph = [r() * 6.28, r() * 6.28, r() * 6.28]; let d = '';
      for (let k = 1; k <= n; k++) {
        const R = k * gap; let p = '';
        for (let i = 0; i <= 96; i++) {
          const t = i / 96 * 6.2832;
          const w = 1 + .16 * Math.sin(2 * t + ph[0]) + .09 * Math.sin(3 * t + ph[1] + k * .15) + .05 * Math.sin(5 * t + ph[2]);
          p += (i ? 'L' : 'M') + (cx + Math.cos(t) * R * w * 1.35).toFixed(1) + ' ' + (cy + Math.sin(t) * R * w * .8).toFixed(1);
        }
        d += `<path d="${p}Z" fill="none" stroke="${G}" stroke-width="${k % 5 ? 1 : 1.5}" opacity="${k % 5 ? .10 : .18}"/>`;
      }
      return d;
    }
    document.getElementById('bgTopo').innerHTML = rings(380, 250, 16, 26, 7) + rings(1250, 640, 14, 28, 19) + rings(1480, 120, 8, 30, 3);
    const R = (id, specs) => document.getElementById(id).innerHTML = specs.map(([seed, y, amp, rough, op, w]) => {
      const p = ridge(seed, y, amp, rough);
      return `<path d="${line(p)}L1600 900L0 900Z" fill="${G}" opacity="${op * .12}"/><path d="${line(p)}" fill="none" stroke="${G}" stroke-width="${w}" opacity="${op}"/>`;
    }).join('');
    R('bgR1', [[5, 560, 220, .55, .28, 1], [12, 620, 180, .55, .40, 1.2]]);
    R('bgR2', [[31, 700, 140, .5, .55, 1.3], [44, 780, 70, .5, .75, 1.5]]);
  })();
</script>'''

# ================= R: бодитод ойр хөдөлгөөнт ландшафт (зөвхөн код) =================
R_CSS = '''  /* ===== R: олон давхар уул (atmospheric perspective), газрын бүтэц, үүл, манан, өвс ===== */
  .login { background: linear-gradient(180deg, #8FA7B4 0%, #B6C4C6 34%, #DCD9C9 58%, #E9E0CB 70%); }
  /* Зөөлөн нарны гэрэл — дугуй биш, зөвхөн туяа */
  .bg .sunlight { inset: 0; background: radial-gradient(45% 38% at 74% 44%, rgba(255, 230, 170, .55), rgba(255, 220, 150, .12) 55%, transparent 75%); }
  .bg .cloud { left: -100vw; width: 200vw; top: 4%; height: 40%; background: CLOUD1 0 0 / 100vw 100% repeat-x; opacity: .55;
               -webkit-mask-image: linear-gradient(transparent, #000 30%, #000 55%, transparent); mask-image: linear-gradient(transparent, #000 30%, #000 55%, transparent);
               animation: drift 180s steps(1440) infinite; will-change: transform; }
  .bg .cloud.c2 { top: 16%; height: 30%; opacity: .35; background-image: CLOUD2; animation-duration: 260s; }
  .bg .layer { left: -2%; width: 104%; bottom: 0; height: 100%; will-change: transform; }
  .bg .layer svg { width: 100%; height: 100%; display: block; }
  .bg .l1 { animation: pan 90s steps(24) infinite alternate; }
  .bg .l2 { animation: pan 70s steps(24) infinite alternate-reverse; }
  .bg .l3 { animation: pan 55s steps(24) infinite alternate; }
  .bg .haze { left: -100vw; width: 200vw; height: 24%; background: HAZE 0 0 / 100vw 100% repeat-x; opacity: .45;
              -webkit-mask-image: linear-gradient(transparent, #000 40%, #000 60%, transparent); mask-image: linear-gradient(transparent, #000 40%, #000 60%, transparent);
              animation: drift 140s steps(1440) infinite reverse; will-change: transform; }
  .bg .h1 { bottom: 33%; } .bg .h2 { bottom: 15%; height: 18%; opacity: .30; animation-duration: 200s; animation-direction: normal; }
  .bg .grass { left: -1%; width: 102%; bottom: -2px; height: 12%; transform-origin: 50% 100%; animation: sway 7s steps(14) infinite alternate; will-change: transform; }
  .bg .grass.g2 { animation-duration: 9s; animation-delay: -3s; }
  .bg .grass svg { width: 100%; height: 100%; display: block; }
  @keyframes drift { from { transform: translate3d(0, 0, 0); } to { transform: translate3d(50%, 0, 0); } }
  @keyframes pan { from { transform: translate3d(-.8%, 0, 0); } to { transform: translate3d(.8%, 0, 0); } }
  @keyframes sway { from { transform: skewX(-2deg); } to { transform: skewX(2deg); } }
  /* Доод хэсэг бараан — карт, footer уншигдана */
  .bg .floor { inset: auto 0 0 0; height: 30%; background: linear-gradient(transparent, rgba(22, 34, 24, .55)); }
'''.replace('CLOUD1', noise_url(1400, 360, .0022, .007, 4, 2, 1.9, -.92)).replace('CLOUD2', noise_url(1400, 300, .003, .009, 4, 9, 1.9, -.95)).replace('HAZE', noise_url(1200, 200, .002, .02, 2, 5, 1.4, -.55))
R_BG = '''  <div class="bg" aria-hidden="true" id="bgR">
    <div class="sunlight"></div>
    <div class="cloud"></div>
    <div class="cloud c2"></div>
  </div>
  <div class="login-foot"><span>Малчны хамгаалагч · Тал нутгийн хяналт</span><span>Ландшафт кодоор зурсан (SVG)</span></div>
'''
R_JS = '<script>' + RIDGE_JS + '''
  // ===== R: давхарга бүр тусдаа div (CSS transform-оор хөдөлнө → дахин зурахгүй) =====
  (function () {
    const bg = document.getElementById('bgR');
    // Газрын бүтэц: feTurbulence-ийг нэг удаа raster болгоод зөвхөн ойрын давхаргад
    const TEX = `<filter id="tex" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".012 .06" numOctaves="4" seed="8" result="n"/>
      <feColorMatrix in="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.1 .62" result="d"/><feComposite in="d" in2="SourceGraphic" operator="in" result="dd"/>
      <feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="dd"/></feMerge></filter>`;
    // [seed, өндөр, далайц, барзгар, дээд өнгө, доод өнгө (хөндийн манан), бүтэцтэй эсэх]
    const L = [
      [3, 470, 260, .56, '#A9B9C2', '#C7CFCC', 0],   // хамгийн алс — цайвар хөх
      [17, 540, 230, .55, '#90A3A8', '#B9C1B9', 0],
      [29, 610, 170, .52, '#788E85', '#A5AE98', 0],
      [41, 690, 110, .50, '#65795E', '#8A946F', 1],  // ойрын толгод — ногоон
      [57, 790, 50, .45, '#56683F', '#6A7748', 1],   // тал
    ];
    const group = [['l1', [0, 1]], ['l2', [2]], ['l3', [3, 4]]];
    let hazeAt = { l2: 'h1', l3: 'h2' };
    group.forEach(([cls, idx]) => {
      if (hazeAt[cls]) { const h = document.createElement('div'); h.className = 'haze ' + hazeAt[cls]; bg.appendChild(h); }
      const d = document.createElement('div'); d.className = 'layer ' + cls;
      let defs = TEX, body = '';
      idx.forEach(i => {
        const [seed, y, amp, rough, top, bot, tex] = L[i];
        defs += `<linearGradient id="g${i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${top}"/><stop offset=".55" stop-color="${bot}"/></linearGradient>`;
        body += `<path d="${line(ridge(seed, y, amp, rough))}L1600 900L0 900Z" fill="url(#g${i})"${tex ? ' filter="url(#tex)"' : ''}/>`;
      });
      d.innerHTML = `<svg viewBox="0 0 1600 900" preserveAspectRatio="xMidYMax slice"><defs>${defs}</defs>${body}</svg>`;
      bg.appendChild(d);
    });
    // Өвс: нимгэн иш (1 px), 2 бүлэг өөр хурдаар бага зэрэг найгана
    const r = rng(77);
    for (const g of ['', ' g2']) {
      let p = '';
      for (let i = 0; i < 260; i++) {
        const x = r() * 1600, h = 20 + r() * 55, lean = (r() - .5) * 14;
        p += `M${x.toFixed(1)} 100Q${(x + lean * .4).toFixed(1)} ${(100 - h * .6).toFixed(1)} ${(x + lean).toFixed(1)} ${(100 - h).toFixed(1)}`;
      }
      const d = document.createElement('div'); d.className = 'grass' + g;
      d.innerHTML = `<svg viewBox="0 0 1600 100" preserveAspectRatio="none"><path d="${p}" fill="none" stroke="${g ? '#4A5A33' : '#5E6E40'}" stroke-width="1" opacity=".8"/></svg>`;
      bg.appendChild(d);
    }
    const f = document.createElement('div'); f.className = 'floor'; bg.appendChild(f);
  })();
</script>'''

build('C_A_photo.html', 'дизайн C-A «Гэрэл зураг»', A_CSS, A_BG)

# ---------- A-д сонгосон лого 3: бамбай + өлзий (logos.html) ----------
# Цайвар дэвсгэр (нэвтрэх карт): ногоон бамбай + шар өлзий. Бараан дэвсгэр (зүүн цэс): элсэн бамбай + шар өлзий.
def olzii_symbol(sid, shield):
    return f'''<symbol id="{sid}" viewBox="0 0 64 64">
      <path d="M32 3.5 55 11v19.5c0 14.2-9.4 25.3-23 30-13.6-4.7-23-15.8-23-30V11z" fill="{shield}"/>
      <g transform="rotate(45 32 31) translate(32 31) scale(.92) translate(-32 -31)" fill="none" stroke="#E0A21B" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round">
        <rect x="23" y="22" width="18" height="18"/>
        <path d="M29 22v18M35 22v18M23 28h18M23 34h18"/>
        <path d="M23 27A4 4 0 1 1 28 22M36 22A4 4 0 1 1 41 27M41 35A4 4 0 1 1 36 40M28 40A4 4 0 1 1 23 35"/>
      </g>
    </symbol>'''
a = open(D + 'C_A_photo.html', encoding='utf-8').read()
i = a.index('<symbol id="logo"'); j = a.index('</symbol>', i) + len('</symbol>')
a = a[:i] + olzii_symbol('logo-light', '#1F4D3A') + '\n    ' + olzii_symbol('logo-dark', '#F3EEE4') + a[j:]
a = sub(a, '<!-- Лого: энгийн геометр — тэнгэрийн хаяа + нар -->', '<!-- Лого 3: бамбай + өлзий хээ (цайвар / бараан дэвсгэрт 2 хувилбар) -->')
a = sub(a, '<svg class="logo" width="44" height="44"><use href="#logo"/></svg>', '<svg class="logo" width="44" height="44"><use href="#logo-light"/></svg>')
a = sub(a, '<svg class="logo" width="38" height="38"><use href="#logo"/></svg>', '<svg class="logo" width="38" height="38"><use href="#logo-dark"/></svg>')
a = sub(a, '<link rel="stylesheet" href="../fonts/onest.css">', '<link rel="icon" type="image/svg+xml" href="img/logo_olzii.svg">\n<link rel="stylesheet" href="../fonts/onest.css">')
open(D + 'C_A_photo.html', 'w', encoding='utf-8', newline='\n').write(a)
print('C_A_photo.html: лого 3 тавьсан')
build('C_B_line.html', 'дизайн C-B «Нимгэн шугам»', B_CSS, B_BG, B_JS)
build('C_R_anim.html', 'дизайн C-R «Хөдөлгөөнт ландшафт»', R_CSS, R_BG, R_JS)
