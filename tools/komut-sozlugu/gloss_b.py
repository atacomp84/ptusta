# -*- coding: utf-8 -*-
"""Sözlük 2: anahtarlama (VLAN, trunk, VTP, STP, EtherChannel, port güvenliği, CDP)."""
from gloss_core import *

GRP = 'Switch: MAC tablosu ve komşular'
E('showmac', r'[#>]$', r'(?:show|sh) mac address-table', 'show mac address-table',
  'Switch’in <b>MAC adres tablosunu</b> gösterir: hangi MAC adresini hangi portunda, hangi VLAN’da gördüğünü. Switch bir çerçeveyi yalnızca ilgili porta gönderebilmek için bu tabloya bakar. <code>DYNAMIC</code> = kendiliğinden öğrendi, <code>STATIC</code> = elle ya da port güvenliğiyle sabitlendi.',
  'Vlan    Mac Address       Type        Ports\n----    -----------       --------    -----\n   1    0001.c7a4.2b10    DYNAMIC     Fa0/2\n   1    0060.5c12.3a01    DYNAMIC     Fa0/1',
  'Tablo boşsa cihazlar henüz konuşmamıştır: bir <code>ping</code> atılıp tabloya yeniden bakılır. Kayıtlar 5 dakika kullanılmazsa kendiliğinden silinir.', GRP)
E('clearmac', r'#$', r'clear mac address-table dynamic', 'clear mac address-table dynamic',
  'Switch’in kendiliğinden öğrendiği (<code>DYNAMIC</code>) bütün MAC kayıtlarını siler. Switch öğrenmeye sıfırdan başlar; bir bilgisayarı başka porta taşıdıktan sonra ya da “öğrenme” olayını baştan izlemek istediğinde kullanılır.', None,
  'Sabit (<code>STATIC</code>) kayıtlara dokunmaz. Sildikten hemen sonra tabloya bakarsan boş görünmesi normaldir.')
E('cdpdetail', r'[#>]$', r'show cdp neighbors detail', 'show cdp neighbors detail',
  'Kabloyla doğrudan bağlı Cisco komşuların <b>ayrıntılı</b> bilgisini verir: özet tablodakilere ek olarak komşunun <b>IP adresi</b> ve IOS sürümü. Belgesi olmayan bir ağda “bu kablonun ucundaki cihazın adresi ne?” sorusunu Telnet/SSH yapabilmek için bu komut cevaplar.',
  'Device ID: SW1\nEntry address(es):\n  IP address : 192.168.1.2\nPlatform: cisco 2960, Capabilities: Switch\nInterface: GigabitEthernet0/0, Port ID (outgoing port): GigabitEthernet0/1', None)
E('cdp', r'[#>]$', r'show cdp neighbors', 'show cdp neighbors',
  'CDP (Cisco Discovery Protocol) ile öğrenilen, <b>kabloyla doğrudan bağlı</b> Cisco cihazları listeler. Her satır bir komşudur: komşunun adı, sende hangi porta bağlı olduğu (<code>Local Intrfce</code>), modeli ve onda hangi porta takılı olduğu (<code>Port ID</code>).',
  'Device ID    Local Intrfce   Holdtme    Capability   Platform    Port ID\nSW1          Gig 0/0          153            S       2960        Gig 0/1\nR2           Gig 0/1          141            R       C2900       Gig 0/1',
  'Yalnızca bir kablo uzaklıktaki komşu görünür; onun arkasındakileri görmek için komut o cihazda yazılır. Bilgisayarlar CDP konuşmaz, listede çıkmaz.')
E('nocdprun', r'\(config\)#', r'no cdp run', 'no cdp run',
  'CDP’yi cihazın <b>tamamında</b> kapatır. Cihaz artık komşularına kendini tanıtmaz, onları da dinlemez. CDP; model, sürüm ve IP adresi gibi bilgileri ağa açıkça yaydığı için güvenliğin önemli olduğu yerlerde kapatılır.',
  ('Sonra bakarsan', '$D# show cdp neighbors\n% CDP is not enabled'), 'Geri açmak için <code>cdp run</code>.')
E('nocdpen', r'\(config-if', r'no cdp enable', 'no cdp enable',
  'CDP’yi <b>yalnızca bu arayüzde</b> kapatır; diğer portlarda çalışmaya devam eder. Genellikle internete ya da yabancı bir ağa bakan arayüzde kullanılır: içeride komşular görünmeye devam eder, dışarıya bilgi sızmaz.', None, None)

GRP = 'VLAN'
E('vlan', r'\(config', r'vlan (\d+)', 'vlan N',
  '<b>$1 numaralı VLAN’ı</b> oluşturur (zaten varsa içine girer); satır başı <code>(config-vlan)#</code> olur. VLAN, tek bir switch’i birbirini görmeyen ayrı ağlara bölen “sanal duvar”dır. Numara 2–1001 arasında seçilir; VLAN 1 fabrikadan vardır ve bütün portlar başlangıçta ondadır.',
  None, 'VLAN’ı oluşturmak porta atamak demek değildir; portlar için ayrıca <code>switchport access vlan $1</code> yazılır.', GRP)
E('vlanname', r'\(config-vlan\)#', r'name (\S+)', 'name AD',
  'Bulunulan VLAN’a <code>$1</code> adını verir. Çalışmaya etkisi yoktur; <code>show vlan brief</code> çıktısında numaranın yanında bu ad görünür; hangi VLAN’ın ne için olduğu kolayca hatırlanır.',
  None, 'Ad boşluk içeremez. Ad vermezsen switch kendisi <code>VLAN0010</code> gibi bir ad koyar.')
E('showvlan', r'[#>]$', r'show vlan(?: brief)?', 'show vlan brief',
  'Switch’teki <b>bütün VLAN’ları ve her VLAN’a üye portları</b> tek tabloda gösterir. “Bu port hangi VLAN’da?” ve “VLAN’ı oluşturdum mu?” sorularının cevabıdır.',
  'VLAN Name                             Status    Ports\n---- -------------------------------- --------- ---------------------------\n1    default                          active    Fa0/21, Fa0/22, Gig0/1\n10   MUHASEBE                         active    Fa0/1, Fa0/2, Fa0/3\n20   IK                               active    Fa0/11, Fa0/12',
  'Trunk yapılmış portlar bu tabloda <b>görünmez</b>; eksik sanılan port trunk olabilir. Onlar için <code>show interfaces trunk</code> kullanılır.')
E('swaccess', r'\(config-if', r'switchport mode access', 'switchport mode access',
  'Portu <b>erişim (access) portu</b> yapar: port tek bir VLAN’a ait olur ve çerçeveleri etiketsiz taşır. Bilgisayar, yazıcı, sunucu gibi uç cihazların takıldığı portlar böyle ayarlanır. Ayrıca portun kendi kendine trunk olmaya çalışmasını da kapatır.',
  None, 'Bu komut portu bir VLAN’a koymaz, yalnızca türünü belirler. Hangi VLAN olacağını <code>switchport access vlan N</code> söyler.')
E('swaccvlan', r'\(config-if', r'switchport access vlan (\d+)', 'switchport access vlan N',
  'Portu <b>$1 numaralı VLAN’ın üyesi yapar</b>. Bu porta takılan bilgisayar artık yalnızca aynı VLAN’daki cihazlarla doğrudan konuşabilir; başka VLAN’lara ulaşması için bir router ya da Katman 3 switch gerekir.',
  ('Kontrol', '$D# show vlan brief\n$1   MUHASEBE          active    Fa0/1, Fa0/2'),
  'VLAN $1 switch’te yoksa switch onu kendisi oluşturur ve <code>% Access VLAN does not exist. Creating vlan $1</code> der. Hata değildir ama VLAN adsız kalır.')
E('swporttrunkenc', r'\(config-if', r'switchport trunk encapsulation dot1q', 'switchport trunk encapsulation dot1q',
  'Trunk hattında VLAN etiketleme yöntemini <b>802.1Q</b> olarak sabitler. Bazı Katman 3 switch’lerde (ör. 3560) iki yöntem bulunduğu için port “hangisini kullanayım?” kararsızlığında bekler; bu komut olmadan <code>switchport mode trunk</code> kabul edilmez. 2960 gibi Katman 2 switch’ler yalnızca 802.1Q bildiği için onlarda bu komut yoktur.',
  ('Bu komutu atlarsan', '$D(config-if)# switchport mode trunk\nCommand rejected: An interface whose trunk encapsulation is "Auto" can not be configured to "trunk" mode.'), None)
E('swtrunk', r'\(config-if', r'switchport mode trunk', 'switchport mode trunk',
  'Portu <b>trunk</b> yapar: tek kablodan <b>birden çok VLAN’ın</b> trafiği geçer. Switch her çerçeveye “ben VLAN 10’danım” diyen küçük bir etiket (802.1Q) ekler, karşı uç etikete bakıp çerçeveyi doğru VLAN’a verir. Switch–switch ve switch–router arasındaki hatlar trunk olur.',
  ('Kontrol', '$D# show interfaces trunk\nPort      Mode     Encapsulation  Status      Native vlan\nGig0/1    on       802.1q         trunking    1'),
  'Kablonun iki ucu da trunk olmalıdır. Uç cihaz (bilgisayar) portu trunk yapılmaz; bilgisayar etiketli çerçeveyi anlamaz.')
E('swnative', r'\(config-if', r'switchport trunk native vlan (\d+)', 'switchport trunk native vlan N',
  'Trunk üzerinde <b>etiketsiz</b> taşınacak VLAN’ı $1 yapar (varsayılan VLAN 1). Trunk’ta her çerçeve etiketlenir, tek istisna “native VLAN”dır. Güvenlik için bu, kimsenin kullanmadığı boş bir VLAN’a alınır.',
  None, 'Kablonun iki ucunda aynı numara olmalıdır. Farklıysa iki VLAN’ın trafiği birbirine karışır ve konsola sürekli <code>%CDP-4-NATIVE_VLAN_MISMATCH</code> uyarısı düşer.')
E('swallowedadd', r'\(config-if', r'switchport trunk allowed vlan add ([\d,\-]+)', 'switchport trunk allowed vlan add N',
  'Trunk’tan geçmesine izin verilen VLAN listesine <b>$1</b> numaralı VLAN’ı <b>ekler</b>; listedeki diğerleri yerinde kalır.',
  None, '<code>add</code> sözcüğünü unutursan liste silinir ve yalnızca $1 kalır; o trunk’tan geçen öteki VLAN’ların hepsi bir anda kesilir. En sık yapılan trunk hatasıdır.')
E('swallowed', r'\(config-if', r'switchport trunk allowed vlan ([\d,\-]+)', 'switchport trunk allowed vlan LİSTE',
  'Bu trunk’tan <b>yalnızca</b> VLAN <b>$1</b> trafiğinin geçmesine izin verir; listede olmayan VLAN’lar bu hattan karşıya geçemez. Varsayılanda trunk bütün VLAN’ları taşır; bu komut gereksiz trafiği ve güvenlik riskini azaltır.',
  ('Kontrol', '$D# show interfaces trunk\nPort      Vlans allowed on trunk\nGig0/1    $1'),
  'Virgülden sonra boşluk bırakılmaz: <code>10,20</code> doğru, <code>10, 20</code> hatalıdır.')
E('swdyn', r'\(config-if', r'switchport mode dynamic (desirable|auto)', 'switchport mode dynamic desirable | auto',
  lambda m, x: 'Portun trunk olup olmayacağını karşı uçla <b>pazarlığa</b> (DTP) bırakır. ' + (
      '<code>desirable</code> = “ben trunk olmak istiyorum, sen de ister misin?” diye kendisi sorar; karşı uç trunk, desirable ya da auto ise hat trunk olur.' if m.group(1).lower() == 'desirable'
      else '<code>auto</code> = kendisi sormaz, karşı uç isterse trunk olur. İki uç da auto ise kimse sormaz ve hat access kalır.'),
  None, 'Pazarlık kolaylıktır ama güvenlik açığıdır: porta takılan biri switch taklidi yapıp trunk açtırabilir. Gerçek ağlarda mod elle (<code>access</code> ya da <code>trunk</code>) yazılır.')
E('swnoneg', r'\(config-if', r'switchport nonegotiate', 'switchport nonegotiate',
  'Portun trunk pazarlığı mesajlarını (DTP) göndermesini <b>tamamen kapatır</b>. Port ne ise o kalır; karşıdan gelen “trunk olalım mı?” teklifine cevap vermez. Uç cihaz portlarında, switch taklidi yapan saldırıya karşı kullanılır.',
  None, 'Yalnızca modu elle yazılmış (<code>access</code> ya da <code>trunk</code>) portta kabul edilir.')
E('noswitchport', r'\(config-if', r'no switchport', 'no switchport',
  'Katman 3 switch’in bu portunu “switch portu” olmaktan çıkarıp <b>router arayüzü gibi</b> davranan bir porta (routed port) çevirir. Artık porta doğrudan <code>ip address</code> verilebilir; VLAN’a üye olmaz. Switch’i bir router’a ya da başka bir Katman 3 switch’e bağlayan hatlarda kullanılır.',
  None, 'Bu komut yazılmadan fiziksel porta IP verilmeye çalışılırsa <code>% Invalid input</code> hatası gelir. Katman 2 switch’lerde (2960) bu komut yoktur.')
E('showintsw', r'[#>]$', r'(?:show|sh) interfaces? ' + IFN + ' switchport', 'show interfaces fa0/1 switchport',
  '<code>$1</code> portunun <b>VLAN ve trunk ayarlarını</b> gösterir: sen ne yazdın (<code>Administrative Mode</code>), port şu an gerçekte ne durumda (<code>Operational Mode</code>), hangi VLAN’da ve native VLAN’ı ne.',
  'Name: Fa0/1\nSwitchport: Enabled\nAdministrative Mode: static access\nOperational Mode: static access\nAccess Mode VLAN: 10 (MUHASEBE)\nTrunking Native Mode VLAN: 1 (default)',
  '<code>Administrative Mode</code> ile <code>Operational Mode</code> satırları farklıysa (ör. yazılan <code>dynamic auto</code>, çalışan <code>static access</code>) pazarlık beklendiği gibi sonuçlanmamıştır.')
E('showtrunk', r'[#>]$', r'(?:show|sh) interfaces? trunk', 'show interfaces trunk',
  'Switch’teki <b>trunk portlarını</b> ve her birinden hangi VLAN’ların geçtiğini gösterir. Çıktı dört bölümdür: portun modu ve native VLAN’ı; izin verilen VLAN’lar; switch’te var olan ve açık VLAN’lar; gerçekten iletilenler.',
  'Port      Mode     Encapsulation  Status      Native vlan\nGig0/1    on       802.1q         trunking    1\n\nPort      Vlans allowed on trunk\nGig0/1    1-1005\n\nPort      Vlans allowed and active in management domain\nGig0/1    1,10,20',
  'Komut hiçbir şey göstermiyorsa bu switch’te çalışan trunk yoktur: port trunk yapılmamıştır, kapalıdır ya da kablo takılı değildir. Karşı uç da ayrıca kontrol edilir.')
E('subenc', r'\(config-subif\)#', r'encapsulation dot1q (\d+)(?: native)?', 'encapsulation dot1q N',
  'Bu alt arayüze “<b>VLAN $1 etiketli çerçeveler sana aittir</b>” der. Switch’ten trunk ile gelen çerçevelerin üzerinde VLAN numarası yazar; router etikete bakar ve VLAN $1 olanları bu alt arayüze verir, cevabı da aynı etiketle geri yollar. <code>dot1q</code>, 802.1Q etiketleme standardının kısa adıdır.',
  None, 'Bu komut <code>ip address</code>’ten <b>önce</b> yazılmalıdır; sırayı karıştırırsan router IP’yi kabul etmez. Numara, switch’teki VLAN numarasıyla aynı olmalıdır.')
E('iprouting', r'\(config\)#', r'ip routing', 'ip routing',
  'Katman 3 switch’te <b>yönlendirmeyi açar</b>. Bu komuttan önce cihaz sıradan bir switch gibi davranır ve VLAN’lar arasında paket taşımaz; komuttan sonra SVI’lerine verilen adresler arasında router gibi yönlendirme yapar.',
  ('Kontrol', '$D# show ip route\nC    192.168.10.0/24 is directly connected, Vlan10\nC    192.168.20.0/24 is directly connected, Vlan20'),
  'Unutulduğunda her şey doğru görünür ama VLAN’lar birbirine ulaşamaz; <code>show ip route</code> boş ya da “Default gateway is not set” yazar. Router’larda bu ayar zaten açıktır.')

GRP = 'VTP'
E('vtpmode', r'\(config\)#', r'vtp mode (server|client|transparent)', 'vtp mode server | client | transparent',
  lambda m, x: 'Switch’in VTP’deki rolünü belirler. VTP, VLAN listesini bir switch’te oluşturup ötekilere trunk üzerinden kendiliğinden dağıtan protokoldür. ' + {
      'server': '<code>server</code>: VLAN oluşturup silebilir ve listeyi diğerlerine duyurur (varsayılan rol).',
      'client': '<code>client</code>: kendisi VLAN oluşturamaz; sunucudan gelen listeyi alır ve uygular.',
      'transparent': '<code>transparent</code>: kendi VLAN’larını kendisi yönetir, gelen duyuruları uygulamaz ama komşulara aktarır.'}[m.group(1).lower()],
  None, 'Client modundaki switch’te <code>vlan 10</code> yazılırsa <code>VTP VLAN configuration not allowed when device is in CLIENT mode</code> hatası gelir.', GRP)
E('vtpdomain', r'\(config\)#', r'vtp domain (\S+)', 'vtp domain AD',
  'Switch’i <code>$1</code> adlı VTP alanına sokar. Yalnızca <b>aynı alan adını</b> taşıyan switch’ler birbirinin VLAN duyurusunu kabul eder; adı farklı olan duyuruyu görmezden gelir.',
  None, 'Ad büyük/küçük harfe duyarlıdır: <code>USTA</code> ile <code>Usta</code> farklı alanlardır. Bütün switch’lerde harfi harfine aynı yazılır.')
E('vtppw', r'\(config\)#', r'vtp password (\S+)', 'vtp password PAROLA',
  'VTP duyurularına <code>$1</code> parolasını ekler. Parolası uymayan switch’in duyurusu kabul edilmez; böylece ağa sonradan takılan yabancı bir switch VLAN listeni silemez.',
  None, 'Parola bütün switch’lerde aynı olmalıdır; birinde farklıysa o switch VLAN’ları alamaz ve hiçbir hata mesajı da vermez.')
E('showvtp', r'[#>]$', r'show vtp status', 'show vtp status',
  'Switch’in VTP durumunu gösterir: rolü (<code>Operating Mode</code>), alan adı, kaç VLAN bildiği ve <b>yapılandırma sürüm numarası</b> (<code>Configuration Revision</code>). VLAN listesi her değiştiğinde bu sayı bir artar; switch’ler sayısı büyük olanın listesine uyar.',
  'VTP Operating Mode              : Client\nVTP Domain Name                 : USTA\nNumber of existing VLANs        : 8\nConfiguration Revision          : 3',
  'Sunucu ile istemcide <code>Configuration Revision</code> aynıysa eşitlenmişlerdir. İstemcide 0 kalıyorsa alan adı, parola ya da aradaki trunk hatalıdır.')

GRP = 'STP (Spanning Tree)'
E('showstpsum', r'[#>]$', r'show spanning-tree summary', 'show spanning-tree summary',
  'STP’nin genel ayarlarını ve port durumlarının sayısını özetler: hangi STP türü çalışıyor (<code>pvst</code> ya da <code>rapid-pvst</code>), bu switch hangi VLAN’larda kök, PortFast ve BPDU Guard varsayılanda açık mı, kaç port iletimde (<code>Forwarding</code>), kaçı engelli (<code>Blocking</code>).',
  'Switch is in pvst mode\nRoot bridge for: VLAN0001\nName          Blocking Listening Learning Forwarding STP Active\nVLAN0001             0         0        0          3          3', None, GRP)
E('showstp', r'[#>]$', r'show spanning-tree(?: vlan (\d+))?', 'show spanning-tree [vlan N]',
  lambda m, x: 'STP’nin döngüyü önlemek için <b>hangi portu açık bırakıp hangisini kapattığını</b> gösterir%s. Üstte iki kimlik vardır: <code>Root ID</code> (ağın seçilmiş kök switch’i) ve <code>Bridge ID</code> (bu switch’in kendisi). Altta her port için rol ve durum yazar.' % (
      (' (yalnızca VLAN %s için)' % m.group(1)) if m.group(1) else ''),
  'VLAN0001\n  Root ID    Priority    24577\n             Address     0001.C7A4.2B10\n             Cost        4                    ← kök başka bir switch; ona uzaklık\n  Bridge ID  Priority    32769  (priority 32768 sys-id-ext 1)\n\nInterface        Role Sts Cost      Prio.Nbr Type\nGi0/1            Root FWD 4         128.25   P2p    ← köke giden port\nGi0/2            Altn BLK 4         128.26   P2p    ← döngüyü kesen port',
  '<code>Root</code> = köke giden en iyi port, <code>Desg</code> = aşağıya hizmet veren port, <code>Altn</code> + <code>BLK</code> = yedekte bekleyen kapalı port. <code>BLK</code> arıza değildir; STP’nin işini yaptığını gösterir. Kök switch’in kendisinde <code>This bridge is the root</code> satırı çıkar ve bütün portları <code>Desg FWD</code> olur.')
E('stpprio', r'\(config\)#', r'spanning-tree vlan (\d+) priority (\d+)', 'spanning-tree vlan N priority SAYI',
  'Bu switch’in VLAN $1 için STP önceliğini <b>$2</b> yapar. Kök switch seçiminde <b>en düşük</b> öncelik kazanır; varsayılan 32768’dir. Öncelik düşürülünce bu switch kök seçilir; aksi hâlde kök, MAC adresi en küçük olan (genellikle en eski) switch olur.',
  None, 'Değer 4096’nın katı olmalıdır (0, 4096, 8192 …). Başka bir sayı yazarsan switch izin verilen değerleri listeleyip reddeder.')
E('stproot', r'\(config\)#', r'spanning-tree vlan (\d+) root (primary|secondary)', 'spanning-tree vlan N root primary | secondary',
  lambda m, x: 'Öncelik sayısını kendin hesaplamadan, VLAN %s için bu switch’i %s. Bu bir kısayoldur: switch önceliğini kendisi ayarlar (%s).' % (
      m.group(1),
      '<b>kök switch</b> yapar' if m.group(2).lower() == 'primary' else '<b>yedek kök</b> yapar; asıl kök bozulursa kökün yerine bu geçer',
      'genellikle 24576’ya indirir' if m.group(2).lower() == 'primary' else '28672’ye indirir; varsayılan 32768’den iyi, kökün 24576’sından kötü'),
  lambda m, x: ('Kontrol', '$D# show spanning-tree vlan $1\n  Root ID    Priority    24577\n             This bridge is the root') if m.group(2).lower()=='primary' else None,
  'Kök, ağın merkezindeki güçlü switch olmalıdır. Kenardaki bir switch kök olursa trafik gereksiz yere dolaşır.')
E('stpmode', r'\(config\)#', r'spanning-tree mode (rapid-pvst|pvst)', 'spanning-tree mode rapid-pvst',
  'STP türünü <b>Rapid PVST+</b> yapar. Klasik STP’de bir hat koptuğunda yedek portun açılması 30–50 saniye sürer; Rapid sürümde switch’ler birbirine sorup anlaşır ve geçiş birkaç saniyenin altına iner. “PVST”, her VLAN için ayrı ağaç hesaplanır demektir.',
  ('Kontrol', '$D# show spanning-tree\nVLAN0001\n  Spanning tree enabled protocol rstp'),
  'Ağdaki bütün switch’lerde aynı tür seçilir; karışık çalışırlar ama hız avantajı kaybolur.')
E('portfast', r'\(config-if', r'spanning-tree portfast', 'spanning-tree portfast',
  'Bu portun, kablo takılır takılmaz <b>beklemeden</b> iletime geçmesini sağlar. Normalde STP her yeni bağlantıda “döngü var mı?” diye 30 saniye dinler; bilgisayar bu sürede DHCP’den adres alamayabilir. PortFast bu beklemeyi atlar.',
  '%Warning: portfast should only be enabled on ports connected to a single host.\n%Portfast has been configured on FastEthernet0/1 but will only have effect when the interface is in a non-trunking mode.',
  'Çıkan uyarı hata değil, hatırlatmadır: bu komut <b>yalnızca uç cihaz</b> (bilgisayar, yazıcı, sunucu) takılı portlara yazılır. Switch’e giden porta yazarsan kısa süreli döngü oluşabilir.')
E('bpduguard', r'\(config-if', r'spanning-tree bpduguard enable', 'spanning-tree bpduguard enable',
  'Bu porttan bir <b>BPDU</b> (switch’lerin birbirine yolladığı STP mesajı) gelirse portu anında kapatır. Bilgisayar BPDU yollamaz; geliyorsa birisi o prize izinsiz bir switch takmıştır. PortFast açık portların sigortasıdır.',
  ('İhlal olunca', '%SPANTREE-2-BLOCK_BPDUGUARD: Received BPDU on port Fa0/1 with BPDU Guard enabled. Disabling port.\n\n$D# show interfaces fa0/1\nFastEthernet0/1 is down, line protocol is down (err-disabled)'),
  'Kapanan port kendiliğinden açılmaz. Yabancı switch çıkarılır, sonra portta önce <code>shutdown</code>, ardından <code>no shutdown</code> yazılır.')

GRP = 'EtherChannel'
E('chgroup', r'\(config-if', r'channel-group (\d+) mode (active|passive|desirable|auto|on)', 'channel-group N mode active | passive | desirable | auto | on',
  lambda m, x: 'Seçili portları <b>%s numaralı demete</b> (EtherChannel) sokar: birkaç kablo tek bir hızlı hat gibi çalışır, biri kopsa bağlantı sürer ve STP hiçbirini kapatmaz. <code>mode %s</code>: %s' % (
      m.group(1), m.group(2).lower(), {
          'active': 'LACP protokolüyle demeti kendisi teklif eder. Karşı uç <code>active</code> ya da <code>passive</code> olmalıdır.',
          'passive': 'LACP ile teklif bekler, kendisi başlatmaz. Karşı uç <code>active</code> olmalıdır; iki uç da passive ise demet kurulmaz.',
          'desirable': 'Cisco’ya özgü PAgP protokolüyle demeti kendisi teklif eder. Karşı uç <code>desirable</code> ya da <code>auto</code> olmalıdır.',
          'auto': 'PAgP ile teklif bekler, kendisi başlatmaz. Karşı uç <code>desirable</code> olmalıdır; iki uç da auto ise demet kurulmaz.',
          'on': 'hiç pazarlık yapmadan demeti zorla açar. Karşı uç da <code>on</code> olmalıdır.'}[m.group(2).lower()]),
  lambda m, x: ('Kontrol', '$D# show etherchannel summary\nGroup  Port-channel  Protocol    Ports\n' + (
      '%s      Po%s(SU)       PAgP        Fa0/3(P) Fa0/4(P)' if m.group(2).lower() in ('desirable', 'auto') else
      '%s      Po%s(SU)       -           Fa0/1(P) Fa0/2(P)' if m.group(2).lower() == 'on' else
      '%s      Po%s(SU)       LACP        Fa0/1(P) Fa0/2(P)') % (m.group(1), m.group(1))),
  'İki uç aynı protokolü konuşmalıdır: bir uç LACP (active/passive), diğeri PAgP (desirable/auto) ise demet kurulmaz. Demete girecek portların hızı, duplex’i ve VLAN/trunk ayarı aynı olmalıdır.', GRP)
E('showethlb', r'[#>]$', r'show etherchannel load-balance', 'show etherchannel load-balance',
  'Demetteki trafiğin kablolara <b>neye göre</b> dağıtıldığını gösterir (kaynak MAC, hedef MAC, kaynak + hedef IP …). Aynı iki uç arasındaki konuşma hep aynı kablodan gider; farklı konuşmalar farklı kablolara düşer.',
  None, 'Hep aynı iki cihaz konuşuyorsa yük tek kabloda toplanır; <code>port-channel load-balance src-dst-ip</code> ile dağılım çeşitlendirilebilir.')
E('showeth', r'[#>]$', r'show etherchannel summary', 'show etherchannel summary',
  'Switch’teki demetleri, kullanılan protokolü ve üye portların durumunu tek satırda gösterir. Parantez içindeki harfler durumdur.',
  'Group  Port-channel  Protocol    Ports\n------+-------------+-----------+----------------------\n1      Po1(SU)       LACP        Fa0/1(P) Fa0/2(P)\n\nPo1(SU) : S = Katman 2, U = kullanımda        → demet çalışıyor\nFa0/1(P): P = demetin içinde                  → üye sağlıklı\n(D) = kapalı   (s) = askıda   (I) = tek başına, demete girememiş',
  '<code>(SD)</code> ya da üyelerde <code>(I)</code>/<code>(s)</code> görüyorsan iki uçtaki modlar uyuşmuyordur ya da üye portların ayarları birbirinden farklıdır.')
E('polb', r'\(config\)#', r'port-channel load-balance (\S+)', 'port-channel load-balance YÖNTEM',
  lambda m, x: 'Demetteki kablolar arasında trafiğin <b>neye bakılarak paylaştırılacağını</b> seçer. Switch paketleri sırayla dağıtmaz; her paketin bir özelliğine bakıp hep aynı kabloya yollar. Buradaki <code>%s</code> = %s' % (
      m.group(1), {'src-dst-ip': 'kaynak ve hedef IP adresi çiftine göre. Çok sayıda farklı bilgisayar konuşuyorsa en dengeli dağılımı bu verir.',
                   'src-mac': 'kaynak MAC adresine göre (varsayılan).', 'dst-mac': 'hedef MAC adresine göre.',
                   'src-dst-mac': 'kaynak ve hedef MAC çiftine göre.', 'src-ip': 'kaynak IP adresine göre.',
                   'dst-ip': 'hedef IP adresine göre.'}.get(m.group(1).lower(), 'seçilen alana göre.')),
  None, 'Bütün trafik tek bir router’a gidiyorsa hedef MAC hep aynıdır; hedefe göre dağıtım seçersen bütün yük tek kabloya biner.')
E('showpolb', r'[#>]$', r'show port-channel load-balance', 'show port-channel load-balance',
  'Demetin trafiği kablolar arasında şu anda <b>hangi yönteme göre</b> paylaştırdığını gösterir.',
  'EtherChannel Load-Balancing Configuration:\n        src-mac', None)

GRP = 'Port güvenliği'
E('psmax', r'\(config-if', r'switchport port-security maximum (\d+)', 'switchport port-security maximum N',
  'Bu portta en fazla <b>$1</b> farklı MAC adresine izin verir. $1 cihazdan sonra gelen yeni bir MAC “ihlal” sayılır. Varsayılan 1’dir; porta IP telefon ve arkasına bilgisayar takılıyorsa 2 yapılır.', None, None, GRP)
E('pssticky', r'\(config-if', r'switchport port-security mac-address sticky', 'switchport port-security mac-address sticky',
  'Switch’e “bu portta ilk görülen MAC adresi <b>kendiliğinden öğrenilsin ve yapıştırılsın</b>” der. Adresi elle yazmana gerek kalmaz; ilk takılan cihaz portun sahibi olur ve adres yapılandırmaya yazılır.',
  ('show running-config’te', 'interface FastEthernet0/1\n switchport port-security mac-address sticky\n switchport port-security mac-address sticky 0060.5C12.3A01'),
  'Öğrenilen adres çalışan ayarlara yazılır; kalıcı olması için <code>copy running-config startup-config</code> ile kaydedilir, yoksa yeniden başlatmada unutulur.')
E('psviol', r'\(config-if', r'switchport port-security violation (shutdown|restrict|protect)', 'switchport port-security violation shutdown | restrict | protect',
  lambda m, x: 'İzinsiz bir cihaz takıldığında portun <b>nasıl tepki vereceğini</b> seçer. Buradaki <code>%s</code>: %s' % (
      m.group(1).lower(), {
          'shutdown': 'portu tamamen kapatır (err-disabled) ve kayıt düşer. En sert ve varsayılan tepkidir; port elle açılana kadar kimse kullanamaz.',
          'restrict': 'yabancı cihazın çerçevelerini atar, ihlal sayacını artırır ve kayıt düşer; port açık kalır, izinli cihaz çalışmaya devam eder.',
          'protect': 'yabancı cihazın çerçevelerini sessizce atar; sayaç artmaz, kayıt düşmez.'}[m.group(1).lower()]),
  None, '<code>shutdown</code> ile kapanan portu açmak için önce yabancı cihaz çıkarılır, sonra portta <code>shutdown</code> ve <code>no shutdown</code> yazılır.')
E('ps', r'\(config-if', r'switchport port-security', 'switchport port-security',
  'Bu portta <b>port güvenliğini açar</b>. Tek başına yazıldığında varsayılanlarla çalışır: en fazla 1 MAC adresi, ihlalde port kapanır. Alttaki <code>maximum</code>, <code>mac-address</code> ve <code>violation</code> satırları bu komut yazılmadan hiçbir işe yaramaz.',
  ('Port access değilse', 'Command rejected: FastEthernet0/1 is a dynamic port.'),
  'Önce <code>switchport mode access</code> yazılmalıdır. En sık hata: ayrıntı satırlarını yazıp bu açma komutunu unutmak.')
E('showps', r'[#>]$', r'show port-security interface ' + IFN, 'show port-security interface fa0/1',
  '<code>$1</code> portunun güvenlik durumunu gösterir: açık mı, kaç adrese izin var, kaçı öğrenilmiş, son gelen MAC kimin ve <b>kaç ihlal olmuş</b>.',
  'Port Security              : Enabled\nPort Status                : Secure-up\nViolation Mode             : Shutdown\nMaximum MAC Addresses      : 2\nSticky MAC Addresses       : 1\nLast Source Address:Vlan   : 0060.5C12.3A01:1\nSecurity Violation Count   : 0',
  '<code>Port Status: Secure-shutdown</code> görüyorsan port ihlal yüzünden kapanmıştır.')

GRP = 'DHCP Snooping ve ARP denetimi'
E('snoopvlan', r'\(config\)#', r'ip dhcp snooping vlan ([\d,\-]+)', 'ip dhcp snooping vlan N',
  'DHCP Snooping’in <b>$1 numaralı VLAN’da</b> çalışmasını söyler. Genel açma komutu tek başına hiçbir VLAN’ı korumaz; hangi VLAN’ların izleneceği bu satırla tek tek belirtilir.', None, None, GRP)
E('nosnoopopt', r'\(config\)#', r'no ip dhcp snooping information option', 'no ip dhcp snooping information option',
  'Switch’in, bilgisayarlardan gelen DHCP isteklerine <b>Option 82</b> adlı ek bilgiyi eklemesini kapatır. Bu ek, “istek hangi switch’in hangi portundan geldi” notudur; onu beklemeyen DHCP sunucuları isteği geçersiz sayıp atar.',
  None, 'Bu satır yazılmazsa PT’de bilgisayarlar Snooping açıldıktan sonra adres alamaz ve sebebi hiçbir yerde yazmaz. Laboratuvarda her zaman eklenir.')
E('snooptrust', r'\(config-if', r'ip dhcp snooping trust', 'ip dhcp snooping trust',
  'Bu portu <b>güvenilir</b> ilan eder: yalnızca güvenilir porttan gelen DHCP sunucu cevapları (adres teklifi) kabul edilir. Gerçek DHCP sunucusuna ya da ona giden switch’e bakan porta yazılır. Diğer bütün portlar güvenilmezdir; oradan adres dağıtmaya kalkan sahte sunucunun paketleri çöpe gider.',
  None, 'Sunucu tarafındaki portu güvenilir yapmayı unutursan gerçek sunucunun cevapları da atılır ve kimse adres alamaz.')
E('snooprate', r'\(config-if', r'ip dhcp snooping limit rate (\d+)', 'ip dhcp snooping limit rate N',
  'Bu porttan saniyede en fazla <b>$1</b> DHCP paketi geçmesine izin verir; aşılırsa port kapatılır. Bir bilgisayar normalde birkaç saniyede bir paket yollar; saniyede yüzlerce istek yollayıp havuzdaki adresleri tüketen saldırıyı (DHCP starvation) durdurur.', None, None)
E('snoop', r'\(config\)#', r'ip dhcp snooping', 'ip dhcp snooping',
  'DHCP Snooping’i switch’in genelinde <b>açar</b>. Snooping, DHCP trafiğini izleyip “adres dağıtma cevabı yalnızca izin verdiğim porttan gelebilir” kuralını uygular; ağa takılan sahte DHCP sunucusunun bilgisayarlara yanlış ağ geçidi vermesini önler.',
  None, 'Bu komut tek başına hiçbir şey korumaz: ardından <code>ip dhcp snooping vlan N</code> ile VLAN belirtilmeli ve sunucu portu <code>trust</code> yapılmalıdır.')
E('showsnoopbind', r'[#>]$', r'show ip dhcp snooping binding', 'show ip dhcp snooping binding',
  'Switch’in DHCP trafiğini izleyerek tuttuğu <b>eşleşme tablosunu</b> gösterir: hangi MAC adresi, hangi IP adresini, hangi VLAN’da ve hangi portta aldı. Dinamik ARP Denetimi sahte ARP’ı bu tabloya bakarak yakalar.',
  'MacAddress          IpAddress        Lease(sec)  Type           VLAN  Interface\n00:60:5C:12:3A:01   192.168.1.11     86400       dhcp-snooping  1     FastEthernet0/2', 'Adresi elle (Static) verilmiş bilgisayarlar bu tabloda yer almaz.')
E('showsnoop', r'[#>]$', r'show ip dhcp snooping', 'show ip dhcp snooping',
  'DHCP Snooping’in durumunu gösterir: açık mı, hangi VLAN’larda çalışıyor, Option 82 eklemesi açık mı, hangi portlar güvenilir ve portlardaki hız sınırı ne.',
  'Switch DHCP snooping is enabled\nDHCP snooping is configured on following VLANs:\n1\nInsertion of option 82 is disabled\nInterface                  Trusted    Rate limit (pps)\nFastEthernet0/1            yes        unlimited\nFastEthernet0/2            no         5', None)
E('daivlan', r'\(config\)#', r'ip arp inspection vlan ([\d,\-]+)', 'ip arp inspection vlan N',
  '$1 numaralı VLAN’da <b>Dinamik ARP Denetimi</b>’ni (DAI) açar. Switch her ARP mesajındaki “şu IP benim, MAC’im şu” iddiasını DHCP Snooping tablosuyla karşılaştırır; tabloya uymayan mesajı atar. Böylece “ağ geçidi benim” diye yalan söyleyip trafiği kendi üzerinden geçiren saldırı (ARP zehirleme) durur.',
  None, 'DAI, DHCP Snooping tablosu olmadan çalışmaz; önce Snooping açık ve tablo dolu olmalıdır. Adresi elle verilmiş cihazların ARP’ı da atılır.')
E('daitrust', r'\(config-if', r'ip arp inspection trust', 'ip arp inspection trust',
  'Bu porttan gelen ARP mesajlarının <b>denetlenmeden</b> geçmesine izin verir. Router’a ya da başka bir switch’e giden hatlara yazılır; o cihazların adresi DHCP’den alınmadığı için tabloda kayıtları yoktur ve denetlenirlerse ARP’ları atılır.', None, None)
E('showdai', r'[#>]$', r'show ip arp inspection', 'show ip arp inspection',
  'Dinamik ARP Denetimi’nin hangi VLAN’larda açık olduğunu ve kaç ARP mesajını geçirip (<code>Forwarded</code>) kaçını attığını (<code>Dropped</code>) gösterir. <code>Dropped</code> sayısı artıyorsa ağda sahte ARP yollayan ya da adresi elle verilmiş bir cihaz vardır.', None, None)
