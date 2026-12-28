"""Two-storey village house for Anton Horror -> House.glb   (pip install numpy pillow)

Metres, +Y up, front door faces +Z. Godot name suffixes: -col = mesh + collision,
-colonly = invisible collision. Break_* = breakable prop, Hide_* = hiding spot, Light_* = lamp.
"""
import io, json, math, struct, sys
import numpy as np
from PIL import Image

rng = np.random.default_rng(5)

# ---------------- textures ----------------
def noise(n, cells):
    g = rng.random((cells, cells))
    x = np.arange(n) * cells / n; i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f); j = (i + 1) % cells
    a = g[i][:, i] * (1 - f) + g[i][:, j] * f; b = g[j][:, i] * (1 - f) + g[j][:, j] * f
    return a * (1 - f[:, None]) + b * f[:, None]

def tex(base, kind="plain", n=256):
    rgb = np.array(base)[None, None] * (.75 + .5 * noise(n, 8))[..., None] * (.92 + .16 * rng.random((n, n)))[..., None]
    y, x = np.mgrid[0:n, 0:n]
    if kind == "planks":
        row = y // 32
        rgb *= (.8 + .35 * rng.random(n)[row])[..., None] * (.9 + .2 * noise(n, 64)[y, x // 8])[..., None]
        rgb[(y % 32 < 2) | (((x + row * 89) % n < 2))] *= .35
    if kind == "paper":
        rgb *= (1 - .18 * ((x % 32) < 10))[..., None]
        flower = ((x % 64 - 40) ** 2 + (y % 64 - 32) ** 2) < 38
        rgb[flower] = rgb[flower] * .5 + np.array((.45, .25, .2)) * .5
    if kind == "tiles":
        rgb *= (1 - .3 * ((x // 64 + y // 64) % 2))[..., None]
        rgb[(x % 64 < 3) | (y % 64 < 3)] *= .4
    if kind == "cloth":
        rgb *= (1 - .3 * ((x % 48) < 8))[..., None] * (1 - .3 * ((y % 48) < 8))[..., None]
    grime = np.clip((noise(n, 4) - .55) * 1.6, 0, 1)[..., None]
    return np.clip(rgb * (1 - grime) + np.array((.08, .06, .04)) * grime, 0, 1)

MATS = {
    "floor": tex((.30, .19, .11), "planks"), "wood": tex((.36, .23, .13), "planks"),
    "darkwood": tex((.20, .12, .07), "planks"), "plaster": tex((.55, .52, .44)),
    "wp_hall": tex((.36, .34, .22), "paper"), "wp_green": tex((.25, .35, .27), "paper"),
    "wp_blue": tex((.27, .33, .43), "paper"), "wp_red": tex((.40, .22, .20), "paper"),
    "tiles": tex((.55, .55, .50), "tiles"), "outside": tex((.33, .24, .16), "planks"),
    "roof": tex((.28, .11, .08), "tiles"), "red": tex((.42, .10, .08), "cloth"),
    "blue": tex((.14, .22, .40), "cloth"), "green": tex((.16, .28, .18), "cloth"),
    "white": tex((.70, .68, .60)), "metal": tex((.30, .31, .32)), "enamel": tex((.55, .10, .08)),
    "soup": tex((.70, .38, .08)), "black": tex((.04, .04, .045)), "glass": tex((.07, .12, .22)),
    "ceramic": tex((.62, .66, .68)), "clay": tex((.48, .22, .12)), "leaf": tex((.12, .30, .10)),
    "gold": tex((.55, .40, .12)),
}

# ---------------- scene ----------------
NODES = []          # dict(name, origin, parts{mat: [quads]})
SOLIDS = []         # (min, max) boxes with collision, used for the walkability check

class Node:
    def __init__(self, name, origin=(0, 0, 0)):
        self.d = dict(name=name, origin=np.array(origin, float), parts={}); NODES.append(self.d)
    def quad(self, mat, p):
        self.d["parts"].setdefault(mat, []).append(np.array(p, float))
    def box(self, mat, x0, y0, z0, x1, y1, z1, sides=None):
        """sides: optional {'+x': mat, ...} to paint single faces differently."""
        P = lambda i, j, k: ((x0, x1)[i], (y0, y1)[j], (z0, z1)[k])
        faces = {"+x": [(1,0,1),(1,0,0),(1,1,0),(1,1,1)], "-x": [(0,0,0),(0,0,1),(0,1,1),(0,1,0)],
                 "+y": [(0,1,1),(1,1,1),(1,1,0),(0,1,0)], "-y": [(0,0,0),(1,0,0),(1,0,1),(0,0,1)],
                 "+z": [(0,0,1),(1,0,1),(1,1,1),(0,1,1)], "-z": [(1,0,0),(0,0,0),(0,1,0),(1,1,0)]}
        for k, f in faces.items():
            self.quad((sides or {}).get(k, mat), [P(*c) for c in f])
        if "-col" in self.d["name"]:
            SOLIDS.append(((x0, y0, z0), (x1, y1, z1)))
    def cyl(self, mat, x, y0, z, r0, h, r1=None, seg=14, top=None):
        r1 = r0 if r1 is None else r1
        a = np.linspace(0, 2 * np.pi, seg + 1)
        lo = [(x + r0 * np.cos(t), y0, z + r0 * np.sin(t)) for t in a]
        hi = [(x + r1 * np.cos(t), y0 + h, z + r1 * np.sin(t)) for t in a]
        for i in range(seg):
            self.quad(mat, [lo[i + 1], lo[i], hi[i], hi[i + 1]])
            self.quad(top or mat, [(x, y0 + h, z), hi[i + 1], hi[i], (x, y0 + h, z)])
            self.quad(mat, [(x, y0, z), lo[i], lo[i + 1], (x, y0, z)])

def marker(name, x, y, z, yaw=0.0):
    node = Node(name, (x, y, z))
    node.d["rotation"] = [0, math.sin(yaw / 2), 0, math.cos(yaw / 2)]

H, F2 = 2.8, 3.0
DOOR_W, DOOR_H = 1.3, 2.25

def wall(node, axis, at, a, b, y, mat_minus, mat_plus, doors=()):
    """Wall along 'x' or 'z' at coordinate `at`, from a to b, with door gaps."""
    def seg(s, e, y0, y1):
        if axis == "x":
            node.box("plaster", s, y0, at - .1, e, y1, at + .1, {"-z": mat_minus, "+z": mat_plus})
        else:
            node.box("plaster", at - .1, y0, s, at + .1, y1, e, {"-x": mat_minus, "+x": mat_plus})
    cur = a
    for c in sorted(doors):
        seg(cur, c - DOOR_W / 2, y, y + H)
        seg(c - DOOR_W / 2, c + DOOR_W / 2, y + DOOR_H, y + H)
        for p in (c - DOOR_W / 2, c + DOOR_W / 2):      # door posts
            if axis == "z": node.box("darkwood", at - .13, y, p - .04, at + .13, y + DOOR_H, p + .04)
            else: node.box("darkwood", p - .04, y, at - .13, p + .04, y + DOOR_H, at + .13)
        cur = c + DOOR_W / 2
    seg(cur, b, y, y + H)

# ---- shell ----
shell = Node("House-col")
# Ground floor leaves a stair opening above the new basement.
shell.box("floor", -7, -.2, -5, -6.55, 0, 5)
shell.box("floor", -2.95, -.2, -5, 7, 0, 5)
shell.box("floor", -6.55, -.2, -1.0, -2.95, 0, 5)
shell.box("floor", -6.55, -.2, -5, -2.95, 0, -4.75)
for x0, z0, x1, z1 in ((-7, -5, .6, 5), (2, -5, 7, 5), (.6, -5, 2, -2.5), (.6, 2.5, 2, 5)):     # upper floor, stair hole
    shell.box("floor", x0, H, z0, x1, F2, z1, {"-y": "plaster", "+x": "darkwood", "-x": "darkwood"})
shell.box("plaster", -7, F2 + H, -5, 7, F2 + H + .2, 5)
# kitchen and bathroom floors are tiled
shell.box("tiles", -6.9, 0, -.9, -2.1, .006, 4.9); shell.box("tiles", 2.1, 0, -4.9, 6.9, .006, -1.1)

# ---- basement below the pantry ----
basement = Node("Basement-col")
basement.box("floor", -6.8, -3.25, -4.95, -2.7, -3.05, -.8)
basement.box("plaster", -6.8, -3.05, -4.95, -6.6, 0.0, -.8)
basement.box("plaster", -2.9, -3.05, -4.95, -2.7, 0.0, -.8)
basement.box("plaster", -6.8, -3.05, -4.95, -2.7, 0.0, -4.75)
basement.box("plaster", -6.8, -3.05, -.98, -2.7, 0.0, -.8)
# Sloped collision ramp and visible timber steps connect the pantry hatch to the cellar.
basement_ramp = Node("BasementRamp-colonly")
basement_ramp.quad("black", [(-6.25, 0.0, -1.05), (-4.65, 0.0, -1.05), (-4.65, -3.0, -4.65), (-6.25, -3.0, -4.65)])
basement_steps = Node("BasementStairs")
for i in range(12):
    z0 = -1.12 - i * .29
    y0 = -.25 * (i + 1)
    basement_steps.box("wood", -6.2, y0 - .06, z0 - .26, -4.7, y0, z0)
    basement_steps.box("darkwood", -6.25, y0, z0 - .04, -4.65, y0 + .045, z0)
# cellar shelves, crates and a cold lamp
cellar_shelf = Node("BasementShelf-col")
for y in (-2.45, -1.65):
    cellar_shelf.box("wood", -6.55, y, -3.9, -5.05, y + .07, -3.55)
for i in range(3):
    basement_steps.box("wood", -3.8 + i*.35, -3.05, -3.95, -3.5 + i*.35, -2.45, -3.65)
marker("Spawn_basement", -5.35, -3.0, -2.0, math.pi)
marker("Light_basement", -4.7, -1.1, -3.7)

# outer walls, per room so each side gets its own wallpaper
for y, rooms in ((0, dict(lf="wp_green", lb="darkwood", hall="wp_hall", rf="wp_red", rb="tiles", sl=-1, sr=-1)),
                 (F2, dict(lf="wp_red", lb="darkwood", hall="wp_hall", rf="wp_blue", rb="plaster", sl=-1, sr=0))):
    sl, sr = rooms["sl"], rooms["sr"]
    wall(shell, "z", -7, -5, sl, y, "outside", rooms["lb"]); wall(shell, "z", -7, sl, 5, y, "outside", rooms["lf"])
    wall(shell, "z", 7, -5, sr, y, rooms["rb"], "outside");  wall(shell, "z", 7, sr, 5, y, rooms["rf"], "outside")
    for at, back in ((-5, True), (5, False)):
        for a, b, m in ((-7.1, -2, rooms["lb" if back else "lf"]), (-2, 2, rooms["hall"]), (2, 7.1, rooms["rb" if back else "rf"])):
            wall(shell, "x", at, a, b, y, *(("outside", m) if back else (m, "outside")))
    shell.box("darkwood", -7.15, y + H, -5.15, 7.15, y + F2, -5.08); shell.box("darkwood", -7.15, y + H, 5.08, 7.15, y + F2, 5.15)

# inner walls. Ground floor: kitchen | pantry | hall | living room | bathroom
wall(shell, "z", -2, -4.9, -1, 0, "darkwood", "wp_hall", [-3])
wall(shell, "z", -2, -1, 4.9, 0, "wp_green", "wp_hall", [1.8])
wall(shell, "x", -1, -6.9, -2.1, 0, "darkwood", "wp_green")
wall(shell, "z", 2, -4.9, -1, 0, "wp_hall", "tiles", [-3.75])
wall(shell, "z", 2, -1, 4.9, 0, "wp_hall", "wp_red", [3.6])
wall(shell, "x", -1, 2.1, 6.9, 0, "tiles", "wp_red")
# Upper floor: grandparents | grandpa's workshop | landing | Anton | storage
wall(shell, "z", -2, -4.9, -1, F2, "darkwood", "wp_hall", [-3])
wall(shell, "z", -2, -1, 4.9, F2, "wp_red", "wp_hall", [1.8])
wall(shell, "x", -1, -6.9, -2.1, F2, "darkwood", "wp_red")
wall(shell, "z", 2, -4.9, 0, F2, "wp_hall", "plaster", [-3.75])
wall(shell, "z", 2, 0, 4.9, F2, "wp_hall", "wp_blue", [3.6])
wall(shell, "x", 0, 2.1, 6.9, F2, "plaster", "wp_blue")

# ---- stairs: visual steps + a smooth ramp collider so player and enemies never snag ----
steps = Node("Stairs")
for i in range(20):
    z1 = 2.5 - .25 * i; top = .15 * (i + 1) - .06
    steps.box("wood", .66, top - .07, z1 - .27, 1.9, top, z1)
    if i % 4 == 1:
        steps.box("darkwood", .66, top, z1 - .16, .72, top + .95, z1 - .10)
ramp = Node("StairRamp-colonly")
for y in (0, -.1):
    q = [(.6, y, 2.5), (1.9, y, 2.5), (1.9, F2 + y, -2.5), (.6, F2 + y, -2.5)]
    ramp.quad("black", q if y == 0 else q[::-1])
rail = Node("Railing-col")
rail.box("darkwood", .56, F2 + .9, -2.4, .64, F2 + 1.0, 2.55); rail.box("darkwood", .56, F2 + .9, 2.47, 1.95, F2 + 1.0, 2.55)
for z in np.linspace(-2.4, 2.5, 15): rail.box("darkwood", .575, F2, z - .02, .625, F2 + .9, z + .02)
for x in np.linspace(.85, 1.85, 4): rail.box("darkwood", x - .02, F2, 2.485, x + .02, F2 + .9, 2.535)

# front door (locked), windows with frames and curtains
door = Node("FrontDoor-col")
door.box("darkwood", -.75, 0, 4.84, .75, 2.3, 4.9); door.box("gold", .48, 1.05, 4.80, .58, 1.15, 4.84)
deco = Node("Windows")
def window(x, z, y, facing_x=False, curtain="red"):
    s = -np.sign(x if facing_x else z)
    at = (x if facing_x else z) + s * .11
    def b(m, u0, v0, u1, v1, d):
        lo, hi = sorted((at, at + s * d))
        c = z if not facing_x else 0
        if facing_x: deco.box(m, lo, y + v0, z + u0, hi, y + v1, z + u1)
        else: deco.box(m, x + u0, y + v0, lo, x + u1, y + v1, hi)
    b("glass", -.6, 1.0, .6, 2.1, .012)
    for u0, v0, u1, v1 in ((-.67, .93, .67, 1.0), (-.67, 2.1, .67, 2.17), (-.67, 1.0, -.6, 2.1), (.6, 1.0, .67, 2.1), (-.025, 1.0, .025, 2.1), (-.6, 1.55, .6, 1.6)):
        b("white", u0, v0, u1, v1, .03)
    for u in (-.82, .58): b(curtain, u, .75, u + .24, 2.25, .08)
for y, c in ((0, "green"), (F2, "blue")):
    window(-7, 2.0, y, True, c); window(7, 2.5, y, True, c); window(-4.5, 5, y, False, c); window(4.5, 5, y, False, c)
    window(-4.5, -5, y, False, c)

# ---------------- furniture ----------------
def furn(name): return Node(name + "-col")

def table(x, y, z, w, d, h=.78):
    n = furn("Table")
    n.box("wood", x - w/2, y + h - .06, z - d/2, x + w/2, y + h, z + d/2)
    for sx in (-1, 1):
        for sz in (-1, 1):
            n.box("darkwood", x + sx*(w/2-.1) - .04, y, z + sz*(d/2-.1) - .04, x + sx*(w/2-.1) + .04, y + h - .06, z + sz*(d/2-.1) + .04)

def chair(x, y, z, back):
    n = furn("Chair")
    n.box("wood", x - .22, y + .43, z - .22, x + .22, y + .48, z + .22)
    for sx in (-.18, .18):
        for sz in (-.18, .18): n.box("darkwood", x+sx-.025, y, z+sz-.025, x+sx+.025, y+.43, z+sz+.025)
    n.box("wood", x - .22, y + .48, z + back*.18 - .025, x + .22, y + 1.0, z + back*.18 + .025)

def bed(x, y, z, w, blanket, name):
    """Head towards -x. 0.45 m gap underneath to crawl into."""
    n = furn("Bed")
    n.box("darkwood", x - 1.05, y + .45, z - w/2, x + 1.05, y + .58, z + w/2)
    for sx in (-1.0, 1.0):
        for sz in (-w/2 + .06, w/2 - .06): n.box("darkwood", x+sx-.05, y, z+sz-.05, x+sx+.05, y+.45, z+sz+.05)
    n.box("darkwood", x - 1.12, y + .45, z - w/2, x - 1.05, y + 1.25, z + w/2)
    n.box(blanket, x - .55, y + .58, z - w/2, x + 1.05, y + .74, z + w/2)
    n.box("white", x - 1.05, y + .58, z - w/2 + .02, x - .55, y + .70, z + w/2 - .02)
    for k in range(2 if w > 1.2 else 1):
        cz = z + (0 if w <= 1.2 else (-.38 if k == 0 else .38))
        n.box("white", x - 1.0, y + .70, cz - .28, x - .65, y + .84, cz + .28)
    marker("Hide_under_bed_" + name, x, y + .05, z, -math.pi / 2)

def wardrobe(x, y, z, face, name):
    """Hollow, doors left half open. face = direction the front looks: '+x','-x','+z','-z'."""
    n = furn("Wardrobe")
    def b(m, u0, v0, d0, u1, v1, d1):          # u = across, d = depth (+ towards front)
        axis, s = face[1], 1 if face[0] == "+" else -1
        ds = sorted((s*d0, s*d1))
        if axis == "x": n.box(m, x+ds[0], y+v0, z+u0, x+ds[1], y+v1, z+u1)
        else: n.box(m, x+u0, y+v0, z+ds[0], x+u1, y+v1, z+ds[1])
    b("darkwood", -.7, 0, -.4, .7, 2.2, -.35)
    for u in (-.7, .65): b("darkwood", u, 0, -.35, u+.05, 2.2, .35)
    b("darkwood", -.65, 2.14, -.35, .65, 2.2, .35); b("darkwood", -.65, 0, -.35, .65, .08, .35)
    for u in (-.65, .35): b("wood", u, .08, .35, u+.30, 2.14, .39)      # gap in the middle = way in
    front_yaw = {"+x": -math.pi / 2, "-x": math.pi / 2, "+z": math.pi, "-z": 0.0}[face]
    marker("Hide_wardrobe_" + name, x, y + .1, z, front_yaw)

def shelf(x, y, z, w, depth=.3, along="x", levels=(1.35, 1.75)):
    n = furn("Shelf")
    for h in levels:
        if along == "x": n.box("wood", x - w/2, y+h-.04, z - depth/2, x + w/2, y+h, z + depth/2)
        else: n.box("wood", x - depth/2, y+h-.04, z - w/2, x + depth/2, y+h, z + w/2)

def rug(x, y, z, w, d, m):
    deco.box(m, x - w/2, y + .007, z - d/2, x + w/2, y + .015, z + d/2)

# breakables: origin at the base, so a script can tip or hide them
def breakable(name, x, y, z):
    return Node("Break_" + name, (x, y, z))
def jar(x, y, z, k):
    n = breakable(f"jar_{k}", x, y, z)
    n.cyl(["gold", "enamel", "leaf"][k % 3], x, y, z, .085, .2); n.cyl("metal", x, y + .2, z, .07, .035)
def plate(x, y, z, k):
    n = breakable(f"plate_{k}", x, y, z)
    n.cyl("ceramic", x, y, z, .09, .025, .14); n.cyl("white", x, y + .025, z, .11, .004)
def vase(x, y, z, k):
    n = breakable(f"vase_{k}", x, y, z)
    n.cyl("ceramic", x, y, z, .07, .1, .13); n.cyl("ceramic", x, y+.1, z, .13, .12, .05); n.cyl("ceramic", x, y+.22, z, .05, .08, .08)
def flowerpot(x, y, z, k):
    n = breakable(f"flowerpot_{k}", x, y, z)
    n.cyl("clay", x, y, z, .09, .16, .13, top="black")
    for i in range(6):
        a = i * 1.05
        n.cyl("leaf", x + .06*np.cos(a), y+.16, z + .06*np.sin(a), .035, .12 + .03*(i % 3), .004, 6)
def frame(x, y, z, k, axis="x"):
    n = breakable(f"photo_{k}", x, y, z)
    d = (.22, .02) if axis == "x" else (.02, .22)
    n.box("gold", x-d[0], y, z-d[1], x+d[0], y+.36, z+d[1])
    i = (.17, .026) if axis == "x" else (.026, .17)
    n.box("plaster", x-i[0], y+.05, z-i[1], x+i[0], y+.31, z+i[1])

# ---- kitchen (ground, front left) ----
k = furn("Stove")                                   # Russian stove
k.box("white", -6.9, 0, -.9, -5.4, .9, .9); k.box("white", -6.9, .9, -.9, -6.0, 2.79, .2)
k.box("black", -5.41, .15, -.45, -5.38, .65, .25); k.box("metal", -6.0, .9, .2, -5.42, .94, .85)
for z in (.36, .68): k.cyl("black", -5.72, .94, z, .13, .008)
pot = breakable("soup_pot", -5.72, .948, .36)
pot.cyl("enamel", -5.72, .948, .36, .17, .26); pot.cyl("soup", -5.72, 1.19, .36, .155, .022)
for s in (-1, 1): pot.box("black", -5.75, 1.13, .36 + s*.165 - .02, -5.69, 1.16, .36 + s*.165 + .045*s)
puddle = Node("SoupPuddle", (-5.0, 0, .45))
for dx, dz, r in ((0, 0, .34), (.28, .18, .2), (-.12, .3, .17), (.3, -.2, .12)):
    puddle.cyl("soup", -5.0+dx, .008, .45+dz, r, .004 + r*.004)
c = furn("Counter")
c.box("wood", -6.9, 0, 3.2, -6.25, .86, 4.9); c.box("darkwood", -6.92, .86, 3.18, -6.2, .92, 4.9)
table(-4.2, 0, 2.3, 1.5, 1.0); chair(-4.6, 0, 1.5, -1); chair(-3.8, 0, 1.5, -1); chair(-4.6, 0, 3.1, 1); chair(-3.8, 0, 3.1, 1)
for i, (x, z) in enumerate(((-4.6, 2.1), (-3.8, 2.1), (-4.2, 2.55))): plate(x, .78, z, i)
vase(-4.2, .78, 2.15, 0)
shelf(-6.75, 0, 2.2, 1.5, .3, "z")
for i in range(4): jar(-6.75, 1.35, 1.65 + i*.36, i)
for i in range(3): plate(-6.75, 1.75, 1.75 + i*.45, 3 + i)
cup = furn("Cupboard"); cup.box("wood", -3.6, 0, -.9, -2.2, 1.9, -.4)
flowerpot(-4.5, .93, 4.82, 0); shelf(-4.5, 0, 4.78, 1.4, .24, "x", (.93,))

# ---- pantry (ground, back left): barrels and crates to hide behind ----
for x, z in ((-6.3, -4.2), (-5.4, -4.3), (-6.35, -3.3)):
    n = furn("Barrel"); n.cyl("wood", x, 0, z, .36, .5, .43); n.cyl("wood", x, .5, z, .43, .5, .36, top="darkwood")
    for h in (.14, .84): n.cyl("metal", x, h, z, .415, .04)
cr = furn("Crates")
for x0, z0, y0, s in ((-3.4, -4.9, 0, .8), (-3.35, -4.85, .8, .6), (-2.9, -2.1, 0, .7)):
    cr.box("wood", x0, y0, z0, x0+s, y0+s, z0+s)
marker("Hide_behind_barrels", -6.4, .05, -4.6)
shelf(-4.6, 0, -1.25, 2.4, .3, "x", (.9, 1.4, 1.9))
for i in range(6): jar(-5.6 + i*.4, 1.4, -1.25, 4 + i)

# ---- living room (ground, front right) ----
s = furn("Sofa")
s.box("green", 3.3, .15, -.9, 5.7, .48, -.05); s.box("green", 3.3, .48, -.9, 5.7, 1.05, -.62)
for x in (3.3, 5.52): s.box("green", x, .15, -.62, x+.18, .72, -.05)
for x in (3.32, 5.6): s.box("darkwood", x, 0, -.85, x+.08, .15, -.1)
tv = furn("TVStand"); tv.box("darkwood", 3.9, 0, 4.4, 5.1, .55, 4.9)
t = breakable("tv", 4.5, .55, 4.65)
t.box("wood", 4.1, .55, 4.45, 4.9, 1.15, 4.85); t.box("glass", 4.17, .64, 4.43, 4.68, 1.08, 4.45)
for h in (.75, .95): t.cyl("black", 4.8, h, 4.44, .035, .035)
table(4.5, 0, 1.4, 1.1, .7, .48); vase(4.5, .48, 1.4, 1); rug(4.5, 0, 1.8, 3, 2.6, "red")
wardrobe(6.45, 0, .2, "-x", "living_room")
cl = furn("Clock"); cl.box("darkwood", 6.6, 0, 4.2, 6.9, 1.9, 4.7)
c2 = breakable("clock_face", 6.57, 1.4, 4.45); c2.box("white", 6.57, 1.4, 4.3, 6.6, 1.75, 4.6); c2.box("black", 6.55, 1.55, 4.44, 6.57, 1.72, 4.46)
shelf(2.25, 0, .6, 1.6, .28, "z")
for i in range(3): frame(2.25, 1.35, .15 + i*.55, i, "z")
flowerpot(2.25, 1.75, .3, 1); flowerpot(2.25, 1.75, 1.0, 2)

# ---- bathroom (ground, back right) ----
b = furn("Bathtub")
b.box("white", 5.3, 0, -4.9, 6.9, .12, -2.9)
for bx in ((5.3, 5.38), (6.82, 6.9)): b.box("white", bx[0], .12, -4.9, bx[1], .62, -2.9)
for bz in ((-4.9, -4.82), (-2.98, -2.9)): b.box("white", 5.38, .12, bz[0], 6.82, .62, bz[1])
deco.box("metal", 5.2, 2.05, -4.9, 5.24, 2.09, -2.8); deco.box("blue", 5.19, .5, -3.9, 5.23, 2.05, -2.85)
marker("Hide_bathtub", 6.1, .15, -4.2, math.pi)
sink = furn("Sink"); sink.box("white", 3.2, .75, -4.9, 3.9, .9, -4.45); sink.cyl("metal", 3.55, 0, -4.7, .07, .75)
m = breakable("mirror", 3.55, 1.25, -4.87); m.box("gold", 3.22, 1.25, -4.9, 3.88, 2.05, -4.87); m.box("ceramic", 3.28, 1.31, -4.87, 3.82, 1.99, -4.86)

# ---- hall ----
n = furn("Dresser"); n.box("wood", -1.9, 0, -1.2, -1.45, .9, .2)
vase(-1.65, .9, -.9, 2); frame(-1.82, .9, -.25, 3, "z"); rug(-.7, 0, .5, 1.6, 6, "red")
marker("Hide_under_stairs", 1.35, .05, -.6, math.pi)

# ---- Anton's room (upper, front right) ----
bed(5.7, F2, 1.0, 1.0, "blue", "anton")
wardrobe(2.55, F2, 1.2, "+x", "anton")
table(5.6, F2, 4.45, 1.3, .7); chair(5.6, F2, 3.8, -1); rug(4.4, F2, 2.8, 2.6, 2, "blue")
lamp = breakable("lamp_anton", 6.05, F2 + .78, 4.55)
lamp.cyl("metal", 6.05, F2+.78, 4.55, .09, .03); lamp.cyl("metal", 6.05, F2+.81, 4.55, .018, .3); lamp.cyl("gold", 6.05, F2+1.1, 4.55, .16, .18, .08)
bp = furn("Backpack"); bp.box("enamel", 6.45, F2, 2.0, 6.85, F2+.55, 2.45); bp.box("black", 6.42, F2+.1, 2.08, 6.45, F2+.3, 2.37)
ball = breakable("toy_car", 3.6, F2, 4.4); ball.box("enamel", 3.4, F2+.07, 4.3, 3.8, F2+.2, 4.5); ball.box("glass", 3.5, F2+.2, 4.32, 3.68, F2+.3, 4.48)
for wx in (3.47, 3.73):
    for wz in (4.28, 4.52): ball.cyl("black", wx, F2+.0, wz, .055, .09)

# ---- grandparents' bedroom (upper, front left) ----
bed(-5.7, F2, 1.6, 1.7, "red", "grandparents")
wardrobe(-4.4, F2, -.5, "+z", "grandparents")
table(-6.45, F2, 3.3, .7, .7, .6); table(-3.2, F2, 4.55, 1.4, .6); chair(-3.2, F2, 3.95, -1)
vase(-3.6, F2+.78, 4.55, 3); frame(-2.9, F2+.78, 4.7, 4); frame(-6.55, F2+.6, 3.5, 5, "z"); flowerpot(-6.3, F2+.6, 3.15, 3)
chest = furn("Chest"); chest.box("darkwood", -3.6, F2, -.9, -2.3, F2+.6, -.3); chest.box("metal", -3.0, F2+.35, -.31, -2.9, F2+.48, -.27)
rug(-4.2, F2, 2.6, 2.4, 2.4, "green")

# ---- grandpa's workshop (upper, back left) and storage (upper, back right) ----
table(-5.6, F2, -4.45, 2.0, .8, .9)
tools = Node("Tools")
tools.box("metal", -6.3, F2+.9, -4.6, -6.0, F2+.97, -4.5); tools.box("darkwood", -6.2, F2+.9, -4.45, -5.9, F2+.94, -4.41)
tools.box("darkwood", -6.6, F2+1.35, -4.9, -4.6, F2+1.95, -4.86)
for i in range(6): tools.box("metal", -6.45+i*.33, F2+1.45, -4.86, -6.37+i*.33, F2+1.85, -4.84)
for i in range(3): jar(-5.3 + i*.25, F2+.9, -4.55, 10 + i)
wardrobe(-6.45, F2, -2.3, "+x", "workshop")
boxes = furn("StorageBoxes")
for x0, z0, y0, s in ((6.0, -4.9, 0, .9), (6.1, -4.8, .9, .6), (5.0, -4.9, 0, .7), (6.2, -1.3, 0, .7), (3.0, -1.0, 0, .9), (4.1, -.85, 0, .6)):
    boxes.box("wood", x0, F2+y0, z0, x0+s, F2+y0+s, z0+s)
marker("Hide_behind_boxes", 3.4, F2+.05, -.35, math.pi / 2)
wardrobe(6.45, F2, -2.8, "-x", "storage")

# lamps (house.gd turns these markers into OmniLight3D)
for name, x, z in (("kitchen", -4.5, 2), ("pantry", -4.5, -3), ("hall", -.6, 3), ("hall_back", -.6, -3.5), ("living", 4.5, 2), ("bath", 4.3, -3)):
    marker("Light_" + name, x, 2.45, z); deco.cyl("gold", x, 2.62, z, .2, .18, .05)
for name, x, z in (("grandparents", -4.5, 2), ("workshop", -4.5, -3), ("landing", -.7, 0), ("anton", 4.5, 2.5), ("storage", 4.5, -2.5)):
    marker("Light_" + name, x, F2+2.45, z); deco.cyl("gold", x, F2+2.62, z, .2, .18, .05)
marker("Spawn_player", 4.2, F2+.05, 2.6); marker("Spawn_granny", -4.0, .05, .9); marker("Spawn_grandpa", -4.5, F2+.05, -2.5); marker("Spawn_uncle", -5.5, F2+.05, -3.5)

roof = Node("Roof")
e, top, base = 7.4, 8.4, 6.0
for s in (-1, 1):
    q = [(-e, base, s*5.4), (e, base, s*5.4), (e, top, 0), (-e, top, 0)]
    roof.quad("roof", q if s > 0 else q[::-1]); roof.quad("darkwood", q[::-1] if s > 0 else q)
for x in (-7.1, 7.1):
    tri = [(x, base, 5), (x, base, -5), (x, top-.15, 0), (x, top-.15, 0)]
    roof.quad("outside", tri if x > 0 else tri[::-1])
yard = Node("Ground-col"); yard.box("leaf", -14, -.4, -11, 14, -.21, 11)

# ---------------- GLB writer ----------------
def write(path):
    blob = bytearray()
    g = dict(asset={"version": "2.0"}, scene=0, bufferViews=[], accessors=[], images=[], textures=[], materials=[], meshes=[], nodes=[],
             samplers=[{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}])
    def view(data, target=None):
        blob.extend(b"\0" * (-len(blob) % 4))
        v = dict(buffer=0, byteOffset=len(blob), byteLength=len(data))
        if target: v["target"] = target
        blob.extend(data); g["bufferViews"].append(v); return len(g["bufferViews"]) - 1
    def acc(a, ctype, kind, target, bounds=False):
        d = dict(bufferView=view(a.tobytes(), target), componentType=ctype, count=len(a), type=kind)
        if bounds: d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
        g["accessors"].append(d); return len(g["accessors"]) - 1
    names = list(MATS)
    for i, name in enumerate(names):
        png = io.BytesIO(); Image.fromarray((MATS[name] * 255).astype(np.uint8)).save(png, "PNG", optimize=True)
        g["images"].append(dict(mimeType="image/png", name=name, bufferView=view(png.getvalue())))
        g["textures"].append(dict(source=i, sampler=0))
        g["materials"].append(dict(name=name, pbrMetallicRoughness=dict(baseColorTexture={"index": i}, metallicFactor=0, roughnessFactor=.9)))
    used = {}
    for n in NODES:
        base_name = n["name"]; used[base_name] = used.get(base_name, 0) + 1
        name = base_name
        if used[base_name] > 1:                      # unique name, suffix stays last
            stem, sep, suf = base_name.partition("-col")
            name = f"{stem}_{used[base_name]}{sep}{suf}"
        node = dict(name=name, translation=n["origin"].tolist())
        if "rotation" in n:
            node["rotation"] = n["rotation"]
        prims = []
        for mat, quads in n["parts"].items():
            P, N, U, I = [], [], [], []
            for q in quads:
                for tri in ((0, 1, 2), (0, 2, 3)):
                    p = q[list(tri)]; nor = np.cross(p[1]-p[0], p[2]-p[0]); l = np.linalg.norm(nor)
                    if l < 1e-9: continue
                    nor /= l; axis = np.argmax(abs(nor))
                    uv = p[:, [[2, 1], [0, 2], [0, 1]][axis]] / 1.6
                    if axis != 1: uv = uv * [1, -1]
                    I += [len(P), len(P)+1, len(P)+2]; P += list(p - n["origin"]); N += [nor]*3; U += list(uv)
            f = lambda a: np.ascontiguousarray(a, "<f4")
            prims.append(dict(attributes=dict(POSITION=acc(f(P), 5126, "VEC3", 34962, True), NORMAL=acc(f(N), 5126, "VEC3", 34962),
                              TEXCOORD_0=acc(f(U), 5126, "VEC2", 34962)),
                              indices=acc(np.array(I, "<u4"), 5125, "SCALAR", 34963), material=names.index(mat)))
        if prims:
            node["mesh"] = len(g["meshes"]); g["meshes"].append(dict(name=name, primitives=prims))
        g["nodes"].append(node)
    g["scenes"] = [dict(nodes=list(range(len(g["nodes"]))))]
    blob.extend(b"\0" * (-len(blob) % 4)); g["buffers"] = [dict(byteLength=len(blob))]
    js = json.dumps(g, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(blob)))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(blob), b"BIN\0") + blob)
    tris = sum(g["accessors"][p["indices"]]["count"] for m in g["meshes"] for p in m["primitives"]) // 3
    print(path, "triangles:", tris, "nodes:", len(g["nodes"]), "breakables:", sum(n["name"].startswith("Break_") for n in g["nodes"]),
          "hides:", sum(n["name"].startswith("Hide_") for n in g["nodes"]))

if __name__ == "__main__":
    write(sys.argv[1] if len(sys.argv) > 1 else "House.glb")