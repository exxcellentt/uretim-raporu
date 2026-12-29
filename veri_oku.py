"""Aylık ÜRETİM-FİRE TESLİM TABLOSU Excel'ini rapor ekranı için okur.

Satırlar sabit numarayla değil etiketle bulunur; günler sütun sırasından alınır
(B = ayın 1'i). Böylece başlığı yanlış aydan kalmış sayfalar da doğru okunur.
"""
import calendar
import datetime as dt
import re
from dataclasses import dataclass

import openpyxl
import pandas as pd

HATLAR = ["Hat 1", "Hat 2", "Hat 3", "Hat 4"]
VARDIYALAR = {"08/16": "08–16", "16/24": "16–24", "24/08": "24–08"}
GUN_DK = 1440
SAYIM = "Sayım farkı"

G_BOBIN = "Bobin değişimi, başlama, test"
G_CORE = "Core kaynaklı"
G_ALU = "Alüminyum kaynaklı"
G_BOYA = "Boya kaynaklı"
G_OPR = "Operatör kaynaklı"
G_ELK = "Elektrik ve makina"

# Gruplama, Excel'deki ÜRETİM RAPORU sayfasının ay toplamlarıyla aynıdır.
FIRE_GRUBU = {
    "ÜST BOBİN DEĞİŞİMİ": G_BOBIN, "ALT BOBİN DEĞİŞİMİ": G_BOBIN,
    "TEST NUMUNESİ": G_BOBIN, "NUMUNE PALETİ": G_BOBIN,
    "BAŞLAMA FİRESİ (OPERATÖR)": G_BOBIN, "BİTİŞ FİRESİ (OPERATÖR)": G_BOBIN,
    "KENARI KAYIK (OPERATÖR)": G_OPR, "KENARI DALGALI (OPERATÖR)": G_OPR,
    "YAPIŞMA PROBLEMİ (OPERATÖR)": G_OPR, "FALÇATA DALMASI (İŞCİ)": G_OPR,
    "HAMMADDE GECİKMESİ (İŞCİ)": G_OPR, "DİĞER OPERATÖR KAYNAKLI": G_OPR,
    "ELEKTRİK DALGALANMASI": G_ELK, "ELEKTRİK KESİNTİSİ": G_ELK, "MAKİNA ARIZASI": G_ELK,
    "PLASTİK CORE KAYNAKLI": G_CORE, "MİKSERE HAMMADDE YAPIŞMASI": G_CORE,
    "POLISHING ROLE HAM.YAPIŞMASI": G_CORE, "KENARDA EĞİLME": G_CORE,
    "YAPIŞMA PROBLEMİ (HAMMADDE)": G_CORE,
    "YÜZEYDE LEKELER ,İZLER VE ÇİZGİLER": G_BOYA, "BOYA HATASI": G_BOYA,
    "BOBİNDE VURUK ÇİZİK": G_ALU, "KENAR DALGASI -DALGALI": G_ALU, "KENARI KAYIK": G_ALU,
    "BOBİNİN POT YAPMASI": G_ALU, "YÜZEYDE KIRIŞMA": G_ALU, "ÇÖKÜNTÜ": G_ALU,
    "YÜZEYDE SIRT": G_ALU, "YILAN DESENİ": G_ALU,
}


@dataclass
class Rapor:
    ay: dt.date
    hat: pd.DataFrame        # gun, hat, uretim, fire, durus_dk, calisma_dk, kapali
    urun: pd.DataFrame       # gun, hat, urun, m2
    fire: pd.DataFrame       # gun, hat, vardiya, neden, grup, m2
    durus: pd.DataFrame      # gun, hat, neden, dk
    boya: pd.DataFrame       # gun, kg, metraj, fire, calisma_dk, durus_dk
    boya_fire: pd.DataFrame  # gun, neden, kg
    boya_durus: pd.DataFrame # gun, neden, dk
    diger: pd.DataFrame      # gun, bolum, kalem, miktar, birim
    ozet: pd.DataFrame       # bolum, urun, gosterge, ay, yil


class Hucre:
    __slots__ = ("value",)

    def __init__(self, value):
        self.value = value


class Sayfa:
    """Sayfanın değerlerini bir kez okuyup hücre erişimi sağlar."""

    def __init__(self, ws):
        self.title = ws.title
        self.satirlar = list(ws.iter_rows(values_only=True))
        self.max_row = len(self.satirlar)

    def cell(self, r, c):
        satir = self.satirlar[r - 1] if r <= self.max_row else ()
        return Hucre(satir[c - 1] if c <= len(satir) else None)


def temiz(v) -> str:
    return re.sub(r"\s+", " ", str(v)).strip() if v is not None else ""


def sayi(v) -> float:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0


def okunur(s: str) -> str:
    """'BOYA HATASI' -> 'Boya hatası' (Türkçe I/İ kuralıyla)."""
    s = temiz(s).replace("(DK)", "").replace("(İŞCİ)", "(İŞÇİ)").strip()
    s = s.replace("I", "ı").replace("İ", "i").lower()
    s = s[:1].replace("i", "İ").replace("ı", "I").upper() + s[1:]
    for a, b in (("Pe/core", "PE/Core"), ("rto", "RTO"), ("polıshıng", "polishing"),
                 ("Polıshıng", "Polishing"), (" ,", ", "), ("  ", " ")):
        s = s.replace(a, b)
    return s


def oku(dosya) -> Rapor:
    # Salt okunur kip, hücre biçimlerini ve binlerce birleşik hücreyi işlemediği için çok daha hızlıdır.
    wb = openpyxl.load_workbook(dosya, data_only=True, read_only=True)
    sayfalar = {re.sub(r"\s+", "", n): wb[n] for n in wb.sheetnames}

    def sayfa(ad):
        ws = sayfalar.get(re.sub(r"\s+", "", ad))
        if ws is None:
            raise ValueError(f"Excel'de '{ad}' sayfası bulunamadı.")
        return Sayfa(ws)

    uv = sayfa("ÜRETİM-VERİMLİLİK")
    ilk = uv.cell(1, 2).value
    if not isinstance(ilk, dt.datetime):
        raise ValueError("ÜRETİM-VERİMLİLİK sayfasında B1 hücresi tarih değil.")
    ay = dt.date(ilk.year, ilk.month, 1)
    gunler = [ay.replace(day=g) for g in range(1, calendar.monthrange(ay.year, ay.month)[1] + 1)]

    def satir(ws, r):
        return [(g, sayi(ws.cell(r, i + 2).value)) for i, g in enumerate(gunler)]

    def bul(ws, etiket, bas=1):
        for r in range(bas, ws.max_row + 1):
            if temiz(ws.cell(r, 1).value) == etiket:
                return r
        raise ValueError(f"'{ws.title}' sayfasında '{etiket}' satırı bulunamadı.")

    # Ürün dağılımı: "HAT-n ÜRETİM" başlığını izleyen ALBOND satırları
    urun, hat = [], None
    for r in range(1, uv.max_row + 1):
        ad = temiz(uv.cell(r, 1).value)
        if m := re.fullmatch(r"HAT-(\d) ÜRETİM", ad):
            hat = f"Hat {m[1]}"
        elif ad.startswith("ALBOND") and hat:
            urun += [(g, hat, ad.replace("ALBOND", "Albond ").replace("  ", " "), v)
                     for g, v in satir(uv, r) if v]

    # Duruş blokları: tarih başlıklı bloklar; ay dışı gün ve ay toplamı bloğu alınmaz
    dz, durus = sayfa("DURUŞ ZAMANLARI"), []
    for r in range(1, dz.max_row + 1):
        t = dz.cell(r, 2).value
        if not isinstance(t, dt.datetime) or t.date() not in gunler:
            continue
        for h, c in zip(HATLAR, (9, 11, 13, 15)):
            for k in range(r + 2, r + 9):
                neden = temiz(dz.cell(k, c).value)
                if neden and neden != "TOPLAM":
                    durus.append((t.date(), h, okunur(neden), sayi(dz.cell(k, c + 1).value)))
    durus = pd.DataFrame(durus, columns=["gun", "hat", "neden", "dk"])
    eksik = len(gunler) - durus["gun"].nunique()
    if eksik:
        raise ValueError(f"DURUŞ ZAMANLARI sayfasında {eksik} günün bloğu eksik.")

    # Hat bazında üretim, fire ve fire nedenleri
    hatlar, fire = [], []
    for n, h in enumerate(HATLAR, 1):
        ws = sayfa(f"HAT -{n} FİRE")
        ur, fi = dict(satir(ws, 2)), dict(satir(ws, 3))
        for g in gunler:
            d = durus[(durus.gun == g) & (durus.hat == h)]
            toplam = d.dk.sum()
            kapali = ur[g] == 0 and toplam >= GUN_DK
            hatlar.append((g, h, ur[g], fi[g], toplam, max(GUN_DK - toplam, 0), kapali))
        vardiya = None
        for r in range(4, ws.max_row + 1):
            ad = temiz(ws.cell(r, 1).value)
            ad = "PLASTİK CORE KAYNAKLI" if ad == "CORE KAYNAKLI" else ad  # Hat 4 gece vardiyası
            if ad in VARDIYALAR:
                vardiya = VARDIYALAR[ad]
            elif ad == "GÜNLÜK TOPLAM":
                vardiya = None
            elif vardiya and ad:
                fire += [(g, h, vardiya, okunur(ad), FIRE_GRUBU.get(ad, "Diğer"), v)
                         for g, v in satir(ws, r) if v]

    # Boya hattı
    bh = sayfa("BOYA HATTI")
    kolon = {"kg": "GÜNLÜK ÜRETİM MİKTARI", "metraj": "TOPLAM METRAJ", "fire": "GÜNLÜK TOPLAM FİRE",
             "calisma_dk": "AKTİF ÇALIŞMA ZAMANI (DAKİKA)",
             "durus_dk": "BOYA HATTI DURUŞ ZAMANI (DAKİKA)"}
    boya = pd.DataFrame({"gun": gunler,
                         **{k: [v for _, v in satir(bh, bul(bh, e))] for k, e in kolon.items()}})

    def nedenler(bas, son):
        return [(g, okunur(bh.cell(r, 1).value), v) for r in range(bas, son)
                if temiz(bh.cell(r, 1).value) for g, v in satir(bh, r) if v]

    b_fire = nedenler(bul(bh, "FİRE") + 1, bul(bh, "ÇALIŞMA-DURUŞ ANALİZİ"))
    b_durus = [x for x in nedenler(bul(bh, "DURUŞ ZAMANLARI") + 1, bh.max_row + 1) if x[1] != SAYIM]

    # Diğer hatlar: başlık satırının altındaki etiketli satırlar, ilk etiketsiz satıra kadar
    diger = []
    for ad, bolum, birim in (("KOR ÜRETİM HATTI", "Kor hattı", "m²"),
                             ("DİLME-BOYKESME", "Dilme ve boy kesme", "kg"),
                             ("BOYA MİX", "Boya mix", "kg"),
                             ("6'' PROFİL HATTI", '6" profil', "kg"),
                             ("8'' PROFİL HATTI", '8" profil', "kg"),
                             ("TOZ BOYA HATTI", "Toz boya", "kg")):
        ws, r = sayfa(ad), 2
        while kalem := temiz(ws.cell(r, 1).value):
            kalem = re.sub(r"\s*\((kg|M2)\)", "", kalem)
            if bolum not in ("Kor hattı", "Boya mix"):
                kalem = okunur(kalem).replace("Araiş", "Araiş hurdası")
            diger += [(g, bolum, kalem, v, birim) for g, v in satir(ws, r)]
            r += 1

    # Ay ve yıl toplamları
    ru, ozet, bolum, alt = sayfa("ÜRETİM RAPORU"), [], "", ""
    for r in range(14, ru.max_row + 1):
        if b := temiz(ru.cell(r, 2).value):
            bolum, alt = b, ""
        alt = temiz(ru.cell(r, 3).value) or alt
        g, a, y = temiz(ru.cell(r, 4).value), ru.cell(r, 10).value, ru.cell(r, 14).value
        if g and isinstance(y, (int, float)):
            ozet.append((bolum, alt, g, sayi(a), float(y)))

    return Rapor(
        ay,
        pd.DataFrame(hatlar, columns=["gun", "hat", "uretim", "fire", "durus_dk", "calisma_dk", "kapali"]),
        pd.DataFrame(urun, columns=["gun", "hat", "urun", "m2"]),
        pd.DataFrame(fire, columns=["gun", "hat", "vardiya", "neden", "grup", "m2"]),
        durus, boya,
        pd.DataFrame(b_fire, columns=["gun", "neden", "kg"]),
        pd.DataFrame(b_durus, columns=["gun", "neden", "dk"]),
        pd.DataFrame(diger, columns=["gun", "bolum", "kalem", "miktar", "birim"]),
        pd.DataFrame(ozet, columns=["bolum", "urun", "gosterge", "ay", "yil"]),
    )


def yil_degeri(r: Rapor, gosterge: str, urun: str = "TOPLAM"):
    s = r.ozet[(r.ozet.gosterge == gosterge) & (r.ozet.urun == urun)]
    return None if s.empty else float(s.yil.iloc[0])
