# -*- coding: utf-8 -*-
"""
TOLETUM · paso 2: pasa el plano urbanístico (plano.json) al juego.

  * index.html  → TOL: rejilla de colisión, bases, puestos de mercado y escondites
  * js/tol3d.js → D: ciudad para el 3D (casas, castillos, catedral, fuentes, jardines,
                  árboles y barrios, para pintar cada barrio con su estilo)
  * img/tol/mapa.webp y mapa_s.webp → plano en 2D (si el aparato no puede mostrar el 3D)

La colisión se calcula a partir de las mismas celdas de 8 px que dibuja el 3D, así lo que
se ve y lo que bloquea coinciden. Después se comprueba con la misma regla que usa el juego
(tolFree) que el personaje puede llegar a todas partes; los huecos donde no cabe se cierran.

Uso:  python3 toletum/plano.py && python3 toletum/integrar.py
"""
import base64, json, math, os, re, random
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
P = json.load(open(os.path.join(AQUI, 'plano.json')))
W, H, C, GW, GH = P['W'], P['H'], P['C'], P['gw'], P['gh']
FUERA, CALLE, PLAZA, EDIF, ESPECIAL, JARDIN, PATIO, PASADIZO, BASE, FUENTE, MURO = range(11)
T = np.frombuffer(base64.b64decode(P['tipos_b64']), dtype=np.uint8).reshape(GH, GW)
BAR4 = np.frombuffer(base64.b64decode(P['barrios_b64']), dtype=np.uint8).reshape(GH, GW)
DW, DH, CS = GW // 2, GH // 2, 8
def esp(p): return (W - p[0], H - p[1])

# ---------------------------------------------------------------- ciudad a 8 px
D = np.zeros((DH, DW), dtype=np.uint8)
for y in range(DH):
    for x in range(DW):
        s = T[2 * y:2 * y + 2, 2 * x:2 * x + 2]
        piedra = np.isin(s, [ESPECIAL, MURO]).sum(); casa = (s == EDIF).sum()
        if (s == FUENTE).any(): D[y, x] = 1
        elif piedra + casa >= 3: D[y, x] = 4 if piedra >= casa else 3
        elif (s == JARDIN).sum() >= 2: D[y, x] = 2
BAR = BAR4[::2, ::2].copy()

# árboles: cipreses en el claustro del monasterio, naranjos en el patio del alcázar y en los patios
ARBOLES = []
ALC = (1500, 120, 1760, 330)
X0, Y0, X1, Y1 = W - ALC[2], H - ALC[3], W - ALC[0], H - ALC[1]          # monasterio
for k in range(5):
    x = X0 + 78 + k * (X1 - X0 - 156) / 4
    ARBOLES += [(x, Y0 + 62, 1), (x, Y1 - 62, 1)]
for (x, y) in [(ALC[0] + 78, ALC[1] + 66), (ALC[2] - 78, ALC[1] + 66), (ALC[0] + 78, ALC[3] - 66), (ALC[2] - 78, ALC[3] - 66)]:
    ARBOLES.append((x, y, 0))
for (cx, cy) in P['patios']:
    ARBOLES.append((cx, cy, 0 if BAR4[cy // C, cx // C] in (5, 6, 8) else 1))
ARBOLES = [a for a in ARBOLES]  # el plano ya es simétrico; añadimos la pareja de cada árbol suelto
pares = []
for (x, y, t) in ARBOLES:
    m = (W - x, H - y)
    if not any(abs(m[0] - a[0]) < 4 and abs(m[1] - a[1]) < 4 for a in ARBOLES):
        pares.append((m[0], m[1], t))
ARBOLES += pares
ARBOLES = [(int(x) // CS * CS + 4, int(y) // CS * CS + 4, t) for x, y, t in ARBOLES]   # al centro de su celda
ARB = set()
for (x, y, t) in ARBOLES: ARB.add((y // CS, x // CS)); ARB.add((DH - 1 - y // CS, DW - 1 - x // CS))

# puestos de mercado (mercado y artesanos)
M = (1250, 420)
PUESTOS = [(M[0] - 40, M[1] - 42, 0), (M[0] + 42, M[1] + 40, 2)]
PUESTOS += [(W - x, H - y, (o + 2) % 4) for x, y, o in PUESTOS]

def rejilla_tol(D):
    R = np.repeat(np.repeat(np.isin(D, [0, 2]), 2, axis=0), 2, axis=1).astype(np.uint8)
    for (yy, xx) in ARB: R[2 * yy:2 * yy + 2, 2 * xx:2 * xx + 2] = 0
    return R

def con_puestos(R):
    R = R.copy()
    for sx, sy, o in PUESTOS:
        hw, hh = (14, 24) if o % 2 else (24, 14)
        R[max(0, (sy - hh) // C):(sy + hh) // C + 1, max(0, (sx - hw) // C):(sx + hw) // C + 1] = 0
    return R

# ---------------------------------------------------------------- ¿llega el personaje? (misma regla que tolFree del juego)
RAD = 14 * .35
def libre(R, x, y):
    for dx, dy in ((0, 0), (-RAD, -RAD), (RAD, -RAD), (-RAD, RAD), (RAD, RAD), (0, -RAD), (0, RAD), (-RAD, 0), (RAD, 0)):
        cx, cy = int((x + dx) // C), int((y + dy) // C)
        if not (0 <= cx < GW and 0 <= cy < GH) or not R[cy, cx]: return False
    return True

def alcance(R, desde):
    """Centros de celda (pasos de 4 px) a los que puede llegar el personaje."""
    vis = np.zeros((GH, GW), dtype=bool)
    sx, sy = desde[0] // C, desde[1] // C
    q = deque([(sy, sx)]); vis[sy, sx] = True
    while q:
        y, x = q.popleft()
        for y2, x2 in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= y2 < GH and 0 <= x2 < GW and not vis[y2, x2] and libre(R, x2 * C + 2, y2 * C + 2):
                vis[y2, x2] = True; q.append((y2, x2))
    return vis

base_az = P['bases']['azul']; INI = (base_az['x'] + base_az['w'] // 2, base_az['y'] + base_az['h'] // 2)
for vuelta in range(6):
    R = con_puestos(rejilla_tol(D))
    vis = alcance(R, INI)
    # celdas que pisa el cuerpo del personaje desde algún punto alcanzable
    cub = vis.copy()
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            cub |= np.roll(np.roll(vis, dy, 0), dx, 1)
    cub &= cub[::-1, ::-1]   # el redondeo de tolFree no es simétrico: se cierra un hueco si falla en cualquiera de las dos mitades
    abiertas = np.isin(D, [0, 2])
    cerrar = 0
    for y in range(DH):
        for x in range(DW):
            if abiertas[y, x] and (y, x) not in ARB and not cub[2 * y:2 * y + 2, 2 * x:2 * x + 2].any():
                D[y, x] = 3; cerrar += 1
    print(f'vuelta {vuelta}: huecos inalcanzables cerrados = {cerrar}')
    if not cerrar: break

R = rejilla_tol(D)          # rejilla que va al juego (los puestos los recorta el propio juego)
RP = con_puestos(R)
assert (D == D[::-1, ::-1]).all(), 'la ciudad ha perdido la simetría'

# ---------------------------------------------------------------- escondites (matorrales donde meterse)
NODOS = {'J': ((600, 320), 62), 'E': ((330, 600), 58), 'Q': ((760, 600), 64), 'T': ((470, 840), 44), 'K': ((1080, 260), 46),
         'R': ((1360, 140), 36), 'P': ((960, 110), 48), 'A': ((1560, 300), 54), 'M': ((1250, 420), 74)}
ESCONDITES = []
def cabe(x, y, r):
    return all(libre(RP, x + math.cos(a) * r * .55, y + math.sin(a) * r * .55) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)) and libre(RP, x, y)
cands = [(960 - 165, 640, 30), (960, 640 - 125, 26)]
for n, ((x, y), r) in NODOS.items():
    a = math.atan2(y - 640, x - 960) + .7
    cands.append((x + math.cos(a) * r * .5, y + math.sin(a) * r * .5, 22 + (r > 55) * 6))
for (x, y, r) in cands:
    for rr in (r, r - 4, r - 8):
        ok = False
        for dx, dy in ((0, 0), (8, 0), (-8, 0), (0, 8), (0, -8), (12, 12), (-12, -12)):
            if cabe(x + dx, y + dy, rr):
                ESCONDITES.append([int(x + dx), int(y + dy), int(rr)]); ok = True; break
        if ok: break
ESCONDITES += [[W - x, H - y, r] for x, y, r in ESCONDITES]

# ---------------------------------------------------------------- comprobaciones finales
vis = alcance(RP, INI)
def dist(desde):
    Dm = -np.ones((GH, GW), dtype=np.int32); sx, sy = desde[0] // C, desde[1] // C
    q = deque([(sy, sx)]); Dm[sy, sx] = 0
    while q:
        y, x = q.popleft()
        for y2, x2 in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= y2 < GH and 0 <= x2 < GW and Dm[y2, x2] < 0 and libre(RP, x2 * C + 2, y2 * C + 2):
                Dm[y2, x2] = Dm[y, x] + 1; q.append((y2, x2))
    return Dm
ROJ = esp(INI)
da, dr = dist(INI), dist(ROJ)
cat = (960, 640 - 140)
res = {
    'celdas_transitables': int(R.sum()), 'porcentaje': round(float(R.mean()) * 100, 1),
    'rojo_alcanzable_desde_azul': bool(vis[ROJ[1] // C, ROJ[0] // C]),
    'azul_a_catedral': int(da[cat[1] // C, cat[0] // C]) * C, 'rojo_a_catedral': int(dr[(H - cat[1]) // C, (W - cat[0]) // C]) * C,
    'entre_bases': int(da[ROJ[1] // C, ROJ[0] // C]) * C,
    'arboles': len(ARBOLES), 'puestos': len(PUESTOS), 'escondites': len(ESCONDITES),
    'escondites_alcanzables': sum(bool(vis[int(y) // C, int(x) // C]) for x, y, r in ESCONDITES),
}
print(json.dumps(res, ensure_ascii=False, indent=1))
assert res['rojo_alcanzable_desde_azul'] and res['azul_a_catedral'] == res['rojo_a_catedral']

# ---------------------------------------------------------------- escribir en js/tol3d.js
t3p = os.path.join(RAIZ, 'js', 'tol3d.js'); t3 = open(t3p, encoding='utf-8').read().split('\n')
assert t3[2].startswith('const D=')
Dold = json.loads(t3[2][len('const D='):].rstrip(';'))
Dnew = {'cs': CS, 'gw': DW, 'gh': DH, 'code': base64.b64encode(D.tobytes()).decode(),
        'bar': base64.b64encode(BAR.tobytes()).decode(),
        'trees': [[int(x), int(y), int(t)] for x, y, t in ARBOLES], 'col': Dold['col'], 'cw': Dold['cw'], 'ch': Dold['ch']}
t3[2] = 'const D=' + json.dumps(Dnew, separators=(',', ':')) + ';'
open(t3p, 'w', encoding='utf-8').write('\n'.join(t3))

# ---------------------------------------------------------------- escribir en index.html
ip = os.path.join(RAIZ, 'index.html'); s = open(ip, encoding='utf-8').read()
bits = np.packbits(R.ravel()).tobytes()
s, n1 = re.subn(r"(const TOL=\(\(\)=>\{const W=1920,Hh=1280,C=4,gw=480,gh=320,raw=atob\(')[^']*('\))", lambda m: m.group(1) + base64.b64encode(bits).decode() + m.group(2), s)
b = P['bases']
s, n2 = re.subn(r"const bases=\{azul:\{[^}]*\},rojo:\{[^}]*\}\};", "const bases={azul:{x:%d,y:%d,w:%d,h:%d},rojo:{x:%d,y:%d,w:%d,h:%d}};" % (
    b['azul']['x'], b['azul']['y'], b['azul']['w'], b['azul']['h'], b['rojo']['x'], b['rojo']['y'], b['rojo']['w'], b['rojo']['h']), s)
s, n3 = re.subn(r"const stalls=\[[^;]*\];", "const stalls=" + json.dumps([[int(x), int(y), int(o)] for x, y, o in PUESTOS]).replace(' ', '') + ";", s)
s, n4 = re.subn(r"hide:\[\[[^;]*?\]\]\};\}\)\(\);", "hide:" + json.dumps(ESCONDITES).replace(' ', '') + "};})();", s)
assert (n1, n2, n3, n4) == (1, 1, 1, 1), (n1, n2, n3, n4)
open(ip, 'w', encoding='utf-8').write(s)

# ---------------------------------------------------------------- plano 2D del juego (mismo estilo que el 3D)
S = 2
def masc(cond, blur=1.0):
    m = Image.fromarray((cond * 255).astype(np.uint8)).resize((W * S, H * S), Image.BILINEAR)
    return m.filter(ImageFilter.GaussianBlur(S * blur)).point(lambda v: 255 if v > 127 else 0)
img = Image.new('RGB', (W * S, H * S), '#ecd3a0')
plz = np.isin(T, [PLAZA, BASE]) & np.repeat(np.repeat(np.isin(D, [0, 2]), 2, 0), 2, 1)
img.paste(Image.new('RGB', img.size, '#f5e2b6'), mask=masc(plz))
img.paste(Image.new('RGB', img.size, '#78a843'), mask=masc(np.repeat(np.repeat(D == 2, 2, 0), 2, 1)))
solido = np.repeat(np.repeat(np.isin(D, [3, 4]), 2, 0), 2, 1)
sm = masc(solido); sb = Image.new('L', img.size, 0); sb.paste(sm, (7 * S, 9 * S))
img.paste(Image.new('RGB', img.size, '#7a5530'), mask=sb.filter(ImageFilter.GaussianBlur(3 * S)).point(lambda v: int(v * .42)))
PAL = {5: [('#f6eedb', '#e2d5b8'), ('#efe3c6', '#d9c8a4')], 6: [('#f3e6c9', '#dccaa4'), ('#f6efe0', '#e2d6bd')],
       7: [('#b0603a', '#8f4b2c'), ('#a8704a', '#875737')]}
CRI = [('#d2643a', '#b24f2b'), ('#dc7446', '#bd5a32'), ('#c9592f', '#a84724'), ('#e08452', '#c0663c')]
tej = Image.new('RGB', img.size, '#d2643a'); dt = ImageDraw.Draw(tej)
for i, so in enumerate(P['solares']):
    x0, y0, x1, y1 = so['r']; bid = int(BAR4[min(GH - 1, (y0 + y1) // 2 // C), min(GW - 1, (x0 + x1) // 2 // C)])
    c1, c2 = PAL.get(bid, CRI)[(i * 7 + bid) % len(PAL.get(bid, CRI))]
    dt.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], fill=c1)
    if bid not in (5, 6):
        if (x1 - x0) >= (y1 - y0): dt.rectangle([x0 * S, (y0 + y1) / 2 * S, x1 * S, y1 * S], fill=c2)
        else: dt.rectangle([(x0 + x1) / 2 * S, y0 * S, x1 * S, y1 * S], fill=c2)
    dt.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], outline='#8e3f22' if bid not in (5, 6) else '#c9b48a', width=1)
img.paste(tej, mask=masc(np.repeat(np.repeat(D == 3, 2, 0), 2, 1)))
img.paste(Image.new('RGB', img.size, '#d9a95c'), mask=masc(np.repeat(np.repeat(D == 4, 2, 0), 2, 1)))
d2 = ImageDraw.Draw(img)
vistas = set()
for y, x in zip(*np.nonzero(D == 1)):
    if (y, x) in vistas: continue
    grupo, q = [], [(y, x)]; vistas.add((y, x))
    while q:
        a2, b2 = q.pop(); grupo.append((a2, b2))
        for c2 in ((a2 + 1, b2), (a2 - 1, b2), (a2, b2 + 1), (a2, b2 - 1)):
            if 0 <= c2[0] < DH and 0 <= c2[1] < DW and D[c2] == 1 and c2 not in vistas: vistas.add(c2); q.append(c2)
    cx = (sum(g[1] for g in grupo) / len(grupo) * CS + 4) * S; cy = (sum(g[0] for g in grupo) / len(grupo) * CS + 4) * S
    d2.ellipse([cx - 9 * S, cy - 9 * S, cx + 9 * S, cy + 9 * S], fill='#e6c58a'); d2.ellipse([cx - 6 * S, cy - 6 * S, cx + 6 * S, cy + 6 * S], fill='#3cbcd0')
for x, y, t in ARBOLES:
    r = 9 if t else 12
    d2.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill='#2c5a2a' if t else '#4f8a33')
for x, y, o in PUESTOS:
    hw, hh = (12, 22) if o % 2 else (22, 12)
    d2.rectangle([(x - hw) * S, (y - hh) * S, (x + hw) * S, (y + hh) * S], fill='#c0392b')
    for k in range(-hw, hw, 8): d2.rectangle([(x + k) * S, (y - hh) * S, (x + k + 4) * S, (y + hh) * S], fill='#f3e9d2')
img.save(os.path.join(RAIZ, 'img', 'tol', 'mapa.webp'), quality=82)
img.resize((W, H), Image.LANCZOS).save(os.path.join(RAIZ, 'img', 'tol', 'mapa_s.webp'), quality=80)
print('listo: index.html, js/tol3d.js e img/tol/mapa*.webp actualizados')
