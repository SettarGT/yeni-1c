# AGA — Mühasibat Proqramı (Azərbaycanca)

**AGA** kiçik və orta biznes üçün hazırlanmış **sadə, rahat və gözyormayan** mühasibat / uçot proqramıdır. İkili yazılış (double-entry) mühasibat, satış/alış, kassa-bank, anbar və hesabatlar bir yerdə — tamamilə **Azərbaycan Respublikası qanunvericiliyinə** (Milli Hesablar Planı, ƏDV, gəlir vergisi, sosial sığorta) uyğundur.

Layihə **`KonfigürasyonaGöreRapor.txt`** faylındakı rəsmi **1C konfiqurasiyasının** məlumat modelinə, registr məntiqinə, sənədlərinə və hesabatlarına əsaslanır və sıfırdan sadələşdirilmiş interfeyslə yenidən yazılıb.

Sıfırdan yazılıb, **heç bir xarici kitabxana tələb etmir** — yalnız Python və onun standart kitabxanası (SQLite daxil) ilə işləyir. Həm Windows-da birbaşa `.exe` kimi, həm də Linux və macOS-da Python ilə dərhal işə salına bilər.

---

## 1. Konfiqurasiyanın Arxitekturası (`KonfigürasyonaGöreRapor.txt`)

Layihə `KonfigürasyonaGöreRapor.txt` konfiqurasiya faylındakı bütün obyektləri eynilə əks etdirir:

### Altsistemlər (Subsystems)
1. **💼 Satış (Sales)** — Satış qaimələri, müştəri borcları, qiymət siyahıları, satış və mənfəət hesabatları.
2. **🛒 Alış (Purchases)** — Alış qaimələri, təchizatçı borcları, alış hesabatı.
3. **📦 Anbar (Warehouses)** — Depolararası transfer (yerdəyişmə), sayım fazlası (mədaxil), sayım əskiyi (silinmə), anbar dövriyyəsi və mövcud qalıqlar.
4. **💵 Kassa və Bank (Cash Management)** — Kassa mədaxil/məxaric orderləri, bank köçürmələri (giriş/çıxış), kassa-bank dökümü.
5. **🏢 Şirkət (Company)** — Təşkilat məlumatları, valyutalar, ƏDV və vergi dərəcələri.
6. **📈 Hesabatlar (Reports)** — İcmal və 1C analitik hesabatlar paneli.
7. **⚙️ İnzibatçılıq (Administration)** — İstifadəçilər, hüquqlar və qiymət təyini.

---

### Soraqçalar (Catalogs)
* **`Companies` (Təşkilatlar)** — Ad, VÖEN, hüquqi ünvan, bank hesabları, əlaqə vasitələri.
* **`Counterparties` (Kontragentlər)** — Müştəri (Customer) və Təchizatçı (Supplier) bayraqları, VÖEN, əlaqə nömrəsi, qiymət növü.
* **`Products` (Mallar və Xidmətlər)** — 9 rəqəmli kod, ad, növ (`Inventory` və ya `Service`), ölçü vahidi, ƏDV dərəcəsi.
* **`Warehouses` (Anbarlar)** — Əsas anbar, filial anbarları və ünvanlar.
* **`PriceTypes` (Qiymət Növləri)** — Topdan, Pərakəndə və s.
* **`Currencies` (Valyutalar)** — AZN, USD, EUR, TRY və məzənnələr.
* **`BankAccounts` (Bank Hesabları)** — Bank adı, IBAN, hesab nömrəsi, SWIFT.
* **`CashAccounts` (Kassa Hesabları)** — Nağd kassa hesabları.
* **`Units` (Ölçü Vahidləri)** — ədəd, kq, qutu, metr, litr və s.
* **`VATRates` (ƏDV Dərəcələri)** — 18%, 0%, ƏDV-siz.
* **`TaxExemptionReasons` (Vergidən Azad Olma Səbəbləri)**
* **`VATWithholdingCodes` & `VATWithholdingRates`**
* **`Users` (İstifadəçilər)**

---

### Sənədlər (Documents)
1. **`SalesInvoice` (Satış Qaiməsi)**:
   - Başlıq: Müştəri, Anbar, Valyuta, Qiymət Növü, Qeyd.
   - Cədvəl hissəsi: Məhsul, Miqdar, Qiymət, Məbləğ, ƏDV dərəcəsi, ƏDV məbləği, Yekun.
   - Təsdiq zamanı hərəkətlər: `Sales`, `CustomerBalance` (+Borc), `InventoryInWarehouses` (-Miqdar), `InventoryCost` (-Maya dəyəri / COGS).
2. **`SupplierInvoice` (Alış Qaiməsi)**:
   - Başlıq: Təchizatçı, Anbar, Valyuta, Qeyd.
   - Cədvəl hissəsi: Məhsul, Miqdar, Qiymət, Məbləğ, ƏDV dərəcəsi, ƏDV məbləği, Yekun.
   - Təsdiq zamanı hərəkətlər: `Purchases`, `SupplierBalance` (+Borc), `InventoryInWarehouses` (+Miqdar), `InventoryCost` (+Məbləğ).
3. **`CashReceipt` (Kassa Mədaxil Orderi)**:
   - Təsdiq zamanı: `CashBalance` (+Kassa), `CustomerBalance` (-Borc).
4. **`CashVoucher` (Kassa Məxaric Orderi)**:
   - Təsdiq zamanı: `CashBalance` (-Kassa), `SupplierBalance` (-Borc).
5. **`BankReceipt` (Bank Mədaxili / Havalə Girişi)**:
   - Təsdiq zamanı: `CashBalance` (+Bank), `CustomerBalance` (-Borc).
6. **`BankPayment` (Bank Məxarici / Havalə Çıxışı)**:
   - Təsdiq zamanı: `CashBalance` (-Bank), `SupplierBalance` (-Borc).
7. **`InventoryTransfer` (Malların Yerdəyişməsi)**:
   - Göndərən anbardan silinmə, qəbul edən anbara mədaxil.
8. **`InventoryIncrease` (Malların Mədaxili / Sayım Artığı)**:
   - Anbara mal və maya dəyəri əlavə edilməsi.
9. **`InventoryWriteOff` (Malların Silinməsi / Sayım Əskiyi)**:
   - Anbardan cari orta maya dəyəri ilə malın silinməsi.
10. **`PricesSetupAuxiliary` (Qiymətlərin Təyini)**:
    - Məhsulların qiymət registrində (`Prices`) yenilənməsi.

---

### Toplama Registrləri (7 Accumulation Registers)
1. **`CashBalance`** (Balance) — Kassa və Bank qalıqları (`BankCashAccount`, `CashType` -> `AmountCur`).
2. **`CustomerBalance`** (Balance) — Müştəri borcları və avansları (`LiabilityType`, `Counterparty`, `Document` -> `Amount`).
3. **`SupplierBalance`** (Balance) — Təchizatçı borcları və avansları (`LiabilityType`, `Counterparty`, `Document` -> `Amount`).
4. **`InventoryInWarehouses`** (Balance) — Anbardakı qalıq miqdar (`Product`, `Warehouse` -> `Quantity`).
5. **`InventoryCost`** (Balance) — Anbar maya dəyəri (`Product`, `Warehouse` -> `Quantity`, `Amount`).
6. **`Sales`** (Turnovers) — Satış dövriyyəsi (`Counterparty`, `Product`, `SalesDocument` -> `Quantity`, `Amount`, `VATAmount`).
7. **`Purchases`** (Turnovers) — Alış dövriyyəsi (`Counterparty`, `Product`, `PurchaseDocument` -> `Quantity`, `Amount`, `VATAmount`).

---

### Hesabatlar (12 Əsas Hesabat)
1. **📊 İcmal (Dashboard)** — Bugünkü və aylıq satışlar, ümumi mənfəət, likvid vəsaitlər (kassa + bank), debitor/kreditor borcları, anbar dəyəri, ən çox satılan mallar və son sənədlər.
2. **💼 Satış Hesabatı (Sales)** — Müştəri, məhsul, qaimə, miqdar, ƏDV və yekun məbləğlər üzrə dövriyyə.
3. **🛒 Alış Hesabatı (Purchases)** — Təchizatçı, məhsul, alış qaiməsi, miqdar və məbləğlər.
4. **💰 Satışdan Mənfəət (Profit on Sales)** — Satış gəliri vs Satılan malın maya dəyəri (COGS) -> Ümumi mənfəət və Rentabellik faizi (Margin %).
5. **👥 Müştəri Borcları (Customer Balance)** — Əvvəlki qalıq, dövr ərzində satışlar, ödənişlər və son qalıq (borc).
6. **🏢 Təchizatçı Borcları (Supplier Balance)** — Əvvəlki qalıq, alışlar, edilən ödənişlər və son borc.
7. **📦 Anbar Dövriyyəsi (Stock Statement)** — İlkin qalıq, Mədaxil, Məxaric və Son qalıq (həm miqdar, həm məbləğ).
8. **📋 Mövcud Qalıqlar (Available Stock)** — Anbar və məhsul üzrə mövcud qalıq, orta vahid maya dəyəri və cəmi maya dəyəri.
9. **💵 Kassa və Bank Hesabatı (Cash Statement)** — Hesablar üzrə ilkin qalıq, mədaxil, məxaric və son qalıq.
10. **💲 Qiymət Siyahısı (Price List)** — Qiymət növlərinə görə cari satış qiymətləri.
11. **📋 Sənədin Hərəkətləri (Document Register Records)** — 1C "Движения документа" pəncərəsi kimi, istənilən sənədin bütün registrlərdə yaratdığı qeydlərin detallı icmalı.
12. **🌐 Universal Hesabat (Universal Report)** — Dinamik süzgəclərlə istənilən cədvəlin sorğulanması.

Bütün hesabatlar bir kliklə **Excel (.xlsx)** və **CSV** formatında ixrac oluna bilir.

---

## 1a. Mühasibat (İkili Yazılış / Double-Entry)

Sənədlər təsdiqləndikdə **avtomatik yevmiyyə (müxabirələşmə)** yaradılır. Məsələn:

* **Satış qaiməsi** → `Dr 62` (Alıcılar) / `Cr 46.1` (Gəlir) / `Cr 68.1` (ƏDV) + `Dr 46.1 / Cr 41.1` (maya dəyəri)
* **Alış qaiməsi** → `Dr 41.1` (Mallar) / `Dr 19.x` (ƏDV) / `Cr 60` (Malsatanlar)
* **Kassa/Bank mədaxil & məxaric** → `Dr/Cr 50.1` və `51` hesabları ilə

Hesablar planı **AR Maliyyə Nazirliyinin təsdiq etdiyi Milli Hesablar Planına** uyğundur (`muhasibpro/chart.py`).

### Mühasibat hesabatları
1. **⚖️ Dönmə balansı** — hər hesab üzrə açılış, dövriyyə, son qalıq.
2. **📊 Balans** — aktivlər, öhdəliklər və kapital (balanslaşır).
3. **💰 Mənfəət və Zərər** — gəlir, maya dəyəri, xərclər, xalis mənfəət.
4. **📖 Baş kitab** — seçilmiş hesab üzrə bütün qeydlər və cari qalıq.
5. **📝 Yevmiyyə qeydləri** — bütün avtomatik və əl ilə daxil edilmiş qeydlər.

Əlavə olaraq **«✍️ Yeni yevmiyyə»** düyməsi ilə sərbəst (əl ilə) müxabirələşmə apara bilərsiniz.

---

## 2. Giriş, Şirkətlər və Verilənlər

* **Giriş:** İstifadəçi adı `admin`, şifrə `0103100929settar`.
* **Çoxşirkətlilik:** Proqram açılanda **şirkət seçimi** ekranı gəlir. İlk dəfə heç bir şirkət yoxdursa, aşağıdan ad yazıb **«➕ Şirkət əlavə et»** düyməsi ilə şirkət yaradırsınız (məs. «1 Şirkət», «2 Şirkət»...). İstədiyiniz qədər şirkət əlavə edib, hər birində ayrı-ayrı işləyə bilərsiniz — **məlumatlar qarışmır**.
* **Verilənlər harada saxlanır:** Hər şirkət **ayrıca `.db` faylında** saxlanılır:
  * Windows `.exe` ilə: `%USERPROFILE%\AGA\data\` (yəni `C:\Users\<Siz>\AGA\data\`)
  * Python ilə: `MuhasibPro\data\` qovluğunda
  * Fayllar: `companies.json` (şirkət siyahısı) + `company_1.db`, `company_2.db` ... (hər şirkətin öz bazası)

---

## 3. Quraşdırma və İşə Salma

### Variant A — Windows .exe kimi (masaüstü proqram, konsolsuz)
1. `MuhasibPro` qovluğunda **`build_exe.bat`** faylını iki dəfə klikləyin (bir dəfəlik — Python və PyInstaller avtomatik quraşdırılır).
2. Nəticədə **`dist\AGA.exe`** yaradılır.
3. `AGA.exe` faylını istənilən yerə köçürüb iki dəfə klikləyin — **heç bir cmd/konsol pəncərəsi açılmır**, brauzer avtomatik açılır: `http://127.0.0.1:8765/`
4. Proqram loqosu və ikonu istifadəçinin öz şəkli ilə əvəz oluna bilər (`web/logo.png` və `icon.ico`).

### Variant B — Python ilə (Windows, macOS, Linux)
```bash
python run.py
```
və ya Windows-da:
```cmd
run.bat
```

Əlavə parametrlər:
| Əmr | İzah |
|---|---|
| `python run.py` | Standart işə salma |
| `python run.py --port 9000` | Fərqli portda işə salma |
| `python run.py --db /yol/aga_data` | Xüsusi data qovluğu göstərməklə |
| `python run.py --no-browser` | Brauzeri avtomatik açmadan |
| `python run.py --test` | Bütün testləri işə salmaq |

---

## 4. Testlər

Testləri işə salmaq üçün:
```bash
python run.py --test
```
və ya:
```bash
python -m unittest discover -s MuhasibPro/tests
```
Bütün 20 test vahidi və inteqrasiya ssenariləri (registrlər, sənədlərin təsdiqi və ləğvi, maya dəyəri, Excel ixracı, REST API, giriş, çoxşirkətli izolyasiya, mühasibat hesabatları) 100% uğurla icra olunur.

---

## 5. Konfiqurasiya Uyğunluğu
Bu proqram `KonfigürasyonaGöreRapor.txt` faylında təsvir olunmuş 1C:Enterprise platformasının konfiqurasiyasının məlumat strukturunu, registr mexanizmini və interfeys qaydalarını həyata keçirir, üzərinə isə **Azərbaycan Milli Hesablar Planı** və ikili yazılış (double-entry) mühasibat əlavə edilib.
