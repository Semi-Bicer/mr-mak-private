# Code-Faust

Spirit Studios'un Faust temalı, izometrik bakış açılı rogue-lite oyunu. Dünyevi her türlü ilimi vakfetmiş bir bilginin şeytanla güç üzerine anlaşma yapması üzerine kurulu; steampunk gotik bir şehirde geçer (görsel referanslar: Arcane, Bloodborne).

## Oyun sözleşmesi

- **Tür:** İzometrik rogue-lite; dövüş odaklı, ölümle ilerleme başa sarılır, run'lar arasında hub (laboratuvar/malikane) geliştirmeleri kalıcıdır.
- **Çekirdek döngü:** Her oda bir teklifle biter: iblis paktı, melek lütfu ya da ret (bkz. Pakt Sistemi).
- **Yapı:** İki perde. 1. Perde'de yalnızca iblisler, 2. Perde'de Cennet Cehennem'i işgal eder ve melekler de katılır.
- **Hedef:** 16+, PC (Avrupa ve Doğu Asya öncelikli).
- **Motor:** Unity.

## Workspace kartı

**Code-Faust** projesinin sekmeleri:

| Sekme | İçerik |
|---|---|
| GDD | Oyun Tasarım Dökümanı, Aşama 1–6 |
| Pakt Sistemi | Pakt tasarımı (Türkçe çeviri) |
| Hikâye | Olay akışı |
| Karakterler | Karakter tasarımı çalışma sayfası (Faust 3B modeli ve dokusu dahil) |
| Bölümler | Seviye tasarımı: kat yapısı, kapı ve mühür kuralları, oda tipleri, hub genişlemesi |

## Kaynaklar ve kararlar

- **Asıl belgeler** Obsidian'da: My CS Vault › 40_Projeler › Code-Faust (*Faust Project GDD*, *Faust_ Pact System Design*, *Faust Hikâye Kurgusu*). Kartlar türev kopyadır; belge değişirse kart yenilenir.
- **Unity projesi:** `~/dev/game projects/Code-Faust` (bu depoya taşınmadı). Teknik doküman: o projedeki `DOCUMENTATION.md`.
- **İsim kararı (11.11.2026):** "Sytry" yazımı kullanılır (Sitri yok).
- **Tuş kararı (11.11.2026):** GDD ve Pakt Sistemi esas alınır: `E` = Ayin II (ikinci yetenek), NPC etkileşimi `F`. Unity prototipinde `E` şu an etkileşim için kullanılıyor; wand sistemi değişirken güncellenecek.
- **Dil:** İçerik Türkçe tutulur; çeviri istenmedikçe belgeler çevrilmez (Pakt Sistemi bilinçli olarak Türkçeye çevrildi).
- **Bölüm kararı (11.11.2026):** rütbe başına bir kat (1. Perde: Şövalye, Başkan, Kont, Markiz, Prens); katta 8–10 oda + patron odası.
- **Unity aktarımı (11.11.2026):** Faust 3B modeli ekip yorumlarından sonra, en son Unity'ye aktarılır.
- **Sistem değişikliği:** Mevcut prototipteki wand/boon sistemi pakt sistemiyle değiştirilecek; hub (HubMansion) genişletilecek.

## Sıradaki iş

1. Ana karakter (Faust) tasarımı: 3B model ve doku ilk sürüm tamam, ekip yorumu bekleniyor.
2. Bölüm tasarımları: yapı kartı yazıldı (Bölümler sekmesi), konsept görsel ve greybox sırada.
3. Pakt sisteminin Unity'de prototiplenmesi.

> Özel bilgi: ekip isimleri ve roller bilerek bu depoya yazılmadı.
