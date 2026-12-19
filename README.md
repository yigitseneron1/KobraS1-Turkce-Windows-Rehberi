# Anycubic Kobra S1 Türkçe Dil Paketi — Windows Rehberi ve Aracı

Bu sayfa, **Anycubic Kobra S1** yazıcılar için hazırlanan Türkçe arayüz paketini **Windows bilgisayarlarda WSL veya ek program kurmadan**, yalnızca Python ile oluşturup kurabilmeniz için hazırlanmıştır.

> **Kaynak ve Teşekkür:** Tüm Türkçe çeviriler ve kurulum altyapısı **[AtnNaz/KobraS1-Turkish-Languange-Pack](https://github.com/AtnNaz/KobraS1-Turkish-Languange-Pack)** projesine aittir. Bu depoda Anycubic'e ait hiçbir yazılım dosyası, orijinal veya üretilmiş `.qm` dil dosyası ya da hazır `.swu` kurulum paketi **bulunmamaktadır**. Herkes kurulum dosyasını kendi bilgisayarında kendisi üretir.

## Uyumluluk
* **Yazıcı:** Anycubic Kobra S1
* **Test edilen sürüm:** `2.7.2.7` (orijinal yazılım, **Rinkhals kurulu olmayan** cihazda test edildi)
* **Bilgisayar:** Windows + Python 3 (Python 3.11 ile test edildi)

## Adım Adım Kurulum

### 1. Dosyaları İndirin
1. **[AtnNaz/KobraS1-Turkish-Languange-Pack](https://github.com/AtnNaz/KobraS1-Turkish-Languange-Pack)** sayfasından yeşil **Code → Download ZIP** ile dosyayı indirip bir klasöre çıkarın.
2. Bu depodaki **`build_swu_win.py`** dosyasını indirip çıkardığınız klasörün içindeki **`tools`** klasörüne kopyalayın.
3. Orijinal Anycubic yazılım dosyasını **[Anycubic Kobra Firmware Mirror (rinkhals.firmwareforge.org)](https://rinkhals.firmwareforge.org)** adresinden indirin:
   * **ÖNEMLİ — Sürümü doğru seçin:** Sitedeki listeden en üsttekini değil, **yazıcınızda yüklü olan sürümle birebir aynı** olan dosyayı indirin. (Bu rehber **`2.7.2.7`** için test edildiği için listedeki 2. sıradaki **`KS1_2.7.2.7.swu`** dosyasını indiriyoruz.)
   * İndirdiğiniz dosyanın adını **`stok.swu`** yapın ve ana klasörün içine (yanında `tools`, `app`, `translations` klasörleri olan yere) koyun.

### 2. Kurulum Dosyasını Bilgisayarda Üretin
Ana klasörün içinde boş bir yere sağ tıklayıp **Terminalde Aç** (PowerShell) deyin ve şu 3 komutu sırayla çalıştırın:

```powershell
python tools/extract_stock.py stok.swu
```
* **Önemli:** Bu ilk komut `stok.swu` dosyasını açarken **ekrana yüzde veya yazı çıkarmadan birkaç dakika (genelde 3–6 dakika) bekler**. Donmuş gibi görünse de arkada çalışır; **Ctrl+C yapmadan bitmesini bekleyin**. Ekranda `Done. Next: ...` yazdığında tamamdır.

```powershell
python tools/build_qm.py
```

```powershell
python tools/build_swu_win.py
```
* Son komut saniyeler içinde biter ve ekranda 3 tane `OK -> ...` satırı gösterir. Oluşan **`dist`** klasöründe 3 dosya bulunur:
  * **`turkish-ui-stock-ks1.swu`** → Orijinal yazılımlı (Rinkhals **olmayan**) yazıcılar için kullanacağınız dosya.
  * **`turkish-ui-stock-revert-ks1.swu`** → İleride eski dile dönmek isterseniz kullanacağınız geri alma yedeği (bilgisayarınızda saklayın).
  * **`app-turkish-ui-ks1.swu`** → Yalnızca Rinkhals kurulu yazıcılar içindir *(cihaz üzerinde test edilmemiştir)*.

### 3. USB Belleğe Doğru Şekilde Atın
1. **FAT32** dosya sistemli bir USB bellek kullanın. *(İçinde başka dosyalarınız varsa biçimlendirme yapmayın; yalnızca sağ tık → Özellikler → Genel sekmesinden FAT32 yazdığını kontrol edin.)*
2. USB belleğin ana dizininde adını **büyük-küçük harfe dikkat ederek** **`aGVscF9zb3Nf`** yapın.
3. **`dist`** klasöründen sadece **`turkish-ui-stock-ks1.swu`** dosyasını *(Rinkhals varsa `app-turkish-ui-ks1.swu`)* bu klasörün içine kopyalayın. *(Büyük klasörün tamamını atmayın, içeride tek dosya olmalıdır.)*
4. USB içindeki dosyanın adını **`update.swu`** yapın. Son görünüm şöyle olmalıdır:
   ```text
   USB:\aGVscF9zb3Nf\update.swu
   ```

### 4. Yazıcıya Kurun
* **Uyarı:** Yazıcıdaki baskının tamamen bittiğinden ve cihazın boşta olduğundan emin olun. Kurulum başladıktan sonra bip sesi gelip yazıcı kendi kendine yeniden açılana kadar **elektriği kapatmayın ve USB belleği çekmeyin**.
1. USB belleği yazıcıya takın ve ekrana dokunmadan bekleyin.
2. Kısa süre sonra bip sesi gelir ve yazıcı kendi kendine yeniden açılır. (Kurulum bitince USB'deki `update.swu` otomatik olarak silinir; USB'yi tekrar taktığınızda kurulum baştan başlamaz.)
3. Açılınca ekrandan **Settings (Ayarlar) → Language (Dil) → Türkçe** seçeneğine dokunun. *(Bu paket menüdeki "Italiano" seçeneğinin yerine Türkçeyi koyar.)*

## Sorun Olursa veya Geri Dönmek İsterseniz
* Dil değişmezse USB belleği bilgisayara geri takıp `aGVscF9zb3Nf` klasöründe oluşan **`install-turkish-ui.log`** dosyasını kontrol edin.
* Yazıcıyı eski haline döndürmek için bilgisayarınızdaki `dist\turkish-ui-stock-revert-ks1.swu` dosyasını aynı şekilde `USB:\aGVscF9zb3Nf\update.swu` adıyla atıp yazıcıya takmanız yeterlidir.

## Lisans ve Sorumluluk Reddi
* Bu projedeki kodlar ve Türkçe çeviri dosyasına (`translations/tr.json`) ilişkin MIT Lisansı koşulları **`LICENSE`** (`Copyright (c) 2026 Atn Naz`) ve **`NOTICE`** dosyalarında yer almaktadır. Windows paketleme betiği (`build_swu_win.py`) ve bu Türkçe anlatım, asıl proje temel alınarak hazırlanmıştır.
* Üretilen Türkçe `.qm` dosyası Qt formatı gereği İngilizce arayüz metinlerini çeviri anahtarı olarak barındırdığından burada paylaşılmaz; kullanıcı kendi bilgisayarında oluşturur.
* Bu çalışma resmi değildir; **Anycubic** veya **Rinkhals** projesiyle herhangi bir bağlantısı yoktur, onlar tarafından onaylanmamış ve desteklenmemektedir. Kullanım sorumluluğu tamamen kullanıcıya aittir.
