"""Seçilen ayın verileriyle düzenlenebilir PowerPoint sunumu hazırlar."""
import io
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

GORSEL = Path(__file__).parent / "gorsel"
LACIVERT, KOYU, GRI, ZEMIN = "1f3a5f", "1d2b3f", "5b6675", "f4f5f8"
DURUM = {"Alarm": "ef4444", "Dikkat": "f2a600", "Normal": "0a8f1f"}


def rgb(h):
    return RGBColor.from_string(h.lstrip("#").upper())


def yaz(s, metin, x, y, w, h, boy=14, renk=KOYU, kalin=False, hiza=PP_ALIGN.LEFT, orta=False):
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    t.word_wrap = True
    t.margin_left = t.margin_right = t.margin_top = t.margin_bottom = 0
    t.vertical_anchor = MSO_ANCHOR.MIDDLE if orta else MSO_ANCHOR.TOP
    for i, satir in enumerate(metin if isinstance(metin, list) else [metin]):
        p = t.paragraphs[0] if i == 0 else t.add_paragraph()
        p.alignment, p.space_after = hiza, Pt(6 if isinstance(metin, list) else 0)
        r = p.add_run()
        r.text, r.font.size, r.font.bold, r.font.name = satir, Pt(boy), kalin, "Segoe UI"
        r.font.color.rgb = rgb(renk)


def alan(s, x, y, w, h, renk, sekil=MSO_SHAPE.RECTANGLE):
    k = s.shapes.add_shape(sekil, Inches(x), Inches(y), Inches(w), Inches(h))
    k.fill.solid()
    k.fill.fore_color.rgb = rgb(renk)
    k.line.fill.background()
    k.shadow.inherit = False
    return k


def grafik(s, tur, kategoriler, seriler, x, y, w, h, renkler, etiket=None, lejant=False):
    d = CategoryChartData()
    d.categories = kategoriler
    for ad, v in seriler:
        d.add_series(ad, [round(float(q), 2) for q in v])
    c = s.shapes.add_chart(tur, Inches(x), Inches(y), Inches(w), Inches(h), d).chart
    c.font.size, c.font.name, c.has_title = Pt(11), "Segoe UI", False
    c.font.color.rgb = rgb(GRI)
    c.has_legend = lejant
    if lejant:
        c.legend.position, c.legend.include_in_layout = XL_LEGEND_POSITION.TOP, False
    pl = c.plots[0]
    pl.gap_width = 45
    if tur == XL_CHART_TYPE.COLUMN_STACKED:
        pl.overlap = 100
    for seri, r in zip(pl.series, renkler):
        seri.format.fill.solid()
        seri.format.fill.fore_color.rgb = rgb(r)
    c.value_axis.major_gridlines.format.line.color.rgb = rgb("e6e8ec")
    c.value_axis.format.line.fill.background()
    c.value_axis.tick_labels.number_format, c.value_axis.tick_labels.number_format_is_linked = "#,##0", False
    if etiket:
        pl.has_data_labels = True
        e = pl.data_labels
        e.number_format, e.number_format_is_linked, e.position = etiket, False, XL_LABEL_POSITION.OUTSIDE_END
        e.font.size = Pt(11)
        c.value_axis.minimum_scale = 0
        c.value_axis.maximum_scale = 1.18 * (max(max(v) for _, v in seriler) or 1)
        c.value_axis.visible = c.value_axis.has_major_gridlines = False
    if tur == XL_CHART_TYPE.BAR_CLUSTERED:
        c.category_axis.reverse_order = True


def tablo(s, basliklar, satirlar, x, y, enler, boy=12, satir_y=.36):
    t = s.shapes.add_table(len(satirlar) + 1, len(basliklar), Inches(x), Inches(y), Inches(sum(enler)),
                           Inches(satir_y * (len(satirlar) + 1))).table
    for i, e in enumerate(enler):
        t.columns[i].width = Inches(e)
    for r, satir in enumerate([basliklar] + satirlar):
        t.rows[r].height = Inches(satir_y)
        for c, v in enumerate(satir):
            h = t.cell(r, c)
            h.margin_top = h.margin_bottom = Inches(.03)
            h.vertical_anchor = MSO_ANCHOR.MIDDLE
            h.fill.solid()
            h.fill.fore_color.rgb = rgb(LACIVERT if r == 0 else "ffffff" if r % 2 else "eef1f6")
            p = h.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.RIGHT
            q = p.add_run()
            q.text, q.font.size, q.font.name, q.font.bold = str(v), Pt(boy), "Segoe UI", r == 0 or str(v) in DURUM
            q.font.color.rgb = rgb("ffffff" if r == 0 else
                                   {"Alarm": "b01818", "Dikkat": "8a5a00", "Normal": "0a6b1a"}.get(str(v), KOYU))


def hazirla(v):
    """v: ekranın hazırladığı sözlük; bütün rakamlar ekranla aynı yerden gelir."""
    pr = Presentation()
    pr.slide_width, pr.slide_height = Inches(13.333), Inches(7.5)
    bos = pr.slide_layouts[6]

    s = pr.slides.add_slide(bos)
    alan(s, 0, 0, 13.333, 7.5, "0f1c2e")
    alan(s, 0, 6.9, 13.333, .6, LACIVERT)
    s.shapes.add_picture(str(GORSEL / "at.png"), Inches(.9), Inches(1.2), height=Inches(1.25))
    s.shapes.add_picture(str(GORSEL / "yazi_beyaz.png"), Inches(2.95), Inches(1.6), height=Inches(.6))
    yaz(s, "Üretim Yönetim Raporu", .9, 3.1, 11, .9, 44, "ffffff", True)
    yaz(s, v["ay"], .9, 4.05, 11, .6, 26, "7fb2f0")
    yaz(s, "Kompozit panel, boyahane ve profil hatları", .9, 4.75, 11, .5, 16, "cdd8e6")

    def sayfa(baslik, renk=LACIVERT):
        s = pr.slides.add_slide(bos)
        alan(s, 0, 0, 13.333, 7.5, ZEMIN)
        alan(s, 0, 0, 13.333, .95, renk)
        yaz(s, baslik, .5, 0, 9.5, .95, 26, "ffffff", True, orta=True)
        s.shapes.add_picture(str(GORSEL / "yazi_beyaz.png"), Inches(11.25), Inches(.33), height=Inches(.29))
        yaz(s, f"ALBOND · Üretim Yönetim Raporu · {v['ay']}", .5, 7.08, 9, .3, 10, GRI)
        yaz(s, str(len(pr.slides)), 12.0, 7.08, .83, .3, 10, GRI, hiza=PP_ALIGN.RIGHT)
        return s

    def kart(s, x, y, w, h):
        alan(s, x, y, w, h, "ffffff")

    s = sayfa("Ayın özeti")
    for i, (baslik, deger, alt, durum) in enumerate(v["kartlar"]):
        x = .5 + i * 3.11
        kart(s, x, 1.25, 2.96, 1.85)
        alan(s, x, 1.25, .07, 1.85, DURUM.get(durum, LACIVERT))
        yaz(s, baslik, x + .22, 1.37, 2.65, .3, 13, GRI, True)
        yaz(s, deger, x + .22, 1.7, 2.68, .6, 24, KOYU, True)
        yaz(s, alt, x + .22, 2.32, 2.65, .3, 11, GRI)
        yaz(s, durum, x + .22, 2.66, 2.65, .3, 12, {"Alarm": "b01818", "Dikkat": "8a5a00"}.get(durum, "0a6b1a"), True)
    kart(s, .5, 3.35, 12.33, 3.45)
    yaz(s, "Öne çıkanlar", .8, 3.5, 8, .4, 16, LACIVERT, True)
    yaz(s, ["•  " + m for m in v["maddeler"]], .8, 4.0, 11.7, 2.7, 15)

    s = sayfa("Kompozit üretim", "4f3fb5")
    kart(s, .5, 1.2, 12.33, 3.5)
    yaz(s, "Günlük sağlam üretim, hatlara göre (m²)", .7, 1.28, 9, .3, 13, KOYU, True)
    grafik(s, XL_CHART_TYPE.COLUMN_STACKED, v["gunler"], v["gunluk"], .6, 1.55, 12.1, 3.1, v["hat_renk"], lejant=True)
    tablo(s, v["hat_basliklar"], v["hat_satirlar"], .5, 4.95, [2.33, 2, 2, 2, 2, 2])

    s = sayfa("Ürün dağılımı", "4f3fb5")
    kart(s, .5, 1.2, 12.33, 5.6)
    yaz(s, "Sağlam üretim (m²)", .7, 1.3, 9, .3, 13, KOYU, True)
    grafik(s, XL_CHART_TYPE.BAR_CLUSTERED, *v["urun"], .6, 1.6, 12.1, 5.1, ["6b4ce0"], "#,##0")

    s = sayfa("Fire", "b5321c")
    for x, w, b, veri, r in ((.5, 6.05, "Fire kaynakları (m²)", v["fire_grup"], "b5321c"),
                             (6.78, 6.05, "En çok fire yaratan nedenler (m²)", v["fire_neden"], "d9705c")):
        kart(s, x, 1.2, w, 5.05)
        yaz(s, b, x + .2, 1.3, w - .4, .3, 13, KOYU, True)
        grafik(s, XL_CHART_TYPE.BAR_CLUSTERED, *veri, x + .1, 1.6, w - .2, 4.55, [r], "#,##0")
    yaz(s, v["fire_not"], .5, 6.42, 12.3, .5, 14, KOYU, True)

    s = sayfa("Duruş", "1759a8")
    kart(s, .5, 1.2, 12.33, 5.05)
    yaz(s, "Kompozit hatlarda nedeni yazılı duruş (dakika)", .7, 1.3, 9, .3, 13, KOYU, True)
    grafik(s, XL_CHART_TYPE.BAR_CLUSTERED, *v["durus"], .6, 1.6, 12.1, 4.55, ["1759a8"], "#,##0")
    yaz(s, v["durus_not"], .5, 6.42, 12.3, .5, 14, KOYU, True)

    s = sayfa("Boya hattı", "8a6400")
    kart(s, .5, 1.2, 12.33, 5.05)
    yaz(s, "Günlük üretim (kg)", .7, 1.3, 9, .3, 13, KOYU, True)
    grafik(s, XL_CHART_TYPE.COLUMN_CLUSTERED, v["gunler"], v["boya"], .6, 1.6, 12.1, 4.55, ["d99a00"])
    yaz(s, v["boya_not"], .5, 6.42, 12.3, .5, 14, KOYU, True)

    # Kıyas tabloları: bir slayda en çok 16 satır
    for baslik, satirlar in v["tablolar"]:
        for i in range(0, len(satirlar), 16):
            s = sayfa(baslik + (" (devam)" if i else ""))
            tablo(s, ["Gösterge", v["ay"], v["once"], "Değişim", "Durum"], satirlar[i:i + 16], .5, 1.2,
                  [5.13, 2.1, 2.1, 1.5, 1.5], 11.5, .315)
            yaz(s, v["kural"], .5, 6.7, 12.3, .35, 10, GRI)
    b = io.BytesIO()
    pr.save(b)
    return b.getvalue()
