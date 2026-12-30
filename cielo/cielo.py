"""Dibuja el cielo de mi perfil con mis datos públicos de GitHub. Solo usa la biblioteca estándar.

  python cielo/cielo.py                      pide los datos (GITHUB_TOKEN) y dibuja
  python cielo/cielo.py --guardar x.json     lo mismo, y guarda los datos
  python cielo/cielo.py --datos x.json       dibuja con datos guardados, sin internet
"""
import argparse, base64, collections, datetime, json, math, os, pathlib, random, re, sys, urllib.request
import xml.dom.minidom

YO = 'JuanPescoran'
AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent

# ---------------------------------------------------------------- datos

def pide(ruta, cuerpo=None):
    r = urllib.request.Request('https://api.github.com/' + ruta, data=cuerpo and json.dumps(cuerpo).encode(), headers={
        'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'Accept': 'application/vnd.github+json', 'User-Agent': YO})
    with urllib.request.urlopen(r, timeout=60) as x: return json.load(x), x.headers

def consulta(q, **v):
    d, _ = pide('graphql', {'query': q, 'variables': {'yo': YO, **v}})
    if d.get('errors'): sys.exit('GitHub contestó con un error: ' + json.dumps(d['errors'])[:400])
    return d['data']['user']

def cuantos(ruta):
    """Cuántos hay, sin traerlos todos: una página por elemento y se lee el número de la última."""
    d, h = pide(ruta + '?per_page=1'); u = re.search(r'[?&]page=(\d+)>; rel="last"', h.get('Link') or '')
    return int(u[1]) if u else len(d)

def datos():
    u = consulta('query($yo:String!){user(login:$yo){pullRequests{totalCount} contributionsCollection{contributionYears}}}')
    d = {'hoy': str(datetime.date.today()), 'prs': u['pullRequests']['totalCount'], 'commits': 0, 'total': 0, 'dias': {}, 'repos': {}}
    for a in sorted(u['contributionsCollection']['contributionYears']):
        c = consulta('''query($yo:String!,$de:DateTime!,$a:DateTime!){user(login:$yo){contributionsCollection(from:$de,to:$a){
          totalCommitContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}
          commitContributionsByRepository(maxRepositories:100){contributions{totalCount} repository{nameWithOwner owner{__typename} primaryLanguage{name}}}}}}''',
          de=f'{a}-01-01T00:00:00Z', a=f'{a}-12-31T23:59:59Z')['contributionsCollection']
        d['commits'] += c['totalCommitContributions']; d['total'] += c['contributionCalendar']['totalContributions']
        d['dias'][str(a)] = {x['date']: x['contributionCount'] for s in c['contributionCalendar']['weeks'] for x in s['contributionDays'] if x['contributionCount']}
        for x in c['commitContributionsByRepository']:
            r = x['repository']; v = d['repos'].setdefault(r['nameWithOwner'], {'n': 0})
            v['n'] += x['contributions']['totalCount']; v['org'] = r['owner']['__typename'] == 'Organization'; v['lengua'] = (r['primaryLanguage'] or {}).get('name')
    propios, _ = pide(f'users/{YO}/repos?per_page=100&type=owner')
    d['despliegues'] = sum(cuantos(f"repos/{r['full_name']}/deployments") for r in propios if not r['fork'])
    return d

# ---------------------------------------------------------------- textos

TEXTOS = {
    'es': dict(total='contribuciones públicas desde', commits='commits', prs='pull requests', repos='repositorios', orgs='organizaciones', despliegues='despliegues', dias='días con cambios',
               orbitas=['Cada órbita es un año. Cada estrella, un día con cambios.', 'Cuanto más brilla, más hice ese día.'], van='Van {} días.', brillo='en un día',
               planetas='Planetas: lenguajes', planetas2='Más grande, más commits.', otros='y {} más',
               grupos='Constelaciones: equipos', grupos2='Cada estrella, un repositorio donde subí cambios.', mia='mi cuenta',
               botones=[('pagina', 'Mi página', 'noche'), ('repos', 'Repositorios', 'estrellas'), ('linkedin', 'LinkedIn', 'red'), ('idioma', 'In English', 'dia')], meses='ene feb mar abr may jun jul ago sep oct nov dic'.split(), miles=' '),
    'en': dict(total='public contributions since', commits='commits', prs='pull requests', repos='repositories', orgs='organizations', despliegues='deployments', dias='days with changes',
               orbitas=['Each orbit is a year. Each star, a day with changes.', 'The brighter it is, the more I did that day.'], van='{} days so far.', brillo='in one day',
               planetas='Planets: languages', planetas2='The bigger, the more commits.', otros='and {} more',
               grupos='Constellations: teams', grupos2='Each star, a repository I pushed changes to.', mia='my account',
               botones=[('pagina', 'My page', 'dia'), ('repos', 'Repositories', 'estrellas'), ('linkedin', 'LinkedIn', 'red'), ('idioma', 'En español', 'noche')], meses='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(), miles=','),
}
PLANETA = {'Java': 'java', 'TypeScript': 'typescript', 'Python': 'python', 'Vue': 'vue', 'HTML': 'html', 'C#': 'csharp', 'Dart': 'dart', 'JavaScript': 'javascript', 'Rust': 'rust', 'C++': 'cpp'}

# ---------------------------------------------------------------- dibujo

def b64(ruta): return base64.b64encode((AQUI / ruta).read_bytes()).decode()
def f(x): return f'{x:.1f}'.rstrip('0').rstrip('.')
def limpio(t): return str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

class Lienzo:
    def __init__(s, ancho): s.an, s.o, s.cajas = ancho, [], []
    def pon(s, x): s.o.append(x)
    def texto(s, x, y, t, tam, letra='c', color='#c6cadf', ancla='start', mas=''):
        w = len(str(t)) * tam * .6; x1 = x - (w if ancla == 'end' else w / 2 if ancla == 'middle' else 0); s.cajas.append((x1 - 14, y - tam * 1.1, x1 + w + 14, y + tam * .5))
        s.pon(f'<text x="{f(x)}" y="{f(y)}" class="{letra}" font-size="{f(tam)}" fill="{color}" text-anchor="{ancla}"{mas}>{limpio(t)}</text>')
    def estrella(s, x, y, r, color='#fff', titila=None):
        """Un punto con su resplandor; las grandes llevan destello en cruz."""
        c = f' class="t" style="animation-delay:-{titila:.1f}s"' if titila is not None else ''
        cruz = f'<path d="M{f(x)} {f(y-r*3.2)}L{f(x+r*.32)} {f(y-r*.32)}L{f(x+r*3.2)} {f(y)}L{f(x+r*.32)} {f(y+r*.32)}L{f(x)} {f(y+r*3.2)}L{f(x-r*.32)} {f(y+r*.32)}L{f(x-r*3.2)} {f(y)}L{f(x-r*.32)} {f(y-r*.32)}Z" fill="{color}" opacity=".8"/>' if r >= 5.2 else ''
        halo = {'#fff': 'hb', '#a9c4ff': 'ha', '#ffb4a6': 'hc'}[color]
        s.pon(f'<g{c}><circle cx="{f(x)}" cy="{f(y)}" r="{f(r*4)}" fill="url(#{halo})"/>{cruz}</g><circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{color}"/>')

def polvo(l, alto, n, cajas, semilla=311):
    """Estrellas de fondo, sin dato. No se acercan a un texto: junto a una cifra parecen un punto decimal."""
    a = random.Random(semilla)
    for _ in range(n):
        x, y = a.random() * l.an, a.random() * alto
        if any(c[0] < x < c[2] and c[1] < y < c[3] for c in cajas): continue
        l.pon(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(.4 + a.random()**4*1.3)}" fill="{a.choice(["#fff", "#fff", "#a9c4ff", "#ffd2c6"])}" opacity="{f(.18 + a.random()*.5)}"/>')

def orbitas(l, d, t, cx, cy, radio, rx0, rx1, razon, giro, tam, escala):
    """Un anillo por año, el más viejo adentro. El año empieza y termina abajo, donde está su número."""
    anos = [str(a) for a in range(int(min(a for a in d['dias'] if sum(d['dias'][a].values()) > 1)), int(max(d['dias'])) + 1)][-7:]
    paso = (rx1 - rx0) / max(1, len(anos) - 1); atras, frente, mejor = [], [], (0,)
    def punto(rx, ang): return cx + rx * math.cos(ang) * COS - rx * razon * math.sin(ang) * SEN, cy + rx * math.cos(ang) * SEN + rx * razon * math.sin(ang) * COS
    COS, SEN = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    ver = Lienzo(l.an); marcas = Lienzo(l.an); a = random.Random(5)
    for i, ano in enumerate(anos):
        rx = rx0 + paso * i; hueco = (tam * 1.75) / rx
        x, y = punto(rx, math.pi / 2)
        g = f'transform="translate({f(cx)} {f(cy)}) rotate({giro})"'
        aro = f'<ellipse rx="{f(rx)}" ry="{f(rx*razon)}" fill="none" stroke="#9db0ff" stroke-opacity=".34" stroke-width="1.1"/>'
        luz = f'<ellipse class="luz" rx="{f(rx)}" ry="{f(rx*razon)}" pathLength="1" style="animation-duration:{18+i*7}s;animation-delay:-{i*5}s"/>'
        atras.append(f'<g {g} clip-path="url(#arriba)">{aro}{luz}</g>'); frente.append(f'<g {g} clip-path="url(#abajo)">{aro}{luz}</g>')
        marcas.pon(f'<text x="{f(x)}" y="{f(y+tam*.35)}" class="n" font-size="{f(tam)}" fill="#fff" text-anchor="middle" stroke="#05050f" stroke-width="{f(tam*.5)}" stroke-linejoin="round" paint-order="stroke">{ano}</text>')
        dias = 366 if int(ano) % 4 == 0 else 365
        for dia, n in sorted(d['dias'].get(ano, {}).items(), key=lambda k: k[1]):
            k = (datetime.date.fromisoformat(dia).timetuple().tm_yday - .5) / dias
            ang = math.pi / 2 + hueco + k * (2 * math.pi - 2 * hueco); px, py = punto(rx, ang)
            r = min(11.5, 1.5 + 1.15 * math.sqrt(n)) * escala
            if math.sin(ang) < 0 and math.hypot(px - cx, py - cy) < radio: continue
            ver.estrella(px, py, r, '#ffb4a6' if n >= 30 else '#fff' if n >= 8 else '#a9c4ff', a.random() * 6)
            if n > mejor[0]: mejor = (n, dia, px, py, r)
    l.pon('<defs><clipPath id="arriba"><rect x="-999" y="-999" width="1998" height="999"/></clipPath><clipPath id="abajo"><rect x="-999" y="0" width="1998" height="999"/></clipPath></defs>')
    l.o += atras; q = radio * 720 / 264
    l.pon(f'<circle cx="{cx}" cy="{cy}" r="{f(radio)}" fill="#03030a"/><image href="data:image/webp;base64,{b64("tierra.webp")}" x="{f(cx-q/2)}" y="{f(cy-q/2)}" width="{f(q)}" height="{f(q)}"/>')
    for ang, mes in ((math.pi, 3), (1.5 * math.pi, 6), (2 * math.pi, 9)):
        ex = tam * .7; COSA = math.cos(ang); x, y = punto(rx1, ang); x += COSA * ex; y += (-tam * .7 if mes == 6 else tam * .3)
        marcas.texto(x, y, t['meses'][mes], tam * .84, 'c', '#8f97bd', 'end' if mes == 3 else 'start' if mes == 9 else 'middle')
    l.o += frente + ver.o + marcas.o
    return mejor

def fecha(iso, t, corta=False):
    a, m, x = iso.split('-'); m = t['meses'][int(m) - 1]
    return f'{m} {int(x)}, {a}' if t['miles'] == ',' else f'{int(x)} {m} {a}'

def miles(n, t): return f'{n:,}'.replace(',', t['miles']) if n >= 10000 or t['miles'] == ',' else str(n)

def planetas(l, d, t, x0, y0, ancho, rmax, tam, cuantos_=7):
    c = collections.Counter()
    for r in d['repos'].values():
        if r['lengua']: c[r['lengua']] += r['n']
    orden = c.most_common(); top = orden[:cuantos_]; otro = 0; filas = [[]]; usado = 0
    for i, (n, v) in enumerate(top):
        r = max(rmax * .24, rmax * math.sqrt(v / top[0][1])); w = max(2 * r + tam * 1.1, len(n) * tam * .62 + tam * .9)
        if usado + w > ancho and filas[-1]: filas.append([]); usado = 0
        filas[-1].append((n, v, r, w)); usado += w
    y = y0; k = 0
    for fila in filas:
        alto = 2 * max(p[2] for p in fila); sobra = (ancho - sum(p[3] for p in fila)) / len(fila); x = x0
        for n, v, r, w in fila:
            w += sobra; cx, cy = x + w / 2, y + alto / 2; q = r / .36
            if n in PLANETA: img = PLANETA[n]
            else: otro += 1; img = f'otro-{(otro - 1) % 5 + 1}'
            l.pon(f'<image href="data:image/webp;base64,{b64("planetas/" + img + ".webp")}" x="{f(cx-q/2)}" y="{f(cy-q/2)}" width="{f(q)}" height="{f(q)}"/>')
            ex = r * 1.42; g = f'transform="translate({f(cx)} {f(cy)}) rotate({-24 + k * 17 % 50})"'
            l.pon(f'<g {g}><circle class="nave" r="{f(1.5 + r*.018)}" fill="#fff"><animateMotion dur="{f(7 + k * 2.3)}s" begin="-{k * 3}s" repeatCount="indefinite" path="M{f(ex)} 0A{f(ex)} {f(ex*.3)} 0 0 1 {f(-ex)} 0"/><animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.12;.88;1" dur="{f(7 + k * 2.3)}s" begin="-{k * 3}s" repeatCount="indefinite"/></circle></g>')
            l.texto(cx, y + alto + tam * 1.5, n, tam, 'n', '#fff', 'middle'); l.texto(cx, y + alto + tam * 2.6, v, tam * .88, 'c', '#aab0d0', 'middle')
            x += w; k += 1
        y += alto + tam * 3.7
    if len(orden) > len(top): l.texto(x0 + ancho / 2, y + tam * .3, t['otros'].format(len(orden) - len(top)), tam * .92, 'c', '#aab0d0', 'middle'); y += tam * 1.2
    return y

def constelaciones(l, d, t, x0, y0, ancho, alto, tam, u):
    g = collections.defaultdict(list)
    for n, r in d['repos'].items(): g[n.split('/')[0] if r['org'] else YO].append(r['n'])
    a = random.Random(12); puestos = []; grupos = sorted(g.items(), key=lambda k: (k[0] != YO, -len(k[1]), k[0]))
    rad = lambda k: u * (1.5 + 1.62 * math.sqrt(k))
    escala = min(1, math.sqrt(ancho * alto * .60 / sum(math.pi * rad(len(v)) ** 2 for _, v in grupos)))
    while True:
        puestos = []
        for n, v in grupos:
            r = rad(len(v)) * escala
            for i in range(2400):
                an = i * 2.399963; h = math.sqrt(i / 2400)
                x, y = x0 + ancho / 2 + math.cos(an) * h * ancho * .72, y0 + alto / 2 + math.sin(an) * h * alto * .72
                if x - r >= x0 and x + r <= x0 + ancho and y - r >= y0 and y + r <= y0 + alto and all(math.hypot(x - p[0], y - p[1]) > r + p[2] + u * .5 for p in puestos): puestos.append((x, y, r, n, sorted(v, reverse=True))); break
            else: break
        if len(puestos) == len(grupos): break
        escala *= .95
    k = 0
    for x, y, r, n, v in puestos:
        fase = a.random() * 6.28; pts = [(x, y, v[0])]
        for i, c in enumerate(v[1:], 1):
            h = math.sqrt((i + .5) / len(v)) * (r - u * .45); an = fase + i * 2.399963 + (a.random() - .5) * .5
            pts.append((x + math.cos(an) * h, y + math.sin(an) * h, c))
        for i in range(1, len(pts)):
            j = min(range(i), key=lambda j: math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]) + (0 if j else -u * .3)); p, q = pts[j], pts[i]
            z = f'x1="{f(p[0])}" y1="{f(p[1])}" x2="{f(q[0])}" y2="{f(q[1])}"'; mia = n == YO
            l.pon(f'<line {z} stroke="{"#ffb4a6" if mia else "#9db0ff"}" stroke-opacity=".5" stroke-width="1.1"/>')
            if k % 3 == 0: l.pon(f'<line {z} class="pulso" pathLength="1" style="animation-delay:{k * .37 % 9:.1f}s"/>')
            k += 1
        for i, (px, py, c) in enumerate(pts): l.estrella(px, py, u * min(.36, .115 + .024 * math.sqrt(c)), '#ffb4a6' if n == YO else '#fff' if i == 0 else '#a9c4ff', a.random() * 6)
    m = puestos[0]; l.texto(m[0], m[1] + m[2] + tam * 1.05, t['mia'], tam, 'c', '#ffb4a6', 'middle', ' stroke="#05050f" stroke-width="6" stroke-linejoin="round" paint-order="stroke"')

def cifras(l, pares, x0, y0, ancho, columnas, n, tam, salto, ancla):
    for i, (v, e) in enumerate(pares):
        x = x0 + (i % columnas + (.5 if ancla == 'middle' else 0)) * ancho / columnas; y = y0 + i // columnas * salto
        l.texto(x, y, v, n, 'n', '#fff', ancla); l.texto(x, y + tam * 1.35, e, tam, 'c', '#b9bdd6', ancla)

def dibuja(d, lengua, angosto):
    t = TEXTOS[lengua]; W = 420 if angosto else 1000; l = Lienzo(W); cuerpo = Lienzo(W)
    orgs = {n.split('/')[0] for n, r in d['repos'].items() if r['org']}; dias = sum(len(x) for x in d['dias'].values()); desde = min(a for a in d['dias'])
    pares = [(miles(d['commits'], t), t['commits']), (d['prs'], t['prs']), (len(d['repos']), t['repos']), (len(orgs), t['orgs']), (d['despliegues'], t['despliegues']), (dias, t['dias'])]
    if angosto:
        c = cuerpo; c.texto(24, 62, 'Juan Pescoran', 41, 'n', '#fff'); c.texto(24, 112, miles(d['total'], t), 34, 'n', '#ffb4a6'); c.texto(24, 138, f"{t['total']} {desde}", 19, 'c', '#dfe3f6')
        m = orbitas(c, d, t, 210, 356, 48, 80, 160, .92, -12, 15.5, .66)
        c.texto(396, 574, f"{fecha(m[1], t)}: {m[0]} {t['brillo']}", 17, 'c', '#ffb4a6', 'end'); c.pon(f'<path d="M{f(m[2]+m[4]*.8)} {f(m[3]+m[4]*1.6)}L{f(min(380, m[2]+34))} 556" stroke="#ffb4a6" stroke-opacity=".7" fill="none"/>')
        y = 616
        for linea in parte(t['orbitas'][0], 34) + parte(t['orbitas'][1], 34): c.texto(24, y, linea, 19, 'c', '#dfe3f6'); y += 27
        cifras(c, pares, 24, y + 36, 372, 2, 34, 18, 78, 'start'); y += 36 + 78 * 3 + 26
        c.texto(24, y, t['planetas'], 26, 'n', '#fff'); c.texto(24, y + 30, t['planetas2'], 18, 'c'); y = planetas(c, d, t, 16, y + 62, 388, 62, 18) + 44
        c.texto(24, y, t['grupos'], 26, 'n', '#fff'); y += 30
        for linea in parte(t['grupos2'], 36): c.texto(24, y, linea, 18, 'c'); y += 25
        constelaciones(c, d, t, 14, y + 4, 392, 400, 18, 22); H = y + 400 + 34
    else:
        c = cuerpo; c.texto(60, 104, 'Juan Pescoran', 60, 'n', '#fff'); c.pon(f'<text x="60" y="156" class="c" font-size="28" fill="#dfe3f6"><tspan class="n" fill="#ffb4a6" font-size="34">{miles(d["total"], t)}</tspan> {t["total"]} {desde}</text>')
        m = orbitas(c, d, t, 500, 474, 92, 206, 402, .55, -11, 22, 1)
        c.texto(940, 742, f"{fecha(m[1], t)}: {m[0]} {t['brillo']}", 23, 'c', '#ffb4a6', 'end'); c.pon(f'<path d="M{f(m[2]+m[4]*1.3)} {f(m[3]+m[4]*1.1)}L{f(max(m[2]+60, 800))} 718" stroke="#ffb4a6" stroke-opacity=".7" fill="none"/>')
        c.texto(60, 806, t['orbitas'][0], 27, 'c', '#dfe3f6'); c.texto(60, 842, t['van'].format(dias) + ' ' + t['orbitas'][1], 24, 'c', '#aab0d0')
        lar = [max(len(e) * 11.2, len(str(v)) * 27) for v, e in pares[:5]]; aire = (880 - sum(lar)) / 4; x = 60
        for (v, e), w in zip(pares, lar): cifras(c, [(v, e)], x, 938, 100, 1, 46, 23, 0, 'start'); x += w + aire
        y = 1070; c.texto(60, y, t['planetas'], 33, 'n', '#fff'); c.texto(60, y + 36, t['planetas2'], 23, 'c'); a = planetas(c, d, t, 44, y + 74, 430, 78, 23)
        c.texto(530, y, t['grupos'], 33, 'n', '#fff'); q = y + 36
        for linea in parte(t['grupos2'], 40): c.texto(530, q, linea, 23, 'c'); q += 31
        alto = max(430, a - q - 40); constelaciones(c, d, t, 510, q, 440, alto, 22, 27); H = max(a, q + alto + 30) + 34
    l.pon(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {f(H)}" width="{W}" height="{f(H)}" role="img"><title>{limpio(resumen(d, lengua))}</title><style>
@font-face{{font-family:T;src:url(data:font/woff2;base64,{b64("titulo.woff2")})}}@font-face{{font-family:C;src:url(data:font/woff2;base64,{b64("cuerpo.woff2")})}}
.n{{font-family:T,system-ui,sans-serif;letter-spacing:-.01em}}.c{{font-family:C,system-ui,sans-serif}}
.t{{animation:t 5.5s ease-in-out infinite}}@keyframes t{{50%{{opacity:.62}}}}
.pulso{{stroke:#fff;stroke-width:1.7;stroke-linecap:round;stroke-dasharray:.1 3;stroke-dashoffset:.12;animation:p 9s linear infinite}}@keyframes p{{0%{{stroke-dashoffset:.12}}14%,100%{{stroke-dashoffset:-1.05}}}}
.luz{{fill:none;stroke:#dfe8ff;stroke-opacity:.8;stroke-width:1.5;stroke-linecap:round;stroke-dasharray:.05 .95;animation:l 20s linear infinite}}@keyframes l{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
@media(prefers-reduced-motion:reduce){{.t{{animation:none}}.pulso,.nave,.luz{{display:none}}}}</style><defs>
<radialGradient id="ha"><stop stop-color="#7fa4ff" stop-opacity=".75"/><stop offset=".3" stop-color="#7fa4ff" stop-opacity=".28"/><stop offset=".62" stop-color="#7fa4ff" stop-opacity=".06"/><stop offset="1" stop-color="#7fa4ff" stop-opacity="0"/></radialGradient>
<radialGradient id="hb"><stop stop-color="#e6edff" stop-opacity=".8"/><stop offset=".3" stop-color="#c4d3ff" stop-opacity=".28"/><stop offset=".62" stop-color="#b9ccff" stop-opacity=".06"/><stop offset="1" stop-color="#b9ccff" stop-opacity="0"/></radialGradient>
<radialGradient id="hc"><stop stop-color="#ffa796" stop-opacity=".9"/><stop offset=".3" stop-color="#ff8a74" stop-opacity=".34"/><stop offset=".62" stop-color="#ff7c66" stop-opacity=".08"/><stop offset="1" stop-color="#ff7c66" stop-opacity="0"/></radialGradient>
<radialGradient id="neb"><stop stop-color="#1b2a66" stop-opacity=".5"/><stop offset="1" stop-color="#0a0f2a" stop-opacity="0"/></radialGradient>
<clipPath id="marco"><rect width="{W}" height="{f(H)}" rx="{16 if angosto else 24}"/></clipPath></defs><g clip-path="url(#marco)"><rect width="{W}" height="{f(H)}" fill="#03030a"/>
<ellipse cx="{W/2}" cy="{352 if angosto else 470}" rx="{W*.62}" ry="{250 if angosto else 360}" fill="url(#neb)"/><ellipse cx="{W*.8}" cy="{f(H*.8)}" rx="{W*.6}" ry="{f(H*.2)}" fill="url(#neb)" opacity=".7"/>''')
    polvo(l, H, 150 if angosto else 300, cuerpo.cajas); l.o += cuerpo.o; l.pon('</g></svg>')
    return '\n'.join(l.o)

def boton(texto, astro):
    """Una ventanita al mismo cielo, con su astro asomado: va como enlace debajo del dibujo."""
    W, H = 146, 46
    if astro == 'estrellas':
        l = Lienzo(W); p = [(11, 13, 1.5), (24, 9, 1.1), (20, 23, 2.3), (33, 20, 1.2), (12, 35, 1.2), (29, 35, 1.6)]
        for i, j in ((0, 2), (1, 2), (2, 3), (2, 4), (2, 5)): l.pon(f'<line x1="{p[i][0]}" y1="{p[i][1]}" x2="{p[j][0]}" y2="{p[j][1]}" stroke="#ffb4a6" stroke-opacity=".6" stroke-width=".9"/>')
        for x, y, r in p: l.pon(f'<circle cx="{x}" cy="{y}" r="{r*3.6:.1f}" fill="url(#h)"/><circle cx="{x}" cy="{y}" r="{r}" fill="#ffc9be"/>')
        dibujo = '\n'.join(l.o)
    else:
        q = 74 if astro == 'red' else 62; dibujo = f'<image href="data:image/webp;base64,{b64("planetas/boton-" + astro + ".webp")}" x="{9-q/2}" y="{25-q/2}" width="{q}" height="{q}"/>'
    a = random.Random(texto); polvo_ = ''.join(f'<circle cx="{40+a.random()*100:.1f}" cy="{a.random()*46:.1f}" r="{.3+a.random()*.5:.1f}" fill="#fff" opacity="{.2+a.random()*.35:.2f}"/>' for _ in range(9))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"><title>{limpio(texto)}</title><style>
@font-face{{font-family:T;src:url(data:font/woff2;base64,{b64("titulo.woff2")})}}
.luz{{fill:none;stroke:#dfe8ff;stroke-width:1.3;stroke-linecap:round;stroke-dasharray:.09 .91;animation:l 9s linear infinite}}@keyframes l{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
@media(prefers-reduced-motion:reduce){{.luz{{display:none}}}}</style><defs>
<linearGradient id="f" x2="1"><stop stop-color="#0b1230"/><stop offset="1" stop-color="#05060f"/></linearGradient><radialGradient id="h"><stop stop-color="#ff9a88" stop-opacity=".7"/><stop offset="1" stop-color="#ff7c66" stop-opacity="0"/></radialGradient>
<clipPath id="b"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="22"/></clipPath></defs>
<g clip-path="url(#b)"><rect width="{W}" height="{H}" fill="url(#f)"/>{polvo_}{dibujo}</g>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="22" fill="none" stroke="#5a69a8" stroke-opacity=".75"/><rect class="luz" x="1" y="1" width="{W-2}" height="{H-2}" rx="22" pathLength="1"/>
<text x="44" y="28.4" font-family="T,system-ui,sans-serif" font-size="15" fill="#fff">{limpio(texto)}</text></svg>'''

def parte(t, n):
    o = ['']
    for p in t.split():
        if len(o[-1]) + len(p) + 1 > n and o[-1]: o.append('')
        o[-1] = (o[-1] + ' ' + p).strip()
    return o

def resumen(d, lengua):
    """Lo mismo que se ve, en palabras: va como texto alternativo."""
    t = TEXTOS[lengua]; orgs = {n.split('/')[0] for n, r in d['repos'].items() if r['org']}; c = collections.Counter()
    for r in d['repos'].values():
        if r['lengua']: c[r['lengua']] += r['n']
    return (f"Juan Pescoran. {d['total']} {t['total']} {min(d['dias'])}: {d['commits']} {t['commits']}, {d['prs']} {t['prs']}, {len(d['repos'])} {t['repos']}, {len(orgs)} {t['orgs']}, {d['despliegues']} {t['despliegues']}. "
            + ', '.join(f'{n} {v}' for n, v in c.most_common(7)) + '.')

def main():
    p = argparse.ArgumentParser(); p.add_argument('--datos'); p.add_argument('--guardar'); p.add_argument('--salida', default=str(RAIZ)); o = p.parse_args()
    d = json.loads(pathlib.Path(o.datos).read_text(encoding='utf-8')) if o.datos else datos()
    if o.guardar: pathlib.Path(o.guardar).write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
    if not (d['total'] and d['repos'] and d['dias']): sys.exit('Faltan datos: no dibujo nada y se queda el cielo de ayer.')
    salida = pathlib.Path(o.salida); (salida / 'cielo').mkdir(parents=True, exist_ok=True)
    for lengua, md in (('es', 'README.md'), ('en', 'EN.md')):
        for angosto in (False, True):
            s = dibuja(d, lengua, angosto); xml.dom.minidom.parseString(s.encode())
            (salida / 'cielo' / f"{lengua}{'-celular' if angosto else ''}.svg").write_text(s + f"\n<!-- {d['hoy']} -->\n", encoding='utf-8')
        (salida / 'cielo' / 'botones').mkdir(exist_ok=True)
        for nombre, texto, astro in TEXTOS[lengua]['botones']: (salida / 'cielo' / 'botones' / f'{lengua}-{nombre}.svg').write_text(boton(texto, astro), encoding='utf-8')
        ruta = salida / md
        if ruta.exists():
            alt = resumen(d, lengua).replace('"', '&quot;')
            ruta.write_text(re.sub(r'(<img [^>]*src="cielo/' + lengua + r'\.svg"[^>]*alt=")[^"]*', lambda m: m[1] + alt, ruta.read_text(encoding='utf-8')), encoding='utf-8')
    print(resumen(d, 'es'))

if __name__ == '__main__': main()
