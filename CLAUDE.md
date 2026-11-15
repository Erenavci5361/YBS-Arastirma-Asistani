# CLAUDE.md

Ortak proje kuralları AGENTS.md dosyasındadır; aynen geçerlidir:

@AGENTS.md

## Claude Code'a özel
- Kullanıcı Türkçe konuşur; yanıtlar ve raporlar Türkçe.
- `raw/**` için Edit/Write izinleri `.claude/settings.json` içinde reddedilmiştir; bunu aşmaya çalışma.
- Denetim adımı için yeni, temiz bağlam kullan (ayrı oturum veya alt ajan). Denetçiye yalnız
  `work/<run>/sentez.md`, `work/<run>/kaynaklar.json` ve ilgili `raw/` metinlerini ver; sentez sohbetini verme.
- Günlük tarama veya zamanlanmış görevi kullanıcı açıkça istemeden başlatma.
- Rehber (`llm-wiki-mimari-rehberi.md`) içindeki model adları, fiyatlar, yüzdeler ve komutlar
  doğrulanmamıştır; tasarım fikri olarak kullan, kesin bilgi olarak aktarma.
