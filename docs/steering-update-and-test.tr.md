# OpenPrism 0.3.0 — yeni kurulum ve test

Yeni oturum: uygulama paketi → WinDivert seçimi → sing-tun → gömülü sing-box
router → WireGuard / ByeDPI / Zapret. ProxiFyre indirilmez veya çalıştırılmaz.
Seçilmeyen ve direct istisnalı trafik sing-tun'a verilmez. Varsayılan TUN
rotası ve adaptör DNS değişikliği yoktur. Belirsiz süreç sahipliği doğrudan
bırakılır; bu bir kill switch değildir. WinDivert kuyruğunun kendisi işlem
maliyeti oluşturabilir.

## Kurulum

Hazırlanan pakette WGTun.exe, eşleşen backend ve WGTun.Tun.exe birlikte kalmalı.
WGTun.exe'yi açıp Hizmeti kur / onar'ı kullan. İlk servis kurulumu Windows
yönetici onayı ister. Ardından yöntemi, uygulamaları ve kuralları seçip bağlan.
Eski servis kaldırıldıysa eski kurulumdan bir şey geri getirmen gerekmez.
Mevcut hesap/ayar dosyaları varsa normal yükleme yoluyla korunur.
İmzasız geliştirme paketidir. Kendi kurulumunu zorlamadan önce paket manifesti
doğrulanır; gerekli motorlar hash kontrolüyle indirilir. NDIS/Windows Packet
Filter ya da ProxiFyre kurulumu istenmez.

## Pratik test

Projede scripts/test-steering.cmd dosyasına çift tıkla. Açık admin runner varsa
onu kullanır; yoksa yalnız test için UAC ister. Pencere sonucu gösterir ve açık
kalır. Kaynak değiştiyse scripts/test-steering.ps1 -Build ile yeniden derle.
Rapor artifacts/steering-driver/result.json, ayrıntı stdout.txt/stderr.txt.

Test üretim paket motorunu kullanır. Ayrı üç exe açıp gerçek TCP/UDP soketleriyle
aynı bilgisayardaki sunucuya gider. Seçilen exe stack'ten geçer, diğerleri
doğrudan gider. Disconnect ve motorun zorla öldürülmesi de sınanır. Discord,
tarayıcı veya uygulama listesini değiştirmez; kurulum yapmaz.

Bu hostta global IPv6 yok; native IPv6 sonucu atlanır. Bellekte gerçek sing-tun
IPv6 paket/cevap testi geçer. Zapret'in mevcut taşıması IPv4'tür; IPv6 native
bırakılır. TLS SNI/HTTP Host düzeltmesi yalnız okunabilir seçilmiş TCP için
geçerlidir; ilk Windows DNS sorgusunu şifrelemez. İlk gerçek Discord/ISP
denemesinde sonucu doğrulamadan bütün engine/profil kombinasyonlarını çalışıyor
diye kabul etme.

## Geri dönüş

Disconnect et ve UI'yi kapat. Paketleri karıştırma; önceki eşleşen UI/backend
paketini kullan. Kaldırma yalnız uygulamanın doğrulanmış dosya/sürücü kayıtlarını
hedefler; genel ağ/DNS sıfırlaması yapma. Yeni uygulama oturumuyla oluşturulmuş
TCP bağlantıları eski fiziksel bağlantıya dönüştürülemez; uygulama yeniden bağlanır.
