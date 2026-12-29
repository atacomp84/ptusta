# -*- coding: utf-8 -*-
"""Sözlük 1: temel komutlar, kaydetme, parolalar, arayüzler, PC komutları."""
from gloss_core import *

# ───────────────────────── Mod geçişleri ─────────────────────────
GRP = 'Mod geçişleri ve temel ayarlar'
E('enable', r'>$', r'(?:enable|en)', 'enable',
  'Kullanıcı modundan (<code>&gt;</code>) yetkili moda (<code>#</code>) geçirir. Kullanıcı modunda yalnızca birkaç bakma komutu çalışır; ayar görmek, kaydetmek ve yapılandırmaya girmek için önce bu komut gerekir.',
  'Router> enable\nRouter#            ← satır başı > iken # oldu',
  'Cihazda <code>enable secret</code> tanımlıysa <code>Password:</code> sorar. Parolayı yazarken ekranda hiçbir şey görünmez (yıldız bile çıkmaz); yazıldıktan sonra Enter’a basılır.', GRP)
E('conft', r'#$', r'(?:configure terminal|conf t)', 'configure terminal',
  'Yetkili moddan <b>genel yapılandırma moduna</b> girer; satır başı <code>(config)#</code> olur. Cihazın ayarını değiştiren her komut (ad, parola, arayüz, VLAN, rota) bu moddan ya da onun alt modlarından yazılır. “terminal”, ayarları klavyeden gireceğim demektir.',
  '$D# configure terminal\nEnter configuration commands, one per line.  End with CNTL/Z.\n$D(config)#',
  '<code>Router&gt;</code> modunda yazılırsa <code>% Invalid input</code> hatası gelir: önce <code>enable</code>.')
E('exit', None, r'exit', 'exit',
  lambda m, x: 'Bir üst moda çıkar: <code>%s</code> modundan %s döner%s. Başka bir arayüze ya da başka bir konuya geçmeden önce kullanılır.' % (
      x['mode'], PARENT.get(x['mode'], ('bir üst moda', ''))[0],
      (' (satır başı <code>%s</code> olur)' % PARENT[x['mode']][1]) if PARENT.get(x['mode'], ('', ''))[1] else ''),
  None,
  '<code>exit</code> yalnızca bir basamak çıkar. En alttan doğrudan <code>#</code> moduna <code>end</code> ile dönülür.')
E('end', None, r'end', 'end',
  'Hangi alt modda olunursa olunsun, tek seferde yetkili moda (<code>#</code>) döndürür. <code>show …</code> ve <code>copy …</code> komutları <code>#</code> modunda çalıştığı için yapılandırma bitince yazılır. Klavyeden <b>Ctrl+Z</b> aynı işi yapar.',
  '$D(config-if)# end\n$D#\n%SYS-5-CONFIG_I: Configured from console by console',
  'Çıkan <code>%SYS-5-CONFIG_I</code> satırı hata değildir; “yapılandırma konsoldan değiştirildi” bilgisidir.')
E('hostname', r'\(config\)#', r'hostname (\S+)', 'hostname AD',
  'Cihazın adını <code>$1</code> yapar. Etkisi hemen görülür: satır başındaki ad değişir. Ad boşluk içeremez. Birden çok cihazla çalışırken hangi pencerenin hangi cihaz olduğu satır başından anlaşılır; bu yüzden her cihazda ilk verilen ayardır.',
  'Router(config)# hostname $1\n$1(config)#          ← ad anında değişti',
  'PT’de cihazın altında görünen etiket (Display Name) ayrı bir şeydir; <code>hostname</code> onu değiştirmez. Karışmaması için ikisine aynı ad verilir.')
E('enasec', r'\(config\)#', r'enable secret (\S+)', 'enable secret PAROLA',
  'Yetkili moda (<code>#</code>) geçişe parola koyar. Bundan sonra <code>enable</code> yazan herkese <code>Password:</code> sorulur; doğru cevap <code>$1</code>. “secret”, parolayı yapılandırma dosyasında okunamayan bir özet olarak saklar; kimse dosyaya bakıp parolayı öğrenemez.',
  ('Denemek için', '$D# disable\n$D> enable\nPassword:                 ← $1 yaz; yazdığın görünmez\n$D#\n\nshow running-config içinde:\nenable secret 5 $$1$$mERr$$KQobtuGxUNQnDmBNigWt80'),
  'Parola büyük/küçük harfe duyarlıdır. Eski <code>enable password</code> komutu parolayı düz yazıyla saklar; bu yüzden kullanılmaz.')
E('svcpw', r'\(config\)#', r'service password-encryption', 'service password-encryption',
  'Yapılandırma dosyasında <b>düz yazıyla duran</b> parolaları (konsol ve VTY hatlarındaki <code>password …</code>) karıştırarak gösterir. Amaç, ekrana ya da çıktıya bakan birinin parolayı okuyamamasıdır. <code>enable secret</code> zaten gizli saklandığı için ona etkisi yoktur.',
  ('show running-config’te', 'önce :  password Konsol123\nsonra:  password 7 080A43401A1609464058'),
  'Bu “tip 7” karıştırma zayıftır, internetteki araçlarla geri çözülür; yalnızca göz ucuyla okunmayı önler. Asıl koruma <code>secret</code> kullanmaktır.')
E('banner', r'\(config\)#', r'banner motd\s+(\S)\s*(.*?)\s*\1?', 'banner motd #MESAJ#',
  'MOTD = <i>Message Of The Day</i> (günün mesajı). Cihaza bağlanan herkese, <b>parola sorulmadan önce</b> gösterilecek uyarı yazısını ayarlar. Yazımı: <code>banner motd</code> + ayırıcı karakter + mesaj + aynı ayırıcı karakter. Buradaki ayırıcı <code>$1</code>: ilki “mesaj başlıyor”, ikincisi “mesaj bitti” demektir; mesajın kendisi “$2”.',
  ('Denemek için', '$D(config)# end\n$D# exit\n\nPress RETURN to get started.\n\n$2\n\n$D>'),
  'Ayırıcı karakter mesajın içinde geçerse mesaj orada kesilir; o zaman başka bir karakter seç (ör. <code>banner motd $$Bakim 22:00#da$$</code>). Türkçe harfler (ş, ı, ğ) bazı ekranlarda bozuk çıkar, bu yüzden örnekte kullanılmadı. Bu yazı hukuki uyarıdır: “Hoş geldiniz” yazılmaz.')
E('nodomlookup', r'\(config\)#', r'no ip domain-lookup', 'no ip domain-lookup',
  'Yanlış yazılmış bir kelimeyi cihazın “bu bir bilgisayar adı olmalı” diye DNS’te aramasını kapatır. Bu komut yokken yazım hatası yaptığında cihaz saniyelerce <code>Translating "…"...domain server (255.255.255.255)</code> diye bekler.',
  None, None)

# ───────────────────────── Kaydetme ve dosyalar ─────────────────────────
GRP = 'Kaydetme, yapılandırma dosyaları ve sıfırlama'
E('copyrs', r'#$', r'(?:copy running-config startup-config|copy run start)', 'copy running-config startup-config',
  'Yapılan ayarları <b>kalıcı</b> hâle getirir. Komutun okunuşu “<code>copy</code> KAYNAK HEDEF”tir: <code>running-config</code> (şu an çalışan ayarlar, RAM’de durur, elektrik gidince silinir) dosyasını <code>startup-config</code> (cihaz açılırken okunan ayarlar, NVRAM’de durur, silinmez) üzerine kopyalar.',
  '$D# copy running-config startup-config\nDestination filename [startup-config]?      ← bir şey yazma, Enter’a bas\nBuilding configuration...\n[OK]',
  'Bu komutu yazmadan cihazı kapatıp açarsan ad, parola, IP, her şey gider ve cihaz <code>Router&gt;</code> olarak açılır. <code>Destination filename</code> sorusuna başka bir ad yazarsan ayarlar o adla flash’a kaydedilir, açılışta okunmaz.', GRP)
E('write', r'#$', r'(?:write memory|write|wr)', 'write memory',
  '<code>copy running-config startup-config</code> ile aynı işi yapar: çalışan ayarları (RAM) kalıcı belleğe (NVRAM) yazar. Soru sormadan kaydettiği için daha hızlıdır; ASA güvenlik duvarında kaydetmenin alışılmış yolu budur.',
  '$D# write\nBuilding configuration...\n[OK]', None)
E('showrun', r'#$', r'(?:show running-config|sh run)', 'show running-config',
  'Cihazın <b>şu anda çalıştığı</b> ayarların tamamını gösterir (RAM’deki dosya). Yazılan her yapılandırma komutu anında bu dosyaya girer; yani “komutum yerine ulaştı mı?” sorusunun cevabı buradadır. Çıktı uzundur: <code>--More--</code> yazısında Space bir sayfa, Enter bir satır ilerletir, <code>q</code> çıkar.',
  '$D# show running-config\nBuilding configuration...\nhostname R2\nenable secret 5 $$1$$mERr$$T/tSIU8dRT7GDZI6P755s0\ninterface GigabitEthernet0/0\n ip address 192.168.1.1 255.255.255.0\n duplex auto\n --More--',
  'Burada görünen ayar, kaydedilmiş olan demek değildir. Kayıtlı olanı <code>show startup-config</code> gösterir; ikisi farklıysa kaydetmemişsin demektir.')
E('showstart', r'#$', r'(?:show startup-config|sh start)', 'show startup-config',
  'Kalıcı bellekte (NVRAM) <b>kayıtlı duran</b> ayarları gösterir; cihaz bir sonraki açılışta bunları okuyacaktır. <code>show running-config</code> ile karşılaştırırsan kaydetmediğin değişiklikleri görürsün.',
  ('Hiç kaydetmediysen', '$D# show startup-config\nstartup-config is not present'), None)
E('include', r'#$', r'(?:sh|show) (.+?) \| include (.+)', 'show … | include KELİME',
  '<code>|</code> (boru) işareti, soldaki komutun çıktısını sağdaki süzgece verir. <code>include $2</code>, yalnızca içinde “$2” geçen satırları gösterir; yüzlerce satırlık çıktıda aranan bilgi tek satırda bulunur. Buradaki sol taraf <code>show $1</code> çıktısıdır.',
  None, 'Süzgeç büyük/küçük harfe duyarlıdır: <code>include Hostname</code> hiçbir şey göstermez.')
E('doshow', r'\(config', r'do (.+)', 'do KOMUT',
  'Yapılandırma modundan çıkmadan <code>#</code> modunun bir komutunu çalıştırır. Burada <code>$1</code> komutu, <code>end</code> yazıp geri dönme zahmeti olmadan çalışır. Ayar yaparken “oldu mu?” diye bakmanın en hızlı yoludur.',
  None, '<code>do</code> yalnızca yapılandırma modlarında gerekir; <code>#</code> modunda başına <code>do</code> yazılmaz.')
E('showver', r'[#>]$', r'show version', 'show version',
  'Cihazın kimlik kartını gösterir: IOS yazılım sürümü, cihazın modeli, ne kadar süredir açık olduğu (<code>uptime</code>), bellek miktarı ve kaç arayüzü olduğu. Bir komutun neden çalışmadığını araştırırken “bu cihaz ve sürüm bunu destekliyor mu?” sorusuna buradan bakılır.',
  'Cisco IOS Software, C2900 Software, Version 15.1(4)M4\nR2 uptime is 12 minutes\n3 Gigabit Ethernet interfaces', None)
E('erase', r'#$', r'erase startup-config', 'erase startup-config',
  'Kalıcı bellekteki kayıtlı ayar dosyasını siler. Cihaz o an çalışmaya devam eder (çalışan ayarlar RAM’dedir); ama bir sonraki açılışta okuyacak dosya kalmadığı için fabrika ayarlarıyla açılır. Tek başına bir şey değiştirmez, ardından <code>reload</code> gerekir.',
  '$D# erase startup-config\nErasing the nvram filesystem will remove all configuration files! Continue? [confirm]   ← Enter\n[OK]', 'Geri alınamaz. Switch’te VLAN’lar bu dosyada değil <code>vlan.dat</code> içinde durur; onları ayrıca silmen gerekir.')
E('delvlan', r'#$', r'delete (?:flash:)?vlan\.dat', 'delete vlan.dat',
  'Switch’in VLAN listesini tuttuğu <code>vlan.dat</code> dosyasını flash bellekten siler. VLAN’lar <code>startup-config</code> içinde durmadığı için, switch’i gerçekten sıfırlamak istiyorsan <code>erase startup-config</code> yetmez; bu dosya da silinmelidir.',
  '$D# delete vlan.dat\nDelete filename [vlan.dat]?          ← Enter\nDelete flash:/vlan.dat? [confirm]     ← Enter', 'Sorularda yalnızca Enter’a basılır; bir ad yazılırsa cihaz o adlı dosyayı silmeye çalışır.')
E('reload', r'#$', r'reload', 'reload',
  'Cihazı yeniden başlatır (fişi çekip takmak gibi). Açılırken <code>startup-config</code> okunur; onu sildiysen cihaz fabrika ayarlarıyla açılır. Kaydedilmemiş değişiklikler bu komutla gider.',
  '$D# reload\nSystem configuration has been modified. Save? [yes/no]: no     ← sıfırlıyorsan no\nProceed with reload? [confirm]                              ← Enter', 'Sıfırlama yaparken <code>Save?</code> sorusuna <code>yes</code> denirse silinen ayarlar yeniden kaydedilmiş olur.')
E('copytftp', r'#$', r'copy running-config tftp', 'copy running-config tftp',
  'Çalışan ayarların bir kopyasını ağdaki TFTP sunucusuna yedekler. Yine “<code>copy</code> KAYNAK HEDEF”: kaynak cihazdaki ayarlar, hedef sunucu. Komuttan sonra cihaz iki şey sorar: sunucunun IP adresi ve dosyanın adı.',
  '$D# copy running-config tftp\nAddress or name of remote host []? 192.168.1.5\nDestination filename [R1-confg]?       ← Enter\n!!\n[OK - 1024 bytes]', 'Önce sunucuya <code>ping</code> at; ulaşamıyorsan yedek <code>%Error opening tftp</code> ile biter. Sunucuda TFTP servisi açık (On) olmalıdır.')
E('tftpcopy', r'#$', r'copy tftp running-config', 'copy tftp running-config',
  'Yedeği geri yükler: TFTP sunucusundaki ayar dosyasını alıp çalışan ayarların <b>üzerine ekler</b>. Sunucunun adresini ve dosya adını sorar.',
  None, 'Bu işlem mevcut ayarları silip yerine koymaz, birleştirir: yedekte olmayan satırlar cihazda kalır. Arayüzler yedekte <code>shutdown</code> görünüyorsa geri yüklemeden sonra <code>no shutdown</code> gerekebilir.')

# ───────────────────────── Hat parolaları ─────────────────────────
GRP = 'Konsol, uzaktan erişim ve parolalar'
E('linecon', r'\(config', r'line console (\d+)', 'line console 0',
  'Cihazın arkasındaki <b>konsol portunun</b> (mavi kabloyla bağlanılan fiziksel giriş) ayarlarına girer; satır başı <code>(config-line)#</code> olur. Tek konsol portu olduğu için numarası her zaman <code>0</code>’dır. Altına yazılan <code>password</code> ve <code>login</code>, cihazın başına gelen kişiye parola sordurur.',
  None, None, GRP)
E('linevty', r'\(config', r'line vty (\d+) (\d+)', 'line vty 0 15',
  lambda m, x: 'Uzaktan bağlantı (Telnet/SSH) için kullanılan <b>sanal hatların</b> ayarlarına girer. VTY = Virtual TeleType. <code>%s %s</code>, %s numaradan %s numaraya kadar olan hatların hepsi demektir: aynı anda %d kişi bağlanabilir ve altına yazılan ayar hepsine uygulanır.' % (
      m.group(1), m.group(2), m.group(1), m.group(2), int(m.group(2)) - int(m.group(1)) + 1),
  None, 'Switch’lerde 16 hat (0–15), router’larda genellikle 5 hat (0–4) vardır. Yalnızca <code>0 4</code> ayarlarsan switch’in 5–15 arası hatları parolasız kalır.')
E('linepw', r'\(config-line\)#', r'password (\S+)', 'password PAROLA',
  'Bulunulan hattın (konsol ya da VTY) giriş parolasını <code>$1</code> yapar. Tek başına yetmez: parolanın sorulması için aynı hatta <code>login</code> komutu da yazılmalıdır.',
  None, 'Bu parola yapılandırmada düz yazıyla görünür (<code>password $1</code>); gizlemek için <code>service password-encryption</code> kullanılır.')
E('loginlocal', r'\(config-line\)#', r'login local', 'login local',
  'Bu hattan bağlanana <b>kullanıcı adı ve parola</b> sordurur; cevabı cihazın kendi içindeki kullanıcı listesinde (<code>username … secret …</code> ile oluşturulan) arar. “local” = cihazın kendi listesi. SSH bunu zorunlu kılar, çünkü SSH kullanıcı adı olmadan çalışmaz.',
  'Username: admin\nPassword:', 'Önce <code>username</code> komutuyla en az bir kullanıcı oluşturulmalıdır; yoksa cihaza kimse giremez.')
E('loginauth', r'\(config-line\)#', r'login authentication (\S+)', 'login authentication LİSTE',
  'Bu hattan girişte, <code>aaa authentication login $1 …</code> komutuyla tanımlanan kimlik doğrulama listesini kullandırır. Yani “kimi, nereye sorarak içeri alayım?” sorusunun cevabını AAA’ya bırakır.', None, None)
E('login', r'\(config-line\)#', r'login', 'login',
  'Bu hattan bağlanan kişiye <b>parola sorulmasını açar</b> ve cevabı hattın kendi <code>password</code> satırıyla karşılaştırır. <code>password</code> parolayı belirler, <code>login</code> sorulmasını sağlar; ikisi birlikte çalışır.',
  'User Access Verification\n\nPassword:', 'VTY hattında <code>login</code> var ama <code>password</code> yoksa Telnet “Password required, but none set” diyerek bağlantıyı kapatır.')
E('logsync', r'\(config-line\)#', r'logging synchronous', 'logging synchronous',
  'Sen komut yazarken ekrana düşen sistem mesajlarının (ör. <code>%LINK-5-CHANGED</code>) yazılan satırı bölmesini engeller: mesaj gösterilir, ardından yarım kalan komutun aynen yeniden yazılır. Parola değil, rahatlık ayarıdır.',
  ('Bu komut yokken', '$D(config)# interface g0\n%LINK-5-CHANGED: Interface GigabitEthernet0/1, changed state to up\n/0           ← komutun ikiye bölündü'), None)
E('exectimeout', r'\(config-line\)#', r'exec-timeout (\d+) (\d+)', 'exec-timeout DAKİKA SANİYE',
  'Bu hatta hiçbir tuşa basılmadan <b>$1 dakika $2 saniye</b> geçerse oturumu kendiliğinden kapatır. Başında kimse kalmamış açık bir konsolu başkasının kullanmasını önler. Varsayılan 10 dakikadır.',
  None, '<code>exec-timeout 0 0</code> süreyi tamamen kapatır; laboratuvarda rahattır, gerçek cihazda güvenlik açığıdır.')
E('transport', r'\(config-line\)#', r'transport input (\S+)', 'transport input ssh',
  lambda m, x: 'Bu sanal hatlardan <b>hangi protokolle</b> bağlanılabileceğini belirler. ' + (
      'Buradaki <code>ssh</code>, yalnızca SSH’a izin verir; Telnet ile gelen bağlantı reddedilir. Telnet parolayı ağda düz yazıyla taşıdığı için kapatılır.' if m.group(1).lower() == 'ssh'
      else 'Buradaki <code>%s</code> seçeneği izin verilen protokoldür (<code>ssh</code>, <code>telnet</code>, <code>all</code> ya da <code>none</code>).' % m.group(1)),
  ('Sonra Telnet denersen', 'C:\\> telnet 192.168.1.2\n[Connection to 192.168.1.2 closed by foreign host]'), None)
E('username', r'\(config\)#', r'username (\S+) (secret|password) (\S+)', 'username AD secret PAROLA',
  lambda m, x: 'Cihazın kendi içinde <code>%s</code> adında bir kullanıcı hesabı oluşturur; parolası <code>%s</code>. %s' % (
      m.group(1), m.group(3),
      'Parola <code>secret</code> ile verildiği için dosyada okunamayan özet olarak saklanır. <code>login local</code> ya da SSH kullanan hatlar girişte bu listeye bakar.' if m.group(2).lower() == 'secret'
      else 'ASA’da kullanıcı parolası <code>password</code> sözcüğüyle verilir; cihaz onu kendisi şifreleyerek saklar. Uzaktaki kullanıcı SSL VPN giriş sayfasına bu ad ve parolayla girer.'),
  None, 'Kullanıcı adı ve parola büyük/küçük harfe duyarlıdır.')

# ───────────────────────── Arayüzler ─────────────────────────
GRP = 'Arayüzler ve IP adresi'
E('ifrange', r'\(config', r'interface range (.+)', 'interface range fa0/1 - 10',
  'Birden çok portu <b>aynı anda</b> seçer; satır başı <code>(config-if-range)#</code> olur ve bundan sonra yazılan her komut <code>$1</code> aralığındaki portların hepsine uygulanır. On portu tek tek gezmek yerine tek komutla ayarlanır.',
  None, 'Aralığın sonuna yalnızca son port numarasını yazmak yeterlidir: <code>fa0/1 - 10</code>. Tirenin iki yanında boşluk bırakmak her sürümde çalışan en güvenli yazımdır. Aralıktaki portlar aynı türden olmalıdır.', GRP)
E('ifvlan', r'\(config', r'interface vlan (\d+)', 'interface vlan N',
  lambda m, x: ('ASA 5505’te IP adresi fiziksel porta değil <b>VLAN arayüzüne</b> verilir; bu komut VLAN $1 arayüzüne girer. Fabrika ayarında VLAN 1 iç ağ (<code>inside</code>, güvenlik seviyesi 100), VLAN 2 dış ağdır (<code>outside</code>, seviye 0). ASA, yüksek seviyeden düşüğe giden trafiğe izin verir, tersini engeller.'
                if (x.get('dev') or '').upper().startswith('ASA') else
                'VLAN $1 için <b>sanal arayüze</b> (SVI) girer. Bu, kablo takılan bir port değil, switch’in içindeki yazılımsal bir arayüzdür. Katman 2 switch’te ona verilen IP, switch’in <b>yönetim adresi</b> olur (ping, Telnet, SSH o adrese yapılır). Katman 3 switch’te ise o VLAN’daki bilgisayarların <b>varsayılan ağ geçidi</b> olur.'),
  None,
  lambda m, x: None if (x.get('dev') or '').upper().startswith('ASA') else 'SVI’nin çalışması için bu VLAN’ın switch’te var olması ve o VLAN’da en az bir portun açık (up) olması gerekir; yoksa arayüz <code>down</code> kalır.')
E('ifsub', r'\(config', r'interface ' + IFN + r'\.(\d+)', 'interface g0/0.10',
  'Fiziksel <code>$1</code> arayüzünün üzerinde <code>.$2</code> numaralı bir <b>alt arayüz</b> (subinterface) oluşturup içine girer; satır başı <code>(config-subif)#</code> olur. Tek kablodan birden çok VLAN geçtiğinde (trunk), router her VLAN için böyle ayrı bir sanal kapı açar. Noktadan sonraki sayıyı VLAN numarasıyla aynı seçmek zorunlu değildir ama okumayı kolaylaştırır.',
  None, 'Alt arayüzlerin çalışması için fiziksel arayüzün (<code>interface $1</code>) <code>no shutdown</code> ile açılmış olması gerekir; fiziksel arayüze IP verilmez.')
E('iflo', r'\(config', r'interface (loopback\s?\d+|lo\d+)', 'interface loopback N',
  '<code>$1</code> adında bir <b>sanal arayüz</b> oluşturur. Loopback’in kablosu yoktur ve hiç kapanmaz. Laboratuvarda “bu router’ın arkasında bir ağ varmış gibi” yapmak ya da interneti taklit etmek (ör. 8.8.8.8) için kullanılır; gerçek ağlarda router’ın değişmeyen kimlik adresidir.', None, None)
E('iftun', r'\(config', r'interface (tunnel\s?\d+)', 'interface Tunnel N',
  '<code>$1</code> adında bir <b>tünel arayüzü</b> oluşturur. Tünel, internetin üzerinden iki router’ı sanki aralarında doğrudan kablo varmış gibi bağlayan sanal bir hattır. İçine üç şey yazılır: tünelin kendi IP adresi, nereden çıkacağı (<code>tunnel source</code>) ve nereye gideceği (<code>tunnel destination</code>).', None, None)
E('ifpo', r'\(config', r'interface (port-channel\s?\d+|po\d+)', 'interface port-channel N',
  'EtherChannel ile birleştirilen portların oluşturduğu <b>tek mantıksal arayüze</b> girer. Demetteki fiziksel portların ortak ayarları (trunk, izinli VLAN’lar) buradan verilir; switch ayarı üyelerin hepsine kendisi dağıtır.', None,
  'Bu arayüz, <code>channel-group</code> komutunu yazdığında kendiliğinden oluşur; numarası <code>channel-group</code>’taki numarayla aynıdır.')
E('if', r'\(config', r'(?:interface|int) ' + IFN, 'interface g0/0',
  lambda m, x: '%s seçer ve ayar moduna girer; satır başı <code>(config-if)#</code> olur. Bundan sonra yazılan <code>ip address</code>, <code>no shutdown</code>, <code>switchport …</code> gibi komutlar yalnızca bu porta uygulanır. Yazımı: tür + yuva/port numarası (%s).' % (
      ifdesc(m.group(1)).replace(' arayüzü', ' arayüzünü'),
      {'g': 'g = GigabitEthernet, 1000 Mb/sn', 'f': 'fa = FastEthernet, 100 Mb/sn', 's': 's = Serial, WAN hattı'}.get(m.group(1)[0].lower(), '')),
  None, 'Her cihazın port adları farklıdır. Gerçek adlar <code>show ip interface brief</code> ile görülür; olmayan bir port yazılırsa <code>% Invalid input</code> hatası gelir.')


def _ifto(name):
    if not name:
        return 'İçinde bulunduğun arayüze'
    low = name.lower().replace(' ', '')
    if low.startswith('range'):
        return 'Seçili portlara'
    if low.startswith('vlan'):
        return 'VLAN ' + low[4:] + ' sanal arayüzüne (SVI)'
    if low.startswith('lo'):
        return c(name) + ' sanal arayüzüne'
    if low.startswith('tunnel'):
        return c(name) + ' tünel arayüzüne'
    if '.' in low:
        return c(name) + ' alt arayüzüne'
    return c(name) + ' arayüzüne'


def _iffull(name):
    low = (name or 'g0/0').lower().replace(' ', '')
    num = re.sub(r'^[a-z\-]+', '', low)
    for k, v in (('vlan', 'Vlan'), ('lo', 'Loopback'), ('tunnel', 'Tunnel'), ('g', 'GigabitEthernet'), ('f', 'FastEthernet'), ('s', 'Serial')):
        if low.startswith(k):
            return v + num
    return name


def _ipaddr(m, x):
    ip, mask = m.group(1), m.group(2)
    net, first, last, n = netinfo(ip, mask)
    p = plen(mask)
    cur = (x.get('if') or '').lower().replace(' ', '')
    base = '%s <code>%s</code> adresini verir. İkinci sayı alt ağ maskesidir: <code>%s</code> = /%d, yani bu arayüz <code>%s</code> ağına bakar' % (_ifto(x.get('if')), ip, mask, p, net)
    if p == 32:
        base += ' (/32 = tek bir adres; yalnızca bu adresin kendisi).'
    elif p >= 30:
        base += ' ve bu ağda yalnızca %d kullanılabilir adres vardır (%s ve %s); iki router arasındaki hatlar için böyle küçük ağlar seçilir.' % (n, first, last)
    else:
        base += '; kullanılabilir adresler %s – %s.' % (first, last)
    if cur.startswith('vlan'):
        base += ' Bu bir SVI olduğu için adres, Katman 2 switch’te cihazın yönetim adresi, Katman 3 switch’te o VLAN’ın ağ geçididir.'
    elif '.' in cur and not cur.startswith('range'):
        base += ' Alt arayüzdeki bu adres, o VLAN’daki bilgisayarların <b>varsayılan ağ geçidi</b> olarak yazacağı adrestir.'
    elif cur.startswith('tunnel'):
        base += ' Bu, tünelin <b>iç</b> adresidir; internetteki gerçek adreslerle ilgisi yoktur, iki uç aynı küçük ağdan adres alır.'
    elif cur.startswith('lo'):
        pass
    elif x['mode'].startswith('(config-if)') and p < 30:
        base += ' Bu ağdaki bilgisayarlar varsayılan ağ geçidi olarak bu adresi yazar.'
    return base


def _ipaddr_g(m, x):
    return ('Kontrol', '$D# show ip interface brief\nInterface              IP-Address      OK? Method Status                Protocol\n%-22s %-15s YES manual up                    up' % (_iffull(x.get('if')), m.group(1)))


E('ipaddr', r'\(config-(?:sub)?if\)#', r'ip address ' + IP + ' ' + IP, 'ip address IP MASKE', _ipaddr, _ipaddr_g,
  'Mask yazılmazsa <code>% Incomplete command</code> hatası gelir. Aynı ağdan iki farklı arayüze adres verirsen <code>% … overlaps with …</code> hatası çıkar. Arayüz kapalıysa tabloda <code>administratively down</code> görünür: <code>no shutdown</code> gerekir.')
E('noshut', r'\(config-(?:sub)?if(?:-range)?\)#', r'no shutdown', 'no shutdown',
  'Arayüzü <b>açar</b>. Router arayüzleri fabrikadan kapalı (<code>shutdown</code>) gelir; IP versen bile bu komutu yazmadan trafik geçmez. Switch portları ise fabrikadan açıktır; switch’te yalnızca SVI’lerde ve elle kapatılmış portlarda gerekir.',
  '%LINK-5-CHANGED: Interface GigabitEthernet0/0, changed state to up\n%LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet0/0, changed state to up',
  'İkinci satır (<code>Line protocol … up</code>) çıkmıyorsa karşı uç kapalı ya da kablo yanlıştır. PT’de kablonun iki ucundaki üçgenler yeşile dönmelidir.')
E('shut', r'\(config-(?:sub)?if(?:-range)?\)#', r'shutdown', 'shutdown',
  'Arayüzü <b>yönetici eliyle kapatır</b>; kablo çekilmiş gibi olur ama kablo yerinde durur. Kullanılmayan portları güvenlik için kapatmada ve “bu hat koparsa ne olur?” diye arıza denemesi yapmada kullanılır. Geri açmak için <code>no shutdown</code>.',
  ('show ip interface brief içinde', 'GigabitEthernet0/1     10.0.0.1        YES manual administratively down down'),
  '<code>administratively down</code> = biri bilerek kapatmış demektir; düz <code>down</code> ise kablo ya da karşı uç sorunudur.')
E('desc', r'\(config-(?:sub)?if(?:-range)?\)#', r'description (.+)', 'description AÇIKLAMA',
  'Arayüze “<b>$1</b>” notunu yapıştırır. Çalışmaya hiçbir etkisi yoktur; yalnızca insanlar içindir. Aylar sonra <code>show running-config</code> ya da <code>show interfaces</code> çıktısına bakan kişi bu portun nereye gittiğini kablo takip etmeden anlar.',
  ('show interfaces içinde', 'FastEthernet0/1 is up, line protocol is up\n  Description: $1'), None)
E('speed', r'\(config-if', r'speed (\d+|auto)', 'speed 10 | 100 | 1000 | auto',
  'Portun hızını elle <b>$1</b> Mb/sn olarak sabitler (varsayılan <code>auto</code>: iki uç kendi aralarında anlaşır). Eski bir cihaz otomatik anlaşmayı beceremediğinde kullanılır.',
  None, 'Kablonun iki ucunda hız aynı olmalıdır; bir uç 100, diğeri 10 ise port <code>down</code> olur.')
E('duplex', r'\(config-if', r'duplex (full|half|auto)', 'duplex full | half | auto',
  lambda m, x: 'Portun aynı anda hem gönderip hem alabileceğini (<code>full</code>) ya da sırayla çalışacağını (<code>half</code>, telsiz gibi) belirler. Buradaki değer <code>%s</code>. Varsayılan <code>auto</code>’dur.' % m.group(1),
  None, 'Bir uç <code>full</code>, diğeri <code>half</code> kalırsa bağlantı kopmaz ama çok yavaşlar; <code>show interfaces</code> çıktısında <code>collisions</code> ve <code>late collision</code> sayaçları artar. Bulması en zor arızalardandır.')
E('bandwidth', r'\(config-if', r'bandwidth (\d+)', 'bandwidth KİLOBİT',
  'Arayüzün <b>bildirilen</b> hızını $1 kb/sn yapar. Hattın gerçek hızını değiştirmez; yalnızca yönlendirme protokollerinin (EIGRP, OSPF) “hangi yol daha iyi?” hesabında kullandığı sayıyı değiştirir. Küçük değer = kötü yol.',
  None, 'Birimi kilobittir: <code>bandwidth 1000</code> 1 Mb/sn demektir, 1000 Mb/sn değil.')
E('defgw', r'\(config\)#', r'ip default-gateway ' + IP, 'ip default-gateway IP',
  'Katman 2 switch’in <b>kendi</b> varsayılan ağ geçidini <code>$1</code> yapar. Switch, başka bir ağdaki bilgisayara cevap vermesi gerektiğinde (ör. uzak ağdan sana Telnet/SSH/ping geldiğinde) paketi bu adrese yollar. Switch’e bağlı bilgisayarların trafiğiyle ilgisi yoktur; onlar kendi ağ geçidi ayarını kullanır.',
  None, 'Bu komut yoksa switch’e yalnızca kendi ağından erişilir; başka ağdan atılan ping cevapsız kalır. Katman 3 switch’te (<code>ip routing</code> açıkken) bu komut kullanılmaz, yerine varsayılan rota yazılır.')
E('showipintbr', r'[#>]$|\(config', r'(?:do )?(?:show|sh) ip (?:interface|int) (?:brief|br)', 'show ip interface brief',
  'Cihazdaki <b>bütün arayüzleri tek tabloda</b> özetler: adı, IP adresi ve açık mı kapalı mı. Bir şey çalışmadığında ilk bakılan çıktıdır. Son iki sütun önemlidir: <code>Status</code> fiziksel durum (kablo, <code>no shutdown</code>), <code>Protocol</code> karşı uçla anlaşma durumu.',
  'Interface              IP-Address      OK? Method Status                Protocol\nGigabitEthernet0/0     192.168.1.1     YES manual up                    up\nGigabitEthernet0/1     unassigned      YES unset  administratively down down\n\nup / up                       → çalışıyor\nadministratively down / down  → no shutdown yazılmamış\ndown / down                   → kablo yok ya da karşı uç kapalı',
  None)
E('asashowint', r'#$', r'show interface ip brief', 'show interface ip brief',
  'ASA güvenlik duvarındaki arayüzleri, IP adreslerini ve durumlarını tek tabloda gösterir. Router’daki <code>show ip interface brief</code> komutunun ASA’daki karşılığıdır; kelimelerin sırası farklıdır.', None,
  'ASA’da <code>show ip interface brief</code> yazılırsa hata gelir; sıra <code>interface ip brief</code> olmalıdır.')
E('showint', r'[#>]$', r'(?:show|sh) interfaces? ' + IFN, 'show interfaces fa0/1',
  'Tek bir arayüzün (<code>$1</code>) <b>ayrıntılı</b> raporunu gösterir: açık mı, MAC adresi, açıklaması, hız ve duplex değeri, giren-çıkan paket sayıları ve hata sayaçları. Port yavaşsa ya da bağlantı kopuyorsa buraya bakılır.',
  'FastEthernet0/1 is up, line protocol is up (connected)\n  Hardware is Lance, address is 0060.5c12.3a01\n  Description: Muhasebe - PC0\n  Full-duplex, 100Mb/s\n     0 input errors, 0 CRC, 0 collisions',
  'İlk satır en önemlisidir. <code>CRC</code> ve <code>collisions</code> sayıları artıyorsa kablo bozuk ya da duplex uyuşmuyor demektir.')
E('showinttun', r'[#>]$', r'(?:show|sh) interfaces? (tunnel\s?\d+)', 'show interface tunnel0',
  '<code>$1</code> tünel arayüzünün durumunu gösterir: tünel açık mı, iç IP adresi ne, hangi kaynak ve hedef adresi arasında kurulmuş.',
  'Tunnel0 is up, line protocol is up (connected)\n  Internet address is 172.16.0.1/30\n  Tunnel source 100.0.0.1 (GigabitEthernet0/0), destination 200.0.0.1\n  Tunnel protocol/transport GRE/IP',
  '<code>line protocol is down</code> görüyorsan router, tünelin hedef adresine giden bir rota bulamıyordur; önce hedefe <code>ping</code> at.')

# ───────────────────────── PC komutları ─────────────────────────
GRP = 'Bilgisayarın Komut İstemi (Command Prompt)'
E('ping', r'>$|#$', r'ping ' + IP + r'(?: source ' + IP + ')?', 'ping IP',
  lambda m, x: '<code>%s</code> adresine %s küçük “orada mısın?” paketi (ICMP Echo) yollar ve cevap bekler. Ağda iki cihazın birbirine ulaşıp ulaşmadığını sınamanın temel yoludur.%s' % (
      m.group(1), 'beş' if x['mode'] == '#' else 'dört',
      (' <code>source %s</code> eki, paketin router’ın <b>o adresinden</b> çıkmış gibi gönderilmesini sağlar; böylece “iç ağdaki bir bilgisayar” gibi sınama yaparsın (VPN ve NAT testlerinde şarttır).' % m.group(2)) if m.group(2) else
      (' Router’da cevaplar ünlem ve noktayla gösterilir: <code>!</code> = cevap geldi, <code>.</code> = gelmedi.' if x['mode'] == '#' else '')),
  lambda m, x: ('Type escape sequence to abort.\nSending 5, 100-byte ICMP Echos to %s, timeout is 2 seconds:\n.!!!!\nSuccess rate is 80 percent (4/5)' % m.group(1)) if x['mode'] == '#' else
  ('Reply from %s: bytes=32 time<1ms TTL=128     ← ulaşıyor\nRequest timed out.                              ← cevap gelmedi\nDestination host unreachable.                   ← yol yok (ağ geçidi/rota)' % m.group(1)),
  'İlk pakette <code>Request timed out</code> (router’da ilk <code>.</code>) normaldir: cihazlar önce ARP ile birbirinin MAC adresini öğrenir. İkinci denemede hepsi geçer.', GRP)
E('ping6', r'>$|#$', r'ping ([0-9a-f:]+::[0-9a-f:]*)', 'ping IPv6-ADRESİ',
  '<code>$1</code> IPv6 adresine “orada mısın?” paketi yollar. IPv4’teki ping ile aynı işi yapar; yalnızca adres IPv6’dır.',
  'Reply from $1: bytes=32 time<1ms TTL=255', None)
E('tracert', r'>$', r'tracert ' + IP, 'tracert IP',
  '<code>$1</code> adresine giden yolun üzerindeki <b>her router’ı sırayla</b> listeler. Her satır bir duraktır (hop). Ping “ulaşıyor mu?” sorusunu, tracert “nereye kadar ulaşıyor, nerede kesiliyor?” sorusunu cevaplar.',
  'Tracing route to $1 over a maximum of 30 hops:\n  1   0 ms   0 ms   0 ms   192.168.1.1     ← kendi ağ geçidin\n  2   1 ms   0 ms   1 ms   10.0.0.2        ← sonraki router\n  3   *      *      *      Request timed out.   ← yol burada kesiliyor',
  'Önce yıldızların başladığı satırdan bir önceki router’a bakılır: sorun büyük olasılıkla onun rotasında ya da ondan sonraki hattadır. Router’da aynı komutun adı <code>traceroute</code>’tur.')
E('ipconfigall', r'>$', r'ipconfig /all', 'ipconfig /all',
  'Bilgisayarın ağ ayarlarının <b>tamamını</b> gösterir: IP, maske ve ağ geçidine ek olarak MAC adresi (<code>Physical Address</code>), DNS sunucusu ve adresin DHCP’den mi alındığı.',
  'Physical Address......: 0060.5C12.3A01\nIPv4 Address..........: 192.168.1.10\nSubnet Mask...........: 255.255.255.0\nDefault Gateway.......: 192.168.1.1\nDNS Servers...........: 192.168.1.5', None)
E('ipconfigrel', r'>$', r'ipconfig /release', 'ipconfig /release',
  'DHCP sunucusundan alınmış IP adresini <b>geri verir</b>; bilgisayar adressiz kalır (0.0.0.0). Yeni bir adres almadan önceki adımdır.', None,
  'Yalnızca DHCP ile adres alan bilgisayarda işe yarar; adres elle (Static) verilmişse bir şey değişmez.')
E('ipconfigren', r'>$', r'ipconfig /renew', 'ipconfig /renew',
  'DHCP sunucusundan <b>yeniden adres ister</b>. DHCP havuzu değiştiyse ya da bilgisayar adres alamadıysa bu komutla yeniden denenir.',
  ('Sunucuya ulaşamazsa', 'DHCP request failed.\nIP Address......: 169.254.x.x      ← APIPA: kimse adres vermedi'),
  '169.254 ile başlayan adres, bilgisayarın DHCP sunucusunu bulamadığını gösterir; sunucu, havuz ve aradaki VLAN/trunk ayarı kontrol edilir.')
E('ipconfig', r'>$', r'ipconfig', 'ipconfig',
  'Bilgisayarın o anki IP adresini, alt ağ maskesini ve varsayılan ağ geçidini gösterir. “Bu bilgisayarın adresi ne, doğru ağda mı?” sorusunun cevabıdır.',
  'IPv4 Address..........: 192.168.1.10\nSubnet Mask...........: 255.255.255.0\nDefault Gateway.......: 192.168.1.1', None)
E('ipv6config', r'>$', r'ipv6config', 'ipv6config',
  'Bilgisayarın IPv6 adreslerini gösterir: <code>fe80</code> ile başlayan yerel bağlantı adresi (her zaman vardır) ve varsa küresel adres ile IPv6 ağ geçidi. PT’ye özgü bir komuttur; gerçek Windows’ta bu bilgi <code>ipconfig</code> içinde görünür.',
  'Link-local IPv6 Address.........: FE80::260:5CFF:FE12:3A01\nIPv6 Address....................: 2001:DB8:1::10/64\nDefault Gateway.................: FE80::1', None)
E('arpa', r'>$', r'arp -a', 'arp -a',
  'Bilgisayarın <b>ARP tablosunu</b> gösterir: “hangi IP adresi hangi MAC adresinde?” bilgisinin listesi. Bilgisayar bir adrese ilk kez paket yollarken MAC’ini sorar (ARP) ve cevabı buraya yazar.',
  '  Internet Address      Physical Address      Type\n  192.168.1.11          0001.c7a4.2b10        dynamic',
  'Tablo boşsa (<code>No ARP Entries Found</code>) bilgisayar henüz kimseyle haberleşmemiştir: önce bir <code>ping</code> atılır, sonra tabloya yeniden bakılır.')
E('nslookup', r'>$', r'nslookup (\S+)', 'nslookup ALAN-ADI',
  'DNS sunucusuna “<code>$1</code> adının IP adresi ne?” diye sorar ve cevabı gösterir. Bir siteye adıyla ulaşamıyor ama IP adresiyle ulaşabiliyorsan sorun DNS’tedir; bu komut onu ayırt eder.',
  'Server: [192.168.1.5]\nAddress:  192.168.1.5\n\nName:    $1\nAddress: 192.168.1.5',
  'Cevap gelmiyorsa bilgisayarın DNS sunucu ayarına ve sunucudaki DNS servisinin açık (On) olup olmadığına bakılır.')
E('netstat', r'>$', r'netstat', 'netstat',
  'Bilgisayarın o anda <b>açık olan TCP bağlantılarını</b> listeler: hangi yerel porttan hangi uzak adres ve porta bağlı olduğunu. Tarayıcıyla bir sayfa açılıp ardından yazılırsa 80 numaralı porta giden bağlantı görünür.',
  '  Proto  Local Address          Foreign Address        State\n  TCP    192.168.1.10:1025      192.168.1.5:80         ESTABLISHED', None)
E('ftp', r'>$', r'ftp ' + IP, 'ftp IP',
  '<code>$1</code> adresindeki FTP sunucusuna bağlanır; kullanıcı adı ve parola sorar. Giriş başarılı olunca satır başı <code>ftp&gt;</code> olur ve artık dosya komutları (<code>dir</code>, <code>put</code>, <code>get</code>) yazılabilir.',
  'Trying to connect...$1\nConnected to $1\n220- Welcome to PT Ftp server\nUsername:cisco\nPassword:\n230- Logged in\nftp>',
  'PT sunucusunda hazır hesap <code>cisco</code> / <code>cisco</code>’dur. Parolayı yazarken ekranda görünmez.')
E('ftpput', r'>$', r'put (\S+)', 'put DOSYA',
  'Bilgisayarındaki <code>$1</code> dosyasını FTP sunucusuna <b>yükler</b> (upload). Dosya bilgisayarın PT içindeki sanal diskinde bulunmalıdır.',
  'Writing file $1 to 192.168.1.5:\nFile transfer in progress...\n[Transfer complete - 26 bytes]', 'Dosya bilgisayarda yoksa <code>File not found</code> hatası gelir; dosya önce Desktop → Text Editor ile oluşturulup kaydedilir.')
E('ftpget', r'>$', r'get (\S+)', 'get DOSYA',
  'FTP sunucusundaki <code>$1</code> dosyasını bilgisayarına <b>indirir</b> (download).',
  'Reading file $1 from 192.168.1.5:\nFile transfer in progress...\n[Transfer complete - 26 bytes]', None)
E('ftpdir', r'>$', r'dir', 'dir',
  'Bulunulan yerdeki <b>dosyaları listeler</b>. <code>ftp&gt;</code> satırındaysan sunucudaki dosyaları, <code>C:\\&gt;</code> satırındaysan bilgisayarındaki dosyaları gösterir.',
  'Listing /ftp directory from 192.168.1.5:\n0   : asa842-k8.bin          5571584\n1   : rapor.txt              26', None)
E('ftpquit', r'>$', r'quit', 'quit',
  'FTP oturumunu kapatır ve bilgisayarın kendi komut satırına (<code>C:\\&gt;</code>) döndürür.', None, None)
E('telnet', r'>$|#$', r'telnet ' + IP, 'telnet IP',
  '<code>$1</code> adresindeki cihazın komut satırına <b>ağ üzerinden</b> bağlanır; konsol kablosu gerekmez. Karşı cihazın VTY hatlarında parola ve <code>login</code> ayarlı olmalıdır. Telnet her şeyi (parola dahil) şifresiz taşır; bu yüzden gerçek ağlarda yerini SSH almıştır.',
  'Trying $1 ...Open\n\nUser Access Verification\n\nPassword:',
  '<code>Connection refused</code> ya da <code>closed by foreign host</code> görürsen karşı tarafta VTY parolası yoktur ya da Telnet <code>transport input ssh</code> ile kapatılmıştır.')
E('ssh', r'>$|#$', r'ssh -l (\S+) ' + IP, 'ssh -l KULLANICI IP',
  '<code>$2</code> adresindeki cihaza <b>şifreli</b> olarak bağlanır. <code>-l</code> (küçük L harfi, “login”) kullanıcı adını belirtir: burada <code>$1</code>. Ardından yalnızca parola sorulur. Telnet’ten farkı, yazdığın her şeyin ağda şifreli gitmesidir.',
  'C:\\> ssh -l $1 $2\nPassword:\nSW1>',
  '<code>-l</code> bir rakam değil, küçük L harfidir. Karşı cihazda alan adı, RSA anahtarı ve yerel kullanıcı tanımlı olmalıdır.')
