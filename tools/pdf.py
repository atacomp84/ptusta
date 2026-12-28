# -*- coding: utf-8 -*-
"""PT Usta PDF'leri (WeasyPrint): index.html içindeki bookdata'dan üç kitap üretir.
  PT-Usta-Egitim-Kitabi.pdf   öğretmen kitabı: dersler, laboratuvar kartları, föyler + çözümleri, sınavlar, cevap anahtarları
  PT-Usta-Ogrenci-Kitabi.pdf  öğrenci kitabı: föy çözümleri, sınav cevapları ve alıştırma cevapları yok
  PT-Usta-Atolye-Foyleri.pdf  yalnız föyler (çözümsüz; öğrenciye dağıtılabilir)
Çözümler sayfada değil: cozum/ptusta-cozumler.json (tools/cozum.py kapat yazar) gerekir.
Kullanım: python3 tools/pdf.py [çıktı klasörü]"""
import re, json, os, sys, html
from weasyprint import HTML
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'pdf')
os.makedirs(OUT, exist_ok=True)
h = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
D = json.loads(re.search(r'id="bookdata">(.*?)</script>', h, re.S).group(1).replace('<\\/', '</'))
ICO = json.loads(re.search(r'id="pticons">(.*?)</script>', h, re.S).group(1))
CZ = {r['k']: r['h'] for r in json.load(open(os.path.join(ROOT, 'cozum', 'ptusta-cozumler.json'), encoding='utf-8'))['rows']}
def _geri(x):
    if isinstance(x, str): return re.sub(r'<div class="ogr" data-cz="(\w+)"[^>]*>.*?</div><!--/ogr-->', lambda m: '<div class="ogr">%s</div><!--/ogr-->' % CZ[m.group(1)], x, flags=re.S)
    if isinstance(x, list): return [_geri(y) for y in x]
    if isinstance(x, dict): return {k: _geri(v) for k, v in x.items()}
    return x
D = _geri(D)
SURUM = re.search(r'id="appv">([^<]*)<', h).group(1)
KXCSS = re.search(r'/\*kx\*/(.*?)/\*-kx\*/', h, re.S).group(1)
E = html.escape
# sınav cevap anahtarı: A bölümündeki "Cevap: X"
SINAVK = {L['n']: re.findall(r'<b>Cevap: ([A-D])</b>', L['exam']) for L in D['levels']}

def temiz(s, cevap=True):
    s = re.sub(r'ptico:([\w-]+)', lambda m: ICO.get(m.group(1), ''), s)
    # WeasyPrint paint-order bilmez, beyaz kontur yazıyı örter: önce konturlu, üstüne kontursuz yazı
    s = re.sub(r'(<text [^>]*?)( paint-order="stroke"[^>]*)(>.*?</text>)', r'\1\2\3\1\3', s, flags=re.S)
    s = re.sub(r'<details class="kxm[^"]*">.*?</details>', '', s, flags=re.S)       # daha önce öğretilmiş komutların katlı açıklaması: baskıda yok
    # yeni ders düzeni: “Hepsi bir arada” listesi baskıda tekrar olur, yalnız komutlar kalır; boşluklar elle doldurulur
    s = re.sub(r'<input [^>]*size="(\d+)"[^>]*>', lambda m: '<u class="bs">%s</u>' % ('&nbsp;' * (int(m.group(1)) * 2)), s)
    s = re.sub(r'<details class="card[^"]*"><summary>(.*?)</summary>', r'<div class="card"><p class="cs">\1</p>', s, flags=re.S)
    s = re.sub(r'<details class="kkq[^"]*"><summary>(.*?)</summary>', r'<div class="kkq"><p class="kks">\1</p>', s, flags=re.S)
    s = re.sub(r'<details[^>]*><summary>(.*?)</summary>', r'<div class="kkq"><p class="kks">\1</p>', s, flags=re.S).replace('</details>', '</div>')
    s = re.sub(r'<button class="opt" data-l="(.)"><span>.</span><em>(.*?)</em></button>', r'<div class="opt"><b>\1)</b> \2</div>', s, flags=re.S)
    if not cevap:
        s = s.replace(' Cevaplar öğretmenin sınıfına açınca görünür.', '')
        s = re.sub(r'<div class="ogr">.*?</div><!--/ogr-->', '', s, flags=re.S)
    s = re.sub(r'<p class="ogr-kilit">.*?</p>', '', s)
    return s

CSS = ''':root{--paper:#fff;--panel:#fff;--ink:#15212c;--ink2:#2f3e4d;--muted:#5d6d7e;--line:#dce4ec;--line2:#c9d5e0;--lv:#0a7eae;--code-bg:#eef4f8;--code-ink:#0a5f80;
--task:#ecf6f0;--task-b:#c3decf;--task-i:#256b42;--life:#faf5e8;--life-i:#7a580c;--warn:#fbefec;--warn-b:#ecccc3;--warn-i:#a63a33;--ok:#2f8f5b;--bad:#c2413b;--sat:"DM Sans","DejaVu Sans",sans-serif;--mono:"DejaVu Sans Mono",monospace}
@page{size:A4;margin:18mm 16mm 20mm 16mm;@bottom-left{content:string(alt);font:8pt "DM Sans";color:#667}@bottom-right{content:counter(page);font:600 9pt "DM Sans";color:#334}}
@page kapak{margin:0;@bottom-left{content:none}@bottom-right{content:none}}
@page bos{@bottom-left{content:none}}
*{box-sizing:border-box}
body{font:10.2pt/1.5 "DM Sans","DejaVu Sans",sans-serif;color:#1a2230}
h1{font-size:21pt;line-height:1.15;margin:0 0 4mm;string-set:alt content()}
h2{font-size:14pt;margin:7mm 0 3mm;break-after:avoid}
h3{font-size:11.6pt;margin:6mm 0 2mm;break-after:avoid;color:#12314a}
p{margin:0 0 2.4mm;orphans:2;widows:2}
code{font:9pt "DejaVu Sans Mono",monospace;background:#eef2f6;padding:0 2px;border-radius:2px}
img{max-width:100%}svg{max-width:100%;height:auto}
.kapak{page:kapak;height:297mm;background:#0f1b2b;color:#fff;padding:60mm 24mm 0;break-after:page;position:relative}
.kapak .ust{font:600 11pt "DM Sans";letter-spacing:.2em;color:#7fd1a6}
.kapak h1{font-size:44pt;margin:8mm 0 4mm;color:#fff;string-set:none}
.kapak p{font-size:14pt;color:#c9d6e4;max-width:130mm}
.kapak .yazar{position:absolute;bottom:30mm;left:24mm;font-size:12pt;color:#fff}
.kapak .kod{margin-top:18mm;font:12pt/1.6 "DejaVu Sans Mono";color:#9fe3bd;background:#16263a;border-radius:4mm;padding:8mm;width:120mm}
.kunye{page:bos;break-after:page;padding-top:150mm;font-size:9pt;color:#445}
.icd{break-after:page}.icd h2{string-set:alt "İçindekiler"}
.icd .sv{font-weight:700;margin:4mm 0 1mm;padding:1.2mm 2.5mm;color:#fff;border-radius:1.5mm}
.icd a{display:block;color:inherit;text-decoration:none;padding:.5mm 2.5mm}
.icd a::after{content:leader(".") target-counter(attr(href),page);color:#556}
.sev{break-before:page;break-after:page;page:bos;padding-top:80mm}
.sev .no{font:700 60pt "DM Sans";line-height:1}.sev h1{font-size:30pt}.sev p{font-size:12pt;color:#445;max-width:140mm}
.sev ol{margin-top:8mm;font-size:11pt;color:#334}
.ders{break-before:page}
.et{display:inline-block;font:700 8.5pt "DM Sans";letter-spacing:.08em;color:#fff;border-radius:10mm;padding:.8mm 3.2mm;margin-bottom:2.5mm}
.bolum{margin-top:8mm;border-top:1.2pt solid #1a2230;padding-top:2mm;font:700 9pt "DM Sans";letter-spacing:.12em;text-transform:uppercase;color:#334;break-after:avoid}
.box{border:.6pt solid #c9d6e4;border-left:2.4pt solid #0a7eae;border-radius:1.5mm;padding:2.2mm 3mm 1mm;margin:3mm 0;background:#f6fafd}
.box .lbl{font:700 8.4pt "DM Sans";letter-spacing:.04em;color:#0a5f86;margin-bottom:1mm}
.box.warn{border-left-color:#d0731b;background:#fff8f0}.box.warn .lbl{color:#a2540c}
.box.task{border-left-color:#2f8f5b;background:#f3faf6}.box.task .lbl{color:#1f6e44}
.box.verify{border-left-color:#6d4fc2;background:#f7f5fd}.box.verify .lbl{color:#523a9a}
.box.life{border-left-color:#b8336a;background:#fdf5f8}.box.life .lbl{color:#8f2552}
.kst{font-weight:600;margin:3.5mm 0 1.2mm;break-after:avoid}.kst span{display:inline-block;width:5mm;height:5mm;line-height:5mm;text-align:center;border-radius:50%;background:#1a2230;color:#fff;font-size:8pt;margin-right:2mm}
.cli{margin:1.5mm 0 3mm;border:.6pt solid #1a2230;border-radius:1.5mm;overflow:hidden;break-inside:avoid}
.cli .bar{background:#1a2230;color:#c9d6e4;font:7.6pt "DejaVu Sans Mono";padding:.9mm 2.5mm}.cli .bar i{display:none}
.cli pre{margin:0;padding:2mm 2.5mm;font:8.6pt/1.42 "DejaVu Sans Mono",monospace;white-space:pre-wrap;word-break:break-word;background:#f7f9fb}
pre{white-space:pre-wrap;word-break:break-word;font:8.6pt/1.42 "DejaVu Sans Mono",monospace}
.tw{margin:2.5mm 0 3.5mm}table{border-collapse:collapse;width:100%;font-size:9.2pt}th,td{border:.5pt solid #c9d6e4;padding:1.2mm 2mm;text-align:left;vertical-align:top}th{background:#e9f0f6;font-weight:700}tr{break-inside:avoid}
.hdf{border-left:2pt solid #0a7eae;padding:0 0 0 4mm;margin:3mm 0}.hdf ul{margin:0;padding-left:5mm}
.kkq{border:.6pt dashed #8a97a6;border-radius:1.5mm;padding:1.5mm 2.5mm;margin:2mm 0}.kks{font:700 8.4pt "DM Sans";color:#556;margin-bottom:1mm}
.card{border:.6pt solid #c9d6e4;border-radius:1.5mm;padding:2mm 3mm;margin:3mm 0}.card .cs{font-weight:700}.card .no{display:inline-block;min-width:8mm;font-weight:700;color:#0a7eae;margin-right:2mm}
.quiz{border:.6pt solid #c9d6e4;border-radius:1.5mm;padding:2mm 3mm;margin:3mm 0;break-inside:avoid}.quiz .q{margin-bottom:1.2mm}.opt{margin:.4mm 0 .4mm 3mm}
.ans{margin-top:1.5mm;font-size:8.6pt;color:#556;border-top:.4pt dotted #8a97a6;padding-top:1mm}
.step{display:flex;gap:2.5mm;margin:1.8mm 0;break-inside:avoid}.step .n{flex:none;width:5.5mm;height:5.5mm;line-height:5.5mm;text-align:center;border-radius:1.2mm;background:#e9f0f6;font:700 8.6pt "DM Sans"}
.fig{text-align:center;margin:3mm 0;break-inside:avoid}.fig svg,.fig img{max-width:160mm;max-height:150mm}
ol.num{margin:2mm 0 3mm 5mm;padding:0}ol.num li{margin-bottom:1mm}
.foy{break-before:page}.foyb{background:#1a2230;color:#fff;border-radius:1.5mm;padding:2.5mm 4mm;margin-bottom:3mm}.foyb small{font:700 8pt "DM Sans";letter-spacing:.14em;color:#9fe3bd}.foyb h2{color:#fff;margin:0;font-size:15pt}
.fhead{display:flex;gap:5mm;font-size:9pt;margin:0 0 3mm;border-bottom:.6pt solid #1a2230;padding-bottom:2mm}.fhead u{display:inline-block;width:38mm;border-bottom:.5pt solid #556;text-decoration:none}.fhead u.s{width:18mm}
.fq{margin:2mm 0}.ln{border-bottom:.5pt solid #8a97a6;height:7mm}
.exq{display:flex;gap:2.5mm;break-inside:avoid}.exq .qn{flex:none;width:6mm;font-weight:700}.exq .quiz{flex:1;margin:1.2mm 0}
.note{font-size:9.4pt;color:#445;margin-bottom:3mm}
.als{break-inside:avoid;margin:2.2mm 0;padding-left:7mm;position:relative}.als .no{position:absolute;left:0;font-weight:700}.als .cv{font-size:9pt;color:#556}
.ak{columns:2;column-gap:8mm;font-size:8.8pt}.ak p{break-inside:avoid;margin-bottom:1.2mm}
.odev li{margin-bottom:1mm;break-inside:avoid}
a{color:inherit;text-decoration:none}
''' + KXCSS + '''
.onc{color:#445}.snr{background:#eef3fa;border-radius:1.5mm;padding:2.5mm 3.5mm .5mm;margin:2mm 0 3mm}.sc dt{font-weight:700;margin-top:2mm;break-after:avoid}.sc dd{margin:0}
.not{border-left:2pt solid #3478c8;padding-left:3.5mm;margin:3mm 0}.not.dkt{border-color:#d39a36}.not.ara{border-color:#24865d}
.adim h3>span{display:inline-block;width:5.6mm;height:5.6mm;line-height:5.6mm;text-align:center;border-radius:50%;background:#2a68b2;color:#fff;font-size:9pt;margin-right:2mm}
.ka{list-style:none;margin:2mm 0 3mm;padding:0}.ka li{display:table;width:100%;table-layout:fixed;border-top:.4pt solid #d5dde6;padding:1.2mm 0;break-inside:avoid}.ka .kc,.ka .ke{display:table-cell;vertical-align:top}.ka .kc{width:46%;padding-right:3mm;font:8.6pt/1.45 "DejaVu Sans Mono",monospace;word-break:break-word}.ka .kc i{font-style:normal;color:#667}.ka .ke p{margin:0 0 1mm}.ke em{font-style:normal;color:#667}
.ka .y{display:block;break-inside:auto}.ka .y .kc,.ka .y .ke{display:block;width:auto}.ka .y .kc{background:#eef3fa;padding:1mm 2mm;margin-bottom:1.2mm}.kp{margin:0 0 1.5mm;font-size:9pt}.kp dt{float:left;clear:left;min-width:28mm;padding-right:3mm;font:8.4pt/1.6 "DejaVu Sans Mono",monospace;color:#2a68b2}.kp dd{margin:0 0 .6mm 31mm}.kd{font-size:9.2pt}.kd p{margin:0 0 .8mm}
.tum{border:.6pt solid #c9d6e4;border-radius:1.5mm;padding:0 3mm;margin:2mm 0 4mm;font-size:9pt}.tum .tb{font-weight:700;margin:2mm 0 0;break-after:avoid}.tum .ka{margin:0}
.bd{border:.6pt solid #1a2230;border-radius:1.5mm;padding:2mm 3mm;margin:2mm 0 3mm;font:8.8pt/1.9 "DejaVu Sans Mono",monospace}.bd ol{list-style:none;margin:0;padding:0}.bd i{font-style:normal;color:#667}.bs{text-decoration:none;border-bottom:.6pt solid #1a2230}
.kx{margin:0 0 4mm;font-size:9pt}.kk{break-inside:auto}.kx pre,.kk pre{font-size:8pt}
'''
def sayfa(govde, ad):
    doc = '<!doctype html><html lang="tr"><meta charset="utf-8"><title>%s</title><meta name="author" content="Atakan Üçler"><style>%s</style><body>%s' % (ad, CSS, govde)
    yol = os.path.join(OUT, ad + '.pdf'); d = HTML(string=doc).render(); d.write_pdf(yol); print(ad, len(d.pages), 'sayfa'); return yol

NL = sum(len(L['lessons']) for L in D['levels']); NF = sum(1 for L in D['levels'] for x in L['lessons'] if x.get('foy'))
def kapak(alt):
    return ('<div class="kapak"><div class="ust">ATAKAN ÜÇLER</div><h1>PT Usta</h1><p>%s</p><div class="kod">Router&gt; enable<br>Router# configure terminal<br>Router(config)# hostname Usta</div><div class="yazar">Atakan Üçler · 2026</div></div>' % alt +
            '<div class="kunye"><b>PT Usta — Packet Tracer Eğitim Kitabı</b><br>Yazan: Atakan Üçler<br>© 2026 Atakan Üçler. Tüm hakları saklıdır. Yazarın yazılı izni olmadan çoğaltılamaz, dağıtılamaz.<br>Cisco ve Packet Tracer, Cisco Systems, Inc.’in ticari markalarıdır; bu kitap Cisco ile bağlantılı değildir.<br>Uygulama %s ile aynı içerik.</div>' % SURUM)
def foy_html(x):
    return '<section class="foy" id="foy%d"><div class="foyb"><small>ATÖLYE FÖYÜ %d · DERS %s · %d DK</small><h2 style="string-set:alt \'Atölye Föyü %d\'">%s</h2></div>%s</section>' % (x['foy'], x['foy'], x['num'], x.get('foy_min', 30), x['foy'], x['foy_title'], temiz(x['foy_html']))
def coz_html(x):
    return '<section class="foy" id="coz%d"><div class="foyb"><small>ÇÖZÜM · FÖY %d · DERS %s</small><h2 style="string-set:alt \'Föy %d — Çözüm\'">%s</h2></div>%s</section>' % (x['foy'], x['foy'], x['num'], x['foy'], x['foy_title'], temiz(x['sol_html']))
PR = {}
for s in D['practice']: PR.setdefault(s['lesson'], []).append(s)
LAB = {l['num']: l for l in D.get('labs13', [])}
S6 = {g['num']: g for g in D.get('s6labs', [])}

def kitap(ogrenci=False):
    b = kapak(('Öğrenci kitabı — ' if ogrenci else 'Öğretmen kitabı — ') + 'Packet Tracer ile sıfırdan ileri düzeye ağ eğitimi: %d seviye, %d ders, %d atölye föyü, %d alıştırma.' % (len(D['levels']), NL, NF, sum(len(s['items']) for s in D['practice'])))
    ic = '<div class="icd"><h2>İçindekiler</h2>'
    for L in D['levels']:
        ic += '<div class="sv" style="background:%s">Seviye %d — %s</div>' % (L['color'], L['n'], L['name'])
        for x in L['lessons']: ic += '<a href="#d%s">%s &nbsp;%s</a>' % (x['num'].replace('.', '-'), x['num'], x['title'])
        ic += '<a href="#sinav%d">Seviye %d sınavı</a>' % (L['n'], L['n'])
    ic += '<div class="sv" style="background:#334">Ekler</div><a href="#komut">Komut kütüphanesi</a>' + ('' if ogrenci else '<a href="#ak">Alıştırma cevapları</a><a href="#sk">Sınav cevap anahtarı</a>') + ''.join('<a href="#%s">%s</a>' % (e['id'], e['title']) for e in D['ekler']) + '</div>'
    b += ic; ak = ''; sk = ''
    for L in D['levels']:
        b += '<section class="sev"><div class="no" style="color:%s">%d</div><h1>%s</h1><p>%s</p><ol>%s</ol></section>' % (L['color'], L['n'], L['name'], L['desc'], ''.join('<li>%s &nbsp;%s</li>' % (x['num'], x['title']) for x in L['lessons']))
        for x in L['lessons']:
            k = x['num'].replace('.', '-')
            b += '<section class="ders" id="d%s"><span class="et" style="background:%s">SEVİYE %d · DERS %s</span><h1>%s</h1>%s' % (k, L['color'], L['n'], x['num'], x['title'], temiz(x['html']))
            if x.get('ex'): b += '<div class="bolum">İkinci örnek — %s</div>%s' % (x.get('ex_title', ''), temiz(x['ex']))
            if x['num'] in LAB: b += '<div class="bolum">Laboratuvar kartı — %s</div>%s' % (LAB[x['num']]['title'], temiz(LAB[x['num']]['html']))
            if x['num'] in S6: b += '<div class="bolum">Ek laboratuvar kartları</div>' + ''.join('<h3>%s</h3>%s' % (E(re.sub(r'\s+', ' ', c['title']).strip()), temiz(c['html'])) for c in S6[x['num']]['cards'])
            for s in PR.get(x['num'], []):
                b += '<div class="bolum">Alıştırmalar — %s</div><p>%s %s</p>' % (s['title'], s['intro'], 'Cevaplarını PT Usta uygulamasında kontrol edebilirsin.' if ogrenci else 'Cevaplar kitabın sonunda.')
                cv = []
                for i, it in enumerate(s['items'], 1):
                    b += '<div class="als"><span class="no">%d.</span>%s<div class="cv">%s</div></div>' % (i, temiz(it['q']), ' &nbsp; '.join('%s: ………………' % f[0] for f in it['f']))
                    cv.append('<b>%d.</b> %s' % (i, '; '.join(E(str(f[1][0])) for f in it['f'])))
                ak += '<p><b>Ders %s · %s</b> — %s</p>' % (x['num'], s['title'], ' &nbsp; '.join(cv))
            o = D['odev'].get(x['num'])
            if o: b += '<div class="bolum">Ödevler</div><ol class="num odev">%s</ol><p style="font-size:9pt;color:#556">Teslim: %s</p>' % (''.join('<li>%s</li>' % g for g in o['g']), o['t'])
            b += '</section>'
            if x.get('foy'): b += foy_html(x) + ('' if ogrenci else coz_html(x))
        b += '<section class="ders" id="sinav%d"><span class="et" style="background:%s">SEVİYE %d</span><h1>Seviye %d Sınavı</h1>%s</section>' % (L['n'], L['color'], L['n'], L['n'], temiz(L['exam'], cevap=False))
        sk += '<p><b>Seviye %d:</b> %s</p>' % (L['n'], ' &nbsp; '.join('%d-%s' % (i + 1, a) for i, a in enumerate(SINAVK[L['n']])))
    b += '<section class="ders" id="komut"><span class="et" style="background:#334">EK</span><h1>Komut kütüphanesi</h1>%s</section>' % temiz(D['cmd'])
    if not ogrenci:
        sb = ''
        for L in D['levels']:
            bb = re.findall(r'<details class="card"><summary><span class="no">(B\d+)</span>(.*?)</summary>.*?<div class="ogr">(.*?)</div><!--/ogr-->', L['exam'], re.S)
            if bb: sb += '<h3>Seviye %d — Bölüm B</h3>' % L['n'] + ''.join('<div class="card"><p class="cs"><span class="no">%s</span>%s</p>%s</div>' % (n, q, temiz(c)) for n, q, c in bb)
        b += '<section class="ders" id="ak"><h1>Alıştırma Cevapları</h1><div class="ak">%s</div></section><section class="ders" id="sk"><h1>Sınav Cevap Anahtarı</h1><h3>Bölüm A</h3>%s%s<p>Bölüm C uygulama görevleri öğretmen tarafından rubrikle değerlendirilir.</p></section>' % (ak, sk, sb)
    b += ''.join('<section class="ders" id="%s"><span class="et" style="background:#334">EK</span><h1>%s</h1>%s</section>' % (e['id'], e['title'], temiz(e['html'])) for e in D['ekler'])
    return b

if '--foy' not in sys.argv:
    sayfa(kitap(), 'PT-Usta-Egitim-Kitabi')
    sayfa(kitap(ogrenci=True), 'PT-Usta-Ogrenci-Kitabi')
f = kapak('Atölye Föyleri — %d föy. Her föy bir dersin uygulamasıdır; çözümler öğretmen kitabındadır.' % NF)
f += '<div class="icd"><h2>Föy dizini</h2>'
for L in D['levels']:
    f += '<div class="sv" style="background:%s">Seviye %d — %s</div>' % (L['color'], L['n'], L['name'])
    for x in L['lessons']:
        if x.get('foy'): f += '<a href="#foy%d">Föy %d &nbsp;%s &nbsp;(Ders %s · %d dk)</a>' % (x['foy'], x['foy'], x['foy_title'], x['num'], x.get('foy_min', 30))
f += '</div>' + ''.join(foy_html(x) for L in D['levels'] for x in L['lessons'] if x.get('foy'))
sayfa(f, 'PT-Usta-Atolye-Foyleri')
