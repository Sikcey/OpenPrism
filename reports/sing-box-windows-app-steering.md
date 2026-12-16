# sing-box merkezli Windows uygulama seçimi: kaynak kodu incelemesi

Tarih: 2026-11-15. Durum: tasarım araştırması; çalışan backend değiştirilmedi, sürücü yüklenmedi, ağ/DNS ayarına dokunulmadı ve canlı trafik testi yapılmadı.

## Karar

Stok sing-box Windows TUN ayarları, seçilmeyen uygulamaların TUN'a hiç girmemesi koşulunu sağlamıyor. `process_path` ile sonradan `direct` seçmek bu sınırı sağlamaz. Uygulama seçimi Windows paket/soket yolunda, sing-box routing işleminden önce yapılmalı.

Önerilen yatırım: sing-box içinde Windows'a özgü bir ingress/backend sınırı ve küçük bir uygulama farkındalıklı sürücü arayüzü. Tam TCP/UDP ve bağlantı bazlı direct istisnaları için yalnız bind adresi değiştirmeye dayanan bir çözümü kabul etmeyelim. Literal Windows TUN şartını koruyan yol henüz kanıtlanmış değil; aşağıdaki ilk deney bunun fizibilite kapısıdır. WFP transparent inbound, tek routing çekirdeğini koruyan somut ikinci yoldur fakat gerçek Windows TUN ingress'i ile aynı şey değildir.

## Sabitlenen kaynaklar

Kaynaklar yalnız inceleme için `artifacts/research-source/` altına indirildi:

- sing-box **v1.14.4**, `c005f35300ce76427dc285481ec5695f5b179cd2`. Bu sürüm `src/WGTun.Core/DependencyDownloads.cs:15` ile eşleşiyor.
- Bu sürümün gerçek sing-tun bağımlılığı: `040db71fcd33196f1d15708b91eb61e9dc6ab8dd`; güncel master yerine bu commit incelendi.
- Mullvad win-split-tunnel: `0a0eb97f67d1dbcb3d08bda66d3b24f465d95475`.
- WireSockUI: `61027114cddafb002e130f54ada873afe6889a32`.

Kalıcı upstream bağlantıları: [sing-box go.mod](https://github.com/SagerNet/sing-box/blob/c005f35300ce76427dc285481ec5695f5b179cd2/go.mod), [sing-tun Windows](https://github.com/SagerNet/sing-tun/blob/040db71fcd33196f1d15708b91eb61e9dc6ab8dd/tun_windows.go), [Mullvad kaynak ağacı](https://github.com/mullvad/win-split-tunnel/tree/0a0eb97f67d1dbcb3d08bda66d3b24f465d95475), [WireSockUI API adapteri](https://github.com/wiresock/WireSockUI/blob/61027114cddafb002e130f54ada873afe6889a32/WireSockUI/Native/IWireSockNativeApi.cs).

## 1. sing-box'ta müdahale noktası

`protocol/tun/inbound.go:445` TUN'u `tun.New` ile açıyor; `:465` onu `tun.NewStack` içine veriyor. TCP `NewConnectionEx` (`:567`) ve UDP `NewPacketConnectionEx` (`:586`) sonrasında ortak router'a gidiyor. Bu aşamada paket zaten ingress'e gelmiş durumda.

`route/process_cache.go:38` içindeki `searchProcessInfo`, metadata'da süreç bilgisi yoksa bağlantının kaynak/hedef adresinden süreç arıyor. Yeni Windows ingress'i kernel tarafından verilen süreç bilgisini `InboundContext.ProcessInfo` içine koyabilir; ayrıca PID yeniden kullanımına karşı süreç ömrü kimliği gerekir. Bunun mevcut Go süreç tipine nasıl taşınacağı implementasyonda tasarlanmalı.

Sabitlenen `sing-tun/tun_windows.go:181` içindeki `Start`, `auto_route` kapalıysa erken dönüyor. Açıkken IP aralıklarından route oluşturup `addRouteList` çağırıyor. Windows'a özgü uygulama allowlist'i yok. `strict_route` WFP kullanıyor olması uygulama seçimi yaptığı anlamına gelmiyor. Android `include_package` / Linux UID seçeneklerini Windows exe seçimi gibi kullanamayız. [Alanların platform sınırları](https://sing-box.sagernet.org/configuration/inbound/tun/).

Yerel mevcut `SingBoxConfiguration.cs:15` TUN için `auto_route=true` üretiyor; `RuleCompiler.cs:6` process/path/folder/IP kurallarını sing-box route kurallarına çeviriyor. İlgili üreticiyi daha sonra değiştirmek, çalışan bütün oturumların yalnız bu config üzerinden geçtiği anlamına gelmez; `SingBoxSession` ve ProxiFyre oturum yolları ayrı incelenmeli.

## 2. Mullvad: kullanılabilir kontrol API'si, farklı seçim semantiği

Somut kullanıcı modu arayüzü `CreateFileW` + `DeviceIoControl`. Test istemcisi `testing/stconsole.cpp:25` aygıtı `\\.\MULLVADSPLITTUNNEL` olarak açıyor. `src/defs/ioctl.h` sırası:

1. `IOCTL_ST_INITIALIZE`: baseline/DNS WFP sublayer GUID'leri.
2. `IOCTL_ST_REGISTER_PROCESSES`: başlangıç süreç ağacı.
3. `IOCTL_ST_SET_CONFIGURATION`: dışlanacak exe aygıt yolları.
4. `IOCTL_ST_REGISTER_IP_ADDRESSES`: internet/TUN IPv4 ve IPv6 adresleri.
5. `IOCTL_ST_DEQUEUE_EVENT`: asenkron olay tüketimi.
6. `IOCTL_ST_CLEAR_CONFIGURATION` veya `IOCTL_ST_RESET`: farklı kapsamda kapatma; RESET alt sistemleri de söküyor.

`src/defs/config.h` içindeki konfigürasyon yalnız image-name offset/length ve header içeriyor; hedef IP, port, protokol veya include-mode alanı yok. `src/procmgmt/procmgmt.cpp:151` civarı exact image eşleşmesini ve parent'tan exclusion mirasını uyguluyor. Bizdeki folder regex'i veya bağımsız child uygulama davranışıyla otomatik eşdeğer değil.

`src/firewall/filters.cpp:121` TCP için `ALE_CONNECT_REDIRECT_V4/V6`, non-TCP için `ALE_BIND_REDIRECT_V4/V6` kullanıyor. `src/firewall/callouts.cpp:649` TCP yerel adresini internet adresine, bind callout'u non-TCP soket adresini internet adresine değiştiriyor. Amaç varsayılan TUN yolundan uygulama çıkarmak; seçilenleri normal ağdan TUN'a sokan hazır API değil.

Önemli kaynak/doküman çelişkisi: Microsoft [bind/connect redirection belgesinde](https://learn.microsoft.com/en-us/windows-hardware/drivers/network/using-bind-or-connect-redirection) yerel adres/port değişikliğini yalnız bind-redirect için desteklediğini söylüyor. Mullvad TCP implementasyonu connect-redirect'te yerel adresi değiştiriyor. Bu çalışan bir upstream tekniği olabilir; desteklenmiş genel Windows sözleşmesi olarak sunulamaz. Hedef Windows sürümlerinde ayrı doğrulama gerekir.

UDP bind anında gelecekteki bütün hedefler bilinmez. Bir UDP soketi hem direct hem tunnel hedeflerine `sendto` yapabilir. Bind'i TUN'a sabitlemek uygulama+hedef+port kuralını paket/akış bazında korumaz. README ayrıca wildcard-bound UDP'nin localhost iletişimi ve multicast için sınırlar bildiriyor. [Sabit README](https://github.com/mullvad/win-split-tunnel/blob/0a0eb97f67d1dbcb3d08bda66d3b24f465d95475/README.md).

Dolayısıyla bütün seçilmeyen exe'leri exclusion listesine doldurmak uygun temel değil: yeni süreçler, miras semantiği ve sürücü dışı süreçler varsayılan TUN'a girebilir. Gerçek selected-only, varsayılan PASS ve yalnız eşleşen akışlara müdahale gerektirir.

## 3. Somut mimari yolları ve ilk kapı

### A. Literal Windows TUN + seçilmiş soketleri TUN'a yöneltme

Hedef: fiziksel ağ varsayılan yol olmaya devam eder; yalnız seçilen akış TUN'a gider. `auto_route=false`, split DNS kapalı. Sadece kaynak adresini TUN IP'sine çevirmek, Windows'un gerçekten o arayüzden paket göndereceğinin kanıtı değildir. Arayüz kısıtı, route önceliği, strong/weak-host davranışı ve dönüş yolu birlikte doğrulanmalı.

İlk PoC yalnız bir TCP exe, IPv4 ve statik adresle bunun mümkün olduğunu kanıtlasın. Başarılı olsa bile UDP/direct istisnaları tamamlanmış sayılmayacak. UDP wildcard bind nedeniyle genel kural motoruna geçiş için ek akış/paket mekanizması gerekir. Seçilmeyen programların bind veya route davranışını değiştiren bir tasarım bu kapıdan geçmez.

### B. Windows WFP transparent inbound doğrudan sing-box içinde

TCP için belgelenmiş yol: `ALE_CONNECT_REDIRECT_V4/V6` callout'u yalnız seçilen bağlantının remote adresini sing-box içindeki loopback listener'a çevirir. Kernel `FwpsAcquireClassifyHandle0`, `FwpsAcquireWritableLayerDataPointer0`, `FwpsApplyModifiedLayerData0`, `FwpsRedirectHandleCreate0` ve redirect-state kontrolünü kullanır. Orijinal hedef ve güvenilir süreç bilgisi `localRedirectContext` ile taşınır; `localRedirectTargetPID` sing-box PID'sidir.

Ingress kabul edilen sokette `WSAIoctl(SIO_QUERY_WFP_CONNECTION_REDIRECT_CONTEXT)` ve `...REDIRECT_RECORDS` okur. Yeni proxied outbound soketine `SIO_SET_WFP_CONNECTION_REDIRECT_RECORDS` uygulanmalıdır; yalnız ingress eklemek yetmez, sing-box dialer socket-control yoluna da entegrasyon gerekir. Ayrıntılar ve desteklenen katmanlar: [Microsoft redirection](https://learn.microsoft.com/en-us/windows-hardware/drivers/network/using-bind-or-connect-redirection), [FWPS_CONNECT_REQUEST0](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/fwpsk/ns-fwpsk-_fwps_connect_request0).

Sonrasında `RouteConnectionEx` çağrılır. Böylece ayrı SOCKS ingress-relay sürecine ihtiyaç olmadan sing-box routing çekirdeği korunur. ByeDPI/Zapret transportları bu çalışmayla kendiliğinden sing-box'a gömülmez. WireGuard ise mevcut sing-box endpoint'i olarak kalabilir. Bu yol seçilmeyen uygulamaları Windows TUN'a sokmaz; seçilen trafik de literal Windows TUN'dan geçmez.

UDP için TCP redirect context akışını genellemek yeterli değil. Connected/unconnected UDP, tek soket çok hedef, datagram sınırları, kaynak kimliği ve reply demultiplexing ayrı backend işi. Tam kapsam gerekirse WFP transport/datagram capture + doğru reinjection tasarlanmalı; Microsoft örneğinin bulunması bu işin bitmiş olduğunun kanıtı değildir.

### C. Seçilmiş IP paketlerini sing-tun stack'ine veren sürücü

`sing-tun/tun.go:29` içindeki `Tun` bir `io.ReadWriter`; `stack.go:21` `StackOptions.Tun` alıyor. Bu, özel paket backend'i için gerçek kod sınırı. Ancak sürücüden alınan buffer'ı buraya vermek tek başına yeterli değil: orijinal paketi absorb etme, IP başlıkları, checksum/offload, MTU/parçalanma ve doğru endpoint'e dönüş enjeksiyonu çözülmeli. Windows mixed/system stack davranışı da backend varsayımlarına göre denetlenmeli.

Bu seçenekte TUN-benzeri paket stack'i sing-box içinde kalır; Wintun adapteri kullanılması zorunlu değildir. Wintun send API'siyle paketi OS'ye enjekte etmek ile sing-box'ın outbound TUN okumasına paket teslim etmek farklı yönlerdir. Hazır bir WFP→Wintun köprüsü doğrulanmadı. Tam IP/ICMP kapsamı istenirse B'den daha geniş araştırma gerekir.

## 4. WireSock: önceki belirsizliği daraltan yeni kanıt

Artık somut gömülebilir API kanıtı var: resmi SDK `wgbooster.h` / `wgbooster.dll`, transparent `wgb_*`, adapter `wgbp_*` ailelerini belgeliyor. WireSockUI'nin sabitlenen `Native/IWireSockNativeApi.cs:23` adapteri `get_handle_ex`, `create_tunnel_from_file`, `start_tunnel`, `stop_tunnel`, `drop_tunnel`, `release_handle` çağrılarını gerçekten kullanıyor. [SDK açıklaması](https://wiresock.net/documentation/wiresock-secure-connect/sdk-overview.html), [paket içeriği](https://wiresock.net/documentation/wiresock-secure-connect/sdk-installation.html).

Bu WireGuard tünel motoru/lifecycle entegrasyonudur. İncelenen belgeler ve UI adapteri bağımsız seçilmiş-paket teslim API'sini göstermiyor; ByeDPI/Zapret veya sing-box TUN ingress'i için genel seçim sürücüsü olduğu çıkarılamaz. `AllowedApps`/`DisallowedApps` özellikleri, bizim direct-öncelikli kural motoruyla aynı anlamı garanti etmez. [Resmi parametreler](https://wiresock.net/documentation/wiresock-secure-connect/advanced-parameters.html).

Lisans seçimi de ayrı: Mullvad bu commit'te GPL-3.0-or-later veya MPL-2.0; sing-box GPL-3.0-or-later. WireSockUI MIT olması native SDK'ya aynı hakları vermez. SDK ürün sayfası ve EULA kullanım/dağıtım koşulları ayrıca değerlendirilmeli; genel ücretsiz yeniden dağıtım varsayılmamalı. [SDK koşulları](https://wiresock.net/license/wiresock_sdk_eula), [ürün sayfası](https://www.wiresock.net/wiresock-sdk). Bu çalışma hukuki uygunluk incelemesi yapmadı.

Windows VPNv2 `TrafficFilterList` ise VPN profili/MDM yapılandırmasıdır; arbitrary Wintun adapterini uygulama farkındalıklı hale getiren gösterilmiş bir API değildir. App trigger ile trafik seçimi de ayrı kavramlardır. [VPNv2 CSP](https://learn.microsoft.com/en-us/windows/client-management/mdm/vpnv2-csp).

## 5. Kural, DNS ve yaşam döngüsü sözleşmesi

- Kernel seçim kararı direct-öncelikli aynı normalize kural modelinden üretilmeli. Exe yolu için `FwpmGetAppIdFromFileName0` / `FWPM_CONDITION_ALE_APP_ID` somut araçlardır; folder ve process-name ayrıca derlenmeli, yalnız dosya listelemesine dayanılmamalı. [App ID API](https://learn.microsoft.com/en-us/windows/win32/api/fwpmu/nf-fwpmu-fwpmgetappidfromfilename0).
- PID tek başına kimlik değil. Process start/exit, PID reuse, exe değişimi, path canonicalization ve child mirası açık sözleşme ister. Mullvad mirasını sessizce devralmayalım.
- Shared Dnscache kaynak PID'si özgün uygulamayı kanıtlamaz. Split modunda sistem resolver/adapter DNS'ini değiştirmeyelim. Yakalanan bağlantının hostname'ini DoH ile yeniden çözmek, Windows'un ilk DNS isteğini şifrelemek değildir.
- Başlangıç: transport/ingress hazır → policy generation atomik yüklenir → interception etkinleşir. Başarısız başlangıçta intercept kapalı kalır. Kernel classify içinde uzun kullanıcı modu beklemesi olmaz.
- Çıkış: interception'ı kaldır → pending işleri bırak/iptal et → transport/TUN/session-owned DNS kaynağını sök. Var olan proxied TCP soketi otomatik fiziksel bağlantıya dönüşmez; uygulama yeniden bağlanmalıdır.
- Mullvad `firewall.cpp:36` dynamic WFP session kullanıyor; session driver tarafından açılıyor. `driverentry.cpp:226` device-handle create/destroy callback'leri olmadığını açıkça söylüyor. Broker ölünce handle kapanması filtrelerin otomatik kalktığının kanıtı değil. Yeni backend kernel lease/heartbeat süresi dolunca interception'ı kaldırmalı; graceful close yalnız ek mekanizma.
- Recovery bounded retry + süre sınırıyla çalışmalı; kullanıcı disconnect'i generation/cancellation ile recovery'yi kesin iptal etmeli. Hata sonu normal ağ erişimine dönmeli; kalıcı network lock bırakılmamalı.

## 6. En küçük doğrulama planı

1. Offline: normalize kural corpus'u üret; direct önceliği, folder sınırı, process-name, IP/port/protokol, child süreç ve PID reuse kararlarını mevcut RuleCompiler semantiğiyle karşılaştır. Kernel/Go ABI'si version, length, generation, process identity ve destination taşır; bozuk/eksik mesajlar PASS ile sonuçlanır.
2. Offline TCP fixture: yerel soketten sahte redirect-context taşıma sınırı, metadata ve `RouteConnectionEx` yolunu test et. Bu test gerçek WFP veya TUN steering kanıtı olarak adlandırılmasın.
3. Kullanıcının ayrıca yetkilendireceği izole VM deneyi: A yolunda fiziksel default route korunurken seçilen TCP gerçekten TUN'dan çıkıyor mu? Seçilmeyen ikinci exe'nin paketleri ve soket bağları değişiyor mu? İkincisi etkilenirse A reddedilir.
4. Ardından IPv6, explicit bind, LAN/loopback, UDP connect/sendto, aynı UDP soketinden direct+tunnel hedef, QUIC, multicast ve ağ arayüzü değişimi. TCP başarısı UDP başarısı sayılmaz.
5. Crash/recovery: sing-box kill, broker kill, IPC kaybı, yarım başlangıç, lease expiry ve recovery sırasında disconnect. Yeni bağlantılar fiziksel yolda açılabilmeli; session kaynakları kalmamalı. Kesilmiş mevcut bağlantıların sürmesi beklenmez.
6. Kaynak ölçümü: aynı trafik ve paketle UI+broker+sing-box+diğer engine süreçleri ve kernel nonpaged bellek dahil total working set/private bytes, CPU, throughput, latency. Henüz tasarruf rakamı yok.

Bir sonraki somut çıktı: uygulama kodunu değiştirmeden versioned steering ABI ve offline kural/metadata fixture'ı. Literal TUN fizibilite kapısı geçilmeden mevcut ProxiFyre backend'ini kaldırmak veya canlı test paketi üretmek erken.

## 7. Aynı gün gerçekleştirilen offline deney

`experiments/windows-steering/` altında mevcut WGTun derleyicisinden gerçek kural çıktısı alan .NET exporter ve sabitlenmiş sing-box/sing-tun kodunu kullanan Go deney modülü eklendi. `Run.ps1` deneyi tekrarlar; JSON test kaydı `artifacts/steering-test-results.jsonl` dosyasındadır.

23 test/subtest pass olayı, sıfır hata: gerçek sing-box matcher ile selected-only/except-selected kararları; direct/DNS/loopback öncelikleri; IPv4/IPv6 CIDR; protocol/folder sınırı; lease/disconnect için in-memory model. Ayrıca gerçek sing-tun gVisor stack'i, seçilmiş sentetik IPv4 UDP paketini alıp echo handler üzerinden kaynak porta cevap paketi üretti. Seçilmeyen ve direct-istisnalı iki paket memory TUN'a sunulmadı. Windows adapteri, filtre veya ağ soketi açılmadı.

Somut yeni bulgu: exact `process_path` eşlemesi bu sürümde case-sensitive; Windows kernel yolunu sing-box yoluna dönüştürme/normalleştirme tasarlanmalı. Folder regex'i case-insensitive. Üretim kuralları değiştirilmedi.

Bu deney C yolunun user-mode paket stack'i sınırını ve gerçek kural motorunun kullanılabildiğini kanıtlıyor. Windows yakalama/reinjection, gerçek Wintun yönlendirmesi veya bütün sing-box outbound zincirini kanıtlamıyor. Go matcher kernel callback içinde çalıştırılamaz; üretim sürücüsünün bounded policy kararı ayrıca gerekir. Ayrıntı ve sınırlamalar deney README'sinde.


## 8. Localhost outbound doğrulaması — 2026-11-16

experiments/windows-steering/Run.ps1 -Localhost: 24 test/subtest geçti, hata yok. Seçilmiş sentetik IPv4 UDP paketi gerçek sing-tun stack üzerinden sabitlenmiş sing-box direct outbound’una ve Windows localhost UDP sunucusuna ulaştı. Sunucunun değiştirdiği cevap payload’u doğru IP adresleri ve istemci portuyla geri üretildi. Hedefin localhost’a eşlenmesi yalnız fixture’a ait; süreç kimliği sentetik. Bu sonuç tam sing-box router/WireGuard zinciri veya Windows WFP yakalama/reinjection doğrulaması değildir. Oturum Windows token’ı elevated değil; sürücü deneyi yürütülmedi. Varsayılan runner soket testini atlar, -Localhost açıkça etkinleştirir.


## 9. Gerçek Windows uygulama seçimi — 2026-11-16

Admin runner SteeringCapture işlemi artık iki yükseltilmiş deneyi çalıştırıyor. TestWindowsApplicationSteering: ayrı üç exe/soket için Windows UDP sahiplik tablosu, süreç handle/başlangıç zamanı ve QueryFullProcessImageName ile gerçek PID/exe alınıyor. WGTun kural derleyicisinin selected-only/except-selected çıktısını gerçek sing-box matcher değerlendiriyor. Sadece pozitif karar kernel filtre planı üretiyor; seçilen exe gerçek paket stack/outbound/enjeksiyon döngüsünü tamamlıyor. Seçilmeyen exe ve direct istisnalı exe doğrudan gidiyor. DNS port/hedef IP istisnası, filtre kapanışı ve süreç çıkışında plan geçersizleşmesi doğrulandı. Windows exact exe eşlemesi deney adaptöründe case-insensitive regex ile düzeltildi; upstream/üretim kodu değiştirilmedi.

Son rapor: success=true, exitCode=0, dnsConfigurationUnchanged=true, existingDriverPreserved=true. Normal localhost suite: 25 pass, 2 elevated skip, 0 fail. Ayrıntı experiments/windows-steering/README.md içindeki Real application selection bridge bölümünde.

Sınır: üretim SingBoxSession entegrasyonu yapılmış değildir. Child soketler ilk paketi göndermeden önce bekletiliyor; OS sahiplik snapshot’ı keyfi uygulamalarda ilk paket/port reuse atomikliği sağlamaz. TCP/IPv6 ve tam engine zinciri doğrulanmadı. Mevcut canlı backend ve kullanıcı kuralları değiştirilmedi.
