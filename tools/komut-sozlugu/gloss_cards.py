# -*- coding: utf-8 -*-
"""Komut kartları: bir komut kitapta İLK KEZ öğretildiğinde gösterilen ayrıntılı kart.
Sözlükteki kayıt kimliğine göre: neden gerekli, parçalar, Türkçe okunuşu, kontrol, 'sıra sende'.
Ekranda örneği ve 'dikkat' notu sözlükten (gloss_*.py) gelir.
parts: f(m) -> [(parça, görevi)]   ·   diğer alanlarda $1, $2 … regex gruplarıdır."""

CARDS = {
 'enable': dict(
  neden='Cihaz açıldığında en kısıtlı modda başlarsın: yalnızca birkaç bakma komutu çalışır. Ayarları görmek, kaydetmek ve değiştirmek için önce yetkili moda geçmen gerekir.',
  parts=lambda m: [('enable', 'Tek kelimelik komut: “beni yetkili yap”. Arkasına değer yazılmaz.')],
  oku='Yetkili moda geç.',
  kontrol='Satır başının son işaretine bak: <code>&gt;</code> iken <code>#</code> olduysa yetkili moddasın. Geri inmek için <code>disable</code> yazılır.',
  sira=('Satır başın <code>Router#</code>. Şimdi <code>enable</code> yazman gerekir mi?',
        'Hayır. Son işaret <code>#</code> olduğuna göre zaten yetkili moddasın. Yazarsan hata vermez ama hiçbir şey de değişmez.')),
 'conft': dict(
  neden='Yetkili modda ayarlara bakabilir ve onları kaydedebilirsin ama değiştiremezsin. Bir ayarı değiştirmek için yapılandırma moduna girmen gerekir.',
  parts=lambda m: [('configure', 'Yapılandırmaya başla.'), ('terminal', 'Ayarları klavyeden (terminalden) gireceğim. Başka kaynak da olabilirdi; biz hep klavyeyi kullanacağız.')],
  oku='Ayarları klavyeden değiştirmeye başlıyorum.',
  kontrol='Satır başında <code>(config)</code> parantezi belirdiyse yapılandırma modundasın. Parantez yoksa hiçbir ayar komutu çalışmaz.',
  sira=('Satır başın <code>Router&gt;</code>. Cihaza ad verebilmek için sırayla hangi iki komutu yazmalısın?',
        '<code>enable</code>, sonra <code>configure terminal</code>. Modlar merdiven gibidir: basamak atlanmaz.')),
 'hostname': dict(
  neden='Fabrikadan çıkan her router’ın adı <code>Router</code>, her switch’in adı <code>Switch</code>’tir. Üç router’lı bir ağda üç pencere de <code>Router#</code> gösterir ve komutu hangisine yazdığını karıştırırsın.',
  parts=lambda m: [('hostname', 'Komut: cihazın adını değiştir.'), (m.group(1), 'Değer: yeni ad. Bunu sen seçersin; boşluk içeremez.')],
  oku='Bu cihazın adı $1 olsun.',
  kontrol='Ayrı bir komuta gerek yok: satır başındaki ad anında değişir. İstersen <code>show running-config</code> çıktısının başında <code>hostname $1</code> satırını da görürsün.',
  sira=('Bir switch’e <code>MUHASEBE-SW</code> adını ver. Komutu yaz. Peki <code>MUHASEBE SW</code> neden olmaz?',
        '<code>hostname MUHASEBE-SW</code>. Arada boşluk olursa cihaz ikinci kelimeyi fazladan bir değer sanar ve komutu reddeder; kelimeleri tire ile birleştir.')),
 'enasec': dict(
  neden='Şu anda cihazın başına geçen herkes <code>enable</code> yazıp her ayarı değiştirebilir. Yetkili moda geçişi bir parolaya bağlaman gerekir.',
  parts=lambda m: [('enable', 'Konu: yetkili moda geçiş.'), ('secret', 'Seçenek: parolayı gizli (okunamayan özet olarak) sakla.'), (m.group(1), 'Değer: parolanın kendisi. Bunu sen seçersin.')],
  oku='Yetkili moda geçiş parolası $1 olsun ve gizli saklansın.',
  kontrol='<code>end</code> ile çık, <code>disable</code> yazıp kullanıcı moduna in, sonra yeniden <code>enable</code> yaz: artık <code>Password:</code> sorulmalı.',
  ek='<b>Aynı kelime, iki ayrı iş:</b> tek başına <code>enable</code> (<code>&gt;</code> modunda) mod değiştirir; <code>enable secret …</code> (<code>(config)#</code> modunda) parola ayarlar. Bir komutun ne yaptığını yalnızca ilk kelimesi değil, tamamı ve yazıldığı mod belirler.',
  sira=('Parolayı <code>Ag2026</code> yap. Komutu yaz.', '<code>enable secret Ag2026</code>. Yeni komut eskisinin üzerine yazar; önce silmen gerekmez.')),
 'svcpw': dict(
  neden='İleride konsol ve uzaktan erişim hatlarına da parola koyacaksın (Ders 2.5). O parolalar ayar dosyasında düz yazıyla durur; ekranına bakan biri okuyabilir.',
  parts=lambda m: [('service', 'Cihazın genel bir hizmetini aç.'), ('password-encryption', 'Hangi hizmet: düz yazılı parolaları karıştırma. Arkasına değer yazılmaz.')],
  oku='Dosyadaki düz yazılı parolaları karıştırarak göster.',
  kontrol='<code>show running-config</code> içinde <code>service password-encryption</code> satırını ve karıştırılmış parolaları (<code>password 7 …</code>) görürsün.',
  sira=('Bu hizmeti kapatmak istersen ne yazarsın? İpucu: bir ayarı geri almanın genel yolu.',
        '<code>no service password-encryption</code>. Dikkat: kapatmak, önceden karıştırılmış parolaları geri açmaz; yalnızca bundan sonra yazılanlar düz kalır.')),
 'banner': dict(
  neden='Cihaza bağlanan kişiye, daha parola sorulmadan “burası özel bir sistemdir” uyarısını göstermek hem caydırıcıdır hem de bir kötüye kullanım durumunda hukuki dayanaktır.',
  parts=lambda m: [('banner', 'Komut: bir uyarı/karşılama yazısı ayarla.'), ('motd', 'Türü: Message Of The Day; bağlanan herkese gösterilir.'),
                   (m.group(1), 'Ayırıcı: “mesaj başlıyor”. Hangi karakteri seçersen o olur.'), (m.group(2), 'Değer: mesajın kendisi.'), (m.group(1), 'Aynı ayırıcı: “mesaj bitti”.')],
  oku='Bağlanan herkese şu yazıyı göster: “$2”.',
  kontrol='<code>end</code>, ardından <code>exit</code> yazıp oturumu kapat ve Enter’a bas: mesaj, satır başından önce görünmeli.',
  sira=('Mesajın <code>Bakim: saat 22:00 #3 nolu kabin</code> olsun. Ayırıcı olarak <code>#</code> kullanabilir misin? Komutu yaz.',
        'Kullanamazsın: mesajın içinde <code>#</code> geçiyor, mesaj orada kesilir. Mesajda geçmeyen bir karakter seç: <code>banner motd $$Bakim: saat 22:00 #3 nolu kabin$$</code>')),
 'end': dict(
  neden='Bakma (<code>show</code>) ve kaydetme (<code>copy</code>) komutları yetkili modda çalışır. Ayar yapmayı bitirince oraya dönmen gerekir.',
  parts=lambda m: [('end', 'Tek kelimelik komut: yapılandırmayı bitir, doğrudan <code>#</code> moduna dön. Arkasına değer yazılmaz.')],
  oku='Ayar yapmayı bitirdim; yetkili moda dön.',
  kontrol='Satır başındaki parantez kaybolur: <code>R1(config)#</code> yerine <code>R1#</code> görürsün.',
  sira=('<code>R1(config-if)#</code> satırındasın ve ayarlara bakmak istiyorsun. En kısa yol hangisi?',
        '<code>end</code> yazıp <code>show running-config</code> yazmak. İki kez <code>exit</code> de olur ama uzundur. Bir yol daha var: moddan çıkmadan <code>do show running-config</code>.')),
 'copyrs': dict(
  neden='Şu ana kadar yazdığın her şey yalnızca geçici bellekte (RAM) duruyor. Elektrik kesilirse ya da cihaz yeniden başlarsa hepsi silinir.',
  parts=lambda m: [('copy', 'Komut: kopyala.'), ('running-config', 'KAYNAK: şu anda çalışan ayarlar (RAM’de).'), ('startup-config', 'HEDEF: cihaz açılırken okunan kayıtlı ayarlar (kalıcı bellekte).')],
  oku='Çalışan ayarları, açılışta okunan dosyanın üzerine kopyala.',
  kontrol='<code>show startup-config</code> yaz: az önce verdiğin ad ve parola satırlarını artık orada da görmelisin.',
  sira=('Sırayı ters yazarsan (<code>copy startup-config running-config</code>) ne olur?',
        'Kopyalama ters yöne gider: kayıtlı ayarlar çalışan ayarların üzerine eklenir ve yaptığın yeni değişiklikler <b>kaydedilmemiş</b> olur. <code>copy</code> komutunda sıra her zaman “önce kaynak, sonra hedef”tir.')),
}

# ───────── Ders 2.4 – 2.6 ve 3.1 – 3.3 ─────────
def _iftype(n):
    low = n.lower().replace(' ', '')
    t = {'g': 'g = GigabitEthernet', 'f': 'fa = FastEthernet', 's': 's = Serial'}.get(low[0], '')
    return 'Değer: hangi port. Tür + numara yazılır (%s; %s = yuva/port numarası).' % (t, __import__('re').sub(r'^[a-z]+', '', low))

def _plen(mask):
    import ipaddress
    return ipaddress.ip_network('0.0.0.0/' + mask).prefixlen

CARDS.update({
 'ifvlan': dict(
  neden='Switch’in portlarına IP adresi verilmez; onlar yalnızca çerçeve taşır. Ama switch’e ağ üzerinden bağlanıp onu yönetebilmek için switch’in kendisine bir adres gerekir. Bu adres, kablo takılmayan sanal bir arayüze verilir.',
  parts=lambda m: [('interface', 'Kalıp: üzerinde çalışacağım arayüzü seçiyorum. Bundan sonra yazdıklarım yalnızca ona uygulanır.'), ('vlan', 'Arayüzün türü: bir VLAN’ın sanal arayüzü (fiziksel port değil).'), (m.group(1), 'Değer: hangi VLAN. Fabrikada bütün portlar 1 numaralı VLAN’dadır.')],
  oku='$1 numaralı VLAN’ın sanal arayüzünü seç; sıradaki ayarlar ona ait.',
  kontrol='Satır başı <code>(config-if)#</code> olduysa arayüzün içindesin.',
  sira=('Bu komuttan sonra <code>ip address</code> yazmadan <code>exit</code> yazarsan arayüzün adresi olur mu?', 'Olmaz. <code>interface …</code> yalnızca “hangisi?” sorusunu cevaplar, kendisi hiçbir ayar yapmaz. Asıl ayar, içine girdikten sonra yazdığın komutlardır.')),
 'if': dict(
  neden='Bir porta özel ayar (açıklama, hız, adres) verebilmek için önce “hangi port?” sorusunu cevaplaman gerekir.',
  parts=lambda m: [('interface', 'Kalıp: üzerinde çalışacağım arayüzü seçiyorum.'), (m.group(1), _iftype(m.group(1)))],
  oku='$1 portunu seç; sıradaki ayarlar ona ait.',
  kontrol='Satır başı <code>(config-if)#</code> olur. Hangi portun içinde olduğun satır başında yazmaz; emin değilsen komutu yeniden yaz.',
  sira=('Switch’in 5 numaralı FastEthernet portunu seç. Oradan 6 numaralı porta geçmek için önce <code>exit</code> yazman gerekir mi?', '<code>interface fa0/5</code>. Gerekmez: arayüz modundayken doğrudan <code>interface fa0/6</code> yazabilirsin.')),
 'ipaddr': dict(
  neden='Seçtiğin arayüzün henüz adresi yok. Adresi olmayan arayüz IP ağına katılamaz; kimse ona ping atamaz, o da kimseye ulaşamaz.',
  parts=lambda m: [('ip address', 'Komut: içinde bulunduğum arayüze IP adresi tanımla.'), (m.group(1), 'Değer 1: arayüzün adresi.'), (m.group(2), 'Değer 2: alt ağ maskesi (/%d). Adresin hangi kısmının ağı gösterdiğini söyler; yazılması zorunludur.' % _plen(m.group(2)))],
  oku='Bu arayüzün adresi $1, maskesi $2 olsun.',
  kontrol='<code>show ip interface brief</code> yaz; arayüzün satırında <code>$1</code> adresini görmelisin.',
  sira=('Aynı arayüze <code>192.168.5.1</code> adresini /24 maskeyle ver. Komutu yaz.', '<code>ip address 192.168.5.1 255.255.255.0</code>. /24 = 255.255.255.0. Yeni adres eskisinin yerine geçer; önce silmen gerekmez.')),
 'noshut': dict(
  neden='Arayüze adres verdin ama arayüz kapalıysa üzerinden hiçbir şey geçmez. Router arayüzleri ve switch’in sanal arayüzleri kapalı başlar.',
  parts=lambda m: [('no', 'Önek: arkasındaki ayarı geri al.'), ('shutdown', 'Ayar: arayüzü kapat. İkisi birlikte “kapatmayı geri al”, yani <b>aç</b> demektir.')],
  oku='Bu arayüzü aç.',
  kontrol='<code>show ip interface brief</code> çıktısında arayüzün <code>Status</code> ve <code>Protocol</code> sütunları <code>up</code> / <code>up</code> olmalı.',
  sira=('Bir portu bilerek kapatmak istersen ne yazarsın? Kapatınca <code>show ip interface brief</code> ne gösterir?', '<code>shutdown</code>. Tabloda <code>administratively down</code> yazar: “yönetici bilerek kapattı” demektir.')),
 'defgw': dict(
  neden='Switch’in adresi var ama yalnızca kendi ağındaki cihazlarla konuşabiliyor. Başka bir ağdaki bilgisayardan ona bağlandığında, switch cevabı nereye göndereceğini bilmelidir.',
  parts=lambda m: [('ip', 'Kalıp: IP ile ilgili bir ayar.'), ('default-gateway', 'Ayar: varsayılan ağ geçidi; “kendi ağımda olmayan her yere buradan çıkarım”.'), (m.group(1), 'Değer: router’ın bu ağdaki adresi.')],
  oku='Kendi ağımın dışındaki her hedef için paketi $1 adresine gönder.',
  kontrol='<code>show running-config</code> içinde <code>ip default-gateway $1</code> satırını görürsün. Asıl sınav: başka bir ağdaki bilgisayardan switch’e ping atmak.',
  sira=('Ağ geçidi <code>192.168.50.1</code> olan bir ağdaki switch için komutu yaz. Bu komut arayüz modunda mı, genel yapılandırma modunda mı yazılır?', '<code>ip default-gateway 192.168.50.1</code>; genel yapılandırma modunda (<code>(config)#</code>). Tek bir arayüzün değil, switch’in tamamının ayarıdır; bu yüzden önce <code>exit</code> ile arayüzden çıkılır.')),
 'showipintbr': dict(
  neden='Ayarları yazdın; “oldu mu?” sorusunun cevabını cihazdan alman gerekir. Bu komut bütün arayüzlerin durumunu tek tabloda verir ve bir şey çalışmadığında ilk bakılan yerdir.',
  parts=lambda m: [('show', 'Kalıp: göster. Hiçbir ayarı değiştirmez.'), ('ip interface', 'Neyi: arayüzlerin IP bilgisini.'), ('brief', 'Nasıl: kısa bir özet tablo olarak.')],
  oku='Arayüzlerin IP bilgisini özet olarak göster.',
  kontrol='Bu komutun kendisi bir kontrol komutudur. Aradığın arayüzün satırında üç şeye bak: adres doğru mu, <code>Status</code> up mı, <code>Protocol</code> up mı?',
  sira=('Bir arayüzün satırında <code>administratively down</code> yazıyor. Sorun kabloda mı, ayarda mı? Çözümü ne?', 'Ayarda: arayüz kapalı. İçine girip <code>no shutdown</code> yaz. Kablo ya da karşı uç sorunu olsaydı yalnızca <code>down</code> yazardı.')),
 'iproute': dict(
  neden='Router yalnızca kendisine doğrudan bağlı ağları tanır. Öteki router’ın arkasındaki ağı kendiliğinden bilemez ve o ağa giden paketi atar. Yolu ona senin öğretmen gerekir.',
  parts=lambda m: [('ip route', 'Komut: yönlendirme tablosuna elle bir yol ekle.'), (m.group(1), 'Değer 1: hedef ağ (gidilecek yer).'), (m.group(2), 'Değer 2: hedef ağın maskesi.'), (m.group(3), 'Değer 3: sonraki durak; paketi teslim edeceğin komşu router’ın sana bakan adresi.')],
  oku='$1 ağına gidecek paketleri $3 adresindeki router’a teslim et.',
  kontrol='<code>show ip route</code> yaz; başında <code>S</code> (statik) harfi olan satır senin yazdığın rotadır.',
  sira=('Hedef ağ <code>192.168.5.0</code>, maskesi <code>255.255.255.0</code>, sonraki router’ın adresi <code>10.0.0.6</code>. Komutu kendin yaz.', '<code>ip route 192.168.5.0 255.255.255.0 10.0.0.6</code>. Unutma: karşıdaki router’a da dönüş rotası yazılmazsa ping gider, cevabı dönemez.')),
 'showiproute': dict(
  neden='Router bir paketi iletirken yalnızca yönlendirme tablosuna bakar. Rotanın tabloya girip girmediğini görmeden “yazdım, oldu” diyemezsin.',
  parts=lambda m: [('show', 'Kalıp: göster. Hiçbir ayarı değiştirmez.'), ('ip route', 'Neyi: yönlendirme tablosunu.')],
  oku='Bildiğin bütün ağları ve onlara hangi yoldan gittiğini göster.',
  kontrol='Bu komutun kendisi bir kontrol komutudur. Her satırın başındaki harfe bak: <code>C</code> doğrudan bağlı, <code>S</code> elle yazılmış rota.',
  sira=('Rotayı yazdın ama tabloda <code>S</code> satırı yok. En olası sebep ne?', 'Sonraki durak adresine giden arayüz kapalı ya da adresi yanlış. Router, ulaşamadığı bir sonraki durağı gösteren rotayı tabloya almaz. Önce <code>show ip interface brief</code> ile arayüze bak.')),
 'vlan': dict(
  neden='Fabrika ayarında switch’in bütün portları tek ağdadır (VLAN 1). Bölümleri birbirinden ayırmak için önce yeni VLAN’ların switch’te var olması gerekir.',
  parts=lambda m: [('vlan', 'Komut: bir VLAN oluştur; zaten varsa içine gir.'), (m.group(1), 'Değer: VLAN numarası (2–1001). Sen seçersin; aynı VLAN için bütün switch’lerde aynı numarayı kullanırsın.')],
  oku='$1 numaralı VLAN’ı oluştur ve ayarlarına gir.',
  kontrol='Satır başı <code>(config-vlan)#</code> olur. <code>show vlan brief</code> çıktısında yeni VLAN’ı listede görürsün.',
  sira=('30 numaralı bir VLAN oluştur ve adını <code>SATIS</code> koy. İki komutu sırayla yaz.', '<code>vlan 30</code>, ardından <code>name SATIS</code>.')),
 'vlanname': dict(
  neden='Numaralar unutulur: üç ay sonra VLAN 20’nin hangi bölüme ait olduğunu hatırlamazsın.',
  parts=lambda m: [('name', 'Komut: içinde bulunduğum VLAN’a ad ver.'), (m.group(1), 'Değer: ad. Sen seçersin; boşluk içeremez.')],
  oku='Bu VLAN’ın adı $1 olsun.',
  kontrol='<code>show vlan brief</code> çıktısında numaranın yanındaki <code>Name</code> sütununda görürsün.',
  sira=('Bu komutu <code>SW1(config)#</code> satırında yazarsan ne olur?', '<code>% Invalid input</code> alırsın. <code>name</code>, VLAN modunun komutudur; önce <code>vlan 10</code> yazıp <code>(config-vlan)#</code> moduna girmelisin. Satır başına bakma alışkanlığı tam bu hatayı önler.')),
 'ifrange': dict(
  neden='On portu aynı VLAN’a koymak için on kez <code>interface …</code> yazmak hem uzundur hem hataya açıktır.',
  parts=lambda m: [('interface', 'Kalıp: arayüz seçiyorum.'), ('range', 'Seçenek: tek port değil, bir aralık.'), (m.group(1), 'Değer: ilk port, tire, son portun numarası.')],
  oku='$1 aralığındaki portların hepsini birden seç.',
  kontrol='Satır başı <code>(config-if-range)#</code> olur; bundan sonra yazdığın her komut aralıktaki bütün portlara uygulanır.',
  sira=('<code>fa0/5</code> ile <code>fa0/8</code> arasındaki dört portu birden seç.', '<code>interface range fa0/5 - 8</code>')),
 'swaccess': dict(
  neden='Bir switch portu iki türden biri olur: tek VLAN taşıyan erişim (access) portu ya da çok VLAN taşıyan trunk. Bilgisayar takılan port access olmalıdır; bunu açıkça yazmazsan port, karşı ucun teklifine göre kendiliğinden trunk olmaya çalışabilir.',
  parts=lambda m: [('switchport', 'Kalıp: bu portun switch (Katman 2) ayarı.'), ('mode', 'Neyi: portun çalışma türünü.'), ('access', 'Değer: erişim portu; tek VLAN, uç cihaz için.')],
  oku='Bu port, tek bir VLAN’a ait erişim portu olsun.',
  kontrol='<code>show interfaces fa0/1 switchport</code> çıktısında <code>Administrative Mode: static access</code> yazar.',
  sira=('İlk kez gördüğün bir komut <code>switchport</code> ile başlıyor. Hangi tür cihazda ve hangi modda yazıldığını tahmin et.', 'Switch’te, arayüz modunda (<code>(config-if)#</code>). <code>switchport</code> ile başlayan her komut bir switch portunun ayarıdır; router arayüzlerinde bu komut yoktur.')),
 'swaccvlan': dict(
  neden='Port access oldu ama hâlâ VLAN 1’de duruyor. Onu doğru VLAN’a taşımazsan VLAN’ı oluşturmuş olman hiçbir şeyi değiştirmez.',
  parts=lambda m: [('switchport', 'Kalıp: bu portun switch ayarı.'), ('access', 'Hangi ayar: erişim portuyla ilgili.'), ('vlan', 'Neyi: VLAN üyeliğini.'), (m.group(1), 'Değer: portun üye olacağı VLAN numarası.')],
  oku='Bu port $1 numaralı VLAN’a üye olsun.',
  kontrol='<code>show vlan brief</code> yaz; port artık VLAN 1 satırında değil, yeni VLAN’ın satırında görünmeli.',
  sira=('<code>fa0/5</code>–<code>fa0/8</code> portlarını VLAN 30’a koy. Üç komutu sırayla yaz.', '<code>interface range fa0/5 - 8</code>, <code>switchport mode access</code>, <code>switchport access vlan 30</code>.')),
 'showvlan': dict(
  neden='VLAN’ları oluşturup portları atadın. Hangi portun gerçekte hangi VLAN’da olduğunu tek bakışta görmeden işin bittiğinden emin olamazsın.',
  parts=lambda m: [('show', 'Kalıp: göster. Hiçbir ayarı değiştirmez.'), ('vlan', 'Neyi: VLAN’ları ve üye portlarını.'), ('brief', 'Nasıl: kısa bir özet tablo olarak.')],
  oku='VLAN’ları ve her birindeki portları özet olarak göster.',
  kontrol='Bu komutun kendisi bir kontrol komutudur. İki şeye bak: VLAN listede var mı, portlar doğru satırda mı?',
  sira=('Çıktıda <code>Fa0/3</code> hâlâ VLAN 1 satırında duruyor. Ne unutulmuş olabilir?', 'O port için <code>switchport access vlan …</code> yazılmamış ya da <code>interface range</code> aralığı o portu kapsamıyor.')),
 'swtrunk': dict(
  neden='İki switch’te de aynı VLAN’lar var; ama aralarındaki port access ise karşıya yalnızca tek bir VLAN’ın trafiği geçer. Bütün VLAN’ları tek kablodan taşıyacak bir port türü gerekir.',
  parts=lambda m: [('switchport', 'Kalıp: bu portun switch ayarı.'), ('mode', 'Neyi: portun çalışma türünü.'), ('trunk', 'Değer: trunk; birden çok VLAN’ı etiketleyerek taşır.')],
  oku='Bu port, bütün VLAN’ları etiketleyerek taşıyan trunk olsun.',
  kontrol='<code>show interfaces trunk</code> yaz; port listede <code>trunking</code> durumunda görünmeli.',
  sira=('Bilgisayar takılı <code>fa0/3</code> portuna bu komutu yazar mısın? Neden?', 'Yazmazsın. Bilgisayar etiketli çerçeveyi anlamaz; uç cihaz portu access olmalıdır. Trunk yalnızca switch–switch ve switch–router hatlarında kullanılır.')),
 'showtrunk': dict(
  neden='Trunk’ı kablonun iki ucunda da yazdın. Hattın gerçekten trunk olarak çalıştığını ve hangi VLAN’ları taşıdığını görmen gerekir.',
  parts=lambda m: [('show', 'Kalıp: göster. Hiçbir ayarı değiştirmez.'), ('interfaces trunk', 'Neyi: trunk olarak çalışan portları ve taşıdıkları VLAN’ları.')],
  oku='Trunk portlarını ve üzerlerinden geçen VLAN’ları göster.',
  kontrol='Bu komutun kendisi bir kontrol komutudur. Portun satırında <code>Status: trunking</code> ve altında izin verilen VLAN’lar yazmalı.',
  sira=('Komut hiçbir satır göstermiyor. Bu ne anlama gelir?', 'Switch’te çalışan trunk yok demektir: port kapalı, kablo takılı değil ya da karşı uç access kalmış.')),
 'ifsub': dict(
  neden='Router’ın switch’e giden tek kablosu var ama birden çok VLAN’ın ağ geçidi olması gerekiyor. Her VLAN’a ayrı bir fiziksel port ayırmak yerine, tek portun üzerinde VLAN başına bir sanal kapı açılır.',
  parts=lambda m: [('interface', 'Kalıp: arayüz seçiyorum.'), (m.group(1), 'Fiziksel port: switch’e giden kablo.'), ('.' + m.group(2), 'Nokta + numara: o portun üzerindeki alt arayüz. Numara serbesttir; karışmaması için VLAN numarasıyla aynı seçilir.')],
  oku='$1 portunun üzerinde .$2 numaralı alt arayüzü oluştur ve seç.',
  kontrol='Satır başı <code>(config-subif)#</code> olur. Sonradan <code>show ip interface brief</code> çıktısında <code>$1.$2</code> ayrı bir satır olarak görünür.',
  sira=('VLAN 30 için alt arayüzü seçen komutu yaz.', '<code>interface g0/0.30</code>')),
 'subenc': dict(
  neden='Alt arayüzü açtın ama router hangi VLAN’ın çerçevelerini ona vereceğini henüz bilmiyor. Trunk’tan gelen her çerçevenin üstünde VLAN numarası yazar; alt arayüze “senin numaran şu” demen gerekir.',
  parts=lambda m: [('encapsulation', 'Komut: çerçevelerin nasıl etiketlendiğini belirt.'), ('dot1q', 'Yöntem: 802.1Q, VLAN etiketleme standardı.'), (m.group(1), 'Değer: bu alt arayüzün ait olduğu VLAN numarası.')],
  oku='$1 numaralı VLAN etiketini taşıyan çerçeveler bu alt arayüze aittir.',
  kontrol='<code>show running-config</code> içinde alt arayüzün altında <code>encapsulation dot1Q $1</code> satırını görürsün.',
  sira=('VLAN 30 (192.168.30.0/24) için alt arayüzün üç komutunu sırayla yaz. Hangisi önce gelmek zorunda?', '<code>interface g0/0.30</code>, <code>encapsulation dot1q 30</code>, <code>ip address 192.168.30.1 255.255.255.0</code>. <code>encapsulation</code> satırı <code>ip address</code>’ten önce yazılmalıdır.')),
})

# ───────── Ders 2.5 ─────────
CARDS.update({
 'linecon': dict(
  neden='Cihazın arkasındaki konsol portuna kablo takan herkes şu anda doğrudan komut satırına düşüyor. Cihazın başına gelen kişiye de parola sorulması gerekir; bunun ayarı “konsol hattı” denen ayrı bir yerde durur.',
  parts=lambda m: [('line', 'Kalıp: bir giriş hattının (cihaza bağlanma kapısının) ayarlarına gir.'), ('console', 'Hangi hat: cihazın üzerindeki fiziksel konsol portu.'), (m.group(1), 'Değer: hattın numarası. Tek konsol portu olduğu için her zaman 0’dır.')],
  oku='Konsol kapısının ayarlarına gir.',
  kontrol='Satır başı <code>(config-line)#</code> olur. Bu yeni bir moddur: buradaki <code>password</code> ve <code>login</code> yalnızca bu kapıyı etkiler.',
  sira=('Satır başın <code>SW1(config-line)#</code>. Burada <code>hostname SW2</code> yazarsan sence ne olur? Neden karıştırmamak gerekir?', 'IOS genel bir komutu tanır, çalıştırır ve seni <code>(config)#</code> moduna geri atar. Hata vermediği için fark etmezsin; sonraki <code>password</code> satırın artık hatta değil, yanlış yerde yazılmış olur. Başka bir işe geçmeden önce <code>exit</code> ile çık.')),
 'linepw': dict(
  neden='Hattın içine girdin ama henüz parolası yok. Kapıya hangi parolanın sorulacağını söylemen gerekir.',
  parts=lambda m: [('password', 'Komut: içinde bulunduğum hattın giriş parolasını belirle.'), (m.group(1), 'Değer: parolanın kendisi. Bunu sen seçersin.')],
  oku='Bu kapının parolası $1 olsun.',
  kontrol='<code>show running-config</code> çıktısının sonundaki <code>line con 0</code> ya da <code>line vty</code> başlığının altında <code>password …</code> satırını görürsün.',
  sira=('<code>password</code> komutunu <code>(config)#</code> modunda yazarsan ne olur? <code>enable secret</code> ile farkı ne?', '<code>% Invalid input</code> alırsın: <code>password</code> hat modunun komutudur. <code>enable secret</code> yetkili moda geçişi korur ve genel modda yazılır; <code>password</code> ise tek bir giriş kapısını korur ve o kapının içinde yazılır.')),
 'login': dict(
  neden='Parolayı belirledin ama cihaz onu sormuyor. Parolayı tanımlamak ile “girişte sor” demek iki ayrı ayardır.',
  parts=lambda m: [('login', 'Tek kelimelik komut: bu hattan bağlanana parola sor. Arkasına değer yazılmaz.')],
  oku='Bu kapıdan girene parola sor.',
  kontrol='Konsolda <code>end</code>, ardından <code>exit</code> yazıp Enter’a bas: artık <code>Password:</code> sorulmalı. Uzaktan erişim hattı için bir bilgisayardan <code>telnet</code> ile dene.',
  sira=('Bir hatta <code>password</code> yazıp <code>login</code>’i unutursan ne olur? Tersini yaparsan (konsolda yalnızca <code>login</code>)?', 'İlkinde parola hiç sorulmaz; kapı açık kalır. İkincisinde cihaz soracak parola bulamaz: konsolda <code>% Login disabled on line 0, until \'password\' is set</code> uyarısı verir. İkisi her zaman birlikte yazılır.')),
 'logsync': dict(
  neden='Sen komut yazarken cihaz araya durum mesajları basar (bir port açıldı, bir kablo takıldı). Mesaj, yazdığın satırı ortadan böler ve nerede kaldığını göremezsin.',
  parts=lambda m: [('logging', 'Konu: cihazın ekrana bastığı durum mesajları.'), ('synchronous', 'Nasıl: benim yazdığımla eşzamanlı; mesajı bas, sonra yarım kalan satırımı yeniden göster.')],
  oku='Durum mesajları yazdığım satırı bölmesin.',
  kontrol='Bir kabloyu çıkarıp tak ya da bir portu açıp kapat; mesaj geldikten sonra yarım yazdığın komutun aynen yeniden yazıldığını görürsün.',
  sira=('Bu komut bir güvenlik ayarı mıdır? Yazmazsan ne kaybedersin?', 'Değildir; yalnızca rahatlık ayarıdır. Yazmazsan hiçbir şey bozulmaz, sadece araya giren mesajlar yüzünden yazdığını takip etmek zorlaşır. Böyle bir durumda Enter’a basmak ya da <b>Ctrl+R</b> satırı yeniden gösterir.')),
 'linevty': dict(
  neden='Switch’in artık bir yönetim adresi var; ağdaki herhangi bir bilgisayar ona Telnet ile bağlanmayı deneyebilir. Bu bağlantılar konsoldan değil, “sanal hatlardan” gelir ve onların parolası ayrıdır.',
  parts=lambda m: [('line', 'Kalıp: bir giriş hattının ayarlarına gir.'), ('vty', 'Hangi hat: Virtual TeleType; ağ üzerinden (Telnet/SSH) gelen bağlantıların sanal kapıları.'),
                   (m.group(1) + ' ' + m.group(2), 'Değer: ilk ve son hat numarası. %s numaradan %s numaraya kadar %d hattın hepsi; aynı anda o kadar kişi bağlanabilir.' % (m.group(1), m.group(2), int(m.group(2)) - int(m.group(1)) + 1))],
  oku='$1 ile $2 arasındaki bütün uzaktan erişim kapılarının ayarlarına gir.',
  kontrol='Satır başı yine <code>(config-line)#</code> olur. Ayarı bitirince bir bilgisayarın Command Prompt’undan <code>telnet 192.168.1.2</code> yaz: <code>Password:</code> sorulmalı.',
  sira=('Yalnızca ilk beş sanal hattı seçen komutu yaz. Switch’te bunu yaparsan hangi hatlar parolasız kalır?', '<code>line vty 0 4</code>. Switch’te 16 hat (0–15) vardır; 5–15 arası hatlar parolasız kalır.')),
 'desc': dict(
  neden='Yirmi dört portlu bir switch’te hangi portun nereye gittiğini aylar sonra hatırlamazsın; kabloyu elle takip etmek zorunda kalırsın.',
  parts=lambda m: [('description', 'Komut: içinde bulunduğum arayüze bir not yapıştır.'), (m.group(1), 'Değer: notun kendisi. Serbest metindir; boşluk içerebilir.')],
  oku='Bu portun notu “$1” olsun.',
  kontrol='<code>show interfaces fa0/2</code> çıktısının ikinci satırında <code>Description: $1</code> yazar.',
  sira=('Bu komut portun çalışmasını değiştirir mi? <code>hostname</code> boşluk kabul etmezken bu komut neden eder?', 'Değiştirmez; yalnızca insanlar için bir nottur. <code>description</code>’dan sonra yazılan her şey tek bir not sayılır; <code>hostname</code> ise tek kelimelik bir ad bekler.')),
 'erase': dict(
  neden='Laboratuvara temiz bir cihazla başlamak ya da başkasının bıraktığı ayarlardan kurtulmak istiyorsun. Ayarları tek tek <code>no …</code> ile geri almak hem uzun hem güvenilmezdir.',
  parts=lambda m: [('erase', 'Komut: sil.'), ('startup-config', 'Neyi: kalıcı bellekteki kayıtlı ayar dosyasını.')],
  oku='Kayıtlı ayar dosyasını sil.',
  kontrol='<code>show startup-config</code> yaz: <code>startup-config is not present</code> demeli. Cihaz şu an hâlâ eski ayarlarla çalışır; değişiklik yeniden başlatınca görülür.',
  sira=('Bu komuttan sonra <code>show running-config</code> ne gösterir? Cihaz hemen sıfırlanmış olur mu?', 'Eski ayarların hepsini göstermeye devam eder: çalışan ayarlar RAM’dedir ve silinmedi. Sıfırlama, <code>reload</code> ile cihaz yeniden açılıp okuyacak kayıt bulamayınca gerçekleşir.')),
 'reload': dict(
  neden='Kayıtlı ayarları sildin ama cihaz hâlâ RAM’deki eski ayarlarla çalışıyor. Onlardan kurtulmanın yolu cihazı yeniden başlatmaktır.',
  parts=lambda m: [('reload', 'Tek kelimelik komut: cihazı yeniden başlat. Arkasına değer yazılmaz.')],
  oku='Cihazı kapat ve yeniden aç.',
  kontrol='Cihaz açılınca satır başına bak: fabrika ayarına döndüyse adı yeniden <code>Switch&gt;</code> ya da <code>Router&gt;</code> olur.',
  sira=('Sıfırlama yaparken <code>System configuration has been modified. Save? [yes/no]:</code> sorusuna <code>yes</code> dersen ne olur?', 'Çalışan (eski) ayarlar yeniden kaydedilir ve az önce sildiğin dosya geri gelir; cihaz eski haliyle açılır. Sıfırlarken cevap <code>no</code> olmalıdır.')),
})
