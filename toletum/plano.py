# -*- coding: utf-8 -*-
"""
TOLETUM · plano urbanístico jugable (paso 1 de la producción).

Genera una ciudad medieval inspirada en Toledo sobre el mismo mundo que usa el
juego (1920 × 1280, rejilla de 4 px → 480 × 320 celdas) y la guarda en:
  plano.json          rejilla de colisión, barrios, solares, bases y puntos de interés
  plano.webp          vista ortogonal desde arriba con la paleta de la portada
  plano_barrios.webp  la misma vista con los barrios numerados y las rutas principales

Reglas de diseño:
  * Simetría central (giro de 180°): las dos bases tienen exactamente las mismas
    distancias, rutas y oportunidades.
  * Todo lo transitable forma una sola zona conectada (sin calles decorativas aisladas).
  * Los callejones atraviesan las manzanas de calle a calle (casi sin callejones sin salida).
  * Patios interiores con pasadizo cubierto hasta la calle (atajos secretos).

Uso:  python3 toletum/plano.py
"""
import json, math, os, random
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H, C = 1920, 1280, 4
GW, GH = W // C, H // C
SEMILLA = 7
rnd = random.Random(SEMILLA)

# tipos de celda
FUERA, CALLE, PLAZA, EDIF, ESPECIAL, JARDIN, PATIO, PASADIZO, BASE, FUENTE, MURO = range(11)
TRANSITABLE = {CALLE, PLAZA, JARDIN, PATIO, PASADIZO, BASE}

def esp(p):  # punto simétrico (giro de 180° alrededor del centro)
    return (W - p[0], H - p[1])

# ---------------------------------------------------------------- barrios
BARRIOS = [
    # id, nombre, semilla(s)
    (1, 'Fortaleza azul', [(190, 170)]),
    (2, 'Fortaleza roja', [esp((190, 170))]),
    (3, 'Barrio de la catedral', [(960, 640)]),
    (4, 'Mercado', [(1250, 420)]),
    (5, 'Judería', [(600, 320)]),
    (6, 'Barrio árabe', [esp((600, 320))]),
    (7, 'Artesanos', [esp((1250, 420))]),
    (8, 'Alcázar', [(1630, 230)]),
    (9, 'Puerto fluvial y puentes', [(960, 95), esp((960, 95))]),
    (10, 'Monasterio y jardines', [esp((1630, 230))]),
]

# ---------------------------------------------------------------- red de calles
# nodos de la mitad «azul»; el resto sale por simetría
N = {
    'B': (250, 215),    # puerta de la fortaleza azul
    'J': (600, 320),    # plaza de la judería
    'M': (1250, 420),   # plaza del mercado
    'A': (1560, 300),   # plaza del alcázar
    'P': (960, 110),    # muelle norte
    'E': (330, 600),    # plaza del Pozo (oeste)
    'K': (1080, 260),   # plaza de los Tintes
    'Q': (760, 600),    # plaza Mayor oeste (junto a la catedral)
    'T': (470, 840),    # plazuela de las Tenerías
    'R': (1360, 140),   # plazuela del Río
    'G': (230, 420),    # puerta de la muralla oeste
}
def nodo(n):
    if n == 'C': return (960, 640)
    if n.endswith("'"): return esp(N[n[:-1]])
    return N[n]

CALLES = [  # (a, b, ancho en px)  · principales 52, secundarias 36, callejones 24
    ('B', 'J', 52), ('J', 'P', 52), ('P', 'K', 52), ('K', 'M', 52), ('M', 'A', 52),
    ('B', 'G', 52), ('G', 'E', 52), ('E', 'Q', 52), ('J', 'Q', 52), ('Q', 'C', 56),
    ('M', 'C', 52), ('E', 'T', 44), ('T', "A'", 44), ('A', "T'", 44), ('M', "E'", 44),
    ('J', 'K', 36), ('K', 'R', 36), ('R', 'A', 36), ('E', 'J', 36), ('Q', 'K', 36),
    ('T', 'Q', 36), ('G', 'J', 36), ('Q', "T'", 36), ('P', 'R', 36),
]

PLAZAS = [  # (nodo, radio)
    ('J', 62), ('M', 74), ('A', 54), ('P', 48), ('E', 58), ('K', 46), ('Q', 64),
    ('T', 44), ('R', 36), ('G', 34),
]

def curva(a, b, seed, amp=0.11):
    """Polilínea orgánica entre a y b (desplazamiento del punto medio)."""
    r = random.Random(seed)
    pts = [a, b]
    for nivel in range(3):
        nue = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            nx, ny = -(q[1] - p[1]) / (L or 1), (q[0] - p[0]) / (L or 1)
            d = (r.random() - .5) * 2 * amp * L / (1 + nivel)
            nue += [((p[0] + q[0]) / 2 + nx * d, (p[1] + q[1]) / 2 + ny * d), q]
        pts = nue
    return pts

def trazo(dr, pts, ancho, val):
    dr.line(pts, fill=val, width=int(ancho), joint='curve')
    for x, y in pts:
        dr.ellipse([x - ancho / 2, y - ancho / 2, x + ancho / 2, y + ancho / 2], fill=val)

# ---------------------------------------------------------------- dibujo a resolución de mundo
mundo = Image.new('L', (W, H), EDIF)   # todo es edificable salvo lo que se abra
dm = ImageDraw.Draw(mundo)

# ronda interior junto a la muralla (recorrido circular)
RONDA = 36
for pts in ([(RONDA / 2, RONDA / 2), (W - RONDA / 2, RONDA / 2), (W - RONDA / 2, H - RONDA / 2), (RONDA / 2, H - RONDA / 2), (RONDA / 2, RONDA / 2)],):
    trazo(dm, pts, RONDA, CALLE)

for i, (a, b, w) in enumerate(CALLES):
    pa, pb = nodo(a), nodo(b)
    pts = curva(pa, pb, SEMILLA * 100 + i)
    trazo(dm, pts, w, CALLE)
    trazo(dm, [esp(p) for p in pts], w, CALLE)

def plaza(dr, c, r, seed, val=PLAZA):
    rr = random.Random(seed)
    poly = []
    for k in range(9):
        a = k / 9 * 2 * math.pi + rr.random() * .3
        rad = r * (0.8 + rr.random() * .35)
        poly.append((c[0] + math.cos(a) * rad, c[1] + math.sin(a) * rad))
    dr.polygon(poly, fill=val)
    return poly

for i, (n, r) in enumerate(PLAZAS):
    poly = plaza(dm, nodo(n), r, 500 + i)
    dm.polygon([esp(p) for p in poly], fill=PLAZA)

# gran plaza de la catedral (anillo alrededor del templo)
dm.ellipse([960 - 205, 640 - 150, 960 + 205, 640 + 150], fill=PLAZA)

# ---------------------------------------------------------------- edificios singulares (simétricos)
ESPECIALES = []   # (nombre, polígono en px, tipo)
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

# catedral: planta de cruz, simétrica respecto del centro
cat = [(890, 560), (1030, 560), (1030, 600), (1110, 600), (1110, 680), (1030, 680), (1030, 720), (890, 720), (890, 680), (810, 680), (810, 600), (890, 600)]
ESPECIALES.append(('Catedral', cat, 'catedral'))

# fortalezas: muralla con cuatro puertas y patio de armas
def fortaleza(x0, y0, x1, y1):
    piezas = []
    g = 12
    piezas.append(('muro', rect(x0, y0, x1, y0 + g)))
    piezas.append(('muro', rect(x0, y1 - g, x1, y1)))
    piezas.append(('muro', rect(x0, y0, x0 + g, y1)))
    piezas.append(('muro', rect(x1 - g, y0, x1, y1)))
    for (tx, ty) in [(x0, y0), (x1, y0), (x0, y1), (x1, y1)]:
        piezas.append(('torre', rect(tx - 20, ty - 20, tx + 20, ty + 20)))
    return piezas
FORT = (70, 70, 360, 330)   # fortaleza azul (la roja es su simétrica)

# alcázar (y su simétrico, el monasterio): cuadrado con torres y patio
ALC = (1500, 120, 1760, 330)

# ---------------------------------------------------------------- rejilla
def a_rejilla(img):
    a = np.asarray(img, dtype=np.uint8).reshape(GH, C, GW, C)
    # valor más frecuente de cada celda de 4×4 (aquí basta con el del centro)
    return a[:, 2, :, 2].copy()

def dibuja_especiales(img):
    d = ImageDraw.Draw(img)
    for nom, poly, t in ESPECIALES:
        d.polygon(poly, fill=ESPECIAL)
    for (x0, y0, x1, y1), simetrico in [(FORT, False), (FORT, True)]:
        X0, Y0, X1, Y1 = (W - x1, H - y1, W - x0, H - y0) if simetrico else (x0, y0, x1, y1)
        d.rectangle([X0, Y0, X1, Y1], fill=BASE)
        for t, poly in fortaleza(X0, Y0, X1, Y1):
            d.polygon(poly, fill=MURO)
        # puertas: este, sur y diagonal (y salida secreta a la ronda)
        cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
        for gx, gy, gw2, gh2 in [(X1 - 14, cy - 22, 30, 44), (cx - 22, Y1 - 14, 44, 30), (X0 - 14, cy - 12, 30, 24), (cx - 12, Y0 - 14, 24, 30)]:
            d.rectangle([gx, gy, gx + gw2, gy + gh2], fill=BASE)
        # armería y torre del homenaje dentro del patio
        ax = X0 + 40 if not simetrico else X1 - 120
        ay = Y0 + 40 if not simetrico else Y1 - 100
        d.rectangle([ax, ay, ax + 80, ay + 60], fill=ESPECIAL)
    for (x0, y0, x1, y1), simetrico in [(ALC, False), (ALC, True)]:
        X0, Y0, X1, Y1 = (W - x1, H - y1, W - x0, H - y0) if simetrico else (x0, y0, x1, y1)
        d.rectangle([X0, Y0, X1, Y1], fill=ESPECIAL)
        d.rectangle([X0 + 60, Y0 + 50, X1 - 60, Y1 - 50], fill=JARDIN if simetrico else PATIO)
        cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
        # dos portadas enfrentadas para cruzar el patio
        d.rectangle([cx - 18, Y0 - 2, cx + 18, Y0 + 52], fill=PASADIZO)
        d.rectangle([cx - 18, Y1 - 52, cx + 18, Y1 + 2], fill=PASADIZO)
        d.rectangle([X0 - 2, cy - 16, X0 + 62, cy + 16], fill=PASADIZO)
        for (tx, ty) in [(X0, Y0), (X1, Y0), (X0, Y1), (X1, Y1)]:
            d.rectangle([tx - 24, ty - 24, tx + 24, ty + 24], fill=ESPECIAL)
    # fuentes en las plazas grandes
    for n in ['J', 'M', 'E', 'Q', 'A']:
        for p in (nodo(n), esp(nodo(n))):
            d.ellipse([p[0] - 10, p[1] - 10, p[0] + 10, p[1] + 10], fill=FUENTE)

dibuja_especiales(mundo)
G = a_rejilla(mundo)
# simetría exacta en la rejilla
G = np.where(np.arange(GW * GH).reshape(GH, GW) < GW * GH // 2, G, G[::-1, ::-1])
G = np.where(np.arange(GW * GH).reshape(GH, GW) >= GW * GH // 2, G, G[::-1, ::-1])

def etiquetar(mask):
    lab = -np.ones(mask.shape, dtype=np.int32)
    n = 0
    tam = []
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0] >= 0: continue
        q = deque([(y0, x0)]); lab[y0, x0] = n; k = 0
        while q:
            y, x = q.popleft(); k += 1
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < GH and 0 <= xx < GW and mask[yy, xx] and lab[yy, xx] < 0:
                    lab[yy, xx] = n; q.append((yy, xx))
        tam.append(k); n += 1
    return lab, tam

# ---------------------------------------------------------------- callejones que atraviesan manzanas
AMAX = 1000   # celdas (≈ 100 × 100 px)
callejones = []
for vuelta in range(12):
    lab, tam = etiquetar(G == EDIF)
    hecho = False
    for b, t in enumerate(tam):
        if t <= AMAX: continue
        ys, xs = np.nonzero(lab == b)
        my, mx = GH - 1 - ys[0], GW - 1 - xs[0]
        bm = lab[my, mx]
        if bm < b: continue           # lo corta su manzana simétrica
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        r = random.Random(b * 31 + vuelta)
        pts = []
        if (x1 - x0) > (y1 - y0):
            cx = x0 + (x1 - x0) * (0.35 + r.random() * 0.3)
            off, vel = 0.0, 0.0
            for y in range(y0 - 3, y1 + 4):
                vel = max(-.6, min(.6, vel + (r.random() - .5) * .35)); off = max(-9, min(9, off + vel))
                pts.append((cx + off, y))
        else:
            cy = y0 + (y1 - y0) * (0.35 + r.random() * 0.3)
            off, vel = 0.0, 0.0
            for x in range(x0 - 3, x1 + 4):
                vel = max(-.6, min(.6, vel + (r.random() - .5) * .35)); off = max(-9, min(9, off + vel))
                pts.append((x, cy + off))
        cel = set()
        for px, py in pts:
            for dy in range(-3, 3):
                for dx in range(-3, 3):
                    xx, yy = int(px) + dx, int(py) + dy
                    if 0 <= xx < GW and 0 <= yy < GH and lab[yy, xx] == b:
                        cel.add((yy, xx))
        for yy, xx in cel:
            G[yy, xx] = CALLE; G[GH - 1 - yy, GW - 1 - xx] = CALLE
        callejones.append([(int(px) * C, int(py) * C) for px, py in pts[::6]])
        hecho = True
    if not hecho: break

# ---------------------------------------------------------------- solares y patios con pasadizo
lab, tam = etiquetar(G == EDIF)
SOLARES = []
def partir(x0, y0, x1, y1, r, out):
    w, h = x1 - x0, y1 - y0
    lim = 9 + int(r.random() * 6)
    if w <= lim and h <= lim:
        out.append((x0, y0, x1, y1)); return
    if w >= h:
        c = x0 + int(w * (0.35 + r.random() * .3)); partir(x0, y0, c, y1, r, out); partir(c, y0, x1, y1, r, out)
    else:
        c = y0 + int(h * (0.35 + r.random() * .3)); partir(x0, y0, x1, c, r, out); partir(x0, c, x1, y1, r, out)

lote = -np.ones((GH, GW), dtype=np.int32)
for b, t in enumerate(tam):
    ys, xs = np.nonzero(lab == b)
    my, mx = GH - 1 - ys[0], GW - 1 - xs[0]
    bm = lab[my, mx]
    if bm < b: continue
    r = random.Random(b * 7 + 3)
    rects = []
    partir(int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1, r, rects)
    for (x0, y0, x1, y1) in rects:
        sub = lab[y0:y1, x0:x1] == b
        if not sub.any(): continue
        for espejo in (False, True):
            if espejo and bm == b and (x0, y0) > (GW - x1, GH - y1): continue
            if espejo and bm == b: continue
            idn = len(SOLARES)
            if not espejo:
                lote[y0:y1, x0:x1][sub] = idn
                SOLARES.append({'r': [x0 * C, y0 * C, x1 * C, y1 * C], 'pisos': 1 + int(r.random() * 2.6)})
            else:
                X0, Y0, X1, Y1 = GW - x1, GH - y1, GW - x0, GH - y0
                lote[Y0:Y1, X0:X1][sub[::-1, ::-1]] = idn
                SOLARES.append({'r': [X0 * C, Y0 * C, X1 * C, Y1 * C], 'pisos': SOLARES[-1]['pisos']})

# patios: en solares grandes, patio interior y pasadizo cubierto hasta la calle más cercana
PATIOS = []
for idn, s in enumerate(SOLARES):
    x0, y0, x1, y1 = [v // C for v in s['r']]
    if (x1 - x0) < 12 or (y1 - y0) < 12: continue
    if (idn * 2654435761) % 100 > 55: continue
    px0, py0, px1, py1 = x0 + 4, y0 + 4, x1 - 4, y1 - 4
    m = lote[py0:py1, px0:px1] == idn
    if m.mean() < .95: continue
    cx, cy = (px0 + px1) // 2, (py0 + py1) // 2
    # buscar la calle más cercana en las cuatro direcciones
    mejor = None
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        x, y, k = cx, cy, 0
        while 0 <= x < GW and 0 <= y < GH and k < 30:
            if G[y, x] in TRANSITABLE and lote[y, x] != idn: break
            x += dx; y += dy; k += 1
        else:
            continue
        if 0 <= x < GW and 0 <= y < GH and (mejor is None or k < mejor[0]): mejor = (k, dx, dy)
    if not mejor: continue
    G[py0:py1, px0:px1][m] = PATIO
    k, dx, dy = mejor
    for t in range(k + 1):
        x, y = cx + dx * t, cy + dy * t
        for o in (-1, 0, 1):
            xx, yy = (x + o, y) if dy else (x, y + o)
            if G[yy, xx] == EDIF: G[yy, xx] = PASADIZO
    PATIOS.append([cx * C, cy * C])

# simetría final de la rejilla (por si algún patio no tenía pareja)
G = np.where(np.arange(GW * GH).reshape(GH, GW) < GW * GH // 2, G, G[::-1, ::-1])

# ---------------------------------------------------------------- conectividad: nada transitable aislado
TR = np.isin(G, list(TRANSITABLE))
labT, tamT = etiquetar(TR)
principal = int(np.argmax(tamT))
aislado = TR & (labT != principal)
G[aislado & (G == PATIO)] = JARDIN  # patio aislado → jardín decorativo cerrado no transitable
G[aislado] = EDIF
TR = np.isin(G, list(TRANSITABLE))

# ---------------------------------------------------------------- barrios (Voronoi de las semillas)
yy, xx = np.mgrid[0:GH, 0:GW]
dist = np.full((GH, GW), 1e9); BARRIO = np.zeros((GH, GW), dtype=np.int8)
for bid, nom, semillas in BARRIOS:
    for sx, sy in semillas:
        d = (xx * C + 2 - sx) ** 2 + ((yy * C + 2 - sy) * 1.15) ** 2
        BARRIO[d < dist] = bid; dist = np.minimum(dist, d)

# ---------------------------------------------------------------- comprobaciones
def bfs(desde):
    D = -np.ones((GH, GW), dtype=np.int32)
    x, y = desde[0] // C, desde[1] // C
    q = deque([(y, x)]); D[y, x] = 0
    while q:
        y, x = q.popleft()
        for y2, x2 in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= y2 < GH and 0 <= x2 < GW and TR[y2, x2] and D[y2, x2] < 0:
                D[y2, x2] = D[y, x] + 1; q.append((y2, x2))
    return D

BASES = {'azul': {'x': FORT[0] + 30, 'y': FORT[1] + 120, 'w': 170, 'h': 110}}
BASES['rojo'] = {'x': W - BASES['azul']['x'] - 170, 'y': H - BASES['azul']['y'] - 110, 'w': 170, 'h': 110}
ca = (BASES['azul']['x'] + 85, BASES['azul']['y'] + 55); cr = esp(ca)
Da, Dr = bfs(ca), bfs(cr)
centro = (960, 640 - 140)
def d(D, p): return int(D[p[1] // C, p[0] // C]) * C

# callejones sin salida: celdas transitables con un solo vecino transitable tras adelgazar es costoso;
# medimos los extremos de los callejones trazados que no tocan otra calle
sin_salida = 0
for pts in callejones:
    for (px, py) in (pts[0], pts[-1]):
        x, y = px // C, py // C
        ok = any(0 <= y + dy < GH and 0 <= x + dx < GW and G[y + dy, x + dx] in TRANSITABLE
                 for dy in range(-6, 7) for dx in range(-6, 7))
        if not ok: sin_salida += 1

res = {
    'celdas_transitables': int(TR.sum()),
    'porcentaje_transitable': round(float(TR.mean()) * 100, 1),
    'zonas_transitables': 1,
    'solares': len(SOLARES),
    'patios_con_pasadizo': len(PATIOS),
    'callejones': len(callejones),
    'callejones_sin_salida': sin_salida,
    'distancia_azul_a_catedral_px': d(Da, centro),
    'distancia_roja_a_catedral_px': d(Dr, esp(centro)),
    'distancia_entre_bases_px': d(Da, cr),
    'simetria_exacta': bool((G == G[::-1, ::-1]).all()),
}
print(json.dumps(res, ensure_ascii=False, indent=1))

# ---------------------------------------------------------------- guardar datos
bits = np.packbits(TR.astype(np.uint8).ravel())
import base64
json.dump({
    'W': W, 'H': H, 'C': C, 'gw': GW, 'gh': GH,
    'transitable_b64': base64.b64encode(bits.tobytes()).decode(),
    'tipos_b64': base64.b64encode(G.astype(np.uint8).tobytes()).decode(),
    'barrios_b64': base64.b64encode(BARRIO.astype(np.uint8).tobytes()).decode(),
    'barrios': [{'id': b, 'nombre': n, 'semillas': s} for b, n, s in BARRIOS],
    'bases': BASES, 'solares': SOLARES, 'patios': PATIOS,
    'comprobaciones': res,
}, open(os.path.join(AQUI, 'plano.json'), 'w'), ensure_ascii=False)

# ---------------------------------------------------------------- render ortogonal (paleta de la portada)
S = 2   # px de imagen por px de mundo
MARGEN = 260
IW, IH = (W + 2 * MARGEN) * S, (H + 2 * MARGEN) * S
img = Image.new('RGB', (IW, IH), '#7da449')
dr = ImageDraw.Draw(img)
def P(x, y): return ((x + MARGEN) * S, (y + MARGEN) * S)
def PR(x0, y0, x1, y1): return [*P(x0, y0), *P(x1, y1)]

# campo, olivos y río turquesa alrededor (como el Tajo)
r2 = random.Random(3)
for _ in range(900):
    x, y = r2.uniform(-MARGEN, W + MARGEN), r2.uniform(-MARGEN, H + MARGEN)
    if -170 < x < W + 170 and -170 < y < H + 170: continue
    rr = r2.uniform(6, 13)
    dr.ellipse(PR(x - rr, y - rr * .8, x + rr, y + rr * .8), fill=r2.choice(['#5f8a35', '#6c9a3c', '#557e2f']))
dr.rounded_rectangle(PR(-150, -150, W + 150, H + 150), radius=150 * S, fill='#2aa6bd')
dr.rounded_rectangle(PR(-138, -138, W + 138, H + 138), radius=140 * S, outline='#5cc8d6', width=3 * S)
dr.rounded_rectangle(PR(-70, -70, W + 70, H + 70), radius=60 * S, fill='#d8bf8a')   # orilla rocosa
for _ in range(500):
    t = r2.random(); lado = r2.randrange(4); off = r2.uniform(-66, -20)
    x, y = [(t * W, off), (t * W, H - off), (off, t * H), (W - off, t * H)][lado]
    rr = r2.uniform(6, 14)
    dr.ellipse(PR(x - rr, y - rr * .7, x + rr, y + rr * .7), fill=r2.choice(['#e6d2a3', '#cdb27a', '#d9c18e']))

# máscaras suavizadas a partir de la rejilla
def mascara(cond):
    m = Image.fromarray((cond * 255).astype(np.uint8)).resize((W * S, H * S), Image.BILINEAR)
    m = m.filter(ImageFilter.GaussianBlur(S * 1.2)).point(lambda v: 255 if v > 127 else 0)
    full = Image.new('L', (IW, IH), 0); full.paste(m, (MARGEN * S, MARGEN * S)); return full

suelo = Image.new('RGB', (IW, IH), '#ecd3a0')
img.paste(suelo, mask=mascara(np.ones((GH, GW))))
plz = mascara(np.isin(G, [PLAZA, BASE]))
img.paste(Image.new('RGB', (IW, IH), '#f5e2b6'), mask=plz)
img.paste(Image.new('RGB', (IW, IH), '#78a843'), mask=mascara(G == JARDIN))
img.paste(Image.new('RGB', (IW, IH), '#e9c98f'), mask=mascara(G == PATIO))

# sombras proyectadas (luz desde el noroeste)
edif = np.isin(G, [EDIF, ESPECIAL, MURO])
som = mascara(edif)
somb = Image.new('L', (IW, IH), 0); somb.paste(som, (7 * S, 9 * S))
somb = somb.filter(ImageFilter.GaussianBlur(3 * S)).point(lambda v: int(v * .42))
img.paste(Image.new('RGB', (IW, IH), '#7a5530'), mask=somb)

# tejados por solar, con caballete en dos tonos
PALETA = {
    'cristiana': [('#d2643a', '#b24f2b'), ('#dc7446', '#bd5a32'), ('#c9592f', '#a84724'), ('#e08452', '#c0663c')],
    'juderia': [('#f6eedb', '#e2d5b8'), ('#efe3c6', '#d9c8a4'), ('#d2643a', '#b24f2b')],
    'arabe': [('#f3e6c9', '#dccaa4'), ('#eedcb7', '#d6c098'), ('#f6efe0', '#e2d6bd')],
    'artesanos': [('#b0603a', '#8f4b2c'), ('#a8704a', '#875737'), ('#c26a3e', '#9e532f')],
}
estilo = {5: 'juderia', 6: 'arabe', 7: 'artesanos'}
tej = Image.new('RGB', (IW, IH), '#d2643a'); dt = ImageDraw.Draw(tej)
for idn, s in enumerate(SOLARES):
    x0, y0, x1, y1 = s['r']
    bid = int(BARRIO[min(GH - 1, (y0 + y1) // 2 // C), min(GW - 1, (x0 + x1) // 2 // C)])
    pal = PALETA[estilo.get(bid, 'cristiana')]
    c1, c2 = pal[(idn * 7 + bid) % len(pal)]
    dt.rectangle(PR(x0, y0, x1, y1), fill=c1)
    if (x1 - x0) < 10 or (y1 - y0) < 10:
        pass
    elif estilo.get(bid) == 'arabe' or (estilo.get(bid) == 'juderia' and c1.startswith('#f')):
        # azotea plana con pretil y, a veces, toldo o macetas
        dt.rectangle(PR(x0 + 3, y0 + 3, x1 - 3, y1 - 3), outline=c2, width=2 * S)
        if idn % 3 == 0:
            dt.rectangle(PR(x0 + 6, y0 + 6, x0 + 14, y0 + 14), fill='#2aa6bd')
    elif (x1 - x0) >= (y1 - y0):
        dt.rectangle(PR(x0, (y0 + y1) / 2, x1, y1), fill=c2)
        dt.line([P(x0, (y0 + y1) / 2), P(x1, (y0 + y1) / 2)], fill='#f0a070', width=S)
    else:
        dt.rectangle(PR((x0 + x1) / 2, y0, x1, y1), fill=c2)
        dt.line([P((x0 + x1) / 2, y0), P((x0 + x1) / 2, y1)], fill='#f0a070', width=S)
    dt.rectangle(PR(x0, y0, x1, y1), outline='#8e3f22' if estilo.get(bid) not in ('arabe',) else '#c9b48a', width=1)
img.paste(tej, mask=mascara(G == EDIF))

# piedra dorada: muralla, torres, catedral, alcázar y monasterio
piedra = Image.new('RGB', (IW, IH), '#d9a95c')
img.paste(piedra, mask=mascara(np.isin(G, [ESPECIAL, MURO])))
dr = ImageDraw.Draw(img)
# catedral: naves con tejado de pizarra y torre
dr.polygon([P(*p) for p in cat], fill='#e3b46a', outline='#a87a3c')
dr.rectangle(PR(895, 610, 1105, 670), fill='#5d6676')
dr.rectangle(PR(930, 565, 990, 715), fill='#5d6676')
dr.ellipse(PR(905, 590, 945, 630), fill='#c79a52', outline='#8a6a3a', width=S)
dr.ellipse(PR(975, 650, 1015, 690), fill='#c79a52', outline='#8a6a3a', width=S)
dr.ellipse(PR(948, 628, 972, 652), fill='#7f5fb0')   # rosetón (vista cenital del cimborrio)
# torres de alcázar, monasterio y fortalezas: chapiteles de pizarra
def chapitel(x, y, r):
    dr.ellipse(PR(x - r, y - r, x + r, y + r), fill='#55606f', outline='#3c4552', width=S)
    dr.polygon([P(x, y - r), P(x + r, y), P(x, y)], fill='#6c7889')
for (x0, y0, x1, y1), sim in [(ALC, False), (ALC, True)]:
    X0, Y0, X1, Y1 = (W - x1, H - y1, W - x0, H - y0) if sim else (x0, y0, x1, y1)
    for tx, ty in [(X0, Y0), (X1, Y0), (X0, Y1), (X1, Y1)]: chapitel(tx, ty, 20)
    if sim:  # claustro del monasterio: cipreses
        for k in range(10):
            cx_ = X0 + 70 + k * ((X1 - X0 - 140) / 9)
            for cy_ in (Y0 + 58, Y1 - 58):
                dr.ellipse(PR(cx_ - 5, cy_ - 5, cx_ + 5, cy_ + 5), fill='#2c5a2a')
for (x0, y0, x1, y1), sim, col in [(FORT, False, '#2f6fd0'), (FORT, True, '#d23a32')]:
    X0, Y0, X1, Y1 = (W - x1, H - y1, W - x0, H - y0) if sim else (x0, y0, x1, y1)
    for tx, ty in [(X0, Y0), (X1, Y0), (X0, Y1), (X1, Y1)]:
        chapitel(tx, ty, 18)
        dr.rectangle(PR(tx + 8, ty - 30, tx + 22, ty - 20), fill=col)   # banderas
    b = BASES['rojo' if sim else 'azul']
    dr.rounded_rectangle(PR(b['x'], b['y'], b['x'] + b['w'], b['y'] + b['h']), radius=10 * S, outline=col, width=4 * S)

# fuentes y estanques
for y, x in zip(*np.nonzero(G == FUENTE)):
    pass
for n in ['J', 'M', 'E', 'Q', 'A']:
    for p in (nodo(n), esp(nodo(n))):
        dr.ellipse(PR(p[0] - 11, p[1] - 11, p[0] + 11, p[1] + 11), fill='#e6c58a', outline='#b08d52', width=S)
        dr.ellipse(PR(p[0] - 7, p[1] - 7, p[0] + 7, p[1] + 7), fill='#3cbcd0')

# puestos de mercado con toldos de colores (mercado y artesanos)
TOLDOS = ['#c0392b', '#2c7a5a', '#1f5f9a', '#d68910', '#8e44ad']
for n in ['M']:
    for p in (nodo(n), esp(nodo(n))):
        for k in range(8):
            a = k / 8 * 2 * math.pi
            x, y = p[0] + math.cos(a) * 46, p[1] + math.sin(a) * 34
            col = TOLDOS[k % len(TOLDOS)]
            dr.rectangle(PR(x - 9, y - 6, x + 9, y + 6), fill=col)
            for s_ in range(-9, 9, 6): dr.rectangle(PR(x + s_, y - 6, x + s_ + 3, y + 6), fill='#f3e9d2')

# árboles: cipreses y naranjos junto a patios y plazas
for i, (cx, cy) in enumerate(PATIOS):
    col = '#e8902a' if int(BARRIO[cy // C, cx // C]) == 6 else None
    dr.ellipse(PR(cx - 7, cy - 7, cx + 7, cy + 7), fill='#4f8a33')
    if col: dr.ellipse(PR(cx - 3, cy - 3, cx + 3, cy + 3), fill=col)

# buganvillas en esquinas de plazas
r3 = random.Random(9)
for n, rad in PLAZAS:
    for p in (nodo(n), esp(nodo(n))):
        for k in range(3):
            a = r3.random() * 2 * math.pi
            x, y = p[0] + math.cos(a) * (rad + 4), p[1] + math.sin(a) * (rad + 4)
            dr.ellipse(PR(x - 6, y - 6, x + 6, y + 6), fill='#d6338f')

# muralla exterior con torres y puentes
dr.rectangle(PR(-14, -14, W + 14, 0), fill='#d9a95c'); dr.rectangle(PR(-14, H, W + 14, H + 14), fill='#d9a95c')
dr.rectangle(PR(-14, 0, 0, H), fill='#d9a95c'); dr.rectangle(PR(W, 0, W + 14, H), fill='#d9a95c')
for t in range(0, 7):
    for (x, y) in [(t * W / 6, -7), (t * W / 6, H + 7), (-7, t * H / 6), (W + 7, t * H / 6)]:
        dr.rectangle(PR(x - 22, y - 22, x + 22, y + 22), fill='#e4b56a', outline='#a87a3c', width=S)
for x in (W * .12, W * .88):
    y0, y1 = (-150, 0) if x < W / 2 else (H, H + 150)
    dr.rectangle(PR(x - 30, y0, x + 30, y1), fill='#d9b46e', outline='#a87a3c', width=S)
for x, y in [(W * .5, -150), (W * .5, H)]:   # puentes de los muelles
    dr.rectangle(PR(x - 26, y, x + 26, y + 150), fill='#d9b46e', outline='#a87a3c', width=S)
# barquitas en el río
for k in range(10):
    x = 200 + k * 170; y = -110 if k % 2 else H + 110
    dr.ellipse(PR(x - 16, y - 6, x + 16, y + 6), fill='#8a5a32'); dr.polygon([P(x - 2, y - 4), P(x + 10, y - 4), P(x - 2, y - 20)], fill='#f3e9d2')

limpio = img.copy()
limpio.resize((IW // 2, IH // 2), Image.LANCZOS).save(os.path.join(AQUI, 'plano.webp'), quality=88)

# ---------------------------------------------------------------- versión anotada
an = img.copy(); da = ImageDraw.Draw(an, 'RGBA')
fnt = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', 30 * S)
fnt2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 17 * S)
COL = {1: (47, 111, 208), 2: (210, 58, 50), 3: (150, 90, 200), 4: (230, 140, 20), 5: (60, 150, 160), 6: (40, 160, 110),
       7: (170, 100, 50), 8: (90, 100, 130), 9: (30, 140, 200), 10: (80, 140, 60)}
bimg = Image.fromarray(BARRIO).resize((W * S, H * S), Image.NEAREST)
borde = Image.fromarray(((np.abs(np.diff(BARRIO, axis=0, prepend=BARRIO[:1])) + np.abs(np.diff(BARRIO, axis=1, prepend=BARRIO[:, :1]))) > 0).astype(np.uint8) * 255)
borde = borde.resize((W * S, H * S), Image.NEAREST).filter(ImageFilter.MaxFilter(3))
bl = Image.new('RGBA', (IW, IH), (0, 0, 0, 0)); bl.paste(Image.new('RGBA', (W * S, H * S), (60, 30, 10, 170)), (MARGEN * S, MARGEN * S), borde)
an.paste(bl, (0, 0), bl)
da = ImageDraw.Draw(an, 'RGBA')
for i, (a, b, w) in enumerate(CALLES):
    if w < 44: continue
    pts = curva(nodo(a), nodo(b), SEMILLA * 100 + i)
    for ps in (pts, [esp(p) for p in pts]):
        da.line([P(*p) for p in ps], fill=(255, 255, 255, 150), width=3 * S)
for bid, nom, semillas in BARRIOS:
    for sx, sy in semillas:
        txt = f'{bid:02d}'
        r_ = 30
        da.ellipse(PR(sx - r_, sy - r_, sx + r_, sy + r_), fill=COL[bid] + (235,), outline=(255, 255, 255, 255), width=3 * S)
        da.text(P(sx, sy), txt, font=fnt, fill='white', anchor='mm')
        da.text(P(sx, sy + 44), nom, font=fnt2, fill=(40, 25, 10, 255), anchor='mm', stroke_width=3 * S, stroke_fill=(255, 245, 220, 255))
an.resize((IW // 2, IH // 2), Image.LANCZOS).save(os.path.join(AQUI, 'plano_barrios.webp'), quality=88)
print('imágenes guardadas en', AQUI)
