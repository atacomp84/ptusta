# -*- coding: utf-8 -*-
"""Python Usta sitesini gerçek tarayıcıda sınar: bütün sayfalar (hata, yatay taşma) ve bütün kod kutuları (sayfadaki çıktı = derlemedeki çıktı).
Kullanım: depo kökünde `python3 -m http.server 8765` çalışırken  python3 test_site.py"""
import asyncio, json, re, sys
from playwright.async_api import async_playwright
BASE = 'http://localhost:8765/pythonusta/index.html'
async def main():
    h = open(__file__.replace('tools/test_site.py', 'index.html'), encoding='utf-8').read()
    D = json.loads(re.search(r'id="bookdata">(.*?)</script>', h, re.S).group(1).replace('<\\/', '</'))
    routes = ['ana-sayfa', 'foyler', 'sinavlar', 'notlar', 'hakkinda']
    for L in D['levels']:
        routes += ['seviye-%d' % L['n'], 'sinav-%d' % L['n']]
        for x in L['lessons']:
            s = x['num'].replace('.', '-'); routes += ['ders-' + s] + (['ornek-' + s] if x.get('ex') else []) + (['foy-%d' % x['foy'], 'cozum-%d' % x['foy']] if x.get('foy') else [])
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []; over = []; boxes = same = diff = 0; bad = []
        for width in (1100, 390):
            pg = await b.new_page(viewport={'width': width, 'height': 900})
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept('7')))
            for r in routes:
                await pg.goto(BASE + '#' + r); await pg.wait_for_timeout(120)
                if not await pg.evaluate("document.querySelector('#view,main,.view')?.innerText.length>40"): errs.append('boş sayfa: ' + r)
                if await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+2"): over.append((width, r))
                if width != 1100 or not re.match(r'ders-|ornek-|cozum-', r): continue
                await pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
                n = await pg.locator('.cli.py').count()
                for i in range(n):
                    btn = pg.locator('.cli.py .pyrun').nth(i)
                    if not await btn.is_visible(): continue
                    code = await pg.evaluate("(i)=>document.querySelectorAll('.cli.py pre')[i].innerText", i)
                    await btn.click()
                    await pg.wait_for_function("(i)=>{var o=document.querySelectorAll('.cli.py')[i].nextElementSibling;return o&&o.classList.contains('pyo')&&!/hazırlanıyor/.test(o.textContent)}", arg=i, timeout=120000)
                    got, exp = await pg.evaluate("(i)=>{var b=document.querySelectorAll('.cli.py')[i],o=b.nextElementSibling,x=o.nextElementSibling;return [o.querySelector('pre').textContent.trim(), x&&x.classList.contains('pyx')?x.querySelector('pre').textContent.trim():null]}", i)
                    boxes += 1
                    if exp is None or 'input(' in code: continue
                    if got.split('\n')[-1].strip() == exp.split('\n')[-1].strip(): same += 1
                    else: diff += 1; bad.append((r, code[:50], got[-70:], exp[-70:]))
            await pg.close()
        print('sayfa', len(routes), '| hata', errs[:5], '| taşma', over[:8], '| kod kutusu', boxes, 'aynı', same, 'farklı', diff)
        for x in bad[:8]: print('  FARK', x)
        await b.close()
asyncio.run(main())
