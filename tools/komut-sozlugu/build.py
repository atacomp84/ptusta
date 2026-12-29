# -*- coding: utf-8 -*-
"""Komut sözlüğünden açıklama kutularını (`.kx`) ve Komut Kütüphanesi sayfasını üretir.
Derslerde ve ikinci örneklerde (`pl`) komut ile açıklaması yan yana, elle yazılıdır (`.ka` satırları); betik onlara dokunmaz,
yalnız hangi komutun ilk nerede öğretildiğini izler. Katlı çözümler, föyler ve laboratuvar kartları bloğun altında kutu alır.
Kullanım: python3 tools/cozum.py ac && python3 tools/komut-sozlugu/build.py index.html && python3 tools/cozum.py kapat
Yeniden çalıştırılabilir: eski kutuları söküp baştan üretir."""
import re, json, html, sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from engine import parse_pre, explain, PROMPT
from gloss import G, GROUPS, c, fill
from engine import explain
from gloss_cards import CARDS

OPEN = set()
KX = re.compile(r'<div class="kx(?: [^"]*)?">.*?</div><!--/kx-->', re.S)
KXN = re.compile(r'<div class="kx(?: [^"]*)?">')
PCDEV = re.compile(r'^(?:PC|Laptop|Server)[\w-]*$')

def ispc(dev):
    return bool(dev) and (dev.endswith('\\') or dev == 'ftp' or bool(PCDEV.match(dev)))
CLI = re.compile(r'(<div class="cli(?: pc| pv)?">.*?<pre>(.*?)</pre></div>)', re.S)

def esc(s): return html.escape(s, quote=False)

def modelabel(r):
    md, dev = r['mode'], r.get('dev') or ''
    if md == '>' and dev != 'ftp' and ispc(dev): return 'bilgisayarda · Command Prompt'
    if md == '>' and dev == 'ftp': return 'ftp&gt; oturumunda'
    names = {'>': 'kullanıcı modu', '#': 'yetkili mod', '(config)#': 'genel yapılandırma', '(config-if)#': 'arayüz modu',
             '(config-if-range)#': 'port aralığı modu', '(config-subif)#': 'alt arayüz modu', '(config-line)#': 'hat modu',
             '(config-vlan)#': 'VLAN modu', '(config-router)#': 'yönlendirme protokolü modu', '(config-rtr)#': 'IPv6 OSPF modu',
             '(dhcp-config)#': 'DHCP havuzu modu', '(config-ext-nacl)#': 'adlı liste modu', '(config-isakmp)#': 'ISAKMP politikası modu',
             '(config-crypto-map)#': 'crypto map modu', '(config-webvpn)#': 'webvpn modu'}
    return '%s · <span>%s</span>' % (names.get(md, 'mod'), esc(md))

def vkey(r):
    """Kitapta 'ilk kez görülen' sayılacak tür anahtarı."""
    i, cmd = r['e']['id'], r['cmd'].lower()
    if i == 'iproute':
        return i + (':def' if ' 0.0.0.0 0.0.0.0 ' in cmd else '') + (':ad' if re.search(r'\d+\.\d+\.\d+\.\d+ \d+$', cmd) else '')
    if i in ('chgroup', 'psviol', 'vtpmode', 'swdyn', 'stproot', 'transport', 'polb', 'logtrap', 'username'):
        return i + ':' + cmd.split()[-1] if i != 'username' else i + ':' + cmd.split()[2]
    if i == 'acl':
        return i + (':ext' if int(cmd.split()[1]) >= 100 else ':std') + (':log' if cmd.endswith(' log') else '')
    if i == 'aclgroup': return i + ':' + cmd.split()[-1]
    if i == 'ping': return i + (':src' if ' source ' in cmd else '') + r['mode']
    if i == 'ipaddr':
        f = (r.get('ifc') or '').lower().replace(' ', '')
        return i + (':svi' if f.startswith('vlan') else ':tun' if f.startswith('tunnel') else ':lo' if f.startswith('lo') else ':sub' if '.' in f else '')
    if i == 'exit': return i
    if i == 'v6route': return i + (':def' if '::/0' in cmd else '')
    if i == 'ifvlan': return i + (':asa' if (r.get('dev') or '').upper().startswith('ASA') else '')
    return i

def row(r, full=True, hs=None):
    g = r['g'] if full else None
    h = r['h'] if full else None
    if hs is not None and h:
        if r['e']['id'] in hs: h = None
        else: hs.add(r['e']['id'])
    o = ['<div class="kr"><div class="kc"><code>%s</code><span class="km">%s</span></div><div class="kd"><p>%s</p>' % (esc(r['cmd']), modelabel(r), r['t'])]
    if g:
        lab, txt = g if isinstance(g, tuple) else ('Ekranda', g)
        o.append('<div class="kg"><span>%s</span><pre class="ko">%s</pre></div>' % (esc(lab), esc(txt)))
    if h:
        o.append('<p class="kh"><b>Dikkat:</b> %s</p>' % h)
    o.append('</div></div>')
    return ''.join(o)

FIRST = {}
CARDED = set()
WHERE = ['', False]   # ders no, ikinci örnek mi

WHEREMODE = {'>': 'Kullanıcı modunda', '#': 'Yetkili modda', '(config)#': 'Genel yapılandırma modunda', '(config-if)#': 'Arayüz modunda',
             '(config-if-range)#': 'Port aralığı modunda', '(config-subif)#': 'Alt arayüz modunda', '(config-line)#': 'Hat modunda',
             '(config-vlan)#': 'VLAN modunda', '(config-router)#': 'Yönlendirme protokolü modunda', '(dhcp-config)#': 'DHCP havuzu modunda'}

def card(r):
    """Kitapta ilk kez öğretilen komut için ayrıntılı kart."""
    e, cd = r['e'], CARDS[r['e']['id']]
    m = e['rx'].match(r['cmd']); x = {'mode': r['mode'], 'dev': r.get('dev'), 'if': r.get('ifc')}
    F = lambda s: fill(s, m, x)
    prompt = esc((r.get('dev') or 'Router') + r['mode'])
    o = ['<div class="kk"><div class="kkh"><span class="kkb">Yeni komut</span><code>%s</code><span class="kks">Genel yazımı: <code>%s</code></span></div>' % (esc(r['cmd']), esc(e['syn']))]
    o.append('<p><b>Neden gerekli?</b> %s</p>' % F(cd['neden']))
    o.append('<div class="tw"><table class="kkp"><tr><th style="width:34%%">Parça</th><th>Görevi</th></tr>%s</table></div>' % ''.join(
        '<tr><td><code>%s</code></td><td>%s</td></tr>' % (esc(a), bb) for a, bb in cd['parts'](m)))
    o.append('<p class="kko"><b>Türkçe oku:</b> “%s”</p>' % F(cd['oku']))
    o.append('<p><b>Nerede yazılır?</b> %s: <code>%s</code></p>' % (WHEREMODE.get(r['mode'], 'Şu modda'), prompt))
    if cd.get('ek'): o.append('<p>%s</p>' % F(cd['ek']))
    g = r['g']; kpre = ''
    if g:
        lab, txt = g if isinstance(g, tuple) else ('Yazınca ne olur?', g)
        if lab.startswith('Kontrol'):
            kpre = '<div class="kg"><pre class="ko">%s</pre></div>' % esc(txt)
        else:
            o.append('<div class="kg"><span>%s</span><pre class="ko">%s</pre></div>' % (esc(lab if lab != 'Ekranda' else 'Yazınca ne olur?'), esc(txt)))
    o.append('<p><b>Nasıl kontrol ederim?</b> %s</p>%s' % (F(cd['kontrol']), kpre))
    if r['h']: o.append('<p class="kh"><b>Dikkat:</b> %s</p>' % r['h'])
    q, a = cd['sira']
    o.append('<details class="kkq"><summary><b>Sıra sende:</b> %s</summary><div class="ogr" data-g="sira-%s">%s</div><!--/ogr--><p class="ogr-kilit">🔒 Cevabı öğretmenin sınıfına açınca görünür.</p></details></div>' % (F(q), WHERE[0].replace('.', '-'), F(a)))
    return ''.join(o)

def box(pre, seen, allseen=False, allopen=False, hs=None, preview=False):
    lines = parse_pre(pre)
    ctx = {}
    rows, done, ids = [], set(), set()
    # arayüz bağlamını satır satır izle
    for dev, mode, cmd in lines:
        cur = ctx.get('if')
        r = explain([(dev, mode, cmd)], ctx)[0]
        if r['e'] is None: continue
        r['ifc'] = cur
        k = (mode, cmd.lower())
        if k in done: continue
        done.add(k); rows.append(r)
    if not rows: return ''
    # Seviye 1'deki IOS blokları ön izlemedir: açıklama kısa ve katlı, 'öğrenildi' sayılmaz
    if preview == 'pv':
        return ('<div class="kx kxp"><div class="kxh">Ön gösterim: bu konunun kendi dersi var</div>'
                '<p class="kxn">Bu komutlar burada yalnızca fikir vermesi için gösteriliyor; şimdi yazman ya da ezberlemen gerekmiyor. Adım adım anlatımı, blok başlığında yazan derstedir.</p>'
                '<details class="kxm solo"><summary>Merak edersen: bu %d komut kısaca ne yapıyor?</summary>%s</details></div><!--/kx-->') % (
                    len(rows), ''.join(row(r, False) for r in rows))
    if preview and not any(ispc(r.get('dev')) for r in rows):
        return ('<div class="kx kxp"><div class="kxh">Ön izleme: şimdilik yaz ve sonucu gözle</div>'
                '<p class="kxn">Bu komutları henüz öğrenmedin; burada amaç yalnızca ne olduğunu görmek. Nasıl okunduklarını ve neden böyle yazıldıklarını Ders 2.3’ten itibaren adım adım öğreneceksin.</p>'
                '<details class="kxm solo"><summary>Merak edersen: bu %d komut kısaca ne yapıyor?</summary>%s</details></div><!--/kx-->') % (
                    len(rows), ''.join(row(r, False) for r in rows))
    for r in rows:
        if r['e']['id'] not in FIRST: FIRST[r['e']['id']] = (r, WHERE[0])
    new, old = [], []
    for r in rows:
        vk = vkey(r)
        first_here = r['e']['id'] not in ids
        ids.add(r['e']['id'])
        if vk not in seen and not allseen:
            if r['e']['id'] in CARDS and r['e']['id'] not in CARDED:
                CARDED.add(r['e']['id']); new.append(card(r))
            else:
                new.append(row(r, True, hs))
            seen.add(vk)
        else:
            old.append(row(r, allopen and first_here, hs))
            seen.add(vk)
    allcards = bool(new) and all(x.startswith('<div class="kk">') for x in new)
    o = ['<div class="kx%s">' % (' kxk' if allcards else '')]
    if allopen:
        hs2 = set()
        new, old = [x for x in new + old], []
        # sırayı koru
        new = [row(r, True, hs2) for r in rows]
    if new:
        o.append(('' if allcards else '<div class="kxh">Satır satır: bu komutlar ne yapıyor?</div>') + ''.join(new))
        if old:
            o.append('<details class="kxm"><summary>Bu bloktaki diğer %d komut (daha önce gördüklerin)</summary>%s</details>' % (len(old), ''.join(old)))
    else:
        o.append('<details class="kxm solo"><summary>Satır satır: bu bloktaki %d komut ne yapıyor?</summary>%s</details>' % (len(old), ''.join(old)))
    o.append('</div><!--/kx-->')
    return ''.join(o)

def inject(s, seen, allseen=False, allopen=False, preview=False):
    s = KX.sub('', s)
    hs = set()
    return CLI.sub(lambda m: m.group(1) + box(m.group(2), seen, allseen, allopen, hs, 'pv' if m.group(1).startswith('<div class="cli pv"') else preview), s)

# Yeni ders düzeni (ders kaydında `pl`): komut ile açıklaması yan yana, `.ka` satırlarında elle durur; betik onlara
# dokunmaz. Yalnız hangi komutun nerede öğretildiğini izler ki sonraki föy ve çözüm kutuları doğru üretilsin.
YD = re.compile(r'<div class="tum".*?</ol></div>|<ol class="ka[^"]*\bpv\b.*?</ol>|<div class="kc"><i>([^<]*)</i> <b>(.*?)</b></div>|<div class="cli(?: pc| pv)?">.*?<pre>(.*?)</pre></div>', re.S)

def yeni_duzen(s, seen, seviye1=False):
    s = KX.sub('', s); ctx = {}
    def f(m):
        if m.group(3) is not None: return m.group(0) + box(m.group(3), seen, hs=set())
        if m.group(1) is None: return m.group(0)
        sb, cmd = html.unescape(m.group(1)), html.unescape(m.group(2)); p = PROMPT.match(sb + ' x'); dev, mode = p.group(1), (p.group(2) or '') + p.group(3)
        ifc = ctx.get('if'); r = explain([(dev, mode, cmd)], ctx)[0]
        if r['e'] is None or (seviye1 and not ispc(dev)): return m.group(0)
        r['ifc'] = ifc; i = r['e']['id']; vk = vkey(r)
        FIRST.setdefault(i, (r, WHERE[0]))
        if vk not in seen and i in CARDS: CARDED.add(i)
        seen.add(vk); return m.group(0)
    return YD.sub(f, s)

EXTRA = {  # kitapta CLI bloğunda geçmeyen ama sözlükte olan komutlar için örnek
    'nodomlookup': ('R1', '(config)#', 'no ip domain-lookup'),
    'no': ('R1', '(config)#', 'no hostname'),
}
SEC23 = ('<div class="kxs"><h3>İki dosya: running-config ve startup-config</h3>'
 '<p>Cihazda ayarların <b>iki ayrı kopyası</b> vardır. Bu dersin en çok karıştırılan konusu budur; <code>copy running-config startup-config</code> komutunun neden var olduğunu bu tablo açıklar.</p>'
 '<div class="tw"><table><tr><th style="width:24%"></th><th>running-config</th><th>startup-config</th></tr>'
 '<tr><td><b>Nedir?</b></td><td>Cihazın <b>şu anda çalıştığı</b> ayarlar</td><td>Cihaz <b>açılırken okuduğu</b> kayıtlı ayarlar</td></tr>'
 '<tr><td><b>Nerede durur?</b></td><td>RAM (geçici bellek)</td><td>NVRAM (kalıcı bellek)</td></tr>'
 '<tr><td><b>Ne zaman değişir?</b></td><td>Yazılan her yapılandırma komutunda, anında</td><td>Yalnızca sen <code>copy running-config startup-config</code> yazınca</td></tr>'
 '<tr><td><b>Elektrik gidince</b></td><td>Silinir</td><td>Kalır</td></tr>'
 '<tr><td><b>Nasıl bakılır?</b></td><td><code>show running-config</code></td><td><code>show startup-config</code></td></tr></table></div>'
 '<p><b>Kendin gör:</b> kaydetmeden yeniden başlatırsan ne olur?</p>'
 '<pre class="ko">Router(config)# hostname R1\n'
 'R1(config)# end\n'
 'R1# show running-config | include hostname\n'
 'hostname R1                       ← çalışan ayarlarda var\n'
 'R1# show startup-config\n'
 'startup-config is not present     ← hiç kaydetmedin: kalıcı bellek boş\n'
 'R1# reload                        ← Save? sorusuna no, sonra Enter\n'
 '   ... cihaz yeniden açılır ...\n'
 'Router&gt;                           ← ad gitti: RAM silindi, okunacak kayıt yoktu</pre>'
 '<p>Aynı denemeyi <code>reload</code>’dan önce <code>copy running-config startup-config</code> yazarak tekrarla: cihaz bu kez <code>R1&gt;</code> olarak açılır. Kısacası yazdığın komut <b>hemen çalışır</b> ama <b>kendiliğinden kaydedilmez</b>.</p></div><!--/kxs-->')
KXS = re.compile(r'<div class="kxs">.*?</div><!--/kxs-->', re.S)
LIB = re.compile(r'<div class="kxl">.*?</div><!--/kxl-->', re.S)

BEFORE = {'snoop': 'snoopvlan', 'ps': 'psmax', 'login': 'loginlocal', 'cdp': 'cdpdetail', 'ipconfig': 'ipconfigall',
          'showstp': 'showstpsum', 'showstandby': 'showstandbybr', 'showbgp': 'showbgpsum', 'ntpserver': 'ntpkeyserver',
          'swallowed': 'swallowedadd', 'natstatic': 'natstatictcp', 'v6addr': 'v6ll', 'showsnoop': 'showsnoopbind', 'if': 'ifrange',
          'natpool': 'natpat', 'showint': 'showipintbr'}

def ordered(grp):
    """Sözlük sayfalarında gösterim sırası (eşleşme sırasından bağımsız)."""
    ids = [e for e in G if e['grp'] == grp]
    for a, bb in BEFORE.items():
        ea = next((e for e in ids if e['id'] == a), None); eb = next((e for e in ids if e['id'] == bb), None)
        if ea and eb and ids.index(ea) > ids.index(eb):
            ids.remove(ea); ids.insert(ids.index(eb), ea)
    return ids

MODES = [
 ('Router&gt;', 'Kullanıcı modu', 'Cihaz açılınca buradasın', '<code>enable</code>, <code>ping</code>, birkaç <code>show</code>'),
 ('Router#', 'Yetkili mod', '<code>enable</code>', '<code>show …</code>, <code>copy …</code>, <code>reload</code>, <code>configure terminal</code>'),
 ('Router(config)#', 'Genel yapılandırma: cihazın tamamını ilgilendiren ayarlar', '<code>configure terminal</code>', '<code>hostname</code>, <code>enable secret</code>, <code>ip route</code>, <code>vlan</code>, <code>banner motd</code>'),
 ('Router(config-if)#', 'Arayüz: tek bir portun ayarları', '<code>interface g0/0</code>', '<code>ip address</code>, <code>no shutdown</code>, <code>description</code>, <code>switchport …</code>'),
 ('Switch(config-if-range)#', 'Port aralığı: birkaç portun ortak ayarı', '<code>interface range fa0/1 - 10</code>', 'Arayüz modundaki komutların aynısı'),
 ('Router(config-subif)#', 'Alt arayüz: bir portun üzerindeki sanal kapı', '<code>interface g0/0.10</code>', '<code>encapsulation dot1q</code>, <code>ip address</code>'),
 ('Router(config-line)#', 'Hat: konsol ya da uzaktan erişim kapısı', '<code>line console 0</code>, <code>line vty 0 15</code>', '<code>password</code>, <code>login</code>, <code>transport input</code>'),
 ('Switch(config-vlan)#', 'VLAN: tek bir VLAN’ın ayarları', '<code>vlan 10</code>', '<code>name</code>'),
 ('Router(config-router)#', 'Yönlendirme protokolü', '<code>router rip</code>, <code>router ospf 1</code>, <code>router eigrp 100</code>', '<code>network</code>, <code>router-id</code>, <code>passive-interface</code>'),
 ('Router(dhcp-config)#', 'DHCP havuzu', '<code>ip dhcp pool AD</code>', '<code>network</code>, <code>default-router</code>, <code>dns-server</code>'),
 ('Router(config-ext-nacl)#', 'Adlı erişim listesi', '<code>ip access-list extended AD</code>', '<code>permit …</code>, <code>deny …</code>'),
]
ERRS = [
 ('% Invalid input detected at \'^\' marker.', 'Komut bu odada yok ya da yanlış yazılmış. <code>^</code> işareti, cihazın anlamadığı yerin başını gösterir.', 'Önce satır başına bakılır: doğru modda mıyız? Sonra <code>^</code> işaretinin altındaki kelimenin yazımı kontrol edilir.'),
 ('% Incomplete command.', 'Komut doğru başlamış ama eksik: cihaz bir değer daha bekliyor.', 'Komut yeniden yazılıp sonuna boşluk ve <code>?</code> eklenir; cihaz neyin eksik olduğunu söyler.'),
 ('% Ambiguous command: "s"', 'Yazılan kısaltma birden çok komuta uyuyor.', 'Birkaç harf daha yazmak ya da Tab’a basmak yeterlidir. İlk günlerde komutları tam yazmak daha güvenlidir.'),
 ('Translating "hostnmae"...domain server (255.255.255.255)', 'Yanlış yazılan kelimeyi cihaz bir bilgisayar adı sanıp ağda arıyor; saniyelerce bekler.', 'Beklemek ya da Ctrl+Shift+6’ya basmak yeterlidir. Kalıcı çözüm: <code>no ip domain-lookup</code>.'),
]
CALM = [
 ('Would you like to enter the initial configuration dialog? [yes/no]:', 'Yeni bir router ilk açılışta sorar. <code>no</code> yazılıp Enter’a basılır; ayarlar elle yapılır.'),
 ('%LINK-5-CHANGED: Interface …, changed state to up', 'Hata değil, bilgi mesajı: bir port açıldı ya da kapandı. Yazılan satırın arasına girebilir; Enter’a basılıp kaldığı yerden devam edilir.'),
 ('%SYS-5-CONFIG_I: Configured from console by console', '<code>end</code> yazınca çıkar; “ayarlar konsoldan değiştirildi” demektir.'),
 ('Password:', 'Parolayı yazarken ekranda hiçbir şey görünmez, yıldız bile çıkmaz. Bu normaldir; parola yazılıp Enter’a basılır.'),
 ('Request timed out.  (yalnızca ilk satırda)', 'İlk ping paketi çoğu zaman kaybolur: cihazlar önce birbirinin MAC adresini öğrenir (ARP). Ping’i bir kez daha at.'),
 ('--More--', 'Çıktı ekrana sığmadı. Space bir sayfa, Enter bir satır ilerletir; <code>q</code> çıkar.'),
 ('Kablonun ucunda turuncu ışık', 'Switch portu ilk 30 saniye turuncu yanar: döngü var mı diye bekliyor (STP). Kendiliğinden yeşile döner.'),
]

def modemap_html(pdf=False):
    """Mod haritası, üç hata mesajı ve 'panik yapma' listesi (uygulama ve PDF için ortak içerik)."""
    w = lambda s: s
    o = ['<h3>Önce harita: hangi satır başı, hangi oda?</h3>',
         '<p>Cihaz bir binaya benzetilebilir: her mod ayrı bir <b>odadır</b> ve her odanın kendi komutları vardır. Hangi odada olunduğunu satır başı söyler. Bir komut “çalışmıyorsa” çoğu zaman komut yanlış değildir; yanlış odada yazılmıştır. '
         'Odalar arasında geri dönmek için iki komut vardır: <code>exit</code> bir önceki odaya, <code>end</code> doğrudan yetkili moda (<code>#</code>) götürür.</p>',
         '<div class="tw"><table><tr><th style="width:23%">Satır başı</th><th style="width:25%">Oda (mod)</th><th style="width:24%">Bu odaya nasıl girilir?</th><th>Burada ne yazılır?</th></tr>']
    for p, n, g, c in MODES:
        o.append('<tr><td><code>%s</code></td><td>%s</td><td>%s</td><td>%s</td></tr>' % (p, n, g, c))
    o.append('</table></div><h3>Cihaz itiraz ederse: dört mesaj</h3><div class="tw"><table><tr><th style="width:34%">Ekrandaki mesaj</th><th style="width:33%">Ne demek?</th><th>Ne yapmalı?</th></tr>')
    for msg, ne, yap in ERRS:
        o.append('<tr><td><code>%s</code></td><td>%s</td><td>%s</td></tr>' % (esc(msg), ne, yap))
    o.append('</table></div><h3>Paniğe gerek yok: bunları görmen normal</h3><div class="tw"><table><tr><th style="width:40%">Ekranda görünen</th><th>Neden normal, ne yapmalı?</th></tr>')
    for msg, ne in CALM:
        o.append('<tr><td>%s</td><td>%s</td></tr>' % (('<code>%s</code>' % esc(msg)) if not msg.startswith('Kablonun') else esc(msg), ne))
    o.append('</table></div>')
    return ''.join(o)

def glossary_page(first):
    """Komut Kütüphanesi sayfasının sonuna eklenen örnekli sözlük (gruplara göre)."""
    o = ['<div class="kxl"><h2 class="sec">Komut sözlüğü: her komut, örneğiyle</h2>'
         '<p>Yukarıdaki tablolar hızlı bakış içindir. Aşağıda kitapta geçen her komutun <b>ne yaptığı</b>, kitaptaki bir örneği, yazınca <b>ekranda ne göründüğü</b> ve en sık yapılan hata yer alır. '
         'Derslerde her komutun açıklaması komutun hemen yanında, o dersteki adreslere göre yazılıdır; sonradan unutulan komutlar buradan bulunabilir.</p>']
    o.append(modemap_html())
    o.append('<h3>Komutlar, başlık başlık</h3>')
    for gi, grp in enumerate(GROUPS, 1):
        rows = []
        for e in ordered(grp):
            f = first.get(e['id'])
            if not f:
                if e['id'] not in EXTRA: continue
                dev, mode, cmd = EXTRA[e['id']]
                r = explain([(dev, mode, cmd)], {})[0]; where = ''
            else:
                r, where = f
            g, h = r['g'], r['h']
            x = ['<div class="kr"><div class="kc"><code>%s</code><span class="km">%s</span><span class="km">Örnek: <b>%s</b>%s</span></div><div class="kd"><p>%s</p>' % (
                esc(e['syn']), modelabel(r), esc(r['cmd']), (' · Ders ' + where) if where else '', r['t'])]
            if g:
                lab, txt = g if isinstance(g, tuple) else ('Ekranda', g)
                x.append('<div class="kg"><span>%s</span><pre class="ko">%s</pre></div>' % (esc(lab), esc(txt)))
            if h: x.append('<p class="kh"><b>Dikkat:</b> %s</p>' % h)
            x.append('</div></div>'); rows.append(''.join(x))
        if rows:
            o.append('<details class="card kxc"><summary><span class="no">%02d</span>%s<small>%d komut</small></summary><div>%s</div></details>' % (gi, esc(grp), len(rows), ''.join(rows)))
    o.append('</div><!--/kxl-->')
    return ''.join(o)

def process(D):
    seen = set(); n = [0]
    FIRST.clear(); CARDED.clear()
    def cnt(a, b): n[0] += len(KXN.findall(b)); return b
    for li, L in enumerate(D['levels']):
        for x in L['lessons']:
            WHERE[0] = x['num']
            for k in ('html', 'ex', 'sol_html', 'foy_html'):
                if not x.get(k): continue
                WHERE[1] = k == 'ex'
                if x.get('pl') and k in ('html', 'ex'): x[k] = cnt(0, yeni_duzen(x[k], seen, not li)); continue
                x[k] = cnt(0, inject(x[k], seen, preview=(li == 0)))
    WHERE[0] = ''
    for lab in D.get('labs13', []):
        if lab.get('html'): lab['html'] = cnt(0, inject(lab['html'], seen, True))
    for s6 in D.get('s6labs', []):
        for card in s6.get('cards', []):
            if card.get('html'): card['html'] = cnt(0, inject(card['html'], seen, True))
    D['cmd'] = LIB.sub('', D['cmd']) + glossary_page(FIRST)
    return n[0], seen

CSS = '''/*kx*/
.kx{margin:-8px 0 22px;border:1px solid var(--line);border-left:3px solid var(--lv);border-radius:10px;background:var(--panel);padding:10px 14px 2px}
.kx>.kxh{font-weight:700;font-size:13.5px;color:color-mix(in srgb,var(--lv) var(--lvk,100%),#fff);margin:0 0 2px}
.kr{display:grid;grid-template-columns:minmax(0,32%) minmax(0,1fr);gap:4px 16px;padding:10px 0;border-top:1px solid var(--line)}
.kxh+.kr,details.kxm>summary+.kr,details.kxc>div>.kr:first-child{border-top:0}
.kr>*{min-width:0}
.kr .kc code{display:inline-block;font-weight:500;white-space:pre-wrap;word-break:break-word}
.kr .km{display:block;font-size:11.5px;color:var(--muted);margin-top:4px;line-height:1.4}
.kr .km span{font-family:var(--mono)}.kr .km b{font:500 11.5px var(--mono);color:var(--ink2)}
.kr .kd p{margin:0 0 7px;line-height:1.58}
.kg{margin:2px 0 8px}.kg>span{display:block;font-size:12px;font-weight:700;color:var(--muted);margin-bottom:3px}
pre.ko{max-width:100%;margin:0 0 10px;padding:9px 11px;border-radius:8px;background:#0d1725;color:#cfe0ee;font:400 12.6px/1.55 var(--mono);overflow-x:auto;white-space:pre;tab-size:2}
.kg pre.ko{margin:0}
.kr .kd p.kh{font-size:.94em;color:var(--warn-i);background:var(--warn);border:1px solid var(--warn-b);border-radius:8px;padding:6px 10px}
details.kxm{border-top:1px solid var(--line)}details.kxm.solo{border-top:0}
details.kxm>summary{cursor:pointer;padding:8px 0 9px;font-weight:600;font-size:13.5px;color:var(--ink2)}
details.kxm.solo>summary{color:var(--lv)}
details.kxc>summary small{margin-left:auto;font-weight:400;font-size:12.5px;color:var(--muted)}
.kxs{margin:26px 0}.kxs h3{margin-top:0}
.kxl .tw table{table-layout:fixed}.kxl .tw td code{white-space:pre-wrap;word-break:break-word}
.kx.kxk{border:0;background:none;padding:0;margin:-4px 0 26px}
.kk{border:1px solid var(--line);border-top:3px solid var(--lv);border-radius:12px;background:var(--panel);padding:13px 16px 6px;margin:0 0 14px}
.kk p{margin:0 0 9px;line-height:1.58}
.kkh{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:0 0 10px}
.kkh .kkb{font:700 11px var(--sat);letter-spacing:.08em;text-transform:uppercase;color:#fff;background:var(--lv);border-radius:6px;padding:3px 8px}
.kkh>code{font:500 15px var(--mono);white-space:pre-wrap;word-break:break-word}
.kkh .kks{margin-left:auto;font-size:12.5px;color:var(--muted)}
.kk .tw{margin:0 0 10px}.kk table.kkp td,.kk table.kkp th{padding:6px 10px;vertical-align:top}
.kk .kko{font-size:1.03em}
.kk .kg{margin:0 0 10px}.kk p.kh{font-size:.94em;color:var(--warn-i);background:var(--warn);border:1px solid var(--warn-b);border-radius:8px;padding:6px 10px}
details.kkq{border:1px solid var(--task-b);background:var(--task);border-radius:10px;margin:2px 0 10px}
details.kkq>summary{cursor:pointer;padding:9px 12px;line-height:1.5}details.kkq>summary b{color:var(--task-i)}
details.kkq>div{padding:0 12px 10px;line-height:1.55}
.kkq>.ogr-kilit{margin:0 12px 10px}details.kkq[open]>summary{border-bottom:1px solid var(--task-b);margin-bottom:9px}
.kx.kxp{border-left-color:var(--life-i,#9a7b22);background:var(--life)}.kx.kxp>.kxh{color:var(--life-i,#9a7b22)}
.kx .kxn{margin:4px 0 8px;font-size:.95em;line-height:1.55}
.cli.pv{opacity:.92}.cli.pv .bar span{color:#e0c27a}
.cli.pc{background:#0f1c33;border-color:#0f1c33}.cli.pc .bar{background:#1c3557}.cli.pc .bar span{color:#b6cdea}.cli.pc .bar i{background:#34507a}
.ksub{font-weight:700;font-size:14px;color:var(--muted);margin:20px 0 -8px}
.kst{font-weight:700;margin:26px 0 -6px}.kst span{display:inline-block;min-width:26px;height:26px;line-height:26px;text-align:center;border-radius:50%;background:var(--lv);color:#fff;font-size:13.5px;margin-right:8px}
@media (max-width:640px){.kr{grid-template-columns:minmax(0,1fr);gap:2px}.kx{padding:10px 11px 2px}.kkh .kks{margin-left:0;width:100%}.kk{padding:12px 12px 4px}}
@media print{details.kxm>summary{display:none}}
/*-kx*/'''
CSSRE = re.compile(r'/\*kx\*/.*?/\*-kx\*/', re.S)

if __name__ == '__main__':
    for path in sys.argv[1:]:
        h = open(path, encoding='utf-8').read()
        m = re.search(r'(<script type="application/json" id="bookdata">)(.*?)(</script>)', h, re.S)
        D = json.loads(m.group(2).replace('<\\/', '</'))
        n, seen = process(D)
        out = json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
        h2 = h[:m.start(2)] + out + h[m.end(2):]
        h2 = CSSRE.sub('', h2)
        i = h2.index('</style>')
        h2 = h2[:i] + CSS + h2[i:]
        open(path, 'w', encoding='utf-8').write(h2)
        print(path, 'kutular:', n, 'tür:', len(seen), 'boyut:', len(h), '->', len(h2))
