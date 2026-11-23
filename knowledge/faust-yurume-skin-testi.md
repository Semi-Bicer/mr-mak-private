# Faust rig ve skin testi (13.11.2026)

Kaynak: `~/dev/Blender/Faust-Body_Textured.blend`. Animasyon çalışma dosyası:
`~/dev/Blender/Faust-Walk.blend` (kaynak dosyalar değiştirilmedi).

## Rig
- 21 kemik, Unity Humanoid uyumlu isimler (Hips…Toes). Action, IK ve constraint yok.
- Bakış yönü -Y, karakterin sol tarafı +X. Sağ kol ve iki bacak mekanik.
- Mekanik parçalar tek kemiğe sert bağlı. İnsan kolu, gövde, gömlek ve pantolon
  yumuşak ağırlıklı (en fazla 3 etki). Ağırlıksız vertex yok.

## Bulgu ve düzeltme
- `SM_Faust_Cloth_Apron` bacak ağırlığı taşımıyordu; yürüme pozunda uyluk ve diz
  önlüğün içinden geçiyordu.
- `Faust-Walk.blend` içinde önlüğe `LeftUpperLeg`/`RightUpperLeg` ağırlığı eklendi
  (kalça hizasından başlayan rampa, merkezde 50/50, en fazla 4 etki).
- Yürüme aralığında (±30° kalça) sorun kalmadı. 90° kalça/diz gibi uç pozlarda
  önlük dokusu esniyor; yürüme için kabul edildi.
- Dönüşler kemik yerel ekseninde değil dünya ekseninde verilmeli: ileri salınım
  X ekseninde negatif, diz bükülmesi alt bacakta pozitif.

## Unity tarafı (yalnızca okundu)
- Humanoid + `StarterAssetsThirdPerson` controller; parametreler `Speed`,
  `MotionSpeed`, `Grounded`.
- Kamera sabit izometrik, pitch 55°, yaw 225°.
- Prototipteki `moveSpeed` 7,5; yürüme klibinin adım hızı Starter Assets
  blend tree'sine göre ayarlanmalı.
