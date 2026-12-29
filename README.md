# Varo haisunäätää

Selaimessa pelattava tikkipeli, jossa yrität välttää haisunäätiä. Vastassa on 2–4 tietokonepelaajaa, ja vaikeustasoksi voi valita asetuksista normaalin (oletus) tai helpon. Peli toimii myös ilman verkkoa, kun sen on kerran avannut.

**Pelaa:** https://eliaspohjonen03-lang.github.io/customskunk/

## Moninpeli

1. Valitse etusivulta **Pelaa kavereiden kanssa**, kirjoita nimesi ja napauta **Luo huone**.
2. Lähetä muille linkki tai nelikirjaiminen huonekoodi. Mukaan mahtuu 2–5 ihmistä, ja botit täyttävät tyhjät paikat.
3. Napauta **Aloita peli**, kun kaikki ovat mukana.

Huoneen luojan pitää pitää peli auki koko ajan, koska hänen puhelimensa jakaa kortit. Jos jonkun yhteys katkeaa, botti pelaa hänen puolestaan, kunnes hän palaa. Etusivun **Palaa huoneeseen** -painike jatkaa kesken jäänyttä peliä.

Puhelimet yhdistyvät toisiinsa [PeerJS](https://peerjs.com)-kirjastolla (`peerjs.min.js`, versio 1.5.5, MIT-lisenssi). Yhteyden muodostus vaatii netin.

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
