# -*- coding: utf-8 -*-
"""CLI bloklarını satır satır çözer ve açıklama üretir."""
import re, html
from gloss import G, GROUPS, lookup, fill, c

PROMPT = re.compile(r'^([A-Za-z][\w.\-]*(?::\\)?)(\([^)]*\))?([>#])\s*(.*)$')

def parse_pre(pre):
    """<pre> içeriğinden (cihaz, mod, komut) satırları çıkarır."""
    out = []
    for ln in pre.split('\n'):
        t = html.unescape(re.sub(r'<[^>]+>', '', ln)).rstrip()
        if not t.strip() or t.lstrip().startswith('!') or t.startswith(' '):
            continue
        m = PROMPT.match(t)
        if not m or not m.group(4).strip():
            continue
        dev, sub, end, cmd = m.group(1), m.group(2) or '', m.group(3), m.group(4).strip()
        cmd = re.sub(r'\s{2,}.*$', '', cmd) if '←' in cmd else cmd
        out.append((dev, sub + end, cmd))
    return out

def explain(lines, ctx=None):
    """[(dev, mode, cmd)] -> [dict(cmd, mode, e, t, g, h)]; eşleşmeyenler e=None."""
    ctx = ctx if ctx is not None else {}
    res = []
    for dev, mode, cmd in lines:
        x = dict(ctx); x['mode'] = mode; x['dev'] = dev
        e, m = lookup(mode, cmd)
        if e is None:
            res.append(dict(cmd=cmd, mode=mode, e=None)); continue
        im = re.match(r'^(?:interface|int)\s+(.+)$', cmd, re.I)
        t = fill(e['t'], m, x); g = fill(e['g'], m, x); h = fill(e['h'], m, x)
        res.append(dict(cmd=cmd, mode=mode, dev=dev, e=e, t=t, g=g, h=h))
        if im: ctx['if'] = im.group(1)
        elif mode in ('(config)#', '#', '>') and not im: ctx.pop('if', None) if cmd.split()[0] not in ('do',) else None
    return res
