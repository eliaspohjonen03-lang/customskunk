# Varo haisunäätää

Selaimessa pelattava tikkipeli, jossa yrität välttää haisunäätiä. Vastassa on 2–4 tietokonepelaajaa, ja vaikeustasoksi voi valita asetuksista normaalin (oletus) tai helpon. Peli toimii myös ilman verkkoa, kun sen on kerran avannut.

**Pelaa:** https://eliaspohjonen03-lang.github.io/customskunk/

## Moninpeli kotiverkossa (Windows-läppäri palvelimena)

Läppäri jakaa kortit, ja jokainen pelaa omalla puhelimellaan selaimessa. Mitään ei lähetetä internetiin, eikä puhelimiin asenneta mitään. Pelaajia on 1–5, ja botit täyttävät tyhjät paikat.

**Asennus (kerran)**
1. Tarvitset Python 3.8:n tai uudemman. Jos MonopoliPay toimii läppärillä, Python on jo valmiina. Muuten: https://www.python.org/downloads/ (rastita **Add python.exe to PATH**).
2. Lataa https://github.com/eliaspohjonen03-lang/customskunk/archive/refs/heads/main.zip
3. Napsauta ZIPiä hiiren oikealla, valitse **Ominaisuudet**, rastita **Poista esto** ja paina OK.
4. Pura ZIP ja siirrä kansio `customskunk-main` pysyvään paikkaan, esimerkiksi omaan käyttäjäkansioosi.
5. Halutessasi tuplaklikkaa `windows\luo-pikakuvake.cmd`, niin saat pikakuvakkeen työpöydälle.

**Pelaaminen**
1. Yhdistä läppäri ja puhelimet samaan wifiin. Jos koti-wifi estää laitteiden väliset yhteydet, käytä puhelimen hotspotia.
2. Tuplaklikkaa `windows\Haisunaata.cmd` ja vastaa **Kyllä**, kun Windows kysyy lupaa. Palomuuriin avataan portti 3200 vain pelin ajaksi, vain yksityisissä verkoissa ja vain samassa verkossa oleville laitteille.
3. Selaimeen aukeaa läppärin näyttö. Muut skannaavat QR-koodin ja kirjoittavat nimensä.
4. Paina **Aloita peli**. Voit itse pelata puhelimella tai samalla läppärillä.
5. Lopuksi paina **Sulje ohjelma**. Palomuurin aukko sulkeutuu samalla.

Jos puhelimen yhteys katkeaa, botti pelaa sen puolesta, kunnes puhelin palaa. Jos läppäri sammuu, peli jatkuu samasta kohdasta, kun ohjelma käynnistetään uudelleen.

Linux ja Mac: `python3 palvelin/server.py`. Testit: `python3 palvelin/testit.py`.

## Asennus puhelimeen

**iPhone (Safari)**
1. Avaa pelin osoite Safarissa.
2. Napauta Jaa-painiketta (neliö, josta nuoli ylös).
3. Valitse **Lisää Koti-valikkoon** ja napauta **Lisää**.

**Android (Chrome)**
1. Avaa pelin osoite Chromessa.
2. Napauta oikean yläkulman kolmen pisteen valikkoa.
3. Valitse **Asenna sovellus** tai **Lisää aloitusnäytölle** ja vahvista.

Avaa peli kerran verkossa ennen kuin käytät sitä lentotilassa.
