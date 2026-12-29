"""Yönetim üretim raporu - Streamlit ekranı."""
import hmac
import io
import time
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from cryptography.fernet import Fernet, InvalidToken

import veri_oku as vo

KOK = Path(__file__).parent
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
         "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
MAVI, TURUNCU = "#257de0", "#f47230"
# Renk hatta bağlıdır, filtreyle değişmez. Sıra, yan yana renkler ayırt edilsin diye 1-2-4-3.
HAT_RENK = {"Hat 1": MAVI, "Hat 2": TURUNCU, "Hat 4": "#00b894", "Hat 3": "#f2a600"}
MUREKKEP, IKINCIL, IZGARA, EKSEN = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

st.set_page_config(page_title="Üretim Yönetim Raporu", page_icon="🏭", layout="wide")


# ---------- Giriş ----------
@st.cache_resource
def deneme_kaydi():
    return []


def giris():
    if st.session_state.get("girdi"):
        return
    try:
        sifre = str(st.secrets["sifre"])
    except (KeyError, FileNotFoundError):
        sifre = ""
    _, orta, _ = st.columns([1, 1.2, 1])
    with orta:
        st.title("Üretim Yönetim Raporu")
        if len(sifre) < 10:
            st.error("Rapor şifresi tanımlı değil ya da 10 karakterden kısa. "
                     "Streamlit ayarlarında `sifre` değerini girin.")
            st.stop()
        with st.form("giris"):
            yazilan = st.text_input("Şifre", type="password")
            basildi = st.form_submit_button("Giriş yap", type="primary", width="stretch")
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


def gunluk_sutun(seriler, gunler, anahtar, birim, renkler=None):
    """seriler: {ad: gün indeksli Series}. Birden çoksa yığılır."""
    fig = go.Figure()
    for i, (ad, s) in enumerate(seriler.items()):
        s = s.reindex(gunler).fillna(0)
        fig.add_bar(x=gunler, y=s, name=ad, customdata=[gun_adi(g) for g in gunler],
                    marker=dict(color=(renkler or {}).get(ad, [MAVI, TURUNCU, "#00b894", "#f2a600"][i % 4]),
                                line=dict(color="white", width=1 if len(seriler) > 1 else 0)),
                    hovertemplate=f"%{{customdata}}<br>{ad}: %{{y:,.0f}} {birim}<extra></extra>")
    fig.update_layout(barmode="stack")
    gun_ekseni(fig, gunler)
    ciz(fig, anahtar, lejant=len(seriler) > 1, birim_y=birim)


def yatay_sutun(s, anahtar, birim, ondalik=0, renk=MAVI, toplam=None):
    """Büyükten küçüğe sıralı, değer etiketli yatay sütun."""
    toplam = toplam or s.sum()  # yüzdelerin paydası
    s = s[s > 0].sort_values()
    if s.empty:
        st.info("Seçilen aralıkta kayıt yok.")
        return
    fig = go.Figure(go.Bar(
        x=s.values, y=list(s.index), orientation="h", marker_color=renk,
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


# ---------- Sayfa ----------
giris()

# Dar pencerede gösterge kutuları kesilmek yerine alt satıra geçsin
st.html("""<style>
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [data-testid="stMetric"]) {flex-wrap: wrap;}
[data-testid="stColumn"]:has([data-testid="stMetric"]) {min-width: 235px;}
[data-testid="stMetricLabel"] *, [data-testid="stMetricDelta"] * {white-space: normal; overflow: visible;}
</style>""")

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

aylar = sorted(raporlar, reverse=True)
ust, sag = st.columns([4, 1], vertical_alignment="bottom")
with sag:
    ay = st.selectbox("Ay", aylar, format_func=lambda a: f"{AYLAR[a.month - 1]} {a.year}")
R = raporlar[ay]
ust.title("Üretim Yönetim Raporu")
ust.caption(f"{AYLAR[ay.month - 1]} {ay.year} · Kaynak: aylık üretim-fire teslim tablosu")

tum_gunler = sorted(R.hat.gun.unique())
calisan = [h for h in vo.HATLAR if R.hat[R.hat.hat == h].uretim.sum() > 0]
f1, f2 = st.columns([1.4, 1])
with f1:
    ilk, son = st.select_slider("Gün aralığı", [g.day for g in tum_gunler],
                                value=(1, tum_gunler[-1].day), key=f"gun_{ay}")
with f2:
    secili = st.multiselect("Kompozit hatlar", vo.HATLAR, default=calisan, key=f"hat_{ay}",
                            placeholder="Hat seçin")
if not secili:
    st.info("En az bir hat seçin.")
    st.stop()
gunler = [g for g in tum_gunler if ilk <= g.day <= son]
tam = len(gunler) == len(tum_gunler) and set(calisan) <= set(secili)


def suz(df):
    df = df[df.gun.isin(gunler)]
    return df[df.hat.isin(secili)] if "hat" in df else df


H, U, F, D = suz(R.hat), suz(R.urun), suz(R.fire), suz(R.durus)
B, BF, BD, X = suz(R.boya), suz(R.boya_fire), suz(R.boya_durus), suz(R.diger)
sirali = [h for h in HAT_RENK if h in secili and H[H.hat == h].uretim.sum() > 0]
uretim, fire, saat = H.uretim.sum(), H.fire.sum(), H.calisma_dk.sum() / 60
oran = yuzde(fire, uretim)
nedenli = D[D.neden != vo.SAYIM]

hat_ozet = pd.DataFrame([{
    "Hat": h, "Sağlam üretim (m²)": g.uretim.sum(), "Fire (m²)": g.fire.sum(),
    "Fire %": yuzde(g.fire.sum(), g.uretim.sum()), "Çalışma (saat)": g.calisma_dk.sum() / 60,
    "Saatlik üretim (m²)": (g.uretim.sum() + g.fire.sum()) / (g.calisma_dk.sum() / 60)
    if g.calisma_dk.sum() else None,
    "Üretim yapılan gün": int((g.uretim > 0).sum()),
} for h, g in H.groupby("hat")])

s1, s2, s3, s4, s5 = st.tabs(["Genel bakış", "Kompozit hatlar", "Fire ve duruş",
                              "Boya hattı", "Diğer hatlar"], key="sekme", on_change="rerun")
# Yalnızca açık sekme çizilir; gizli sekmelerin grafikleri her filtrede yenilenip ekranı yavaşlatmasın.

if s1.open:
    with s1:
        k = st.columns(4)
        k[0].metric("Kompozit sağlam üretim", f"{tr(uretim)} m²", border=True)
        yil = vo.yil_degeri(R, "FİRE (%)")
        fark = oran - yil if tam and yil and oran is not None else None
        k[1].metric("Kompozit fire oranı", yz(oran, 2),
                    delta=None if fark is None else f"{tr(fark, 2)} puan · yıl {yz(yil, 2)}",
                    delta_color="inverse", border=True)
        k[2].metric("Boya hattı üretimi", f"{tr(B.kg.sum())} kg", border=True)
        k[3].metric("Nedeni yazılı kompozit duruş", f"{tr(nedenli.dk.sum() / 60)} saat", border=True)

        if uretim:
            st.subheader("Öne çıkanlar")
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
            st.markdown("\n".join(f"- {m}" for m in maddeler))

        st.subheader("Günlük kompozit üretimi (m²)")
        gunluk_sutun({h: H[H.hat == h].set_index("gun").uretim for h in sirali}, gunler, "g_uretim", "m²", HAT_RENK)
        st.subheader("Hat karşılaştırması")
        tabloyu_yaz(hat_ozet)

if s2.open:
    with s2:
        a, b = st.columns(2)
        with a:
            st.subheader("Ürün dağılımı (m²)")
            yatay_sutun(U.groupby("urun").m2.sum(), "k_urun", "m²")
        with b:
            st.subheader("Hatlara göre üretim (m²)")
            yatay_sutun(H.groupby("hat").uretim.sum(), "k_hat", "m²")
        if len(U):
            t = U.pivot_table(index="urun", columns="hat", values="m2", aggfunc="sum", fill_value=0)
            t["Toplam"] = t.sum(axis=1)
            tablo(t.sort_values("Toplam", ascending=False).reset_index().rename(columns={"urun": "Ürün"}),
                  etiket="Ürün ve hat tablosunu göster")
        st.subheader("Günlük fire oranı (%)")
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

if s3.open:
    with s3:
        a, b = st.columns([1.5, 1])
        with a:
            st.subheader("Fire kaynakları (m²)")
            yatay_sutun(F.groupby("grup").m2.sum(), "f_grup", "m²")
        with b:
            st.subheader("Vardiyaya göre fire (m²)")
            yatay_sutun(F.groupby("vardiya").m2.sum(), "f_vardiya", "m²")
            st.caption("Vardiya bazında üretim Excel'de yok; bu yüzden vardiya fire oranı hesaplanamaz.")
        st.subheader("En çok fire yaratan 10 neden (m²)")
        ned = F.groupby(["grup", "neden"], as_index=False).m2.sum().sort_values("m2", ascending=False)
        ilk10 = ned.head(10)
        if len(ilk10):
            toplam_f = ned.m2.sum()
            yatay_sutun(ilk10.groupby("neden").m2.sum(), "f_neden", "m²", toplam=toplam_f)
            st.caption(f"Bu 10 neden toplam firenin {yz(100 * ilk10.m2.sum() / toplam_f, 0)} kadarını oluşturur.")
            tablo(ned.rename(columns={"grup": "Kaynak", "neden": "Neden", "m2": "Fire (m²)"}),
                  etiket="Tüm nedenleri göster")
        st.divider()
        st.subheader("Kompozit hat duruşları")
        acik = D.merge(H[["gun", "hat", "kapali"]], on=["gun", "hat"])
        kapali_gun = H.groupby("hat").kapali.sum()
        sayim_acik = acik[(acik.neden == vo.SAYIM) & ~acik.kapali].dk.sum()
        k = st.columns(3)
        k[0].metric("Nedeni yazılı duruş", f"{tr(nedenli.dk.sum() / 60)} saat", border=True)
        k[1].metric("Sayım farkı (çalışılan günlerde)", f"{tr(sayim_acik / 60)} saat", border=True)
        k[2].metric("Üretim yapılmayan gün", " · ".join(f"{h}: {n}" for h, n in kapali_gun.items())
                    if len(kapali_gun) == 1 else f"{int(kapali_gun.sum())} hat-gün", border=True)
        st.caption("“Sayım farkı” bir duruş nedeni belirtmediği için aşağıdaki grafiğe katılmaz. "
                   "Üretim yapılmayan gün, 24 saatin tamamı duruş yazılan gündür: "
                   + ", ".join(f"{h}: {int(n)}" for h, n in kapali_gun.items()) + ".")
        yatay_sutun(nedenli.groupby("neden").dk.sum(), "d_neden", "dk")
        st.caption("Birim: dakika")
        dt_ = D.pivot_table(index="neden", columns="hat", values="dk", aggfunc="sum").reset_index()
        tablo(dt_.rename(columns={"neden": "Duruş nedeni (dakika)"}), etiket="Hat bazında duruş tablosunu göster")

if s4.open:
    with s4:
        bo = yuzde(B.fire.sum(), B.kg.sum())
        k = st.columns(4)
        k[0].metric("Üretim", f"{tr(B.kg.sum())} kg", border=True)
        k[1].metric("Metraj", f"{tr(B.metraj.sum())} m", border=True)
        k[2].metric("Fire oranı", yz(bo, 2), border=True)
        k[3].metric("Ortalama hat hızı", f"{tr(B.metraj.sum() / B.calisma_dk.sum(), 1)} m/dk"
                    if B.calisma_dk.sum() else "–", border=True)
        st.subheader("Günlük boya üretimi (kg)")
        gunluk_sutun({"Üretim": B.set_index("gun").kg}, gunler, "b_gun", "kg")
        st.subheader("Fire nedenleri (kg)")
        yatay_sutun(BF.groupby("neden").kg.sum(), "b_fire", "kg")
        st.subheader("Duruş nedenleri (dakika)")
        yatay_sutun(BD.groupby("neden").dk.sum(), "b_durus", "dk")
        t = B[B.kg > 0].copy()
        t["oran"] = 100 * t.fire / (t.fire + t.kg)
        t["gun"] = t.gun.map(gun_adi)
        tablo(t.rename(columns={"gun": "Gün", "kg": "Üretim (kg)", "metraj": "Metraj (m)", "fire": "Fire (kg)",
                                "calisma_dk": "Çalışma (dk)", "durus_dk": "Duruş (dk)", "oran": "Fire %"}),
              etiket="Günlük tabloyu göster")

if s5.open:
    with s5:
        bolumler = list(X.bolum.unique())
        k = st.columns(3)
        for i, bl in enumerate(bolumler):
            g = X[X.bolum == bl]
            k[i % 3].metric(bl, f"{tr(g.miktar.sum())} {g.birim.iloc[0]}", border=True)
        st.caption("Profil toplamlarına araiş hurdası, toz boya toplamına hurda dahildir.")
        sec = st.segmented_control("Bölüm", bolumler, default=bolumler[0], key="bolum") or bolumler[0]
        g = X[X.bolum == sec]
        birim = g.birim.iloc[0]
        st.subheader(f"{sec}: günlük toplam ({birim})")
        gunluk_sutun({"Toplam": g.groupby("gun").miktar.sum()}, gunler, "x_gun", birim)
        st.subheader(f"Kalemler ({birim})")
        yatay_sutun(g.groupby("kalem").miktar.sum(), "x_kalem", birim)
        st.subheader("Ay ve yıl toplamları")
        oz = R.ozet.copy()
        oz["bolum"] = [f"{x} · {y}" if y else x for x, y in zip(oz.bolum, oz.urun)]
        tablo(oz.drop(columns="urun").rename(columns={"bolum": "Bölüm", "gosterge": "Gösterge",
                                                    "ay": "Ay", "yil": "Yılbaşından beri"}),
              ondalik=1, etiket="ÜRETİM RAPORU sayfasını göster (gün filtresinden etkilenmez)")
