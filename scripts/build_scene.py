# JaKing RGB Gaming Set - keyboard + mouse + mousepad
# Run inside a NEW blank .blend file (Blender 4.2+ / 5.x):  Scripting tab > Open > Run Script
import bpy, bmesh, math, os, colorsys
import numpy as np
from mathutils import Vector, Matrix

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(PROJ, "textures")
os.makedirs(TEX, exist_ok=True)
if len(bpy.data.objects):
    raise RuntimeError("Run this in a new blank .blend file")
scene = bpy.context.scene

def coll(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c
C_KB, C_MS, C_PAD, C_ENV = coll("Keyboard"), coll("Mouse"), coll("Mousepad"), coll("Studio")

# ---------------------------------------------------------------- materials
def principled(mat):
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    for n in nt.nodes:
        if n.type == "BSDF_PRINCIPLED":
            return n
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(p.outputs[0], o.inputs[0])
    return p

def make_mat(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    p = principled(m)
    p.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission Color"].default_value = (emit[0], emit[1], emit[2], 1)
        p.inputs["Emission Strength"].default_value = strength
    c = emit or color
    m.diffuse_color = (c[0], c[1], c[2], 1)
    return m

def tex_mat(name, img, rough, emit_strength=0.0, base=(0.012, 0.012, 0.014)):
    m = bpy.data.materials.new(name)
    p = principled(m)
    nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    t.location = (-420, 200)
    p.inputs["Roughness"].default_value = rough
    if emit_strength > 0:
        p.inputs["Base Color"].default_value = (base[0], base[1], base[2], 1)
        nt.links.new(t.outputs["Color"], p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = emit_strength
    else:
        nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
    return m

M_CASE  = make_mat("KB_Case_Black", (0.012, 0.012, 0.015), 0.42)
M_PLATE = make_mat("KB_Plate_Metal", (0.03, 0.03, 0.036), 0.32, 0.9)
M_KEY   = make_mat("Keycap_Black", (0.016, 0.016, 0.019), 0.5)
M_RUB   = make_mat("Rubber_Black", (0.01, 0.01, 0.011), 0.85)
M_CABLE = make_mat("Cable_Braided", (0.02, 0.02, 0.022), 0.75)
M_WHITE = make_mat("Glow_White", (0.9, 0.9, 0.9), 0.5, 0, (0.85, 0.92, 1.0), 2.5)
M_LED   = make_mat("LED_Blue", (0.0, 0.1, 0.6), 0.3, 0, (0.05, 0.35, 1.0), 6.0)
M_WHEEL = make_mat("Wheel_Glow", (0.0, 0.2, 0.3), 0.3, 0, (0.0, 0.8, 1.0), 5.0)
M_PRINT = make_mat("Pad_Print_White", (0.85, 0.9, 0.92), 0.6)
M_DESK  = make_mat("Desk_Dark", (0.022, 0.022, 0.026), 0.38)
NZ = 16
ZONES = []
for i in range(NZ):
    h = (0.62 + (i + 0.5) / NZ * 0.98) % 1.0
    rgb = colorsys.hsv_to_rgb(h, 1.0, 1.0)
    ZONES.append(make_mat("RGB_Zone_%02d" % i, (0.01, 0.01, 0.01), 0.4, 0, rgb, 3.2))

# ---------------------------------------------------------------- mesh helpers
def finish(bm, name, smooth=True, angle=35):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        try:
            me.set_sharp_from_angle(angle=math.radians(angle))
        except Exception:
            pass
    me.update()
    return me

def add(name, me, col, mats=(), loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if me is not None:
        for m in mats:
            if m.name not in me.materials:
                me.materials.append(m)
    ob.location = loc
    ob.rotation_euler = rot
    if parent:
        ob.parent = parent
    return ob

def box_bm(sx, sy, sz, bevel=0.0, seg=2, z0=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z = (v.co.z + 0.5) * sz + z0
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=seg, affect="EDGES", profile=0.5)
    return bm

def ellipsoid_me(name, sx, sy, sz, seg=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    return finish(bm, name, angle=180)

def text_mesh(name, entries, mats, col):
    tmp = []
    for (txt, x, y, z, size, mi) in entries:
        cu = bpy.data.curves.new("tmpfont", "FONT")
        cu.body = txt
        cu.size = size
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.resolution_u = 3
        ob = bpy.data.objects.new("tmpfont", cu)
        col.objects.link(ob)
        ob.location = (x, y, z)
        tmp.append((ob, cu, mi))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for ob, cu, mi in tmp:
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        me.transform(ob.matrix_world)
        nf = len(bm.faces)
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[nf:]:
            f.material_index = mi
        bpy.data.meshes.remove(me)
    for ob, cu, mi in tmp:
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
    me = finish(bm, name, smooth=False)
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob

def cable(name, pts, r, col, mat):
    cu = bpy.data.curves.new(name + "_crv", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    cu.resolution_u = 14
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    tmp = bpy.data.objects.new(name + "_tmp", cu)
    col.objects.link(tmp)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    me.name = name
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob

# ---------------------------------------------------------------- procedural textures
def voronoi(W, H, n, seed):
    rng = np.random.default_rng(seed)
    pts = rng.random((n, 2))
    pts[:, 0] *= W / H
    xs = (np.arange(W) + 0.5) / H
    ys = (np.arange(H) + 0.5) / H
    d1 = np.empty((H, W), np.float32)
    d2 = np.empty((H, W), np.float32)
    idx = np.empty((H, W), np.int32)
    for r0 in range(0, H, 64):
        yy = ys[r0:r0 + 64][:, None, None]
        xx = xs[None, :, None]
        d = np.sqrt((xx - pts[None, None, :, 0]) ** 2 + (yy - pts[None, None, :, 1]) ** 2)
        idx[r0:r0 + 64] = np.argmin(d, axis=2)
        part = np.partition(d, 1, axis=2)
        d1[r0:r0 + 64] = part[:, :, 0]
        d2[r0:r0 + 64] = part[:, :, 1]
    return d1, d2, idx, rng

def hsv_rgb(h, s, v):
    k = np.stack([(h * 6 + o) % 6 for o in (0, 4, 2)], axis=-1)
    rgb = np.clip(np.abs(k - 3) - 1, 0, 1)
    return v[..., None] * (1 - s + s * rgb)

def save_img(name, arr):
    H, W = arr.shape[:2]
    img = bpy.data.images.new(name, W, H, alpha=False)
    rgba = np.ones((H, W, 4), np.float32)
    rgba[..., :3] = np.clip(arr, 0, 1)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = os.path.join(TEX, name + ".png")
    img.file_format = "PNG"
    img.save()
    return img

# mouse: glowing rainbow crackle
W = H = 1024
d1, d2, _, _ = voronoi(W, H, 85, 7)
e = d2 - d1
I = np.clip(np.clip(1 - e / 0.010, 0, 1) ** 1.2 + np.clip(1 - e / 0.045, 0, 1) ** 2 * 0.22, 0, 1)
uu, vv = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H)
seam = np.exp(-((uu - 0.5) / 0.004) ** 2) * (vv > 0.66)
arc_v = 0.56 - 1.1 * (uu - 0.5) ** 2
seam = seam + np.exp(-((vv - arc_v) / 0.004) ** 2) * (np.abs(uu - 0.5) < 0.40)
I = np.clip(I + 0.55 * np.clip(seam, 0, 1), 0, 1)
hue = (np.arctan2(vv - 0.5, uu - 0.5) / (2 * math.pi) + 0.62) % 1.0
IMG_CRACK = save_img("MouseCrackle", hsv_rgb(hue, 1.0, I))

# mousepad: low-poly teal shards
PW, PH = 1024, 880
d1, d2, idx, rng = voronoi(PW, PH, 46, 21)
shade = rng.random(46)[idx]
uu, vv = np.meshgrid((np.arange(PW) + 0.5) / PW, (np.arange(PH) + 0.5) / PH)
g = np.clip(0.15 + 0.85 * (0.55 * uu + 0.45 * vv), 0, 1) * (0.35 + 0.65 * shade)
navy = np.array([0.012, 0.03, 0.065])
teal = np.array([0.0, 0.42, 0.46])
pad = navy[None, None, :] * (1 - g[..., None]) + teal[None, None, :] * g[..., None]
edge = np.clip(1 - (d2 - d1) / 0.006, 0, 1)
pad = pad + edge[..., None] * np.array([0.05, 0.5, 0.55]) * 0.5
bd = np.minimum(np.minimum(uu, 1 - uu) * (PW / PH), np.minimum(vv, 1 - vv))
pad = pad * np.clip(bd / 0.03, 0.25, 1)[..., None]
IMG_PAD = save_img("MousepadPrint", pad)

M_CRACK = tex_mat("Mouse_Crackle", IMG_CRACK, 0.3, 4.0)
M_PAD = tex_mat("Mousepad_Print", IMG_PAD, 0.8)

# ---------------------------------------------------------------- keyboard
U = 0.19
TW, TD = 22.5, 6.3
RY = [0.5, 1.8, 2.8, 3.8, 4.8, 5.8]
def ks(s):
    return [(c, 1) for c in s.split()]
keys = []
def row(x0, yc, items):
    x = x0
    for lab, w in items:
        if lab is not None:
            keys.append((lab, x + w / 2, yc, w, 1))
        x += w
row(0, RY[0], [("Esc", 1), (None, 1)] + ks("F1 F2 F3 F4") + [(None, .5)] + ks("F5 F6 F7 F8") + [(None, .5)] + ks("F9 F10 F11 F12"))
row(0, RY[1], ks("` 1 2 3 4 5 6 7 8 9 0 - =") + [("Bksp", 2)])
row(0, RY[2], [("Tab", 1.5)] + ks("Q W E R T Y U I O P [ ]") + [("\\", 1.5)])
row(0, RY[3], [("Caps", 1.75)] + ks("A S D F G H J K L ; '") + [("Enter", 2.25)])
row(0, RY[4], [("Shift", 2.25)] + ks("Z X C V B N M , . /") + [("Shift", 2.75)])
row(0, RY[5], [("Ctrl", 1.25), ("Win", 1.25), ("Alt", 1.25), (" ", 6.25), ("Alt", 1.25), ("Fn", 1.25), ("Menu", 1.25), ("Ctrl", 1.25)])
NX = 15.25
row(NX, RY[0], ks("PrtSc ScrLk Pause"))
row(NX, RY[1], ks("Ins Home PgUp"))
row(NX, RY[2], ks("Del End PgDn"))
row(NX, RY[4], [(None, 1), ("^", 1)])
row(NX, RY[5], ks("< v >"))
PX = 18.5
row(PX, RY[1], ks("Num / * -"))
row(PX, RY[2], ks("7 8 9"))
row(PX, RY[3], ks("4 5 6"))
row(PX, RY[4], ks("1 2 3"))
row(PX, RY[5], [("0", 2), (".", 1)])
keys.append(("+", PX + 3.5, (RY[2] + RY[3]) / 2, 1, 2))
keys.append(("Ent", PX + 3.5, (RY[4] + RY[5]) / 2, 1, 2))

KB = add("Keyboard_Root", None, C_KB, loc=(-0.75, 0.35, 0))
Wc, Dc, hf, hb = TW * U + 0.26, TD * U + 0.26, 0.10, 0.27
bm = bmesh.new()
pts = [(-Wc/2, -Dc/2, 0), (Wc/2, -Dc/2, 0), (Wc/2, Dc/2, 0), (-Wc/2, Dc/2, 0),
       (-Wc/2, -Dc/2, hf), (Wc/2, -Dc/2, hf), (Wc/2, Dc/2, hb), (-Wc/2, Dc/2, hb)]
v = [bm.verts.new(p) for p in pts]
for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
    bm.faces.new([v[i] for i in f])
bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.035, segments=3, affect="EDGES", profile=0.5)
bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
add("KB_Case", finish(bm, "KB_Case", angle=30), C_KB, [M_CASE], parent=KB)
slope = math.atan2(hb - hf, Dc)
PL = add("KB_Plate_Frame", None, C_KB, loc=(0, 0, (hf + hb) / 2 + 0.001), rot=(slope, 0, 0), parent=KB)
add("KB_Top_Plate", finish(box_bm(TW * U + 0.10, TD * U + 0.10, 0.012, 0.004, 2), "KB_Top_Plate"), C_KB, [M_PLATE], parent=PL)

CAPS = {}
def keycap_mesh(w, d, h=0.085, inset=0.026):
    k = (round(w, 4), round(d, 4))
    if k in CAPS:
        return CAPS[k]
    bm = bmesh.new()
    cs = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    b = [bm.verts.new((sx * w / 2, sy * d / 2, 0)) for sx, sy in cs]
    t = [bm.verts.new((sx * (w / 2 - inset), sy * (d / 2 - inset) + 0.006, h)) for sx, sy in cs]
    bm.faces.new(t)
    bm.faces.new(b[::-1])
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((b[i], b[j], t[j], t[i]))
    edges = [ed for ed in bm.edges if not (ed.verts[0].co.z == 0 and ed.verts[1].co.z == 0)]
    bmesh.ops.bevel(bm, geom=edges, offset=0.012, segments=3, affect="EDGES", profile=0.5)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = finish(bm, "Keycap_%dx%d" % (round(w * 1000), round(d * 1000)), angle=30)
    me.materials.append(M_KEY)
    CAPS[k] = me
    return me

Z0, CAPH, GAP = 0.05, 0.085, 0.022
bl = bmesh.new()
legends = []
NAMES = {" ": "Space", "`": "Tilde", "-": "Minus", "=": "Equals", "[": "LBracket", "]": "RBracket", "\\": "Backslash",
         ";": "Semicolon", "'": "Quote", ",": "Comma", ".": "Period", "/": "Slash", "^": "Up", "<": "Left", "v": "Down",
         ">": "Right", "*": "Star", "+": "Plus"}
for n, (lab, xc, yc, wu, hu) in enumerate(keys):
    X, Y = (xc - TW / 2) * U, (TD / 2 - yc) * U
    w, d = wu * U - GAP, hu * U - GAP
    add("Key_%03d_%s" % (n, NAMES.get(lab, lab)), keycap_mesh(w, d), C_KB, loc=(X, Y, Z0), parent=PL)
    zi = min(NZ - 1, int(xc / TW * NZ))
    ret = bmesh.ops.create_cube(bl, size=1.0, matrix=Matrix.Translation((X, Y, 0.012 + 0.023)) @ Matrix.Diagonal((w - 0.05, d - 0.05, 0.046, 1)))
    for vv_ in ret["verts"]:
        for f in vv_.link_faces:
            f.material_index = zi
    if lab.strip():
        topw = w - 0.052
        size = 0.075 if len(lab) == 1 else min(0.045, 0.92 * topw / (len(lab) * 0.58))
        legends.append((lab, X, Y + 0.006, Z0 + CAPH + 0.0015, size, zi))
me = finish(bl, "KB_Backlight", smooth=False)
add("KB_Backlight", me, C_KB, ZONES, parent=PL)

# indicator LEDs + brand
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.02, radius2=0.02, depth=0.012)
led_me = finish(bm, "KB_LED", angle=40)
YF = (TD / 2 - RY[0]) * U
for i, lab in enumerate(("NUM", "CAPS", "SCR")):
    X = (PX + 0.7 + i * 1.3 - TW / 2) * U
    add("KB_LED_%s" % lab, led_me, C_KB, [M_LED], loc=(X, YF + 0.03, 0.018), parent=PL)
    legends.append((lab, X, YF - 0.035, 0.0135, 0.03, NZ))
legends.append(("JAKING", (NX + 1.5 - TW / 2) * U, (TD / 2 - RY[3]) * U + 0.01, 0.0135, 0.065, NZ))
lg = text_mesh("KB_Legends", legends, ZONES + [M_WHITE], C_KB)
lg.parent = PL

kc = cable("KB_Cable", [(-0.6, Dc / 2 - 0.02, 0.14), (-0.6, Dc / 2 + 0.35, 0.05), (-0.2, Dc / 2 + 0.9, 0.024), (0.9, Dc / 2 + 1.5, 0.024), (2.4, Dc / 2 + 3.2, 0.024)], 0.024, C_KB, M_CABLE)
kc.parent = KB

# ---------------------------------------------------------------- mousepad
PADC = Vector((2.9, 0.15, 0.0))
bm = box_bm(2.2, 1.9, 0.03)
vert_edges = [ed for ed in bm.edges if abs(ed.verts[0].co.z - ed.verts[1].co.z) > 0.01]
bmesh.ops.bevel(bm, geom=vert_edges, offset=0.12, segments=8, affect="EDGES", profile=0.5)
uvl = bm.loops.layers.uv.new("UVMap")
for f in bm.faces:
    for l in f.loops:
        l[uvl].uv = (l.vert.co.x / 2.2 + 0.5, l.vert.co.y / 1.9 + 0.5)
PAD = add("Mousepad", finish(bm, "Mousepad", angle=30), C_PAD, [M_PAD], loc=PADC)
logo = text_mesh("Mousepad_Logo", [("JAKING", -0.55, -0.56, 0.0315, 0.24, 0), ("GAMING MOUSE PAD", -0.55, -0.74, 0.0315, 0.07, 0)], [M_PRINT], C_PAD)
logo.parent = PAD

# ---------------------------------------------------------------- mouse
def sstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

def mdef(x, y, z):
    r = math.hypot(x, y)
    if r > 1e-9:
        cx, cy = x / r, y / r
        x = r * math.copysign(abs(cx) ** 0.8, cx)
        y = r * math.copysign(abs(cy) ** 0.8, cy)
    y = max(-1.0, min(1.0, y))
    y = y - 0.22 * (1 - y * y)
    t = (y + 1) / 2
    hs = 0.40 * (1.0 - 0.40 * sstep(0.3, 1.0, t))
    Z = z * hs if z >= 0 else z * 0.03
    ws = 0.34 * (1 - 0.09 * math.exp(-((y - 0.1) / 0.4) ** 2)) * (1 - 0.05 * y)
    return Vector((x * ws, y * 0.62, Z + 0.03))

bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=1.0)
for vtx in bm.verts:
    vtx.co = mdef(*vtx.co)
uvl = bm.loops.layers.uv.new("UVMap")
for f in bm.faces:
    for l in f.loops:
        l[uvl].uv = (l.vert.co.x / 0.8 + 0.5, l.vert.co.y / 1.4 + 0.5)
MS = add("Mouse_Root", None, C_MS, loc=PADC + Vector((0.3, 0.12, 0.031)), rot=(0, 0, math.radians(8)))
add("Mouse_Body", finish(bm, "Mouse_Body", angle=180), C_MS, [M_CRACK], parent=MS)

def centerline(ytarget):
    best = None
    for i in range(1, 400):
        s = math.pi * i / 400
        p = mdef(0.0, math.cos(s), math.sin(s))
        if best is None or abs(p.y - ytarget) < abs(best[0].y - ytarget):
            q = mdef(0.0, math.cos(s + 0.01), math.sin(s + 0.01))
            best = (p, math.atan2(q.z - p.z, q.y - p.y))
    return best

pw, ang = centerline(0.30)
pitch = ang if abs(ang) < math.pi / 2 else ang - math.copysign(math.pi, ang)
add("Mouse_Wheel_Well", ellipsoid_me("Mouse_Wheel_Well", 0.05, 0.15, 0.018), C_MS, [M_RUB], loc=(0, pw.y, pw.z), rot=(pitch, 0, 0), parent=MS)
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=0.075, radius2=0.075, depth=0.05, matrix=Matrix.Rotation(math.pi / 2, 4, "Y"))
add("Mouse_Wheel", finish(bm, "Mouse_Wheel", angle=40), C_MS, [M_RUB], loc=(0, pw.y, pw.z - 0.035), parent=MS)
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=0.068, radius2=0.068, depth=0.066, matrix=Matrix.Rotation(math.pi / 2, 4, "Y"))
add("Mouse_Wheel_Glow", finish(bm, "Mouse_Wheel_Glow", angle=40), C_MS, [M_WHEEL], loc=(0, pw.y, pw.z - 0.035), parent=MS)
pd, ang = centerline(0.08)
pitch = ang if abs(ang) < math.pi / 2 else ang - math.copysign(math.pi, ang)
add("Mouse_DPI_Button", finish(box_bm(0.07, 0.11, 0.02, 0.008, 2, -0.008), "Mouse_DPI_Button"), C_MS, [M_RUB], loc=(0, pd.y, pd.z), rot=(pitch, 0, 0), parent=MS)
sb = ellipsoid_me("Mouse_Side_Button", 0.02, 0.105, 0.036)
for i, sy in enumerate((0.42, 0.02)):
    sz = 0.5
    p = mdef(-math.sqrt(max(0.0, 1 - sy * sy - sz * sz)), sy, sz)
    add("Mouse_Side_Button_%d" % (i + 1), sb, C_MS, [M_RUB], loc=p, rot=(0, math.radians(-25), 0), parent=MS)

front = MS.matrix_basis @ mdef(0.0, math.cos(0.12), math.sin(0.12))
cable("Mouse_Cable", [front + Vector((0.0, -0.03, -0.02)), front + Vector((0.02, 0.3, -0.07)), Vector((front.x + 0.15, 1.25, 0.022)), Vector((front.x - 0.3, 2.3, 0.022)), Vector((front.x - 0.9, 3.9, 0.022))], 0.022, C_MS, M_CABLE)

# ---------------------------------------------------------------- studio
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
for vtx in bm.verts:
    vtx.co.x *= 8
    vtx.co.y *= 5.5
add("Desk", finish(bm, "Desk", smooth=False), C_ENV, [M_DESK], loc=(0.6, 0.5, -0.002))

def light(name, kind, loc, energy, color, size=4.0):
    l = bpy.data.lights.new(name, kind)
    l.energy = energy
    l.color = color
    if kind == "AREA":
        l.size = size
    ob = bpy.data.objects.new(name, l)
    C_ENV.objects.link(ob)
    ob.location = loc
    return ob
tgt = add("Cam_Target", None, C_ENV, loc=(0.55, 0.35, 0.1))
for ob in (light("Key_Light", "AREA", (0.5, -3.0, 6.0), 160, (1, 0.97, 0.94), 6.0),
           light("Rim_Light", "AREA", (-5.5, 4.5, 3.0), 110, (0.35, 0.55, 1.0), 3.0)):
    c = ob.constraints.new("TRACK_TO")
    c.target = tgt
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
cam = bpy.data.cameras.new("Camera")
cam.lens = 34
camo = bpy.data.objects.new("Camera", cam)
C_ENV.objects.link(camo)
camo.location = (0.55, -5.9, 4.75)
c = camo.constraints.new("TRACK_TO")
c.target = tgt
c.track_axis = "TRACK_NEGATIVE_Z"
c.up_axis = "UP_Y"
scene.camera = camo

world = bpy.data.worlds.new("Studio_World")
scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
for n in world.node_tree.nodes:
    if n.type == "BACKGROUND":
        n.inputs[0].default_value = (0.004, 0.005, 0.012, 1)
        n.inputs[1].default_value = 1.0
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scene.render.engine = eng
        break
    except Exception:
        pass
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
try:
    scene.view_settings.view_transform = "Standard"
except Exception:
    pass
print("JaKing RGB Gaming Set built:", len(bpy.data.objects), "objects")
