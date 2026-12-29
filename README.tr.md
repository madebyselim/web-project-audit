# web-project-audit

[English](README.md)

Claude, Codex, Copilot, Cursor, Gemini CLI ve diğer yapay zekâ araçlarının bir web sitesini veya web uygulamasını dikkatli bir denetçi gibi incelemesini sağlayan bir Agent Skill. Yargılamadan önce bakar, kendi bulgularını çürütmeye çalışır ve test etmediği yere `NOT TESTED` yazar.

İşlevsellik, güvenlik, yetkilendirme, veritabanı kuralları, performans, SEO, erişilebilirlik, gizlilik ve yayına hazırlık konularını kapsar. Görsel tasarımı değerlendirmez.

## Ne elde edersiniz

- Önem derecesi, güven düzeyi, kanıt, konum, somut düzeltme ve düzeltmeyi doğrulama adımı içeren bulgular.
- **Test edilmeyen** alanların ve bunları test etmek için gerekenlerin listesi.
- Yayına hazırlık denetiminde bir karar: `NO-GO`, `CONDITIONAL GO`, `GO WITH RECORDED RISKS` veya `INSUFFICIENT EVIDENCE`.
- Genel listelerin atladığı kontroller: Supabase ve Firebase kuralları, Next.js Server Actions, WordPress eklentileri, yapay zekâ ile yapılmış uygulamalar, KVKK, İYS, mesafeli satış ve `İ`/`ı` harf sorunları.

Varsayılan olarak projenizde hiçbir şeyi değiştirmez. Dosyaları yalnızca düzeltme istediğinizde düzenler.

## Hangi araçlarda çalışır

Skill, açık [Agent Skills](https://agentskills.io) biçimini kullanır; aynı klasör birçok yapay zekâ aracında çalışır. Biz **yalnızca Claude ile** denedik. Diğerleri aynı biçimi okuduğu için açılması beklenir, ama denetimin kalitesi modele ve aracın yapabildiklerine bağlıdır.

| Araç | Tek projede | Bütün projelerinizde | Adıyla çağırma |
|---|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `~/.claude/skills/` | `/web-project-audit` |
| [Codex](https://learn.chatgpt.com/docs/build-skills) (OpenAI) | `.agents/skills/` | `~/.agents/skills/` | `$web-project-audit` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) | `.agents/skills/` veya `.github/skills/` | `~/.agents/skills/` veya `~/.copilot/skills/` | kendi cümlenizle isteyin |
| [Cursor](https://cursor.com/docs/context/skills) | `.agents/skills/` veya `.cursor/skills/` | `~/.agents/skills/` veya `~/.cursor/skills/` | `/web-project-audit` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.agents/skills/` veya `.gemini/skills/` | `~/.agents/skills/` veya `~/.gemini/skills/` | kendi cümlenizle isteyin |
| [OpenCode](https://opencode.ai/docs/skills/) | `.agents/skills/` veya `.opencode/skills/` | `~/.agents/skills/` veya `~/.config/opencode/skills/` | kendi cümlenizle isteyin |
| [Junie](https://junie.jetbrains.com/docs/agent-skills.html) (JetBrains) | `.junie/skills/` | `~/.junie/skills/` | `/web-project-audit` |
| [Kiro](https://kiro.dev/docs/skills/) | `.kiro/skills/` | `~/.kiro/skills/` | kendi cümlenizle isteyin |

Klasörler 29 Aralık 2026'da her ürünün kendi belgesinden kontrol edildi. `~` kullanıcı klasörünüzdür; Windows'ta `C:\Users\adınız`. Diğer araçlar [resmî listede](https://agentskills.io/clients).

## Kurulum

**Claude Code**, eklenti olarak:

```
/plugin marketplace add madebyselim/web-project-audit
/plugin install web-project-audit@web-project-audit
```

**Claude uygulamaları:** `skills/web-project-audit` klasörünü zip yapıp becerilerinizi yönettiğiniz sayfadan yükleyin. Kod çalıştırma özelliği açık olmalıdır ([yardım sayfası](https://support.claude.com/en/articles/12512180-use-skills-in-claude)).

**Diğer araçlar, elle:**

1. Bu sayfada **Code → Download ZIP** seçin ve dosyayı açın.
2. `skills/web-project-audit` klasörünü bütün olarak tablodaki klasöre kopyalayın. `SKILL.md` örneğin şurada olmalıdır: `.agents/skills/web-project-audit/SKILL.md`.
3. Yeni bir oturum açın ve denetim isteyin.

**Diğer araçlar, [GitHub CLI](https://cli.github.com/manual/gh_skill_install) ile:** `codex` yerine `cursor`, `github-copilot`, `gemini-cli`, `opencode`, `junie`, `kiro-cli` veya desteklenen başka bir ad yazın.

```
gh skill install madebyselim/web-project-audit web-project-audit --agent codex --scope user
```

**Gemini CLI:**

```
gemini skills install https://github.com/madebyselim/web-project-audit.git --path skills/web-project-audit
```

ChatGPT'nin web ve mobil sürümü skill'leri yalnızca bir eklentinin içindeyse çalıştırır; Codex'i veya ChatGPT masaüstü uygulamasını kullanın. Skill desteği olmayan bir sohbete `SKILL.md` metnini yapıştırabilirsiniz, ama ek belgeler ve script'ler eksik kalır.

## Kullanım

1. **Proje klasörünü** kullandığınız araçta açın. Yalnızca site adresi de verebilirsiniz, ama o zaman sadece herkese açık taraf kontrol edilir.
2. **Kendi cümlenizle isteyin.** Rapor, yazdığınız dilde gelir.
3. **Önce raporu okuyun.** Sonra istediğiniz düzeltmeleri yaptırın.

| İstediğiniz | Şöyle yazın |
|---|---|
| Tam denetim | "Bu projeyi kapsamlı denetle, hiçbir dosyayı değiştirme." |
| Yayın kararı | "Bu uygulama yayına hazır mı?" |
| Tek bir alan | "Sadece giriş ve kayıt sistemini güvenlik açısından incele." |
| Düzeltme de | "Siteyi denetle, güvenli düzeltmeleri yap ve tekrar test et." |
| Yapay zekâ ile yapılmış uygulama | "Bunu Lovable ile yaptım, müşteriler görmeden bir bak." |
| Yeniden kontrol | "Geçen rapordakileri düzelttim, tekrar bak." |

Araç skill'i kendiliğinden seçmezse adını yazın: "web-project-audit skill'ini kullan."

Bir bulgu şöyle görünür (kısaltılmış, uydurma örnek):

> **[F-001] Giriş yapan herkes başkalarının siparişini okuyabiliyor**  
> **Önem:** High · **Güven:** High · **Durum:** Confirmed  
> **Konum:** `app/api/orders/[id]/route.ts:14`  
> **Kanıt:** sorgu yalnızca `id` ile filtreliyor; rotada, middleware'de veya veritabanında sahiplik kontrolü yok.  
> **Etki:** bütün müşterilerin adı, adresi ve siparişi görülebilir.  
> **Düzeltme:** sorguya giriş yapan kullanıcının kimliğini ekleyin.  
> **Doğrulama:** aynı istek ikinci bir kullanıcıyla `404` dönmeli.

Aracın yapabildikleri, kontrol edilebilecekleri belirler:

| Araçta olan | Sonuç |
|---|---|
| Yalnızca dosya okuma | Kod incelenir. Çalışma anı kontrolleri `NOT TESTED` kalır. |
| Dosya ve komut çalıştırma | Yardımcı script'ler, testler ve derleme de çalışabilir. |
| Bunlara ek olarak tarayıcı | Sayfalar, formlar ve mobil görünüm test edilebilir. |

## Yardımcı script'ler

Skill bunlar olmadan da çalışır. Python 3.9 veya üstü yeterlidir, ek paket gerekmez. Dosyalarınızı yalnızca okur ve JSON yazdırırlar. Her sonuç, aracın kodda doğrulaması gereken bir ipucudur.

Skill projenizin içine kuruluysa script'ler kurulu skill'leri denetime katmaz. Yalnızca `secret_scan.py` onları da okur, çünkü gerçek bir anahtar her yerde olabilir.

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

- Yalnızca Claude ile denendi. Başka araçlardaki deneyiminizi Issues bölümünden bildirebilirsiniz.
- Küçük projelerde Claude aynı hataların çoğunu bu skill olmadan da bulur. Kendi denemelerimizde (dört küçük proje ve bir kod parçası, her biri birer kez) fark; kanıtta, güven düzeylerinde, sınırların açıkça yazılmasında ve düzeltmeyi doğrulama adımlarındaydı. Bunun bedeli daha fazla süre ve token.
- Script'ler yalnızca yaygın kalıpları tanır. Kod okununca bulunan bazı hataları kaçırırlar.
- Sızma testi, resmi WCAG değerlendirmesi veya hukuki danışmanlık değildir.
- Sonuç, verilen erişime bağlıdır. Yalnızca URL verilirse arka uç ve veritabanı `NOT TESTED` kalır.
- Yalnızca size ait olan veya test izniniz bulunan siteleri denetleyin.
- Teknoloji ve mevzuat bilgilerinin yanında kontrol tarihi yazar. Skill, araca bunları yeniden kontrol etmesini söyler.

## Lisans

[MIT](LICENSE)
