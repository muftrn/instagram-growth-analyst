# Instagram Growth Analyst (Türkçe)

**Instagram içeriklerini analiz eder; takipçi, erişim ve etkileşim artışı için gerekçeli öneriler verir. 11 dilde rapor üretir; terminalden ya da yapay zekâ ajanıyla (Claude Code, OpenAI Codex, Google Antigravity/agy) çalışır.**

## Ne yapar?
- **Ölçümler:** etkileşim oranı, kaydetme/paylaşma/yorum oranları, erişim/takipçi oranı, erişim başına takip, Reels izlenme oranı, en iyi gün ve saatler, format karşılaştırması (Reels / kaydırmalı / tek görsel), açıklama uzunluğu, hashtag ve anahtar kelime etkisi, harekete geçirici çağrı (CTA) kullanımı, paylaşım araları, gidişat, takipçi büyümesi ve 0–100 arası **büyüme sağlık puanı**.
- **Öneriler:** 23 kural; her öneri kendisini tetikleyen sayıyı gösterir. Eşikler `igrowth/benchmarks.json` içinde, nişinize göre değiştirilebilir.
- **Diller:** İngilizce, Türkçe, İspanyolca, Portekizce, Fransızca, Almanca, İtalyanca, Arapça (sağdan sola), Hintçe, Endonezce, Rusça. Açıklamalar bu dillerin hepsinde analiz edilir.
- **Ajan desteği:** Ortak skill ve komut kütüphanesi; ajan, sayılara dayanarak kanca, açıklama, Reels senaryosu, biyografi ve içerik takvimini **içerik üreticisinin dilinde** yazar.
- **Bağımlılık yok:** Python 3.10+ standart kütüphanesi. Verileriniz bilgisayarınızdan çıkmaz.

## En kolay yol (komut yok)
1. [Python 3.10+](https://www.python.org/downloads/) kurun (kurulumda **"Add python.exe to PATH"** kutusunu işaretleyin).
2. [ZIP'i indirin](https://github.com/muftrn/instagram-growth-analyst/archive/refs/heads/main.zip) ve klasöre çıkarın.
3. **`baslat.bat`** dosyasına çift tıklayın (Mac/Linux: `start.sh`).
4. *Örnek veriyle dene* ya da *Kendi verimi analiz et* seçin; dışa aktardığınız CSV dosyasını pencereye sürükleyin. Rapor tarayıcıda açılır.

## Hızlı başlangıç (terminal)
```powershell
git clone https://github.com/muftrn/instagram-growth-analyst.git
cd instagram-growth-analyst
python -m igrowth analyze --posts examples/sample_posts.csv --profile examples/sample_profile.json --lang tr --tz Europe/Istanbul --out reports/demo
```
`reports/demo/report.html` dosyasını açın. Kendi verinizi nasıl alacağınız: **[docs/DATA_SOURCES.md](docs/DATA_SOURCES.md)**
- **Meta Business Suite → İstatistikler → İçerik → Dışa aktar (CSV)** — en kolayı; erişim, kaydetme, paylaşım dahil.
- **Resmi API:** `IG_ACCESS_TOKEN` ayarlayıp `python -m igrowth fetch --out data` (haftalık çalıştırırsanız takipçi geçmişi birikir).
- **Bilgilerini indir (JSON):** klasörü doğrudan verin; erişim/beğeni yoktur, sadece düzen ve açıklama analizi.
- **Elle CSV:** `python -m igrowth template --out data`

Windows'ta `--tz Europe/Istanbul` hata verirse: `pip install tzdata` ya da `--tz +03:00`.

## Ajanlarla kullanım
| Ajan | Okuduğu dosyalar | Başlatma |
|---|---|---|
| **Claude Code** | `CLAUDE.md` → `AGENTS.md`, `.claude/skills/` | Klasörde `claude` → "data/ klasöründeki Instagram verimi analiz et" ya da `/instagram-growth-analyst` |
| **Codex** | `AGENTS.md`, `.agents/skills/` | Klasörde `codex` → "data/export.csv'yi analiz et, 30 günlük plan çıkar" |
| **Antigravity (agy)** | `AGENTS.md`/`GEMINI.md`, `.agent/rules`, `.agent/skills`, `.agent/workflows` | `/ig-analyze`, `/ig-audit`, `/ig-hooks`, `/ig-calendar` |

Komut kütüphanesi (`python -m igrowth prompt <ad>`): `content-audit` (teşhis + 30 günlük plan), `hooks-captions` (kanca ve açıklamalar), `content-calendar` (4 haftalık takvim), `profile-optimization` (biyografi, sabitlenenler, öne çıkanlar), `reel-scripts` (Reels senaryoları), `competitor-benchmark` (rakip karşılaştırma, yalnızca herkese açık ve elle toplanan veri).

## Etik kurallar
Yalnızca kendi verileriniz, resmi API ya da elle toplanmış herkese açık sayılar. Kazıma (scraping), takipçi satın alma, takip/bırak, etkileşim grupları yok. Kıyas değerleri garanti değil, yön gösterir.

## Lisans
MIT
