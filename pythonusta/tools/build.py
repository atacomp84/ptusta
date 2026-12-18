# -*- coding: utf-8 -*-
"""Python Usta derleyicisi: PT Usta kabuğunu (../../index.html) alır, içeriği (s1.py, s2.py, …) yerleştirir, Python'a göre uyarlar.
Kullanım: python3 build.py        → ../index.html üretir"""
import re, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
SRC = os.path.join(HERE, '..', '..', 'index.html'); OUT = os.path.join(HERE, '..', 'index.html')
import s1, s2
SEVIYELER = [s1.SEVIYE, s2.SEVIYE]
SURUM = 1

D = {'levels': [], 'foys': [], 'cmd': '', 'ekler': [], 's6labs': [], 'labs13': [], 'practice': [], 'odev': {}, 'odev_sinav': {}}
nums = set(); foys = []
for S in SEVIYELER:
    L = dict(S); L['lessons'] = []
    for d in S['lessons']:
        d = dict(d); o = d.pop('_odev', None)
        assert d['num'] not in nums, d['num']; nums.add(d['num'])
        if o: D['odev'][d['num']] = o
        if 'foy' in d: foys.append(d['foy'])
        L['lessons'].append(d)
    D['levels'].append(L)
assert foys == list(range(1, len(foys) + 1)), ('föy numaraları sıralı değil', foys)

h = open(SRC, encoding='utf-8').read()
m = re.search(r'(<script type="application/json" id="bookdata">)(.*?)(</script>)', h, re.S)
h = h[:m.start(2)] + json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + h[m.end(2):]
def rep(a, b, n=1):
    global h
    assert h.count(a) >= 1, a[:70]; h = h.replace(a, b) if n == 0 else h.replace(a, b, n)
def rsub(pat, b):
    global h
    h, k = re.subn(pat, lambda _: b, h, count=1, flags=re.S); assert k == 1, pat[:70]
nl, nf = len(nums), len(foys)
rep('var SW=true', 'var SW=false')          # hesaplar ve çevrimdışı kayıt bu sürümde kapalı
rsub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="Python ile sıfırdan programlama: bol örnekli dersler, atölye föyleri, çözümler ve seviye sınavları.">')
rep('PT Usta — Packet Tracer Eğitim Kitabı', 'Python Usta — Python Eğitim Kitabı', 0)
rep('PT Usta', 'Python Usta', 0); rep("'ptusta-", "'pyusta-", 0)
rep('Packet Tracer eğitim kitabı', 'Python eğitim kitabı', 0)
rep("['#alistirmalar','Subnetting alıştırmaları','alistirmalar'],", ''); rep("['#komutlar','Komut kütüphanesi','komutlar'],['#ekler','Hızlı başvuru ve ekler','ekler'],['#lab-kartlari','Lab kartları','lab-kartlari'],", '')
rsub(r'<section class="hero"><h1>.*?</p></section>', '<section class="hero"><h1>Python ile sıfırdan programlama</h1><p>%d seviye, %d ders (yeni seviyeler ekleniyor). Her dersin örnekleri sayfanın içinde çalışır; her dersin bir atölye föyü ve çözümü var. Aşağıdaki panelde her kutu bir derstir; tamamladıkların yeşil yanar.</p></section>' % (len(SEVIYELER), nl))
rsub(r'<div class="quick">.*?</div>\';', '<div class="quick"><a href="#notlar"><b>Notlarım</b><span>Sayfalara yazdığın kendi notların, tek yerde.</span></a><a href="#foyler"><b>Atölye föyleri</b><span>%d föy; her birinin yönergesi, soruları ve çözümü.</span></a><a href="#sinavlar"><b>Seviye sınavları</b><span>Her seviyenin sonunda kavram soruları ve uygulama görevleri.</span></a></div>\';' % nf)
rep('Packet Tracer’da yap ve .pkt dosyasını kaydet', 'Programı yaz, çalıştır ve .py dosyasını kaydet', 0)
rep('<b>Föy</b> seni Packet Tracer’da tek başına çalıştırır', '<b>Föy</b> sana tek başına program yazdırır')
rsub(r'<h3>Hesaplar</h3><p>.*?</p>', '<h3>Kod kutuları</h3><p>Kod kutularındaki <b>▶ Çalıştır</b> düğmesi kodu bu sayfanın içinde çalıştırır; kutuya tıklayıp kodu değiştirebilirsin. İlk çalıştırmada Python hazırlanır, birkaç saniye sürer. Bilgisayarında Python kuruluysa aynı kodu IDLE’da da çalıştırabilirsin.</p><h3>Hesaplar</h3><p>Öğretmen, sınıf ve ödev takibi Python Usta’ya sonraki adımda eklenecek; bu sürümde ilerlemen yalnızca bu cihazda saklanır.</p>')
h = re.sub(r'(<meta (?:name|property)="[^"]*" content=")[^"]*Packet Tracer[^"]*(">)', lambda q: q.group(1) + 'Python ile sıfırdan programlama: bol örnekli dersler, atölye föyleri, çözümler ve seviye sınavları.' + q.group(2), h)
rsub(r'(?<=<script type="application/json" id="hwarsiv">).*?(?=</script>)', '{}')   # PT Usta'nın ödev arşivi; Python arşivi hesaplarla birlikte gelecek
h = re.sub(r'<span id="appv">[^<]*</span>', '<span id="appv">sürüm %d</span>' % SURUM, h)
CSS = '''<style>/*py*/.cli.py pre{white-space:pre;outline:none;min-height:1.4em}.cli.alg pre{white-space:pre}.cli .pyrun{margin-left:auto;margin-right:6px;border:0;border-radius:6px;background:#2f8f5b;color:#fff;font:600 12px/1 inherit;padding:6px 10px;cursor:pointer}.cli .pyrun[disabled]{opacity:.6;cursor:wait}
.pyo{margin:-6px 0 14px;border:1px solid var(--line);border-radius:0 0 10px 10px;background:var(--panel);padding:8px 12px}.pyo b{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}.pyo pre{margin:4px 0 0;white-space:pre-wrap;font-size:13px}.pyo.err pre{color:var(--warn-i)}
.pyx{margin:-6px 0 14px;border-left:3px solid var(--line2);padding:2px 0 2px 12px}.pyx span{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}.pyx pre{margin:2px 0 0;font-size:13px;white-space:pre-wrap}.pyx.err{border-left-color:var(--warn-b)}.pyx.err pre{color:var(--warn-i)}</style>'''
JS = r'''<script>/*py*/(function(){var PY=null,loading=null;
function load(){if(PY)return Promise.resolve(PY);if(loading)return loading;loading=new Promise(function(ok,no){var s=document.createElement('script');s.src='py/pyodide.js';s.onload=function(){loadPyodide().then(function(p){PY=p;ok(p)},no)};s.onerror=function(){loading=null;no(new Error('Python yüklenemedi. Bu sayfa bir site adresinden açılmalı; internet bağlantını kontrol et.'))};document.head.appendChild(s)});return loading}
function run(box,btn){var code=box.querySelector('pre').innerText.replace(/\u00a0/g,' ');var o=box.nextElementSibling;if(!o||!o.classList.contains('pyo')){o=document.createElement('div');o.className='pyo';box.parentNode.insertBefore(o,box.nextSibling)}
o.className='pyo';o.innerHTML='<b>Çıktı</b><pre>Python hazırlanıyor… (ilk çalıştırmada birkaç saniye sürer)</pre>';btn.disabled=true;
load().then(function(p){var out=[];p.setStdout({batched:function(t){out.push(t)}});p.setStderr({batched:function(t){out.push(t)}});
try{p.runPython('import builtins,js\ndef _inp(m=""):\n    r=js.prompt(str(m))\n    r="" if r is None else r\n    print(str(m)+r)\n    return r\nbuiltins.input=_inp');p.runPython(code,{globals:p.toPy({})});o.querySelector('pre').textContent=out.join('\n')||'(ekrana bir şey yazılmadı)'}
catch(e){var L=String(e.message||e).trim().split('\n');var k=L.findIndex(function(x){return /File "<exec>"/.test(x)});o.className='pyo err';o.querySelector('b').textContent='Hata';o.querySelector('pre').textContent=(out.length?out.join('\n')+'\n':'')+(k>=0?L.slice(k):L.slice(-3)).join('\n').replace(/File "<exec>", /g,'')}
btn.disabled=false},function(e){o.className='pyo err';o.querySelector('pre').textContent=e.message;btn.disabled=false})}
function arm(){document.querySelectorAll('.cli.py').forEach(function(b){if(b.dataset.py)return;b.dataset.py=1;var pre=b.querySelector('pre');pre.contentEditable='plaintext-only';if(pre.contentEditable!=='plaintext-only')pre.contentEditable='true';pre.spellcheck=false;
var btn=document.createElement('button');btn.className='pyrun';btn.type='button';btn.textContent='▶ Çalıştır';btn.onclick=function(){run(b,btn)};var bar=b.querySelector('.bar');bar.style.display='flex';bar.style.alignItems='center';bar.appendChild(btn)})}
new MutationObserver(arm).observe(document.documentElement,{childList:true,subtree:true});document.addEventListener('DOMContentLoaded',arm)})();</script>'''
h = h.replace('</head>', CSS + '</head>', 1); i = h.rfind('</body>'); h = h[:i] + JS + h[i:]
open(OUT, 'w', encoding='utf-8').write(h)
print('pythonusta/index.html yazıldı:', len(h), '| seviye', len(SEVIYELER), 'ders', nl, 'föy', nf, 'ödev', len(D['odev']), '| PT kalıntısı:', h.count('Packet Tracer'), h.count('ptusta'))
