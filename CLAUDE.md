# PT Usta — çalışma notları (Claude Code için)

- **Ne:** "PT Usta — Packet Tracer Eğitim Kitabı". Cisco Packet Tracer ile sıfırdan ileri düzeye ağ eğitimi: 7 seviye, 52 ders, föyler, seviye sınavları, çözümlü subnetting alıştırmaları. Yazar ve hak sahibi Atakan Üçler (© 2026); `<meta name="author">` ve `copyright` etiketlerini kaldırma.
- **Yapı:** Tek dosya: `index.html` (~2,8 MB). Sırasıyla: gömülü yazı tipleri ve görseller (base64), tek `<style>`, `<script type="application/json" id="pticons">` (Packet Tracer simgeleri), `<script type="application/json" id="bookdata">` (kitabın tüm içeriği), en sonda uygulama kodu. Derleme adımı yok.
- **İçerik:** `bookdata` alanları: `levels` (7 seviye → `lessons`, `exam`), `cmd`, `ekler`, `s6labs`, `labs13`, `practice`. İçerikteki `ptico:<ad>` ifadeleri açılışta `pticons`'taki görsele çevrilir. Metin düzeltmesi bu JSON'u düzenlemek demektir.
- **Kod:** Hash tabanlı yönlendirme (`route`); görünümler `home`, `level`, `lessonView`, `practiceView`, `exam`, `notesPage`, `search`.
- **Veri:** İlerleme ve notlar `localStorage` → `ptusta-v1` (ayrıca `ptusta-theme`, `ptusta-side`, `ptusta-supa`). Bulut eşitlemenin iki yolu var: Claude sayfasında `window.claude.use('db')` / `use('user')` (`claudeCloud`), başka yerde kullanıcının kendi girdiği Supabase projesi (`supaCloud`; anahtar koda gömülü değil, `ptusta-supa`'da durur). İkisi de yoksa notlar yalnızca cihazda kalır.
- **PWA:** Manifest ve simgeler dosyaya gömülü. Service worker kapalı (`var SW=false`) ve depoda `sw.js` yok; açılacaksa önce `sw.js` eklenmeli.
- **Yayın:** Bu depo, Claude'da yayınlanmış sayfanın 4 Aralık 2026'daki kopyasıyla başladı. Depodaki değişiklik Claude sayfasına kendiliğinden yansımaz. Claude hesabıyla eşitleme yalnızca Claude sayfasında çalışır.
- **Dikkat:** Dosya büyük; tamamını okumak yerine ilgili bölümü ara. base64 bloklarına dokunma.
- **Dil:** Kullanıcıyla Türkçe konuş; arayüz ve içerik Türkçe.
