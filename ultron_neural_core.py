"""ULTRON Neural Core - Hafif Sinir Ağı Motoru
RAM: ~0.1 MB | Tepki: <5ms | numpy YOK"""

import json
import os
import time
import math
from collections import deque

BRAIN_FILE = "ultron_beyin_agirliklari.json"
MAX_GECMIS = 5  # bağlam için hatırlanan son mesaj sayısı

# Türkçe yaygın ekler (kök ayıklamak için)
TURKCE_EKLER = [
    "lar", "ler", "da", "de", "ta", "te", "dan", "den", "tan", "ten",
    "ın", "in", "un", "ün", "ı", "i", "u", "ü",
    "a", "e", "ya", "ye",
    "ım", "im", "um", "üm",
    "sın", "sin", "sun", "sün",
    "lık", "lik", "luk", "lük",
    "cı", "ci", "cu", "cü",
    "le", "la", "ca", "ce"
]

class UltronKendiSinirAgi:
    """ULTRON'un kendi öğrenen sinir ağı - tamamen yerel, hafif"""
    
    def __init__(self):
        self.agirliklar = {}  # {kelime_koku: {hedef: skor}}
        self.gecmis = deque(maxlen=MAX_GECMIS)  # bağlam hafızası
        self.ogrenilen_sayisi = 0
        self._yukle()
        self._varsayilanlari_ogren()
    
    def _yukle(self):
        """JSON beyin dosyasını yükle"""
        if os.path.exists(BRAIN_FILE):
            try:
                with open(BRAIN_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.agirliklar = data.get("agirliklar", {})
                    self.ogrenilen_sayisi = data.get("ogrenilen_sayisi", 0)
            except (json.JSONDecodeError, IOError):
                self.agirliklar = {}
    
    def _kaydet(self):
        """JSON beyin dosyasına kaydet"""
        data = {
            "agirliklar": self.agirliklar,
            "ogrenilen_sayisi": self.ogrenilen_sayisi,
            "son_guncelleme": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        with open(BRAIN_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def _kelime_kok(self, kelime):
        """Türkçe kelimenin kökünü bul - gelişmiş ek temizleme"""
        kelime = kelime.lower().strip()
        if len(kelime) <= 3:
            return kelime
        
        # Uzunluk sırasına göre sırala (uzun ekler önce denenir)
        sorted_ekler = sorted(TURKCE_EKLER, key=len, reverse=True)
        
        for ek in sorted_ekler:
            if kelime.endswith(ek) and len(kelime) - len(ek) >= 3:
                return kelime[:-len(ek)]
        
        # Hiç ek bulunamazsa ilk 5 harfi al
        return kelime[:5]
    
    def _vektor(self, metin):
        """Metni kelime kökü vektörüne çevir"""
        kelimeler = metin.lower().split()
        vektor = {}
        for kelime in kelimeler:
            kok = self._kelime_kok(kelime)
            if len(kok) >= 2:  # çok kısa kökleri atla
                vektor[kok] = vektor.get(kok, 0) + 1
        return vektor
    
    def _benzerlik(self, v1, v2):
        """İki vektör arası kosinüs benzerliği"""
        ortak = set(v1.keys()) & set(v2.keys())
        if not ortak:
            return 0.0
        
        nokta = sum(v1[k] * v2[k] for k in ortak)
        norm1 = math.sqrt(sum(v*v for v in v1.values()))
        norm2 = math.sqrt(sum(v*v for v in v2.values()))
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return nokta / (norm1 * norm2)
    
    def _varsayilanlari_ogren(self):
        """Başlangıç bilgisi - sadece hiç öğrenme yoksa"""
        if self.ogrenilen_sayisi == 0:
            varsayilanlar = {
                "merhaba": "selam yaratıcım! nasılsın?",
                "kimsin": "ben ultron, senin yapay zeka asistanınım",
                "nasılsın": "iyiyim! sen nasılsın yaratıcım?",
                "günaydın": "günaydın yaratıcım! bugün nasıl yardımcı olabilirim?",
                "teşekkür": "rica ederim yaratıcım! başka bir şey var mı?",
                "güle güle": "güle güle yaratıcım! görüşürüz!",
            }
            for soru, cevap in varsayilanlar.items():
                vektor = self._vektor(soru)
                self.agirliklar[soru] = {"cevap": cevap, "vektor": vektor}
            self.ogrenilen_sayisi = len(varsayilanlar)
            self._kaydet()
    
    def sor(self, mesaj):
        """Mesaja en uygun cevabı bul - bağlam dahil"""
        mesaj_vektor = self._vektor(mesaj)
        
        # Geçmiş bağlamı ekle (son mesajlardan %30 ağırlık)
        if self.gecmis:
            son_vektorler = [self._vektor(m) for m in self.gecmis]
            for sv in son_vektorler:
                for k, v in sv.items():
                    mesaj_vektor[k] = mesaj_vektor.get(k, 0) + v * 0.3
        
        en_iyi_benzerlik = 0.0
        en_iyi_cevap = None
        
        for anahtar, veri in self.agirliklar.items():
            hedef_vektor = veri.get("vektor", {})
            benzerlik = self._benzerlik(mesaj_vektor, hedef_vektor)
            if benzerlik > en_iyi_benzerlik:
                en_iyi_benzerlik = benzerlik
                en_iyi_cevap = veri["cevap"]
        
        # Bağlama ekle
        self.gecmis.append(mesaj)
        
        # Eşik: %40 benzerlik
        if en_iyi_benzerlik >= 0.4:
            return en_iyi_cevap
        
        return None  # bilmiyorum -> internetten araştır
    
    def ogren(self, soru, cevap):
        """Yeni bilgi öğren ve kaydet"""
        vektor = self._vektor(soru)
        self.agirliklar[soru] = {"cevap": cevap, "vektor": vektor}
        self.ogrenilen_sayisi += 1
        self._kaydet()
        return True
    
    def istatistik(self):
        """Sinir ağı istatistikleri"""
        return {
            "ogrenilen_kayit": self.ogrenilen_sayisi,
            "bellek_boyutu_bayt": os.path.getsize(BRAIN_FILE) if os.path.exists(BRAIN_FILE) else 0,
            "gecmis_mesaj_sayisi": len(self.gecmis),
            "durum": "aktif"
        }
    
    def temizle(self):
        """Tüm öğrenilen verileri sil"""
        self.agirliklar = {}
        self.ogrenilen_sayisi = 0
        self.gecmis.clear()
        if os.path.exists(BRAIN_FILE):
            os.remove(BRAIN_FILE)
        self._varsayilanlari_ogren()


# Hızlı test
if __name__ == "__main__":
    print("=== ULTRON NEURAL CORE TEST ===")
    brain = UltronKendiSinirAgi()
    
    # Test soruları
    testler = ["merhaba", "nasılsın?", "kimsin sen?", "teşekkür ederim"]
    for t in testler:
        cevap = brain.sor(t)
        print(f"  S: {t}")
        print(f"  C: {cevap or '(bilmiyorum)'}")
        print()
    
    # Öğrenme testi
    brain.ogren("saat kaç", "şu anki saati söyleyemiyorum ama telefonuna bakabilirsin")
    print(f"  Yeni öğrenme: 'saat kaç' -> '{brain.sor('saat kaç')}'")
    
    # İstatistik
    stats = brain.istatistik()
    print(f"\n  İstatistik: {stats}")
    print("\n=== TEST TAMAMLANDI ===")
