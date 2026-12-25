import bpy, bmesh, math, os, numpy as np
from mathutils import Vector, Matrix, Quaternion

bpy.ops.wm.read_factory_settings(use_empty=True)
rng = np.random.default_rng(7)

# ---------- textures ----------
def noise(size, cells):
    g = rng.random((cells + 1, cells + 1))
    x = np.linspace(0, cells - 1e-4, size)
    i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f)
    a = g[i][:, i] * (1 - f) + g[i][:, i + 1] * f
    b = g[i + 1][:, i] * (1 - f) + g[i + 1][:, i + 1] * f
    return a * (1 - f[:, None]) + b * f[:, None]

def image(name, rgb):
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.pixels = np.dstack([np.clip(rgb, 0, 1), np.ones((h, w))]).astype(np.float32).ravel()
    img.pack()
    return img

def cloth(name, base, dot=None, spacing=42, radius=5, size=256):
    rgb = np.array(base)[None, None, :] * (0.78 + 0.4 * noise(size, 24)[..., None])
    rgb *= (0.92 + 0.16 * rng.random((size, size)))[..., None]
    if dot:
        yy, xx = np.mgrid[0:size, 0:size]
        row = (yy // spacing) % 2
        dx = (xx + row * spacing // 2) % spacing - spacing / 2
        dy = yy % spacing - spacing / 2
        flower = dx * dx + dy * dy < (radius * (1 + 0.45 * np.cos(5 * np.arctan2(dy, dx)))) ** 2
        rgb[flower] = np.array(dot) * 0.95
    return image(name, rgb)

SKIN = (0.66, 0.53, 0.45)
def skin_image(name, face=False):
    s = 512
    rgb = np.array(SKIN)[None, None, :] * (0.86 + 0.26 * noise(s, 20)[..., None])
    rgb += (noise(s, 60)[..., None] - 0.5) * np.array([0.10, 0.03, 0.03])
    if face:
        # u: -1..1 across the face, v: 0 chin .. 1 crown (matches head UVs)
        v, u = np.mgrid[0:s, 0:s] / (s - 1.0)
        u = u * 2 - 1
        def blot(cu, cv, ru, rv, colour, strength):
            d = np.clip(1 - (((u - cu) / ru) ** 2 + ((v - cv) / rv) ** 2), 0, 1)
            w = (d * strength)[..., None]
            rgb[:] = rgb * (1 - w) + np.array(colour) * w
        def line(u0, v0, u1, v1, width, strength, bend=0.0):
            du, dv = u1 - u0, v1 - v0
            t = np.clip(((u - u0) * du + (v - v0) * dv) / (du * du + dv * dv), 0, 1)
            d = np.hypot(u - (u0 + t * du), v - (v0 + t * dv + bend * np.sin(t * math.pi)))
            w = (np.clip(1 - d / width, 0, 1) * strength)[..., None]
            rgb[:] = rgb * (1 - w) + np.array((0.22, 0.12, 0.11)) * w
        for side in (-1, 1):
            blot(side * .34, .55, .30, .13, (0.20, 0.09, 0.11), .95)   # eye socket
            blot(side * .34, .47, .24, .07, (0.33, 0.17, 0.22), .65)   # bags
            blot(side * .45, .36, .25, .14, (0.66, 0.34, 0.30), .35)   # cheek
            line(side * .14, .45, side * .50, .44, .022, .65, -.025)
            line(side * .16, .40, side * .46, .18, .030, .75, .02)     # nose to mouth
            line(side * .56, .55, side * .72, .60, .018, .6)
            line(side * .56, .53, side * .74, .51, .018, .6)
            line(side * .30, .22, side * .36, .12, .022, .6)
        for k, hv in enumerate((.71, .76, .81)):
            line(-.45 + k * .04, hv, .45 - k * .05, hv + .006, .016, .55, .02)
        line(-.07, .66, -.05, .60, .018, .6); line(.07, .66, .05, .60, .018, .6)
        blot(0, .235, .36, .055, (0.36, 0.14, 0.14), .9)               # lips
        line(-.34, .215, .34, .215, .024, 1.0, .03)                    # mouth, corners down
        for x in np.linspace(-.24, .24, 7):
            line(x, .275, x * 1.06, .245, .010, .5)
    return image(name, rgb)

def material(name, colour=None, img=None, rough=0.9):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    if img:
        tex = m.node_tree.nodes.new("ShaderNodeTexImage"); tex.image = img
        m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*colour, 1)
    return m

M = {
    "face": material("Face", img=skin_image("face", True), rough=.75),
    "skin": material("Skin", img=skin_image("skin"), rough=.75),
    "dress": material("Dress", img=cloth("dress", (0.20, 0.10, 0.16), (0.55, 0.42, 0.38))),
    "shawl": material("Shawl", img=cloth("shawl", (0.17, 0.20, 0.17))),
    "apron": material("Apron", img=cloth("apron", (0.56, 0.52, 0.43), (0.33, 0.20, 0.17), 64, 4)),
    "scarf": material("Scarf", img=cloth("scarf", (0.42, 0.07, 0.07), (0.80, 0.74, 0.62), 36, 4)),
    "hair": material("Hair", (0.27, 0.27, 0.26)),
    "boot": material("Boot", img=cloth("felt", (0.10, 0.09, 0.09))),
    "sock": material("Stocking", img=cloth("sock", (0.22, 0.16, 0.12))),
    "eye": material("EyeWhite", (0.62, 0.58, 0.42), rough=.25),
    "pupil": material("Pupil", (0.01, 0.004, 0.004), rough=.15),
}

# ---------- geometry ----------
PARTS = []
def mesh_object(name, verts, faces, uvs, mat, weights):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    layer = me.uv_layers.new(name="UVMap")
    for poly, uv in zip(me.polygons, uvs):
        for loop, value in zip(poly.loop_indices, uv):
            layer.data[loop].uv = value
    me.materials.append(M[mat])
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    for i, co in enumerate(verts):
        for bone, w in weights(Vector(co)).items():
            if w > 0:
                (ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)).add([i], w, "REPLACE")
    PARTS.append(ob)
    return ob

def rigid(bone):
    return lambda co: {bone: 1.0}

def loft(name, rings, mat, weights, seg=20, arc=(0, 2 * math.pi), caps=True, face_uv=None, shape=None):
    """rings: (centre, rx, ry) stacked along a path; arc leaves an opening."""
    rings = [(Vector(c), rx, ry) for c, rx, ry in rings]
    closed = abs(arc[1] - arc[0] - 2 * math.pi) < 1e-4
    cols = seg if closed else seg + 1
    verts = []
    for i, (c, rx, ry) in enumerate(rings):
        axis = (rings[min(i + 1, len(rings) - 1)][0] - rings[max(i - 1, 0)][0]).normalized()
        if axis.z < 0:
            axis = -axis
        side = Vector((1, 0, 0)); side = (side - axis * side.dot(axis)).normalized()
        front = axis.cross(side)          # points to +Y (the back)
        for j in range(cols):
            a = arc[0] + (arc[1] - arc[0]) * j / seg
            k = shape(a, i) if shape else 1.0
            # a = 0 is the front (-Y), a = pi the back
            verts.append(c + side * (math.sin(a) * rx * k) - front * (math.cos(a) * ry * k))
    faces, uvs = [], []
    n = len(rings) - 1
    zs = [v.z for v in verts]; z0, z1 = min(zs), max(zs)
    half = max(r[1] for r in rings)
    def uv(idx, u, v):
        if face_uv:
            p = verts[idx]
            return (0.5 + 0.5 * p.x / half, (p.z - z0) / (z1 - z0))
        return (u, v)
    for i in range(n):
        for j in range(seg):
            a, b = i * cols + j, i * cols + (j + 1) % cols
            quad = [a, b, b + cols, a + cols]
            faces.append(quad)
            uvs.append([uv(quad[0], 2 * j / seg, i / n), uv(quad[1], 2 * (j + 1) / seg, i / n),
                        uv(quad[2], 2 * (j + 1) / seg, (i + 1) / n), uv(quad[3], 2 * j / seg, (i + 1) / n)])
    if caps and closed:
        for ring, flip in ((0, True), (n, False)):
            idx = [ring * cols + j for j in range(seg)]
            if flip:
                idx.reverse()
            faces.append(idx)
            uvs.append([uv(k, .5, .98 if ring else .02) for k in idx])
    return mesh_object(name, [tuple(v) for v in verts], faces, uvs, mat, weights)

def blob(name, centre, scale, mat, bone, sub=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    verts = [tuple(Vector(centre) + Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))) for v in bm.verts]
    faces = [[v.index for v in f.verts] for f in bm.faces]
    uvs = [[(.5 + v.co.x * .3, .5 + v.co.z * .3) for v in f.verts] for f in bm.faces]
    bm.free()
    return mesh_object(name, verts, faces, uvs, mat, rigid(bone))

def ramp(x, a, b):
    return min(1.0, max(0.0, (x - a) / (b - a)))

# hunched body: the upper part leans forward (-Y)
def lean(z):
    return -0.20 * ramp(z, .85, 1.45) ** 1.4

def body_weights(co):
    z = co.z
    if z < .86:                       # skirt follows the legs a little
        leg = ramp(.86 - z, 0, .5) * .65
        side = ramp(co.x, -.09, .09)
        return {"hips": 1 - leg, "thigh.L": leg * side, "thigh.R": leg * (1 - side)}
    a, b = ramp(z, .92, 1.10), ramp(z, 1.14, 1.32)
    return {"hips": 1 - a, "spine": a * (1 - b), "chest": a * b}

def fold(a, i):
    return 1 + (0.055 * math.sin(a * 11) + 0.03 * math.sin(a * 5 + 1)) * max(0, 1 - i / 6)

profile = [(.20, .27, .24), (.34, .255, .225), (.48, .24, .21), (.62, .225, .19), (.76, .21, .175),
           (.88, .185, .15), (.98, .165, .13), (1.08, .175, .14), (1.20, .19, .155), (1.31, .195, .15),
           (1.40, .16, .125), (1.45, .085, .08)]
loft("dress", [((0, lean(z), z), rx, ry) for z, rx, ry in profile], "dress", body_weights, seg=44, shape=fold)

shawl = [(1.00, .19, .155), (1.10, .20, .17), (1.21, .235, .19), (1.33, .255, .185), (1.41, .19, .15), (1.465, .09, .09)]
loft("shawl", [((0, lean(z), z), rx, ry) for z, rx, ry in shawl], "shawl", body_weights,
     seg=30, arc=(.28, 2 * math.pi - .28), shape=lambda a, i: 1 + .02 * math.sin(a * 9 + i))

apron = [(.34, .262, .232), (.50, .246, .216), (.66, .228, .194), (.82, .207, .170), (.95, .177, .142)]
loft("apron", [((0, lean(z), z), rx, ry) for z, rx, ry in apron], "apron", body_weights,
     seg=14, arc=(-.74, .74), shape=lambda a, i: 1.075)
loft("belt", [((0, lean(z), z), .177, .142) for z in (.945, .985)], "apron", body_weights, seg=30, caps=False)

# neck and head (head pushed forward and slightly lowered)
HY = -0.245
loft("neck", [((0, -.19, 1.41), .062, .062), ((0, -.215, 1.47), .055, .058), ((0, HY + .01, 1.53), .055, .06)],
     "skin", rigid("neck"), seg=14)
head = [(1.475, .030, .030, -.040), (1.490, .058, .062, -.022), (1.515, .078, .084, -.008), (1.545, .090, .096, 0),
        (1.580, .100, .103, .002), (1.615, .098, .102, .004), (1.645, .103, .106, .006), (1.680, .102, .108, .010),
        (1.715, .088, .097, .015), (1.740, .058, .068, .018), (1.752, .020, .025, .018)]
loft("head", [((0, HY + dy, z), rx, ry) for z, rx, ry, dy in head], "face", rigid("head"), seg=30, face_uv=True)

front = HY - .100
loft("nose", [((0, front - .016, 1.556), .010, .010), ((0, front - .030, 1.566), .024, .022),
              ((0, front - .020, 1.586), .017, .022), ((0, front - .008, 1.612), .011, .014),
              ((0, front + .004, 1.632), .008, .008)], "skin", rigid("head"), seg=10)
for s in (-1, 1):
    ex = s * .036
    blob("eye", (ex, front + .011, 1.611), (.020, .013, .013), "eye", "head")
    blob("pupil", (ex, front - .003, 1.610), (.0068, .0045, .0068), "pupil", "head")
    loft("lid", [((s * x, front + d, z), .0042, .0048) for x, d, z in
                 ((.012, .002, 1.619), (.026, -.006, 1.625), (.044, -.005, 1.624), (.060, .006, 1.615))],
         "skin", rigid("head"), seg=8)
    loft("brow", [((s * x, front + d, z), .0048, .0042) for x, d, z in
                  ((.010, -.001, 1.630), (.030, -.010, 1.641), (.052, -.004, 1.646), (.070, .012, 1.641))],
         "hair", rigid("head"), seg=6)
    blob("ear", (s * .101, HY + .012, 1.597), (.012, .020, .031), "skin", "head")
    for k in range(5):
        x = s * (.018 + k * .016)
        loft("strand", [((x, front + .012 + k * .004, 1.690), .0055, .0022),
                        ((x + s * .022, front + .006 + k * .008, 1.668 - k * .004), .0042, .0022),
                        ((x + s * .040, front + .020 + k * .009, 1.632 - k * .010), .001, .001)],
             "hair", rigid("head"), seg=6)

# headscarf with an opening for the face, knot and two tails
scarf = [(1.500, .100, .100, .022), (1.555, .114, .116, .016), (1.615, .116, .120, .012), (1.665, .118, .124, .012),
         (1.710, .108, .118, .016), (1.748, .082, .092, .020), (1.772, .040, .048, .022)]
rings = [((0, HY + dy, z), rx, ry) for z, rx, ry, dy in scarf]
openings = [1.45, 1.25, 1.15, 1.02, .72, .001, .001]
cols = 36
ob = loft("scarf", rings, "scarf", rigid("head"), seg=cols, arc=(1.0, 2 * math.pi - 1.0), caps=False)
for i, gap in enumerate(openings):
    c, rx, ry = Vector(rings[i][0]), rings[i][1], rings[i][2]
    for j in range(cols + 1):
        a = gap + (2 * math.pi - 2 * gap) * j / cols
        ob.data.vertices[i * (cols + 1) + j].co = c + Vector((math.sin(a) * rx, -math.cos(a) * ry, 0))
loft("crown", [((0, HY + .022, 1.772), .040, .048), ((0, HY + .024, 1.786), .006, .008)], "scarf", rigid("head"), seg=18)
for s in (-1, 1):
    loft("tie", [((s * .098, HY + .012, 1.528), .012, .022), ((s * .074, HY - .056, 1.496), .011, .015),
                 ((s * .032, HY - .087, 1.474), .012, .012), ((s * .006, HY - .092, 1.467), .013, .012)], "scarf", rigid("head"), seg=8)
    loft("tail", [((s * .010, -.335, 1.455), .016, .010), ((s * .038, -.375, 1.385), .032, .007),
                  ((s * .058, -.385, 1.315), .004, .003)], "scarf", rigid("chest"), seg=8)
blob("knot", (0, HY - .095, 1.466), (.028, .020, .022), "scarf", "head")

# arms, hands
JOINTS = {}
for s, tag in ((1, "L"), (-1, "R")):
    shoulder = Vector((s * .205, lean(1.34), 1.335))
    elbow = Vector((s * .295, -.135, 1.065))
    wrist = Vector((s * .305, -.265, .845))
    JOINTS[tag] = (shoulder, elbow, wrist)
    def arm_w(co, tag=tag, e=elbow):
        t = ramp(e.z + .05 - co.z, 0, .10)
        return {"upperarm." + tag: 1 - t, "forearm." + tag: t}
    loft("sleeve", [(shoulder + Vector((-s * .05, 0, .02)), .055, .065), (shoulder, .072, .075),
                    (shoulder.lerp(elbow, .5), .056, .058), (elbow.lerp(shoulder, .12), .048, .050),
                    (elbow, .047, .048), (elbow.lerp(wrist, .15), .045, .046),
                    (elbow.lerp(wrist, .72), .040, .040)], "shawl", arm_w, seg=14)
    loft("forearm", [(elbow.lerp(wrist, .65), .027, .027), (wrist, .020, .017)], "skin", rigid("forearm." + tag), seg=10)
    d = (wrist - elbow).normalized()
    palm_end = wrist + d * .075
    loft("palm", [(wrist, .022, .016), (wrist.lerp(palm_end, .55), .040, .018), (palm_end, .038, .013)],
         "skin", rigid("hand." + tag), seg=10)
    for k, length in enumerate((.068, .084, .088, .072)):
        root = palm_end + Vector((s * (k - 1.5) * -.019, 0, 0))
        mid = root + d * length * .55 + Vector((0, -.012, 0))
        tip = mid + d * length * .35 + Vector((0, -.030, -.012))
        loft("finger", [(root, .0095, .0095), (mid, .0105, .0105), (tip, .0075, .0075), (tip + Vector((0, -.016, -.012)), .001, .001)],
             "skin", rigid("hand." + tag), seg=8)
    t0 = wrist.lerp(palm_end, .25) + Vector((-s * .028, -.004, 0))
    t1 = t0 + Vector((-s * .022, -.028, -.030))
    loft("thumb", [(t0, .013, .013), (t1, .010, .010), (t1 + Vector((s * .004, -.020, -.022)), .002, .002)],
         "skin", rigid("hand." + tag), seg=8)

    # legs and felt boots
    x = s * .09
    def leg_w(co, tag=tag):
        t = ramp(.52 - co.z, 0, .10)
        return {"thigh." + tag: 1 - t, "shin." + tag: t}
    loft("leg", [((x, 0, .08), .046, .046), ((x, .006, .26), .052, .056), ((x, -.008, .47), .048, .050),
                 ((x, 0, .80), .070, .074)], "sock", leg_w, seg=14)
    loft("boot", [((x, .004, .06), .066, .070), ((x, .004, .16), .062, .066), ((x, .004, .27), .068, .072)],
         "boot", rigid("shin." + tag), seg=16)
    loft("foot", [((x, -.012, .000), .070, .122), ((x, -.014, .040), .074, .128), ((x, -.004, .085), .064, .100),
                  ((x, .006, .120), .052, .062)], "boot", rigid("shin." + tag), seg=18)

# ---------- join, rig ----------
bpy.ops.object.select_all(action="DESELECT")
for o in PARTS:
    o.select_set(True)
bpy.context.view_layer.objects.active = PARTS[0]
bpy.ops.object.join()
body = bpy.context.view_layer.objects.active
body.name = "GrannyMesh"
bm = bmesh.new(); bm.from_mesh(body.data)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(body.data); bm.free()

arm = bpy.data.armatures.new("GrannyRig")
rig = bpy.data.objects.new("GrannyRig", arm)
bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
def bone(name, head_, tail, parent=None):
    b = arm.edit_bones.new(name)
    b.head, b.tail = head_, tail
    if parent:
        b.parent = arm.edit_bones[parent]
bone("hips", (0, 0, .84), (0, 0, .98))
bone("spine", (0, 0, .98), (0, lean(1.18), 1.18), "hips")
bone("chest", (0, lean(1.18), 1.18), (0, -.19, 1.42), "spine")
bone("neck", (0, -.19, 1.42), (0, HY, 1.52), "chest")
bone("head", (0, HY, 1.52), (0, HY, 1.76), "neck")
for s, tag in ((1, "L"), (-1, "R")):
    sh, el, wr = JOINTS[tag]
    bone("upperarm." + tag, sh, el, "chest")
    bone("forearm." + tag, el, wr, "upperarm." + tag)
    bone("hand." + tag, wr, wr + (wr - el).normalized() * .12, "forearm." + tag)
    bone("thigh." + tag, (s * .09, 0, .84), (s * .09, -.008, .47), "hips")
    bone("shin." + tag, (s * .09, -.008, .47), (s * .09, 0, .05), "thigh." + tag)
bpy.ops.object.mode_set(mode="OBJECT")
body.parent = rig
body.modifiers.new("Armature", "ARMATURE").object = rig

# ---------- animation ----------
def rot(name, x=0.0, y=0.0, z=0.0):
    """Rotation given around armature axes, converted to the bone's local space."""
    rest = arm.bones[name].matrix_local.to_quaternion()
    world = Quaternion((0, 0, 1), math.radians(z)) @ Quaternion((0, 1, 0), math.radians(y)) @ Quaternion((1, 0, 0), math.radians(x))
    return rest.inverted() @ world @ rest

rig.animation_data_create()
def animate(name, frames, pose):
    act = bpy.data.actions.new(name); act.use_fake_user = True
    rig.animation_data.action = act
    for f in range(0, frames + 1, 2):
        t = f / frames
        angles, bob = pose(t, 2 * math.pi * t)
        for pb in rig.pose.bones:
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = rot(pb.name, *angles.get(pb.name, (0, 0, 0)))
            pb.keyframe_insert("rotation_quaternion", frame=f)
        hips = rig.pose.bones["hips"]
        hips.location = arm.bones["hips"].matrix_local.to_3x3().inverted() @ Vector((0, 0, bob))
        hips.keyframe_insert("location", frame=f)

# negative x swings a hanging limb forward (towards -Y)
def idle(t, p):
    twitch = math.exp(-((t - .7) / .04) ** 2)
    return ({"chest": (1.5 * math.sin(p), 0, 0), "head": (-3 + math.sin(p), 14 * twitch + 2 * math.sin(p), 4 * math.sin(p)),
             "upperarm.L": (1.5 * math.sin(p), 0, 0), "upperarm.R": (1.5 * math.sin(p + .6), 0, 0),
             "hand.L": (-5 * twitch, 0, 0)}, .004 * math.sin(p))

def gait(amp, arms, extra):
    def pose(t, p):
        s = math.sin(p)
        a = {"thigh.L": (amp * s, 0, 0), "thigh.R": (-amp * s, 0, 0),
             "shin.L": (amp * 1.3 * max(0, -math.cos(p)), 0, 0), "shin.R": (amp * 1.3 * max(0, math.cos(p)), 0, 0),
             "upperarm.L": (-arms * s, 0, 0), "upperarm.R": (arms * s, 0, 0),
             "chest": (0, 0, 3 * s), "head": (-4, 5 * s, 0)}
        for k, v in extra.items():
            a[k] = tuple(i + j for i, j in zip(a.get(k, (0, 0, 0)), v))
        return a, -.012 + .018 * abs(math.cos(p))
    return pose

animate("Idle-loop", 72, idle)
animate("Walk-loop", 32, gait(17, 9, {}))
animate("Run-loop", 20, gait(27, 7, {"spine": (9, 0, 0), "head": (-12, 0, 0),
                                      "upperarm.L": (-52, 0, 0), "upperarm.R": (-52, 0, 0),
                                      "forearm.L": (-18, 0, 0), "forearm.R": (-18, 0, 0)}))
def catch(t, p):
    k = ramp(t, 0, .45)
    k = k * k * (3 - 2 * k)
    return ({"spine": (16 * k, 0, 0), "head": (-18 * k, 12 * k, 0),
             "upperarm.L": (-85 * k, 0, -12 * k), "upperarm.R": (-85 * k, 0, 12 * k),
             "forearm.L": (-15 * k, 0, -10 * k), "forearm.R": (-15 * k, 0, 10 * k),
             "hand.L": (20 * k, 0, 0), "hand.R": (20 * k, 0, 0)}, -.03 * k)
animate("Catch", 24, catch)
rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)

bpy.context.scene.render.fps = 24
output_path = os.environ.get("GRANNY_OUTPUT", "Granny.glb")
os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=output_path, export_format="GLB",
                          export_animation_mode="ACTIONS", export_yup=True)
body.data.calc_loop_triangles()
print("TRIANGLES", len(body.data.loop_triangles), "BONES", len(arm.bones), "ACTIONS", [a.name for a in bpy.data.actions])