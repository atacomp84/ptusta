# -*- coding: utf-8 -*-
"""PT Usta komut sözlüğü — çekirdek: yardımcılar ve kayıt fonksiyonu.

Her kayıt: E(kimlik, mod_regex, komut_regex, genel_yazım, açıklama, ekranda, dikkat, grup)
 açıklama / ekranda / dikkat : str ya da f(m, ctx) -> str
 Yer tutucular: $1 $2 ... (regex grupları), $if (içinde bulunulan arayüz), $dev (cihaz adı)
"""
import re, ipaddress, html

G = []          # sıra önemli: ilk eşleşen kazanır
GROUPS = []     # ek için başlık sırası


def E(id, mode, rx, syn, t, g=None, h=None, grp=None):
    if grp and grp not in GROUPS:
        GROUPS.append(grp)
    G.append(dict(id=id, mode=re.compile(mode) if mode else None,
                  rx=re.compile('^' + rx + '$', re.I), syn=syn, t=t, g=g, h=h,
                  grp=grp or (GROUPS[-1] if GROUPS else 'Genel')))


IP = r'(\d+\.\d+\.\d+\.\d+)'
IFN = r'((?:g|gi|gig|gigabitethernet|fa|f|fastethernet|s|se|serial)\s?\d+(?:/\d+)*)'


def c(s):
    return '<code>' + html.escape(str(s), quote=False) + '</code>'


def plen(mask):
    return ipaddress.ip_network('0.0.0.0/' + mask).prefixlen


def netinfo(ip, mask):
    """(ağ/önek, ilk, son, kullanılabilir adet)"""
    n = ipaddress.ip_network(ip + '/' + mask, strict=False)
    hosts = n.num_addresses - 2 if n.prefixlen < 31 else n.num_addresses
    if n.prefixlen >= 31:
        return str(n), str(n[0]), str(n[-1]), hosts
    return str(n), str(n[1]), str(n[-2]), hosts


def wild(net, wc):
    """Wildcard maskeyi okunur hale getirir."""
    try:
        mask = '.'.join(str(255 - int(x)) for x in wc.split('.'))
        n = ipaddress.ip_network(net + '/' + mask, strict=False)
        return '%s ağı (%s – %s)' % (c(str(n)), n[0], n[-1])
    except Exception:
        return c(net + ' ' + wc)


def ifdesc(name):
    n = name.strip()
    low = n.lower().replace(' ', '')
    if low.startswith('range'):
        return c(n[5:].strip()) + ' aralığındaki portların hepsi'
    if low.startswith('vlan'):
        return 'VLAN ' + low[4:] + ' sanal arayüzü (SVI)'
    if low.startswith('loopback') or low.startswith('lo'):
        return c(n) + ' sanal arayüzü'
    if low.startswith('tunnel'):
        return c(n) + ' tünel arayüzü'
    if low.startswith('port-channel'):
        return c(n) + ' demet arayüzü'
    if '.' in low:
        return c(n) + ' alt arayüzü'
    full = {'g': 'GigabitEthernet', 'f': 'FastEthernet', 's': 'Serial'}.get(low[0], '')
    num = re.sub(r'^[a-z]+', '', low)
    return c(n) + (' (%s%s)' % (full, num) if full else '') + ' arayüzü'


PARENT = {
    '(config)#': ('yetkili moda', '#'),
    '(config-if)#': ('genel yapılandırma moduna', '(config)#'),
    '(config-if-range)#': ('genel yapılandırma moduna', '(config)#'),
    '(config-subif)#': ('genel yapılandırma moduna', '(config)#'),
    '(config-line)#': ('genel yapılandırma moduna', '(config)#'),
    '(config-vlan)#': ('genel yapılandırma moduna', '(config)#'),
    '(config-router)#': ('genel yapılandırma moduna', '(config)#'),
    '(config-rtr)#': ('genel yapılandırma moduna', '(config)#'),
    '(dhcp-config)#': ('genel yapılandırma moduna', '(config)#'),
    '(config-ext-nacl)#': ('genel yapılandırma moduna', '(config)#'),
    '(config-std-nacl)#': ('genel yapılandırma moduna', '(config)#'),
    '(config-isakmp)#': ('genel yapılandırma moduna', '(config)#'),
    '(config-crypto-map)#': ('genel yapılandırma moduna', '(config)#'),
    '(config-webvpn)#': ('genel yapılandırma moduna', '(config)#'),
    '#': ('kullanıcı moduna ya da oturumun dışına', '>'),
    '>': ('oturumun dışına', ''),
}


def lookup(mode, cmd):
    for e in G:
        if e['mode'] and not e['mode'].search(mode):
            continue
        m = e['rx'].match(cmd)
        if m:
            return e, m
    return None, None


def fill(tpl, m, ctx):
    if tpl is None:
        return None
    if callable(tpl):
        tpl = tpl(m, ctx)
        if tpl is None:
            return None
        if isinstance(tpl, tuple):
            return (tpl[0], fill(tpl[1], m, ctx))
        # çağrılabilirden gelen metin hazırdır; yalnızca $1.. doldurulur
    if isinstance(tpl, tuple):
        return (tpl[0], fill(tpl[1], m, ctx))

    def rep(x):
        k = x.group(1)
        if k == 'if':
            return ifdesc(ctx.get('if') or 'bu arayüz') if ctx.get('if') else 'bu arayüz'
        if k == 'dev':
            return c(ctx.get('dev') or 'cihaz')
        if k == 'D':
            d = ctx.get('dev') or 'R1'
            return html.escape(d if not d.endswith('\\') and d not in ('ftp',) else 'R1', quote=False)
        try:
            v = m.group(int(k))
        except Exception:
            return x.group(0)
        return html.escape(v or '', quote=False)
    out = re.sub(r'(?<!\$)\$(if|dev|D|\d)', rep, tpl.replace('$$', '\x00'))
    return out.replace('\x00', '$')
