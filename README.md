# PixelBen — köşedeki piksel sen

![önizleme](onizleme.png)

## Hediye olarak kurmak

1. `dist` klasöründeki **PixelBen.exe** dosyasını (istersen yanındaki `config.json` ile birlikte) sevgilinin bilgisayarında kalıcı bir klasöre koy, örneğin `Belgeler\PixelBen`.
2. Çift tıkla. Karakter ekranın sağ altında, görev çubuğunun üstünde belirir.
3. İlk açılışta masaüstüne simgeli bir **PixelBen** kısayolu koyar ve kendini Windows açılışına ekler; böylece bilgisayar her açıldığında karakter de gelir. Exe sonradan başka klasöre taşınsa bile bir kez açıldığında başlangıç kaydı yeni yere güncellenir. Kapatmak istersen: **Görev Yöneticisi → Başlangıç uygulamaları → PixelBen → Devre dışı bırak**.
4. Kısayola (ya da exe'ye) tekrar çift tıklamak ikinci bir karakter açmaz: karakter spordaysa hemen geri döner, ekrandaysa öne gelip bir söz söyler.

> Windows SmartScreen "tanınmayan uygulama" uyarısı verirse **Ek bilgi → Yine de çalıştır** seçilmeli.

Kendi bilgisayarında denerken `PixelBen.exe --deneme` ile aç. Bu şekilde açılınca Windows açılışına eklenmez ve masaüstüne kısayol koymaz.

## Etkileşim

| Hareket | Ne olur |
|---|---|
| Sol tık | Sözlerden birini söyler ve o söze özel poz verir (aşağıda) |
| Çift tık | Sarılır, "VİİİİİİK" der, kalpler uçar |
| Sol tıkla sürükle | Taşınır. Fırlatılırsa tavana, sağa, sola ve yere çarpıp seker, ekrandan çıkmaz |
| Sağ tık | Karakterin etrafında renkli daireler dönerek açılır (menü) |

**Sözler ve pozları:**
- Seni seviyorum!: elleriyle göğsünde kırmızı bir kalp tutar, etrafında kalpler uçar
- MUNNUK: elleri yanaklarında, sağa sola sallanır
- YİYCM: kolları havada, dişlerini gösterip "hamm" diye ısırır
- Sen çok güzelsin: göz kırpar, başparmağını kaldırır, parıltılar çıkar
- Arı Prensesim: reverans yapar, etrafında arılar uçar
- Aşk Kelebeğim: kollarını kanat gibi çırpar, etrafında kelebekler uçar

**Menü (iç halka):**
- Dizi: koltuk ve patlamış mısırla izler
- Uyu
- Sarıl
- Dans: "pırtık pırtık pırtık caaan" yazısı balonda kayar
- Kaslar: tişörtünü yırtıp kaslarını gösterir
- Döv: bu mod açıkken karakterin sağına tıklarsan sağdan, soluna tıklarsan soldan yumruk yer
- Öpücük: öpücük atar, bir kalp ağzından fare imlecine uçup minik kalplere dağılır

**Menü (dış halka):**
- Kıyafet: menünün yerine kıyafet halkası açılır. Seçenekler: Günlük (pembe kalpli tişört), Siyah (sade siyah tişört ve pantolon), Takım (takım elbise ve kravat), Pijama (uyku şapkasıyla), Forma (Beşiktaş forması, elinde siyah-beyaz bayrak), Kışlık (kazak, atkı, bere). "Geri" ana menüye döner. Uyurken kendiliğinden pijama giyer.
- Ayarlar: menünün yerine ayarlar halkası açılır. Bir ayarı değiştirince menü kapanmaz, yeni durumu gösterir. "Geri" ana menüye döner.
  - Peşimden (aç/kapa): fare imlecinin altına doğru yürür, uzaksa koşar
  - Gezin (aç/kapa): kendi kendine biraz dolaşır
  - Boyut: Küçük → Orta → Büyük
  - Ses (aç/kapa): kısa, kısık 8-bit sesler. Konuşma bip'leri, arı vızıltısı, VİİİİİİK, yumruk, tişört yırtılması, kapı gıcırtısı, dans melodisi gibi.
- Spora git: arkasında bir kapı açılır, "10 dk sonra gelicem" der ve kapıdan girip kaybolur. 10 dakika sonra aynı kapıdan geri çıkar. Kısayola çift tıklanırsa hemen döner.

Menüde "Kapat" yok; karakter hep ekranda kalır. Tamamen kapatmak gerekirse: **Görev Yöneticisi → PixelBen → Görevi sonlandır**.

**Dans**'a basınca rastgele iki seçenekten biri gelir: "pırtık pırtık pırtık caaan" ya da etrafında arılar uçuşurken "Arı vız vız vız". "Arı Prensesim" dediğinde de arılar çıkar.

Açık olan ayarlar beyaz halkayla gösterilir. Menü boş bir yere tıklayınca, Esc'ye basınca, sağ tıklayınca ya da karakter tutulup taşınınca kapanır. Kıyafet, boyut, gezinme, takip ve ses ayarları hatırlanır.

## Kişiselleştirme (`config.json`)

- `mesajlar`: tıklayınca ve ~20 dakikada bir rastgele söylediği sözler.
- `dans_yazilari`: dans ederken kayan yazı; her dansta bunlardan biri rastgele seçilir.
- `soz_pozlari`: her sözün pozu. Seçenekler: `kalp`, `yanak`, `yiyecem`, `goz_kirp`, `reverans`, `kanat`. Listede olmayan söz için el sallar.
- `arili_sozler`: bu sözler söylenince (dans yazısı dahil) etrafta arılar uçar.
- `kelebekli_sozler`: bu sözler söylenince etrafta kelebekler uçar.
- `sarilma_sozu`: sarılınca söylediği söz.
- `spor_sozu`: spora giderken söylediği söz.
- `gorunus.sac_stili`: `"kisa"` veya `"uzun"`. Ayrıca `sakal` (dolgun sakal), `kirli_sakal` (hafif kirli sakal), `gozluk`, `gomlekte_kalp` (true/false).
- `renkler`: saç, ten, göz, gömlek, pantolon, ayakkabı, koltuk (`#rrggbb`).
- `otomatik_mesaj_dakika`: kendiliğinden konuşma aralığı (0 = kapalı).

`config.json` exe'nin yanında durduğu sürece exe'yi yeniden derlemek gerekmez. Değiştirip PixelBen'i kapatıp açman yeterli. Görünüşü denerken `python onizleme.py` komutu tüm pozları `onizleme.png` dosyasına çizer.

## Yeniden derleme

`pip install pyinstaller pillow` komutunu çalıştırdıktan sonra `derle.bat` dosyasına çift tıkla. Exe `dist\PixelBen.exe` olarak oluşur.

## Dosyalar

- `main.py`: pencere, fare, fizik, modlar
- `radial.py`: renkli yuvarlak menü (ve kıyafet alt menüsü)
- `sprites.py`: karakterin piksel çizimi, kıyafetler ve şapkalar (kaslı hâli dahil)
- `scenes.py`: koltuk, mısır, eldiven, bayrak, kapı, kalp/zzz/nota/arı/kelebek efektleri ve pozların sırası
- `bubble.py`: konuşma balonu ve kayan yazı
- `effects.py`: imlece uçan öpücük kalbi
- `sounds.py`: koddan üretilen 8-bit ses efektleri
- `winutil.py`: DPI, çoklu monitör, en üstte kalma, açılışta başlatma, masaüstü kısayolu, ikinci açılış sinyali
