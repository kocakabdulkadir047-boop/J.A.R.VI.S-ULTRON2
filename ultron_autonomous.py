"""ULTRON OTONOM - Merkezi Kontrol Modulu
Diger modulleri birlestirir, otonom karar dongusu calistirir
RAM: ~8 MB toplam | Tepki: <50ms"""

import time
import os
import json
import sys

# Modulleri ice aktar
try:
    from ultron_neural_core import UltronKendiSinirAgi
    HAS_BEYIN = True
except ImportError:
    HAS_BEYIN = False

try:
    from ultron_goz import UltronGoz
    HAS_GOZ = True
except ImportError:
    HAS_GOZ = False

try:
    from ultron_el import UltronEl
    HAS_EL = True
except ImportError:
    HAS_EL = False

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False


class UltronOtonom:
    """ULTRON'un merkezi - tum modulleri yonetir"""

    def __init__(self):
        self.baslangic = time.time()
        self.dongu_sayaci = 0
        self.aktif = False
        self.moduller = {
            "beyin": None,
            "goz": None,
            "el": None
        }

        # Modulleri yukle
        if HAS_BEYIN:
            self.moduller["beyin"] = UltronKendiSinirAgi()
        if HAS_GOZ:
            self.moduller["goz"] = UltronGoz()
        if HAS_EL:
            self.moduller["el"] = UltronEl()

        self.aktif = True

    def durum(self):
        """Tum modul durumu"""
        ram = 0
        if HAS_PSUTIL:
            proc = psutil.Process(os.getpid())
            ram = proc.memory_info().rss / 1024 / 1024

        calisma_suresi = time.time() - self.baslangic

        return {
            "aktif": self.aktif,
            "calisma_suresi_sn": round(calisma_suresi, 1),
            "dongu_sayaci": self.dongu_sayaci,
            "ram_mb": round(ram, 2),
            "moduller": {
                "beyin": self.moduller["beyin"] is not None,
                "goz": self.moduller["goz"] is not None,
                "el": self.moduller["el"] is not None
            },
            "beyin_durum": self.moduller["beyin"].istatistik() if self.moduller["beyin"] else None,
            "goz_durum": self.moduller["goz"].durum() if self.moduller["goz"] else None,
            "el_durum": self.moduller["el"].durum() if self.moduller["el"] else None
        }

    def dusun(self, mesaj):
        """Mesaji isle - beyne gonder, cevap al"""
        if not self.moduller["beyin"]:
            return None
        cevap = self.moduller["beyin"].sor(mesaj)
        self.dongu_sayaci += 1
        return cevap

    def gor(self):
        """Ekrani tara"""
        if not self.moduller["goz"]:
            return None
        img = self.moduller["goz"].goruntu_al()
        if img is None:
            return None
        renk = self.moduller["goz"].renk_ortalamasi(img)
        return {"boyut": img.size, "renk": renk}

    def hareket_et(self, aksiyon, parametreler=None):
        """Fare/klavye islemi"""
        if not self.moduller["el"]:
            return False
        if parametreler is None:
            parametreler = {}

        if aksiyon == "tasima":
            return self.moduller["el"].fare_tasi(
                parametreler.get("x", 0),
                parametreler.get("y", 0),
                sure=parametreler.get("sure", 0.1)
            )
        elif aksiyon == "tikla":
            return self.moduller["el"].fare_tikla(
                button=parametreler.get("button", "left")
            )
        elif aksiyon == "yaz":
            return self.moduller["el"].yaz(parametreler.get("metin", ""))
        elif aksiyon == "kisayol":
            tuslar = parametreler.get("tuslar", [])
            return self.moduller["el"].kisa_yol(*tuslar)
        return False

    def tek_dongu(self, mesaj=None):
        """Tek karar dongusu"""
        sonuc = {
            "zaman": time.time() - self.baslangic,
            "dongu": self.dongu_sayaci
        }

        if mesaj:
            sonuc["cevap"] = self.dusun(mesaj)

        return sonuc

    def kapat(self):
        """Tum modulleri kapat"""
        self.aktif = False
        for ad, mod in self.moduller.items():
            if mod and hasattr(mod, "kapat"):
                mod.kapat()


if __name__ == "__main__":
    print("=== ULTRON OTONOM TEST ===")
    print(f"  beyin: {HAS_BEYIN}")
    print(f"  goz: {HAS_GOZ}")
    print(f"  el: {HAS_EL}")
    print(f"  psutil: {HAS_PSUTIL}")

    oto = UltronOtonom()
    print(f"\n  Durum: {json.dumps(oto.durum(), ensure_ascii=False, indent=4)}")

    # Test 1: Dusunme
    print("\n--- DUSUNME TESTI ---")
    t0 = time.time()
    cevap = oto.dusun("merhaba")
    sure = (time.time() - t0) * 1000
    print(f"  Soru: merhaba")
    print(f"  Cevap: {cevap}")
    print(f"  Sure: {sure:.1f}ms")

    cevap = oto.dusun("kimsin")
    print(f"  Soru: kimsin")
    print(f"  Cevap: {cevap}")

    # Test 2: Goruntuleme
    print("\n--- GORU TESTI ---")
    if HAS_GOZ:
        goru = oto.gor()
        print(f"  Sonuc: {goru}")

    # Test 3: Hareket
    print("\n--- HAREKET TESTI ---")
    if HAS_EL:
        sonuc = oto.hareket_et("tasima", {"x": 100, "y": 100, "sure": 0.2})
        print(f"  Fare tasima: {sonuc}")

    # Final durum
    print("\n--- FINAL DURUM ---")
    final = oto.durum()
    print(f"  Dongu sayisi: {final['dongu_sayaci']}")
    print(f"  RAM: {final['ram_mb']} MB")
    print(f"  Calisma suresi: {final['calisma_suresi_sn']} sn")

    oto.kapat()
    print("\n=== TEST TAMAMLANDI ===")

