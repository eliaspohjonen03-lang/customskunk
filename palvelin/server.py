"""Varo haisunäätää – moninpelin palvelin läppärille. Tarvitsee vain Python 3.8:n tai uudemman.

Kaksi porttia: puhelimille kotiverkkoon (oletus 3200) ja läppärin omalle näytölle vain
osoitteeseen 127.0.0.1 (oletus 3201). Palvelin jakaa kortit, tarkistaa siirrot, pelaa botit ja
lähettää kullekin vain oman kätensä. Mitään ei lähetetä internetiin.
"""
import argparse, copy, ipaddress, json, math, os, queue, random, re, secrets, socket, subprocess, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

OMA = os.path.dirname(os.path.abspath(__file__))
JUURI = os.path.dirname(OMA)
WINDOWS = sys.platform == 'win32'
BOTS = ['Ricardo', 'Jari L', 'Tenho', 'Heikki J', 'Botti']
START = 31
HILJAA = 11     # sekuntia ilman viestiä, ennen kuin puhelin katsotaan poissa olevaksi
ARMO = 5        # sen jälkeen botti odottaa vielä tämän verran
TIKKI = 1.7     # kuinka kauan valmis tikki näkyy
BOTTI = 0.8     # botin vähimmäisajatusaika


# ---------------------------------------------------------------- säännöt (samat kuin index.html:n engine)
# Kortti = väri*10 + (numero-1). Värit: 0 punainen, 1 keltainen, 2 vihreä, 3 sininen.
def suit(c): return c // 10
def rank(c): return c % 10 + 1
def skunks(c, nines): return nines[suit(c)] if rank(c) == 9 else int(suit(c) == 0)
def full_deck(n): return [c for c in range(40) if n != 3 or c != 30]


def legal(hand, trick):
    if not trick:
        return [START] if START in hand else list(hand)
    s = suit(trick[0][1])
    return [c for c in hand if suit(c) == s] or list(hand)


def winner(trick):
    s = suit(trick[0][1])
    return max((t for t in trick if suit(t[1]) == s), key=lambda t: t[1])[0]


def new_round(g):
    d = full_deck(g['n'])
    random.SystemRandom().shuffle(d)
    k = len(d) // g['n']
    g.update(hands=[sorted(d[p * k:p * k + k]) for p in range(g['n'])], taken=[0] * g['n'], trick=[], played=[],
             voids=[[0] * 4 for _ in range(g['n'])], phase='play')
    g['turn'] = next(p for p, h in enumerate(g['hands']) if START in h)


def new_game(n, nines, easy):
    g = dict(id=int(time.time() * 1000), n=n, nines=nines, easy=easy, round=1, totals=[0] * n)
    new_round(g)
    return g


def play(g, c):
    p = g['turn']
    if c not in legal(g['hands'][p], g['trick']):
        raise ValueError('laiton kortti')
    if g['trick'] and suit(c) != suit(g['trick'][0][1]):
        g['voids'][p][suit(g['trick'][0][1])] = 1
    g['hands'][p].remove(c)
    g['trick'].append([p, c])
    g['played'].append(c)
    if len(g['trick']) == g['n']:
        g['phase'] = 'trick'
    else:
        g['turn'] = (p + 1) % g['n']


def end_trick(g):
    w = winner(g['trick'])
    g['taken'][w] += sum(skunks(c, g['nines']) for _, c in g['trick'])
    g['trick'], g['turn'] = [], w
    if g['hands'][w]:
        g['phase'] = 'play'
    else:
        g['totals'] = [a + b for a, b in zip(g['totals'], g['taken'])]
        g['phase'] = 'over' if g['round'] == 6 else 'round'


# ---------------------------------------------------------------- botit: näkevät vain oman kätensä ja pelatut kortit
def simple(hand, trick, n, nines, noise):
    L = legal(hand, trick)
    if len(L) == 1:
        return L[0]
    if random.random() < noise:
        return random.choice(L)
    if not trick:
        return max(L, key=lambda c: -rank(c) - skunks(c, nines) * .5 + random.random() * 2)
    s = suit(trick[0][1])
    if suit(L[0]) != s:
        return max(L, key=lambda c: skunks(c, nines) * 20 + rank(c))
    top = max(c for _, c in trick if suit(c) == s)
    under = [c for c in L if c < top]
    if under:
        return max(under, key=lambda c: skunks(c, nines) * 20 + c)
    if len(trick) == n - 1:
        return max(L, key=lambda c: rank(c) - skunks(c, nines) * 20)
    k = -1 if any(skunks(c, nines) for _, c in trick) else -.6
    return max(L, key=lambda c: k * rank(c) - skunks(c, nines) * 3)


def guess(g, p):
    own = set(g['hands'][p]) | set(g['played'])
    unseen = [c for c in full_deck(g['n']) if c not in own]
    need = [len(h) for h in g['hands']]
    others = [i for i in range(g['n']) if i != p]
    for t in range(41):
        ok = lambda i, s: t > 30 or not g['voids'][i][s]
        can = [sum(ok(i, s) for i in others) for s in range(4)]
        H = [list(h) if i == p else [] for i, h in enumerate(g['hands'])]
        random.shuffle(unseen)
        for c in sorted(unseen, key=lambda c: can[suit(c)]):
            o = [i for i in others if ok(i, suit(c)) for _ in range(need[i] - len(H[i]))]
            if not o:
                break
            H[random.choice(o)].append(c)
        else:
            return H


def bot_move(g, p, aika=.6):
    L = legal(g['hands'][p], g['trick'])
    if len(L) == 1:
        return L[0]
    n, nines, summa, loppu, k = g['n'], g['nines'], [0] * len(L), time.time() + aika, 0
    raja = 100 if g['easy'] else 1500
    while k < raja and (k < 8 or time.time() < loppu):
        H = guess(g, p)
        for i, c in enumerate(L):
            h, tr, turn, card = [list(x) for x in H], list(g['trick']), p, c
            while True:
                h[turn].remove(card)
                tr.append((turn, card))
                if len(tr) == n:
                    turn = winner(tr)
                    if turn == p:
                        summa[i] += sum(skunks(x, nines) for _, x in tr)
                    tr = []
                    if not h[turn]:
                        break
                else:
                    turn = (turn + 1) % n
                card = simple(h[turn], tr, n, nines, .06)
        k += 1
    C = [x / k for x in summa]
    if not g['easy']:
        return L[C.index(min(C))]
    b = 7 * (30 / 79) ** 2.2    # sama kuin pelin taso 50
    return random.choices(L, [math.exp(-b * (x - min(C))) for x in C])[0]


# ---------------------------------------------------------------- pelihuone
class Virhe(Exception):
    def __init__(self, viesti, koodi=400):
        super().__init__(viesti)
        self.koodi = koodi


def siisti(s):
    return re.sub(r'\s+', ' ', re.sub(r'[<>&"\'`\x00-\x1f]', '', str(s or ''))).strip()[:14]


class Huone:
    def __init__(self, tiedosto=None):
        self.lukko = threading.RLock()
        self.tiedosto = tiedosto
        self.g, self.seats, self.virrat = None, [], {}
        self.muutos, self.due = 0, 0
        self.lue()

    def lue(self):
        try:
            with open(self.tiedosto, encoding='utf-8') as f:
                d = json.load(f)
            self.g, self.seats = d['g'], [dict(s, on=False, seen=0, off_at=time.time()) for s in d['seats']]
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def talleta(self):
        if not self.tiedosto:
            return
        try:
            with open(self.tiedosto + '.tmp', 'w', encoding='utf-8') as f:
                json.dump({'g': self.g, 'seats': [{k: s[k] for k in ('name', 'token', 'bot')} for s in self.seats]}, f)
            os.replace(self.tiedosto + '.tmp', self.tiedosto)
        except OSError:
            pass

    def paikka(self, token):
        for i, s in enumerate(self.seats):
            if token and not s['bot'] and s['token'] == token:
                return i
        raise Virhe('Et ole enää mukana. Liity uudelleen.', 410)

    def nimi(self, n, oma=None):
        n = n or 'Pelaaja'
        x, i = n, 2
        while any(s is not oma and s['name'] == x for s in self.seats):
            x, i = f'{n} {i}', i + 1
        return x

    def uusi_botti(self):
        kaytossa = {s['name'] for s in self.seats}
        return dict(name=next(b for b in BOTS + ['Botti 2'] if b not in kaytossa), token=None, bot=True, on=False, seen=0, off_at=0)

    def nakyma(self, p):
        """Pelaajan p näkymä: hän itse on paikka 0, ja muiden kädestä lähtee vain korttien määrä."""
        g = self.g
        if not g:
            return dict(t='lobby', names=[s['name'] for s in self.seats], me=p)
        n = g['n']
        rot = lambda a: [a[(i + p) % n] for i in range(n)]
        r = lambda x: (x - p) % n
        return dict(t='state', id=g['id'], n=n, nines=g['nines'], round=g['round'], phase=g['phase'], turn=r(g['turn']),
                    mine=g['hands'][p], left=rot([len(h) for h in g['hands']]), taken=rot(g['taken']), totals=rot(g['totals']),
                    trick=[dict(p=r(a), c=c) for a, c in g['trick']], played=g['played'],
                    names=rot([s['name'] for s in self.seats]), off=rot([not s['on'] and not s['bot'] for s in self.seats]))

    def muuttui(self):
        self.muutos += 1
        g = self.g
        if g and g['phase'] == 'trick':
            self.due = time.time() + TIKKI
        elif g and g['phase'] == 'play':
            s = self.seats[g['turn']]
            self.due = time.time() + BOTTI if s['bot'] else max(time.time() + BOTTI, s['off_at'] + ARMO)
        self.talleta()
        self.laheta()

    def laheta(self):
        for p, s in enumerate(self.seats):
            if s['token']:
                for q in self.virrat.get(s['token'], ()):
                    q.put(self.nakyma(p))

    # --- puhelinten pyynnöt
    def liity(self, name, token):
        with self.lukko:
            try:
                return self.seats[self.paikka(token)]['token']
            except Virhe:
                pass
            uusi = dict(name='', token=secrets.token_urlsafe(16), bot=False, on=True, seen=time.time(), off_at=0)
            if not self.g:
                if len(self.seats) >= 5:
                    raise Virhe('Peli on täynnä.', 409)
                self.seats.append(uusi)
            else:
                i = next((i for i, s in enumerate(self.seats) if s['bot']), None)
                if i is None:
                    raise Virhe('Peli on täynnä.', 409)
                self.seats[i] = uusi
            uusi['name'] = self.nimi(siisti(name), uusi)
            self.muuttui()
            return uusi['token']

    def elossa(self, token):
        with self.lukko:
            s = self.seats[self.paikka(token)]
            s['seen'] = time.time()
            if not s['on']:
                s['on'] = True
                self.muuttui()

    def pelaa(self, token, c, at):
        with self.lukko:
            p, g = self.paikka(token), self.g
            if g and type(c) is int and g['phase'] == 'play' and g['turn'] == p and at == len(g['played']) \
                    and c in legal(g['hands'][p], g['trick']):
                play(g, c)
                self.muuttui()
            return self.nakyma(p)

    def jatka(self, gid, kierros):
        with self.lukko:
            g = self.g
            if not g or g['id'] != gid or g['round'] != kierros:
                return
            if g['phase'] == 'round':
                g['round'] += 1
                new_round(g)
            elif g['phase'] == 'over':
                self.g = new_game(g['n'], g['nines'], g['easy'])
            else:
                return
            self.muuttui()

    def poistu(self, i):
        with self.lukko:
            token = self.seats[i]['token']
            if self.g:
                self.seats[i] = self.uusi_botti()
            else:
                self.seats.pop(i)
            for q in self.virrat.get(token, ()):
                q.put({'t': 'ulos'})
            self.muuttui()

    # --- läppärin näyttö
    def aloita(self, n, nines, easy):
        with self.lukko:
            if self.g:
                raise Virhe('Peli on jo käynnissä.')
            if not self.seats:
                raise Virhe('Kukaan ei ole vielä liittynyt.')
            n = max(3, min(5, int(n)), len(self.seats))
            nines = [5] + [3 if x == 3 else 1 for x in (list(nines) + [1, 1, 1])[:3]]
            while len(self.seats) < n:
                self.seats.append(self.uusi_botti())
            self.g = new_game(n, nines, bool(easy))
            self.muuttui()

    def lopeta(self):
        with self.lukko:
            self.g = None
            self.seats = [s for s in self.seats if not s['bot']]
            self.muuttui()

    def tila(self):
        with self.lukko:
            g = self.g
            return dict(peli=g and dict(id=g['id'], round=g['round'], phase=g['phase'], turn=g['turn'], totals=g['totals'], taken=g['taken']),
                        pelaajat=[dict(name=s['name'], bot=s['bot'], on=s['on']) for s in self.seats])

    # --- kello: tikin päättäminen, botit ja kadonneet puhelimet
    def kello(self):
        while True:
            time.sleep(.05)
            try:
                self.tikitys()
            except Exception as e:  # yksi virhe ei saa pysäyttää peliä
                print('Virhe:', repr(e))
                time.sleep(1)

    def tikitys(self):
        with self.lukko:
            nyt, pois = time.time(), False
            for s in self.seats:
                if not s['bot'] and s['on'] and nyt - s['seen'] > HILJAA:
                    s['on'], s['off_at'], pois = False, nyt, True
            if pois:
                self.muuttui()
            g = self.g
            if not g or nyt < self.due:
                return
            if g['phase'] == 'trick':
                end_trick(g)
                return self.muuttui()
            if g['phase'] != 'play' or self.seats[g['turn']]['on']:
                return
            kopio, versio = copy.deepcopy(g), self.muutos
        c = bot_move(kopio, kopio['turn'])
        with self.lukko:
            if self.muutos == versio and self.g is g:
                play(g, c)
                self.muuttui()


# ---------------------------------------------------------------- verkko
def yksityinen(ip):
    try:
        a = ipaddress.ip_address(ip)
        a = getattr(a, 'ipv4_mapped', None) or a
        return a.is_loopback or any(a in ipaddress.ip_network(v) for v in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16'))
    except (ValueError, TypeError):
        return False


def omat_osoitteet():
    """Läppärin kotiverkko-osoitteet, todennäköisin ensin. UDP-connect ei lähetä mitään verkkoon."""
    tulos = []
    for kohde in ('8.8.8.8', '10.255.255.255', '192.168.255.255'):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            try:
                s.connect((kohde, 1))
                tulos.append(s.getsockname()[0])
            except OSError:
                pass
    try:
        tulos += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass
    return [ip for ip in dict.fromkeys(tulos) if yksityinen(ip) and not ip.startswith('127.')]


def windows_verkko(ip):
    """Palauttaa (verkon nimi, tyyppi) tai (None, None). Tyyppi Public estää puhelimet."""
    if not WINDOWS or not ip:
        return None, None
    k = (f"$p=Get-NetIPAddress -IPAddress '{ip}' -ErrorAction Stop | Get-NetConnectionProfile -ErrorAction Stop;"
         "[Console]::OutputEncoding=[Text.Encoding]::UTF8;$p.Name;$p.NetworkCategory")
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', k], capture_output=True, timeout=10,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        rivit = r.stdout.decode('utf-8', 'replace').split('\n')
        return rivit[0].strip() or None, rivit[1].strip() or None
    except (OSError, subprocess.SubprocessError, IndexError):
        return None, None


class Verkko:
    def __init__(self, a):
        self.a, self.tiedot = a, dict(osoite=None, muut=[], nimi=None, tyyppi=None)

    def seuraa(self):
        while True:
            ipt = ['127.0.0.1'] if self.a.testi else omat_osoitteet()
            nimi, tyyppi = windows_verkko(ipt[0] if ipt else None)
            o = [f'http://{ip}:{self.a.portti}/' for ip in ipt]
            self.tiedot = dict(osoite=o[0] if o else None, muut=o[1:], nimi=nimi, tyyppi=tyyppi)
            time.sleep(5)

    def palomuuri(self):
        """Windows-apurin tila: auki, esto, hylatty, odottaa tai None, jos käynnistintä ei käytetty."""
        if not self.a.kaynnistin:
            return None
        try:
            with open(os.path.join(JUURI, 'palomuuri.tila'), encoding='utf-8-sig') as f:
                tila, pid = f.read().split()[:2]
            return tila if pid == str(os.getpid()) else 'odottaa'
        except (OSError, ValueError):
            return 'odottaa'


TYYPIT = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.png': 'image/png',
          '.webmanifest': 'application/manifest+json'}


class Perus(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    timeout = 30

    def log_message(self, *a):
        pass

    def vastaa(self, koodi, data, tyyppi='application/json; charset=utf-8'):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(koodi)
        self.send_header('Content-Type', tyyppi)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(data)

    def tiedosto(self, polku):
        with open(polku, 'rb') as f:
            return f.read()

    def runko(self):
        if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
            raise Virhe('Väärä sisältötyyppi', 415)
        n = int(self.headers.get('Content-Length') or 0)
        if not 0 <= n <= 4096:
            raise Virhe('Liian pitkä pyyntö', 413)
        d = json.loads(self.rfile.read(n) or b'{}')
        if not isinstance(d, dict):
            raise Virhe('Virheellinen pyyntö')
        return d

    def kasittele(self, f):
        try:
            nimi, _, _ = self.headers.get('Host', '').rpartition(':')
            if not self.sallittu(nimi):
                raise Virhe('Ei sallittu', 403)
            f(urlsplit(self.path))
        except Virhe as e:
            self.close_connection = True
            self.vastaa(e.koodi, {'virhe': str(e)})
        except (ConnectionError, socket.timeout):
            self.close_connection = True
        except (ValueError, TypeError, KeyError, IndexError):
            self.close_connection = True
            self.vastaa(400, {'virhe': 'Virheellinen pyyntö'})

    def do_GET(self): self.kasittele(self.hae)
    def do_POST(self): self.kasittele(lambda u: self.tee(u.path, self.runko()))


class Puhelin(Perus):
    """Kotiverkon portti: pelisivu ja pelaajan omat toiminnot."""
    SIVUT = {'/manifest.webmanifest', '/icon-192.png', '/icon-512.png'}

    def sallittu(self, host):
        return yksityinen(self.client_address[0]) and (host == 'localhost' or yksityinen(host))

    def hae(self, u):
        if u.path in ('/', '/index.html'):
            s = self.tiedosto(os.path.join(JUURI, 'index.html')).replace(b'<html ', b'<html data-net ', 1)
            return self.vastaa(200, s, TYYPIT['.html'])
        if u.path in self.SIVUT:
            return self.vastaa(200, self.tiedosto(os.path.join(JUURI, u.path[1:])), TYYPIT[os.path.splitext(u.path)[1]])
        if u.path == '/api/virta':
            return self.virta(parse_qs(u.query).get('token', [''])[0])
        raise Virhe('Ei löydy', 404)

    def virta(self, token):
        h, q = self.huone, queue.Queue()
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Connection', 'close')
        self.end_headers()
        self.close_connection = True
        try:
            with h.lukko:
                try:
                    h.elossa(token)
                    q.put(h.nakyma(h.paikka(token)))
                    h.virrat.setdefault(token, []).append(q)
                except Virhe:
                    q.put({'t': 'ulos'})
            while True:
                try:
                    m = q.get(timeout=3)
                except queue.Empty:
                    m = {'t': 'ping'}
                self.wfile.write(b'data: ' + json.dumps(m, ensure_ascii=False).encode() + b'\n\n')
                self.wfile.flush()
                if m['t'] == 'ulos':
                    return
        finally:
            with h.lukko:
                if q in h.virrat.get(token, ()):
                    h.virrat[token].remove(q)
                    if not h.virrat[token]:
                        del h.virrat[token]

    def tee(self, polku, d):
        h, token = self.huone, str(d.get('token') or '')
        if polku == '/api/liity':
            return self.vastaa(200, {'token': h.liity(d.get('name'), token)})
        with h.lukko:
            p = h.paikka(token)
            if polku == '/api/pelaa':
                r = h.pelaa(token, d.get('c'), d.get('at'))
            elif polku == '/api/ping':
                r = h.elossa(token)
            elif polku == '/api/jatka':
                r = h.jatka(d.get('id'), d.get('round'))
            elif polku == '/api/poistu':
                r = h.poistu(p)
            else:
                raise Virhe('Ei löydy', 404)
        self.vastaa(200, r or {})


class Naytto(Perus):
    """Läppärin oma näyttö, kuuntelee vain osoitetta 127.0.0.1."""
    def sallittu(self, host):
        return host in ('127.0.0.1', 'localhost')

    def hae(self, u):
        if u.path == '/':
            return self.vastaa(200, self.tiedosto(os.path.join(OMA, 'naytto.html')), TYYPIT['.html'])
        if u.path == '/qr.js':
            return self.vastaa(200, self.tiedosto(os.path.join(OMA, 'qr.js')), TYYPIT['.js'])
        if u.path == '/icon-192.png':
            return self.vastaa(200, self.tiedosto(os.path.join(JUURI, 'icon-192.png')), TYYPIT['.png'])
        if u.path == '/api/tila':
            return self.vastaa(200, dict(self.huone.tila(), verkko=self.verkko.tiedot, palomuuri=self.verkko.palomuuri(),
                                         portti=self.verkko.a.portti))
        raise Virhe('Ei löydy', 404)

    def tee(self, polku, d):
        h = self.huone
        if polku == '/api/aloita':
            h.aloita(d.get('n', 4), d.get('nines', [1, 3, 3]), d.get('easy'))
        elif polku == '/api/poista':
            with h.lukko:
                i = int(d['i'])
                if i < 0 or h.seats[i]['name'] != d.get('name') or h.seats[i]['bot']:
                    raise Virhe('Pelaajaa ei löydy')
                h.poistu(i)
        elif polku == '/api/jatka':
            h.jatka(d.get('id'), d.get('round'))
        elif polku == '/api/lopeta':
            h.lopeta()
        elif polku == '/api/sulje':
            self.vastaa(200, {})
            return self.sulku.set()
        else:
            raise Virhe('Ei löydy', 404)
        self.vastaa(200, {})


class Palvelin(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = not WINDOWS   # Windowsissa kaksi ohjelmaa voisi muuten varata saman portin

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], (ConnectionError, socket.timeout)):
            super().handle_error(request, client_address)


def main():
    ap = argparse.ArgumentParser(description='Varo haisunäätää – moninpelin palvelin')
    ap.add_argument('--portti', type=int, default=3200, help='puhelinten portti')
    ap.add_argument('--hallintaportti', type=int, default=3201, help='läppärin oma portti')
    ap.add_argument('--kaynnistin', action='store_true', help='Windows-käynnistin hoitaa palomuurin')
    ap.add_argument('--testi', action='store_true', help='kuuntelee vain osoitetta 127.0.0.1, ei avaa selainta eikä tallenna')
    ap.add_argument('--tila', help=argparse.SUPPRESS)
    a = ap.parse_args()
    huone = Huone(a.tila or (None if a.testi else os.path.join(OMA, 'peli.json')))
    verkko, sulku = Verkko(a), threading.Event()
    try:
        lan = Palvelin(('127.0.0.1' if a.testi else '0.0.0.0', a.portti), type('P', (Puhelin,), dict(huone=huone)))
        oma = Palvelin(('127.0.0.1', a.hallintaportti), type('N', (Naytto,), dict(huone=huone, verkko=verkko, sulku=sulku)))
    except OSError as e:
        sys.exit(f'Portti {a.portti} tai {a.hallintaportti} on varattu. Onko peli jo käynnissä? ({e})')
    for f in (huone.kello, verkko.seuraa, lan.serve_forever, oma.serve_forever):
        threading.Thread(target=f, daemon=True).start()
    osoite = f'http://127.0.0.1:{a.hallintaportti}/'
    print(f'Varo haisunäätää on käynnissä. Läppärin näyttö: {osoite}', flush=True)
    if not a.testi:
        webbrowser.open(osoite)
    try:
        while not sulku.wait(.5):
            pass
        time.sleep(.3)
    except KeyboardInterrupt:
        pass
    print('Peli suljettu.')


if __name__ == '__main__':
    main()
