"""Yönetim üretim raporu - Streamlit ekranı."""
import base64
import hmac
import io
import math
import time
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from cryptography.fernet import Fernet, InvalidToken

import ofis
import veri_oku as vo

KOK = Path(__file__).parent
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
         "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
MAVI, TURUNCU, LACIVERT = "#257de0", "#f47230", "#1f3a5f"
RENK = "#6b4ce0"  # açık bölümün grafik rengi; sayfa seçilince değişir
# Renk hatta bağlıdır, filtreyle değişmez. Sıra, yan yana renkler ayırt edilsin diye 1-2-4-3.
HAT_RENK = {"Hat 1": MAVI, "Hat 2": TURUNCU, "Hat 4": "#00b894", "Hat 3": "#f2a600"}
MUREKKEP, IKINCIL, IZGARA, EKSEN = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

st.set_page_config(page_title="Üretim Yönetim Raporu", page_icon="🏭", layout="wide",
                   initial_sidebar_state="auto")


# ---------- Giriş ----------
@st.cache_resource
def deneme_kaydi():
    return []


@st.cache_data
def gorsel(ad):
    return "data:image/png;base64," + base64.b64encode((KOK / "gorsel" / ad).read_bytes()).decode()


def giris_stili():
    at = gorsel("at.png")
    desen = "".join(f'<image href="{at}" x="{x}" y="{y}" width="84" height="58" transform="rotate(-10 {x} {y})"/>'
                    for x, y in ((40, 60), (300, 190), (90, 330), (380, 420)))
    cizgi_ = "".join(f'<path d="M{x} 520L{x + 230} 0" stroke="#6fa8e0" stroke-opacity=".5"/>' for x in range(-240, 520, 65))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="520" height="520"><g opacity=".2">{desen}</g>'
           f'<g opacity=".3">{cizgi_}</g></svg>')
    zemin = base64.b64encode(svg.encode()).decode()
    return f"""<style>
.stApp {{background:url(data:image/svg+xml;base64,{zemin}), radial-gradient(circle at 18% 18%, #14406a 0, transparent 42%),
  radial-gradient(circle at 92% 88%, #0f2f50 0, transparent 38%), #0a1119;}}
[data-testid="stHeader"] {{background:transparent;}}
.st-key-giris_kart {{max-width:480px; margin:9vh auto 0; padding:46px 28px 26px; background:#5b9bdc;
  clip-path:polygon(28px 0, 100% 0, 100% calc(100% - 28px), calc(100% - 28px) 100%, 0 100%, 0 28px); position:relative; isolation:isolate;}}
.st-key-giris_kart::before {{content:""; position:absolute; inset:1.5px; background:#0f1b29; z-index:-1;
  clip-path:polygon(27.4px 0, 100% 0, 100% calc(100% - 27.4px), calc(100% - 27.4px) 100%, 0 100%, 0 27.4px);}}
.gb {{text-align:center; color:#fff;}} .gb .l1 {{height:44px;}} .gb .l2 {{height:23px; margin:0 0 9px 12px;}}
.gb .kilit {{width:54px; height:54px; margin:20px auto 12px; border:1px solid #4a78a8; border-radius:14px; background:#1b2a3b;
  display:flex; align-items:center; justify-content:center;}} .gb .kilit img {{width:22px;}}
.gb h1 {{font-size:25px; color:#fff; padding:0; margin:0;}} .gb h1 em {{font-style:normal; color:#57a5ff;}}
.gb p {{color:#9fb1c6; font-size:14px; margin:6px 0 4px;}}
.st-key-giris_kart [data-testid="stForm"] {{border:0; padding:0;}}
.st-key-giris_kart input {{color:#fff; background:#0b1520;}}
.st-key-giris_kart [data-baseweb="input"], .st-key-giris_kart [data-baseweb="base-input"] {{background:#0b1520; border-color:#8fa6bf;}}
.st-key-giris_kart [data-testid="stTextInputRootElement"] {{background:#0b1520; border-color:#8fa6bf;}}
.st-key-giris_kart [data-testid="stTextInputRootElement"] button {{color:#b9c8d8; background:transparent;}}
.st-key-giris_kart .stFormSubmitButton button {{background:#1c2938; border:1px solid #4a78a8; color:#fff; min-height:2.9rem;}}
.st-key-giris_kart .stFormSubmitButton button:hover {{background:#24405f;}}
.st-key-giris_kart [data-testid="stAlert"] * {{color:#ffd9d9;}}
</style>"""


KILIT = ('<svg viewBox="0 0 22 26"><path d="M5 11V7.5a6 6 0 0 1 12 0V11" fill="none" stroke="#57a5ff" stroke-width="3"/>'
         '<rect x="1" y="10" width="20" height="15" rx="3" fill="#57a5ff"/></svg>')


def giris():
    if st.session_state.get("girdi"):
        return
    try:
        sifre = str(st.secrets["sifre"])
    except (KeyError, FileNotFoundError):
        sifre = ""
    st.html(giris_stili())
    with st.container(key="giris_kart"):
        st.html(f'<div class="gb"><img class="l1" src="{gorsel("at.png")}" alt=""><img class="l2" '
                f'src="{gorsel("yazi_beyaz.png")}" alt="ALBOND"><div class="kilit">{svg_resim(KILIT, "", "")}</div>'
                f'<h1>Üretim <em>Yönetim Raporu</em></h1><p>Devam etmek için şifreyi girin.</p></div>')
        if len(sifre) < 10:
            st.error("Rapor şifresi tanımlı değil ya da 10 karakterden kısa. "
                     "Streamlit ayarlarında `sifre` değerini girin.")
            st.stop()
        with st.form("giris"):
            yazilan = st.text_input("Şifre", type="password", label_visibility="collapsed", placeholder="Şifre")
            basildi = st.form_submit_button("Giriş", type="secondary", width="stretch")
        if basildi:
            hatalar = deneme_kaydi()
            simdi = time.time()
            hatalar[:] = [t for t in hatalar if simdi - t < 600]
            if len(hatalar) >= 20:
                st.error("Çok fazla hatalı deneme yapıldı. 10 dakika sonra tekrar deneyin.")
            elif hmac.compare_digest(yazilan.encode(), sifre.encode()):
                st.session_state["girdi"] = True
                st.rerun()
            else:
                hatalar.append(simdi)
                time.sleep(1)
                st.error("Şifre hatalı.")
    st.stop()


# ---------- Yardımcılar ----------
def tr(x, ondalik=0):
    return f"{x:,.{ondalik}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def yuzde(fire, uretim):
    return 100 * fire / (fire + uretim) if fire + uretim else None


def yz(x, ondalik=1):
    return "–" if x is None or pd.isna(x) else f"%{tr(x, ondalik)}"


def gun_adi(g):
    return f"{g.day} {AYLAR[g.month - 1]}"


def sifre_coz(veri):
    """Şifreli Excel'i açar; hata iletisi nedeni söyler, anahtarı göstermez."""
    if "veri_anahtari" not in st.secrets:
        raise ValueError(f"Streamlit Secrets alanında `veri_anahtari` satırı yok "
                         f"(kayıtlı satır sayısı: {len(st.secrets)}, 2 olmalı).")
    anahtar = str(st.secrets["veri_anahtari"]).strip().strip("\"'“”").strip()
    try:
        cozucu = Fernet(anahtar)
    except ValueError:
        raise ValueError(f"`veri_anahtari` eksik ya da bozuk kopyalanmış "
                         f"({len(anahtar)} karakter, 44 olmalı).") from None
    try:
        return cozucu.decrypt(veri)
    except InvalidToken:
        raise ValueError("`veri_anahtari` biçimi doğru ama bu dosyanın anahtarı değil.") from None


@st.cache_data(show_spinner="Excel okunuyor…")
def yukle(yol, degisim):  # degisim (dosya zamanı) önbelleği tazeler
    if not yol.endswith(".enc"):
        return vo.oku(yol)
    return vo.oku(io.BytesIO(sifre_coz(Path(yol).read_bytes())))


def dosyalar():
    for klasor in ("veri", "gelen"):
        bulunan = [p for p in (KOK / klasor).glob("*.xlsx") if not p.name.startswith("~$")]
        acik = {p.name for p in bulunan}
        bulunan += [p for p in (KOK / klasor).glob("*.xlsx.enc") if p.stem not in acik]
        if bulunan:
            return bulunan
    return []


def ciz(fig, anahtar, yukseklik=320, lejant=False, birim_y="", izgara=True):
    fig.update_layout(
        height=yukseklik, margin=dict(l=8, r=24, t=36 if lejant else 12, b=8),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", separators=",.",
        font=dict(family='system-ui, "Segoe UI", sans-serif', size=13, color=IKINCIL),
        showlegend=lejant, legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, traceorder="normal"),
        hoverlabel=dict(bgcolor="white", font=dict(color=MUREKKEP)), bargap=0.3, barcornerradius=4,
    )
    fig.update_xaxes(gridcolor=IZGARA, linecolor=EKSEN, zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor=IZGARA, linecolor=EKSEN, zeroline=False, automargin=True, tickformat=",")
    if not izgara:
        fig.update_xaxes(showgrid=False)
        fig.update_yaxes(showgrid=False)
    if birim_y:
        fig.update_yaxes(title_text=birim_y)
    st.plotly_chart(fig, key=anahtar, theme=None, width="stretch",
                    config={"displayModeBar": False, "locale": "tr"})


def gun_ekseni(fig, gunler):
    isaret = gunler[::2] if len(gunler) > 16 else gunler  # telefonda etiketler sıkışmasın
    fig.update_xaxes(showgrid=False, tickangle=0, tickfont=dict(size=11), tickmode="array",
                     tickvals=isaret, ticktext=[str(g.day) for g in isaret], range=[
                         pd.Timestamp(gunler[0]) - pd.Timedelta(hours=14),
                         pd.Timestamp(gunler[-1]) + pd.Timedelta(hours=14)])


def gunluk_sutun(seriler, gunler, anahtar, birim, renkler=None, yukseklik=320):
    """seriler: {ad: gün indeksli Series}. Birden çoksa yığılır."""
    fig = go.Figure()
    for ad, s in seriler.items():
        s = s.reindex(gunler).fillna(0)
        fig.add_bar(x=gunler, y=s, name=ad, customdata=[gun_adi(g) for g in gunler],
                    marker=dict(color=(renkler or {}).get(ad, RENK),
                                line=dict(color="white", width=1 if len(seriler) > 1 else 0)),
                    hovertemplate=f"%{{customdata}}<br>{ad}: %{{y:,.0f}} {birim}<extra></extra>")
    fig.update_layout(barmode="stack")
    gun_ekseni(fig, gunler)
    ciz(fig, anahtar, yukseklik, lejant=len(seriler) > 1, birim_y=birim)


def yatay_sutun(s, anahtar, birim, ondalik=0, toplam=None):
    """Büyükten küçüğe sıralı, değer etiketli yatay sütun."""
    toplam = toplam or s.sum()  # yüzdelerin paydası
    s = s[s > 0].sort_values()
    if s.empty:
        st.info("Seçilen aralıkta kayıt yok.")
        return
    fig = go.Figure(go.Bar(
        x=s.values, y=list(s.index), orientation="h", marker_color=RENK,
        text=[f"{tr(v, ondalik)}  ({yz(100 * v / toplam, 0)})" for v in s.values],
        textposition="outside", cliponaxis=False, textfont=dict(color=MUREKKEP),
        hovertemplate=f"%{{y}}: %{{x:,.{ondalik}f}} {birim}<extra></extra>"))
    fig.update_xaxes(range=[0, s.max() * 1.35], showticklabels=False)
    ciz(fig, anahtar, yukseklik=60 + 34 * len(s), izgara=False)


def tablo(df, ondalik=0, etiket="Tabloyu göster"):
    with st.expander(etiket):
        tabloyu_yaz(df, ondalik)


def tabloyu_yaz(df, ondalik=0):
    sayisal = df.select_dtypes("number").columns
    bicim = {c: (lambda v, o=(1 if "%" in str(c) or "oran" in str(c) else ondalik):
                 "–" if pd.isna(v) else tr(v, o)) for c in sayisal}
    st.dataframe(df.style.format(bicim), hide_index=True, width="stretch")


# ---------- Önceki aylarla kıyas ----------
# Excel'in yıl sütunu "önceki ayların toplamı + bu ay" olduğundan önceki aylar = yıl - ay.
DIKKAT_ESIGI, ALARM_ESIGI = 5, 15  # önceki ay ortalamasına göre kötüleşme, %
DURUM_RENK = {"Alarm": "#ef4444", "Dikkat": "#f2a600", "Normal": "#0a8f1f"}


def bulgular(R):
    """Her göstergeyi önceki ayların aylık ortalamasıyla karşılaştırır (hep tam ay)."""
    n, o = R.ay.month - 1, R.ozet
    if not n:
        return []

    def al(gosterge, bolum=None, urun=None):
        s = o[o.gosterge == gosterge]
        s = s[s.bolum == bolum] if bolum else s
        s = s[s.urun == urun] if urun else s
        return (0.0, 0.0) if s.empty else (s.ay.iloc[0], s.yil.iloc[0] - s.ay.iloc[0])

    cikan = []

    def ekle(bolum, ad, deger, onceki, birim, yon, ondalik=0):
        if deger is None or not onceki or onceki <= 0:
            return
        degisim = 100 * (deger - onceki) / onceki
        kotu = -degisim * yon
        cikan.append(dict(bolum=bolum, ad=ad, deger=deger, onceki=onceki, birim=birim, ondalik=ondalik,
                          yon=yon, degisim=degisim, durum="Alarm" if kotu > ALARM_ESIGI else
                          "Dikkat" if kotu > DIKKAT_ESIGI else "Normal"))

    def miktar(bolum, ad, cift, birim, yon=1, ay=None):
        ekle(bolum, ad, cift[0] if ay is None else ay, cift[1] / n, birim, yon)

    def oran(bolum, ad, pay, payda, birim="%", yon=-1, kat=100, ondalik=2):
        ekle(bolum, ad, kat * pay[0] / payda[0] if payda[0] else None,
             kat * pay[1] / payda[1] if payda[1] else None, birim, yon, ondalik)

    # Kompozit
    top, uygun = al("ÜRETİM (M²)", urun="TOPLAM"), al("UYGUN ÜRÜN (M²)", urun="TOPLAM")
    calisma = (R.hat.calisma_dk.sum(), al("TOPLAM", bolum="HAT 4")[1])
    miktar("kompozit", "Sağlam üretim", uygun, "m²")
    oran("kompozit", "Saatlik üretim", top, calisma, "m²/saat", 1, 60, 0)
    for b, h in (("HAT 1", "Hat 1"), ("HAT-2", "Hat 2"), ("HAT 3", "Hat 3"), ("HAT 4", "Hat 4")):
        hiz = o[(o.bolum == b) & (o.gosterge == "HAT HIZI (M/DK)")]
        sure = al("ÇALIŞMA ZAMANI (DK)", bolum=b.replace("-", " "))
        if len(hiz) and hiz.ay.iloc[0] and sure[1] > 0:  # hız, çalışma süresiyle ağırlıklıdır
            a, y = hiz.ay.iloc[0], hiz.yil.iloc[0]
            ekle("kompozit", f"{h} hızı", a, (y * (sure[0] + sure[1]) - a * sure[0]) / sure[1], "m/dk", 1, 2)
    # Fire
    oran("fire", "Kompozit fire oranı", al("FİRE (M²)", urun="TOPLAM"), top)
    for u in ("9000", "7000", "6000", "5000", "SIGN"):
        t = al("TOPLAM ÜRETİM (M²)", urun=f"ALBOND {u}")
        if t[0] >= 0.01 * top[0]:  # payı %1'in altındaki ürünün oranı yanıltır
            oran("fire", f"Albond {u} fire oranı", al("FİRE (M²)", urun=f"ALBOND {u}"), t)
    for g, ad in (("BOBİN DEĞ.BAŞLAMA FİRESİ,TEST NUM. (M²)", "Bobin, başlama, test"),
                  ("CORE KAYNAKLI (M²)", "Core kaynaklı"), ("ALÜMİNYUM KAYNAKLI (M²)", "Alüminyum kaynaklı"),
                  ("BOYA KAYNAKLI (M²)", "Boya kaynaklı"), ("OPERATÖR KAYNAKLI (M²)", "Operatör kaynaklı"),
                  ("ELEKTRİK KES.VE MAKİNA KAYNAKLI (M²)", "Elektrik ve makina")):
        oran("fire", f"{ad} fire (üretime oranı)", al(g), top)
    # Duruş: ay değeri günlük bloklardan gelir; Excel'in ay toplamı formülü eksik sayabiliyor
    ned = R.durus[R.durus.neden != vo.SAYIM]
    miktar("durus", "Nedeni yazılı duruş", al("TOPLAM", bolum="TOPLAM DURUŞ"), "dk", -1, ned.dk.sum())
    for g, ad, ara in (("ÜRÜN DEĞİŞTİRME(DK)", "Ürün değiştirme", "Ürün"), ("CORE SORUN (DK)", "Core sorunu", "PE/Core"),
                       ("MAKİNA ARIZA (DK)", "Makina arızası", "Makina"),
                       ("ELEKTRİK KESİNTİ/DALGA (DK)", "Elektrik kesintisi", "Elektrik")):
        miktar("durus", ad, al(g), "dk", -1, ned[ned.neden.str.startswith(ara)].dk.sum())
    # Boya hattı
    kg = al("TOPLAM ÜRETİM (KG)", "BOYA HATTI")
    bf, dk = al("BOYA HATTI TOPLAM FİRE (KG)"), al("AKTİF ÇALIŞMA (DK)", "BOYA HATTI")
    miktar("boya", "Üretim", kg, "kg")
    oran("boya", "Fire oranı", bf, (kg[0] + bf[0], kg[1] + bf[1]))
    oran("boya", "Hat hızı", al("TOPLAM METRAJ (MT)", "BOYA HATTI"), dk, "m/dk", 1, 1, 1)
    miktar("boya", "Duruş", al("TOPLAM DURUŞ (DK)", "BOYA HATTI"), "dk", -1)
    # Kor hattı
    kor = "KOR ÜRETİM HATTI"
    m2 = al("TOPLAM ÜRETİM (M2)", kor)
    miktar("kor", "Üretim", m2, "m²")
    oran("kor", "Fire oranı", al("TOPLAM FİRE (M2)", kor), m2)
    oran("kor", "Hat hızı", al("TOPLAM METRAJ (MT)", kor), al("AKTİF ÇALIŞMA (DK)", kor), "m/dk", 1, 1)
    miktar("kor", "Duruş", al("TOPLAM DURUŞ (DK)", kor), "dk", -1)
    # Diğer
    miktar("dilme", "Dilme", al("TOPLAM DİLME ÜRETİM (KG)"), "kg")
    miktar("dilme", "Aktarma ve kontrol", al("TOPLAM AKTARMA/KONTROL(KG)"), "kg")
    for i in "68":
        u, h = al(f"{i} İNÇ ÜRETİM (KG)"), al(f"{i} İNÇ ARAİŞ HURDASI (KG)")
        miktar("profil", f'{i}" profil üretimi', u, "kg")
        oran("profil", f'{i}" araiş hurdası oranı', h, (u[0] + h[0], u[1] + h[1]), ondalik=1)
    toz = al("TOPLAM ÜRETİM (KG)", "TOZ BOYA HATTI")
    miktar("toz", "Toz boya üretimi", toz, "kg")
    oran("toz", "Toz boya fire oranı", al("TOPLAM FİRE (KG)", "TOZ BOYA HATTI"), al("TOPLAM (KG)", "TOZ BOYA HATTI"))
    miktar("toz", "Boya mix üretimi", al("TOPLAM (KG)", "MİX"), "kg")
    return cikan


def degerli(b, anahtar="deger"):
    s = tr(b[anahtar], b["ondalik"])
    return f"%{s}" if b["birim"] == "%" else f"{s} {b['birim']}"


# ---------- Görünüm ----------
def simge(ad):
    return f'<span class="smg" aria-hidden="true">{ad}</span>'


def rozet(durum):
    return f'<span class="rozet"><i style="background:{DURUM_RENK[durum]}"></i>{durum}</span>' if durum else ""


def degisim_etiketi(b):
    if not b:
        return ""
    sinif = {"Alarm": "kotu", "Dikkat": "kotu"}.get(b["durum"], "iyi" if b["degisim"] * b["yon"] > 0 else "notr")
    return f'<span class="fark {sinif}">{"▲" if b["degisim"] > 0 else "▼"} %{tr(abs(b["degisim"]), 1)}</span>'


def svg_resim(svg, sinif, aciklama=""):
    """st.html satır içi SVG'yi sildiği için çizim, resim olarak gömülür."""
    svg = svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" font-family="Segoe UI, sans-serif" ', 1)
    return (f'<img class="{sinif}" alt="{escape(aciklama)}" src="data:image/svg+xml;base64,'
            f'{base64.b64encode(svg.encode()).decode()}">')


def cizgi(degerler, renk="#ffffff"):
    """Kartın altındaki küçük günlük eğilim çizgisi."""
    d = [float(v) for v in degerler if v is not None and not pd.isna(v)]
    if len(d) < 2:
        return ""
    alt, ust = min(d), max(d)
    n = [(300 * i / (len(d) - 1), 36 - 30 * (v - alt) / ((ust - alt) or 1)) for i, v in enumerate(d)]
    yol = " ".join(f"{x:.1f},{y:.1f}" for x, y in n)
    r = renk
    return svg_resim(f'<svg viewBox="0 0 300 40" preserveAspectRatio="none">'
            f'<polygon points="0,40 {yol} 300,40" fill="{r}" fill-opacity=".16"/>'
            f'<polyline points="{yol}" fill="none" stroke="{r}" stroke-width="2" '
            f'vector-effect="non-scaling-stroke"/></svg>', "mini")


def git(sayfa):
    st.session_state["sayfa"] = sayfa


def tiklanir(anahtar, ic, hedef, etiket):
    """HTML kartın üstüne görünmez düğme koyar; kartın tamamı sayfayı açar."""
    with st.container(key=f"kart_{anahtar}"):
        st.html(ic)
        st.button(etiket, key=f"ac_{anahtar}", on_click=git, args=(hedef,))


def panel(baslik, sag=""):
    k = st.container(border=True, key="panel_" + "".join(c if c.isalnum() else "_" for c in baslik))
    k.html(f'<div class="pbas"><b>{escape(baslik)}</b><span>{escape(sag)}</span></div>')
    return k


def gosterge_svg(yuzde_, alt):
    """Yarım daire: yayın sonu %130, koyu çizgi önceki ay ortalaması (%100)."""
    SON = 130

    def nokta(p, r):
        a = math.pi * (1 - min(max(p, 0), SON) / SON)
        return f"{110 + r * math.cos(a):.1f} {108 - r * math.sin(a):.1f}"
    yay = lambda p: f"M {nokta(0, 82)} A 82 82 0 0 1 {nokta(p, 82)}"
    x1, x2 = nokta(100, 66).split(), nokta(100, 102).split()
    return svg_resim(
            f'<svg viewBox="0 0 220 128"><path d="{yay(SON)}" fill="none" stroke="#e6e8ec" stroke-width="24"/>'
            f'<path d="{yay(yuzde_)}" fill="none" stroke="{RENK}" stroke-width="24"/>'
            f'<line x1="{x1[0]}" y1="{x1[1]}" x2="{x2[0]}" y2="{x2[1]}" stroke="#1d2b3f" stroke-width="3"/>'
            f'<text x="110" y="104" text-anchor="middle" font-size="27" font-weight="800" fill="#1d2b3f">'
            f'%{tr(yuzde_)}</text><text x="110" y="123" text-anchor="middle" font-size="9.5" fill="#5b6675">'
            f'{alt}</text></svg>', "gosterge", f"Önceki ay ortalamasının yüzde {tr(yuzde_)} kadarı")


def halka(sayilar, birim="bulgu"):
    top, ac, cevre = sum(sayilar.values()), 0, 2 * math.pi * 46
    dilim = ""
    for ad, n in sayilar.items():
        if n:
            u = cevre * n / top
            dilim += (f'<circle cx="65" cy="65" r="46" fill="none" stroke="{DURUM_RENK[ad]}" stroke-width="20" '
                      f'stroke-dasharray="{max(u - 2, 1):.2f} {cevre:.2f}" stroke-dashoffset="{-ac:.2f}" '
                      f'transform="rotate(-90 65 65)"/>')
            ac += u
    satir = "".join(f'<div><i style="background:{DURUM_RENK[a]}"></i><span>{a}</span><span>{n} adet</span>'
                    f'<b>%{tr(100 * n / top)}</b></div>' for a, n in sayilar.items())
    resim = svg_resim(
            f'<svg viewBox="0 0 130 130">{dilim}'
            f'<text x="65" y="66" text-anchor="middle" font-size="19" font-weight="700" fill="#1d2b3f">{top}</text>'
            f'<text x="65" y="80" text-anchor="middle" font-size="9.5" fill="#5b6675">{birim}</text></svg>', "daire", f"{top} {birim}")
    return f'<div class="halka">{resim}<div class="acik">{satir}</div></div>'


STIL = """<style>
.stApp {background:#f4f5f8;}
[data-testid="stHeader"] {background:#1f3a5f; height:3.75rem;}
[data-testid="stHeader"] button, [data-testid="stHeader"] a, [data-testid="stHeader"] span,
[data-testid="stHeader"] svg {color:#fff !important;}
[data-testid="stMainBlockContainer"] {padding:4.7rem 1.5rem 3rem; max-width:1500px;}
.ustbar {position:fixed; top:0; height:3.75rem; display:flex; align-items:center; gap:14px; z-index:999991;
  color:#fff; pointer-events:none; padding-left:26px; white-space:nowrap;}
.ustbar b {font-size:16px;} .ustbar span {font-size:12.5px; color:#cdd8e6; border-left:1px solid #54708f; padding-left:14px;}
[data-testid="stSidebar"] {background:#fff; border-right:1px solid #e3e6eb;}
[data-testid="stSidebarHeader"] {background:#1f3a5f; height:3.75rem; margin:0 -1.25rem; width:calc(100% + 2.5rem); flex-shrink:0; padding:0 .75rem;}
[data-testid="stSidebarHeader"] * {color:#fff !important;}
[data-testid="stSidebarUserContent"] {padding-top:.75rem;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:.15rem;}
.marka {display:inline-block; font-weight:900; font-size:20px; letter-spacing:.5px; color:#1d2b3f; margin:0 0 2px 8px;}
.marka i {display:inline-block; width:10px; height:16px; background:#d8232a; margin-right:7px; transform:skewX(-14deg);}
.mbas {font-size:11px; font-weight:700; letter-spacing:.8px; color:#6b7686; margin:12px 0 2px 8px;}
[data-testid="stSidebar"] .stButton button {width:100%; justify-content:flex-start; border:0; background:transparent;
  color:#27364a; padding:.3rem .65rem; min-height:2.1rem; border-left:3px solid transparent; border-radius:5px;}
[data-testid="stSidebar"] .stButton button > div {justify-content:flex-start;}
[data-testid="stSidebar"] .stButton button:hover {background:#f0f3f8;}
.smg {font-family:"Material Symbols Rounded"; font-size:19px; line-height:1; font-weight:400; vertical-align:-4px;
  margin-right:7px; font-feature-settings:"liga"; display:inline-block; width:19px; overflow:hidden; white-space:nowrap;}
.rozet {background:#fff; color:#1d2b3f; border-radius:4px; font-size:11.5px; font-weight:600; padding:2px 7px; white-space:nowrap;}
.rozet i {display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:5px;}
.fark {border-radius:4px; font-size:11.5px; font-weight:700; padding:2px 6px; white-space:nowrap;}
.fark.kotu {background:#fde4e4; color:#b01818;} .fark.iyi {background:#dff5e3; color:#0a6b1a;} .fark.notr {background:#eceff3; color:#3c4858;}
.kpi {border-radius:6px; color:#fff; height:158px; position:relative; overflow:hidden; padding:11px 13px; box-shadow:0 1px 3px #0003;}
.kpi.koyu {color:#2b2208;}
.sat {display:flex; justify-content:space-between; align-items:center; gap:8px;}
.sat > b {font-size:14.5px;} .kpi small {font-size:12px; opacity:.95; display:block;}
.buyuk {font-size:29px; font-weight:800; line-height:1.25; white-space:nowrap;} .buyuk em {font-style:normal; font-size:14px; font-weight:700;}
.mini {position:absolute; left:0; bottom:0; width:100%; height:38px;}
.bolum {background:#fff; border:1px solid #e0e3e9; border-radius:6px; overflow:hidden; height:158px; color:#1d2b3f; position:relative;}
.bolum .sat {color:#fff; padding:6px 11px;} .bolum .ic {padding:8px 11px;}
.bolum small {font-size:12px; color:#5b6675; display:block;} .bolum .buyuk {font-size:23px;}
.bolum .alt {position:absolute; left:11px; right:11px; bottom:10px;}
.serit {display:flex; gap:2px; height:5px; margin-top:5px;} .serit i {display:block; height:5px;}
[class*="st-key-kart_"] {position:relative; gap:0;}
[class*="st-key-kart_"]:hover {filter:brightness(1.06);}
[class*="st-key-ac_"] {position:absolute !important; inset:0; width:100% !important; height:100%; z-index:2;}
[class*="st-key-ac_"] * {height:100%; width:100%;}
[class*="st-key-ac_"] button {opacity:0; cursor:pointer;}
[class*="st-key-kart_"]:has(button:focus-visible) {outline:3px solid #1f3a5f; outline-offset:2px; border-radius:6px;}
[class*="st-key-panel_"] {background:#fff; border-color:#e0e3e9; border-radius:6px; padding:0 .85rem .8rem; overflow:hidden;}
.pbas {background:var(--acik); margin:0 -.85rem; padding:7px 13px; display:flex; justify-content:space-between; gap:10px; font-size:13.5px; color:#1d2b3f;}
.pbas span {font-size:12px; color:#5b6675;}
.gosterge {display:block; width:100%; max-width:290px; margin:14px auto 0;}
.ikili {display:flex; border-top:1px solid #e6e8ec; margin-top:6px; padding-top:8px; text-align:center; color:#1d2b3f;}
.ikili div {flex:1;} .ikili div + div {border-left:1px solid #e6e8ec;} .ikili small {display:block; color:#5b6675; font-size:11.5px;}
.halka {display:flex; flex-wrap:wrap; align-items:center; justify-content:center; gap:10px; min-height:236px; color:#1d2b3f;}
.halka .daire {width:138px;} .acik {min-width:140px; font-size:12.5px;}
.acik div {display:flex; gap:7px; align-items:center; padding:3px 0;} .acik i {width:9px; height:9px;} .acik span:first-of-type {flex:1;}
.bulgu {width:100%; border-collapse:collapse; font-size:13.5px; color:#1d2b3f;}
.bulgu th {text-align:right; font-size:12px; color:#5b6675; font-weight:600; padding:6px 8px; border-bottom:1px solid #dfe3e8;}
.bulgu td {text-align:right; padding:6px 8px; border-bottom:1px solid #eef0f3; white-space:nowrap;}
.bulgu th:first-child, .bulgu td:first-child {text-align:left; white-space:normal;}
.kaydir {overflow-x:auto;}
[data-testid="stMetric"] {background:#fff;}
[data-testid="stMetricLabel"] *, [data-testid="stMetricDelta"] * {white-space:normal; overflow:visible;}
/* Dar pencerede kutular kesilmek yerine alt satıra geçsin */
[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"], [class*="st-key-kart_"], [class*="st-key-panel_"], .kt) {flex-wrap:wrap;}
[data-testid="stColumn"]:has([class*="st-key-kart_"]) {min-width:235px;}
[data-testid="stColumn"]:has(> [data-testid="stVerticalBlock"] .kt) {min-width:190px;}
[data-testid="stColumn"]:has([class*="st-key-panel_"]) {min-width:min(225px, 100%);}
[data-testid="stToolbarActionButtonIcon"] {filter:invert(1);}
.ustbar img.a {height:25px;} .ustbar img.y {height:14px; margin-left:-7px;} .ustbar span {display:inline-block;}
.yol {font-size:12.5px; color:#6b7686;} .yol b {color:#1d2b3f;}
.afis {background:var(--r); color:var(--ry); border-radius:6px; padding:15px 20px; display:flex; justify-content:space-between;
  align-items:center; gap:16px; min-height:80px;}
.afis h2 {font-size:25px; font-weight:800; color:inherit; padding:0; margin:0; line-height:1.2;} .afis p {margin:3px 0 0; font-size:13px; opacity:.95;}
.afis img {height:50px; opacity:.42;}
.kt {background:#fff; border:1px solid #e0e3e9; border-radius:6px; height:126px; padding:10px 13px; position:relative; overflow:hidden; color:#1d2b3f;}
.kt small {font-size:12.5px; color:#4b586b; display:block;} .kt .buyuk {font-size:26px;} .kt.dolu {background:var(--r); border-color:var(--r); color:var(--ry);}
.kt.dolu small {color:inherit;} .kt .alt {font-size:11.5px; margin-top:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;} .kt .mini {height:30px;}
.st-key-suzgec {background:linear-gradient(90deg, var(--acik), #f7f8fb 65%); border-color:var(--cizgi); border-radius:6px; padding:12px 18px 6px;}
.arabas {display:flex; justify-content:space-between; align-items:center; color:#1d2b3f; font-size:13px;}
.arabas b {font-size:16px;} .arabas i {font-style:normal; background:var(--r); color:var(--ry); border-radius:4px; font-size:12px; font-weight:700; padding:4px 9px; margin-left:8px;}
.ornek {display:block; width:100%; height:56px; margin-bottom:-6px;}
.st-key-hizli button {min-height:2rem; padding:.2rem .8rem; background:#fff; border:1px solid var(--cizgi); color:#1d2b3f;}
.st-key-hizli button[kind="primary"] {background:var(--r); border-color:var(--r); color:var(--ry); font-weight:700;}
.st-key-suzgec [data-testid="stButtonGroup"] button {padding:.2rem .6rem;}
.st-key-suzgec button[kind="pillsActive"] {background:var(--r); border-color:var(--r); color:var(--ry);}
.sonuc {font-size:15px; color:#1d2b3f;}
.dip {border-top:1px solid #dfe3e8; margin-top:22px; padding-top:12px; display:flex; justify-content:space-between; flex-wrap:wrap; font-size:12px; color:#6b7686;}
.st-key-ofis_dis {overflow-x:auto; border:1px solid #d5dfcf; border-radius:12px;}
.st-key-ofis_ic {position:relative; min-width:860px; gap:0;} .ofis {display:block; width:100%;}
[class*="st-key-kisi_"] {position:absolute !important; width:9% !important; height:16%; transform:translate(-50%,-82%); z-index:3;}
[class*="st-key-kisi_"] * {width:100%; height:100%;} [class*="st-key-kisi_"] button {opacity:0; cursor:pointer;}
[class*="st-key-kisi_"]:has(button:focus-visible) {outline:3px solid #1f3a5f; border-radius:8px;}
.sk {background:#fff; border:1px solid #e0e3e9; border-radius:14px; padding:14px 16px; min-height:262px; color:#1d2b3f; font-size:12.5px;}
.sk .yuv {width:44px; height:44px; border-radius:50%; border:2px solid; display:flex; align-items:center; justify-content:center; background:#f2f4f8;}
.sk .yuv .smg {margin:0; font-size:22px; width:22px;} .sk h4 {font-size:15.5px; margin:8px 0 0; padding:0;} .sk .rozet {border:1px solid #e0e3e9; border-radius:12px; padding:3px 9px;}
.sk .ik {display:flex; gap:8px; margin:9px 0;} .sk .ik div {flex:1; background:#f3f4f6; border-radius:8px; padding:7px 10px; min-width:0;}
.sk .ik small {display:block; font-size:10px; font-weight:700; letter-spacing:.4px; color:#6b7686; text-transform:none;} .sk .ik b {font-size:16px; white-space:nowrap;}
.sk .cub {height:5px; background:#e7e8ea; border-radius:3px; margin-bottom:4px;} .sk .cub i {display:block; height:5px; border-radius:3px;} .sk p {margin:7px 0 0; font-size:12.5px; line-height:1.45;}
.st-key-yolcu {align-items:center; gap:.3rem;}
@media (max-width:640px) {.afis img {display:none;}}
@media (max-width:900px) {.ustbar span {display:none;}}
@media (max-width:640px) {[data-testid="stMainBlockContainer"] {padding-left:.8rem; padding-right:.8rem;}
  .ustbar {padding-left:46px;}}
</style>"""

# ---------- Sayfa ----------
st.html(STIL)
st.html("<style>:root {--r:#1f3a5f; --ry:#fff; --acik:#e9edf4; --cizgi:#cfd8e4;}</style>")
giris()

liste = dosyalar()
if not liste:
    st.error("Excel dosyası bulunamadı. Aylık tabloyu `veri` klasörüne koyun.")
    st.stop()
raporlar = {}
for p in liste:
    try:
        r = yukle(str(p), p.stat().st_mtime)
        raporlar[r.ay] = r
    except Exception as e:
        st.warning(f"“{p.name}” okunamadı: {e}")
if not raporlar:
    st.stop()

MENU = {
    "GENEL": [("ana", "Ana Sayfa", "home"), ("ofis", "Sanal Ofis", "apartment"), ("bulgular", "Bulgular", "notifications")],
    "KOMPOZİT PANEL": [("kompozit", "Üretim ve Hatlar", "factory"), ("fire", "Fire", "recycling"),
                       ("durus", "Duruş", "timer_pause")],
    "BOYAHANE": [("boya", "Boya Hattı", "format_paint"), ("toz", "Toz Boya ve Mix", "blender")],
    "DİĞER HATLAR": [("kor", "Kor Hattı", "layers"), ("dilme", "Dilme ve Boy Kesme", "content_cut"),
                     ("profil", "Profil Hatları", "view_column")],
    "RAPORLAMA": [("sunum", "Aylık Sunum", "slideshow"), ("toplam", "Ay ve Yıl Toplamları", "table_chart")],
}
# bölüm: (zemin rengi, zemindeki yazı, grafik rengi)
SAYFA_RENK = {"kompozit": ("#4f3fb5", "#fff", "#6b4ce0"), "fire": ("#b5321c", "#fff", "#c8452d"),
              "durus": ("#1759a8", "#fff", "#257de0"), "boya": ("#ffc425", "#2b2208", "#c98a00"),
              "toz": ("#a3246b", "#fff", "#b93a80"), "kor": ("#4a6b16", "#fff", "#6c9a1f"),
              "dilme": ("#0b6e63", "#fff", "#12897b"), "profil": ("#1f3a5f", "#fff", "#3a6295")}
ADLAR = {k: ad for grup in MENU.values() for k, ad, _ in grup}
GRUPLAR = {k: grup for grup, ogeler in MENU.items() for k, *_ in ogeler}
SAYFA = st.session_state.setdefault("sayfa", "ana")
ZEMIN, YAZI, RENK = SAYFA_RENK.get(SAYFA, (LACIVERT, "#fff", "#6b4ce0"))
st.html(f"<style>:root {{--r:{ZEMIN}; --ry:{YAZI}; --acik:color-mix(in srgb, {ZEMIN if SAYFA != 'ana' else '#4f3fb5'} 11%, #fff); "
        f"--cizgi:color-mix(in srgb, {ZEMIN} 30%, #fff);}}</style>")

with st.sidebar:
    for grup, ogeler in MENU.items():
        st.html(f'<div class="mbas">{grup}</div>')
        for k, ad, ik in ogeler:
            st.button(ad, key=f"nav_{k}", icon=f":material/{ik}:", on_click=git, args=(k,), width="stretch")
st.html(f'<style>[data-testid="stSidebar"] .st-key-nav_{SAYFA} button {{background:#e8f0fa; '
        f'border-left-color:#1759a8; color:#1759a8; font-weight:700;}}</style>')

aylar = sorted(raporlar, reverse=True)
sol, sag = st.columns([3, 1], vertical_alignment="center")
ay = sag.selectbox("Ay", aylar, format_func=lambda a: f"{AYLAR[a.month - 1]} {a.year}", label_visibility="collapsed")
R = raporlar[ay]
tum_gunler = sorted(R.hat.gun.unique())
SON_GUN = tum_gunler[-1].day
calisan = [h for h in vo.HATLAR if R.hat[R.hat.hat == h].uretim.sum() > 0]
AY_ADI = f"{AYLAR[ay.month - 1]} {ay.year}"
# Süzgeç yalnızca bölüm sayfalarında geçerlidir; ana sayfa hep ayın tamamını gösterir.
GUN_K, HAT_K = f"gun_{ay}", f"hat_{ay}"
st.session_state.setdefault(GUN_K, (1, SON_GUN))  # sürgüden ayrı saklanır: sayfa değişince silinmez
st.session_state[HAT_K] = st.session_state.get(HAT_K, calisan)
SUZULUR, HATLI = SAYFA in SAYFA_RENK, SAYFA in ("kompozit", "fire", "durus")
ilk, son = st.session_state[GUN_K] if SUZULUR else (1, SON_GUN)
secili = st.session_state[HAT_K] if HATLI else calisan
st.html(f'<div class="ustbar"><img class="a" src="{gorsel("at.png")}" alt=""><img class="y" '
        f'src="{gorsel("yazi_beyaz.png")}" alt="ALBOND"><span>Üretim Yönetim Raporu · {AY_ADI}</span></div>')


def banner(alt):
    st.html(f'<div class="afis"><div><h2>{ADLAR[SAYFA]}</h2><p>{escape(alt)}</p></div>'
            f'{svg_resim(CIZIMLER.replace("RNK", YAZI), "")}</div>')


def aralik_sec(a, b):
    st.session_state[GUN_K] = (a, b)
    st.session_state["gun_surum"] = st.session_state.get("gun_surum", 0) + 1  # sürgü yeni değerle kurulsun


def surgu_oku(anahtar):
    st.session_state[GUN_K] = st.session_state[anahtar]


def suzgec(seri):
    """Hat ve gün seçimi; sürgünün üstünde o günlerin değerleri görünür."""
    with st.container(border=True, key="suzgec"):
        a, b = st.columns([1.35, 3.4]) if HATLI else (None, st.container())
        if HATLI:
            a.pills("Kompozit hatlar", vo.HATLAR, selection_mode="multi", key=HAT_K)
        with b:
            x, y = st.columns([2, 1], vertical_alignment="center")
            with x.container(horizontal=True, gap="small", key="hizli"):
                for ad, i, j in (("Tüm ay", 1, SON_GUN), ("1–10", 1, 10), ("11–20", 11, 20), (f"21–{SON_GUN}", 21, SON_GUN)):
                    st.button(ad, key=f"hizli_{i}_{j}", on_click=aralik_sec, args=(i, j),
                              type="primary" if (ilk, son) == (i, j) else "secondary")
            y.html(f'<div class="arabas"><span></span><div><b>{ARALIK}</b><i>{len(gunler)} gün</i></div></div>')
            d = [float(seri.get(g, 0) or 0) for g in tum_gunler]
            ust, adim = max(d) or 1, 1000 / len(d)
            st.html(svg_resim('<svg viewBox="0 0 1000 56" preserveAspectRatio="none">' + "".join(
                f'<rect x="{i * adim + adim * .16:.1f}" y="{54 - 50 * v / ust:.1f}" width="{adim * .68:.1f}" '
                f'height="{50 * v / ust:.1f}" fill="{RENK}" fill-opacity="{1 if ilk <= i + 1 <= son else .22}"/>'
                for i, v in enumerate(d)) + "</svg>", "ornek"))
            anahtar = f"surgu_{ay}_{st.session_state.get('gun_surum', 0)}"
            if anahtar not in st.session_state:
                st.session_state["surgu_bas"] = (ilk, son)
            st.select_slider("Gün aralığı", [g.day for g in tum_gunler], value=st.session_state["surgu_bas"],
                             key=anahtar, on_change=surgu_oku, args=(anahtar,), label_visibility="collapsed")


# Afişteki çizgi resimler: panel katmanı, bobin, merdane, istif, profil
CIZIMLER = ('<svg viewBox="0 0 400 60"><g fill="none" stroke="RNK" stroke-width="2.2">'
            '<path d="M4 20L44 6l32 12-40 14zM4 28l32 12 40-14M4 36l32 12 40-14M4 20v16M36 32v16M76 18v16"/>'
            '<circle cx="124" cy="30" r="25"/><circle cx="124" cy="30" r="17"/><circle cx="124" cy="30" r="8"/>'
            '<circle cx="202" cy="17" r="12"/><circle cx="202" cy="43" r="12"/><path d="M168 30h68"/>'
            '<path d="M258 12h60v8h-60zM258 26h60v8h-60zM258 40h60v8h-60z"/>'
            '<path d="M344 6h10v38h40v10h-50zM354 34l12 10"/></g></svg>')
gunler = [g for g in tum_gunler if ilk <= g.day <= son]
tam = len(gunler) == len(tum_gunler) and set(calisan) <= set(secili)
ARALIK = f"{ilk}–{son} {AY_ADI}" if ilk != son else f"{ilk} {AY_ADI}"


def suz(df):
    df = df[df.gun.isin(gunler)]
    return df[df.hat.isin(secili)] if "hat" in df else df


H, U, F, D = suz(R.hat), suz(R.urun), suz(R.fire), suz(R.durus)
B, BF, BD, X = suz(R.boya), suz(R.boya_fire), suz(R.boya_durus), suz(R.diger)
sirali = [h for h in HAT_RENK if h in secili and H[H.hat == h].uretim.sum() > 0]
uretim, fire, saat = H.uretim.sum(), H.fire.sum(), H.calisma_dk.sum() / 60
oran = yuzde(fire, uretim)
nedenli = D[D.neden != vo.SAYIM]
BULGU = bulgular(R)
N_ONCE = ay.month - 1
ONCE = f"Önceki {N_ONCE} ay ort."

hat_ozet = pd.DataFrame([{
    "Hat": h, "Sağlam üretim (m²)": g.uretim.sum(), "Fire (m²)": g.fire.sum(),
    "Fire %": yuzde(g.fire.sum(), g.uretim.sum()), "Çalışma (saat)": g.calisma_dk.sum() / 60,
    "Saatlik üretim (m²)": (g.uretim.sum() + g.fire.sum()) / (g.calisma_dk.sum() / 60)
    if g.calisma_dk.sum() else None,
    "Üretim yapılan gün": int((g.uretim > 0).sum()),
} for h, g in H.groupby("hat")])
GUNLUK = H.groupby("gun")[["uretim", "fire", "calisma_dk"]].sum()
GUNLUK = GUNLUK[GUNLUK.uretim > 0]
TUM_HAT = R.hat[R.hat.hat.isin(secili)].groupby("gun")


def bulgu(bolum, ad):
    return next((b for b in BULGU if b["bolum"] == bolum and b["ad"] == ad), None)


def bolum_bulgulari(bolum):
    return [b for b in BULGU if b["bolum"] == bolum]


def sayac(liste_):
    return {d: sum(b["durum"] == d for b in liste_) for d in DURUM_RENK}


def en_kotu_durum(liste_):
    return next((d for d in DURUM_RENK if any(b["durum"] == d for b in liste_)), "")


KURAL = (f"Kıyas, {AY_ADI} ayının tamamı ile önceki {N_ONCE} ayın aylık ortalaması arasındadır; gün ve hat seçiminden "
         f"etkilenmez. Kötüleşme %{DIKKAT_ESIGI}'i aşarsa Dikkat, %{ALARM_ESIGI}'i aşarsa Alarm olur. "
         f"Üretimin azalması arızadan değil, siparişten de kaynaklanabilir.")


def bulgu_tablosu(liste_, bolumlu=False):
    if not liste_:
        st.info("Bu ay için önceki aylarla kıyas yapılamıyor.")
        return
    satir = "".join(
        f'<tr><td>{escape(b["ad"])}{" · <small>" + ADLAR[b["bolum"]] + "</small>" if bolumlu else ""}</td>'
        f'<td><b>{degerli(b)}</b></td><td>{degerli(b, "onceki")}</td><td>{degisim_etiketi(b)}</td>'
        f'<td>{rozet(b["durum"])}</td></tr>' for b in liste_)
    st.html(f'<div class="kaydir"><table class="bulgu"><tr><th>Gösterge</th><th>{AY_ADI}</th><th>{ONCE}</th>'
            f'<th>Değişim</th><th>Durum</th></tr>{satir}</table></div>')


def kiyas_paneli(bolum):
    with panel("Önceki aylarla kıyas", f"{AY_ADI}, ayın tamamı"):
        bulgu_tablosu(bolum_bulgulari(bolum))


def kpi(k, anahtar, baslik, deger, birim, renk, b, seri, hedef, koyu=False):
    b = b if tam else None  # kıyas yalnızca ayın tamamı için anlamlı
    alt = f"{ONCE[:-1]}: {degerli(b, 'onceki')}" if b else "Seçili aralık" if not tam else ""
    with k:
        tiklanir(anahtar, f'<div class="kpi{" koyu" if koyu else ""}" style="background:{renk}">'
                 f'<div class="sat"><b>{baslik}</b>{rozet(b["durum"]) if b else ""}</div><small>{ARALIK}</small>'
                 f'<div class="sat"><div class="buyuk">{deger} <em>{birim}</em></div>{degisim_etiketi(b)}</div>'
                 f'<small>{alt}</small>{cizgi(seri, "#33270a" if koyu else "#ffffff")}</div>', hedef, f"{baslik}: raporu aç")


def kutular(liste_):
    """Bölüm sayfasının üst kutuları; ilki dolu renklidir. (başlık, değer, birim, alt yazı, günlük seri, bulgu)"""
    for i, (k, (baslik, deger, birim, alt, seri, b)) in enumerate(zip(st.columns(len(liste_)), liste_)):
        b = b if tam else None
        alt = f"{degisim_etiketi(b)} {N_ONCE} ay ort: {degerli(b, 'onceki')}" if b else escape(alt)
        k.html(f'<div class="kt{"" if i else " dolu"}"><small>{escape(baslik)}</small><div class="buyuk">{deger} '
               f'<em>{birim}</em></div><div class="alt">{alt}</div>{cizgi(seri, RENK if i else YAZI)}</div>')


def gosterge_paneli(b, baslik="Önceki aylara göre"):
    with panel(baslik):
        if not b:
            st.info("Önceki ay verisi yok.")
            return
        st.html(gosterge_svg(100 * b["deger"] / b["onceki"], f"{ONCE} = %100 (koyu çizgi)")
                + f'<div class="ikili"><div><small>{AY_ADI}</small><b>{degerli(b)}</b></div><div><small>{ONCE}</small>'
                  f'<b>{degerli(b, "onceki")}</b></div></div><div style="text-align:center;margin-top:8px;font-size:12.5px">'
                  f'{degisim_etiketi(b)} &nbsp;{escape(b["ad"])}</div>')


def bolum_karti(k, sayfa, ik, etiket, deger, birim, alt):
    renk, _, _ = SAYFA_RENK[sayfa]
    koyu = sayfa == "boya"
    bl = bolum_bulgulari(sayfa)
    s = sayac(bl)
    ozet = ", ".join(f"{n} {d.lower()}" for d, n in s.items() if n and d != "Normal") or ("Hepsi normal" if bl else "")
    serit = "".join(f'<i style="flex:{n};background:{DURUM_RENK[d]}"></i>' for d, n in s.items() if n)
    yazi = ";color:#2b2208" if koyu else ""
    with k:
        tiklanir(f"b_{sayfa}", f'<div class="bolum"><div class="sat" style="background:{renk}{yazi}">'
                 f'<b>{simge(ik)}{ADLAR[sayfa]}</b>{rozet(en_kotu_durum(bl))}</div><div class="ic"><small>{etiket}</small>'
                 f'<div class="buyuk">{deger} <em>{birim}</em></div><small>{alt}</small></div>'
                 f'<div class="alt"><small>{ozet}</small><div class="serit">{serit}</div></div></div>',
                 sayfa, f"{ADLAR[sayfa]}: raporu aç")


def one_cikanlar():  # ** işaretleri kalın yazıdır
    toplam_gun = H.groupby("gun")[["uretim", "fire"]].sum()
    toplam_gun = toplam_gun[toplam_gun.uretim > 0]
    toplam_gun["oran"] = 100 * toplam_gun.fire / (toplam_gun.uretim + toplam_gun.fire)
    en_iyi, en_kotu = toplam_gun.uretim.idxmax(), toplam_gun.oran.idxmax()
    maddeler = [
        f"En yüksek üretim **{gun_adi(en_iyi)}** günü: {tr(toplam_gun.uretim[en_iyi])} m².",
        f"En yüksek fire oranı **{gun_adi(en_kotu)}** günü: {yz(toplam_gun.oran[en_kotu])}.",
    ]
    dolu = hat_ozet[hat_ozet["Sağlam üretim (m²)"] > 0]
    if len(dolu) > 1:
        z = dolu.loc[dolu["Fire %"].idxmax()]
        maddeler.append(f"Fire oranı en yüksek hat **{z['Hat']}**: {yz(z['Fire %'])}.")
    if len(F):
        g = F.groupby("grup").m2.sum()
        maddeler.append(f"Firenin en büyük kaynağı **{g.idxmax()}**: "
                        f"{tr(g.max())} m² ({yz(100 * g.max() / g.sum(), 0)}).")
    if nedenli.dk.sum():
        g = nedenli.groupby("neden").dk.sum()
        maddeler.append(f"Nedeni yazılı duruşta ilk sıra **{g.idxmax()}**: "
                        f"{tr(g.max() / 60)} saat ({yz(100 * g.max() / g.sum(), 0)}).")
    return maddeler


def bolum_toplam(ad):
    return X[X.bolum == ad].miktar.sum()


def ana():
    gt = H.groupby("gun")[["uretim", "fire", "calisma_dk"]].sum()
    gt = gt[gt.uretim > 0]
    tum = gt.uretim + gt.fire
    k = st.columns(4)
    kpi(k[0], "fire", "Kompozit fire oranı", yz(oran, 2), "", "#1759a8", bulgu("fire", "Kompozit fire oranı"),
        100 * gt.fire / tum, "fire")
    kpi(k[1], "uretim", "Kompozit üretim", tr(uretim), "m²", "#4f3fb5", bulgu("kompozit", "Sağlam üretim"),
        gt.uretim, "kompozit")
    kpi(k[2], "saatlik", "Saatlik üretim", tr((uretim + fire) / saat) if saat else "–", "m²/saat", "#1759a8",
        bulgu("kompozit", "Saatlik üretim"), (60 * tum / gt.calisma_dk)[gt.calisma_dk > 0], "kompozit")
    kpi(k[3], "boya", "Boya hattı üretimi", tr(B.kg.sum()), "kg", "#ffc425", bulgu("boya", "Üretim"),
        B.kg[B.kg > 0], "boya", koyu=True)

    a, b, c = st.columns([2, 1, 1])
    with a, panel("Günlük kompozit üretimi (m²)", ARALIK):
        gunluk_sutun({"Sağlam üretim": H.groupby("gun").uretim.sum()}, gunler, "g_uretim", "m²", yukseklik=236)
    with b:
        gosterge_paneli(bulgu("kompozit", "Sağlam üretim"), "Üretim, önceki aylara göre")
    with c, panel("Bulguların dağılımı"):
        if BULGU:
            st.html(halka(sayac(BULGU)))
        else:
            st.info("Önceki ay verisi yok.")

    k = st.columns(4)
    ana_neden = F.groupby("grup").m2.sum()
    bolum_karti(k[0], "kompozit", "factory", "Sağlam üretim", tr(uretim), "m²",
                f"{len(sirali)} hat · {tr(saat)} saat çalışma")
    bolum_karti(k[1], "fire", "recycling", "Toplam fire", tr(fire), "m²",
                f"En çok: {ana_neden.idxmax()}" if len(ana_neden) else "Kayıt yok")
    dn = nedenli.groupby("neden").dk.sum()
    bolum_karti(k[2], "durus", "timer_pause", "Nedeni yazılı duruş", tr(nedenli.dk.sum() / 60), "saat",
                f"En çok: {dn.idxmax()}" if dn.sum() else "Kayıt yok")
    bolum_karti(k[3], "boya", "format_paint", "Fire oranı", yz(yuzde(B.fire.sum(), B.kg.sum()), 2), "",
                f"{tr(B.kg.sum())} kg üretim")
    k = st.columns(4)
    bolum_karti(k[0], "toz", "blender", "Toz boya", tr(bolum_toplam("Toz boya")), "kg",
                f"Boya mix: {tr(bolum_toplam('Boya mix'))} kg")
    bolum_karti(k[1], "kor", "layers", "Üretim", tr(bolum_toplam("Kor hattı")), "m²", "A2 core")
    bolum_karti(k[2], "dilme", "content_cut", "Dilme ve aktarma", tr(bolum_toplam("Dilme ve boy kesme")),
                "kg", "Dilme, aktarma ve boy kesme")
    p6, p8 = bolum_toplam('6" profil'), bolum_toplam('8" profil')
    bolum_karti(k[3], "profil", "view_column", '6" ve 8" profil', tr(p6 + p8), "kg",
                f'6": {tr(p6)} · 8": {tr(p8)} (hurda dahil)')
    if uretim:
        with panel("Öne çıkanlar", ARALIK):
            st.markdown("\n".join(f"- {m}" for m in one_cikanlar()))
    if BULGU:
        st.caption(KURAL)


def bulgular_sayfasi():
    banner(f"{AY_ADI}, önceki {N_ONCE} ayın ortalamasıyla karşılaştırıldı")
    if not BULGU:
        st.info("Bu ay için önceki aylarla kıyas yapılamıyor.")
        return
    sira = sorted(BULGU, key=lambda b: (list(DURUM_RENK).index(b["durum"]), -abs(b["degisim"])))
    for d in DURUM_RENK:
        grup = [b for b in sira if b["durum"] == d]
        if grup:
            with panel(d, f"{len(grup)} gösterge"):
                bulgu_tablosu(grup, bolumlu=True)
    st.caption(KURAL)


def kompozit():
    banner("Dört kompozit hattının üretimi, çalışması ve ürün dağılımı")
    suzgec(TUM_HAT.uretim.sum())
    if not uretim:
        st.info("Bu seçimde kompozit üretim yok. Başka hat ya da gün seçin.")
        return
    tum, sa = GUNLUK.uretim + GUNLUK.fire, GUNLUK.calisma_dk / 60
    kutular([("Sağlam üretim", tr(uretim), "m²", ARALIK, GUNLUK.uretim, bulgu("kompozit", "Sağlam üretim")),
             ("Saatlik üretim", tr((uretim + fire) / saat) if saat else "–", "m²/saat", ARALIK, (tum / sa)[sa > 0],
              bulgu("kompozit", "Saatlik üretim")),
             ("Günlük ortalama", tr(uretim / len(GUNLUK)), "m²/gün", f"{len(GUNLUK)} üretim günü", GUNLUK.uretim, None),
             ("Çalışma süresi", tr(saat), "saat", "hatların toplamı", sa, None),
             ("En iyi gün", tr(GUNLUK.uretim.max()), "m²", gun_adi(GUNLUK.uretim.idxmax()), GUNLUK.uretim, None)])
    a, b = st.columns([2, 1])
    with a, panel("Günlük üretim, hatlara göre (m²)", ARALIK):
        gunluk_sutun({h: H[H.hat == h].set_index("gun").uretim for h in sirali}, gunler, "k_gun", "m²", HAT_RENK, 270)
    with b:
        gosterge_paneli(bulgu("kompozit", "Sağlam üretim"))
    with panel("Hat karşılaştırması", ARALIK):
        tabloyu_yaz(hat_ozet)
    a, b = st.columns(2)
    with a, panel("Ürün dağılımı (m²)", ARALIK):
        yatay_sutun(U.groupby("urun").m2.sum(), "k_urun", "m²")
        if len(U):
            t = U.pivot_table(index="urun", columns="hat", values="m2", aggfunc="sum", fill_value=0)
            t["Toplam"] = t.sum(axis=1)
            tablo(t.sort_values("Toplam", ascending=False).reset_index().rename(columns={"urun": "Ürün"}),
                  etiket="Ürün ve hat tablosunu göster")
    with b, panel("Hatlara göre üretim (m²)", ARALIK):
        yatay_sutun(H.groupby("hat").uretim.sum(), "k_hat", "m²")
    kiyas_paneli("kompozit")


def fire_sayfasi():
    banner("Kompozit hatlarda fire oranı, kaynakları ve nedenleri")
    suzgec(TUM_HAT.fire.sum())
    if not fire:
        st.info("Bu seçimde fire kaydı yok. Başka hat ya da gün seçin.")
        return
    gt = 100 * GUNLUK.fire / (GUNLUK.uretim + GUNLUK.fire)
    grup = F.groupby("grup").m2.sum()
    kutular([("Fire oranı", yz(oran, 2), "", ARALIK, gt, bulgu("fire", "Kompozit fire oranı")),
             ("Toplam fire", tr(fire), "m²", ARALIK, GUNLUK.fire, None),
             ("Günlük ortalama", tr(fire / max(len(GUNLUK), 1)), "m²/gün", f"{len(GUNLUK)} üretim günü", GUNLUK.fire, None),
             ("En kötü gün", yz(gt.max()), "", gun_adi(gt.idxmax()) if len(gt) else "", gt, None),
             ("En büyük kaynak", yz(100 * grup.max() / grup.sum(), 0) if len(grup) else "–", "",
              grup.idxmax() if len(grup) else "", F.groupby("gun").m2.sum(), None)])
    a, b = st.columns([1.5, 1])
    with a, panel("Fire kaynakları (m²)", ARALIK):
        yatay_sutun(F.groupby("grup").m2.sum(), "f_grup", "m²")
    with b, panel("Vardiyaya göre fire (m²)", ARALIK):
        yatay_sutun(F.groupby("vardiya").m2.sum(), "f_vardiya", "m²")
        st.caption("Vardiya bazında üretim Excel'de yok; bu yüzden vardiya fire oranı hesaplanamaz.")
    with panel("Günlük fire oranı (%)", ARALIK):
        fig = go.Figure()
        for h in sirali:
            g = H[H.hat == h].set_index("gun").reindex(gunler)
            y = [yuzde(f, u) if u else None for f, u in zip(g.fire, g.uretim)]
            fig.add_scatter(x=gunler, y=y, name=h, mode="lines+markers", connectgaps=False,
                            line=dict(color=HAT_RENK[h], width=2),
                            marker=dict(size=8, line=dict(color="white", width=2)),
                            hovertemplate=f"{h}: %%{{y:.1f}}<extra></extra>")
        gun_ekseni(fig, gunler)
        fig.update_xaxes(hoverformat="%d.%m.%Y")
        fig.update_yaxes(rangemode="tozero")
        fig.update_layout(hovermode="x unified")
        ciz(fig, "k_oran", lejant=len(sirali) > 1, birim_y="Fire %")
        gt = H.assign(oran=[yuzde(f, u) if u else None for f, u in zip(H.fire, H.uretim)])
        gt = gt[gt.uretim > 0][["gun", "hat", "uretim", "fire", "oran"]]
        gt["gun"] = gt.gun.map(gun_adi)
        tablo(gt.rename(columns={"gun": "Gün", "hat": "Hat", "uretim": "Sağlam üretim (m²)",
                                 "fire": "Fire (m²)", "oran": "Fire %"}), etiket="Günlük tabloyu göster")
    ned = F.groupby(["grup", "neden"], as_index=False).m2.sum().sort_values("m2", ascending=False)
    ilk10 = ned.head(10)
    if len(ilk10):
        with panel("En çok fire yaratan 10 neden (m²)", ARALIK):
            toplam_f = ned.m2.sum()
            yatay_sutun(ilk10.groupby("neden").m2.sum(), "f_neden", "m²", toplam=toplam_f)
            st.caption(f"Bu 10 neden toplam firenin {yz(100 * ilk10.m2.sum() / toplam_f, 0)} kadarını oluşturur.")
            tablo(ned.rename(columns={"grup": "Kaynak", "neden": "Neden", "m2": "Fire (m²)"}),
                  etiket="Tüm nedenleri göster")
    kiyas_paneli("fire")


def durus_sayfasi():
    banner("Kompozit hatlarda duruş süreleri ve nedenleri")
    tum_ned = R.durus[(R.durus.neden != vo.SAYIM) & R.durus.hat.isin(secili)]
    suzgec(tum_ned.groupby("gun").dk.sum())
    if not secili:
        st.info("En az bir hat seçin.")
        return
    acik = D.merge(H[["gun", "hat", "kapali"]], on=["gun", "hat"])
    kapali_gun = H.groupby("hat").kapali.sum()
    sayim_acik = acik[(acik.neden == vo.SAYIM) & ~acik.kapali].dk.sum()
    g = nedenli.groupby("gun").dk.sum() / 60
    kutular([("Nedeni yazılı duruş", tr(nedenli.dk.sum()), "dk", ARALIK, g, bulgu("durus", "Nedeni yazılı duruş")),
             ("Ürün değiştirme", tr(nedenli[nedenli.neden.str.startswith("Ürün")].dk.sum()), "dk", ARALIK,
              nedenli[nedenli.neden.str.startswith("Ürün")].groupby("gun").dk.sum(), bulgu("durus", "Ürün değiştirme")),
             ("Sayım farkı", tr(sayim_acik), "dk", "çalışılan günlerde", [], None),
             ("Üretim yapılmayan", tr(kapali_gun.sum()), "hat-gün", ", ".join(f"{h}: {int(n)}" for h, n in kapali_gun.items()),
              [], None)])
    with panel("Duruş nedenleri (dakika)", ARALIK):
        yatay_sutun(nedenli.groupby("neden").dk.sum(), "d_neden", "dk")
        st.caption("“Sayım farkı” bir duruş nedeni belirtmediği için bu grafiğe katılmaz. "
                   "Üretim yapılmayan gün, 24 saatin tamamı duruş yazılan gündür: "
                   + ", ".join(f"{h}: {int(n)}" for h, n in kapali_gun.items()) + ".")
        dt_ = D.pivot_table(index="neden", columns="hat", values="dk", aggfunc="sum").reset_index()
        tablo(dt_.rename(columns={"neden": "Duruş nedeni (dakika)"}), etiket="Hat bazında duruş tablosunu göster")
    kiyas_paneli("durus")


def boya():
    banner("Boya hattı üretimi, hızı, firesi ve duruşları")
    suzgec(R.boya.set_index("gun").kg)
    c = B[B.kg > 0].set_index("gun")
    kutular([("Üretim", tr(B.kg.sum()), "kg", ARALIK, c.kg, bulgu("boya", "Üretim")),
             ("Metraj", tr(B.metraj.sum()), "m", ARALIK, c.metraj, None),
             ("Fire oranı", yz(yuzde(B.fire.sum(), B.kg.sum()), 2), "", ARALIK, 100 * c.fire / (c.fire + c.kg),
              bulgu("boya", "Fire oranı")),
             ("Hat hızı", tr(B.metraj.sum() / B.calisma_dk.sum(), 1) if B.calisma_dk.sum() else "–", "m/dk", ARALIK,
              (c.metraj / c.calisma_dk)[c.calisma_dk > 0], bulgu("boya", "Hat hızı")),
             ("Duruş", tr(B.durus_dk.sum()), "dk", ARALIK, c.durus_dk, bulgu("boya", "Duruş"))])
    a, b = st.columns([2, 1])
    with b:
        gosterge_paneli(bulgu("boya", "Üretim"))
    with a, panel("Günlük boya üretimi (kg)", ARALIK):
        gunluk_sutun({"Üretim": B.set_index("gun").kg}, gunler, "b_gun", "kg", yukseklik=270)
        t = B[B.kg > 0].copy()
        t["oran"] = 100 * t.fire / (t.fire + t.kg)
        t["gun"] = t.gun.map(gun_adi)
        tablo(t.rename(columns={"gun": "Gün", "kg": "Üretim (kg)", "metraj": "Metraj (m)", "fire": "Fire (kg)",
                                "calisma_dk": "Çalışma (dk)", "durus_dk": "Duruş (dk)", "oran": "Fire %"}),
              etiket="Günlük tabloyu göster")
    with panel("Fire nedenleri (kg)", ARALIK):
        yatay_sutun(BF.groupby("neden").kg.sum(), "b_fire", "kg")
    with panel("Boya hattı duruş nedenleri (dakika)", ARALIK):
        yatay_sutun(BD.groupby("neden").dk.sum(), "b_durus", "dk")
    kiyas_paneli("boya")


def diger(sayfa, bolumler, not_):
    banner(not_)
    tum = R.diger[R.diger.bolum.isin(bolumler)]
    suzgec(tum.groupby("gun").miktar.sum())
    ku = []
    for bl in bolumler:
        g = X[X.bolum == bl].groupby("gun").miktar.sum()
        birim = X[X.bolum == bl].birim.iloc[0]
        ku.append((bl, tr(g.sum()), birim, ARALIK, g, None))
        if (g > 0).any():
            ku.append((f"{bl}, en iyi gün", tr(g.max()), birim, gun_adi(g.idxmax()), g, None))
    kutular(ku)
    gost = st.columns(len(bolum_bulgulari(sayfa)[:3]) or 1)
    for kol, b in zip(gost, bolum_bulgulari(sayfa)[:3]):
        with kol:
            gosterge_paneli(b, b["ad"])
    for bl in bolumler:
        g = X[X.bolum == bl]
        birim = g.birim.iloc[0]
        a, b = st.columns([1.4, 1])
        with a, panel(f"{bl}: günlük toplam ({birim})", ARALIK):
            gunluk_sutun({"Toplam": g.groupby("gun").miktar.sum()}, gunler, f"x_gun_{bl}", birim, yukseklik=270)
        with b, panel(f"{bl}: kalemler ({birim})", ARALIK):
            yatay_sutun(g.groupby("kalem").miktar.sum(), f"x_kalem_{bl}", birim)
    kiyas_paneli(sayfa)


def toplamlar():
    banner("Excel'deki ay ve yılbaşından beri toplamları")
    with panel("Excel'in ÜRETİM RAPORU sayfası", AY_ADI):
        oz = R.ozet.copy()
        oz["bolum"] = [f"{x} · {y}" if y else x for x, y in zip(oz.bolum, oz.urun)]
        tabloyu_yaz(oz.drop(columns="urun").rename(columns={"bolum": "Bölüm", "gosterge": "Gösterge",
                                                          "ay": "Ay", "yil": "Yılbaşından beri"}), 1)


SORUMLU_IKON = {k: ik for g in MENU.values() for k, _, ik in g}
ONERI = {  # bölümün en kötü bulgusu üretimle ilgiliyse ilk, değilse ikinci metin
    "kompozit": ("Hat bazında üretim kaybını sipariş ve duruşla birlikte incele", "Hat hızlarını ürün bazında karşılaştır"),
    "fire": ("Fire nedenlerini hat ve vardiya bazında incele", "Artan fire kaynağının kök nedenini hat ve vardiya bazında incele"),
    "durus": ("Artan duruş nedenini gün gün incele", "Artan duruş nedeninin hangi hat ve günlerde toplandığına bak"),
    "boya": ("Yükleme planını ve sipariş akışını gözden geçir", "Hat hızındaki düşüşü renk değişimleriyle birlikte incele"),
    "toz": ("Üretim düşüşünün nedenini (sipariş, kapasite) netleştir", "Fire kayıtlarını incele"),
    "kor": ("Üretim düşüşünü Hat 4'ün ihtiyacı ve stokla karşılaştır", "Duruş kayıtlarını incele"),
    "dilme": ("Dilme düşüşünün nedenini (sipariş, bobin girişi) netleştir", "İş dağılımını incele"),
    "profil": ("Üretim düşüşünün nedenini (sipariş, kapasite) netleştir", "Araiş hurdasını vardiya bazında izle")}


def en_kotu_bulgu(bolum):
    sira = [b for d in DURUM_RENK for b in sorted(bolum_bulgulari(bolum), key=lambda q: -abs(q["degisim"])) if b["durum"] == d]
    return sira[0] if sira else None


def degisim_yazi(b):
    return f'{b["ad"]} %{tr(abs(b["degisim"]))} {"arttı" if b["degisim"] > 0 else "azaldı"}'


def ofis_sayfasi():
    banner("Her bölümün durumu tek bakışta; bir görevliye dokununca bölümünün raporu açılır")
    durum = {k: en_kotu_durum(bolum_bulgulari(k)) for k in ofis.ODALAR}
    s = {d: sum(v == d for v in durum.values()) for d in DURUM_RENK}
    st.html('<div class="sonuc">' + " &nbsp; ".join(f'<span class="rozet"><i style="background:{DURUM_RENK[d]}"></i>{d} {n}</span>'
                                                   for d, n in s.items()) + ' &nbsp; bölüm</div>')
    konumlar = "".join(f".st-key-kisi_{k} {{left:{100 * x / ofis.EN:.2f}%; top:{100 * y / ofis.BOY:.2f}%;}}"
                       for k in ofis.ODALAR for x, y in [ofis.konum(k)])
    st.html(f"<style>{konumlar}</style>")
    with st.container(key="ofis_dis"), st.container(key="ofis_ic"):
        st.html(svg_resim(ofis.ciz(durum, gorsel("at.png")), "ofis", "Sanal ofis çizimi"))
        for k in ofis.ODALAR:
            st.button(f"{ADLAR[k]}: raporu aç", key=f"kisi_{k}", on_click=git, args=(k,))
    st.markdown("#### Sorumlu kartları")
    sec = st.radio("Durum", ["Tümü", *DURUM_RENK], horizontal=True, label_visibility="collapsed", key="ofis_durum")
    sol_, sag_ = st.columns([2.8, 1])
    with sag_, panel("Durum dağılımı"):
        if sum(s.values()):
            st.html(halka(s, "bölüm"))
    gor = [k for k in ofis.ODALAR if sec in ("Tümü", durum[k])]
    if not gor:
        sol_.info("Bu durumda bölüm yok.")
    for i in range(0, len(gor), 3):
        for kol, k in zip(sol_.columns(3), gor[i:i + 3]):
            bl, kotu = bolum_bulgulari(k), en_kotu_bulgu(k)
            normal, d = sum(b["durum"] == "Normal" for b in bl), durum[k]
            r_ = DURUM_RENK.get(d, "#8b97a8")
            ana_b = bl[0] if bl else None
            if not kotu:
                oneri = "Kıyas için önceki ay verisi yok."
            elif d == "Normal":
                oneri = "<b>Öneri:</b> Mevcut gidişi izle"
            else:
                oneri = (f'<b>Öne çıkan:</b> {escape(degisim_yazi(kotu))}<br><b>Öneri:</b> '
                         f'{ONERI[k]["üretim" not in kotu["ad"].lower() and kotu["ad"] != "Dilme"]}')
            with kol:
                tiklanir(f"s_{k}", f'<div class="sk"><div class="sat"><div class="yuv" style="border-color:{r_}">'
                         f'{simge(SORUMLU_IKON[k])}</div>{rozet(d)}</div><h4>{ofis.ODALAR[k][3]}</h4>{AY_ADI}'
                         f'<div class="ik"><div><small>{escape(ana_b["ad"]) if ana_b else "–"}</small><b>'
                         f'{degerli(ana_b) if ana_b else "–"}</b></div><div style="flex:.55"><small>Bulgu</small><b>{len(bl)}</b></div></div>'
                         f'<div class="cub"><i style="width:{100 * normal / max(len(bl), 1):.0f}%;background:{r_}"></i></div>'
                         f'{normal}/{len(bl)} bulgu normal<p>{oneri}</p></div>', k, f"{ADLAR[k]}: raporu aç ")
    st.caption("Öneriler, en belirgin bulguya göre seçilen hazır metinlerdir. " + (KURAL if BULGU else ""))


def sunum_verisi():
    def ilkler(s_, n=8):
        s_ = s_[s_ > 0].sort_values(ascending=False).head(n)
        return list(s_.index) or ["Kayıt yok"], [("Değer", list(s_.values) or [0])]
    kart = []
    for bolum, ad, baslik in (("kompozit", "Sağlam üretim", "Kompozit üretim"), ("fire", "Kompozit fire oranı", "Kompozit fire oranı"),
                              ("durus", "Nedeni yazılı duruş", "Kompozit duruş"), ("boya", "Üretim", "Boya hattı üretimi")):
        b = bulgu(bolum, ad)
        if b:
            kart.append((baslik, degerli(b), f"{ONCE[:-1]}: {degerli(b, 'onceki')}", b["durum"]))
    if not kart:
        kart = [("Kompozit üretim", f"{tr(uretim)} m²", "", ""), ("Kompozit fire oranı", yz(oran, 2), "", ""),
                ("Kompozit duruş", f"{tr(nedenli.dk.sum())} dk", "", ""), ("Boya hattı üretimi", f"{tr(B.kg.sum())} kg", "", "")]

    def satirlar(bl):
        return [(b["ad"], degerli(b), degerli(b, "onceki"), f'{"+" if b["degisim"] > 0 else "−"}%{tr(abs(b["degisim"]), 1)}',
                 b["durum"]) for b in bl]
    dikkat = [b for d in ("Alarm", "Dikkat") for b in sorted(BULGU, key=lambda q: -abs(q["degisim"])) if b["durum"] == d]
    grup, dn = F.groupby("grup").m2.sum(), nedenli.groupby("neden").dk.sum()
    tablolar_ = [("Alarm ve dikkat listesi", [(f"{ADLAR[b['bolum']]}: {x[0]}", *x[1:]) for b, x in zip(dikkat, satirlar(dikkat))]),
                 ("Diğer hatlar", [(f"{ADLAR[k]}: {x[0]}", *x[1:]) for k in ("toz", "kor", "dilme", "profil")
                                   for x in satirlar(bolum_bulgulari(k))])]
    return dict(
        ay=AY_ADI, once=ONCE, kural=KURAL, kartlar=kart, maddeler=[m.replace("**", "") for m in one_cikanlar()] if uretim else [],
        gunler=[str(g.day) for g in gunler], hat_renk=[HAT_RENK[h] for h in sirali],
        gunluk=[(h, H[H.hat == h].set_index("gun").uretim.reindex(gunler).fillna(0)) for h in sirali],
        hat_basliklar=["Hat", "Sağlam üretim (m²)", "Fire (m²)", "Fire %", "Çalışma (saat)", "Saatlik (m²)"],
        hat_satirlar=[(x["Hat"], tr(x["Sağlam üretim (m²)"]), tr(x["Fire (m²)"]), yz(x["Fire %"]), tr(x["Çalışma (saat)"]),
                       "–" if pd.isna(x["Saatlik üretim (m²)"]) else tr(x["Saatlik üretim (m²)"])) for _, x in hat_ozet.iterrows()],
        urun=ilkler(U.groupby("urun").m2.sum(), 12), fire_grup=ilkler(grup), fire_neden=ilkler(F.groupby("neden").m2.sum()),
        fire_not=f"Fire oranı {yz(oran, 2)}. En büyük kaynak: {grup.idxmax()} ({yz(100 * grup.max() / grup.sum(), 0)})." if len(grup) else "",
        durus=ilkler(dn), durus_not=f"Toplam {tr(dn.sum() / 60)} saat. İlk sıra: {dn.idxmax()} ({yz(100 * dn.max() / dn.sum(), 0)})."
        if dn.sum() else "Nedeni yazılı duruş yok.",
        boya=[("Üretim (kg)", B.set_index("gun").kg)],
        boya_not=f"Toplam {tr(B.kg.sum())} kg, fire oranı {yz(yuzde(B.fire.sum(), B.kg.sum()), 2)}, duruş {tr(B.durus_dk.sum() / 60)} saat.",
        tablolar=[t for t in tablolar_ if t[1]])


def sunum_sayfasi():
    banner("Üst yönetim için, tarayıcıda açılan tek dosyalık HTML sunum")
    st.markdown(f"**{AY_ADI}** sunumu ayın tamamını kapsar: özet, üretim, ürünler, fire, duruş, boya hattı, diğer hatlar "
                "ve alarm listesi. Başka bir ay için sağ üstteki ay kutusunu kullanın.")
    if st.button("Sunumu hazırla", type="primary", icon=":material/slideshow:"):
        import sunum  # yalnızca gerektiğinde yüklenir
        with st.spinner("Sunum hazırlanıyor…"):
            st.session_state["sunum"] = (ay, sunum.hazirla(sunum_verisi()))
    hazir = st.session_state.get("sunum")
    if hazir and hazir[0] == ay:
        st.success("Sunum hazır.")
        st.download_button("Sunumu indir (HTML)", hazir[1], f"ALBOND-uretim-raporu-{ay:%Y-%m}.html", icon=":material/download:",
                           mime="text/html")
        st.caption("İnen dosyaya çift tıklayınca tarayıcıda açılır; ok tuşlarıyla ilerler, içindeki düğmeyle PDF olarak "
                   "kaydedilir. Dosya şifresizdir; yalnızca yetkili kişilerle paylaşın.")


with sol:
    if SAYFA == "ana":
        s = sayac(BULGU)
        st.markdown(f"**{s['Alarm']} alarm, {s['Dikkat']} dikkat.** Kutucuğa tıklayınca bölümün raporu açılır."
                    if BULGU else "Kutucuğa tıklayınca bölümün raporu açılır.")
    else:
        with st.container(horizontal=True, key="yolcu", vertical_alignment="center"):
            st.button("Ana Sayfa", key="don", icon=":material/arrow_back:", type="tertiary", on_click=git, args=("ana",))
            st.html(f'<div class="yol">› {GRUPLAR[SAYFA].replace("İ", "i").replace("I", "ı").title()} › <b>{ADLAR[SAYFA]}</b></div>')

# Yalnızca açık sayfa çizilir; ötekiler ekranı yavaşlatmaz.
if SAYFA == "ana": ana()
elif SAYFA == "ofis": ofis_sayfasi()
elif SAYFA == "sunum": sunum_sayfasi()
elif SAYFA == "bulgular": bulgular_sayfasi()
elif SAYFA == "kompozit": kompozit()
elif SAYFA == "fire": fire_sayfasi()
elif SAYFA == "durus": durus_sayfasi()
elif SAYFA == "boya": boya()
elif SAYFA == "toz": diger("toz", ["Toz boya", "Boya mix"], "Toz boya ve boya mix üretimi; toz boya toplamına hurda dahildir")
elif SAYFA == "kor": diger("kor", ["Kor hattı"], "A2 kor üretimi, ölçülere göre")
elif SAYFA == "dilme": diger("dilme", ["Dilme ve boy kesme"], "Dilme, aktarma ve boy kesme miktarları")
elif SAYFA == "profil": diger("profil", ['6" profil', '8" profil'], '6" ve 8" profil üretimi; toplamlara araiş hurdası dahildir')
else: toplamlar()
st.html(f'<div class="dip"><span><b>ALBOND</b> · Üretim Yönetim Raporu</span><span>Kaynak: ÜRETİM-FİRE TESLİM TABLOSU · '
        f'{AY_ADI}</span></div>')
