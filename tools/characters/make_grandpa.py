"""Grandpa for Anton Horror. Writes Grandpa.glb directly (no Blender needed).

    python make_grandpa.py [output.glb]      requires: numpy, pillow

Coordinates are glTF/Godot: +Y up, face towards +Z (same as Granny.glb), +X = his left.
"""
import io, json, math, struct, sys
import numpy as np
from PIL import Image

rng = np.random.default_rng(13)
V = lambda *a: np.array(a, float)

def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

# ================= textures =================
def noise(h, w, cells):
    g = rng.random((cells + 1, cells + 1))
    def axis(n):
        x = np.linspace(0, cells - 1e-4, n); i = x.astype(int); f = x - i
        return i, f * f * (3 - 2 * f)
    (iy, fy), (ix, fx) = axis(h), axis(w)
    a = g[iy][:, ix] * (1 - fx) + g[iy][:, ix + 1] * fx
    b = g[iy + 1][:, ix] * (1 - fx) + g[iy + 1][:, ix + 1] * fx
    return a * (1 - fy[:, None]) + b * fy[:, None]

def blend(rgb, mask, colour):
    w = np.clip(mask, 0, 1)[..., None]
    rgb[:] = rgb * (1 - w) + np.array(colour) * w

def cloth(base, size=256, plaid=None, patches=0, ribs=False):
    rgb = np.array(base)[None, None, :] * (0.74 + 0.5 * noise(size, size, 14)[..., None])
    rgb *= (0.88 + 0.24 * rng.random((size, size)))[..., None]     # weave
    yy, xx = np.mgrid[0:size, 0:size]
    if plaid:
        for coord in (xx, yy):
            blend(rgb, ((coord % 40) < 7) * 0.45, plaid)
            blend(rgb, ((coord % 40) == 22) * 0.6, plaid)
    if ribs:
        rgb *= (1 - 0.16 * ((xx % 7) < 2))[..., None]
    for _ in range(patches):
        x, y = rng.integers(20, size - 70, 2); w, h = rng.integers(30, 55, 2)
        inside = (xx >= x) & (xx < x + w) & (yy >= y) & (yy < y + h)
        rgb[inside] = rgb[inside] * 0.55 + np.array(base) * 0.85 * np.array([1.25, 1.05, 0.8]) * 0.6
        edge = inside & ((abs(xx - x - 3) < 1) | (abs(xx - x - w + 4) < 1) | (abs(yy - y - 3) < 1) | (abs(yy - y - h + 4) < 1))
        blend(rgb, edge * ((xx + yy) % 8 < 5), (0.45, 0.40, 0.30))
    blend(rgb, (noise(size, size, 5) - 0.55) * 1.3, (0.10, 0.08, 0.06))  # grime
    return rgb

SKIN = (0.64, 0.50, 0.42)
def skin(size=256):
    rgb = np.array(SKIN)[None, None, :] * (0.84 + 0.3 * noise(size, size, 16)[..., None])
    rgb += (noise(size, size, 48)[..., None] - 0.5) * np.array([0.12, 0.04, 0.03])
    blend(rgb, (noise(size, size, 30) - 0.72) * 2.5, (0.36, 0.22, 0.14))  # age spots
    return rgb

# ================= head shape =================
HEAD_C = V(0, 1.640, 0.185)          # skull centre in the rest pose
HEAD_R = V(0.096, 0.128, 0.106)

def head_point(d):
    """Point on the sculpted head for unit directions d[...,3] (features are gaussian bumps)."""
    p = d * HEAD_R
    x, y, z = p[..., 0].copy(), p[..., 1].copy(), p[..., 2].copy()
    front = ramp(d[..., 2], 0.1, 0.6)
    # narrow, long jaw
    low = ramp(-y, 0.02, 0.12)
    x *= 1 - 0.30 * low
    def g(cx, cy, rx, ry):
        return np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)) * front
    dz = 0.014 * g(0, 0.030, 0.075, 0.013)                      # brow ridge
    for s in (-1, 1):
        dz -= 0.027 * g(s * 0.034, 0.004, 0.020, 0.016)         # deep eye sockets
        dz += 0.008 * g(s * 0.056, -0.022, 0.020, 0.014)        # cheekbone
        dz -= 0.014 * g(s * 0.050, -0.056, 0.022, 0.022)        # hollow cheek
        dz -= 0.004 * g(s * 0.031, -0.052, 0.007, 0.022)        # smile fold
    dz += 0.012 * g(0, -0.108, 0.027, 0.019)                    # chin
    dz -= 0.007 * g(0, -0.070, 0.034, 0.007)                    # mouth slit
    for k, fy in enumerate((0.052, 0.066, 0.080)):
        dz -= 0.0022 * g(0, fy, 0.050 - 0.005 * k, 0.0028)      # forehead furrows
    return np.stack([x, y, z + dz], -1) + HEAD_C

def face_texture(size=1024):
    # u = angle around head (0.5 = face), v = elevation (0 = crown, 1 = under chin)
    v, u = np.mgrid[0:size, 0:size] / (size - 1.0)
    a, e = (u - 0.5) * 2 * math.pi, (0.5 - v) * math.pi
    d = np.stack([np.cos(e) * np.sin(a), np.sin(e), np.cos(e) * np.cos(a)], -1)
    p = head_point(d) - HEAD_C
    x, y = p[..., 0], p[..., 1]
    front = ramp(d[..., 2], 0.05, 0.35)
    rgb = skin(size)
    def blot(cx, cy, rx, ry, colour, s):
        blend(rgb, np.clip(1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2, 0, 1) * s * front, colour)
    def line(x0, y0, x1, y1, width, s, bend=0.0, colour=(0.20, 0.10, 0.09)):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        dist = np.hypot(x - x0 - t * dx, y - y0 - t * dy - bend * np.sin(t * math.pi))
        blend(rgb, np.clip(1 - dist / width, 0, 1) * s * front, colour)
    for s in (-1, 1):
        blot(s * .034, .004, .033, .027, (0.17, 0.08, 0.09), .95)     # sockets
        blot(s * .036, -.017, .027, .010, (0.34, 0.16, 0.22), .7)     # bags
        blot(s * .050, -.058, .028, .030, (0.34, 0.22, 0.19), .5)
        blot(s * .060, -.026, .024, .016, (0.62, 0.32, 0.28), .4)
        line(s * .012, -.020, s * .055, -.020, .0028, .7, -.006)
        line(s * .018, -.028, s * .058, -.030, .0022, .5, -.006)
        line(s * .017, -.038, s * .044, -.084, .0034, .8, .003)       # nose to mouth
        line(s * .058, .004, s * .080, .016, .0022, .7)               # crow's feet
        line(s * .058, -.002, s * .082, -.004, .0022, .7)
        line(s * .058, -.008, s * .078, -.024, .0022, .6)
        line(s * .060, -.040, s * .045, -.095, .0025, .45, .004)
        line(s * .006, .050, s * .010, .024, .0024, .7)               # frown
    for k, hy in enumerate((.052, .066, .080)):
        line(-.056 + k * .006, hy, .056 - k * .008, hy + .002, .0030, .6, .004 - .003 * k)
    # crooked grin: left corner pulled higher
    blot(.001, -.070, .040, .010, (0.34, 0.13, 0.13), .9)
    line(-.036, -.072, .000, -.070, .0042, 1.0, -.003, (0.07, 0.02, 0.02))
    line(.000, -.070, .040, -.060, .0042, 1.0, -.008, (0.07, 0.02, 0.02))
    for tx in np.linspace(-.030, .030, 9):
        line(tx, -.060, tx * 1.08, -.084, .0014, .45)
    # grey stubble
    stub = ramp(-y, .050, .075) * front * (rng.random((size, size)) > .80)
    blend(rgb, stub * .75, (0.50, 0.49, 0.47))
    return rgb

# ================= skeleton =================
BONES, POS = [], {}
def bone(name, pos, parent=None):
    BONES.append((name, parent)); POS[name] = np.array(pos, float)

bone("hips", (0, .880, 0))
bone("spine", (0, 1.020, .000), "hips")
bone("chest", (0, 1.210, .030), "spine")
bone("neck", (0, 1.450, .110), "chest")
bone("head", (0, 1.545, .160), "neck")
bone("jaw", (0, 1.585, .175), "head")
for s, t in ((1, "L"), (-1, "R")):
    bone("upperarm." + t, (s * .195, 1.385, .065), "chest")
    bone("forearm." + t, (s * .262, 1.100, .050), "upperarm." + t)
    bone("hand." + t, (s * .285, .845, .130), "forearm." + t)
    bone("fingers." + t, (s * .292, .762, .150), "hand." + t)
    bone("fingers_tip." + t, (s * .294, .718, .148), "fingers." + t)
    bone("thumb." + t, (s * .262, .815, .138), "hand." + t)
    bone("thigh." + t, (s * .095, .870, 0), "hips")
    bone("shin." + t, (s * .100, .475, .022), "thigh." + t)
    bone("foot." + t, (s * .102, .085, -.005), "shin." + t)
INDEX = {n: i for i, (n, _) in enumerate(BONES)}

# ================= geometry =================
PARTS = {}                            # material -> list of (verts, uvs, faces, weights, normals)

def add(mat, verts, uvs, faces, weights):
    verts, faces = np.array(verts, float), np.array(faces, int)
    # smooth normals, shared across UV seams
    keys = {}
    ids = np.array([keys.setdefault(tuple(np.round(v, 5)), len(keys)) for v in verts])
    fn = np.cross(verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]])
    acc = np.zeros((len(keys), 3))
    for k in range(3):
        np.add.at(acc, ids[faces[:, k]], fn)
    n = acc[ids]; length = np.linalg.norm(n, axis=1, keepdims=True)
    n = np.where(length > 1e-12, n / np.maximum(length, 1e-12), (0, 1, 0))
    W = [weights(v) if callable(weights) else {weights: 1.0} for v in verts]
    PARTS.setdefault(mat, []).append((verts, np.array(uvs, float), faces, W, n))

def grid(mat, pts, uvs, weights, caps=False):
    """pts[rows, cols, 3] -> triangle strip surface, faces turned outwards."""
    rows, cols = pts.shape[:2]
    verts = pts.reshape(-1, 3).tolist(); uv = uvs.reshape(-1, 2).tolist()
    faces = []
    for i in range(rows - 1):
        for j in range(cols - 1):
            a = i * cols + j
            faces += [(a, a + 1, a + cols + 1), (a, a + cols + 1, a + cols)]
    if caps:
        for row, flip in ((0, True), (rows - 1, False)):
            c = len(verts); verts.append(pts[row, :-1].mean(0).tolist()); uv.append(uvs[row].mean(0).tolist())
            for j in range(cols - 1):
                a, b = row * cols + j, row * cols + j + 1
                faces.append((c, b, a) if flip else (c, a, b))
    P, F = np.array(verts), np.array(faces)
    tri = P[F]
    volume = np.einsum("ij,ij->i", tri[:, 0] - P.mean(0), np.cross(tri[:, 1] - P.mean(0), tri[:, 2] - P.mean(0))).sum()
    if volume < 0:
        F = F[:, ::-1]
    add(mat, verts, uv, F, weights)

def loft(mat, rings, weights, seg=20, caps=True, arc=(0, 2 * math.pi), wrinkle=0.0, sub=3):
    """rings: (centre, rx, rz) along a path. Smoothly subdivided (Catmull-Rom)."""
    R = np.array([[*c, rx, rz] for c, rx, rz in rings], float)
    ext = np.vstack([2 * R[0] - R[1], R, 2 * R[-1] - R[-2]])
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1:i + 3]
        for t in np.arange(sub) / sub:
            out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    R = np.array(out + [R[-1]])
    pts = np.zeros((len(R), seg + 1, 3)); uvs = np.zeros((len(R), seg + 1, 2))
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R[:, :3], axis=0), axis=1))]
    closed = arc[1] - arc[0] > 6.28
    for i, row in enumerate(R):
        c, rx, rz = row[:3], max(row[3], 1e-4), max(row[4], 1e-4)
        axis = R[min(i + 1, len(R) - 1), :3] - R[max(i - 1, 0), :3]
        axis /= np.linalg.norm(axis)
        if axis[1] < 0 or (abs(axis[1]) < 1e-3 and axis[2] < 0):
            axis = -axis
        side = V(1, 0, 0) - axis * axis[0]
        if np.linalg.norm(side) < .2:
            side = V(0, 0, 1) - axis * axis[2]
        side /= np.linalg.norm(side)
        front = np.cross(side, axis)
        for j in range(seg + 1):
            a = arc[0] + (arc[1] - arc[0]) * j / seg          # a = 0 is the front
            k = 1 + wrinkle * (math.sin(5 * a + i * 1.9) * math.sin(i * 1.3 + 2 * a))
            pts[i, j] = c + side * math.sin(a) * rx * k + front * math.cos(a) * rz * k
            uvs[i, j] = (j / seg * max(1, round(2 * math.pi * R[:, 3].max() / .35)), length[i] / .35)
    grid(mat, pts, uvs, weights, caps and closed)

def ellipsoid(mat, c, r, weights, seg=16, rows=10):
    e = np.linspace(-math.pi / 2, math.pi / 2, rows); a = np.linspace(-math.pi, math.pi, seg + 1)
    A, E = np.meshgrid(a, e)
    d = np.stack([np.cos(E) * np.sin(A), np.sin(E), np.cos(E) * np.cos(A)], -1)
    grid(mat, np.array(c) + d * np.array(r), np.stack([A / math.pi, E / math.pi], -1), weights)

def chain(pairs, width):
    """Blend between bones along height: pairs = [(y_boundary, bone_below)], top bone last."""
    ys = [p[0] for p in pairs[:-1]]; names = [p[1] for p in pairs]
    def f(v):
        w = {names[0]: 1.0}
        for y, above in zip(ys, names[1:]):
            t = float(ramp(v[1], y - width, y + width))
            w = {k: q * (1 - t) for k, q in w.items()}
            w[above] = w.get(above, 0) + t
        return w
    return f

torso_w = chain([(.93, "hips"), (1.07, "spine"), (1.25, "chest"), (None, "chest")], .07)

def surf(y, a, extra=0.0):
    """Point on the front of the vest (for buttons, rope, lapels)."""
    Y = [r[0][1] for r in VEST]
    cz = np.interp(y, Y, [r[0][2] for r in VEST]); rx = np.interp(y, Y, [r[1] for r in VEST]); rz = np.interp(y, Y, [r[2] for r in VEST])
    return V(math.sin(a) * (rx + extra), y, cz + math.cos(a) * (rz + extra))

# ---- torso: shirt under an open, patched vest
SHIRT = [((0, .90, 0), .135, .100), ((0, 1.00, .000), .126, .092), ((0, 1.13, .010), .138, .098),
         ((0, 1.27, .030), .165, .115), ((0, 1.37, .045), .183, .112), ((0, 1.43, .075), .140, .095),
         ((0, 1.47, .110), .060, .062)]
loft("shirt", SHIRT, torso_w, seg=40, wrinkle=.02)
VEST = [((0, .93, 0), .152, .116), ((0, 1.02, .000), .140, .106), ((0, 1.14, .010), .154, .112),
        ((0, 1.27, .030), .180, .129), ((0, 1.37, .045), .197, .126), ((0, 1.425, .070), .160, .108),
        ((0, 1.458, .100), .088, .078)]
loft("vest", VEST, torso_w, seg=40, arc=(.34, 2 * math.pi - .34), caps=False, wrinkle=.025)
for s in (-1, 1):                                        # vest edges and collar points
    loft("leather", [(surf(y, s * .34, .002), .008, .006) for y in (.93, 1.02, 1.14, 1.27, 1.37, 1.425)], torso_w, seg=8)
    loft("shirt", [((s * .030, 1.475, .172), .006, .006), ((s * .048, 1.445, .180), .026, .008),
                   ((s * .072, 1.395, .178), .004, .003)], "chest", seg=10)
for y in (1.05, 1.13, 1.21, 1.29):
    ellipsoid("button", surf(y, -.40, .006), (.012, .012, .006), torso_w, 10, 6)
    ellipsoid("button", (0, y, np.interp(y, [r[0][1] for r in SHIRT], [r[0][2] + r[2] for r in SHIRT])), (.008, .008, .004), torso_w, 8, 5)
# rope belt with a knot and two loose ends
ring = [surf(.972, a, .007) for a in np.linspace(0, 2 * math.pi, 25)]
loft("rope", [(p, .011, .011) for p in ring], torso_w, seg=8, caps=False, sub=2)
ellipsoid("rope", surf(.972, .12, .016), (.024, .020, .016), "hips")
for s, L in ((-1, .17), (1, .23)):
    k = surf(.972, .12, .020)
    loft("rope", [(k, .008, .008), (k + V(s * .020, -.07, .012), .008, .008), (k + V(s * .032, -L, .012), .006, .006),
                  (k + V(s * .038, -L - .03, .012), .011, .011)], "hips", seg=8)

# ---- neck with tendons and adam's apple
neck_w = chain([(1.47, "chest"), (1.56, "neck"), (None, "head")], .03)
loft("skin", [((0, 1.43, .095), .056, .054), ((0, 1.49, .128), .043, .045), ((0, 1.55, .160), .045, .048),
              ((0, 1.60, .172), .052, .055)], neck_w, seg=20, arc=(math.pi, 3 * math.pi))
ellipsoid("skin", (0, 1.500, .172), (.011, .017, .011), neck_w)
for s in (-1, 1):
    loft("skin", [((s * .042, 1.57, .165), .009, .009), ((s * .026, 1.50, .162), .008, .008),
                  ((s * .014, 1.445, .150), .007, .007)], neck_w, seg=8)

# ---- head
def head_w(v):
    t = float(ramp(1.578 - v[1], 0, .022) * ramp(v[2], .19, .24))
    return {"head": 1 - t, "jaw": t}
A, E = np.meshgrid(np.linspace(-math.pi, math.pi, 97), np.linspace(math.pi / 2, -math.pi / 2, 73))
D = np.stack([np.cos(E) * np.sin(A), np.sin(E), np.cos(E) * np.cos(A)], -1)
grid("face", head_point(D), np.stack([A / (2 * math.pi) + .5, .5 - E / math.pi], -1), head_w)

def on_face(x, y, out=0.0):
    """Point on the face surface at head-local x, y."""
    d = V(x / HEAD_R[0], y / HEAD_R[1], 0); d[2] = math.sqrt(max(0, 1 - d[0] ** 2 - d[1] ** 2))
    for _ in range(12):
        p = head_point(d / np.linalg.norm(d)) - HEAD_C
        d[0] += (x - p[0]) / HEAD_R[0]; d[1] += (y - p[1]) / HEAD_R[1]
        d[2] = math.sqrt(max(.01, 1 - d[0] ** 2 - d[1] ** 2))
    p = head_point(d / np.linalg.norm(d))
    return p + V(0, 0, out)

# big hooked nose
base = on_face(0, 0)[2]
loft("nose", [((0, 1.657, base - .006), .008, .006), ((0, 1.638, base + .010), .010, .011),
              ((0, 1.618, base + .026), .014, .015), ((0, 1.600, base + .033), .022, .019),
              ((0, 1.587, base + .022), .016, .012), ((0, 1.584, base - .004), .006, .004)], "head", seg=18)
for s in (-1, 1):
    ellipsoid("nose", (s * .017, 1.595, base + .012), (.013, .012, .014), "head")
    ellipsoid("pupil", (s * .010, 1.586, base + .022), (.0055, .0025, .006), "head", 8, 6)
# eyes sunk in the sockets, small pale irises
for s in (-1, 1):
    c = on_face(s * .034, .003, -.007)
    ellipsoid("eye", c, (.0155, .0125, .012), "head", 20, 12)
    ellipsoid("iris", c + V(-s * .001, -.001, .0108), (.0058, .0058, .003), "head", 14, 8)
    ellipsoid("pupil", c + V(-s * .001, -.001, .0134), (.0024, .0024, .0012), "head", 10, 6)
    for dy, lift, r in ((.008, .006, .0050), (-.009, -.005, .0036)):      # heavy lids
        loft("skin", [(c + V(-.018, 0, .004), r * .6, r * .6), (c + V(-.008, dy * .9, .0125), r, r),
                      (c + V(.008, dy, .0125), r, r), (c + V(.018, .001, .003), r * .6, r * .6)], "head", seg=8)
# bushy eyebrows: a thick tuft plus wild hairs, angry slant
for s in (-1, 1):
    path = [on_face(s * x, y, .006) for x, y in ((.007, .019), (.024, .030), (.044, .037), (.064, .033))]
    loft("hair", [(p, r, r) for p, r in zip(path, (.0055, .0090, .0085, .002))], "head", seg=10, wrinkle=.3)
    for k in range(18):
        x = .010 + .056 * k / 17
        p = on_face(s * x, .021 + .016 * math.sin(k / 17 * 2.4), .008)
        q = p + V(s * (.008 + .012 * rng.random()), .004 + .014 * rng.random(), .006 * rng.random())
        loft("hair", [(p, .0028, .0028), ((p + q) / 2 + V(0, .002, .004), .0019, .0019), (q, .0004, .0004)], "head", seg=5, sub=1)
# drooping moustache and yellow teeth
for s in (-1, 1):
    loft("hair", [(on_face(s * .003, -.054, .007), .007, .006), (on_face(s * .024, -.058, .007), .0080, .0050),
                  (on_face(s * .043, -.069, .004), .0045, .0035), (on_face(s * .047, -.090, .003), .0008, .0008)],
         "head", seg=10, wrinkle=.25)
for x, y, h in ((-.021, -.0715, .0048), (-.008, -.0690, .0062), (.011, -.0680, .0040), (.024, -.0650, .0055)):
    ellipsoid("tooth", on_face(x, y, .0022), (.0042, h, .0028), "head", 8, 6)
# big ears
for s in (-1, 1):
    c = HEAD_C + V(s * .097, -.004, -.006)
    ellipsoid("skin", c, (.010, .037, .022), "head")
    rim = [c + V(s * .008, .034 * math.cos(a), .019 * math.sin(a)) for a in np.linspace(.3, -3.6, 9)]
    loft("skin", [(p, .0062, .0062) for p in rim], "head", seg=8)
    ellipsoid("skin", c + V(s * .006, -.035, .002), (.008, .012, .011), "head")
# thin grey hair: bald crown, ragged fringe on the sides and back, a few long strands
def scalp(a, e, out):
    d = V(math.cos(e) * math.sin(a), math.sin(e), math.cos(e) * math.cos(a))
    return head_point(d) + d * out
for k in range(230):
    a = rng.uniform(1.35, 2 * math.pi - 1.35); e = rng.uniform(-.30, .48)
    p = scalp(a, e, .001)
    q = scalp(a + rng.uniform(-.10, .10), e - rng.uniform(.18, .34), .008 + .012 * rng.random())
    r = q + V(rng.uniform(-.012, .012), -rng.uniform(.010, .050), rng.uniform(-.012, .006))
    loft("hair", [(p, .0034, .0017), (q, .0028, .0014), (r, .0003, .0003)], "head", seg=4, sub=2)
for k in range(9):
    a = rng.uniform(-1.3, 1.3); x = rng.uniform(-.4, .4)
    loft("hair", [(scalp(a * .7, 1.05, 0), .0011, .0011), (scalp(a * .9 + x, 1.22, .022), .0009, .0009),
                  (scalp(a * 1.4 + x, .80, .030), .0002, .0002)], "head", seg=4, sub=4)

# ---- arms and hands
for s, t in ((1, "L"), (-1, "R")):
    sh, el, wr = POS["upperarm." + t], POS["forearm." + t], POS["hand." + t]
    def arm_w(v, t=t, sh=sh, el=el):
        k = float(ramp(el[1] + .05 - v[1], 0, .10))
        c = float(ramp(v[1], sh[1] - .06, sh[1] + .03) * ramp(.215 - abs(v[0]), 0, .06))
        return {"upperarm." + t: (1 - k) * (1 - c), "forearm." + t: k, "chest": (1 - k) * c}
    lerp = lambda a, b, f: a + (b - a) * f
    loft("shirt", [(sh + V(-s * .030, .032, 0), .016, .030), (sh + V(-s * .012, .012, 0), .044, .054), (lerp(sh, el, .16), .053, .058), (lerp(sh, el, .45), .045, .047),
                   (lerp(sh, el, .88), .040, .041), (el, .042, .043), (lerp(el, wr, .15), .039, .040),
                   (lerp(el, wr, .62), .032, .032)], arm_w, seg=20, wrinkle=.07)
    loft("shirt", [(lerp(el, wr, f), .037, .037) for f in (.58, .66)], "forearm." + t, seg=20, wrinkle=.04)   # rolled cuff
    wrist_w = lambda v, t=t, wr=wr: (lambda k: {"forearm." + t: 1 - k, "hand." + t: k})(float(ramp(wr[1] + .02 - v[1], 0, .04)))
    d = (wr - el) / np.linalg.norm(wr - el)
    loft("skin", [(lerp(el, wr, .55), .026, .026), (lerp(el, wr, .85), .019, .018), (wr, .022, .016),
                  (wr + d * .018, .026, .017)], wrist_w, seg=14)
    knuckle = POS["fingers." + t]
    loft("skin", [(wr, .022, .016), (lerp(wr, knuckle, .5), .041, .019), (knuckle + V(0, .004, -.001), .042, .015),
                  (knuckle + V(0, -.008, 0), .034, .008)], "hand." + t, seg=16)
    for k, length in enumerate((.088, .108, .114, .092)):          # index -> little finger
        root = knuckle + V(s * (k - 1.5) * .021, .004, 0)
        mid = root + V(0, -.044 * length / .1, -.002)
        tip = mid + V(0, -.036 * length / .1, -.014)
        def fw(v, t=t, a=knuckle[1], b=mid[1]):
            p = float(ramp(a + .006 - v[1], 0, .012)); q = float(ramp(b + .008 - v[1], 0, .016))
            return {"hand." + t: 1 - p, "fingers." + t: p * (1 - q), "fingers_tip." + t: p * q}
        loft("skin", [(root, .0100, .0100), (lerp(root, mid, .5), .0078, .0078), (mid, .0096, .0096),
                      (lerp(mid, tip, .55), .0070, .0070), (tip, .0072, .0068)], fw, seg=10)
        loft("nail", [(tip + V(0, .006, .006), .0055, .003), (tip + V(0, -.010, .003), .0044, .0022),
                      (tip + V(0, -.024, -.010), .0005, .0005)], "fingers_tip." + t, seg=8)
    t0 = wr + V(-s * .016, -.022, .006); t1 = POS["thumb." + t] + V(-s * .012, -.012, .006); t2 = t1 + V(s * .002, -.036, -.016)
    tw = lambda v, t=t: (lambda k: {"hand." + t: 1 - k, "thumb." + t: k})(float(ramp(.835 - v[1], 0, .025)))
    loft("skin", [(t0, .016, .014), (t1, .0125, .0115), (lerp(t1, t2, .5), .0090, .0090), (t2, .0080, .0075)], tw, seg=10)
    loft("nail", [(t2 + V(0, .004, .006), .0055, .003), (t2 + V(0, -.016, -.004), .0005, .0005)], "thumb." + t, seg=8)

    # ---- legs: baggy trousers tucked into tall worn boots
    x = s * .10
    def leg_w(v, t=t):
        h = float(ramp(v[1], .79, .93)); k = float(ramp(.53 - v[1], 0, .11))
        return {"hips": h, "thigh." + t: (1 - h) * (1 - k), "shin." + t: (1 - h) * k}
    loft("trousers", [((x, .36, .012), .060, .062), ((x, .41, .018), .072, .076), ((x, .475, .024), .058, .062),
                      ((x, .55, .016), .064, .066), ((x, .70, .006), .075, .078), ((x * .95, .83, 0), .086, .092),
                      ((x * .75, .93, -.004), .080, .094)], leg_w, seg=24, wrinkle=.06)
    boot_w = lambda v, t=t: (lambda k: {"shin." + t: 1 - k, "foot." + t: k})(float(ramp(.13 - v[1], 0, .07)))
    loft("boot", [((x, .045, -.006), .054, .060), ((x, .110, -.006), .050, .056), ((x, .150, -.002), .056, .061),
                  ((x, .280, .008), .062, .068), ((x, .385, .014), .066, .071)], boot_w, seg=22, wrinkle=.035)
    loft("leather", [((x, y, .014), .071, .076) for y in (.372, .398)], "shin." + t, seg=22)
    loft("boot", [((x, .058, -.078), .040, .043), ((x, .066, -.050), .056, .056), ((x, .072, .010), .063, .060),
                  ((x, .056, .080), .061, .045), ((x, .048, .135), .052, .036), ((x, .042, .166), .026, .022)],
         "foot." + t, seg=22)
    loft("sole", [((x, .012, -.086), .040, .012), ((x, .012, -.055), .062, .012), ((x, .012, .070), .069, .012),
                  ((x, .012, .145), .055, .012), ((x, .012, .180), .022, .010)], "foot." + t, seg=18)
# trouser seat
loft("trousers", [((0, .815, -.004), .100, .085), ((0, .870, -.004), .146, .107), ((0, .950, 0), .134, .099)],
     chain([(.86, "hips"), (None, "hips")], .05), seg=36, wrinkle=.02)

# ================= materials =================
MATS = {  # name: (texture or colour, roughness)
    "face": (face_texture(), .72), "skin": (skin(), .72),
    "nose": (np.clip(skin() * np.array([.97, .91, .89]), 0, 1), .65),
    "shirt": (cloth((.16, .19, .22), plaid=(.07, .07, .09)), .95),
    "vest": (cloth((.23, .17, .11), size=512, patches=7), .95),
    "trousers": (cloth((.16, .15, .14), patches=2, ribs=True), .95),
    "boot": (cloth((.15, .11, .08)), .6), "leather": (cloth((.13, .08, .05)), .65),
    "rope": (cloth((.40, .32, .19), ribs=True), 1.0),
    "hair": (cloth((.56, .56, .54), size=64), .85),
    "sole": ((.02, .018, .016), .9), "button": ((.16, .12, .07), .5), "eye": ((.55, .50, .36), .25),
    "iris": ((.42, .50, .50), .15), "pupil": ((.004, .002, .002), .15),
    "tooth": ((.46, .36, .13), .35), "nail": ((.30, .24, .15), .4),
}

# ================= animation =================
def quat(rx=0, ry=0, rz=0):
    def q(axis, deg):
        h = math.radians(deg) / 2; v = [0, 0, 0, math.cos(h)]; v[axis] = math.sin(h); return v
    def mul(a, b):
        ax, ay, az, aw = a; bx, by, bz, bw = b
        return [aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx,
                aw*bz + ax*by - ay*bx + az*bw, aw*bw - ax*bx - ay*by - az*bz]
    return mul(q(2, rz), mul(q(1, ry), q(0, rx)))

def leg_ik(tag, hip_offset, foot_y, foot_z, pitch):
    """Two-bone IK in the side plane; returns X rotations for thigh, shin, foot."""
    H, K, F = POS["thigh." + tag], POS["shin." + tag], POS["foot." + tag]
    ang = lambda d: math.atan2(d[2], -d[1])
    L1 = np.linalg.norm((K - H)[1:]); L2 = np.linalg.norm((F - K)[1:])
    h = H + hip_offset; goal = V(h[0], foot_y, foot_z); v = goal - h
    dist = min(max(np.linalg.norm(v[1:]), abs(L1 - L2) + 1e-3), L1 + L2 - 1e-4)
    a1 = ang(v) + math.acos((L1**2 + dist**2 - L2**2) / (2 * L1 * dist))
    knee = h + V(0, -math.cos(a1), math.sin(a1)) * L1
    a2 = ang(goal - knee)
    thigh = -math.degrees(a1 - ang(K - H)); shin = -math.degrees(a2 - ang(F - K)) - thigh
    return thigh, shin, -thigh - shin + pitch

def legs(rot, offset, targets):
    for tag, (z, lift, pitch) in targets.items():
        tilt = math.sin(math.radians(pitch))          # keep the toe/heel above the floor
        lift += .17 * max(0, tilt) + .09 * max(0, -tilt)
        a, b, c = leg_ik(tag, offset, POS["foot." + tag][1] + lift, POS["foot." + tag][2] + z, pitch)
        rot["thigh." + tag] = (a, 0, 0); rot["shin." + tag] = (b, 0, 0); rot["foot." + tag] = (c, 0, 0)

def hands(rot, curl, thumb=None):
    for s, t in ((1, "L"), (-1, "R")):
        rot["fingers." + t] = (curl, 0, 0); rot["fingers_tip." + t] = (curl * 1.1, 0, 0)
        rot["thumb." + t] = (curl * .5, 0, -s * (thumb if thumb is not None else curl * .4))

def bump(t, c, w):
    d = (t - c + .5) % 1 - .5
    return math.exp(-(d / w) ** 2)

def idle(t):
    p = 2 * math.pi * t
    look = ramp(t, .10, .24) - 2 * ramp(t, .42, .60) + ramp(t, .78, .92)      # left, right, back
    twitch = bump(t, .68, .018)
    off = V(.010 * math.sin(p), -.022 + .004 * math.sin(2 * p), 0)
    rot = {"spine": (1.2 * math.sin(2 * p), 0, 0), "chest": (1.6 * math.sin(2 * p + .5), 4 * look, 0),
           "neck": (0, 10 * look, 0), "head": (-2 + math.sin(p), 22 * look, 7 * math.sin(p) + 14 * twitch),
           "jaw": (2 + 7 * bump(t, .3, .06), 0, 0)}
    for s, tg in ((1, "L"), (-1, "R")):
        rot["upperarm." + tg] = (1.8 * math.sin(2 * p + s), 0, 2 * s)
        rot["forearm." + tg] = (-6 - 2 * math.sin(2 * p + s), 0, 0)
    hands(rot, 8 + 22 * bump(t, .55, .05) + 4 * math.sin(3 * p))
    # keep the feet planted while the hips sway
    for s, tg in ((1, "L"), (-1, "R")):
        rot["thigh." + tg], rot["shin." + tg], rot["foot." + tg] = [(a, 0, 0) for a in leg_ik(tg, off * V(0, 1, 1), POS["foot." + tg][1], POS["foot." + tg][2], 0)]
        lean = math.degrees(math.atan2(off[0], POS["hips"][1] - .10))
        rot["thigh." + tg] = (rot["thigh." + tg][0], 0, lean)
        rot["foot." + tg] = (rot["foot." + tg][0], 0, -lean)
    return rot, off

def foot_path(phase, stride, stance, lift):
    u = phase % 1
    if u < stance:                                    # on the ground, sliding back at constant speed
        return stride * (.5 - u / stance), 0.0, 0.0
    k = (u - stance) / (1 - stance)
    return (stride * (-.5 + (1 - math.cos(math.pi * k)) / 2), lift * math.sin(math.pi * k),
            22 * math.sin(2 * math.pi * k))

WALK = dict(dur=1.4, stride=.40, stance=.62, lift=.065)
RUN = dict(dur=.64, stride=.66, stance=.36, lift=.20)

def walk(t):
    p = 2 * math.pi * t
    off = V(.016 * math.sin(p), -.045 + .014 * math.cos(2 * p - .4), 0)
    rot = {"spine": (6, 0, 0), "chest": (5 + 1.5 * math.cos(2 * p), 5 * math.sin(p), 0), "neck": (-2, 0, 0),
           "head": (-7 - 1.5 * math.cos(2 * p), -5 * math.sin(p), 6), "jaw": (3, 0, 0)}
    legs(rot, off * V(0, 1, 1), {"L": foot_path(t, WALK["stride"], WALK["stance"], WALK["lift"]),
                                  "R": foot_path(t + .5, WALK["stride"], WALK["stance"], WALK["lift"])})
    for s, tg in ((1, "L"), (-1, "R")):           # arm swings opposite to the same-side leg
        rot["upperarm." + tg] = (-4 + s * 13 * math.cos(p), 0, 3 * s)
        rot["forearm." + tg] = (-14 + s * 7 * math.cos(p), 0, 0)
    hands(rot, 16)
    return rot, off

def run(t):
    p = 2 * math.pi * t
    off = V(0, -.095 + .030 * math.cos(4 * math.pi * (t - .43)), 0)
    rot = {"spine": (13, 0, 0), "chest": (12 + 3 * math.cos(2 * p), 8 * math.sin(p), 0), "neck": (-10, 0, 0),
           "head": (-20 - 2 * math.cos(2 * p), -7 * math.sin(p), 5 * math.sin(p)), "jaw": (15 + 4 * math.sin(2 * p), 0, 0)}
    legs(rot, off, {"L": foot_path(t, RUN["stride"], RUN["stance"], RUN["lift"]),
                    "R": foot_path(t + .5, RUN["stride"], RUN["stance"], RUN["lift"])})
    for s, tg in ((1, "L"), (-1, "R")):           # both arms reaching for the player, clawing
        rot["upperarm." + tg] = (-68 + s * 20 * math.cos(p), -s * 4, 6 * s)
        rot["forearm." + tg] = (-32 - s * 14 * math.cos(p), 0, 0)
        rot["hand." + tg] = (8 * math.sin(p * 2), 0, 0)
    hands(rot, 24 + 8 * math.sin(2 * p), 6)
    return rot, off

def smooth_keys(t, keys):
    T = [k[0] for k in keys]
    i = max(0, min(len(T) - 2, np.searchsorted(T, t, "right") - 1))
    f = float(ramp(t, T[i], T[i + 1]))
    return keys[i][1] * (1 - f) + keys[i + 1][1] * f

def catch(t):
    # columns: wind-up open arms, then lunge, clamp and shake
    K = lambda *v: np.array(v, float)
    #          arm_x arm_y elbow spine  head  jaw curl  drop  step
    keys = [(0,    K(0,   0,   -6,   0,    0,    0,   8,  -.022, 0)),
            (.28,  K(-50, 34,  -30, -6,   -4,   10, -8,  -.040, 0)),
            (.50,  K(-90, -10, -12,  16,  -20,  24,  6,  -.100, 1)),
            (.64,  K(-78, -17, -38,  13,  -16,  20,  48, -.092, 1)),
            (1.0,  K(-72, -17, -52,  10,  -14,  22,  52, -.085, 1))]
    ax, ay, el, sp, hd, jaw, curl, drop, step = smooth_keys(t, keys)
    shake = math.sin(t * 60) * float(ramp(t, .66, .76) * ramp(1 - t, 0, .08))
    off = V(0, drop, .07 * step)
    rot = {"spine": (sp, 0, 0), "chest": (sp * .7, 2 * shake, 0), "neck": (hd * .4, 0, 0),
           "head": (hd + 2 * shake, 3 * shake, 9 * step), "jaw": (jaw, 0, 0)}
    stepping = float(ramp(t, .28, .50))
    legs(rot, off, {"L": (.24 * stepping, .09 * math.sin(math.pi * stepping), 0), "R": (-.06 * stepping, 0, 0)})
    for s, tg in ((1, "L"), (-1, "R")):
        rot["upperarm." + tg] = (ax, s * ay, s * 3)
        rot["forearm." + tg] = (el + 3 * shake, 0, 0)
    hands(rot, curl, curl * .45 if curl > 0 else 20)
    return rot, off

ANIMS = [("Idle-loop", 4.0, idle, True), ("Walk-loop", WALK["dur"], walk, True),
         ("Run-loop", RUN["dur"], run, True), ("Catch", 1.2, catch, False)]

# ================= GLB writer =================
def write(path):
    bin_ = bytearray()
    g = {"asset": {"version": "2.0", "generator": "make_grandpa.py"}, "scene": 0, "bufferViews": [],
         "accessors": [], "images": [], "textures": [], "materials": [],
         "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]}
    def view(data, target=None):
        while len(bin_) % 4:
            bin_.append(0)
        v = {"buffer": 0, "byteOffset": len(bin_), "byteLength": len(data)}
        if target:
            v["target"] = target
        bin_.extend(data); g["bufferViews"].append(v)
        return len(g["bufferViews"]) - 1
    def acc(a, ctype, kind, target=None, minmax=False):
        a = np.ascontiguousarray(a, {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}[ctype])
        d = {"bufferView": view(a.tobytes(), target), "componentType": ctype, "count": len(a), "type": kind}
        if minmax:
            b = a.reshape(len(a), -1)
            d["min"], d["max"] = b.min(0).tolist(), b.max(0).tolist()
        g["accessors"].append(d)
        return len(g["accessors"]) - 1
    prims = []
    for name, (look, rough) in MATS.items():
        pbr = {"metallicFactor": 0.0, "roughnessFactor": rough}
        if isinstance(look, np.ndarray):
            png = io.BytesIO()
            Image.fromarray((np.clip(look, 0, 1) * 255).astype(np.uint8)).save(png, "PNG", optimize=True)
            g["images"].append({"name": name, "mimeType": "image/png", "bufferView": view(png.getvalue())})
            g["textures"].append({"source": len(g["images"]) - 1, "sampler": 0})
            pbr["baseColorTexture"] = {"index": len(g["textures"]) - 1}
        else:
            lin = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in look]
            pbr["baseColorFactor"] = [*lin, 1.0]
        g["materials"].append({"name": name.capitalize(), "pbrMetallicRoughness": pbr})
        P, N, U, J, W, F, n = [], [], [], [], [], [], 0
        for verts, uvs, faces, weights, normals in PARTS[name]:
            P.append(verts); N.append(normals); U.append(uvs); F.append(faces + n); n += len(verts)
            for w in weights:
                top = sorted(((v, INDEX[k]) for k, v in w.items() if v > 1e-4), reverse=True)[:4]
                total = sum(v for v, _ in top)
                top = [(v / total, i) for v, i in top] + [(0, 0)] * (4 - len(top))
                W.append([v for v, _ in top]); J.append([i for _, i in top])
        attrs = {"POSITION": acc(np.vstack(P), 5126, "VEC3", 34962, True), "NORMAL": acc(np.vstack(N), 5126, "VEC3", 34962),
                 "TEXCOORD_0": acc(np.vstack(U), 5126, "VEC2", 34962), "JOINTS_0": acc(J, 5121, "VEC4", 34962),
                 "WEIGHTS_0": acc(W, 5126, "VEC4", 34962)}
        prims.append({"attributes": attrs, "indices": acc(np.vstack(F).ravel(), 5125, "SCALAR", 34963),
                      "material": len(g["materials"]) - 1})
    nodes = []
    for name, parent in BONES:
        nodes.append({"name": name, "translation": (POS[name] - (POS[parent] if parent else 0)).tolist()})
    for i, (name, parent) in enumerate(BONES):
        if parent:
            nodes[INDEX[parent]].setdefault("children", []).append(i)
    n = len(BONES)
    ibm = []
    for name, _ in BONES:
        m = np.eye(4); m[:3, 3] = -POS[name]; ibm.append(m.T.ravel())        # column-major
    nodes.append({"name": "GrandpaMesh", "mesh": 0, "skin": 0})
    nodes.append({"name": "GrandpaRig", "children": [INDEX["hips"], n]})
    g["nodes"] = nodes
    g["scenes"] = [{"nodes": [n + 1]}]
    g["meshes"] = [{"name": "GrandpaMesh", "primitives": prims}]
    g["skins"] = [{"name": "GrandpaRig", "joints": list(range(n)), "skeleton": INDEX["hips"],
                   "inverseBindMatrices": acc(ibm, 5126, "MAT4")}]
    g["animations"] = []
    for name, dur, fn, loop in ANIMS:
        count = round(dur * 30) + 1
        times = np.linspace(0, dur, count)
        frames = [fn(i / (count - 1)) for i in range(count)]
        if loop:
            frames[-1] = frames[0]
        time_acc = acc(times, 5126, "SCALAR", minmax=True)
        an = {"name": name, "channels": [], "samplers": []}
        def channel(node, path_, data, kind):
            an["samplers"].append({"input": time_acc, "output": acc(data, 5126, kind), "interpolation": "LINEAR"})
            an["channels"].append({"sampler": len(an["samplers"]) - 1, "target": {"node": node, "path": path_}})
        for i, (bname, _) in enumerate(BONES):
            channel(i, "rotation", [quat(*f[0].get(bname, (0, 0, 0))) for f in frames], "VEC4")
        channel(INDEX["hips"], "translation", [POS["hips"] + f[1] for f in frames], "VEC3")
        g["animations"].append(an)
    while len(bin_) % 4:
        bin_.append(0)
    g["buffers"] = [{"byteLength": len(bin_)}]
    js = json.dumps(g, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(bin_)))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js)
        f.write(struct.pack("<I4s", len(bin_), b"BIN\0") + bin_)
    tris = sum(len(p[2]) for l in PARTS.values() for p in l)
    print(f"{path}: {tris} triangles, {n} bones, animations: {[a[0] for a in ANIMS]}")
    for label, c in (("walk", WALK), ("run", RUN)):
        print(f"  matching {label} speed: {c['stride'] / (c['stance'] * c['dur']):.2f} m/s")

if __name__ == "__main__":
    write(sys.argv[1] if len(sys.argv) > 1 else "Grandpa.glb")