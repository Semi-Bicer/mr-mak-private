# Devir notu: Code:Faust için agent test ortamı

Bu dosya, claude.ai'daki bir sohbetten Claude Code'a geçiş için yazıldı. Önce bunu, sonra `Agent benchmark test ortamları.md` raporunu oku.

## Bağlam
- Kullanıcı: 3. sınıf yazılım öğrencisi, CachyOS (Arch tabanlı) kullanıyor, Unity ağırlıklı çalışıyor, Blender kurulu.
- Bu workspace, Blender modellemesi için kullanılan üretim workspace'i. İçinde skill'ler ve Claude Code, Codex ve Antigravity CLI için kurallar var.
- Hedef: oyun projesi **Code:Faust** için karakter, çevre ve prop modelleri ile akıcı animasyonlar üretmek, Unity'ye aktarmak.
- Daha önce `3d-bench-opus-5-5` / `3d-bench-sonnet-5-5` adlı bir test iskeleti kuruldu. İçinde `harness/run_prompt.mjs` (oneshot/iterative), `evaluate.mjs`, mesh sağlık kontrolü, Blender headless render ve 10 test promptu var. Diskte duruyorsa yeniden kullanılacak.
- İlham kaynağı: Uğur Keşkekçi'nin model karşılaştırma videoları (ugurkeskekci.com/promptlar). Goblin Siege oyununda Tripo'nun ürettiği modelleri kullanmış, yani sıfırdan modelleme yapmamış.

## Verilen karar
**Mevcut workspace korunacak (seçenek 1).** Test düzeneği workspace'in içine değil, yanına ayrı bir klasör olarak (`faust-bench/`) kurulacak. Gerekçeler:
- Agent'ı çalıştıran araç ve kurulum (skill'ler ve kurallar dahil) sonucu model kadar etkiliyor. Bu yüzden test edilmesi gereken şey, gerçekten kullanılacak bu düzenek.
- Rubrik workspace'in içinde olursa agent onu okur ve test bozulur.
- Her deneme temiz bir kopyayla başlamalı.
- Workspace git'e alınacak ve her test turu bir tag'e sabitlenecek.

**Seçenek 2'ye (sıfırdan kurmak) şu durumlarda geçilecek:** inceleme kuralların CLI'lar arasında çeliştiğini, yolların sabit yazıldığını ya da skill'lerin tek bir eski Blender sürümüne kilitlendiğini gösterirse.

## Plan
**Faz 0: İnceleme.** Envanter çıkar ve kararı kesinleştir:
- skill listesi
- CLAUDE.md / AGENTS.md / Antigravity kuralları
- MCP ayarları
- Blender sürümü
- sabit yollar
- Code:Faust'un GDD'si veya sanat yönü dokümanı (bulunamazsa kullanıcıdan kısa bir özet iste)

**Faz 1: Yapı**
```
~/dev/
├── blender-workspace/     # üretim (git, tag'li)
└── faust-bench/
    ├── tasks/             # char-*, env-*, prop-*, anim-*
    ├── judge/             # GİZLİ rubrikler ve referanslar
    ├── harness/           # run_trial.sh, render_views.py, check_mesh.py, check_anim.py
    ├── profiles/          # opus.env, sonnet.env, codex.env, antigravity.env
    └── runs/
```
`run_trial.sh` şunları yapar: workspace'in tag'li halini `cp -r` ile kopyalar (git worktree kullanmaz), görevi verir, CLI'ı headless çalıştırır, render'ları harness tarafında sabit kameralardan alır, puanlar.

**Faz 2: Code:Faust'tan türetilmiş 8–10 görev**
- 3 prop
- 2 çevre (modüler kit)
- 2 karakter (low-poly temel mesh, Rigify uyumlu rig)
- 3 animasyon (idle döngüsü, yerinde yürüme, saldırı)

Her görevin sayısal kısıtları olacak: üçgen bütçesi, metre cinsinden ölçek, pivot, Unity eksen yönü, adlandırma. Görev tanımında Blender sürümü yazılacak.

**Faz 3: Puanlama**
- Kapı: script çalışıyor ve dosya oluşmuş mu.
- Mesh kontrolleri (trimesh): su geçirmezlik, gövde sayısı (havada kalan parça), sınır kutusu, LOD oranı.
- Animasyon kontrolleri: döngü dikişi, ayak kayması, eğrilerdeki titreme, FPS ve kemik sayısı.
- Unity batchmode'da FBX içe aktarma kontrolü. Humanoid avatar doğrulaması henüz doğrulanmadı, denenmesi gerekiyor.
- Ana ölçüt kör insan oylaması. VLM hakemler destek; her model kendi çıktısına oy veremez.
- Çalıştırılabilirlik ve kalite ayrı raporlanır.

**Faz 4: Koşu matrisi**
- İlk tur: Claude Code + Opus 5.5 / Sonnet 5.5, 10 görev × 3 deneme.
- Sonra Codex ve Antigravity eklenir, "ürün karşılaştırması" olarak etiketlenir. Antigravity CLI'ın headless bayraklarını önce doğrula.
- Deney koşulları: render'a bakarak / bakmadan; üretim API'si (Tripo/Meshy MCP) açık / kapalı.
- Efor düzeyi sabitlenir ve kaydedilir. Maliyet, süre, araç çağrısı sayısı ve render'a bakma sayısı her denemede loglanır.

**Faz 5: Üretime geri besleme**
- Kazanan yöntemler skill'lere ve kurallara işlenir, workspace yeni tag alır.
- Test seti regresyon testi olarak kalır.
- Onaylanan asset'ler bir kontrol listesiyle Code:Faust Unity projesine aktarılır.

## Uyarılar
- `claude --bare`, `ANTHROPIC_API_KEY` ister. `--bare` olmadan çalışan bir oturum, deneme klasöründeki `.claude/settings.json` ve `.mcp.json` dosyalarını sormadan yükler.
- MCP for Blender varsayılan olarak 9876 portunu kimlik doğrulaması olmadan kullanır. Paralel koşularda her Blender örneğine ayrı port verilmeli.
- Agent'lar organik karakter modellemede ve kodla yazılan karakter animasyonunda zayıf. Karakterler için "üret → agent temizler, rig'ler, animasyonlar" hattı ayrıca test edilmeli.

## Şimdi yapılacak
Faz 0'ı yap ve envanteri raporla. Kullanıcıya kararı (seçenek 1 mi 2 mi) gerekçesiyle bildir. Dosya yazmaya başlamadan önce onay al.
