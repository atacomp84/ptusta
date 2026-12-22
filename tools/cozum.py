# -*- coding: utf-8 -*-
"""Öğretmen çözümleri (Python Usta sürüm 18–20 ile birebir aynı düzen).

Föy çözümleri ve sınav cevapları sayfada durmaz: yerinde yalnız yer tutucu kalır
  <div class="ogr" data-cz="<anahtar>" data-g="<grup>">Çözüm yükleniyor…</div><!--/ogr-->
İçerik Supabase `solutions` tablosundadır (app='pt'); öğretmen bir grubu (foy-N, sinav-N, sira-S-D) sınıfına açar.
“Sıra sende” cevapları da böyledir (grup sira-<seviye>-<ders>); “Şimdi kendin yap” çözümleri (özet “Çözüm:”) açık kalır.

  python3 tools/cozum.py kapat      açık içeriği sayfadan çıkarır, cozum.bin (şifreli paket) yazar
  python3 tools/cozum.py ac [kod]   cozum.bin'i çözüp içeriği sayfaya geri koyar (çözüm düzenlemeden ya da
                                    komut-sozlugu betiğinden önce); kod verilmezse cozum/anahtar.json okunur
  python3 tools/cozum.py kod        süper adminin Yönetim'e yapıştıracağı çözüm kodunu yazar

index.html git'e her zaman "kapalı" hâlde girer. cozum/ (anahtar ve düz JSON) git'e girmez.
cozum.bin = 12 bayt IV + AES-256-GCM şifreli JSON {app, surum, rows:[{k,g,h}]}; anahtarsız işe yaramaz.
İçerik değişmedikçe anahtar ve paket aynı kalır; değişince yeni kod üretilir, süper admin yeniden yükler.
"""
import base64, hashlib, json, os, re, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SAYFA = os.path.join(KOK, 'index.html'); BIN = os.path.join(KOK, 'cozum.bin')
KLAS = os.path.join(KOK, 'cozum'); AKD = os.path.join(KLAS, 'anahtar.json')
YT = '<div class="ogr" data-cz="%s" data-g="%s">Çözüm yükleniyor…</div><!--/ogr-->'

def oku():
    h = open(SAYFA, encoding='utf-8').read()
    m = re.search(r'(<script type="application/json" id="bookdata">)(.*?)(</script>)', h, re.S)
    return h, m, json.loads(m.group(2).replace('<\\/', '</'))

def yaz(h, m, D):
    h = h[:m.start(2)] + json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + h[m.end(2):]
    open(SAYFA, 'w', encoding='utf-8').write(h)

def alanlar(D):
    """(nesne, alan) çiftleri: çözüm taşıyabilen bütün metinler"""
    for L in D['levels']:
        yield L, 'exam'
        for d in L['lessons']:
            for a in ('html', 'ex', 'sol_html'):
                if d.get(a): yield d, a
    for e in D.get('ekler', []): yield e, 'html'

def surum():
    return int(re.search(r'ptusta-v(\d+)', open(os.path.join(KOK, 'sw.js'), encoding='utf-8').read()).group(1))

def kapat():
    h, m, D = oku(); CZ = {}; CZG = {}
    def f(mm):
        g, c = mm.group(1), mm.group(2)
        k = hashlib.sha1((g + '|' + c).encode('utf-8')).hexdigest()[:16]; CZ[k] = c; CZG[k] = g
        return YT % (k, g)
    acik = any('class="ogr" data-g=' in o[a] for o, a in alanlar(D))
    assert not (acik and any('data-cz=' in o[a] for o, a in alanlar(D))), 'sayfa yarı açık: önce "ac", sonra "kapat"'
    for o, a in alanlar(D):
        o[a] = re.sub(r'<div class="ogr" data-g="([\w-]+)">(.*?)</div><!--/ogr-->', f, o[a], flags=re.S)
    if not CZ:
        print('açık çözüm yok (sayfa zaten kapalı)'); return
    D['czk'] = sorted(CZ)
    dj = json.dumps(D, ensure_ascii=False)
    assert 'class="ogr">' not in dj and 'class="ogr" data-g=' not in dj, 'sayfada çözüm kaldı'
    rows = [{'k': k, 'g': CZG[k], 'h': v} for k, v in sorted(CZ.items())]
    ham = json.dumps({'app': 'pt', 'surum': surum(), 'rows': rows}, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    oz = hashlib.sha256(json.dumps(sorted((k, CZG[k], v) for k, v in CZ.items()), ensure_ascii=False).encode('utf-8')).hexdigest()
    os.makedirs(KLAS, exist_ok=True)
    open(os.path.join(KLAS, 'ptusta-cozumler.json'), 'wb').write(ham)
    ak = json.load(open(AKD, encoding='utf-8')) if os.path.exists(AKD) else {}
    if ak.get('oz') != oz or not os.path.exists(BIN):
        key = os.urandom(32); iv = os.urandom(12)
        open(BIN, 'wb').write(iv + AESGCM(key).encrypt(iv, ham, None))
        json.dump({'oz': oz, 'kod': base64.urlsafe_b64encode(key).decode().rstrip('=')}, open(AKD, 'w', encoding='utf-8'))
        print('YENİ ÇÖZÜM KODU üretildi (python3 tools/cozum.py kod) — süper admin Yönetim’den yeniden yüklemeli')
    yaz(h, m, D)
    print('kapatıldı: %d çözüm, %d grup' % (len(CZ), len(set(CZG.values()))))

def ac(kod=None):
    kod = kod or json.load(open(AKD, encoding='utf-8'))['kod']
    key = base64.urlsafe_b64decode(kod + '=' * (-len(kod) % 4)); b = open(BIN, 'rb').read()
    rows = {r['k']: r for r in json.loads(AESGCM(key).decrypt(b[:12], b[12:], None))['rows']}
    h, m, D = oku(); n = [0]
    def f(mm):
        r = rows[mm.group(1)]; assert r['g'] == mm.group(2); n[0] += 1
        return '<div class="ogr" data-g="%s">%s</div><!--/ogr-->' % (r['g'], r['h'])
    for o, a in alanlar(D):
        o[a] = re.sub(r'<div class="ogr" data-cz="(\w+)" data-g="([\w-]+)">Çözüm yükleniyor…</div><!--/ogr-->', f, o[a])
    D.pop('czk', None)
    yaz(h, m, D)
    print('açıldı: %d çözüm (bitince: python3 tools/cozum.py kapat)' % n[0])

if __name__ == '__main__':
    k = sys.argv[1] if len(sys.argv) > 1 else ''
    if k == 'kapat': kapat()
    elif k == 'ac': ac(sys.argv[2] if len(sys.argv) > 2 else None)
    elif k == 'kod': print(json.load(open(AKD, encoding='utf-8'))['kod'])
    else: print(__doc__)
