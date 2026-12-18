# -*- coding: utf-8 -*-
"""Python Usta içerik yardımcıları. Kod örneklerinin 'Ekranda' çıktısı elle yazılmaz: derleme sırasında kod gerçekten çalıştırılır."""
import html, io, contextlib, builtins, traceback, re
E = lambda s: html.escape(s, quote=False)
def p(*t): return ''.join('<p>%s</p>' % x for x in t)
def h3(t): return '<h3>%s</h3>' % t
def box(k, lbl, body): return '<div class="box %s"><div class="lbl">%s</div>%s</div>' % (k, lbl, body if body.startswith('<') else '<p>%s</p>' % body)
def tip(l, b): return box('tip', l, b)
def life(b): return box('life', 'Gerçek hayattan', b)
def warn(b): return box('warn', 'Dikkat — sık yapılan hata', b)
def gorev(b): return box('task', 'Görev', b)
def ara(b): return box('verify', 'Ara kontrol', b)
def geldik(b): return box('tip', 'Buraya nasıl geldik?', b)
def kopru(b): return box('tip', 'Sonraki derse köprü', b)
def kst(n, t): return '<p class="kst"><span>%d</span>%s</p>' % (n, t)
def step(n, t): return '<div class="step"><span class="n">%d</span><div>%s</div></div>' % (n, t)
def ol(*items): return '<ol class="num">%s</ol>' % ''.join('<li>%s</li>' % i for i in items)
def tw(head, rows, widths=None):
    th = ''.join('<th%s>%s</th>' % ((' style="width:%s"' % widths[i]) if widths and widths[i] else '', h) for i, h in enumerate(head))
    return '<div class="tw"><table><tr>%s</tr>%s</table></div>' % (th, ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % c for c in r) for r in rows))
def run(code, inp=()):
    """kodu çalıştırır; (çıktı, hata var mı) döndürür. input() çağrıları inp listesinden beslenir ve ekrandaki gibi yankılanır."""
    buf = io.StringIO(); it = iter(inp)
    def _input(m=''):
        v = next(it); print(str(m) + str(v)); return str(v)
    g = {'__name__': '__main__', 'input': _input}
    try:
        with contextlib.redirect_stdout(buf): exec(compile(code, 'program.py', 'exec'), g)
        return buf.getvalue().rstrip('\n'), False
    except StopIteration: raise SystemExit('input için değer eksik:\n' + code)
    except BaseException as e:
        last = traceback.format_exception_only(type(e), e)[-1].strip()
        return (buf.getvalue() + last).strip('\n'), True
def py(code, inp=(), name='ornek.py', show=True, expect_error=False):
    """çalıştırılabilir Python kutusu + gerçek çıktısı"""
    code = code.strip('\n'); out, err = run(code, inp)
    assert err == expect_error, ('BEKLENMEYEN ' + ('HATA' if err else 'BAŞARI') + ':\n' + code + '\n→ ' + out)
    s = '<div class="cli py"><div class="bar"><i></i><i></i><i></i><span>Python — %s</span></div><pre>%s</pre></div>' % (name, E(code))
    if show: s += '<div class="pyx%s"><span>%s</span><pre>%s</pre></div>' % (' err' if err else '', 'Hata mesajı' if err else 'Ekranda', E(out) if out else '(ekrana bir şey yazılmaz)')
    return s
def alg(lines, name='Algoritma'):
    """çalıştırılmayan düz blok: algoritma adımları, işlem önceliği çözümü"""
    return '<div class="cli alg"><div class="bar"><i></i><i></i><i></i><span>%s</span></div><pre>%s</pre></div>' % (name, E(lines.strip('\n')))
def kendin(q, a): return box('task', 'Şimdi kendin yap', p(q) + '<details class="kkq"><summary>Çözümü göster</summary>%s</details>' % a)
def sira(q, a): return '<details class="kkq"><summary><b>Sıra sende:</b> %s</summary><div>%s</div></details>' % (q, a)
def quiz(q, opts, a, why):
    L = 'ABCD'; assert a in L[:len(opts)]
    return '<div class="quiz" data-a="%s"><div class="q"><b>%s</b></div>%s<div class="ans"><b>Cevap: %s</b> — %s</div></div>' % (a, q, ''.join('<button class="opt" data-l="%s"><span>%s</span><em>%s</em></button>' % (L[i], L[i], t) for i, t in enumerate(opts)), a, why)
def exam(note, qs, tasks):
    s = '<div class="note">%s</div><h3>Bölüm A — Kavram soruları</h3>' % note
    s += ''.join('<div class="exq"><div class="qn">%d</div>%s</div>' % (i + 1, q) for i, q in enumerate(qs))
    return s + '<h3>Bölüm B — Uygulama görevleri</h3>' + ''.join(step(i + 1, t) for i, t in enumerate(tasks))
def foy(amac, adimlar, sorular, dk):
    s = '<div class="fhead"><span>Ad Soyad: <u></u></span><span>Sınıf / No: <u class="s"></u></span><span>Tarih: <u class="s"></u></span><span>Süre: <b>%d dk</b></span></div>' % dk
    s += p('<b>Amaç:</b> ' + amac) + h3('Yönerge') + ''.join(step(i + 1, t) for i, t in enumerate(adimlar))
    return s + h3('Sorular') + ''.join('<div class="fq"><p>%d. %s</p><div class="ln"></div><div class="ln"></div></div>' % (i + 1, q) for i, q in enumerate(sorular))
def sol(govde, cevaplar): return govde + h3('Soruların cevapları') + ''.join(step(i + 1, c) for i, c in enumerate(cevaplar))
def ders(num, title, body, ex=None, foyno=None, foy_title=None, foy_html=None, sol_html=None, dk=20, odev=None, teslim='Program dosyası (.py) ya da ekran görüntüsü'):
    d = {'num': num, 'title': title, 'html': body}
    if ex: d['ex_title'], d['ex'] = ex
    if foyno: d.update({'foy': foyno, 'foy_title': foy_title, 'foy_html': foy_html, 'sol_html': sol_html, 'foy_min': dk})
    d['_odev'] = {'g': odev, 't': teslim} if odev else None
    return d

# ───────── akış şeması (SVG) ─────────
def flow(nodes, cap=None):
    """nodes: ('s'|'e'|'io'|'p', metin) · ('if', koşul, [evet düğümleri], [hayır düğümleri]) · ('while', koşul, [gövde düğümleri])"""
    CX, W, H, G = 235, 168, 26, 18; o = []; y = [10]
    T = lambda x, yy, t, sz=7.2, w=500, c='#12202f', a='middle': '<text x="%.1f" y="%.1f" font-size="%s" font-weight="%d" fill="%s" text-anchor="%s">%s</text>' % (x, yy, sz, w, c, a, E(t))
    LN = lambda pts, arrow=True: '<polyline points="%s" fill="none" stroke="#5b6b7c" stroke-width="1.1"%s/>' % (' '.join('%.1f,%.1f' % q for q in pts), ' marker-end="url(#ok)"' if arrow else '')
    def shape(k, t, cx, yy, w=W):
        x = cx - w / 2
        if k in 'se': return '<rect x="%.1f" y="%.1f" width="%d" height="%d" rx="13" fill="#12202f"/>' % (cx - 46, yy, 92, H) + T(cx, yy + 16.5, t, 7.4, 700, '#fff')
        if k == 'io': return '<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="#e6f2f8" stroke="#0a7eae" stroke-width="1"/>' % (x + 10, yy, x + w, yy, x + w - 10, yy + H, x, yy + H) + T(cx, yy + 16.5, t)
        if k == 'p': return '<rect x="%.1f" y="%.1f" width="%d" height="%d" rx="4" fill="#fdfefe" stroke="#5b6b7c" stroke-width="1"/>' % (x, yy, w, H) + T(cx, yy + 16.5, t)
        if k == 'd': return '<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="#faf5e8" stroke="#b98a1f" stroke-width="1"/>' % (cx, yy, cx + w / 2, yy + 20, cx, yy + 40, cx - w / 2, yy + 20) + T(cx, yy + 23, t, 7.2, 700)
    def stack(items, cx, y0, w):
        yy = y0
        for i, (k, t) in enumerate(items):
            if i: o.append(LN([(cx, yy - G), (cx, yy)]))
            o.append(shape(k, t, cx, yy, w)); yy += H + G
        return yy - G
    first = True
    for n in nodes:
        if not first: o.append(LN([(CX, y[0] - G), (CX, y[0])]))
        first = False
        if n[0] in ('s', 'e', 'io', 'p'): o.append(shape(n[0], n[1], CX, y[0])); y[0] += H + G
        elif n[0] == 'if':
            _, cond, yes, no = n; top = y[0]; o.append(shape('d', cond, CX, top, 150)); by = top + 40 + G; R, Lx = CX + 148, CX - 148
            o.append(LN([(CX + 75, top + 20), (R, top + 20), (R, by)])); o.append(T(CX + 84, top + 15, 'Evet', 6.4, 700, '#256b42', 'start'))
            ey = stack(yes, R, by, 136)
            if no:
                o.append(LN([(CX - 75, top + 20), (Lx, top + 20), (Lx, by)])); o.append(T(CX - 84, top + 15, 'Hayır', 6.4, 700, '#a63a33', 'end')); ny = stack(no, Lx, by, 136)
            else: ny = by; o.append(T(CX - 84, top + 15, 'Hayır', 6.4, 700, '#a63a33', 'end')); o.append(LN([(CX - 75, top + 20), (Lx, top + 20)], False))
            jy = max(ey, ny) + G
            o.append(LN([(R, ey), (R, jy), (CX + 2, jy)])); o.append(LN([(Lx, ny if no else top + 20), (Lx, jy), (CX - 2, jy)])); y[0] = jy + G
            o.append(LN([(CX, jy), (CX, y[0])], False))
        elif n[0] == 'while':
            _, cond, body = n; top = y[0]; o.append(shape('d', cond, CX, top, 150)); by = top + 40 + G
            o.append(LN([(CX, top + 40), (CX, by)])); o.append(T(CX + 6, top + 52, 'Evet', 6.4, 700, '#256b42', 'start'))
            ey = stack(body, CX, by, W); Lx, R = CX - 128, CX + 128
            o.append(LN([(CX, ey), (CX, ey + 10), (Lx, ey + 10), (Lx, top + 20), (CX - 75, top + 20)]))
            o.append(T(CX + 84, top + 15, 'Hayır', 6.4, 700, '#a63a33', 'start')); jy = ey + 10 + G
            o.append(LN([(CX + 75, top + 20), (R, top + 20), (R, jy), (CX + 2, jy)])); y[0] = jy + G; o.append(LN([(CX, jy), (CX, y[0])], False))
    hgt = y[0] - G + 10
    svg = '<svg width="470pt" height="%dpt" viewBox="0 0 470 %d" xmlns="http://www.w3.org/2000/svg" font-family="Sat"><defs><marker id="ok" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0 L7,3.5 L0,7 z" fill="#5b6b7c"/></marker></defs>%s</svg>' % (hgt, hgt, ''.join(o))
    return '<div class="fig">%s</div>' % svg + ('<p class="cap">%s</p>' % cap if cap else '')
