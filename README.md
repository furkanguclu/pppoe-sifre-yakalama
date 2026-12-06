# PPPoE Sifre Yakalama Rehberi (Windows)

ISP'nin (Superonline, Turk Telekom vb.) kilitledigi modemden, kendi router'ina
gecerken ihtiyacin olan **PPPoE kullanici adi ve parolani** kurtarmak icin adim
adim, resimli Turkce rehber.

> **ONEMLI - Sadece kendi hattin icin!**
> Bu yontem yalnizca kendi aboneliginde, kendi internet hattinda, kendi sifreni
> kurtarmak icindir. Baskasinin hattinda veya aginda kullanmak yasa disidir.
>
> Bu arac **egitim amaclidir**. Kullanimdan dogan tum sorumluluk kullaniciya
> aittir; yazar hicbir sekilde sorumlu tutulamaz. Ayrintilar:
> [SORUMLULUK-REDDI.md](SORUMLULUK-REDDI.md)

---

## Bu ne ise yarar?

Cogu ISP, kendi modemini verir ama PPPoE sifreni soylemez. Kendi router'ini
(Keenetic, MikroTik, ASUS vb.) kurmak istediginde bu sifre gerekir. Modem sifreyi
arayuzunde gizler (hatta bazilari sahte bir sifre gosterir).

Bu arac, bilgisayarini kisa sureligine sahte bir internet sunucusu (PPPoE Access
Concentrator) gibi gosterir. Modem "internete baglanayim" derken kullanici adi ve
sifresini duz metin olarak gonderir, biz de yakalayip bir dosyaya yazariz.

---

## Kimler kullanabilir? (Once bunu kontrol et)

Bu yontemin calismasi icin modemin internete Ethernet kablosuyla baglaniyor
olmasi gerekir:

| Durum | Calisir mi? |
|------|:-----------:|
| Ayri bir ONT kutusu var, ondan modeme Ethernet kablosu geliyor | Evet |
| Fiber kablo dogrudan modeme giriyor (modem = ONT) | Hayir |

> Modemin arkasina bak: WAN portuna normal internet kablosu mu, yoksa ince fiber
> kablo mu takili? Fiber dogrudan takiliysa bu yontem ise yaramaz (fiberin arasina
> bilgisayar giremezsin) - o durumda ISP'ni aramak gerekir.

---

## Nasil calisir?

![Nasil calisir](images/nasil-calisir.svg)

Bilgisayar sahte sunucu olur, modem PADI yollar, el sikisma (PADO/PADR/PADS) olur,
kimlik dogrulama PAP'a dusurulur, sifre duz metin gelir ve yakalanir.

---

## Gereksinimler

- Windows 10/11
- Python 3.9+  -  https://www.python.org/downloads/  (kurarken "Add Python to PATH" isaretle)
- Npcap  -  https://npcap.com/#download  (ag kartina ham erisim surucusu)
- Python paketleri: scapy, rich
- Modeme giden Ethernet kablolu bir internet (yukaridaki tabloya bak)

---

## Kurulum

1. Python'u kur (python.org). Kurulumda "Add Python to PATH" kutusunu isaretle.
2. Npcap'i kur (npcap.com). Varsayilan ayarlarla Install, sonra Finish.
3. Python paketlerini kur. Bir komut penceresi (CMD/PowerShell) acip:

```bash
python -m pip install scapy rich
```

veya bu klasorde:

```bash
python -m pip install -r requirements.txt
```

---

## Kablo baglantisi

![Kablo baglantisi](images/kablo-baglanti.svg)

Internet test sirasinda gidecek (normal). Sunu yap:

1. Bilgisayarin Ethernet kablosunu portundan cikar.
2. ONT'den modeme giden kablonun ONT ucunu cikar.
3. O ucu bilgisayarin Ethernet portuna tak.
4. Sonuc: Bilgisayar - Modemin WAN portu (ONT artik bagli degil).

---

## Calistirma

- `baslat.bat` dosyasina cift tikla (kendini yonetici yapar; UAC cikarsa Evet).
- Siyah pencere acilir, "Dinleniyor..." yazar. Bekle (en fazla 3 dakika).
- 1-2 dakikada bir sey olmazsa: modemi fisten cekip tak (yeniden baglanmayi
  tetikler), pencere acik kalsin.
- Yakalayinca otomatik durur ve `credentials.txt` dosyasini olusturur.

> Istersen `baslat.bat` yerine komut satirindan da calistirabilirsin:
> `python pppoe_capture.py` (yonetici olarak acilmis bir pencerede).

---

## Sonucu okuma

Basariliysa klasorde `credentials.txt` olusur:

```
STATUS: OK
Username : XXXXXXXXXXXX@fiber
Password : *******
Peer MAC : xx:xx:xx:xx:xx:xx
```

Kabloyu geri tak (modem WAN - ONT, bilgisayar - modem LAN), internet geri gelir.

---

## Yeni router'a (ornek: Keenetic) kurulum

1. ONT - yeni router'in WAN portu
2. Internet baglanti turu: PPPoE
3. Kullanici adi + parola (dosyadan)
4. VLAN: sonuc 0 ise bos birak; farkliysa o numarayi gir
5. MTU: 1492 (genelde otomatik)
6. Baglanmazsa: eski modemin WAN MAC adresini router'a klonla
7. Istege bagli: bilgisayara sabit IP (DHCP reservation)

---

## Sorun giderme

- "scapy kurulu degil"  ->  `python -m pip install scapy rich`
- Hic ag karti bulunamadi  ->  Npcap kurulu degil ya da yonetici degilsin.
- Hicbir sey yakalamiyor:
  - Modemin WAN kablosu gercekten bilgisayara mi takili?
  - Modemi fisten cekip tak (yeni bir PPPoE denemesi tetiklenir).
  - Fiber dogrudan modeme giriyorsa bu yontem calismaz.
- Birden fazla ag karti  ->  script sana sorar, kablolu (Ethernet) olani sec.

---

## Guvenlik ve gizlilik

- `credentials.txt` icinde sifren duz metin durur. Guvenli bir yere kaydet.
- Bu dosyayi GitHub'a veya kimseyle paylasma. (`.gitignore` zaten engeller.)
- Ekran goruntusu paylasirken kullanici adi / MAC / seri no gibi bilgileri sansurle.

---

## Yasal uyari

Bu arac yalnizca kendi aboneliginde kendi kimlik bilgilerini kurtarmak icin
saglanmistir. Baskasina ait hat, ag veya cihazlarda kullanimi yasa disidir ve
tamamen kullanicinin sorumlulugundadir.

Tam sorumluluk reddi metni: [SORUMLULUK-REDDI.md](SORUMLULUK-REDDI.md)

---

## Yontem hakkinda

Bu arac, PPPoE'nin standart kimlik dogrulamasini (PAP) kullanan, ag dunyasinda
bilinen bir yontemi uygular. Koddaki uygulama bu proje icin sifirdan yazilmistir.

## Lisans

Bu depo [MIT](LICENSE) ile lisanslanmistir.
