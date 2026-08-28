# MuhasibPro — Muhasibat və Maliyyə Proqramı

1C tipli, Azərbaycan qanunvericiliyinə uyğun **tam funksional mühasibat proqramı**.
Sıfırdan yazılıb, **heç bir xarici kitabxana tələb etmir** — yalnız Python və onun
standart kitabxanası (SQLite daxil).

---

## 1. Quraşdırma və işə salma

### Variant A — Windows .exe kimi (tövsiyə olunur)

`MuhasibPro` qovluğunda:

```
build_exe.bat
```

faylını iki dəfə klikləyin. Skript:

1. Python-un quraşdırıldığını yoxlayır (yoxdursa, haradan yükləməli olduğunuzu göstərir);
2. `PyInstaller` quraşdırır;
3. `dist\MuhasibPro.exe` faylını yaradır (bütün interfeys faylları exe-nin içindədir).

Sonra `MuhasibPro.exe` faylını istənilən qovluğa kopyalayıb iki dəfə klikləmək kifayətdir.
Proqram brauzeri avtomatik açır: `http://127.0.0.1:8765/`

> **Qeyd:** `.exe` faylı Windows-da yığılmalıdır — PyInstaller yalnız işlədiyi
> əməliyyat sistemi üçün exe yarada bilir. Skript bunu sizin üçün bir kliklə edir.

### Variant B — Python ilə (istənilən sistem: Windows / macOS / Linux)

```
python MuhasibPro.py
```

və ya Windows-da `run.bat`.

Əmrlər:

| Əmr | İzah |
|---|---|
| `python MuhasibPro.py` | adi işə salma |
| `python MuhasibPro.py --port 9000` | başqa portda |
| `python MuhasibPro.py --db D:\baza\firma.db` | baza faylını göstərməklə |
| `python MuhasibPro.py --no-browser` | brauzeri açmadan |
| `python MuhasibPro.py --test` | testləri işə salmaq |

### Baza faylının yeri

* `.exe` versiyada: `%USERPROFILE%\MuhasibPro\muhasibpro.db`
* Python versiyada: `MuhasibPro/data/muhasibpro.db`

Baza adi SQLite faylıdır — kopyalamaq = yedəkləmək. Proqramın içində də
**"Yedək (.db)"** düyməsi var.

---

## 2. Nə var içində

### Hesablar planı
Azərbaycan Respublikası Maliyyə Nazirliyinin təsdiq etdiyi **Milli Hesablar Planı** —
120 hesab (01 Əsas vəsaitlər … 97 İcarə öhdəlikləri, 001/002 balansarxası).
Bütün hesablar, alt hesablar, tiplər (aktiv/passiv/aktiv-passiv) redaktə oluna bilər.

### Sənədlər (19 növ) — hər biri avtomatik keçid (provodka) yaradır

| Bölmə | Sənədlər |
|---|---|
| Satış / Alış | Satış fakturası, Alış fakturası |
| Bank | Ödəniş tapşırığı, Banka daxilolma, Kassa–Bank köçürməsi |
| Kassa | Kassa mədaxil orderi, Kassa məxaric orderi, Təhtəlhesab hesabatı |
| Anbar | Anbar hərəkəti (köçürmə / silinmə) |
| Əmək haqqı | Əmək haqqının hesablanması, Əmək haqqının ödənilməsi |
| Vergilər | Vergi və sığorta ödənişi, ƏDV-nin hesablanması, Mənfəət vergisi |
| Əsas vəsaitlər | Daxil olması, Amortizasiya, Satışı |
| Əməliyyatlar | Mühasibat arayışı (sərbəst keçidlər), Dövrün bağlanması |

### Hesabatlar (13)

* Dövriyyə-saldo vedоmostu (OSV)
* Hesab üzrə analiz (analitika üzrə qruplaşma ilə)
* Böyük kitab (bütün keçidlər)
* **Balans hesabatı (Forma 1)**
* **Mənfəət və zərər (Forma 2)**
* **ƏDV hesabatı**
* Əmək haqqı vedomostu
* Kassa və bank hərəkəti
* Kontragent üzrə akt (qarşılıqlı hesablaşmalar)
* Debitor və kreditor borcları
* Anbar qalıqları
* Əsas vəsaitlər və amortizasiya
* Balans yoxlanışı (Aktiv = Passiv)

Bütün hesabatlar **Excel (.xlsx)** olaraq yüklənir və çap olunur.

### Vergi mühərriki (Azərbaycan Vergi Məcəlləsi)

Proqram **2025, 2026, 2027 və 2028-ci illər** üzrə dərəcələri bilir:

| Göstərici | Qeyri-dövlət / neft-qaz olmayan | Dövlət / neft-qaz |
|---|---|---|
| **Gəlir vergisi 2025** | 8 000 AZN-dək 0%, yuxarısı 14% | 2 500-dək 14%, yuxarısı 25% |
| **Gəlir vergisi 2026** | 2 500-dək 3%, 2 500–8 000 arası 10%, yuxarısı 14% | 2 500-dək 14%, yuxarısı 25% |
| **Gəlir vergisi 2027** | 5% / 10% / 14% | 14% / 25% |
| **Gəlir vergisi 2028** | 7% / 10% / 14% | 14% / 25% |
| Aylıq güzəşt (əsas iş yeri) | 200 AZN (2026-dan) | — |
| Sosial sığorta (işçi) | 200-dək 3%, yuxarısı 10% | 3% |
| Sosial sığorta (işəgötürən) | 200-dək 22%, yuxarısı 15% (2026-dan) | 22% |
| İcbari tibbi sığorta (hər tərəf) | 2 500-dək 2%, yuxarısı 0,5% (2026-dan) | eyni |
| İşsizlikdən sığorta (hər tərəf) | 0,5% | 0,5% |

Bundan əlavə: **ƏDV 18%**, **mənfəət vergisi 20%** — hər ikisi
*Tənzimləmələr* bölməsindən dəyişdirilə bilər.

Hesablama nümunəsi (2026, qeyri-dövlət, 1 500 AZN):
gəlir vergisi 39,00 · sosial sığorta 136,00 · tibbi 30,00 · işsizlik 7,50 ·
**netto 1 287,50** · işəgötürən üçün ümumi xərc **1 776,50 AZN**.

> **Əmək haqqı kalkulyatoru** bölməsində istənilən məbləği dərhal yoxlaya bilərsiniz.

---

## 3. Uçotun əsas məntiqi

* Bütün məbləğlər bazada **qəpiklə (tam ədəd)** saxlanılır — float xətası olmur.
* Hər sənəd "keçirildikdə" ikili yazılış yaradılır və **balans mütləq yoxlanılır**
  (DT cəmi = KT cəmi). Balans pozularsa sənəd keçirilmir.
* Qrup hesabına (məs. 68) yazılış qadağandır — alt hesab seçilməlidir (68.1).
* **Dövrün bağlanması** sənədi: 46/47/48 → 80, xərclər (26/43/44/84) → 80,
  mənfəət vergisi → 68.2, sonra 80 → 88.1.
* **ƏDV:** ayın sonunda `ƏDV-nin hesablanması` sənədi alınmış ƏDV-ni
  (19-cu hesab) ödənilməli ƏDV (68.1) ilə əvəzləşdirir:
  `DT 68.1 KT 19.x`. Artıq qalan məbləğ növbəti dövrə keçir.

### Əsas keçidlər

| Əməliyyat | DT | KT |
|---|---|---|
| Satış (brutto) | 62 | 46.1 |
| Satış ƏDV-si | 46.1 | 68.1 |
| Satılan malın maya dəyəri | 46.1 | 41.1 |
| Alış | 41.1 / 10.1 / 26 | 60 |
| Alış ƏDV-si | 19.x | 60 |
| Əmək haqqı | 26 | 70 |
| Gəlir vergisi tutulması | 70 | 68.3 |
| Sosial sığorta (işçi / işəgötürən) | 70 / 26 | 69 |
| İşsizlikdən sığorta | 70 / 26 | 67.1 |
| İcbari tibbi sığorta | 70 / 26 | 67.2 |
| Amortizasiya | 26 | 02 |
| Mənfəət vergisi | 80 | 68.2 |
| Xalis mənfəət | 80 | 88.1 |

---

## 4. Məlumat idxalı (köhnə bazadan keçid)

**Xidmət → Məlumat idxalı** bölməsi `.txt`, `.csv` və `.xlsx` fayllarını qəbul edir.

Avtomatik tanınır:
* kodlaşdırma — UTF-8, UTF-8 BOM, **CP1251** (köhnə 1C faylları), CP1254, CP866;
* ayırıcı — `;` `,` `TAB` `|`;
* sütun adları — Azərbaycan / rus / ingilis variantları
  (məs. *Ad*, *Название*, *Name*; *VÖEN*, *ИНН*; *Məbləğ*, *Сумма*).

İdxal növləri:

| Nə | Gözlənilən sütunlar |
|---|---|
| Kontragentlər | Kod; Ad; VÖEN; Növ; Ünvan; Telefon; Bank; IBAN |
| Nomenklatura | Kod; Ad; Vahid; Qiymət; Maya dəyəri; Növ |
| İşçilər | Kod; Ad; FİN; Vəzifə; Şöbə; Maaş; Qəbul tarixi |
| Başlanğıc qalıqlar | Hesab; Borclu (DT); Kreditorlu (KT); Qeyd |
| Əməliyyatlar | Tarix; DT; KT; Məbləğ; Qeyd |

Ən sadə nümunə (kontragentlər üçün):

```
Kod;Ad;VÖEN
1;ABC MMC;1234567891
2;DEF LLC;9876543219
```

"Tanı" düyməsi ilə əvvəlcə faylın necə oxunduğunu yoxlayın, sonra "İdxal et".

---

## 5. İlk addımlar

1. **Tənzimləmələr** → şirkət adını, VÖEN, defolt hesabları yoxlayın.
2. **İstinad kitabları** → kontragentləri, nomenklaturanı, işçiləri daxil edin
   (və ya idxal edin).
3. **Başlanğıc qalıqlar** → köhnə dövriyyə-saldonuzu yazın
   ("Hesablar planını doldur" düyməsi bütün hesabları siyahıya salır).
   Yadda saxlayanda balans dərhal yoxlanılır.
4. Sənədləri daxil edin, **"✓ Keçir"** ilə keçirin.
5. Ayın sonunda: Əmək haqqı → Amortizasiya → ƏDV → Dövrün bağlanması.
6. Hesabatları qurun, Excel-ə yükləyin və ya çap edin.

**Nümunə bazası:** sol altdakı "Nümunə bazası" düyməsi 2026-cı il üzrə 7 aylıq
real əməliyyatlarla dolu demo yaradır (~360 sənəd, ~1 100 keçid) — proqramı
dərhal işlək görmək üçün.

---

## 6. Layihənin quruluşu

```
MuhasibPro/
├── MuhasibPro.py            işə salma faylı
├── run.bat                  Windows-da Python ilə işə salma
├── build_exe.bat            Windows .exe quraşdırması
├── MuhasibPro.spec          PyInstaller spesifikasiyası
├── muhasibpro/
│   ├── chart.py             Milli Hesablar Planı (120 hesab)
│   ├── azrules.py           Vergi Məcəlləsi — dərəcələr və hesablama
│   ├── db.py                SQLite sxemi, qəpik hesablamaları
│   ├── core.py              İkili yazılış mühərriki, qalıqlar, balans
│   ├── documents.py         19 sənəd növü + keçid generatorları
│   ├── reports.py           13 hesabat
│   ├── xlsx.py              Excel yazıcısı (xarici kitabxanasız)
│   ├── importer.py          txt/csv/xlsx idxalı
│   ├── export.py            Hesabat → Excel
│   ├── server.py            HTTP server + JSON API
│   └── demo.py              Nümunə baza
├── web/                     interfeys (HTML/CSS/JS)
└── tests/test_all.py        39 test
```

### Testlər

```
python MuhasibPro.py --test
```

39 test: hesablar planı, keçidlərin doğruluğu, balans, ƏDV, əmək haqqı
(2025/2026/2027-ci illər), əsas vəsaitlər, dövrün bağlanması, idxal,
bütün hesabatlar və Excel ixracı.

---

## 7. Məhdudiyyətlər

* Proqram **bir istifadəçi** üçündür (lokal server). Şəbəkə üzərindən çoxistifadəçili
  rejim üçün serveri bir maşında işə salıb digərlərindən brauzerlə daxil olmaq olar.
* Valyuta əməliyyatları yalnız uçot səviyyəsindədir (məzənnə fərqləri avtomatik deyil).
* Elektron Vergi İnterfeysi (e-taxes.gov.az) ilə birbaşa inteqrasiya yoxdur —
  bəyannamələr üçün məlumatları Excel-ə çıxarıb istifadə edin.
* Vergi dərəcələri qanunvericilik dəyişdikcə **Tənzimləmələr** bölməsindən
  və ya `muhasibpro/azrules.py` faylından yenilənməlidir.
