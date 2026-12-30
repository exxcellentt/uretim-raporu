"""Sanal Ofis: bölümlerin durumunu gösteren izometrik fabrika çizimi (SVG)."""
S = 42
CX, OX, OY, EN, BOY = 0.866 * S, 585, 165, 1240, 850
DURUM_RENK = {"Alarm": "#ef4444", "Dikkat": "#f2a600", "Normal": "#0a8f1f"}
ISARET = {"Alarm": "!", "Dikkat": "!", "Normal": "✓"}
# anahtar: (oda x, oda y, tabela, görevli, ten, saç, giysi, tür)
ODALAR = {
    "kompozit": (0.5, 0.6, "KOMPOZİT", "Kompozit Sorumlusu", "#f0c8a0", "#3b2a20", "#257de0", "baret"),
    "fire": (3.9, 0.6, "FİRE", "Fire Sorumlusu", "#e8b48c", "#6b3f22", "#d9482b", "uzun"),
    "durus": (7.3, 0.6, "DURUŞ", "Bakım Sorumlusu", "#c98d62", "#1f1a17", "#4f3fb5", "baret"),
    "boya": (10.7, 0.6, "BOYA HATTI", "Boya Hattı Sorumlusu", "#f3d0b0", "#8a5a2b", "#e0a000", "kisa"),
    "toz": (0.5, 5.2, "TOZ BOYA", "Toz Boya Sorumlusu", "#d9a078", "#2a1d18", "#a3246b", "uzun"),
    "kor": (3.9, 5.2, "KOR HATTI", "Kor Hattı Sorumlusu", "#f0c8a0", "#4a4a4a", "#5c8a1c", "gozluk"),
    "dilme": (7.3, 5.2, "DİLME", "Dilme Sorumlusu", "#b97f55", "#15110f", "#0b8073", "kisa"),
    "profil": (10.7, 5.2, "PROFİL", "Profil Sorumlusu", "#f3d0b0", "#a0643a", "#2f5688", "baret"),
}


def n(x, y, z=0):
    return OX + (x - y) * CX, OY + (x + y) * S / 2 - z


def cok(noktalar, renk, ek=""):
    p = " ".join(f"{a:.1f},{b:.1f}" for a, b in (n(*q) for q in noktalar))
    return f'<polygon points="{p}" fill="{renk}" {ek}/>'


def ton(renk, k):
    r = [int(renk[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{min(255, max(0, round(v * k))):02x}" for v in r)


def kutu(x, y, dx, dy, h, renk, z=0):
    """Önden görünen üç yüzüyle dikdörtgen prizma."""
    a, b, t = x + dx, y + dy, z + h
    return (cok([(x, b, z), (a, b, z), (a, b, t), (x, b, t)], ton(renk, .86))
            + cok([(a, y, z), (a, b, z), (a, b, t), (a, y, t)], ton(renk, .7))
            + cok([(x, y, t), (a, y, t), (a, b, t), (x, b, t)], renk))


def yazi(metin, x, y, z, boy, renk, yuzey="x", kalin=700):
    """Yazıyı duvara ("x": sağ duvar, "y": sol duvar) ya da zemine yatırır."""
    X, Y = n(x, y, z)
    m = {"x": ".866,.5,0,1", "y": ".866,-.5,0,1", "zemin": ".866,.5,-.866,.5"}[yuzey]
    return (f'<text transform="matrix({m},{X:.1f},{Y:.1f})" font-size="{boy}" font-weight="{kalin}" '
            f'fill="{renk}">{metin}</text>')


def agac(X, Y, k=1.0):
    yap = "".join(f'<circle cx="{X + a * k:.0f}" cy="{Y + b * k:.0f}" r="{r * k:.0f}" fill="{c}"/>' for a, b, r, c in (
        (-18, -48, 21, "#4c8f49"), (18, -50, 22, "#5a9f55"), (0, -68, 25, "#6db368"), (-7, -76, 9, "#8cc987")))
    return (f'<ellipse cx="{X}" cy="{Y}" rx="{24 * k:.0f}" ry="{8 * k:.0f}" fill="#000" opacity=".12"/>'
            f'<rect x="{X - 4 * k:.0f}" y="{Y - 34 * k:.0f}" width="{8 * k:.0f}" height="{34 * k:.0f}" fill="#80573a"/>{yap}')


def insan(X, Y, ten, sac, giysi, tur, gecikme):
    bas = Y - 58
    ust = {"baret": f'<path d="M{X - 13} {bas - 2}a13 13 0 0 1 26 0z" fill="#f5b400"/>'
                    f'<rect x="{X - 16}" y="{bas - 3}" width="32" height="3.5" rx="1.7" fill="#dd9d00"/>',
           "uzun": f'<path d="M{X - 13} {bas + 13}V{bas}a13 13 0 0 1 26 0V{bas + 13}h-5V{bas - 1}q-8 1-16-3v17z" fill="{sac}"/>'}
    ust = ust.get(tur, f'<path d="M{X - 12} {bas + 1}a12 12.5 0 0 1 24 0q-6-6-12-6t-12 6z" fill="{sac}"/>')
    if tur == "gozluk":
        ust += "".join(f'<circle cx="{X + a}" cy="{bas + 2}" r="4" fill="#fff" fill-opacity=".5" stroke="#222" '
                       f'stroke-width="1.4"/>' for a in (-5, 5))
    return (f'<ellipse cx="{X}" cy="{Y}" rx="17" ry="6" fill="#000" opacity=".16"/>'
            f'<g class="kisi" style="animation-delay:{gecikme}s">'
            f'<rect x="{X - 8}" y="{Y - 22}" width="7" height="22" rx="3" fill="#2a3446"/>'
            f'<rect x="{X + 1}" y="{Y - 22}" width="7" height="22" rx="3" fill="#2a3446"/>'
            f'<rect x="{X - 16}" y="{Y - 45}" width="7" height="23" rx="3.5" fill="{ton(giysi, .82)}"/>'
            f'<rect x="{X + 9}" y="{Y - 45}" width="7" height="23" rx="3.5" fill="{ton(giysi, .82)}"/>'
            f'<rect x="{X - 11}" y="{Y - 47}" width="22" height="28" rx="6" fill="{giysi}"/>'
            f'<circle cx="{X}" cy="{bas}" r="11.5" fill="{ten}"/>'
            f'<circle cx="{X - 4}" cy="{bas + 2}" r="1.4" fill="#222"/><circle cx="{X + 4}" cy="{bas + 2}" r="1.4" fill="#222"/>'
            f'{ust}</g>')


def etiket(X, Y, metin):
    g = 6.4 * len(metin) + 16
    return (f'<rect x="{X - g / 2:.0f}" y="{Y}" width="{g:.0f}" height="19" rx="9.5" fill="#fff" stroke="#d5dae2"/>'
            f'<text x="{X}" y="{Y + 13.5}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#1d2b3f">{metin}</text>')


def cam(x, y, tabela):
    """Odanın arka ve sol cam bölmesi, tabelası."""
    ek = 'fill-opacity=".34" stroke="#9fb0c6" stroke-width="1.2"'
    s = cok([(x, y, 0), (x, y + 3.6, 0), (x, y + 3.6, 62), (x, y, 62)], "#c3d6ee", ek)
    s += cok([(x, y, 0), (x + 3, y, 0), (x + 3, y, 62), (x, y, 62)], "#cfdff3", ek)
    s += cok([(x + .12, y, 44), (x + 2.6, y, 44), (x + 2.6, y, 60), (x + .12, y, 60)], "#ffffff", 'stroke="#b9c6d8"')
    return s + yazi(tabela, x + .25, y, 48, 11.5, "#1d2b3f")


def konum(k):
    x, y = ODALAR[k][:2]
    return n(x + 1.55, y + 2.75)


def ciz(durumlar, logo_uri=""):
    """durumlar: {bölüm: 'Alarm'|'Dikkat'|'Normal'|''}"""
    p = ['<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e4f0dc"/>'
         '<stop offset="1" stop-color="#c6e0b6"/></linearGradient></defs>'
         '<style>.kisi{animation:s 2.6s ease-in-out infinite}@keyframes s{50%{transform:translateY(-2.5px)}}'
         '.yan{animation:y 1.8s ease-in-out infinite}@keyframes y{50%{opacity:.45}}'
         '@media (prefers-reduced-motion:reduce){.kisi,.yan{animation:none}}</style>'
         f'<rect width="{EN}" height="{BOY}" fill="url(#g)"/>']
    for a in ((150, 330), (285, 235), (420, 165), (800, 130), (925, 205), (1065, 280), (1175, 355)):
        p.append(agac(*a))
    # Zemin ve duvarlar
    p.append(cok([(0, 0), (16.6, 0), (16.6, 9.7), (0, 9.7)], "#f4f6f9"))
    for i in range(1, 17):
        p.append(cok([(i, 0), (i + .02, 0), (i + .02, 9.7), (i, 9.7)], "#e3e7ee"))
    for j in range(1, 10):
        p.append(cok([(0, j), (16.6, j), (16.6, j + .02), (0, j + .02)], "#e3e7ee"))
    p.append(cok([(0, 0, 0), (0, 9.7, 0), (0, 9.7, 112), (0, 0, 112)], "#e2e7f1"))
    p.append(cok([(0, 0, 0), (16.6, 0, 0), (16.6, 0, 112), (0, 0, 112)], "#edf0f6"))
    p.append(cok([(0, 0, 112), (0, 9.7, 112), (-.25, 9.7, 112), (-.25, -.25, 112), (16.6, -.25, 112), (16.6, 0, 112)], "#c9d0dc"))
    for i in range(5):  # pencereler
        x = 1.1 + i * 3.1
        p.append(cok([(x, 0, 68), (x + 1.9, 0, 68), (x + 1.9, 0, 104), (x, 0, 104)], "#bcdcf5", 'stroke="#fff" stroke-width="3"'))
        p.append(cok([(x + .93, 0, 68), (x + .98, 0, 68), (x + .98, 0, 104), (x + .93, 0, 104)], "#ffffff"))
    X, Y = n(0, 8.9, 100)
    if logo_uri:
        p.append(f'<image href="{logo_uri}" width="66" height="46" transform="matrix(.866,-.5,0,1,{X:.1f},{Y:.1f})"/>')
    p.append(yazi("ALBOND", 0, 7.0, 66, 36, "#1d2b3f", "y", 900))
    p.append(yazi("Kompozit Panel Üretimi", 0, 7.0, 48, 12.5, "#4b586b", "y", 600))
    # Odalar (arkadan öne)
    ustler = []
    for i, (k, (x, y, tabela, gorev, ten, sac, giysi, tur)) in enumerate(ODALAR.items()):
        d = durumlar.get(k, "")
        renk = DURUM_RENK.get(d, "#8b97a8")
        p.append(cam(x, y, tabela))
        p.append(kutu(x + .5, y + .45, 2.1, .85, 24, "#eef1f5"))
        p.append(kutu(x + 1.15, y + .72, .8, .1, 5, "#5a6678", 24))
        ekran = [(x + .95, y + .8, 30), (x + 2.15, y + .8, 30), (x + 2.15, y + .8, 58), (x + .95, y + .8, 58)]
        p.append(cok(ekran, "#ffffff", 'stroke="#27313f" stroke-width="3"'))
        for j, h in enumerate((9, 16, 12, 20)):
            a = x + 1.08 + j * .26
            p.append(cok([(a, y + .8, 34), (a + .16, y + .8, 34), (a + .16, y + .8, 34 + h), (a, y + .8, 34 + h)], renk,
                         'class="yan"' if d == "Alarm" else ""))
        p.append(kutu(x + .62, y + .75, .32, .35, 3, "#ffffff", 24))
        p.append(kutu(x + 2.0, y + 1.75, .55, .55, 16, "#46546a") + kutu(x + 2.5, y + 1.75, .08, .55, 20, "#38455a", 16))
        X, Y = (round(v) for v in konum(k))
        p.append(insan(X, Y, ten, sac, giysi, tur, i * .3))
        ustler.append(etiket(X, Y + 7, gorev))
        if d:
            ustler.append(f'<circle cx="{X}" cy="{Y - 86}" r="9.5" fill="{renk}" stroke="#fff" stroke-width="2"/>'
                          f'<text x="{X}" y="{Y - 81.5}" text-anchor="middle" font-size="13" font-weight="800" '
                          f'fill="#fff">{ISARET[d]}</text>')
    # Çay ocağı
    p.append(kutu(14.6, 1.0, 1.5, .8, 30, "#a87850") + kutu(14.8, 1.2, .4, .4, 24, "#b9c1cc", 30))
    p.append(kutu(15.5, 1.25, .2, .2, 6, "#d8232a", 30) + kutu(15.8, 1.25, .2, .2, 6, "#d8232a", 30))
    p.append(yazi("ÇAY OCAĞI", 14.68, 1.8, 10, 10, "#fff"))
    X, Y = (round(v) for v in n(15.3, 3.1))
    p.append(insan(X, Y, "#d9a078", "#9a9a9a", "#e9edf2", "kisa", .8))
    ustler.append(etiket(X, Y + 7, "Çaycı"))
    for a in ((14.7, 8.7), (15.8, 8.7)):
        X, Y = n(*a)
        p.append(kutu(a[0] - .25, a[1] - .25, .5, .5, 16, "#d9d3c8"))
        p.append("".join(f'<circle cx="{X + b:.0f}" cy="{Y - c:.0f}" r="{r}" fill="{f}"/>' for b, c, r, f in (
            (-8, 26, 10, "#2f8f57"), (8, 27, 10, "#3aa868"), (0, 38, 11, "#4fbd7c"))))
    # Üretim hattı
    p.append(cok([(-.2, 10.3), (16.8, 10.3), (16.8, 13.7), (-.2, 13.7)], "#cdd2d9"))
    for y in (10.3, 13.6):
        p.append(cok([(-.2, y), (16.8, y), (16.8, y + .1), (-.2, y + .1)], "#f2b41c"))
    p.append(kutu(.3, 11.0, .3, 1.5, 34, "#5b6880"))
    for a in (.95, 1.5):  # alüminyum bobinleri
        X, Y = n(a, 11.8, 24)
        p.append(f'<ellipse cx="{X:.0f}" cy="{Y:.0f}" rx="19" ry="27" fill="#aeb8c6" stroke="#8592a5" stroke-width="2"/>'
                 f'<ellipse cx="{X:.0f}" cy="{Y:.0f}" rx="7" ry="10" fill="#5b6880"/>')
    p.append(kutu(2.4, 11.0, 2.4, 1.5, 52, "#2f69b3") + kutu(3.0, 11.3, .9, .8, 16, "#ef8a2b", 52))
    p.append(kutu(4.8, 11.35, 2.4, .8, 20, "#8b97a8"))
    p.append(kutu(7.2, 11.0, 1.9, 1.5, 46, "#c9503a") + kutu(7.5, 11.2, 1.2, .9, 10, "#e58f7e", 46))
    p.append(kutu(9.1, 11.35, 3.2, .8, 20, "#8b97a8") + kutu(9.3, 11.42, 2.7, .62, 4, "#e8edf4", 20))
    p.append(kutu(12.3, 11.0, .7, 1.5, 56, "#4a5a72"))
    for i, c in enumerate(("#e4e9f0", "#d8232a", "#e4e9f0", "#2f69b3", "#e4e9f0")):
        p.append(kutu(13.9, 11.1, 2.1, 1.3, 7, c, i * 7))
    for t, x in (("BOBİN", .5), ("CORE", 3.0), ("LAMİNASYON", 6.6), ("BOY KESME", 11.0), ("PANEL", 14.3)):
        p.append(yazi(t, x, 13.25, 0, 13, "#5b6675", "zemin"))
    for a in ((95, 640), (235, 745), (1010, 795), (1165, 650)):
        p.append(agac(*a, 1.1))
    return (f'<svg viewBox="0 0 {EN} {BOY}">'
            f'{"".join(p)}{"".join(ustler)}</svg>')
