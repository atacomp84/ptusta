# -*- coding: utf-8 -*-
"""Sözlük 3: yönlendirme (statik, RIP, OSPF, EIGRP, BGP, HSRP) ve DHCP/NAT/ACL."""
from gloss_core import *

GRP = 'Statik yönlendirme'


def _iproute(m, x):
    net, mask, nh, ad = m.group(1), m.group(2), m.group(3), m.group(4)
    p = plen(mask)
    if net == '0.0.0.0' and mask == '0.0.0.0':
        s = ('<b>Varsayılan rotadır</b>: “tablomda yeri olmayan her paketi <code>%s</code> adresine yolla” demektir. '
             'Dört sıfır + dört sıfır “bütün adresler” anlamına gelir. İnternet çıkışı böyle tanımlanır; router dünyadaki bütün ağları tek tek bilemez.') % nh
    else:
        n = ipaddress.ip_network(net + '/' + mask, strict=False)
        s = ('Router’a elle bir yol öğretir: “<code>%s</code> ağına (%s – %s) gidecek paketleri <code>%s</code> adresindeki komşu router’a ver.” '
             'Üç parçası vardır: hedef ağ, hedef ağın maskesi (<code>%s</code> = /%d) ve <b>sonraki durak</b>. Sonraki durak, komşu router’ın sana bakan arayüzünün adresidir; hedefteki bilgisayarın adresi değildir.') % (
            str(n), n[0], n[-1], nh, mask, p)
        if p < 24:
            s += ' Bu maske birden çok ağı tek satırda kapsar (<b>özet rota</b>): tablo kısalır.'
    if ad:
        s += (' Sondaki <code>%s</code> <b>yönetimsel uzaklıktır</b>: bu rotanın güven puanı (küçük olan tercih edilir; statik rotanın varsayılanı 1). '
              'Puanı büyütülen rota tabloda görünmez, asıl rota kaybolunca devreye girer: buna <b>kayan (yedek) rota</b> denir.') % ad
    return s


E('iproute', r'\(config\)#', r'ip route ' + IP + ' ' + IP + ' ' + IP + r'(?: (\d+))?', 'ip route HEDEF-AĞ MASKE SONRAKİ-DURAK [UZAKLIK]', _iproute,
  lambda m, x: ('Kontrol', '$D# show ip route\n%s' % (
      'S*   0.0.0.0/0 [1/0] via %s\nGateway of last resort is %s to network 0.0.0.0' % (m.group(3), m.group(3)) if m.group(1) == '0.0.0.0'
      else 'S    %s/%d [%s/0] via %s' % (m.group(1), plen(m.group(2)), m.group(4) or '1', m.group(3)))) if not m.group(4) else None,
  'Rota tek yönlüdür: gidiş yolu burada yazıldı, <b>dönüş yolu karşı router’a da yazılmalıdır</b>; yoksa ping gider, cevap dönemez. Sonraki durak adresine ulaşılamıyorsa (arayüz kapalıysa) rota tabloya hiç girmez.', GRP)
E('showiproute', r'[#>]$', r'(?:show|sh) ip route(?: (ospf|rip|eigrp|bgp|static|connected))?', 'show ip route',
  lambda m, x: 'Router’ın <b>yönlendirme tablosunu</b> gösterir%s: bildiği her ağ ve o ağa hangi yoldan gideceği. Router bir paketi iletirken yalnızca bu tabloya bakar; hedef ağ burada yoksa paketi atar. Her satırın başındaki harf, yolun nereden öğrenildiğini söyler.' % (
      (' (yalnızca <code>%s</code> ile öğrenilenleri)' % m.group(1)) if m.group(1) else ''),
  'C    192.168.1.0/24 is directly connected, GigabitEthernet0/0\nS    192.168.2.0/24 [1/0] via 10.0.0.2\nO    192.168.3.0/24 [110/2] via 10.0.0.2, 00:01:12, GigabitEthernet0/1\n\nC = doğrudan bağlı   L = arayüzün kendi adresi   S = statik (elle)   S* = varsayılan rota\nR = RIP   O = OSPF   D = EIGRP   B = BGP\n[110/2] → 110: yönetimsel uzaklık (kaynağın güven puanı), 2: metrik (yolun maliyeti)',
  'Beklenen ağ tabloda yoksa sorun rotadadır; varsa ama ping geçmiyorsa sorun dönüş yolunda ya da hedef cihazdadır.')

GRP = 'RIP'
E('routerrip', r'\(config', r'router rip', 'router rip',
  'RIP yönlendirme protokolünü başlatır ve ayar moduna girer; satır başı <code>(config-router)#</code> olur. Dinamik yönlendirmede rotalar elle yazılmaz: router’lar bildikleri ağları komşularına anlatır, tablo kendiliğinden dolar. RIP en basitidir; “en az router’dan geçen yol en iyisidir” der.', None, None, GRP)
E('ripver', r'\(config-router\)#', r'version (\d)', 'version 2',
  'RIP’in <b>$1. sürümünü</b> kullandırır. Sürüm 1 duyurularında maske göndermez, bu yüzden alt ağlara bölünmüş (subnetting yapılmış) ağlarda yanlış çalışır. Sürüm 2 maskeyi de gönderir; her zaman 2 seçilir.', None,
  'Komşu router’lar aynı sürümde olmalıdır; biri 1, diğeri 2 ise birbirlerinin duyurusunu anlamazlar.')
E('noautosum', r'\(config-router\)#', r'no auto-summary', 'no auto-summary',
  'Otomatik özetlemeyi kapatır. Açıkken router, alt ağları duyururken maskeyi eski sınıf sınırına yuvarlar: 10.0.12.0/30 yerine “10.0.0.0/8 bende” der. Aynı büyük ağın parçaları farklı router’ların arkasındaysa herkes aynı şeyi iddia eder ve paketler yanlış yere gider. Bu komut, ağların gerçek maskeleriyle duyurulmasını sağlar.', None,
  'RIP sürüm 2 ve EIGRP’de alt ağ kullanıyorsan bu satırı alışkanlık edin.')
E('ripnet', r'\(config-router\)#', r'network ' + IP, 'network AĞ  (RIP)',
  'RIP’e iki şey söyler: “adresi <code>$1</code> ağında olan arayüzlerimde RIP konuş” ve “bu ağı komşularıma duyur.” Router’a <b>doğrudan bağlı</b> her ağ için bir satır yazılır; uzak ağlar yazılmaz, onları RIP kendisi öğrenir. RIP’te maske yazılmaz; ağ, sınıfının sınırıyla yazılır (10.x.x.x için <code>10.0.0.0</code>).',
  ('Kontrol', '$D# show ip route rip\nR    192.168.2.0/24 [120/1] via 10.0.12.2, 00:00:14, GigabitEthernet0/1'),
  'Arayüzün IP adresi değil, ağ adresi yazılır. Unutulan ağ komşulara duyurulmaz ve ona kimse ulaşamaz.')

GRP = 'OSPF'
E('routerospf', r'\(config', r'router ospf (\d+)', 'router ospf SÜREÇ-NO',
  'OSPF yönlendirme protokolünü başlatır ve ayar moduna girer. Sondaki <code>$1</code> <b>süreç numarasıdır</b>: yalnızca bu router’ın içinde anlam taşır, komşularla aynı olmak zorunda değildir (karışmasın diye genelde hepsinde 1 yazılır). OSPF her router’a ağın tam haritasını çıkarttırır ve en hızlı (maliyeti en düşük) yolu seçer.', None, None, GRP)
E('routerid', r'\(config-(?:router|rtr)\)#', r'router-id ' + IP, 'router-id A.B.C.D',
  'Router’ın OSPF içindeki <b>kimlik numarasını</b> <code>$1</code> yapar. IP adresi biçimindedir ama bir adres değildir; ona ping atılmaz, yalnızca addır. Komşu tablolarında router’lar bu numarayla görünür; <code>1.1.1.1</code>, <code>2.2.2.2</code> gibi kolay okunan değerler seçilir.',
  ('OSPF zaten çalışıyorsa', 'Reload or use "clear ip ospf process" command, for this to take effect'),
  'Her router’ın kimliği farklı olmalıdır; iki router aynı kimliği kullanırsa komşuluk kurulmaz. IPv6 OSPF’te (OSPFv3) router’da hiç IPv4 adresi yoksa bu komut zorunludur.')
E('ospfnet', r'\(config-router\)#', r'network ' + IP + ' ' + IP + r' area (\d+)', 'network AĞ WILDCARD area N',
  lambda m, x: 'OSPF’e “adresi %s içinde olan arayüzlerimde OSPF’i aç, bu ağı duyur ve bu arayüzleri <b>alan %s</b> içine koy” der. Ortadaki <code>%s</code> <b>wildcard maskedir</b>: alt ağ maskesinin tersidir (255’ten çıkar). 0 olan basamak “aynı olmalı”, 255 olan “fark etmez” demektir. <code>area %s</code>: OSPF büyük ağları alanlara böler; küçük ağda her şey omurga alanı olan alan 0’dadır.' % (
      wild(m.group(1), m.group(2)), m.group(3), m.group(2), m.group(3)),
  ('Kontrol', '$D# show ip ospf neighbor\nNeighbor ID     Pri   State           Dead Time   Address         Interface\n2.2.2.2           1   FULL/DR         00:00:33    10.0.12.2       GigabitEthernet0/1'),
  'Alt ağ maskesi yazarsan (<code>255.255.255.0</code>) komut kabul edilir ama yanlış arayüzleri seçer. Komşu router’la aynı hatta ikisi de aynı alan numarasını yazmalıdır; farklıysa komşu olamazlar.')
E('passive', r'\(config-router\)#', r'passive-interface ' + IFN, 'passive-interface ARAYÜZ',
  '<code>$1</code> arayüzünden yönlendirme protokolü mesajı (hello, güncelleme) <b>gönderilmesini durdurur</b>; o arayüzün ağı ise duyurulmaya devam eder. Arkasında yalnızca bilgisayarların olduğu LAN arayüzlerine yazılır: orada konuşacak router yoktur, mesaj göndermek hem gereksizdir hem de ağ bilgisini dinleyen birine sızdırır.',
  None, 'Yanlışlıkla iki router’ı birbirine bağlayan arayüze yazarsan komşuluk kopar ve o yönden öğrenilen bütün rotalar kaybolur.')
E('showospfnei', r'[#>]$', r'show ip ospf neighbor', 'show ip ospf neighbor',
  'Bu router’ın OSPF ile <b>komşu olduğu router’ları</b> listeler. OSPF çalışmıyorsa ilk bakılan yerdir: komşu yoksa rota da yoktur.',
  'Neighbor ID     Pri   State           Dead Time   Address         Interface\n2.2.2.2           1   FULL/DR         00:00:33    10.0.12.2       GigabitEthernet0/1\n\nNeighbor ID : komşunun router-id’si\nState FULL  : haritalar eşitlendi, komşuluk tamam\n/DR /BDR /DROTHER : komşunun o hattaki rolü\nDead Time   : bu süre içinde hello gelmezse komşu ölü sayılır',
  'Liste boşsa ya da durum <code>FULL</code> değilse sırayla şunlara bakılır: iki uç birbirine ping atıyor mu, <code>network</code> satırı doğru mu, alan numarası aynı mı, arayüz passive mi, hello süreleri aynı mı.')
E('showospfint', r'[#>]$', r'show ip ospf interface ' + IFN, 'show ip ospf interface ARAYÜZ',
  '<code>$1</code> arayüzünün OSPF ayarlarını gösterir: hangi alanda, maliyeti (<code>Cost</code>) ne, bu hattaki rolü (DR/BDR), önceliği ve hello/dead süreleri.',
  'GigabitEthernet0/0 is up, line protocol is up\n  Internet address is 10.0.0.1/24, Area 0\n  Router ID 1.1.1.1, Network Type BROADCAST, Cost: 1\n  State DR, Priority 255\n  Timer intervals configured, Hello 10, Dead 40', 'İki komşunun <code>Hello</code> ve <code>Dead</code> süreleri farklıysa komşuluk kurulmaz; iki taraftaki bu satır karşılaştırılır.')
E('showipprot', r'[#>]$', r'show ip protocols', 'show ip protocols',
  'Router’da <b>hangi yönlendirme protokollerinin çalıştığını</b> ve ayarlarını özetler: protokolün adı ve numarası, router-id, <code>network</code> ile dahil edilen ağlar, pasif arayüzler ve bilgi alınan komşular. “network satırlarını doğru yazmış mıyım?” sorusunu tek ekranda cevaplar.',
  'Routing Protocol is "ospf 1"\n  Router ID 1.1.1.1\n  Routing for Networks:\n    192.168.1.0 0.0.0.255 area 0\n    10.0.12.0 0.0.0.3 area 0', None)
E('ospfprio', r'\(config-if', r'ip ospf priority (\d+)', 'ip ospf priority N',
  lambda m, x: 'Bu arayüzün <b>DR seçimindeki önceliğini</b> %s yapar. Aynı switch’e bağlı birkaç OSPF router’ı varsa aralarından bir “sözcü” (DR) ve bir yedek (BDR) seçilir; önceliği <b>en yüksek</b> olan kazanır (0–255, varsayılan 1).%s' % (
      m.group(1), ' <code>0</code>, “ben asla DR olmam” demektir.' if m.group(1) == '0' else ''),
  None, 'Seçim bir kez yapılır ve kendiliğinden yenilenmez: önceliği değiştirdikten sonra <code>clear ip ospf process</code> ile seçim yeniden yaptırılır.')
E('ospfcost', r'\(config-if', r'ip ospf cost (\d+)', 'ip ospf cost N',
  'Bu arayüzden çıkmanın OSPF <b>maliyetini</b> elle $1 yapar. OSPF hedefe giden yollardaki maliyetleri toplar ve toplamı en küçük olanı seçer; normalde maliyeti hat hızından kendisi hesaplar. Maliyet büyütülünce router bu hattı yalnızca başka yol kalmadığında kullanır.',
  ('Kontrol', 'R2# show ip route ospf\nO    192.168.1.0/24 [110/51] via 10.0.0.1      ← 51: yolun toplam maliyeti'), None)
E('ospfhello', r'\(config-if', r'ip ospf hello-interval (\d+)', 'ip ospf hello-interval SANİYE',
  'Bu arayüzden <b>hello</b> (“buradayım”) mesajının kaç saniyede bir gönderileceğini $1 saniye yapar (Ethernet’te varsayılan 10). Dead süresi kendiliğinden bunun dört katı olur. Süre kısaldıkça kopan komşu daha çabuk fark edilir.',
  None, 'Hattın iki ucunda aynı değer olmalıdır. Yalnızca bir uçta değiştirirsen komşuluk düşer ve konsola <code>%OSPF-5-ADJCHG … Dead timer expired</code> yazılır.')
E('noospfhello', r'\(config-if', r'no ip ospf hello-interval', 'no ip ospf hello-interval',
  'Elle verilen hello süresini kaldırır; arayüz varsayılan değere (10 saniye) döner. Başındaki <code>no</code>, bir ayarı geri almanın genel yoludur.', None, None)
E('clearospf', r'#$', r'clear ip ospf process', 'clear ip ospf process',
  'OSPF’i <b>yeniden başlatır</b>: bütün komşuluklar düşürülür ve sıfırdan kurulur. Router-id ya da öncelik gibi yalnızca başlangıçta okunan ayarları değiştirdikten sonra, değişikliğin geçerli olması için kullanılır.',
  '$D# clear ip ospf process\nReset ALL OSPF processes? [no]: yes\n%OSPF-5-ADJCHG: Process 1, Nbr 2.2.2.2 on GigabitEthernet0/0 from FULL to DOWN\n%OSPF-5-ADJCHG: Process 1, Nbr 2.2.2.2 on GigabitEthernet0/0 from LOADING to FULL',
  'Soruya <code>yes</code> yazılır; yalnızca Enter’a basılırsa cevap <code>no</code> sayılır ve hiçbir şey olmaz. Komşuluklar birkaç saniyeliğine kesilir.')

GRP = 'EIGRP'
E('routereigrp', r'\(config', r'router eigrp (\d+)', 'router eigrp AS-NO',
  'EIGRP yönlendirme protokolünü başlatır. Sondaki <code>$1</code> <b>otonom sistem (AS) numarasıdır</b> ve OSPF’teki süreç numarasından farklı olarak <b>bütün router’larda aynı olmak zorundadır</b>; numarası farklı router’lar birbirini komşu kabul etmez.', None,
  'Bir router’da 100, diğerinde 10 yazarsan hiçbir hata mesajı çıkmaz, yalnızca komşuluk kurulmaz.', GRP)
E('eigrpnet', r'\(config-router\)#', r'network ' + IP + ' ' + IP, 'network AĞ WILDCARD  (EIGRP)',
  lambda m, x: 'EIGRP’ye “adresi %s içinde olan arayüzlerimde EIGRP’yi aç ve bu ağı komşulara duyur” der. İkinci sayı <b>wildcard maskedir</b> (alt ağ maskesinin tersi): <code>%s</code>. Router’a doğrudan bağlı her ağ için bir satır yazılır.' % (
      wild(m.group(1), m.group(2)), m.group(2)),
  ('Komşu bulununca', '%DUAL-5-NBRCHANGE: IP-EIGRP 100: Neighbor 10.0.12.2 (GigabitEthernet0/1) is up: new adjacency'),
  'Wildcard yazılmazsa EIGRP ağı sınıf sınırına yuvarlar ve istenmeyen arayüzleri de içeri alır.')
E('showeigrpnei', r'[#>]$', r'show ip eigrp neighbors', 'show ip eigrp neighbors',
  'Bu router’ın EIGRP komşularını listeler: komşunun adresi, hangi arayüzden görüldüğü, ne kadar süredir komşu olduğu (<code>Uptime</code>). Liste boşsa AS numarasını ve <code>network</code> satırları kontrol edilir.',
  'IP-EIGRP neighbors for process 100\nH   Address         Interface      Hold Uptime    SRTT   RTO   Q   Seq\n0   10.0.12.2       Gig0/1         12   00:03:41  40     1000  0   7', None)
E('showeigrptopo', r'[#>]$', r'show ip eigrp topology', 'show ip eigrp topology',
  'EIGRP’nin bildiği <b>bütün yolları</b> gösterir; yalnızca seçilen en iyi yolu değil, hazırda beklettiği yedekleri de. En iyi yol <i>successor</i>, şartı sağlayan yedek <i>feasible successor</i> adını alır. EIGRP’yi hızlı yapan budur: asıl yol kopunca yedek hesap yapmadan anında devreye girer.',
  'P 192.168.3.0/24, 1 successors, FD is 3328\n         via 10.0.12.2 (3328/3072), GigabitEthernet0/1      ← seçilen yol\n         via 10.0.13.2 (2560512/2816), GigabitEthernet0/2   ← yedek\n\nP = Passive: yol sağlam, hesap bitmiş (iyi durum budur)\n(3328/3072) = benim toplam maliyetim / komşunun bildirdiği maliyet\nYedek sayılma şartı: komşunun bildirdiği maliyet, FD’den küçük olmalı (2816 < 3328)',
  '<code>A</code> (Active) görürsen router o ağ için hâlâ yol arıyordur; uzun sürüyorsa bir sorun vardır.')

GRP = 'BGP'
E('routerbgp', r'\(config', r'router bgp (\d+)', 'router bgp AS-NO',
  'BGP’yi başlatır ve bu router’ın <b>$1 numaralı otonom sisteme</b> (AS) ait olduğunu bildirir. Otonom sistem, tek bir kurumun yönettiği ağların tamamıdır (bir servis sağlayıcı, bir üniversite). BGP, bu büyük ağların birbirine yol duyurduğu, interneti ayakta tutan protokoldür. 64512–65534 arası numaralar özel kullanıma ayrılmıştır; laboratuvarda bunlar kullanılır.', None, None, GRP)
E('bgpnei', r'\(config-router\)#', r'neighbor ' + IP + r' remote-as (\d+)', 'neighbor KOMŞU-IP remote-as AS-NO',
  'BGP’de komşular kendiliğinden bulunmaz; <b>elle tanıtılır</b>. Bu satır “<code>$1</code> adresindeki router benim komşumdur ve o <b>AS $2</b> içindedir” der. Komşunun AS numarası seninkinden farklıysa bu, iki kurum arasındaki bağlantıdır (eBGP).',
  ('Komşuluk kurulunca', '%BGP-5-ADJCHANGE: neighbor $1 Up'),
  'Karşı router’da da seni gösteren satır olmalıdır ve iki taraf birbirinin AS numarasını doğru yazmalıdır; yoksa komşuluk hiç kurulmaz. Önce komşunun adresine ping at.')
E('bgpnet', r'\(config-router\)#', r'network ' + IP + ' mask ' + IP, 'network AĞ mask MASKE  (BGP)',
  lambda m, x: 'BGP’ye “<code>%s/%d</code> ağını komşu otonom sistemlere duyur” der. OSPF ve EIGRP’den farkı: burada wildcard değil <b>gerçek alt ağ maskesi</b> yazılır ve bu satır hiçbir arayüzde protokol açmaz, yalnızca duyurulacak ağı seçer.' % (m.group(1), plen(m.group(2))),
  lambda m, x: ('Karşı router’da', 'R2# show ip route\nB    %s/%d [20/0] via …' % (m.group(1), plen(m.group(2)))),
  'Ağ, yönlendirme tablonda <b>tam bu maskeyle</b> bulunmalıdır; yoksa BGP onu duyurmaz ve hiçbir uyarı da vermez.')
E('showbgpsum', r'[#>]$', r'show ip bgp summary', 'show ip bgp summary',
  'BGP komşularını ve her biriyle komşuluğun durumunu özetler. En önemli sütun sondakidir: <code>State/PfxRcd</code>.',
  'Neighbor        V    AS MsgRcvd MsgSent   TblVer  InQ OutQ Up/Down  State/PfxRcd\n203.0.113.2     4 65002      12      11        3    0    0 00:07:15        1\n\nSon sütunda SAYI varsa   → komşuluk kurulmuş; sayı, komşudan öğrenilen ağ adedi\nSon sütunda Idle / Active → komşuluk KURULMAMIŞ (Active “çalışıyor” demek değildir)',
  '<code>Active</code> kelimesi yanıltıcıdır: router komşuya bağlanmayı deniyor ama başaramıyor demektir.')
E('showbgp', r'[#>]$', r'show ip bgp', 'show ip bgp',
  'BGP tablosunu gösterir: BGP ile bilinen her ağ, o ağa gidilecek sonraki durak ve yolun geçtiği otonom sistemlerin listesi (<code>Path</code>).',
  '   Network          Next Hop            Metric LocPrf Weight Path\n*> 192.168.1.0/24   0.0.0.0                  0         32768 i\n*> 192.168.2.0/24   203.0.113.2              0             0 65002 i\n\n*  = geçerli yol     > = seçilen en iyi yol\nNext Hop 0.0.0.0 = bu ağı ben duyuruyorum\nPath 65002 i     = bu ağa AS 65002 üzerinden gidilir', None)

GRP = 'HSRP (ağ geçidi yedekliliği)'
E('hsrpip', r'\(config-if', r'standby (\d+) ip ' + IP, 'standby GRUP ip SANAL-IP',
  'Bu arayüzü <b>$1 numaralı HSRP grubuna</b> sokar ve grubun <b>sanal IP adresini</b> <code>$2</code> yapar. İki router aynı sanal adresi paylaşır; bilgisayarlar ağ geçidi olarak router’ların kendi adresini değil bu sanal adresi yazar. Aktif router bozulursa yedek aynı adresi devralır, bilgisayarlarda hiçbir ayar değişmez.',
  ('Kontrol', '$D# show standby brief\nInterface   Grp  Pri P State    Active          Standby         Virtual IP\nGig0/0      $1    110 P Active   local           192.168.1.253   $2'),
  'Sanal adres, arayüzün kendi adresiyle aynı ağda olmalı ama hiçbir cihazın gerçek adresi olmamalıdır. İki router’da grup numarası ve sanal adres aynı yazılır.')
E('hsrpprio', r'\(config-if', r'standby (\d+) priority (\d+)', 'standby GRUP priority N',
  'Bu router’ın $1 numaralı gruptaki önceliğini <b>$2</b> yapar. Önceliği <b>yüksek</b> olan router aktif olur (varsayılan 100, aralık 0–255). Hangi router’ın asıl ağ geçidi olacağını bu sayı belirler.', None,
  'Öncelikler eşitse arayüz IP adresi büyük olan kazanır.')
E('hsrppre', r'\(config-if', r'standby (\d+) preempt', 'standby GRUP preempt',
  '“Önceliğim daha yüksekse aktifliği <b>geri alırım</b>” der. Bu komut yokken, bozulup geri gelen asıl router önceliği yüksek olsa bile yedekte bekler; görev, onun yokluğunda devralan router’da kalır. <code>preempt</code> ile asıl router döndüğünde görevi yeniden üstlenir.',
  ('Geri alırken', '%HSRP-6-STATECHANGE: GigabitEthernet0/0 Grp $1 state Standby -> Active'), None)
E('showstandbybr', r'[#>]$', r'show standby brief', 'show standby brief',
  'HSRP gruplarını tek satırda özetler: grup numarası, öncelik, preempt açık mı (<code>P</code>), bu router’ın durumu, aktif ve yedek router’ın adresi ve sanal IP.',
  'Interface   Grp  Pri P State    Active          Standby         Virtual IP\nGig0/0      1    110 P Active   local           192.168.1.253   192.168.1.254', 'İki router da <code>Active</code> görünüyorsa birbirlerinin hello mesajını duymuyorlardır: aralarındaki switch bağlantısı kontrol edilir.')
E('showstandby', r'[#>]$', r'show standby', 'show standby',
  'HSRP’nin ayrıntılı durumunu gösterir: bu router aktif mi yedek mi (<code>State</code>), sanal IP ve sanal MAC adresi, öncelik, preempt açık mı, aktif ve yedek router kim.',
  'GigabitEthernet0/0 - Group 1\n  State is Active\n  Virtual IP address is 192.168.1.254\n  Active virtual MAC address is 0000.0C07.AC01\n  Preemption enabled\n  Active router is local\n  Standby router is 192.168.1.253\n  Priority 110 (configured 110)', None)

GRP = 'DHCP'
E('dhcpexcl', r'\(config\)#', r'ip dhcp excluded-address ' + IP + r'(?: ' + IP + ')?', 'ip dhcp excluded-address İLK [SON]',
  lambda m, x: 'DHCP sunucusuna “%s <b>kimseye dağıtma</b>” der. Router’ın, switch’in, sunucunun, yazıcının elle verilmiş sabit adresleri bu aralıkta tutulur; DHCP aynı adresi bir bilgisayara da verirse iki cihaz çakışır.' % (
      ('<code>%s</code> ile <code>%s</code> arasındaki adresleri' % (m.group(1), m.group(2))) if m.group(2) else '<code>%s</code> adresini' % m.group(1)),
  None, 'Bu komut havuzun içinde değil, genel yapılandırma modunda (<code>(config)#</code>) yazılır. Havuzu oluşturmadan <b>önce</b> yaz ki bu arada adres dağıtılmasın.', GRP)
E('dhcppool', r'\(config', r'ip dhcp pool (\S+)', 'ip dhcp pool AD',
  '<code>$1</code> adında bir <b>adres havuzu</b> oluşturur ve içine girer; satır başı <code>(dhcp-config)#</code> olur. Havuz, router’ın bilgisayarlara kendiliğinden dağıtacağı ayarların paketidir: hangi ağdan adres verilecek, ağ geçidi ne, DNS sunucusu ne. Ad yalnızca senin içindir.', None,
  'Havuz adı büyük/küçük harfe duyarlıdır; aynı havuzu düzenlemek için adı harfi harfine aynı yazılmalıdır, yoksa ikinci bir havuz açılır.')
E('dhcpnet', r'\(dhcp-config\)#', r'network ' + IP + ' ' + IP, 'network AĞ MASKE  (DHCP havuzu)',
  lambda m, x: 'Havuzun <b>hangi ağdan adres dağıtacağını</b> belirler: <code>%s</code> ağı, yani %s – %s arası (dışarıda bıraktıkların hariç). Router, isteğin geldiği arayüzünün adresine bakar ve o ağa uyan havuzdan adres verir. Burada wildcard değil <b>normal alt ağ maskesi</b> yazılır.' % netinfo(m.group(1), m.group(2))[:3],
  None, 'Router’ın o ağa bakan arayüzünde aynı ağdan bir IP adresi yoksa havuz hiç kullanılmaz.')
E('dhcpgw', r'\(dhcp-config\)#', r'default-router ' + IP, 'default-router IP',
  'Bilgisayarlara dağıtılacak <b>varsayılan ağ geçidi</b> adresini <code>$1</code> yapar. Bu, router’ın o ağa bakan arayüzünün adresidir; bilgisayar kendi ağı dışındaki her yere bu adres üzerinden çıkar.',
  ('Bilgisayarda', 'C:\\> ipconfig\nDefault Gateway.......: $1'),
  'Unutulursa bilgisayarlar adres alır ve kendi aralarında konuşur ama başka hiçbir ağa çıkamaz.')
E('dhcpdns', r'\(dhcp-config\)#', r'dns-server ' + IP, 'dns-server IP',
  'Bilgisayarlara dağıtılacak <b>DNS sunucusu</b> adresini <code>$1</code> yapar. Bilgisayar bir adı (ör. www.usta.local) IP adresine çevirmek için bu sunucuya sorar.', None,
  'Yazılmazsa bilgisayarlar IP adresiyle her yere ulaşır ama adla (tarayıcıya site adı yazarak) hiçbir yere ulaşamaz.')
E('showdhcpbind', r'[#>]$', r'show ip dhcp binding', 'show ip dhcp binding',
  'DHCP sunucusunun <b>kime hangi adresi verdiğini</b> listeler: IP adresi ve onu alan bilgisayarın MAC adresi. Bilgisayarlar adres aldıkça liste dolar.',
  'IP address       Client-ID/              Lease expiration        Type\n                 Hardware address\n192.168.1.11     0060.5C12.3A01           --                     Automatic\n192.168.1.12     0001.C7A4.2B10           --                     Automatic', 'Liste boşsa hiçbir istek router’a ulaşmamıştır: bilgisayar DHCP’ye ayarlı mı, aradaki switch portu doğru VLAN’da mı?')
E('showdhcppool', r'[#>]$', r'show ip dhcp pool', 'show ip dhcp pool',
  'Havuzların özetini gösterir: havuzun adı, toplam adres sayısı, kaçının dağıtıldığı (<code>Leased addresses</code>) ve adres aralığı.',
  'Pool LAN-POOL :\n Total addresses                : 254\n Leased addresses               : 2\n 1 subnet is currently in the pool\n Current index        IP address range                    Leased/Excluded/Total\n 192.168.1.1          192.168.1.1      - 192.168.1.254     2    / 10    / 254', None)
E('helper', r'\(config-(?:sub)?if', r'ip helper-address ' + IP, 'ip helper-address SUNUCU-IP',
  'Bu arayüze gelen DHCP isteklerini alıp <code>$1</code> adresindeki sunucuya <b>iletir</b>. Bilgisayar adres isterken yayın (broadcast) yapar; yayın router’dan geçmez. DHCP sunucusu başka bir ağdaysa istek ona hiç ulaşmaz. Bu komut router’ı aracı yapar: yayını alır, sunucuya doğrudan gönderir, cevabı bilgisayara geri verir.',
  None, 'Sunucuya bakan arayüze değil, <b>bilgisayarların bulunduğu</b> ağa bakan arayüze (ya da SVI’ye) yazılır. Sunucuda o ağ için ayrı bir havuz bulunmalıdır.')

GRP = 'ACL (erişim kontrol listeleri)'
PORTS = {'80': 'HTTP, web', '443': 'HTTPS, şifreli web', '53': 'DNS', 'domain': 'DNS, 53', '21': 'FTP', 'ftp': 'FTP, 21',
         '22': 'SSH', '23': 'Telnet', 'telnet': 'Telnet, 23', 'www': 'HTTP, 80', '25': 'SMTP, e-posta', '110': 'POP3, e-posta'}


def _spec(tok):
    """Kaynak/hedef tanımını çöz: any | host IP | IP WILD. (açıklama, kalan)"""
    if not tok:
        return None, tok
    if tok[0] == 'any':
        return 'herkes (<code>any</code>)', tok[1:]
    if tok[0] == 'host' and len(tok) > 1:
        return 'yalnızca <code>%s</code> adresli tek cihaz (<code>host</code>)' % tok[1], tok[2:]
    if len(tok) > 1 and re.match(r'^\d+\.\d+\.\d+\.\d+$', tok[1]):
        return wild(tok[0], tok[1]), tok[2:]
    return 'yalnızca <code>%s</code>' % tok[0], tok[1:]


def acl_text(action, rest, numbered=None):
    tok = rest.split()
    ok = action == 'permit'
    log = False
    if tok and tok[-1] == 'log':
        log = True
        tok = tok[:-1]
    if tok and tok[0] in ('ip', 'tcp', 'udp', 'icmp'):
        proto = tok[0]
        src, tok2 = _spec(tok[1:])
        dst, tok3 = _spec(tok2)
        port = ''
        if len(tok3) >= 2 and tok3[0] == 'eq':
            port = ' Sondaki <code>eq %s</code>, hedef portu %s olan demektir (%s).' % (tok3[1], tok3[1], PORTS.get(tok3[1], 'o servisin port numarası'))
        pn = {'ip': 'her türlü IP trafiği (<code>ip</code> = hepsi)', 'tcp': 'TCP trafiği', 'udp': 'UDP trafiği', 'icmp': 'ICMP (ping) trafiği'}[proto]
        s = 'Kaynağı %s, hedefi %s olan %s: %s.%s' % (src, dst, pn, '<b>izin ver</b>' if ok else '<b>yasakla</b>', port)
        s += ' Okuma sırası hep aynıdır: işlem → protokol → kaynak → hedef → port.'
    else:
        src, _ = _spec(tok)
        s = 'Kaynağı %s olan paketler: %s. Standart liste yalnızca paketin <b>kimden geldiğine</b> bakar; nereye gittiğine ya da hangi servise ait olduğuna bakamaz.' % (src, '<b>izin ver</b>' if ok else '<b>yasakla</b>')
    if log:
        s += ' <code>log</code>, bu satıra uyan her paket için konsola kayıt düşürür; kimin engellendiğini görürsün.'
    return s


def _acl(m, x):
    n = int(m.group(1))
    kind = 'standart (1–99)' if n < 100 else 'genişletilmiş (100–199)'
    return '<b>%d numaralı</b> %s listeye bir satır ekler. %s' % (n, kind, acl_text(m.group(2).lower(), m.group(3)))


E('acl', r'\(config\)#', r'access-list (\d+) (permit|deny) (.+)', 'access-list NO permit|deny …', _acl,
  None,
  'Liste <b>yukarıdan aşağı</b> okunur; paket ilk uyduğu satırın kararını alır ve gerisi okunmaz. Bu yüzden dar kural üstte, geniş kural altta olmalıdır. Her listenin sonunda görünmeyen bir “geri kalan her şeyi yasakla” satırı vardır; yalnızca <code>deny</code> yazılıp bırakılırsa her şey kesilir. Liste, bir arayüze <code>ip access-group</code> ile bağlanana kadar hiçbir şey yapmaz.', GRP)
E('aclnamed', r'\(config', r'ip access-list (extended|standard) (\S+)', 'ip access-list extended AD',
  lambda m, x: '<code>%s</code> adında %s bir erişim listesi oluşturur ve içine girer. Numara yerine ad kullanmanın iki yararı vardır: ad listenin ne işe yaradığını söyler ve satırlar tek tek silinebilir, araya satır eklenebilir. Kurallar bu modda başında <code>access-list</code> olmadan, doğrudan <code>permit …</code> / <code>deny …</code> diye yazılır.' % (
      m.group(2), 'genişletilmiş' if m.group(1).lower() == 'extended' else 'standart'),
  None, 'Ad büyük/küçük harfe duyarlıdır; arayüze bağlarken harfi harfine aynı yazılmalıdır.')
E('aclline', r'\(config-(?:ext|std)-nacl\)#', r'(permit|deny) (.+)', 'permit|deny …  (adlı liste içinde)',
  lambda m, x: 'Adlı listeye bir satır ekler. ' + acl_text(m.group(1).lower(), m.group(2)),
  None, 'Satırların sırası önemlidir: paket ilk uyduğu satırın kararını alır. Sona <code>permit ip any any</code> koymazsan geri kalan her şey görünmeyen son satır yüzünden yasaklanır.')
E('aclgroup', r'\(config-(?:sub)?if', r'ip access-group (\S+) (in|out)', 'ip access-group LİSTE in|out',
  lambda m, x: '<code>%s</code> listesini bu arayüze <b>bağlar</b>; liste ancak şimdi çalışmaya başlar. Sondaki <code>%s</code> yönü belirler: %s Yön her zaman <b>router’ın gözünden</b> düşünülür.' % (
      m.group(1), m.group(2).lower(),
      '<code>in</code> = bu arayüzden router’a <b>giren</b> paketler denetlenir (paket daha yönlendirilmeden).' if m.group(2).lower() == 'in'
      else '<code>out</code> = router’dan bu arayüz üzerinden <b>çıkan</b> paketler denetlenir (yönlendirme yapıldıktan sonra).'),
  None, 'Bir arayüzde her yön için yalnızca bir liste olabilir; ikincisini bağlarsan ilki düşer. Genel kural: standart liste hedefe yakın arayüze, genişletilmiş liste kaynağa yakın arayüze konur.')
E('noaclgroup', r'\(config-(?:sub)?if', r'no ip access-group (\S+) (in|out)', 'no ip access-group LİSTE in|out',
  '<code>$1</code> listesini bu arayüzün <code>$2</code> yönünden <b>söker</b>. Liste silinmez, yalnızca arayüzle bağı kesilir; trafik yeniden denetimsiz geçer. Bir listeyi değiştirmeden ya da başkasıyla değiştirmeden önce yapılır.', None, None)
E('showacl', r'[#>]$', r'show access-lists(?: (\S+))?', 'show access-lists [LİSTE]',
  'Cihazdaki bütün erişim listelerini satır satır gösterir. Her satırın sonundaki <b>eşleşme sayacı</b>, o satıra kaç paketin uyduğunu söyler; listenin gerçekten çalışıp çalışmadığı buradan anlaşılır.',
  'Extended IP access list 100\n    10 permit tcp 192.168.1.0 0.0.0.255 host 10.0.0.5 eq www (12 match(es))\n    20 deny ip any any (4 match(es))',
  'Sayaç hiç artmıyorsa trafik o satıra ulaşmıyordur: liste yanlış arayüze ya da yanlış yöne bağlanmış, ya da üstteki bir satır paketi daha önce yakalamış olabilir.')
E('aclremark', r'\(config-(?:ext|std)-nacl\)#', r'remark (.+)', 'remark AÇIKLAMA',
  'Listeye bir <b>açıklama satırı</b> ekler; trafiğe hiçbir etkisi yoktur. Listeyi aylar sonra okuyan kişiye (ya da sana) bu kuralların neden yazıldığını söyler.',
  None, 'Açıklama <code>show running-config</code> çıktısında görünür, <code>show access-lists</code> çıktısında görünmez; kısa ve anlaşılır olmalıdır.')
E('aclseq', r'\(config-(?:ext|std)-nacl\)#', r'(\d+) (permit|deny) (.+)', 'SIRA permit|deny …  (adlı liste içinde)',
  lambda m, x: 'Adlı listeye <b>%s numaralı sıraya</b> bir satır ekler; satır, numarası küçük olanlardan sonra, büyük olanlardan önce okunur. ' % m.group(1) + acl_text(m.group(2).lower(), m.group(3)),
  None, 'Satırlar 10, 20, 30 diye numaralanır; aradaki boşluklar araya ekleme içindir. Bir satırı silmek için listenin içinde <code>no NUMARA</code> yazılır.')
E('showipint', r'[#>]$', r'show ip interface ' + IFN, 'show ip interface ARAYÜZ',
  '<code>$1</code> arayüzünün IP ile ilgili bütün ayarlarını gösterir. ACL çalışırken aranan iki satır şunlardır: bu arayüze giriş ve çıkış yönünde hangi liste bağlı.',
  lambda m, x: ('GigabitEthernet0/0 is up, line protocol is up\n  Internet address is 192.168.1.1/24\n  Outgoing access list is not set\n  Inbound  access list is 100' if m.group(1).lower().endswith('0/0') else
                'GigabitEthernet0/1 is up, line protocol is up\n  Internet address is 10.0.0.1/24\n  Outgoing access list is 10\n  Inbound  access list is not set'), None)

GRP = 'NAT ve PAT'
E('natin', r'\(config-(?:sub)?if', r'ip nat inside', 'ip nat inside',
  'Bu arayüzü NAT için <b>iç taraf</b> olarak işaretler: arkasında özel adresli (192.168.x.x, 10.x.x.x) kendi ağın vardır. NAT, paket iç taraftan dış tarafa geçerken çalışır; router hangisinin hangisi olduğunu bu işaretten bilir.', None,
  'İç ve dış işaretlerinden biri eksikse NAT hiç çalışmaz ve hata da vermez. Karıştırırsan da çalışmaz: LAN arayüzü <code>inside</code>, internet arayüzü <code>outside</code>.', GRP)
E('natout', r'\(config-(?:sub)?if', r'ip nat outside', 'ip nat outside',
  'Bu arayüzü NAT için <b>dış taraf</b> olarak işaretler: internete (servis sağlayıcıya) bakan arayüzdür. İçeriden gelen paketlerin kaynak adresi bu arayüzden çıkarken değiştirilir.', None, None)
E('natpat', r'\(config\)#', r'ip nat inside source list (\S+) interface ' + IFN + ' overload', 'ip nat inside source list ACL interface ARAYÜZ overload',
  'PAT’ı (evdeki modemin yaptığı işi) kurar. Parça parça okunuşu: <code>inside source</code> = içeriden gelen paketlerin <b>kaynak</b> adresi değişir; <code>list $1</code> = kimlerin çevrileceğini $1 numaralı erişim listesi söyler; <code>interface $2</code> = yeni adres olarak $2 arayüzünün adresi kullanılır; <code>overload</code> = <b>bütün bilgisayarlar o tek adresi paylaşır</b>, router onları port numaralarıyla ayırt eder.',
  ('Kontrol (içeriden dışarı ping at, sonra)', '$D# show ip nat translations\nPro  Inside global     Inside local       Outside local      Outside global\nicmp 200.0.0.1:1       192.168.1.10:1     8.8.8.8:1          8.8.8.8:1\nicmp 200.0.0.1:2       192.168.1.11:2     8.8.8.8:2          8.8.8.8:2'),
  '<code>overload</code> yazılmazsa yalnızca bir bilgisayar çıkabilir. Buradaki erişim listesi trafiği engellemez; yalnızca “kimi çevireyim?” sorusunu cevaplar.')
E('natpool', r'\(config\)#', r'ip nat pool (\S+) ' + IP + ' ' + IP + ' netmask ' + IP, 'ip nat pool AD İLK SON netmask MASKE',
  '<code>$1</code> adında bir <b>genel adres havuzu</b> tanımlar: <code>$2</code> ile <code>$3</code> arasındaki adresler. İçerideki bilgisayarlar dışarı çıkarken bu havuzdan sırayla bir adres ödünç alır. <code>netmask</code>, bu adreslerin ait olduğu ağın maskesidir.', None,
  'Havuzdaki adres sayısı kadar bilgisayar aynı anda çıkabilir (overload yoksa); sıradaki bilgisayar, biri adresini bırakana kadar bekler.')
E('natlistpool', r'\(config\)#', r'ip nat inside source list (\S+) pool (\S+)( overload)?', 'ip nat inside source list ACL pool HAVUZ',
  lambda m, x: 'Dinamik NAT’ı kurar: <code>%s</code> numaralı listeye uyan iç adresler dışarı çıkarken <code>%s</code> havuzundan bir genel adresle değiştirilir.%s' % (
      m.group(1), m.group(2), ' <code>overload</code> ile havuzdaki her adres birçok bilgisayarca paylaşılır.' if m.group(3) else ' Her bilgisayara ayrı bir genel adres düşer.'),
  None, None)
E('natstatictcp', r'\(config\)#', r'ip nat inside source static (tcp|udp) ' + IP + r' (\d+) ' + IP + r' (\d+)', 'ip nat inside source static tcp İÇ-IP PORT DIŞ-IP PORT',
  '<b>Port yönlendirme</b> yapar: dışarıdan <code>$4</code> adresinin <code>$5</code> numaralı portuna gelen $1 bağlantısını içerideki <code>$2</code> adresli cihazın <code>$3</code> numaralı portuna aktarır. Böylece tek bir genel adresin yalnızca gerekli portu içerideki sunucuya açılır; sunucunun geri kalanı dışarıdan görünmez.', None,
  'Sıra önemlidir: önce iç adres ve portu, sonra dış adres ve portu yazılır.')
E('natstatic', r'\(config\)#', r'ip nat inside source static ' + IP + ' ' + IP, 'ip nat inside source static İÇ-IP DIŞ-IP',
  '<b>Statik NAT</b>: içerideki <code>$1</code> adresini dışarıdaki <code>$2</code> adresine <b>kalıcı ve bire bir</b> eşler. İki yönde de çalışır: cihaz dışarı çıkarken $2 olarak görünür, dışarıdan $2 adresine gelen her bağlantı da ona ulaşır. İnternetten erişilmesi gereken sunucular için kullanılır.',
  ('show ip nat translations içinde', 'Pro  Inside global     Inside local       Outside local      Outside global\n---  $2          $1       ---                ---'),
  'Bu satır trafik olmasa da tabloda hep durur. İlk yazılan iç (özel) adres, ikincisi dış (genel) adrestir; ters yazarsan çalışmaz.')
E('nonat', r'\(config\)#', r'no ip nat inside source (.+)', 'no ip nat inside source …',
  'Daha önce yazılmış NAT kuralını (<code>ip nat inside source $1</code>) <b>siler</b>. Bir NAT türünden diğerine geçerken eski kural önce kaldırılır; aynı liste için iki kural birden olamaz.', None,
  'Kural o an kullanılıyorsa router <code>%Dynamic mapping in use, cannot remove</code> der. Önce <code>#</code> modunda <code>clear ip nat translation *</code> yazıp tabloyu boşalt.')
E('shownattr', r'[#>]$', r'show ip nat translations', 'show ip nat translations',
  'Router’ın o anda tuttuğu <b>adres çeviri tablosunu</b> gösterir: hangi iç adres, dışarıya hangi adresle çıktı. NAT çalışıyor mu sorusunun kanıtıdır.',
  'Pro  Inside global     Inside local       Outside local      Outside global\nicmp 200.0.0.1:1       192.168.1.10:1     8.8.8.8:1          8.8.8.8:1\n\nInside local  : bilgisayarın gerçek (özel) adresi\nInside global : dışarıya çıkarken büründüğü (genel) adres\nOutside …     : konuştuğu karşı taraf',
  'Tablo boşsa henüz çevrilecek trafik geçmemiştir; içeriden dışarıya bir ping atılıp tabloya hemen bakılır, çünkü kayıtlar kısa sürede silinir.')
E('shownatst', r'[#>]$', r'show ip nat statistics', 'show ip nat statistics',
  'NAT’ın özetini verir: kaç çeviri var, hangi arayüz iç, hangisi dış işaretli, kaç paket çevrildi (<code>Hits</code>) ve çevrilemedi (<code>Misses</code>), havuzda kaç adres kullanılıyor.',
  'Total translations: 2 (0 static, 2 dynamic, 2 extended)\nOutside Interfaces: GigabitEthernet0/1\nInside Interfaces: GigabitEthernet0/0\nHits: 24  Misses: 6', '<code>Inside</code> ya da <code>Outside Interfaces</code> satırı boşsa arayüz işaretini unutmuşsun demektir.')
