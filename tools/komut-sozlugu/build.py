# -*- coding: utf-8 -*-
"""Kitap verisindeki her CLI bloğunun altına 'satır satır' açıklama kutusu ekler.
Kullanım: python3 build.py <html dosyası> [...]
Yeniden çalıştırılabilir: eski kutuları söküp baştan üretir."""
import re, json, html, sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from engine import parse_pre, explain
from gloss import G, GROUPS, c
from engine import explain

OPEN = {'2.3'}   # CLI'ın öğretildiği ders: her komut açık gösterilir
KX = re.compile(r'<div class="kx">.*?</div><!--/kx-->', re.S)
CLI = re.compile(r'(<div class="cli">.*?<pre>(.*?)</pre></div>)', re.S)

def esc(s): return html.escape(s, quote=False)

def modelabel(r):
    md, dev = r['mode'], r.get('dev') or ''
    if md == '>' and dev.endswith('\\'): return 'bilgisayarda · Command Prompt'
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
WHERE = ['']

def box(pre, seen, allseen=False, allopen=False, hs=None):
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
        if r['e']['id'] not in FIRST: FIRST[r['e']['id']] = (r, WHERE[0])
    if not rows: return ''
    new, old = [], []
    for r in rows:
        vk = vkey(r)
        first_here = r['e']['id'] not in ids
        ids.add(r['e']['id'])
        if vk not in seen and not allseen:
            new.append(row(r, True, hs)); seen.add(vk)
        else:
            old.append(row(r, allopen and first_here, hs))
            seen.add(vk)
    o = ['<div class="kx">']
    if allopen:
        hs2 = set()
        new, old = [x for x in new + old], []
        # sırayı koru
        new = [row(r, True, hs2) for r in rows]
    if new:
        o.append('<div class="kxh">Satır satır: bu komutlar ne yapıyor?</div>' + ''.join(new))
        if old:
            o.append('<details class="kxm"><summary>Bu bloktaki diğer %d komut (daha önce gördüklerin)</summary>%s</details>' % (len(old), ''.join(old)))
    else:
        o.append('<details class="kxm solo"><summary>Satır satır: bu bloktaki %d komut ne yapıyor?</summary>%s</details>' % (len(old), ''.join(old)))
    o.append('</div><!--/kx-->')
    return ''.join(o)

def inject(s, seen, allseen=False, allopen=False):
    s = KX.sub('', s)
    hs = set()
    return CLI.sub(lambda m: m.group(1) + box(m.group(2), seen, allseen, allopen, hs), s)

EXTRA = {  # kitapta CLI bloğunda geçmeyen ama sözlükte olan komutlar için örnek
    'nodomlookup': ('R1', '(config)#', 'no ip domain-lookup'),
    'no': ('R1', '(config)#', 'no hostname'),
}
SEC23 = ('<div class="kxs"><h3>İki dosya: running-config ve startup-config</h3>'
 '<p>Cihazda ayarların <b>iki ayrı kopyası</b> vardır. Bu dersin en çok karıştırılan konusu budur; <code>copy running-config startup-config</code> komutunun neden var olduğunu bu tablo açıklar.</p>'
 '<div class="tw"><table><tr><th style="width:24%"></th><th>running-config</th><th>startup-config</th></tr>'
 '<tr><td><b>Nedir?</b></td><td>Cihazın <b>şu anda çalıştığı</b> ayarlar</td><td>Cihaz <b>açılırken okuduğu</b> kayıtlı ayarlar</td></tr>'
 '<tr><td><b>Nerede durur?</b></td><td>RAM (geçici bellek)</td><td>NVRAM (kalıcı bellek)</td></tr>'
 '<tr><td><b>Ne zaman değişir?</b></td><td>Yazdığın her yapılandırma komutunda, anında</td><td>Yalnızca sen <code>copy running-config startup-config</code> yazınca</td></tr>'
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

def glossary_page(first):
    """Komut Kütüphanesi sayfasının sonuna eklenen örnekli sözlük (gruplara göre)."""
    o = ['<div class="kxl"><h2 class="sec">Komut sözlüğü: her komut, örneğiyle</h2>'
         '<p>Yukarıdaki tablolar hızlı bakış içindir. Aşağıda kitapta geçen her komutun <b>ne yaptığı</b>, kitaptaki bir örneği, yazınca <b>ekranda ne göreceğin</b> ve en sık yapılan hata yer alır. '
         'Derslerde her komut bloğunun altındaki “Satır satır” kutuları da bu sözlükten gelir; orada açıklamalar o dersteki adreslere göre yazılmıştır.</p>']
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
    FIRST.clear()
    def cnt(a, b): n[0] += b.count('<div class="kx">'); return b
    for L in D['levels']:
        for x in L['lessons']:
            WHERE[0] = x['num']
            for k in ('html', 'ex', 'sol_html', 'foy_html'):
                if x.get(k): x[k] = cnt(0, inject(x[k], seen, False, x['num'] in OPEN and k == 'html'))
    # 2.3: iki dosya bölümü (ikinci komut bloğunun kutusundan hemen sonra)
    for L in D['levels']:
        for x in L['lessons']:
            if x['num'] == '2.3':
                s = KXS.sub('', x['html'])
                mark = '<h3>Hayat kurtaran klavye alışkanlıkları</h3>'
                assert mark in s
                x['html'] = s.replace(mark, SEC23 + mark, 1)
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
.kx>.kxh{font-weight:700;font-size:13.5px;color:var(--lv);margin:0 0 2px}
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
@media (max-width:640px){.kr{grid-template-columns:minmax(0,1fr);gap:2px}.kx{padding:10px 11px 2px}}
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
