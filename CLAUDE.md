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

## Ekip Çalışma Düzeni (Codex + Claude Code + Antigravity)
- **Roller:**
  - **Codex (`codex-cli` skill'i — `gpt-6.2-astra` / `gpt-6.2-sol`):** Günlük planlama, gerekçe ("niçin") açıklama, uygulanacak prompt üretimi ve iş bitiminde bağımsız kontrol (`-s read-only`).
  - **Claude Code (sen):** Ana kontrol ekranı; yalnızca backend, ajan akışı, CLI, test ve araştırma/rapor işlerini güvenli şekilde uygular.
  - **Antigravity (ayrı pencere):** Yalnızca panel, arayüz (UI) ve görsel tasarım geliştirmesinden sorumludur.
- **Günlük başlangıç ve yönlendirme:** Kullanıcı "GPT bugün neler yapacağız", "plan ver" veya "prompt ver" dediğinde `codex-cli` skill'ini kullanarak Codex'ten (`gpt-6.2-astra`, hızlı sorgularda `gpt-6.2-sol` `fast`) günün planını, her adımın nedenini ve uygulanacak promptu al; kullanıcıya sun ve onayla ilerle.
- **Uygulama sonrası kontrol döngüsü:** Codex'ten gelen bir promptu/adımı bitirdiğinde ilgili testleri çalıştır, özeti `codex-cli` (`-s read-only`) ile Codex'e gönderip doğrulama ve sıradaki adımı iste; sonucu kullanıcıya aktar.
- **Tasarım / panel sınırı ve Antigravity hatırlatması:** Panel veya UI tasarımı gerektiren bir iş geldiğinde panel dosyalarını kendin değiştirme. Kullanıcıya **"Bu tasarım/panel işi Antigravity'ye yönlendirilmeli"** diye açıkça hatırlat ve Antigravity penceresine yapıştırabileceği kısa, net bir görev promptu hazırla.
- **Güvenlik ve git:** Commit atarken yalnız kendi değiştirdiğin backend/ajan/rapor dosyalarını ekle; Antigravity'nin üzerinde çalıştığı panel dosyalarını yanlışlıkla commit'e katma.
