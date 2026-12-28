# -*- coding: utf-8 -*-
"""Sözlük 4: SSH, izleme (Syslog/NTP/SNMP), AAA, IPv6, VPN, ASA ve genel kalıplar."""
from gloss_core import *

GRP = 'SSH kurulumu'
E('domname', r'\(config\)#', r'ip domain-name (\S+)', 'ip domain-name ALAN-ADI',
  'Cihaza <code>$1</code> alan adını verir. SSH’ın şifreleme anahtarı “cihaz adı + alan adı” birleşiminden (<code>$D.$1</code>) üretilir; bu yüzden anahtar üretmeden önce hem <code>hostname</code> hem alan adı tanımlı olmalıdır. Alan adının gerçek olması gerekmez.',
  None, 'Cihazın adı hâlâ <code>Router</code> ya da <code>Switch</code> ise anahtar üretimi <code>% Please define a hostname other than Switch</code> hatası verir.', GRP)
E('rsakey', r'\(config\)#', r'crypto key generate rsa(?: .*)?', 'crypto key generate rsa',
  'SSH’ın kullanacağı <b>şifreleme anahtar çiftini</b> üretir. SSH, bağlantıyı bu anahtarla şifreler; anahtar yoksa SSH çalışmaz. Komut anahtarın uzunluğunu sorar: sayı büyüdükçe kırılması zorlaşır. SSH sürüm 2 en az 768 ister; <b>1024</b> ya da 2048 yazılır.',
  'The name for the keys will be: $D.sirket.local\nHow many bits in the modulus [512]: 1024        ← 1024 yaz, Enter\n% Generating 1024 bit RSA keys, keys will be non-exportable...[OK]\n*Mar 1 0:4:12.332: %SSH-5-ENABLED: SSH 1.99 has been enabled',
  'Soruya yalnızca Enter’a basarsan anahtar 512 bit olur ve <code>ip ssh version 2</code> komutu reddedilir.')
E('sshver', r'\(config\)#', r'ip ssh version (\d)', 'ip ssh version 2',
  'Cihazın yalnızca <b>SSH sürüm $1</b> ile bağlantı kabul etmesini sağlar. Sürüm 1’in bilinen güvenlik açıkları vardır; sürüm 2 zorunlu kılınarak eski ve zayıf bağlantılar reddedilir.',
  None, 'Anahtar 768 bitten kısaysa <code>Please create RSA keys (of at least 768 bits size) to enable SSH v2.</code> uyarısı çıkar.')

GRP = 'Syslog, NTP ve SNMP'
E('loghost', r'\(config\)#', r'logging (?:host )?' + IP, 'logging host SUNUCU-IP',
  'Cihazın ürettiği sistem mesajlarının (port açıldı/kapandı, biri ayar değiştirdi …) bir kopyasını <code>$1</code> adresindeki <b>Syslog sunucusuna</b> gönderir. Mesajlar normalde yalnızca konsola düşer ve cihaz yeniden başlayınca kaybolur; sunucuda ise bütün cihazların kayıtları tek yerde, kalıcı olarak birikir.',
  ('Sunucuda (Services → SYSLOG)', '%LINK-5-CHANGED: Interface GigabitEthernet0/1, changed state to administratively down'), None, GRP)
E('logtrap', r'\(config\)#', r'logging trap (\S+)', 'logging trap SEVİYE',
  lambda m, x: 'Sunucuya <b>hangi önem derecesinden itibaren</b> mesaj gönderileceğini belirler. Syslog’da 8 seviye vardır: 0 en acil (cihaz çöktü), 7 en ayrıntılı (debug). Bir seviye seçtiğinde o seviye ve daha önemli olanlar gider. Buradaki <code>%s</code>%s.' % (
      m.group(1), {'informational': ' = seviye 6: bilgi mesajları ve üstü; debug hariç her şey',
                   'warnings': ' = seviye 4: uyarılar ve üstü', 'errors': ' = seviye 3: hatalar ve üstü',
                   'debugging': ' = seviye 7: her şey', 'notifications': ' = seviye 5: bildirimler ve üstü'}.get(m.group(1).lower(), '')),
  ('Seviyeler', '0 emergencies   1 alerts   2 critical   3 errors\n4 warnings      5 notifications   6 informational   7 debugging'), None)
E('logon', r'\(config\)#', r'logging on', 'logging on',
  'Kayıt mesajlarının üretilip hedeflere (konsol, sunucu, bellek) gönderilmesini açar. Varsayılanda zaten açıktır; daha önce <code>no logging on</code> ile kapatılmışsa geri açmak için yazılır.', None, None)
E('showlog', r'[#>]$', r'show logging', 'show logging',
  'Kayıt (log) ayarlarını ve cihazın belleğinde tuttuğu son mesajları gösterir: kayıt açık mı, hangi sunucuya gönderiliyor, hangi seviyeden itibaren.',
  'Syslog logging: enabled\n    Console logging: level debugging, 14 messages logged\n    Trap logging: level informational, 14 message lines logged\n        Logging to 192.168.1.5', None)
E('svcts', r'\(config\)#', r'service timestamps (log|debug) datetime(?: msec)?', 'service timestamps log datetime msec',
  'Her kayıt mesajının başına <b>tarih ve saat</b> ekler; <code>msec</code> ile milisaniyeye kadar. Bir olayın ne zaman olduğunu bilmeden kayıtlar işe yaramaz. Saat cihazın kendi saatinden alınır, bu yüzden NTP ile birlikte kullanılır.',
  'önce :  %LINK-5-CHANGED: Interface GigabitEthernet0/1, changed state to up\nsonra:  *Nov 17, 10:42:07.123: %LINK-5-CHANGED: Interface GigabitEthernet0/1, changed state to up', None)
E('ntpkeyserver', r'\(config\)#', r'ntp server ' + IP + r' key (\d+)', 'ntp server IP key N',
  'Saat sunucusu olarak <code>$1</code> adresini kullanır ve onunla <b>$2 numaralı anahtarla</b> doğrulanarak konuşur. Sunucu doğru parolayı bilmiyorsa saatine güvenilmez; böylece birinin sahte sunucuyla cihazın saatini kaydırması önlenir.', None,
  'Bu satır, aynı numaralı anahtar <code>ntp authentication-key</code> ile tanımlanmış ve <code>ntp trusted-key</code> ile güvenilir sayılmışsa çalışır.')
E('ntpserver', r'\(config\)#', r'ntp server ' + IP, 'ntp server IP',
  'Cihazın saatini <code>$1</code> adresindeki <b>NTP sunucusuna</b> göre kendiliğinden ayarlamasını sağlar. Bütün cihazların saati aynı olursa kayıtlardaki olayları sıraya dizebilirsin: “önce switch’te port düştü, 2 saniye sonra router komşusunu kaybetti.”',
  ('Kontrol', '$D# show ntp status\nClock is synchronized, stratum 2, reference is 192.168.1.5'),
  'Eşitleme anında olmaz; PT’de birkaç dakika sürebilir (Fast Forward Time düğmesiyle hızlandır). Sunucuda NTP servisi açık olmalıdır.')
E('ntpauth', r'\(config\)#', r'ntp authenticate', 'ntp authenticate',
  'NTP’de <b>kimlik doğrulamayı açar</b>. Bundan sonra cihaz yalnızca doğru anahtarı gösteren sunucunun saatini kabul eder.', None,
  'Tek başına yetmez: anahtarı tanımlayan ve güvenilir ilan eden iki satırla birlikte yazılır.')
E('ntpkey', r'\(config\)#', r'ntp authentication-key (\d+) md5 (\S+)', 'ntp authentication-key N md5 PAROLA',
  '<b>$1 numaralı</b> NTP anahtarını tanımlar; parolası <code>$2</code>. <code>md5</code>, parolanın ağda açık gitmemesi için kullanılan özet yöntemidir. Aynı numara ve aynı parola sunucuda da tanımlı olmalıdır.', None, None)
E('ntptrust', r'\(config\)#', r'ntp trusted-key (\d+)', 'ntp trusted-key N',
  'Tanımladığın anahtarlardan <b>$1 numaralı</b> olanın güvenilir olduğunu bildirir. Bir anahtarı tanımlamak onu kullanıma sokmaz; hangisine güvenileceği ayrıca söylenir.', None, None)
E('showntp', r'[#>]$', r'show ntp status', 'show ntp status',
  'Cihazın saatinin NTP sunucusuyla <b>eşitlenip eşitlenmediğini</b> gösterir.',
  'Clock is synchronized, stratum 2, reference is 192.168.1.5\n\nClock is synchronized   → saat sunucudan alındı\nClock is unsynchronized → henüz alınamadı (bekle ya da sunucuya ping at)\nstratum 2               → asıl saat kaynağına uzaklık; sunucu 1 ise sen 2 olursun', None)
E('showclock', r'[#>]$', r'show clock(?: detail)?', 'show clock [detail]',
  'Cihazın o anki tarih ve saatini gösterir. <code>detail</code> eklenirse saatin <b>kaynağını</b> da yazar: NTP’den mi alındı, elle mi girildi.',
  '10:42:07.123 UTC Tue Nov 17 2026\nTime source is NTP', 'Saatin başındaki <code>*</code> işareti “bu saate güvenme, eşitlenmedi” demektir.')
E('snmp', r'\(config\)#', r'snmp-server community (\S+) (ro|rw)', 'snmp-server community AD ro|rw',
  lambda m, x: 'SNMP’yi açar. SNMP, bir izleme yazılımının cihaza “işlemcin yüzde kaç dolu, şu porttan kaç paket geçti?” diye sorup grafik çizmesini sağlar. <code>%s</code> <b>topluluk adıdır</b> ve parola görevi görür: soran yazılım bu adı bilmelidir. <code>%s</code> = %s' % (
      m.group(1), m.group(2).lower(), 'yalnızca okuma (read-only): bilgi alabilir, ayar değiştiremez.' if m.group(2).lower() == 'ro' else 'okuma ve yazma (read-write): ayar da değiştirebilir; tehlikelidir.'),
  None, 'Topluluk adı ağda şifresiz gider. <code>public</code> ve <code>private</code> gibi herkesin bildiği adları kullanma.')

GRP = 'AAA ve TACACS+'
E('aaanew', r'\(config\)#', r'aaa new-model', 'aaa new-model',
  'Cihazda <b>AAA</b> sistemini açar. AAA üç sorudur: <i>Authentication</i> (kimsin?), <i>Authorization</i> (ne yapabilirsin?), <i>Accounting</i> (ne yaptın?). Bu komutla cihaz, girişleri hatlardaki tek tek parolalarla değil merkezi kurallarla yönetmeye başlar; alttaki <code>aaa …</code> satırları bu komut olmadan kabul edilmez.',
  None, 'Bu komutu yazdığın anda VTY hatları yerel kullanıcı adı sormaya başlar. Önce <code>username … secret …</code> ile bir yedek hesap oluştur, yoksa kendini dışarıda bırakırsın.', GRP)
E('tacacs', r'\(config\)#', r'tacacs-server host ' + IP + r' key (\S+)', 'tacacs-server host IP key ANAHTAR',
  'Kullanıcı hesaplarının tutulduğu <b>TACACS+ sunucusunu</b> tanıtır: adresi <code>$1</code>, ortak anahtar <code>$2</code>. Anahtar, cihaz ile sunucunun birbirini tanıdığı ve aralarındaki konuşmayı şifrelediği paroladır. Hesaplar artık her cihazda ayrı ayrı değil, tek sunucuda durur.',
  None, 'Anahtar sunucuda bu cihaz için girilenle harfi harfine aynı olmalıdır; farklıysa her giriş denemesi reddedilir.')
E('aaaauthn', r'\(config\)#', r'aaa authentication login (\S+) (.+)', 'aaa authentication login LİSTE YÖNTEMLER',
  lambda m, x: 'Girişte kimliğin <b>nereye sorularak</b> doğrulanacağını sırayla tanımlar. <code>%s</code> listenin adıdır (<code>default</code> = her hat için geçerli). Ardından gelen yöntemler sırayla denenir: %s. Sıradaki yönteme yalnızca öncekine <b>ulaşılamazsa</b> geçilir; sunucu “parola yanlış” derse ikinciye bakılmaz.' % (
      m.group(1), ', sonra '.join({'group tacacs+': 'önce TACACS+ sunucusu (<code>group tacacs+</code>)', 'group radius': 'RADIUS sunucusu', 'local': 'cihazın kendi kullanıcı listesi (<code>local</code>)',
                                   'enable': 'enable parolası', 'none': 'parolasız'}.get(t, c(t)) for t in re.findall(r'group \S+|\S+', m.group(2)))),
  None, 'Sona <code>local</code> yazmak sigortadır: sunucu çöktüğünde ya da ağ kesildiğinde cihaza yerel hesapla girebilirsin.')
E('aaaauthz', r'\(config\)#', r'aaa authorization exec (\S+) (.+)', 'aaa authorization exec LİSTE YÖNTEMLER',
  'Giriş yapan kullanıcının <b>hangi yetkiyle</b> komut satırına düşeceğini sunucuya sordurur (doğrudan <code>#</code> moduna mı, yoksa <code>&gt;</code> moduna mı). Kimlik doğrulama “içeri girebilir mi?”, yetkilendirme “girince ne yapabilir?” sorusudur.', None, None)
E('aaaacct', r'\(config\)#', r'aaa accounting exec (\S+) start-stop (.+)', 'aaa accounting exec LİSTE start-stop group tacacs+',
  'Her oturumun <b>kaydını</b> sunucuya gönderir: <code>start-stop</code> = kullanıcı girdiğinde bir kayıt, çıktığında bir kayıt. Böylece “bu cihaza kim, ne zaman girdi, ne kadar kaldı?” sorusu sunucudan cevaplanır.', None,
  'PT’nin bazı cihaz ve sürümlerinde <code>accounting</code> komutu desteklenmez; hata alırsan bu satırı atla, laboratuvarın geri kalanı etkilenmez.')
E('showtacacs', r'[#>]$', r'show tacacs', 'show tacacs',
  'Tanımlı TACACS+ sunucusunu ve onunla yapılan konuşmanın sayaçlarını gösterir: kaç bağlantı açıldı, kaç paket gitti ve geldi. Sayaçlar artıyorsa cihaz sunucuya ulaşıyordur.',
  'Tacacs+ Server            :  192.168.1.5/49\n              Socket opens:          3\n            Total Packets Sent:          6\n            Total Packets Recv:          6', None)

GRP = 'IPv6'
E('v6routing', r'\(config\)#', r'ipv6 unicast-routing', 'ipv6 unicast-routing',
  'Router’da <b>IPv6 yönlendirmeyi açar</b>. Bu komut yokken arayüzlere IPv6 adresi verebilirsin ama router IPv6 paketlerini bir arayüzden diğerine geçirmez ve bilgisayarlara “ağ geçidiniz benim” duyurusunu (RA) yapmaz. IPv4 yönlendirme fabrikadan açık gelir, IPv6 gelmez.', None,
  'IPv6 laboratuvarlarında ilk yazılacak komuttur; unutulduğunda aynı ağdaki ping çalışır, ağlar arası ping çalışmaz.', GRP)
E('v6ll', r'\(config-(?:sub)?if', r'ipv6 address (fe80::[0-9a-f:]*) link-local', 'ipv6 address fe80::N link-local',
  'Arayüzün <b>yerel bağlantı (link-local)</b> adresini elle <code>$1</code> yapar. Her IPv6 arayüzünün <code>fe80</code> ile başlayan, yalnızca o kabloda geçerli bir adresi vardır; router’lar birbirini ve bilgisayarlar ağ geçidini bu adresle tanır. Kendiliğinden oluşan uzun adres yerine kısa ve akılda kalan bir adres (<code>fe80::1</code>) vermek, çıktıları okumayı kolaylaştırır.', None,
  'Sondaki <code>link-local</code> sözcüğü unutulursa komut reddedilir. Aynı yerel adresi farklı kablolardaki arayüzlerde yeniden kullanabilirsin; aynı kabloda iki cihaza veremezsin.')
E('v6eui', r'\(config-(?:sub)?if', r'ipv6 address ([0-9a-f:]+)/(\d+) eui-64', 'ipv6 address ÖNEK/64 eui-64',
  'Arayüze IPv6 adresini <b>yarı otomatik</b> verir: ağ kısmını (<code>$1</code>, ilk $2 bit) sen yazarsın, cihaz kısmını router kendi MAC adresinden üretir (EUI-64). Böylece her arayüze elle benzersiz numara düşünmen gerekmez.',
  ('Sonuç', '$D# show ipv6 interface brief\nGigabitEthernet0/0         [up/up]\n    FE80::260:5CFF:FE12:3A01\n    2001:DB8:1:0:260:5CFF:FE12:3A01      ← son yarı MAC’ten türedi (ortasında FF:FE)'), None)
E('v6addr', r'\(config-(?:sub)?if', r'ipv6 address ([0-9a-f:]+)/(\d+)', 'ipv6 address ADRES/ÖNEK',
  'Arayüze <code>$1</code> IPv6 adresini verir. Eğik çizgiden sonraki <code>$2</code> önek uzunluğudur ve IPv4’teki alt ağ maskesinin işini görür: adresin ilk $2 biti ağı, kalanı cihazı gösterir. <code>::</code>, “aradaki sıfır grupları” demektir ve bir adreste yalnızca bir kez kullanılabilir.',
  ('Kontrol', '$D# show ipv6 interface brief\nGigabitEthernet0/0         [up/up]\n    FE80::1\n    $1'),
  'IPv6’da maske ayrı yazılmaz, adrese <code>/$2</code> olarak yapıştırılır. Arayüzü <code>no shutdown</code> ile açmayı unutma.')
E('v6route', r'\(config\)#', r'ipv6 route (\S+) (\S+)', 'ipv6 route HEDEF/ÖNEK SONRAKİ-DURAK',
  lambda m, x: ('IPv6 <b>varsayılan rotasıdır</b>: <code>::/0</code> “bütün IPv6 adresleri” demektir (IPv4’teki 0.0.0.0 0.0.0.0’ın karşılığı). Tabloda yeri olmayan her paket <code>%s</code> adresine yollanır.' % m.group(2)) if m.group(1) == '::/0'
  else ('IPv6 için statik rota yazar: “<code>%s</code> ağına gidecek paketleri <code>%s</code> adresindeki komşu router’a ver.” IPv4’teki <code>ip route</code> ile aynı mantıktır; tek fark maskenin ayrı yazılmayıp hedefe <code>/önek</code> olarak eklenmesidir.' % (m.group(1), m.group(2))),
  ('Kontrol', '$D# show ipv6 route\nS   $1 [1/0]\n     via $2'),
  'Dönüş yolunu karşı router’a da yazmalısın. Önce <code>ipv6 unicast-routing</code> açık olmalıdır.')
E('v6ospfif', r'\(config-(?:sub)?if', r'ipv6 ospf (\d+) area (\d+)', 'ipv6 ospf SÜREÇ area N',
  'IPv6 OSPF’i (OSPFv3) <b>doğrudan bu arayüzde</b> açar: arayüz $1 numaralı sürece ve <b>alan $2</b> içine girer, üzerindeki IPv6 ağı duyurulur. IPv4 OSPF’ten farkı budur: orada <code>network</code> satırıyla ağ tarif edilir, burada OSPF’i istediğin her arayüzün içine tek tek yazılır.', None,
  'Bir arayüzü atlarsan o ağ duyurulmaz. Hattın iki ucunda alan numarası aynı olmalıdır.')
E('v6routerospf', r'\(config', r'ipv6 router ospf (\d+)', 'ipv6 router ospf SÜREÇ',
  'IPv6 OSPF (OSPFv3) sürecinin ayar moduna girer; satır başı <code>(config-rtr)#</code> olur. Burada en çok <code>router-id</code> verilir: OSPFv3 kimlik olarak yine IPv4 biçiminde bir numara ister ve router’da hiç IPv4 adresi yoksa numarayı kendisi bulamaz.', None, None)
E('showv6intbr', r'[#>]$', r'show ipv6 interface brief', 'show ipv6 interface brief',
  'Bütün arayüzleri IPv6 adresleriyle özetler. Her arayüzün altında iki adres görürsün: <code>FE80</code> ile başlayan yerel bağlantı adresi ve senin verdiğin küresel adres. Köşeli parantez arayüzün durumudur.',
  'GigabitEthernet0/0         [up/up]\n    FE80::1\n    2001:DB8:1::1\nGigabitEthernet0/1         [administratively down/down]\n    unassigned', None)
E('showv6nei', r'[#>]$', r'show ipv6 neighbors', 'show ipv6 neighbors',
  'IPv6 komşu tablosunu gösterir: aynı ağdaki cihazların IPv6 adresi ve MAC adresi eşleşmeleri. IPv4’teki ARP tablosunun IPv6 karşılığıdır (IPv6’da ARP yoktur; bu işi Komşu Keşfi, NDP yapar).',
  'IPv6 Address                              Age Link-layer Addr State Interface\n2001:DB8:1::10                              0 0060.5C12.3A01  REACH Gig0/0', None)
E('showv6ospfnei', r'[#>]$', r'show ipv6 ospf neighbor', 'show ipv6 ospf neighbor',
  'IPv6 OSPF (OSPFv3) komşularını listeler. Okuması IPv4’tekiyle aynıdır: komşu <code>Neighbor ID</code> sütununda router-id’siyle görünür ve durumun <code>FULL</code> olması gerekir.',
  'Neighbor ID     Pri   State           Dead Time   Interface ID    Interface\n2.2.2.2           1   FULL/DR         00:00:36    2               GigabitEthernet0/1', None)
E('showv6route', r'[#>]$', r'show ipv6 route(?: (ospf|static|connected))?', 'show ipv6 route',
  lambda m, x: 'IPv6 yönlendirme tablosunu gösterir%s. Harfler IPv4’tekiyle aynı anlamdadır: <code>C</code> doğrudan bağlı ağ, <code>L</code> arayüzün kendi adresi, <code>S</code> statik rota, <code>O</code> OSPF ile öğrenilen ağ.' % (
      (' (yalnızca <code>%s</code> rotaları)' % m.group(1)) if m.group(1) else ''),
  lambda m, x: 'S   2001:DB8:2::/64 [1/0]\n     via 2001:DB8:12::2        ← elle yazdığın rota; sonraki durak R2' if m.group(1) == 'static' else
  'C   2001:DB8:1::/64 [0/0]\n     via GigabitEthernet0/0, directly connected\nO   2001:DB8:2::/64 [110/65]\n     via FE80::2, Serial0/0/0        ← sonraki durak komşunun fe80 adresidir', None)

GRP = 'GRE tüneli ve IPsec VPN'
E('seclic', r'\(config\)#', r'license boot module (\S+) technology-package securityk9', 'license boot module c2900 technology-package securityk9',
  'Router’ın <b>güvenlik paketini</b> açar. 2911 gibi router’larda <code>crypto</code> ile başlayan IPsec komutları bu paket açılmadan kabul edilmez. <code>c2900</code> router ailesinin adıdır, <code>securityk9</code> ise paketin adıdır.',
  None, 'Sözleşme sorusuna <code>yes</code> yaz. Paket, ayarı kaydedip router’ı yeniden başlatınca açılır; <code>show version</code> çıktısının sonunda <code>security</code> satırında <code>securityk9</code> görünür.', GRP)
E('tunsrc', r'\(config-if', r'tunnel source (\S+)', 'tunnel source ARAYÜZ',
  'Tünelin <b>bu uçtaki çıkış noktasını</b> belirler: tünele giren paketler <code>$1</code> arayüzünün adresi kaynak gösterilerek internete çıkar. Bu, router’ın internete bakan arayüzüdür.', None, None, GRP)
E('tundst', r'\(config-if', r'tunnel destination ' + IP, 'tunnel destination IP',
  'Tünelin <b>karşı ucunu</b> belirler: <code>$1</code>, öteki router’ın internete bakan (genel) adresidir. Router tünele giren her paketi bir zarfa koyar, zarfın üstüne bu adresi yazar ve internete yollar; karşı uç zarfı açıp içindeki asıl paketi kendi ağına verir.',
  ('Kontrol', '$D# show interface tunnel0\nTunnel0 is up, line protocol is up (connected)\n  Tunnel source 100.0.0.1 (GigabitEthernet0/0), destination $1'),
  'Buraya karşı router’ın iç ağ adresi ya da tünel adresi yazılmaz. Bu adrese internet üzerinden ping atılamıyorsa tünel açılmaz.')
E('isakmppol', r'\(config\)#', r'crypto isakmp policy (\d+)', 'crypto isakmp policy N',
  'IPsec VPN’in <b>birinci aşamasının</b> (iki router’ın birbirini tanıyıp güvenli bir görüşme kanalı açması) kurallarını yazmaya başlar. <code>$1</code> politikanın sıra numarasıdır; birden çok politika varsa küçük numaralı önce denenir. Altına şifreleme, özet, doğrulama, grup ve süre yazılır.', None,
  'Şifreleme, özet, doğrulama ve grup iki router’da aynı olmalıdır; biri bile farklıysa birinci aşama kurulamaz. Süre farklıysa kısa olan geçerli olur.')
E('isaenc', r'\(config-isakmp\)#', r'encryption (.+)', 'encryption aes 256',
  'Görüşme kanalının <b>hangi şifreleme yöntemiyle</b> korunacağını seçer: <code>$1</code>. AES bugünün standart şifresidir; yanındaki sayı anahtar uzunluğudur (bit), büyüdükçe kırılması zorlaşır.', None, None)
E('isahash', r'\(config-isakmp\)#', r'hash (\S+)', 'hash sha',
  'Mesajların yolda <b>değiştirilmediğini</b> kanıtlayan özet yöntemini seçer: <code>$1</code>. Gönderen mesajın özetini ekler, alan yeniden hesaplar; iki özet tutmuyorsa mesajla oynanmıştır.', None, None)
E('isaauth', r'\(config-isakmp\)#', r'authentication pre-share', 'authentication pre-share',
  'İki router’ın birbirine kimliğini <b>önceden paylaşılmış ortak bir parolayla</b> kanıtlayacağını söyler. Parolanın kendisi ayrı bir komutla (<code>crypto isakmp key …</code>) verilir.', None, None)
E('isagroup', r'\(config-isakmp\)#', r'group (\d+)', 'group N',
  'Diffie-Hellman grubunu <b>$1</b> yapar. Diffie-Hellman, iki router’ın şifreleme anahtarını hiç ağdan göndermeden, herkesin dinleyebildiği bir hat üzerinden ortaklaşa üretmesini sağlayan yöntemdir. Grup numarası büyüdükçe hesap güçlenir.', None, None)
E('isalife', r'\(config-isakmp\)#', r'lifetime (\d+)', 'lifetime SANİYE',
  lambda m, x: 'Üretilen anahtarın <b>kaç saniye geçerli</b> olacağını belirler: %s saniye%s. Süre dolunca iki router kendiliğinden yeni anahtar üretir; böylece bir anahtar ele geçse bile uzun süre işe yaramaz.' % (
      m.group(1), ' (24 saat)' if m.group(1) == '86400' else ''), None, None)
E('isakey', r'\(config\)#', r'crypto isakmp key (\S+) address ' + IP, 'crypto isakmp key PAROLA address KARŞI-IP',
  'Ortak parolayı verir: “<code>$2</code> adresindeki router ile konuşurken parolamız <code>$1</code>.” İki router bu parolayla birbirinin gerçekten doğru cihaz olduğundan emin olur.', None,
  'Parola iki router’da harfi harfine aynı olmalıdır; adres ise her router’da <b>karşı tarafın</b> genel adresidir.')
E('tset', r'\(config\)#', r'crypto ipsec transform-set (\S+) (.+)', 'crypto ipsec transform-set AD YÖNTEMLER',
  'VPN’in <b>ikinci aşamasında</b>, yani asıl kullanıcı verisinin nasıl korunacağını tanımlayan bir paket oluşturur ve ona <code>$1</code> adını verir. İçindeki <code>$2</code>: <code>esp-aes</code> veriyi şifreler, <code>esp-sha-hmac</code> verinin değişmediğini doğrular.', None,
  'İki router’daki yöntemler aynı olmalıdır; ad farklı olabilir.')
E('cmap', r'\(config\)#', r'crypto map (\S+) (\d+) ipsec-isakmp', 'crypto map AD SIRA ipsec-isakmp',
  'VPN’in parçalarını <b>tek kuralda birleştiren</b> haritayı (<code>$1</code>) oluşturur ve içine girer. Harita üç soruyu cevaplar: hangi trafik şifrelenecek (<code>match address</code>), kime gönderilecek (<code>set peer</code>), nasıl şifrelenecek (<code>set transform-set</code>).',
  '% NOTE: This new crypto map will remain disabled until a peer\n        and a valid access list have been configured.', 'Çıkan not hata değildir; “alttaki satırları yazana kadar çalışmam” demektir.')
E('cmapmatch', r'\(config-crypto-map\)#', r'match address (\S+)', 'match address ACL',
  '<b>Hangi trafiğin şifreleneceğini</b> <code>$1</code> numaralı erişim listesine bağlar. Listede <code>permit</code> ile tanımlanan trafik tünele girer; gerisi şifrelenmeden normal yoldan gider. Bu listeye “ilginç trafik” denir.', None,
  'İki router’daki listeler birbirinin <b>aynadaki görüntüsü</b> olmalıdır: birinde kaynak A hedef B ise diğerinde kaynak B hedef A.')
E('cmappeer', r'\(config-crypto-map\)#', r'set peer ' + IP, 'set peer KARŞI-IP',
  'Şifrelenen trafiğin <b>gönderileceği karşı router’ı</b> belirler: <code>$1</code>, öteki şubenin internete bakan adresidir.', None, None)
E('cmapts', r'\(config-crypto-map\)#', r'set transform-set (\S+)', 'set transform-set AD',
  'Bu VPN’de verinin <b>hangi yöntem paketiyle</b> korunacağını seçer: daha önce tanımladığın <code>$1</code>.', None, 'Ad, <code>crypto ipsec transform-set</code> satırındakiyle harfi harfine aynı olmalıdır.')
E('cmapif', r'\(config-if', r'crypto map (\S+)', 'crypto map AD  (arayüzde)',
  '<code>$1</code> haritasını bu arayüze <b>uygular</b>; VPN ancak şimdi devreye girer. Harita internete bakan arayüze konur: router buradan çıkan her pakete bakar, “ilginç trafik” listesine uyanı şifreleyip karşı router’a yollar.',
  '*Jan  3 07:16:26.785: %CRYPTO-6-ISAKMP_ON_OFF: ISAKMP is ON', 'Haritayı iç ağa bakan arayüze koyarsan hiçbir şey şifrelenmez.')
E('showisakmp', r'[#>]$', r'show crypto isakmp sa', 'show crypto isakmp sa',
  'VPN’in birinci aşamasının (iki router arasındaki güvenli görüşme kanalı) <b>kurulup kurulmadığını</b> gösterir.',
  'dst             src             state          conn-id slot status\n200.0.0.1       100.0.0.1       QM_IDLE           1001    0 ACTIVE\n\nQM_IDLE + ACTIVE → birinci aşama tamam, tünel hazır',
  'Tablo boşsa henüz ilginç trafik geçmemiştir: tünel, ilk paket gelince kurulur. Bir iç ağdan diğerine ping at ve yeniden bak (ilk birkaç ping kaybolabilir).')
E('showcmap', r'[#>]$', r'show crypto map', 'show crypto map',
  'Haritanın içeriğini tek ekranda gösterir: karşı router, şifrelenecek trafiği seçen liste, kullanılan yöntem paketi ve haritanın uygulandığı arayüz. Yazım hatası ararken iki router’ın çıktısını yan yana koyarsın.',
  'Crypto Map VPNMAP 10 ipsec-isakmp\n        Peer = 200.0.0.1\n        Extended IP access list 110\n        Transform sets={ VPNSET, }\n        Interfaces using crypto map VPNMAP:\n                GigabitEthernet0/0', None)

GRP = 'ASA güvenlik duvarı'
E('webvpn', r'\(config', r'webvpn', 'webvpn',
  'ASA’da <b>SSL VPN</b> ayar moduna girer; satır başı <code>(config-webvpn)#</code> olur. SSL VPN, uzaktaki kullanıcının hiçbir program kurmadan yalnızca web tarayıcısıyla (https) şirket ağına bağlanmasını sağlar.', None, None, GRP)
E('webvpnen', r'\(config-webvpn\)#', r'enable (\S+)', 'enable ARAYÜZ-ADI',
  'SSL VPN giriş sayfasını <code>$1</code> adlı arayüzde <b>yayına açar</b>. <code>outside</code>, ASA’nın internete bakan arayüzünün adıdır; kullanıcılar tarayıcıya ASA’nın o arayüzdeki adresini <code>https://</code> ile yazarak giriş sayfasına ulaşır.',
  'INFO: WebVPN and DTLS are enabled on \'$1\'.',
  'Buradaki <code>enable</code>, router’da yetkili moda geçiren <code>enable</code> ile aynı komut değildir; yalnızca yazılışı aynıdır.')

GRP = 'Genel kalıplar'
E('no', None, r'no (.+)', 'no KOMUT',
  'Başındaki <code>no</code>, arkasından gelen ayarı <b>kaldırır ya da kapatır</b>: burada <code>$1</code> geri alınıyor. IOS’ta tek bir ayar satırını silen ayrı bir komut yoktur; bir satırı silmek için aynı satırı başına <code>no</code> koyarak yazarsın.',
  None, None, GRP)
