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
