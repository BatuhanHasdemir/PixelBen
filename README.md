# PixelBen — köşedeki piksel sen (ve piksel o)

![önizleme](onizleme.png)
![onun önizlemesi](sevgili/onizleme.png)

İki karakter var:

| Exe | Karakter | Nereye kurulur |
|---|---|---|
| `dist\PixelBen.exe` | sen (`config.json`) | onun bilgisayarına |
| `dist\sevgili\PixelSevgilim.exe` | o (`sevgili\config.json`) | senin bilgisayarına |

İkisi aynı anda açıkken (farklı evlerde, farklı wifi'lerde olsa bile) **iki karakter de iki ekrana gelir**. Öbür karakter ekrana yerden çıkan kapıdan girer; burada olan da ona el sallar. Hangi karaktere hangi ekranda ne yaparsan (tıkla, sarıl, fırlat, kıyafetini değiştir, spora yolla...) öbür ekranda da aynısı olur. Biri kapatınca ya da interneti kopunca onun karakteri kapıdan çıkıp gider (düzgün kapatılmadıysa en geç ~1 dakika içinde).

## Hediye olarak kurmak

1. `dist` klasöründeki **PixelBen.exe** dosyasını (istersen yanındaki `config.json` ile birlikte) sevgilinin bilgisayarında kalıcı bir klasöre koy, örneğin `Belgeler\PixelBen`. `dist\sevgili` klasöründeki **PixelSevgilim.exe**'yi de aynı şekilde kendi bilgisayarına koy. İkisi ayrı klasörlerde dursun.
2. Çift tıkla. Karakter ekranın sağ altında, görev çubuğunun üstünde belirir.
3. İlk açılışta masaüstüne simgeli bir **PixelBen** kısayolu koyar ve kendini Windows açılışına ekler; böylece bilgisayar her açıldığında karakter de gelir. Exe sonradan başka klasöre taşınsa bile bir kez açıldığında başlangıç kaydı yeni yere güncellenir. Kapatmak istersen: **Görev Yöneticisi → Başlangıç uygulamaları → PixelBen → Devre dışı bırak**.
4. Kısayola (ya da exe'ye) tekrar çift tıklamak ikinci bir karakter açmaz: karakter spordaysa hemen geri döner, ekrandaysa öne gelip bir söz söyler.

> Windows SmartScreen "tanınmayan uygulama" uyarısı verirse **Ek bilgi → Yine de çalıştır** seçilmeli.

Kendi bilgisayarında denerken `PixelBen.exe --deneme` ile aç. Bu şekilde açılınca Windows açılışına eklenmez ve masaüstüne kısayol koymaz.

## İnternet üzerinden bağlantı

- Hesap, port açma ya da aynı ağda olma gerekmez. İki program da herkese açık, ücretsiz iki MQTT sunucusuna (`broker.hivemq.com`, `broker.emqx.io`) aynı anda bağlanır; biri çökerse diğeri taşır. Bir sunucu, programın kendi gönderdiği mesaj ondan geri geldiğinde çalışıyor sayılır. Bağlantıyı kabul edip mesaj iletmeyen sunucu 10 sn içinde fark edilir ve ona yeniden bağlanılır. Ayarlar'daki "Bağlı" yazısı da ancak bir sunucu mesajları gerçekten iletirken görünür, yoksa "Bağlanıyor" yazar. Sunucu bazen odada saklı duran mesajları yeni bağlanan programa iletmez. Bu yüzden odadaki programlar yeni geleni görünce kendilerini ona hemen bir kez daha duyurur; ayrıca her 2 dakikada bir tazelerler.
- Açılışta karakter, odada kimlerin olduğu öğrenildikten sonra ekrana yerden çıkan kapıdan girer; bu genelde 1 sn'den kısa sürer. İnternet yoksa 2 sn sonra, sunucular çok yavaşsa en geç 8 sn sonra gelir. Böylece aynı bilgisayardaki öbür program o karakteri zaten çiziyorsa ikinci bir kopya bir an için bile ekrana gelmez. Kapıdan çıkınca ilk sözünü söyler.
- İki config'teki `baglanti.oda` kodu **aynı** olmalı; karakterler bu kodla birbirini bulur. Mesajlar bu koddan türetilen anahtarla şifrelenir ve imzalanır: sunucu ya da başkası içeriği okuyamaz, sahte hareket gönderemez. Kodu kimseyle paylaşma; değiştirirsen iki config'te de değiştirip iki exe'yi yeniden derle.
- Okul, iş yeri gibi bazı ağlar 1883/8883 portlarını engelleyebilir; o durumda o ağdayken bağlanamaz, karakter yalnız kendi başına çalışmaya devam eder.
- **Ayarlar → Bağlantı** ile bağlantı kapatılıp açılabilir.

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
- Kaslar: tişörtünü yırtıp kaslarını gösterir. Onun karakterinde bunun yerine **Twerk** var: göz kırpıp arkasını döner, dizlerini kırıp bas ritmiyle kalçasını sallar (önce yukarı aşağı, sonra sağa sola, sonra eller havada), en sonda dönüp göz kırpar
- Döv: bu mod açıkken karaktere her tıklayışında yumruk yer. Onun karakteri de ekrandaysa yumruğu o atar: Pixel Ben'in yanına gelir, gard alıp yüzüne yumruğu indirir, Pixel Ben sersemler (art arda tıklanabilir, iki ekranda da görünür). O ekranda değilse ya da o an meşgulse (sporda, yumurta olmuş, biri onu tutuyor...) tıkladığın yandan eldivenli yumruk gelir: sağına tıklarsan sağdan, soluna tıklarsan soldan. Onun karakterinde bunun yerine **Çiçek** var: her basışta bir lale atılır (menü açık kalır, art arda basılabilir). Pixel Ben de açıksa çiçeği o atar, yoksa çiçek yukarıdan süzülüp gelir; karakter çiçeği alıp koklar. İki ekranda da görünür.
- Öpücük: öpücük atar, bir kalp ağzından fare imlecine uçup minik kalplere dağılır

**Öbür karakter:** ekrana geldiğinde ona da aynı tıklamalar ve menü çalışır; yaptığın her şey onun bilgisayarında da olur. Onun menüsündeki Ayarlar da bu programın kendi ayarlarını açar.

**Menü (dış halka):**
- İkimiz (iki karakter de ekrandayken): sağ tıkladığın karakter öbürüne gelir ve birlikte bir şey yaparlar. İki ekranda da görünür.
  - Sarılın: yanına koşar, kalpler içinde sarılırlar
  - Öpücük at: öpücük uçar, öbürü utanıp ellerini yanaklarına koyar
  - Çak: yan yana gelip elleri havada çarpışır
  - Dans edin: birlikte dans ederler
  - Hamburger: "Hamburger geldiii!" der, gökten ikisinin eline birer hamburger iner; karşılıklı ısıra ısıra yerler, bitince etraflarında kalpler uçar
  - Tır yap: sağ tıkladığın karakter öbürünün yanına gelir, sinsice gülüp ıkınır ve "Pırrrt!" diye osurur; yeşil gaz bulutu öbürüne süzülür, öbürü "IIYYY!" deyip yüzünü buruşturur, sersemler ve bayılır, bir süre sonra kalkar
  - Coşkun: sağ tıkladığın karakter dili dışarıda sallanır, salyası akar, elleri havada parmakları kıpır kıpır, kaşlarını oynatıp sapık sapık sırıtır ("Hehehe... gel buraya!"). Öbürü irkilip "İMDAAAT!" diye bağırır ve ekranın kendine yakın alt köşesine koşar. Kovalayan o köşenin tarafındaysa öbür köşeye kaçar. Köşeye sıkışınca elleri yüzünde tir tir titrer; Coşkun yetişince yakalar ve ikisinin üstüne bip sesiyle mozaikli, siyah "SANSÜR" bandı gelir (altında boğuşmaları mozaikte kıpırdar). Sansür ~3,5 sn sürer, bu sırada ikisine de tıklanamaz; kalkınca kaçan sersemlemiş, Coşkun dudaklarını yalayıp başparmağını kaldırır. Kovalama sırasında kaçan tutulursa Coşkun vazgeçer.
- Kıyafet: menünün yerine kıyafet halkası açılır. Seçenekler: Günlük (pembe kalpli tişört), Siyah (sade siyah tişört ve pantolon), Takım (takım elbise ve kravat), Pijama (uyku şapkasıyla), Forma (Beşiktaş forması, elinde siyah-beyaz bayrak), Kışlık (kazak, atkı, bere), Noel (Noel Baba şapkası, beyaz kürklü kırmızı kıyafet). "Geri" ana menüye döner. Uyurken kendiliğinden pijama giyer.
  - **Noel sahnesi:** iki karakter de ekrandayken ikisi aynı anda Noel kıyafetini giydiği an (biri giymişken öbürü de giyince), son giyen öbürünün yanına gelir. Aralarında yerden ampulleri yanıp sönen bir yılbaşı ağacı çıkar. Jingle Bells çalarken kar taneleri içinde zıplayıp "Mutlu yıllar!" derler, sonra ağaç yere batıp kaybolur. İki ekranda da görünür. Sahne yaklaşık 7 saniye sürer ve bölünemez: bitene kadar tıklama, sürükleme ve menü çalışmaz. O sırada karşıdan gelen hareketler bekletilir, sahne bitince sırayla yapılır. Programlar açılırken ikisi zaten Noel kıyafetindeyse sahne çıkmaz; birinin kıyafeti değişip yeniden Noel olunca çıkar.
- Ayarlar: menünün yerine ayarlar halkası açılır. Bir ayarı değiştirince menü kapanmaz, yeni durumu gösterir. "Geri" ana menüye döner.
  - Peşimden (aç/kapa): fare imlecinin altına doğru yürür, uzaksa koşar
  - Gezin (aç/kapa): kendi kendine biraz dolaşır
  - Boyut: Küçük → Orta → Büyük
  - Ses (aç/kapa): kısa, kısık 8-bit sesler. Konuşma bip'leri, arı vızıltısı, VİİİİİİK, yumruk, tişört yırtılması, kapı gıcırtısı, dans melodisi gibi.
  - Kapat: menüsünü açtığın karakterin programını kapatır; karakter "Seni seviyorum!" deyip gider. Masaüstündeki kısayolla tekrar açılır. İki program aynı bilgisayarda açıksa onun karakterinde Kapat'a basınca PixelSevgilim kapanır (o vedalaşıp kapıdan çıkar), Pixel Ben kalır; Pixel Ben'de basınca Pixel Ben kapanır, o olduğu yerde kalır. Başka bilgisayardaki karakter buradan kapatılamaz, onun menüsünde Kapat çıkmaz.
- Spora git: arkasında bir kapı açılır, "10 dk sonra gelicem" der ve kapıdan girip kaybolur. 10 dakika sonra aynı kapıdan geri çıkar. Kısayola çift tıklanırsa hemen döner.
  Onun karakterinde bunun yerine **Yumurta** var: kollarını kaldırıp "Ben yumurtayım!" der, yumurtaya dönüşüp sallanır ve ekranın altından düşüp kaybolur. 10 dakika sonra ekranın tepesinden yumurta olarak düşer, yerde sekip sallanır, kabuğu çatlatıp içinden çıkar. Kısayola çift tıklanırsa hemen döner. İki ekranda da görünür.

**Dans**'a basınca rastgele iki seçenekten biri gelir: "pırtık pırtık pırtık caaan" ya da etrafında arılar uçuşurken "Arı vız vız vız". "Arı Prensesim" dediğinde de arılar çıkar.

Açık olan ayarlar beyaz halkayla gösterilir. Menü boş bir yere tıklayınca, Esc'ye basınca, sağ tıklayınca ya da karakter tutulup taşınınca kapanır. Kıyafet, boyut, gezinme, takip ve ses ayarları hatırlanır.

## Kişiselleştirme (`config.json`)

- `mesajlar`: tıklayınca ve ~20 dakikada bir rastgele söylediği sözler.
- `dans_yazilari`: dans ederken kayan yazı; her dansta bunlardan biri rastgele seçilir. Uzun bir şarkı yazılırsa dans, yazı balondan baştan sona geçene kadar sürer (müzik de o süre boyunca döner).
- `soz_pozlari`: her sözün pozu. Seçenekler: `kalp`, `yanak`, `yiyecem`, `goz_kirp`, `reverans`, `kanat`. Listede olmayan söz için el sallar.
- `arili_sozler`: bu sözler söylenince (dans yazısı dahil) etrafta arılar uçar.
- `kelebekli_sozler`: bu sözler söylenince etrafta kelebekler uçar.
- `sarilma_sozu`: sarılınca söylediği söz.
- `spor_sozu`: spora giderken söylediği söz.
- `uygulama_adi`: programın adı (kısayol, açılış kaydı, ayar klasörü). Sende `PixelBen`, onda `PixelSevgilim`. Exe'nin yanındaki config.json başka bir uygulamaya aitse dikkate alınmaz.
- `baglanti.oda`: iki karakterin buluştuğu gizli oda kodu (iki config'te aynı).
- `gorunus.sac_stili`: `"kisa"`, `"uzun"`, `"at_kuyrugu"` veya `"topuz"`. Ayrıca `sakal` (dolgun sakal), `kirli_sakal` (hafif kirli sakal), `gozluk`, `gomlekte_kalp`, `fiyonk` (saçta fiyonk), `kakul` (false: kakülsüz, ortadan ayrık saç), `kirpik`, `crop` (Günlük ve Siyah'ta kısa, beli açık üst), `kas_yirtma` (Kaslar'da tişörtü yırtsın mı) (true/false). `alt`: `"pantolon"`, `"etek"` veya `"sort"`.
- `renkler`: saç, ten, göz, gömlek, pantolon (etekliyse etek, şortluysa şort rengi), ayakkabı, koltuk; isteğe bağlı `dudak`, `bacak` (etek/şort altında bacak/çorap rengi), `fiyonk` (`#rrggbb`).
- `kiyafetler`: menüde çıkacak kıyafetler. Seçenekler: `gunluk`, `siyah`, `takim`, `pijama`, `forma`, `kislik`, `elbise`, `salopet` (tişört üstüne kot salopet şort), `noel`. Pijama, forma ve kışlık hep pantolonlu, elbise hep etekli, salopet hep şortludur. Menüde olmasa da uyurken pijama giyer.
- `kiyafet_ozel`: bir kıyafeti yalnız bu karakter için değiştirir. Ör. `"elbise": {"renk": {"gomlek": "#25335e", "pantolon": "#25335e"}, "puantiye": false}` düz lacivert elbise yapar; `"siyah": {"crop": false, "alt": "etek"}` siyahı uzun üst + etek yapar. Kullanılabilenler: `renk` (renkler gibi), `crop`, `puantiye` (elbisedeki beyaz puantiyeler), `alt` (`"pantolon"`, `"etek"`, `"sort"`).
- `spora_git`: `"spor"` (varsayılan), `"yumurta"` (menüde "Spora git" yerine "Yumurta" olur) ya da `"bayil"` ("Bayıl" olur: yere yığılıp 10 dakika uyur).
- `yumurta_sozu`: yumurta olurken söylediği söz (varsayılan "Ben yumurtayım!"). `yemek_sozu`: hamburgerler gelirken söylenen söz (varsayılan "Hamburger geldiii!"). `noel_sozu`: Noel sahnesinde zıplarken söylediği söz (varsayılan "Mutlu yıllar!").
- `dov`: `"yumruk"` (varsayılan) ya da `"cicek"` (menüde "Döv" yerine "Çiçek" olur).
- `kaslar`: menüdeki "Kaslar" ne yapsın: `"kas"` (kas gösterir, varsayılan) ya da `"twerk"` (menüde "Twerk" olur, twerk atar). Karşı ekrana da gönderilir.
- `otomatik_mesaj_dakika`: kendiliğinden konuşma aralığı (0 = kapalı).

Onun karakteri `sevgili\config.json` dosyasında; aynı ayarlar geçerli (açık kahve kakülsüz uzun saç; kıyafetleri sarı crop + kot şort, düz lacivert elbise, pembe tişört + kot salopet, siyah üst + etek, Beşiktaş forması, lacivert kışlık, kürklü kırmızı Noel elbisesi; dansta çekirge şarkısı; menüsünde Twerk, Çiçek ve Yumurta; sözleri Ballıko, MUNNUK...). Karşı ekranda da onun config'indeki görünüş ve sözler kullanılır (bağlanınca karşıya gönderilir).

`config.json` exe'nin yanında durduğu sürece exe'yi yeniden derlemek gerekmez. Değiştirip programı kapatıp açman yeterli. Görünüşü denerken `python onizleme.py` komutu tüm pozları `onizleme.png` dosyasına çizer; `python onizleme.py sevgili\config.json` onunkini `sevgili\onizleme.png`'ye çizer. İkisini aynı bilgisayarda birlikte açmak için: `python main.py --deneme` ve `python main.py --deneme --config sevgili\config.json`. İki program aynı bilgisayarda açıksa ekranda yine bir sen, bir o olur: o an ekranda olan (önce açılan) program iki karakteri birden çizer, sonradan açılanın karakteri yanına kapıdan gelir; sonradan açılan program görünmeden arka planda çalışır ve yaptıklarını ona iletir. Zaten ekranda olan karakter kaybolup kapıdan yeniden girmez. İkisi aynı anda açılıp önce ikisi de kendini gösterdiyse sonradan açılan çekilir, karakteri öbür programda olduğu yerde sürer (yeni kapı açılmaz; o an kapıdan giriyorduysa girişi kaldığı yerden devam eder). "İkimiz" menüsü de bu durumda çalışır. Sesler, iki karakteri çizen programın Ses ayarına göre çalar. Çizen program Kapat ile kapanırsa ya da Bağlantı'sı kapatılırsa öbürü kendi karakterini olduğu yerde hemen çizmeye başlar; Görev Yöneticisi'nden kapatılırsa ya da beklenmedik şekilde kaybolursa karakteri birkaç saniye içinde kapıdan geri gelir. Bir karakterin programı hem sevgilinin bilgisayarında hem de (iki karakter birden açık olan) senin bilgisayarında açıksa, örneğin denemek için PixelBen'i kendi bilgisayarında da açtıysan, seninki gizlenir: ekranında onun bilgisayarındaki gerçek karakter görünür, yaptıkların ona gider; o kapatınca seninki yanına gelir. Ayarlar'daki bağlantı düğmesi bağlıyken "Bağlı", sunucuya ulaşamıyorken "Bağlanıyor" yazar.

## Yeniden derleme

`pip install pyinstaller pillow` komutunu çalıştırdıktan sonra `derle.bat` dosyasına çift tıkla. İki exe oluşur: `dist\PixelBen.exe` ve `dist\sevgili\PixelSevgilim.exe`. Bağlantı özelliği yeni olduğu için onun bilgisayarındaki eski PixelBen.exe'yi de bu yeni derlenenle değiştirmen gerekir.

## Dosyalar

- `main.py`: karakterler (pencere, fare, fizik, modlar), iki karakterin eşleşmesi, ikili hareketler, menüler
- `net.py`: internet bağlantısı (şifreli MQTT, iki sunucu, varlık/olay mesajları)
- `radial.py`: renkli yuvarlak menü (ve kıyafet alt menüsü)
- `sprites.py`: karakterin piksel çizimi, kıyafetler ve şapkalar (kaslı hâli dahil)
- `scenes.py`: koltuk, mısır, eldiven, bayrak, kapı, kalp/zzz/nota/arı/kelebek efektleri, çak ve pozların sırası
- `sevgili/config.json`: onun karakteri
- `bubble.py`: konuşma balonu ve kayan yazı
- `effects.py`: imlece uçan öpücük kalbi, atılan çiçek, gökten inen hamburger, Coşkun'un sansür kutusu, yılbaşı ağacı
- `sounds.py`: koddan üretilen 8-bit ses efektleri
- `winutil.py`: DPI, çoklu monitör, en üstte kalma, açılışta başlatma, masaüstü kısayolu, ikinci açılış sinyali
