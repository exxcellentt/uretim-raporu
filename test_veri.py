"""Ekranın okuduğu rakamları Excel'in kendi toplamlarıyla karşılaştırır: python test_veri.py"""
import sys
from pathlib import Path
import datetime as dt
import openpyxl
import veri_oku as vo

sys.stdout.reconfigure(encoding="utf-8")
hata = 0
for p in [p for k in ("veri", "gelen") for p in Path(__file__).parent.glob(f"{k}/*.xlsx") if p.name[0] != "~"]:
    r = vo.oku(p)
    def ay(gosterge, urun=None, bolum=None):
        s = r.ozet[r.ozet.gosterge == gosterge]
        if urun is not None: s = s[s.urun == urun]
        if bolum: s = s[s.bolum == bolum]
        return s.ay.iloc[0]
    grup = r.fire.groupby("grup").m2.sum()
    ned = r.durus[r.durus.neden != vo.SAYIM]
    kalem = r.diger.groupby(["bolum", "kalem"]).miktar.sum()
    x = r.diger.groupby("bolum").miktar.sum()
    ur = lambda *a: r.urun[r.urun.urun.str.contains("|".join(a))].m2.sum()
    # Duruş için ölçü, gün bloklarının kendi TOPLAM hücreleridir (ay toplamı formülü hatalı olabilir).
    dz = openpyxl.load_workbook(p, data_only=True)["DURUŞ ZAMANLARI"]
    bas = [q for q in range(1, dz.max_row) if isinstance(t := dz.cell(q, 2).value, dt.datetime)
           and (t.year, t.month) == (r.ay.year, r.ay.month)]
    gunluk = [sum(dz.cell(q + 9, c).value or 0 for q in bas) for c in (10, 12, 14, 16)]
    T = [("Kompozit üretim", r.hat.uretim.sum(), ay("UYGUN ÜRÜN (M²)", "TOPLAM")),
         ("Kompozit fire", r.hat.fire.sum(), ay("FİRE (M²)", "TOPLAM")),
         ("Ürün toplamı", r.urun.m2.sum(), ay("UYGUN ÜRÜN (M²)", "TOPLAM")),
         ("FR ürün", ur("-FR"), ay("FR ÜRETİM (UYGUN ÜRÜN)")),
         ("A2 ürün", ur("-A2"), ay("A2 ÜRETİM (UYGUN ÜRÜN)")),
         ("Fire nedenleri toplamı", r.fire.m2.sum(), r.hat.fire.sum()),
         ("Fire bobin/başlama", grup[vo.G_BOBIN], r.ozet[r.ozet.gosterge.str.startswith("BOBİN DEĞ")].ay.iloc[0]),
         ("Fire elektrik/makina", grup[vo.G_ELK], r.ozet[r.ozet.gosterge.str.startswith("ELEKTRİK KES.")].ay.iloc[0]),
         ("Fire alüminyum", grup[vo.G_ALU], ay("ALÜMİNYUM KAYNAKLI (M²)")),
         ("Fire core", grup[vo.G_CORE], ay("CORE KAYNAKLI (M²)")),
         ("Fire boya", grup[vo.G_BOYA], ay("BOYA KAYNAKLI (M²)")),
         ("Fire operatör", grup[vo.G_OPR], ay("OPERATÖR KAYNAKLI (M²)")),
         *[(f"Hat {n} duruş dk", r.durus[r.durus.hat == f"Hat {n}"].dk.sum(), g)
           for n, g in enumerate(gunluk, 1)],
         ("Boya kg", r.boya.kg.sum(), ay("TOPLAM ÜRETİM (KG)", bolum="BOYA HATTI")),
         ("Boya metraj", r.boya.metraj.sum(), ay("TOPLAM METRAJ (MT)", bolum="BOYA HATTI")),
         ("Boya fire", r.boya.fire.sum(), ay("BOYA HATTI TOPLAM FİRE (KG)")),
         ("Boya fire nedenleri", r.boya_fire.kg.sum(), r.boya.fire.sum()),
         ("Boya duruş", r.boya.durus_dk.sum(), ay("TOPLAM DURUŞ (DK)", bolum="BOYA HATTI")),
         ("Boya duruş nedenleri", r.boya_durus.dk.sum(), r.boya.durus_dk.sum()),
         ("Kor m²", x["Kor hattı"], ay("TOPLAM ÜRETİM (M2)")),
         ("Boya mix", x["Boya mix"], ay("TOPLAM (KG)", bolum="MİX")),
         ("Dilme+aktarma", x["Dilme ve boy kesme"], ay("TOPLAM DİLME ÜRETİM (KG)") + ay("TOPLAM AKTARMA/KONTROL(KG)")),
         ('6" profil', kalem['6" profil', "Profil"], ay("6 İNÇ ÜRETİM (KG)")),
         ('8" profil', kalem['8" profil', "Profil"], ay("8 İNÇ ÜRETİM (KG)")),
         ("Toz boya", x["Toz boya"], ay("TOPLAM (KG)", bolum="TOZ BOYA HATTI"))]
    print(p.name)
    for ad, a, b in T:
        ok = abs(a - b) < 0.5
        hata += not ok
        print("  ", "OK  " if ok else "FARK", f"{ad}: ekran {a:,.1f} | Excel {b:,.1f}")
    for ad, a, b in [("Nedeni yazılı duruş", ned.dk.sum(), ay("TOPLAM", bolum="TOPLAM DURUŞ")),
                     *[(f"Hat {n} çalışma dk", r.hat[r.hat.hat == f"Hat {n}"].calisma_dk.sum(),
                        ay("ÇALIŞMA ZAMANI (DK)", bolum=k))
                       for n, k in enumerate(("HAT 1", "HAT 2", "HAT 3", "HAT 4"), 1)]]:
        if abs(a - b) >= 0.5:
            print(f"   UYARI {ad}: günlük satırlar {a:,.0f}, Excel ay toplamı {b:,.0f} (Excel formülünü kontrol edin)")
    print("   Gruplanmamış fire nedeni:", sorted(r.fire[r.fire.grup == "Diğer"].neden.unique()) or "yok")
sys.exit(bool(hata))
