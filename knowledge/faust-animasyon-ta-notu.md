# Faust animasyon: Technical Artist notu (28.11.2026)

Bu not iki öneriyi değerlendirir: (1) Tripo API ile animasyon, (2) Mixamo'dan alınan serbest klipler. Ayrıca bir tasarım şartı içerir.

## Şart (kullanıcıdan)
Silah elindeyken nişan yönü değişince yalnızca kol değil, **tüm vücut** nişana dönmeli.
Uygulama: kök nişana döner, omurga ±25° ek twist alır, kol silahı hizalar. Hareket yönü bakıştan ayrıştığı için locomotion
yerel (MoveX, MoveY) ile 2D blend tree'ye bağlanır. Strafe ve geri yürüme klipleri yoksa fallback kullanılır. (S2 ajanı, `ANIMATION_PIPELINE.md`.)

## Mevcut durum
- Faust zaten 21 kemikli Unity Humanoid rig ve geçerli avatar (`Faust_CharacterAvatar`) taşıyor. Klipler Humanoid retarget ile doğrudan oturur.
- Nişan, ateş, hit ve ölüm procedürel. Kaba ama çalışıyor.
- PlagueDoctor **rigsiz statik mesh**. Ona hiçbir klip bağlanamaz. Önce rig gerekir.

## Karar özeti

| Hedef | Öneri | Gerekçe |
|---|---|---|
| Faust (oyuncu) | **Mixamo klipleri** + procedürel ince ayar | Rig zaten Humanoid. Klipler ücretsiz, 30 fps, in-place indirilir. Tripo'ya gerek yok. |
| PlagueDoctor ve diğer düşmanlar | **Tripo rig + retarget** (veya Mixamo auto-rig) | Mesh rigsiz. Önce rig, sonra hazır preset klipler (walk, run, idle, slash, hurt, fall). |
| Faust'a Tripo | Önerilmez | Humanoid rig ve avatar zaten var. Tripo rig'i bunu bozar, mekanik bacak ve ceket zor. |

## Mixamo
- **Artı:** Çok sayıda yüksek kaliteli klip, ücretsiz, Humanoid retarget ile Faust'a bire bir oturur.
- **Lisans:** Resmi Adobe SSS'ine göre klipler ticari projelerde, atıf gerektirmeden kullanılabilir. Yasak olan, ham klip dosyalarını ayrı bir asset paketi olarak yeniden dağıtmak ve makine öğrenmesi eğitiminde kullanmak. Bu bilgiyi Adobe topluluk gönderilerinden aldım, resmî şartlar yayın öncesi bir kez daha kontrol edilmeli.
- **Eksi:** Adobe hesabı gerekir, indirmeyi ajan yapamaz, kullanıcı elle indirmeli. Mekanik bacaklarda ve uzun ceketle kayma görülebilir.
- **İndirme ayarı:** FBX for Unity, Without Skin, 30 fps, In Place. Hedef klasör: `Assets/Art/Animations/Mixamo/`.

## Tripo
- **Artı:** Resmî API'de rig ve retarget var. Preset klipler: idle, walk, run, jump, climb, slash, shoot, hurt, fall, turn. Tek istekte en fazla 5 preset. Rigsiz düşman mesh'i için hızlı yol.
- **Eksi:** Ücretli kredi, her çağrı para harcar. Preset kümesi sınırlı ve rig sürümüne bağlı. Silah animasyonu (Faust ateş, Imbik fırlatma) yok. Klip kalitesi Mixamo'nun altında kalabilir.
- **Not:** Projede `tools/tripo_job.py` var ama yalnızca üretim (`image/text/multiview`) uçlarını kapsıyor. Rig ve animate uçları eklenmeli, ilk sürüm `--dry-run` ile yazılmalı, ücretli çağrı için kullanıcı onayı alınmalı.

## Önerilen sıra
1. Vücut dönüşü ve animator altyapısı (S2, kodla, klip gerektirmez).
2. Kullanıcı Mixamo'dan Faust klip setini indirir (`ANIMATION_PIPELINE.md` listesi).
3. PlagueDoctor için tek denemelik Tripo rig ve walk, slash, hurt, fall retarget (kredi onayıyla). Başarısızsa Mixamo auto-rig.
4. Diğer düşman türleri aynı hat.

## Kaynaklar
- Tripo animasyon: <https://developers.tripo3d.com/en/models/animation>, <https://developers.tripo3d.com/en/docs/animations-retarget>
- Mixamo SSS: <https://community.adobe.com/t5/mixamo-discussions/mixamo-faq-licensing-royalties-ownership-eula-and-tos/td-p/13234775>
