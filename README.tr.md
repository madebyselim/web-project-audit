# web-project-audit

[English](README.md)

Claude'un bir web sitesini veya web uygulamasını dikkatli bir denetçi gibi incelemesini sağlayan bir Agent Skill. Yargılamadan önce bakar, kendi bulgularını çürütmeye çalışır ve test etmediği yere `NOT TESTED` yazar.

İşlevsellik, güvenlik, yetkilendirme, veritabanı kuralları, performans, SEO, erişilebilirlik, gizlilik ve yayına hazırlık konularını kapsar. Görsel tasarımı değerlendirmez.

## Ne elde edersiniz

- Önem derecesi, güven düzeyi, kanıt, konum, somut düzeltme ve düzeltmeyi doğrulama adımı içeren bulgular.
- **Test edilmeyen** alanların ve bunları test etmek için gerekenlerin listesi.
- Yayına hazırlık denetiminde bir karar: `NO-GO`, `CONDITIONAL GO`, `GO WITH RECORDED RISKS` veya `INSUFFICIENT EVIDENCE`.
- Genel listelerin atladığı kontroller: Supabase ve Firebase kuralları, Next.js Server Actions, WordPress eklentileri, yapay zekâ ile yapılmış uygulamalar, KVKK, İYS, mesafeli satış ve `İ`/`ı` harf sorunları.

Varsayılan olarak projenizde hiçbir şeyi değiştirmez. Dosyaları yalnızca düzeltme istediğinizde düzenler.

## Kurulum

**Claude Code**

```
/plugin marketplace add madebyselim/web-project-audit
/plugin install web-project-audit@web-project-audit
```

**Eklenti sistemi olmadan:** `skills/web-project-audit` klasörünü `~/.claude/skills/` içine kopyalayın.

**Claude uygulamaları:** `skills/web-project-audit` klasörünü zip yapıp becerilerinizi yönettiğiniz sayfadan yükleyin.

## Kullanım

Kendi cümlelerinizle isteyin:

- "Bu projeyi kapsamlı denetle, hiçbir dosyayı değiştirme."
- "Bu uygulama yayına hazır mı?"
- "Sadece giriş ve kayıt sistemini güvenlik açısından incele."
- "Siteyi denetle, güvenli düzeltmeleri yap ve tekrar test et."
- "Bunu Lovable ile yaptım, müşteriler görmeden bir bak."

## Yardımcı script'ler

Skill bunlar olmadan da çalışır. Python 3.9 veya üstü yeterlidir, ek paket gerekmez. Dosyalarınızı yalnızca okur ve JSON yazdırırlar. Her sonuç, Claude'un kodda doğrulaması gereken bir ipucudur.

| Script | Amaç | Ağ |
|---|---|---|
| `project_inventory.py` | Teknolojiler, kurulu sürümler, rotalar, testler, ortam değişkeni adları | hayır |
| `risk_leads.py` | Yetkilendirme ve veritabanı sorunları için ilk bakılacak yerler | hayır |
| `secret_scan.py` | Gizli anahtarların türü ve yeri, asla değeri | hayır |
| `static_html_check.py` | Statik HTML'de bağlantılar, başlık etiketleri, formlar, onay kutuları, kalıntılar | hayır |
| `live_site_check.py` | Tek bir canlı sayfa, yaklaşık yedi sıradan GET isteği | evet |
| `report_check.py` | Biten raporun tutarlılığı | hayır |

Windows'ta `python` komutu Microsoft Store'u açıyorsa Python kurulu değildir. `uv` varsa `uv run --no-project python <script>` kullanılabilir.

## Sınırlar

- Küçük projelerde Claude aynı hataların çoğunu bu skill olmadan da bulur. Kendi denemelerimizde (dört küçük proje ve bir kod parçası, her biri birer kez) fark; kanıtta, güven düzeylerinde, sınırların açıkça yazılmasında ve düzeltmeyi doğrulama adımlarındaydı. Bunun bedeli daha fazla süre ve token.
- Script'ler yalnızca yaygın kalıpları tanır. Kod okununca bulunan bazı hataları kaçırırlar.
- Sızma testi, resmi WCAG değerlendirmesi veya hukuki danışmanlık değildir.
- Sonuç, verilen erişime bağlıdır. Yalnızca URL verilirse arka uç ve veritabanı `NOT TESTED` kalır.
- Yalnızca size ait olan veya test izniniz bulunan siteleri denetleyin.
- Teknoloji ve mevzuat bilgilerinin yanında kontrol tarihi yazar. Skill, Claude'a bunları yeniden kontrol etmesini söyler.

## Lisans

[MIT](LICENSE)
