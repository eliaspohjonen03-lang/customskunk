// Pieni QR-koodikirjasto (tavutila, virheenkorjaustaso M, versiot 1–10).
// Ei riippuvuuksia. QR.matriisi(teksti) palauttaa 2D-taulukon (true = musta),
// QR.svg(teksti, koko) palauttaa SVG-elementin (luotu DOM-rajapinnalla).
(function (juuri) {
  'use strict';

  // [virheenkorjaustavut lohkoa kohden, lohkoja ryhmässä 1, datatavuja, lohkoja ryhmässä 2, datatavuja]
  var TAULU_M = [
    null,
    [10, 1, 16, 0, 0],
    [16, 1, 28, 0, 0],
    [26, 1, 44, 0, 0],
    [18, 2, 32, 0, 0],
    [24, 2, 43, 0, 0],
    [16, 4, 27, 0, 0],
    [18, 4, 31, 0, 0],
    [22, 2, 38, 2, 39],
    [22, 3, 36, 2, 37],
    [26, 4, 43, 1, 44]
  ];
  var KOHDISTUS = [null, [], [6, 18], [6, 22], [6, 26], [6, 30], [6, 34],
    [6, 22, 38], [6, 24, 42], [6, 26, 46], [6, 28, 50]];

  // GF(256), polynomi 0x11d
  var EXP = new Array(512), LOG = new Array(256);
  (function () {
    var x = 1;
    for (var i = 0; i < 255; i++) {
      EXP[i] = x; LOG[x] = i;
      x <<= 1; if (x & 0x100) x ^= 0x11d;
    }
    for (i = 255; i < 512; i++) EXP[i] = EXP[i - 255];
  })();
  function kerro(a, b) { return (a === 0 || b === 0) ? 0 : EXP[LOG[a] + LOG[b]]; }

  function generaattori(n) {
    var g = [1];
    for (var i = 0; i < n; i++) {
      var uusi = new Array(g.length + 1).fill(0);
      for (var j = 0; j < g.length; j++) {
        uusi[j] ^= g[j];
        uusi[j + 1] ^= kerro(g[j], EXP[i]);
      }
      g = uusi;
    }
    return g;
  }

  function rsJaannos(data, n) {
    var g = generaattori(n);
    var r = data.slice().concat(new Array(n).fill(0));
    for (var i = 0; i < data.length; i++) {
      var k = r[i];
      if (k !== 0) for (var j = 0; j < g.length; j++) r[i + j] ^= kerro(g[j], k);
    }
    return r.slice(data.length);
  }

  function utf8(teksti) {
    var t = [];
    var s = unescape(encodeURIComponent(teksti));
    for (var i = 0; i < s.length; i++) t.push(s.charCodeAt(i));
    return t;
  }

  function datatavut(tavut, versio) {
    var tt = TAULU_M[versio];
    var kapasiteetti = tt[1] * tt[2] + tt[3] * tt[4];
    var bitit = [];
    function lisaa(arvo, pituus) { for (var i = pituus - 1; i >= 0; i--) bitit.push((arvo >>> i) & 1); }
    lisaa(4, 4);
    lisaa(tavut.length, versio < 10 ? 8 : 16);
    tavut.forEach(function (b) { lisaa(b, 8); });
    var loppu = Math.min(4, kapasiteetti * 8 - bitit.length);
    lisaa(0, loppu);
    while (bitit.length % 8) bitit.push(0);
    var tulos = [];
    for (var i = 0; i < bitit.length; i += 8) {
      var v = 0;
      for (var j = 0; j < 8; j++) v = (v << 1) | bitit[i + j];
      tulos.push(v);
    }
    var tayte = [0xec, 0x11];
    for (i = 0; tulos.length < kapasiteetti; i++) tulos.push(tayte[i % 2]);
    return tulos;
  }

  function lomita(data, versio) {
    var tt = TAULU_M[versio];
    var lohkot = [], ecc = [], k = 0;
    var ryhmat = [[tt[1], tt[2]], [tt[3], tt[4]]];
    ryhmat.forEach(function (r) {
      for (var i = 0; i < r[0]; i++) {
        var l = data.slice(k, k + r[1]); k += r[1];
        lohkot.push(l); ecc.push(rsJaannos(l, tt[0]));
      }
    });
    var tulos = [], max = 0;
    lohkot.forEach(function (l) { max = Math.max(max, l.length); });
    for (var i = 0; i < max; i++) lohkot.forEach(function (l) { if (i < l.length) tulos.push(l[i]); });
    for (i = 0; i < tt[0]; i++) ecc.forEach(function (e) { tulos.push(e[i]); });
    return tulos;
  }

  function bch(arvo, poly, pituus) {
    var v = arvo << pituus;
    var aste = function (x) { var n = 0; while (x) { n++; x >>>= 1; } return n; };
    while (aste(v) - aste(poly) >= 0) v ^= poly << (aste(v) - aste(poly));
    return (arvo << pituus) | v;
  }

  function rakenna(versio, koodisanat, maski) {
    var n = versio * 4 + 17;
    var m = [], varattu = [];
    for (var i = 0; i < n; i++) { m.push(new Array(n).fill(false)); varattu.push(new Array(n).fill(false)); }
    function aseta(r, c, v) { m[r][c] = v; varattu[r][c] = true; }

    function etsintakuvio(r0, c0) {
      for (var r = -1; r <= 7; r++) for (var c = -1; c <= 7; c++) {
        var rr = r0 + r, cc = c0 + c;
        if (rr < 0 || cc < 0 || rr >= n || cc >= n) continue;
        var v = (r >= 0 && r <= 6 && (c === 0 || c === 6)) || (c >= 0 && c <= 6 && (r === 0 || r === 6)) ||
          (r >= 2 && r <= 4 && c >= 2 && c <= 4);
        aseta(rr, cc, v);
      }
    }
    etsintakuvio(0, 0); etsintakuvio(0, n - 7); etsintakuvio(n - 7, 0);
    for (i = 8; i < n - 8; i++) { aseta(6, i, i % 2 === 0); aseta(i, 6, i % 2 === 0); }
    var kp = KOHDISTUS[versio];
    kp.forEach(function (r) {
      kp.forEach(function (c) {
        if ((r < 9 && c < 9) || (r < 9 && c > n - 10) || (r > n - 10 && c < 9)) return;
        for (var dr = -2; dr <= 2; dr++) for (var dc = -2; dc <= 2; dc++)
          aseta(r + dr, c + dc, Math.max(Math.abs(dr), Math.abs(dc)) !== 1);
      });
    });
    aseta(n - 8, 8, true); // tumma moduuli

    // Formaatti (taso M = 00)
    var fmt = bch((0 << 3) | maski, 0x537, 10) ^ 0x5412;
    for (i = 0; i < 15; i++) {
      var b = ((fmt >>> i) & 1) === 1;
      if (i < 6) aseta(i, 8, b);
      else if (i === 6) aseta(7, 8, b);
      else if (i === 7) aseta(8, 8, b);
      else if (i === 8) aseta(8, 7, b);
      else aseta(8, 14 - i, b);
      if (i < 8) aseta(8, n - 1 - i, b);
      else aseta(n - 15 + i, 8, b);
    }
    // Versiotieto (versio >= 7)
    if (versio >= 7) {
      var ver = bch(versio, 0x1f25, 12);
      for (i = 0; i < 18; i++) {
        var vb = ((ver >>> i) & 1) === 1;
        var a = Math.floor(i / 3), c2 = n - 11 + (i % 3);
        aseta(a, c2, vb); aseta(c2, a, vb);
      }
    }

    // Data
    var bitit = [];
    koodisanat.forEach(function (k) { for (var j = 7; j >= 0; j--) bitit.push((k >>> j) & 1); });
    var bi = 0, ylos = true;
    for (var sarake = n - 1; sarake > 0; sarake -= 2) {
      if (sarake === 6) sarake = 5;
      for (var t = 0; t < n; t++) {
        var rivi = ylos ? n - 1 - t : t;
        for (var d = 0; d < 2; d++) {
          var cc = sarake - d;
          if (varattu[rivi][cc]) continue;
          var bitti = bi < bitit.length ? bitit[bi] === 1 : false;
          bi++;
          if (maskiFn(maski, rivi, cc)) bitti = !bitti;
          m[rivi][cc] = bitti;
        }
      }
      ylos = !ylos;
    }
    return m;
  }

  function maskiFn(k, r, c) {
    switch (k) {
      case 0: return (r + c) % 2 === 0;
      case 1: return r % 2 === 0;
      case 2: return c % 3 === 0;
      case 3: return (r + c) % 3 === 0;
      case 4: return (Math.floor(r / 2) + Math.floor(c / 3)) % 2 === 0;
      case 5: return (r * c) % 2 + (r * c) % 3 === 0;
      case 6: return ((r * c) % 2 + (r * c) % 3) % 2 === 0;
      default: return ((r + c) % 2 + (r * c) % 3) % 2 === 0;
    }
  }

  function sakko(m) {
    var n = m.length, p = 0, r, c, i;
    for (var suunta = 0; suunta < 2; suunta++) {
      for (r = 0; r < n; r++) {
        var pituus = 1;
        for (c = 1; c < n; c++) {
          var a = suunta ? m[c][r] : m[r][c], b = suunta ? m[c - 1][r] : m[r][c - 1];
          if (a === b) { pituus++; } else { if (pituus >= 5) p += pituus - 2; pituus = 1; }
        }
        if (pituus >= 5) p += pituus - 2;
      }
    }
    for (r = 0; r < n - 1; r++) for (c = 0; c < n - 1; c++) {
      var v = m[r][c];
      if (v === m[r][c + 1] && v === m[r + 1][c] && v === m[r + 1][c + 1]) p += 3;
    }
    var kuvio1 = [true, false, true, true, true, false, true, false, false, false, false];
    var kuvio2 = kuvio1.slice().reverse();
    for (r = 0; r < n; r++) for (c = 0; c <= n - 11; c++) {
      [kuvio1, kuvio2].forEach(function (k) {
        var ok1 = true, ok2 = true;
        for (i = 0; i < 11; i++) {
          if (m[r][c + i] !== k[i]) ok1 = false;
          if (m[c + i][r] !== k[i]) ok2 = false;
        }
        if (ok1) p += 40;
        if (ok2) p += 40;
      });
    }
    var tummat = 0;
    for (r = 0; r < n; r++) for (c = 0; c < n; c++) if (m[r][c]) tummat++;
    p += Math.floor(Math.abs(tummat * 20 - n * n * 10) / (n * n)) * 10;
    return p;
  }

  function matriisi(teksti) {
    var tavut = utf8(teksti);
    var versio = 0;
    for (var v = 1; v <= 10; v++) {
      var tt = TAULU_M[v];
      var kap = tt[1] * tt[2] + tt[3] * tt[4];
      var tarve = Math.ceil((4 + (v < 10 ? 8 : 16) + tavut.length * 8) / 8);
      if (tarve <= kap) { versio = v; break; }
    }
    if (!versio) throw new Error('Teksti on liian pitkä QR-koodiksi');
    var koodisanat = lomita(datatavut(tavut, versio), versio);
    var paras = null, parasP = Infinity;
    for (var k = 0; k < 8; k++) {
      var m = rakenna(versio, koodisanat, k);
      var p = sakko(m);
      if (p < parasP) { parasP = p; paras = m; }
    }
    return paras;
  }

  function svg(teksti, koko) {
    var m = matriisi(teksti), n = m.length, reuna = 4;
    var NS = 'http://www.w3.org/2000/svg';
    var el = document.createElementNS(NS, 'svg');
    el.setAttribute('viewBox', '0 0 ' + (n + reuna * 2) + ' ' + (n + reuna * 2));
    el.setAttribute('width', String(koko));
    el.setAttribute('height', String(koko));
    el.setAttribute('shape-rendering', 'crispEdges');
    var tausta = document.createElementNS(NS, 'rect');
    tausta.setAttribute('width', '100%'); tausta.setAttribute('height', '100%'); tausta.setAttribute('fill', '#FFFFFF');
    el.appendChild(tausta);
    var d = '';
    for (var r = 0; r < n; r++) for (var c = 0; c < n; c++)
      if (m[r][c]) d += 'M' + (c + reuna) + ' ' + (r + reuna) + 'h1v1h-1z';
    var polku = document.createElementNS(NS, 'path');
    polku.setAttribute('d', d); polku.setAttribute('fill', '#1B1B1B');
    el.appendChild(polku);
    return el;
  }

  var QR = { matriisi: matriisi, svg: svg, _rs: rsJaannos, _data: datatavut };
  if (typeof module !== 'undefined' && module.exports) module.exports = QR;
  else juuri.QR = QR;
})(this);
