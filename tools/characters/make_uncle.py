#!/usr/bin/env python3
"""Дядя (усатый, 30-40 лет) для ANTON HORROR. Генерирует Uncle.glb (glTF 2.0).

Нужны только numpy и Pillow:  python make_uncle.py
Модель стоит ногами в начале координат, лицом к +Z, рост около 1.84 м.
Анимации: Idle-loop, Walk-loop, Run-loop, Search-loop, Catch.
"""
import io, json, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

rng = np.random.default_rng(7)
PI = np.pi

# ---------------- скелет ----------------
JOINTS = [  # имя, родитель, позиция в мире
    ("Hips", None, (0, .98, 0)), ("Spine", "Hips", (0, 1.12, 0)),
    ("Chest", "Spine", (0, 1.30, 0)), ("Neck", "Chest", (0, 1.53, 0)),
    ("Head", "Neck", (0, 1.60, .005)),
]
for s, k in (("L", 1), ("R", -1)):
    JOINTS += [
        ("UpperArm." + s, "Chest", (.235 * k, 1.46, 0)),
        ("LowerArm." + s, "UpperArm." + s, (.285 * k, 1.16, 0)),
        ("Hand." + s, "LowerArm." + s, (.315 * k, .90, .005)),
        ("UpperLeg." + s, "Hips", (.105 * k, .95, 0)),
        ("LowerLeg." + s, "UpperLeg." + s, (.11 * k, .53, .005)),
        ("Foot." + s, "LowerLeg." + s, (.115 * k, .11, 0)),
    ]
JID = {j[0]: i for i, j in enumerate(JOINTS)}
JPOS = np.array([j[2] for j in JOINTS], float)

# ---------------- текстуры ----------------
def noisy(color, amp=14, size=(128, 128), blur=1.2):
    w, h = size
    n = Image.fromarray((rng.random((h, w)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))
    n = np.array(n, float); n = (n - n.mean()) / (n.std() + 1e-6)
    a = np.array(color, float)[None, None] + n[..., None] * amp * .6
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGB")

def plaid():
    a = np.array(noisy((94, 62, 48), 9), float)
    for x in range(0, 128, 32):
        a[:, x:x + 10] *= .68; a[x:x + 10, :] *= .68
        a[:, x + 20:x + 22] += 34; a[x + 20:x + 22, :] += 34
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))

# голова: кольца (y, полуширина, полуглубина, смещение z)
HEAD = [(1.575, .030, .035, .045), (1.592, .066, .072, .030), (1.625, .088, .090, .016),
        (1.665, .100, .100, .008), (1.705, .108, .108, .004), (1.745, .110, .112, .000),
        (1.785, .106, .110, -.004), (1.815, .092, .098, -.008), (1.836, .060, .068, -.010),
        (1.846, .012, .016, -.010)]
HY0, HY1 = HEAD[0][0], HEAD[-1][0]

def head_ring(y):
    ys = [r[0] for r in HEAD]
    return [np.interp(y, ys, [r[i] for r in HEAD]) for i in (1, 2, 3)]

def face_texture():
    S = 1024
    img = noisy((190, 142, 116), 9, (S, S), 2.0)
    def px(x, y):
        rx, rz, _ = head_ring(y)
        th = np.arcsin(np.clip(x / rx, -1, 1))
        return ((.5 + th / (2 * PI)) * S, (1 - (y - HY0) / (HY1 - HY0)) * S)
    def soft(shapes, color, alpha, blur):
        nonlocal img
        m = Image.new("L", (S, S), 0); d = ImageDraw.Draw(m)
        for cx, cy, w, h in shapes:
            a, b = px(cx - w, cy + h), px(cx + w, cy - h)
            d.ellipse([a[0], a[1], b[0], b[1]], fill=int(alpha * 255))
        img = Image.composite(Image.new("RGB", (S, S), color), img, m.filter(ImageFilter.GaussianBlur(blur)))
    def line(pts, color, w):
        ImageDraw.Draw(img).line([px(*p) for p in pts], fill=color, width=w, joint="curve")
    # щетина
    soft([(0, 1.618, .085, .040)], (100, 82, 76), .62, 18)
    a = np.array(img, float)
    m = np.zeros((S, S)); x0, y0 = px(-.085, 1.665); x1, y1 = px(.085, 1.578)
    m[int(y0):int(y1), int(x0):int(x1)] = 1
    dots = (rng.random((S, S)) > .90) * m
    a *= (1 - .28 * dots)[..., None]
    img = Image.fromarray(a.astype(np.uint8))
    soft([(.062, 1.678, .028, .022), (-.062, 1.678, .028, .022)], (180, 105, 92), .45, 14)
    soft([(.040, 1.722, .030, .019), (-.040, 1.722, .030, .019)], (112, 66, 72), .65, 10)
    for k in (1, -1):
        line([(k * .016, 1.700), (k * .038, 1.694), (k * .062, 1.701)], (126, 80, 72), 4)
        line([(k * .022, 1.681), (k * .045, 1.650), (k * .050, 1.628)], (140, 92, 78), 4)
        line([(k * .006, 1.740), (k * .010, 1.765)], (142, 96, 80), 3)
    for y, w in ((1.779, .046), (1.793, .036)):
        line([(-w, y - .002), (0, y + .001), (w, y - .002)], (150, 104, 86), 3)
    soft([(0, 1.626, .030, .007)], (120, 60, 58), .9, 4)
    line([(-.034, 1.623), (-.015, 1.630), (0, 1.629), (.015, 1.630), (.034, 1.623)], (78, 40, 40), 6)
    return img

TEX = {
    "face": face_texture(), "skin": noisy((188, 140, 114), 9), "shirt": plaid(),
    "vest": noisy((58, 52, 40), 17, blur=2.2), "pants": noisy((45, 48, 58), 11, blur=1.0),
    "hair": noisy((52, 36, 26), 24, blur=.7), "leather": noisy((38, 32, 30), 9),
    "belt": noisy((86, 58, 36), 14), "eye": noisy((226, 217, 196), 3),
    "black": noisy((24, 14, 12), 3), "metal": noisy((158, 144, 108), 20),
}

# ---------------- геометрия ----------------
MESH = {k: {"p": [], "n": [], "t": [], "j": [], "w": [], "i": []} for k in TEX}

def bone(name):
    return lambda p: [(name, 1.0)]

def blend_y(levels):
    """Веса по высоте: levels = [(y, кость)] снизу вверх."""
    def f(p):
        y = p[1]
        if y <= levels[0][0]: return [(levels[0][1], 1.0)]
        for (y0, a), (y1, b) in zip(levels, levels[1:]):
            if y <= y1:
                t = (y - y0) / (y1 - y0)
                return [(a, 1 - t), (b, t)] if a != b else [(a, 1.0)]
        return [(levels[-1][1], 1.0)]
    return f

def add(mat, P, N, T, tris, weights):
    m = MESH[mat]; base = len(m["p"])
    for p, n, t in zip(P, N, T):
        w = weights(p)[:4]
        m["p"].append(p); m["n"].append(n); m["t"].append(t)
        m["j"].append([JID[a] for a, _ in w] + [0] * (4 - len(w)))
        m["w"].append([b for _, b in w] + [0] * (4 - len(w)))
    m["i"] += [base + i for tri in tris for i in tri]

def grid(mat, V, weights, uv, closed=True):
    """V: (кольца, сегменты+1, 3). Нормали сглажены, наружу."""
    R, C, _ = V.shape
    N = np.zeros_like(V)
    tris = []
    for r in range(R - 1):
        for c in range(C - 1):
            a, b, d, e = (r, c), (r, c + 1), (r + 1, c), (r + 1, c + 1)
            for tri in ((a, b, e), (a, e, d)):
                p0, p1, p2 = (V[i] for i in tri)
                fn = np.cross(p1 - p0, p2 - p0)
                for i in tri: N[i] += fn
                tris.append([i[0] * C + i[1] for i in tri])
    if closed:
        s = N[:, 0] + N[:, -1]; N[:, 0] = s; N[:, -1] = s
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12
    T = [uv(r, c, V[r, c]) for r in range(R) for c in range(C)]
    add(mat, V.reshape(-1, 3), N.reshape(-1, 3), T, tris, weights)

def loft(mat, rings, weights, seg=14, arc=(-PI, PI), tile=(3, 4), uv=None):
    """rings: (центр xyz, rx, rz) снизу вверх; угол 0 смотрит в +Z."""
    th = np.linspace(arc[0], arc[1], seg + 1)
    V = np.array([[(c[0] + rx * np.sin(t), c[1], c[2] + rz * np.cos(t)) for t in th]
                  for c, rx, rz in rings])
    closed = arc[1] - arc[0] > 2 * PI - .01
    uv = uv or (lambda r, c, p: (c / seg * tile[0], -p[1] * tile[1]))
    grid(mat, V, weights, uv, closed)

def tube(mat, pts, radii, weights, seg=8, tile=(1, 4), flat=1.0):
    """Трубка вдоль ломаной, концы закрываются радиусом около нуля."""
    pts = np.array(pts, float)
    pts = np.vstack([pts[0], pts, pts[-1]]); radii = [.0005, *radii, .0005]
    V = []; prev = None
    for i, p in enumerate(pts):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        if np.linalg.norm(d) < 1e-9: d = pts[min(i + 2, len(pts) - 1)] - pts[max(i - 2, 0)]
        d /= np.linalg.norm(d)
        if prev is None:
            prev = np.array([0, 0, 1.0]) if abs(d[2]) < .9 else np.array([0, 1.0, 0])
        a = prev - d * np.dot(prev, d); a /= np.linalg.norm(a); prev = a
        b = np.cross(d, a)
        V.append([p + radii[i] * (np.cos(t) * a * flat + np.sin(t) * b)
                  for t in np.linspace(0, 2 * PI, seg + 1)])
    V = np.array(V)
    grid(mat, V, weights, lambda r, c, p: (c / seg * tile[0], r / len(V) * tile[1]))

def ball(mat, center, r, weights, seg=12, rings=8):
    c = np.array(center, float); r = np.broadcast_to(r, 3)
    lat = np.linspace(-PI / 2, PI / 2, rings)
    R = [((c[0], c[1] + r[1] * np.sin(a), c[2]), r[0] * max(np.cos(a), .02), r[2] * max(np.cos(a), .02)) for a in lat]
    loft(mat, R, weights, seg, tile=(1, 6))

def V3(y, x=0, z=0): return (x, y, z)

# --- туловище ---
torso = blend_y([(1.00, "Hips"), (1.12, "Spine"), (1.30, "Chest")])
def body_rings(d=0.0, y_from=.0):
    R = [(.955, .150, .108), (1.04, .142, .100), (1.15, .146, .102), (1.28, .172, .116),
         (1.39, .200, .120), (1.47, .212, .106), (1.515, .150, .085), (1.54, .060, .058)]
    return [(V3(y), rx + d, rz + d) for y, rx, rz in R if y >= y_from]
loft("shirt", body_rings(), torso, 18, tile=(5, 5))
loft("vest", body_rings(.012, 1.0)[:-1], torso, 18, arc=(.34, 2 * PI - .34), tile=(4, 4))
loft("pants", [(V3(.90), .120, .085), (V3(.95), .160, .110), (V3(1.02), .148, .104)], bone("Hips"), 18)
loft("belt", [(V3(1.000), .153, .110), (V3(1.050), .150, .108)], torso, 18)
for dx in (-.024, .024):
    tube("metal", [(dx, 1.003, .114), (dx, 1.047, .112)], [.006, .006], torso, 6)
for dy in (1.003, 1.047):
    tube("metal", [(-.024, dy, .113), (.024, dy, .113)], [.006, .006], torso, 6)
for y, z in ((1.11, .112), (1.20, .113), (1.29, .129), (1.38, .131), (1.46, .116)):
    ball("eye", (0, y, z - .007), (.009, .009, .007), torso, 8, 5)
for k in (1, -1):  # воротник
    tube("shirt", [(.010 * k, 1.535, .068), (.050 * k, 1.515, .100), (.085 * k, 1.470, .118)],
         [.014, .024, .006], bone("Chest"), 6, flat=.35)
    tube("vest", [(.052 * k, 1.50, .108), (.070 * k, 1.36, .133), (.053 * k, 1.20, .117), (.052 * k, 1.01, .111)],
         [.010, .014, .012, .011], torso, 6)

# --- шея и голова ---
loft("skin", [(V3(1.50), .064, .062), (V3(1.57), .055, .056), (V3(1.64, z=.005), .058, .058)],
     blend_y([(1.52, "Chest"), (1.57, "Neck"), (1.63, "Head")]), 14, tile=(2, 4))
head = bone("Head")
loft("face", [((0, y, z), rx, rz) for y, rx, rz, z in HEAD], head, 24,
     uv=lambda r, c, p: (c / 24, 1 - (p[1] - HY0) / (HY1 - HY0)))

# волосы: оболочка поверх черепа с вырезом под лицо
def hair():
    seg = 36
    V = []
    for i in range(9):
        t = i / 8
        row = []
        for th in np.linspace(-PI, PI, seg + 1):
            a = abs(th)
            low = np.interp(a, [0, .50, .80, 1.15, 1.30, 1.60, 1.95, PI],
                            [1.800, 1.812, 1.778, 1.700, 1.752, 1.748, 1.660, 1.635])
            y = low + (HY1 + .006 - low) * t
            rx, rz, z = head_ring(min(y, HY1))
            lift = .008 + .012 * np.sin(PI * t) * (1.6 if a < 1 else 1)
            f = lift + .0025 * ((int((th + PI) / (2 * PI) * seg) % 2) if t < .9 else 0)
            row.append(((rx + f) * np.sin(th), y + (.010 * t if a < 1 else 0), z + (rz + f) * np.cos(th)))
        V.append(row)
    grid("hair", np.array(V), head, lambda r, c, p: (c / seg * 8, r / 8 * 2))
hair()
for i in range(9):  # зачёсанная прядь на лбу
    x = -.052 + i * .013
    tube("hair", [(x, 1.806, .100 - abs(x) * .25), (x + .018, 1.836, .086), (x + .036, 1.848, .046)],
         [.007, .010, .003], head, 6, flat=.5)

for k in (1, -1):
    # уши
    ball("skin", (.110 * k, 1.712, -.005), (.014, .033, .024), head, 10, 7)
    ball("skin", (.119 * k, 1.712, .001), (.006, .018, .011), head, 8, 5)
    # глаза, веки, брови
    ball("eye", (.040 * k, 1.722, .098), (.022, .0145, .018), head, 14, 9)
    ball("black", (.039 * k, 1.721, .1155), (.0072, .0078, .0040), head, 10, 7)
    ball("eye", (.037 * k, 1.724, .1195), (.0018, .0018, .0010), head, 6, 4)
    tube("skin", [(.015 * k, 1.724, .112), (.028 * k, 1.735, .119), (.046 * k, 1.737, .119), (.064 * k, 1.727, .104)],
         [.004, .0055, .0055, .003], head, 6)
    tube("hair", [(.009 * k, 1.743, .118), (.034 * k, 1.753, .124), (.058 * k, 1.755, .112), (.078 * k, 1.743, .090)],
         [.0055, .0085, .0070, .0025], head, 7, flat=.7)
    # бакенбарды
    tube("hair", [(.103 * k, 1.755, .030), (.104 * k, 1.712, .034), (.098 * k, 1.680, .037)],
         [.010, .008, .003], head, 6, flat=.5)
# нос
tube("skin", [(0, 1.738, .106), (0, 1.710, .120), (0, 1.678, .140), (0, 1.666, .128)],
     [.008, .011, .017, .009], head, 8, tile=(2, 2))
for k in (1, -1):
    ball("skin", (.014 * k, 1.669, .122), (.012, .011, .014), head, 8, 6)
# усы: три слоя прядей с загнутыми концами
for k in (1, -1):
    for dy, dz, r, ext in ((.000, .000, .0125, 1.0), (-.007, -.003, .0095, .86), (.005, -.004, .0085, .72)):
        tube("hair", [(.002 * k, 1.650 + dy, .128 + dz), (.026 * k * ext, 1.645 + dy, .130 + dz),
                      (.053 * k * ext, 1.632 + dy, .113 + dz), (.074 * k * ext, 1.627 + dy, .093 + dz),
                      (.090 * k * ext, 1.644 + dy, .079 + dz)],
             [r, r * 1.15, r * .8, r * .45, r * .12], head, 8, tile=(2, 3))

# --- руки и ноги ---
for s, k in (("L", 1), ("R", -1)):
    ua, la, hd = "UpperArm." + s, "LowerArm." + s, "Hand." + s
    ul, ll, ft = "UpperLeg." + s, "LowerLeg." + s, "Foot." + s
    arm = blend_y([(.89, hd), (.925, la), (1.12, la), (1.20, ua)])
    ball("shirt", (.226 * k, 1.440, 0), (.064, .064, .064), bone(ua), 12, 8)
    ball("vest", (.188 * k, 1.452, 0), (.058, .055, .074), blend_y([(1.0, "Chest")]), 12, 8)
    loft("shirt", [(V3(1.13, .290 * k), .045, .045), (V3(1.16, .285 * k), .048, .048), (V3(1.20, .280 * k), .050, .050),
                   (V3(1.32, .262 * k), .056, .056), (V3(1.44, .236 * k), .064, .062)], arm, 12, tile=(2, 5))
    loft("skin", [(V3(.895, .315 * k, .005), .027, .022), (V3(1.00, .305 * k), .036, .033), (V3(1.14, .288 * k), .040, .040)],
         arm, 12, tile=(1, 4))
    loft("shirt", [(V3(1.095, .293 * k), .050, .050), (V3(1.140, .287 * k), .052, .052)], arm, 12, tile=(2, 6))
    h = bone(hd)
    loft("skin", [(V3(.815, .322 * k, .012), .020, .036), (V3(.850, .320 * k, .010), .022, .044),
                  (V3(.900, .315 * k, .005), .022, .028)], h, 10, tile=(1, 4))
    for i, (z, ln) in enumerate(((.041, .070), (.020, .082), (-.001, .078), (-.021, .060))):
        tube("skin", [(.321 * k, .828, z), (.320 * k, .828 - ln * .6, z + .006), (.314 * k, .828 - ln, z + .012)],
             [.0105, .0090, .0060], h, 7)
    tube("skin", [(.306 * k, .878, .030), (.288 * k, .845, .055), (.285 * k, .812, .066)], [.015, .012, .008], h, 7)
    leg = blend_y([(.085, ft), (.13, ll), (.48, ll), (.58, ul), (.86, ul), (.99, "Hips")])
    loft("pants", [(V3(.17, .115 * k), .060, .064), (V3(.34, .113 * k), .060, .064), (V3(.48, .110 * k), .061, .066),
                   (V3(.53, .110 * k, .006), .064, .068), (V3(.58, .110 * k), .067, .070),
                   (V3(.76, .108 * k), .080, .082), (V3(.91, .098 * k), .086, .092), (V3(.98, .075 * k), .070, .085)],
         leg, 14, tile=(2, 5))
    loft("leather", [(V3(.075, .115 * k), .068, .072), (V3(.17, .115 * k), .066, .070), (V3(.215, .115 * k), .068, .072)],
         leg, 14)
    tube("leather", [(.115 * k, .068, -.055), (.116 * k, .075, .020), (.118 * k, .062, .105), (.119 * k, .055, .150)],
         [.064, .074, .066, .046], bone(ft), 12)
    loft("black", [(V3(.000, .117 * k, .045), .072, .140), (V3(.026, .117 * k, .045), .074, .142)], bone(ft), 16)
    loft("black", [(V3(.022, .117 * k, .045), .074, .142), (V3(.027, .117 * k, .045), .010, .020)], bone(ft), 16)

# ---------------- анимации ----------------
def quat(x=0.0, y=0.0, z=0.0):
    """Эйлер (радианы) -> кватернион xyzw, порядок Y*X*Z."""
    def q(ax, a):
        v = [0, 0, 0, np.cos(a / 2)]; v[ax] = np.sin(a / 2); return np.array(v)
    def mul(a, b):
        ax, ay, az, aw = a; bx, by, bz, bw = b
        return np.array([aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx,
                         aw*bz + ax*by - ay*bx + az*bw, aw*bw - ax*bx - ay*by - az*bz])
    return mul(mul(q(1, y), q(0, x)), q(2, z))

# знаки: X+ у руки/ноги = назад, X+ у корпуса = наклон вперёд, Z*k+ у руки = в сторону
def idle(u):
    b = np.sin(2 * PI * u)
    p = {"Spine": (.015 * b, 0, 0), "Chest": (.022 * b, 0, 0), "Head": (-.02 * b, .06 * np.sin(2 * PI * u), 0)}
    for s, k in (("L", 1), ("R", -1)):
        p["UpperArm." + s] = (.02 * b, 0, k * (.045 + .015 * b))
        p["LowerArm." + s] = (-.14, 0, 0)
    return p, (0, .004 * b, 0)

def gait(u, hip, knee, arm, elbow, lean, bob, run):
    p = {}
    for s, k, ph in (("L", 1, 0.0), ("R", -1, .5)):
        a = 2 * PI * (u + ph)
        flex = hip * np.cos(a)                      # >0 нога впереди
        swing = max(0.0, -np.sin(a)) ** 1.3         # перенос ноги вперёд
        bend = .06 + knee * swing + (.22 if run else .08) * max(0.0, np.sin(a)) * (1 if run else .7)
        p["UpperLeg." + s] = (-flex - (.18 if run else 0), 0, 0)
        p["LowerLeg." + s] = (bend, 0, 0)
        p["Foot." + s] = (np.clip(flex + (.18 if run else 0) - bend - lean * .3, -.5, .5) * .6, 0, 0)
        p["UpperArm." + s] = (arm * np.cos(a) - (.1 if run else 0), 0, k * (.10 if run else .05))
        p["LowerArm." + s] = (-elbow - .22 * max(0.0, -np.cos(a)), 0, 0)
    tw = np.sin(2 * PI * u + PI / 2)
    p["Hips"] = (0, -.09 * tw, 0)
    p["Spine"] = (lean * .6, .07 * tw, 0)
    p["Chest"] = (lean * .4, .11 * tw, 0)
    p["Head"] = (-lean * .7, -.08 * tw, 0)
    return p, (0, bob * np.cos(4 * PI * u + (PI if run else 0)), 0)

def walk(u): return gait(u, .46, .95, .38, .25, .08, .018, False)
def run(u):  return gait(u, .80, 1.65, .95, 1.50, .30, .045, True)

def search(u):
    a = 2 * PI * u
    look = np.sin(a)
    p, _ = idle(u)
    p["Spine"] = (.16, .18 * look, 0); p["Chest"] = (.08, .22 * look, 0)
    p["Neck"] = (0, .20 * look, 0); p["Head"] = (-.14 + .07 * np.sin(2 * a), .55 * look, .06 * look)
    for s, k in (("L", 1), ("R", -1)):
        p["UpperArm." + s] = (-.22, 0, k * .12); p["LowerArm." + s] = (-.55, 0, 0)
    return p, (0, 0, 0)

def catch(u):
    ss = lambda a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((u - a) / (b - a), 0, 1))
    wind, lunge, grab = ss(0, .25), ss(.25, .55), ss(.52, .70)
    p = {"Spine": (-.10 * wind + .42 * lunge, 0, 0), "Chest": (-.08 * wind + .22 * lunge, 0, 0),
         "Head": (-.40 * lunge, 0, 0)}
    for s, k in (("L", 1), ("R", -1)):
        p["UpperArm." + s] = (.35 * wind - 1.75 * lunge, 0, k * (.45 * wind - .53 * grab))
        p["LowerArm." + s] = (-.9 * wind + .65 * lunge - .45 * grab, 0, 0)
        p["Hand." + s] = (-.3 * grab, 0, 0)
    p["UpperLeg.L"] = (-.55 * lunge, 0, 0); p["LowerLeg.L"] = (.50 * lunge, 0, 0)
    p["UpperLeg.R"] = (.35 * lunge, 0, 0); p["LowerLeg.R"] = (.15 * lunge, 0, 0)
    p["Foot.R"] = (-.3 * lunge, 0, 0)
    return p, (0, -.075 * lunge, .16 * lunge)

ANIMS = {"Idle-loop": (idle, 3.0), "Walk-loop": (walk, 1.1), "Run-loop": (run, .66),
         "Search-loop": (search, 4.0), "Catch": (catch, .9)}

def sample(fn, u):
    pose, off = fn(u)
    return {j[0]: quat(*pose.get(j[0], (0, 0, 0))) for j in JOINTS}, JPOS[0] + np.array(off)

# ---------------- экспорт GLB ----------------
def export(path):
    blob = bytearray(); views = []; accs = []
    def view(data, target=None):
        while len(blob) % 4: blob.append(0)
        v = {"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)}
        if target: v["target"] = target
        blob.extend(data); views.append(v); return len(views) - 1
    def acc(arr, ctype, typ, target=None, minmax=False):
        dt = {5126: "<f4", 5123: "<u2", 5121: "u1"}[ctype]
        a = np.asarray(arr).astype(dt)
        d = {"bufferView": view(a.tobytes(), target), "componentType": ctype, "count": len(a), "type": typ}
        if minmax:
            m = a.reshape(len(a), -1)
            d["min"] = m.min(0).tolist(); d["max"] = m.max(0).tolist()
        accs.append(d); return len(accs) - 1

    images, textures, materials, prims = [], [], [], []
    for name, m in MESH.items():
        if not m["p"]: continue
        b = io.BytesIO(); TEX[name].save(b, "PNG")
        images.append({"bufferView": view(b.getvalue()), "mimeType": "image/png", "name": name})
        textures.append({"source": len(images) - 1, "sampler": 0})
        materials.append({"name": name, "doubleSided": True, "pbrMetallicRoughness": {
            "baseColorTexture": {"index": len(textures) - 1}, "metallicFactor": 0,
            "roughnessFactor": .45 if name in ("eye", "black", "metal") else .92}})
        prims.append({"material": len(materials) - 1, "attributes": {
            "POSITION": acc(m["p"], 5126, "VEC3", 34962, True), "NORMAL": acc(m["n"], 5126, "VEC3", 34962),
            "TEXCOORD_0": acc(m["t"], 5126, "VEC2", 34962), "JOINTS_0": acc(m["j"], 5121, "VEC4", 34962),
            "WEIGHTS_0": acc(m["w"], 5126, "VEC4", 34962)}, "indices": acc(m["i"], 5123, "SCALAR", 34963)})

    ibm = []
    for p in JPOS:
        M = np.eye(4); M[:3, 3] = -p; ibm.append(M.T.flatten())
    nodes = []
    for i, (name, parent, pos) in enumerate(JOINTS):
        local = np.array(pos) - (JPOS[JID[parent]] if parent else 0)
        n = {"name": name, "translation": local.tolist()}
        kids = [k for k, j in enumerate(JOINTS) if j[1] == name]
        if kids: n["children"] = kids
        nodes.append(n)
    mesh_node = len(nodes)
    nodes.append({"name": "UncleMesh", "mesh": 0, "skin": 0})
    nodes.append({"name": "Uncle", "children": [0, mesh_node]})

    anims = []
    for name, (fn, dur) in ANIMS.items():
        n = int(round(dur * 30)) + 1
        times = np.linspace(0, dur, n)
        frames = [sample(fn, t / dur) for t in times]
        ti = acc(times, 5126, "SCALAR", minmax=True)
        samplers, channels = [], []
        def channel(node, prop, data, typ):
            samplers.append({"input": ti, "output": acc(data, 5126, typ), "interpolation": "LINEAR"})
            channels.append({"sampler": len(samplers) - 1, "target": {"node": node, "path": prop}})
        for i, j in enumerate(JOINTS):
            channel(i, "rotation", [f[0][j[0]] for f in frames], "VEC4")
        channel(0, "translation", [f[1] for f in frames], "VEC3")
        anims.append({"name": name, "samplers": samplers, "channels": channels})

    gltf = {"asset": {"version": "2.0", "generator": "make_uncle.py"}, "scene": 0,
            "scenes": [{"nodes": [mesh_node + 1]}], "nodes": nodes,
            "meshes": [{"name": "Uncle", "primitives": prims}],
            "skins": [{"joints": list(range(len(JOINTS))), "skeleton": 0,
                       "inverseBindMatrices": acc(ibm, 5126, "MAT4")}],
            "animations": anims, "materials": materials, "textures": textures, "images": images,
            "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}],
            "accessors": accs, "bufferViews": views}
    while len(blob) % 4: blob.append(0)
    gltf["buffers"] = [{"byteLength": len(blob)}]
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(blob)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "Uncle.glb")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    export(out)
    print(out, os.path.getsize(out), "байт,", sum(len(m["i"]) // 3 for m in MESH.values()), "треугольников")