"""Seçilen ayın verileriyle tek dosyalık HTML sunum hazırlar (internetsiz açılır, PDF olarak yazdırılabilir)."""
import base64
from html import escape
from pathlib import Path

GORSEL = Path(__file__).parent / "gorsel"
LACIVERT, GRI, IZGARA = "#1f3a5f", "#5b6675", "#e6e8ec"
DURUM = {"Alarm": ("#ef4444", "#b01818"), "Dikkat": ("#f2a600", "#8a5a00"), "Normal": ("#0a8f1f", "#0a6b1a")}

STIL = """
*{box-sizing:border-box;margin:0}
html,body{height:100%;overflow-x:hidden;background:#0f1c2e;font-family:"Segoe UI",system-ui,-apple-system,Roboto,sans-serif;color:#1d2b3f}
.cerceve{position:relative;overflow:hidden;margin:0 auto;display:none}.cerceve.acik{display:block}
.slayt{position:absolute;left:0;top:0;width:1280px;height:720px;transform-origin:0 0;background:#f4f5f8;overflow:hidden}
.bas{height:84px;padding:0 48px;display:flex;align-items:center;justify-content:space-between;color:#fff}
.bas h2{font-size:33px;font-weight:700}.bas img{height:26px}
.ic{padding:22px 48px 0}.kart{background:#fff;border:1px solid #e0e3e9;border-radius:8px;padding:14px 18px}
.kart h3{font-size:17px;margin-bottom:6px}.dip{position:absolute;left:48px;right:48px;bottom:14px;display:flex;justify-content:space-between;font-size:13px;color:#5b6675}
.not{font-size:19px;font-weight:600;margin-top:16px}.iki{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.kapak{background:radial-gradient(circle at 15% 15%,#14406a 0,transparent 45%),radial-gradient(circle at 95% 90%,#0f2f50 0,transparent 42%),#0a1119;color:#fff;padding:120px 96px}
.kapak .l1{height:112px}.kapak .l2{height:54px;margin:0 0 26px 26px}.kapak h1{font-size:62px;margin-top:70px}
.kapak p{font-size:34px;color:#7fb2f0;margin-top:10px}.kapak small{display:block;font-size:21px;color:#cdd8e6;margin-top:16px}
.dort{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-bottom:20px}.dort .kart{border-left:7px solid #1f3a5f}
.dort b{display:block;font-size:33px;margin:4px 0;white-space:nowrap}.dort span{font-size:15px;color:#5b6675}.dort i{display:block;font-style:normal;font-weight:700;margin-top:6px}
ul{padding-left:24px;font-size:21px;line-height:1.85}
table{width:100%;border-collapse:collapse;background:#fff;font-size:16px}th{background:#1f3a5f;color:#fff}
th,td{padding:var(--d,8px) 14px;text-align:right;white-space:nowrap}th:first-child,td:first-child{text-align:left}tr:nth-child(odd) td{background:#eef1f6}
svg{display:block;width:100%}svg text{font-family:inherit}
.dugme{position:fixed;right:18px;bottom:16px;display:flex;gap:8px;align-items:center;color:#fff;font-size:14px;background:#0f1c2ecc;border-radius:10px;padding:6px 10px}
.dugme button{font:inherit;color:#fff;background:#24405f;border:1px solid #54708f;border-radius:7px;padding:7px 13px;cursor:pointer}
.dugme button:focus-visible{outline:3px solid #7fb2f0}
@media print{@page{size:1280px 720px;margin:0}html,body{height:auto;background:none}.dugme{display:none!important}
 *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
 .cerceve{display:block!important;width:1280px!important;height:720px!important;break-after:page;break-inside:avoid}.cerceve:last-of-type{break-after:auto}.slayt{transform:none!important}}
"""

BETIK = """
const c=[...document.querySelectorAll('.cerceve')],s=document.getElementById('sayac');let n=0;
const en=()=>document.documentElement.clientWidth,dar=()=>en()<800;
function ciz(){const k=dar()?en()/1280:Math.min(en()/1280,innerHeight/720);
 c.forEach((e,i)=>{e.classList.toggle('acik',dar()||i===n);e.style.width=1280*k+'px';e.style.height=720*k+'px';
  e.style.marginTop=dar()?'0':Math.max(0,(innerHeight-720*k)/2)+'px';e.style.marginBottom=dar()?'8px':'0';e.firstElementChild.style.transform='scale('+k+')'});
 document.querySelector('.dugme').style.display=dar()?'none':'flex';s.textContent=(n+1)+' / '+c.length}
function git(d){n=Math.max(0,Math.min(c.length-1,n+d));ciz()}
document.getElementById('geri').onclick=()=>git(-1);document.getElementById('ileri').onclick=()=>git(1);
document.getElementById('yazdir').onclick=()=>print();
addEventListener('keydown',e=>{if(['ArrowRight','ArrowDown','PageDown'].includes(e.key)||(e.key===' '&&e.target.tagName!=='BUTTON')){e.preventDefault();git(1)}
 else if(['ArrowLeft','ArrowUp','PageUp'].includes(e.key)){e.preventDefault();git(-1)}else if(e.key==='Home')git(-99);else if(e.key==='End')git(99)});
addEventListener('resize',ciz);ciz();
"""


def tr(x):
    return f"{x:,.0f}".replace(",", ".")


def resim(ad):
    return "data:image/png;base64," + base64.b64encode((GORSEL / ad).read_bytes()).decode()


def ust_sinir(m):
    """Eksen için m'yi aşan yuvarlak sayı ve adım."""
    if m <= 0:
        return 1, 1
    k = 10 ** (len(str(int(m))) - 1)
    adim = next(a * k for a in (.2, .25, .5, 1, 2, 2.5) if m / (a * k) <= 6)
    return adim * -(-m // adim), adim


def sutun(gunler, seriler, renkler, gen, yuk):
    """Günlük (yığılmış) sütun grafik."""
    v = [(ad, [float(q) for q in s]) for ad, s in seriler]
    lejant = 26 if len(v) > 1 else 0
    ust, adim = ust_sinir(max((sum(s[i] for _, s in v) for i in range(len(gunler))), default=0))
    x0, taban, boy = 66, yuk - 26, yuk - 36 - lejant
    w = (gen - x0) / max(len(gunler), 1)
    p = []
    for i in range(round(ust / adim) + 1):
        y = taban - boy * i * adim / ust
        p.append(f'<path d="M{x0} {y:.1f}H{gen}" stroke="{IZGARA if i else "#aab2bd"}"/><text x="{x0 - 8}" y="{y + 5:.1f}" '
                 f'text-anchor="end" font-size="13" fill="{GRI}">{tr(i * adim)}</text>')
    for i, g in enumerate(gunler):
        y = taban
        for (ad, s), r in zip(v, renkler):
            h = boy * max(s[i], 0) / ust
            if h:
                y -= h
                p.append(f'<rect x="{x0 + i * w + w * .16:.1f}" y="{y:.1f}" width="{w * .68:.1f}" height="{max(h - (1.5 if lejant else 0), .5):.1f}" '
                         f'fill="{r}"><title>{escape(g)}. gün, {escape(ad)}: {tr(s[i])}</title></rect>')
        p.append(f'<text x="{x0 + (i + .5) * w:.1f}" y="{yuk - 7}" text-anchor="middle" font-size="13" fill="{GRI}">{escape(g)}</text>')
    if lejant:
        for i, ((ad, _), r) in enumerate(zip(v, renkler)):
            p.append(f'<rect x="{x0 + i * 90}" y="4" width="13" height="13" rx="2" fill="{r}"/>'
                     f'<text x="{x0 + 19 + i * 90}" y="16" font-size="14" fill="{GRI}">{escape(ad)}</text>')
    return f'<svg viewBox="0 0 {gen} {yuk}" role="img">{"".join(p)}</svg>'


def yatay(veri, renk, gen, yuk):
    """Büyükten küçüğe, değer etiketli yatay sütun grafik."""
    adlar, d = veri[0], [float(q) for q in veri[1][0][1]]
    ust, x0 = max(d) or 1, min(max(len(a) for a in adlar) * 7.7 + 14, gen * .5)
    adim = yuk / len(d)
    kalin = min(adim * .66, 46)
    p = []
    for i, (a, q) in enumerate(zip(adlar, d)):
        y, w = i * adim + (adim - kalin) / 2, (gen - x0 - 80) * q / ust
        orta = y + kalin / 2 + 5
        p.append(f'<text x="{x0 - 10:.0f}" y="{orta:.1f}" text-anchor="end" font-size="15" fill="{GRI}">{escape(a)}</text>'
                 f'<rect x="{x0:.0f}" y="{y:.1f}" width="{max(w, 1):.1f}" height="{kalin:.1f}" rx="3" fill="{renk}"/>'
                 f'<text x="{x0 + w + 8:.1f}" y="{orta:.1f}" font-size="15" font-weight="600" fill="#1d2b3f">{tr(q)}</text>')
    return f'<svg viewBox="0 0 {gen} {yuk}" role="img"><path d="M{x0:.0f} 0V{yuk}" stroke="#aab2bd"/>{"".join(p)}</svg>'


def tablo(basliklar, satirlar, dolgu=8):
    def hucre(h):
        r = DURUM.get(h)
        return f'<td style="color:{r[1]};font-weight:700">{h}</td>' if r else f"<td>{escape(str(h))}</td>"
    return (f'<table style="--d:{dolgu}px"><tr>{"".join(f"<th>{escape(b)}</th>" for b in basliklar)}</tr>'
            + "".join(f'<tr>{"".join(hucre(h) for h in s)}</tr>' for s in satirlar) + "</table>")


def hazirla(v):
    """v: ekranın hazırladığı sözlük; bütün rakamlar ekranla aynı yerden gelir."""
    ay, logo, slaytlar = escape(v["ay"]), resim("yazi_beyaz.png"), []

    def ekle(baslik, icerik, renk=LACIVERT):
        slaytlar.append(f'<div class="bas" style="background:{renk}"><h2>{escape(baslik)}</h2><img src="{logo}" alt="ALBOND"></div>'
                        f'<div class="ic">{icerik}</div><div class="dip"><span>ALBOND · Üretim Yönetim Raporu · {ay}</span>'
                        f'<span>{len(slaytlar) + 2}</span></div>')

    def kart(baslik, ic):
        return f'<div class="kart"><h3>{escape(baslik)}</h3>{ic}</div>'

    def not_(m):
        return f'<div class="not">{escape(m)}</div>'

    kartlar = "".join(
        f'<div class="kart" style="border-left-color:{DURUM.get(d, (LACIVERT,))[0]}"><span>{escape(b)}</span><b>{escape(deger)}</b>'
        f'<span>{escape(alt)}</span><i style="color:{DURUM.get(d, ("", GRI))[1]}">{escape(d)}</i></div>' for b, deger, alt, d in v["kartlar"])
    ekle("Ayın özeti", f'<div class="dort">{kartlar}</div>'
         + kart("Öne çıkanlar", "<ul>" + "".join(f"<li>{escape(m)}</li>" for m in v["maddeler"]) + "</ul>"))
    ekle("Kompozit üretim", kart("Günlük sağlam üretim, hatlara göre (m²)", sutun(v["gunler"], v["gunluk"], v["hat_renk"], 1146, 316))
         + '<div style="height:16px"></div>' + tablo(v["hat_basliklar"], v["hat_satirlar"], 7), "#4f3fb5")
    ekle("Ürün dağılımı", kart("Sağlam üretim (m²)", yatay(v["urun"], "#6b4ce0", 1146, 490)), "#4f3fb5")
    ekle("Fire", '<div class="iki">' + kart("Fire kaynakları (m²)", yatay(v["fire_grup"], "#b5321c", 544, 420))
         + kart("En çok fire yaratan nedenler (m²)", yatay(v["fire_neden"], "#d9705c", 544, 420)) + "</div>" + not_(v["fire_not"]), "#b5321c")
    ekle("Duruş", kart("Kompozit hatlarda nedeni yazılı duruş (dakika)", yatay(v["durus"], "#1759a8", 1146, 420)) + not_(v["durus_not"]), "#1759a8")
    ekle("Boya hattı", kart("Günlük üretim (kg)", sutun(v["gunler"], v["boya"], ["#c98a00"], 1146, 420)) + not_(v["boya_not"]), "#8a6400")
    for baslik, satirlar in v["tablolar"]:  # bir slayda en çok 16 satır
        for i in range(0, len(satirlar), 16):
            ekle(baslik + (" (devam)" if i else ""), tablo(["Gösterge", v["ay"], v["once"], "Değişim", "Durum"], satirlar[i:i + 16], 4)
                 + f'<p style="font-size:12.5px;color:{GRI};margin-top:9px">{escape(v["kural"])}</p>')
    kapak = (f'<img class="l1" src="{resim("at.png")}" alt=""><img class="l2" src="{logo}" alt="ALBOND"><h1>Üretim Yönetim Raporu</h1>'
             f"<p>{ay}</p><small>Kompozit panel, boyahane ve profil hatları</small>")
    govde = f'<section class="cerceve"><div class="slayt kapak">{kapak}</div></section>' + "".join(
        f'<section class="cerceve"><div class="slayt">{s}</div></section>' for s in slaytlar)
    return (f'<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>ALBOND Üretim Yönetim Raporu · {ay}</title><style>{STIL}</style></head><body>{govde}<div class="dugme">'
            f'<button id="geri" aria-label="Önceki slayt">‹</button><span id="sayac"></span><button id="ileri" aria-label="Sonraki slayt">›</button>'
            f'<button id="yazdir">Yazdır / PDF</button></div><script>{BETIK}</script></body></html>').encode()
