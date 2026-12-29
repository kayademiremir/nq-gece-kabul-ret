"""Trade ortak çekirdeği.

Modüller:
- zaman:      UTC saklama, yerel saatte tanımlı pencereler, seans tarihi
- takvim:     resmî tatil listesi + veriden çıkarılan seanslar ve ikisinin karşılaştırması
- roll:       vade seçimi (takvim / hacim kuralı) ve sürekli seri
- istatistik: Sharpe, PSR, DSR, etkin n, permütasyon testi, güç ve ızgara güç simülasyonu
- dagilim:    dağılım haritası (yönsüz ayak izi), veriyi kayıtlı denemeyle okur
- defter:     girişim, deneme kaydı ve holdout kilidi
- veri:       Data's/'tan girişime holdout'u kesilmiş kopya ve kayıtlı yükleme
- kanca:      Claude Code PreToolUse kancası (Data's ve holdout koruması)
- konsey:     §5 karar anlarında Gemini Neon'un görüşü (agy), iki tur ve kayıt
- denetci:    §4.1 denetçi: Neon kafeste, izinli veri kopyasında komutla yeniden hesap / kod denetimi
- kaynak:     akademik kaynak taraması: Claude ve Neon bağımsız tarar, araç doğrular ve birleştirir

Metodoloji §2 ve §4.1: saat/takvim/roll tek ve testli bir yerde durur; holdout ve
deneme kaydı araçla zorlanır.
"""
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
VERI_KOK = KOK / "Data's"
GIRISIM_KOK = KOK / "Girisimler"
# FazDemo ve FazDemo2'nin sentetik evrenleri (SentetikVeri/, SentetikVeri2/) 21.12.2026'da
# demolarla birlikte kaldırıldı; yeni bir demo gerekirse altyapı git geçmişinden geri getirilir.
