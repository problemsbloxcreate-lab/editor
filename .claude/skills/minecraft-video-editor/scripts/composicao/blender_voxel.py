"""Textura do Minecraft -> objeto 3D de cubinhos animado (PNG com transparência, uma imagem por quadro). Cycles na placa de vídeo.

    blender -b --factory-startup -P blender_voxel.py -- config.json            # tudo
    blender -b --factory-startup -P blender_voxel.py -- config.json 0,40,100   # só estes quadros (olhe antes de render inteiro)

config.json:
{
 "modo": "vitrine",           vitrine = entra girando, mostra, racha e EXPLODE (tela cheia)
                              laco    = 0-29 surge, 30-89 gira em laço, 90-129 estoura (sprite 640x640, para graficos.estouram)
                              queda   = 3 cópias caem e ficam boiando (pagamento, item recebido)
 "saida": "C:/projeto/3d/coracao",
 "camadas": [{"png": "C:/.../container.png", "material": "linha"}, {"png": "C:/.../frozen_full.png", "material": "gelo"}],
                              a última camada cobre as anteriores; material: gelo | geada | linha | brilho | escuro | metal | neutro
 "pingentes": true,           gelo pendurado (só vitrine)
 "luz": "fria" | "quente" | "neutra",
 "quebra": 1.78,              instante (s) em que a vitrine explode; null = não quebra
 "quadros": [0, 140], "amostras": 48, "escala": 1.0, "tela": [1920, 1080], "fps": 60
}
Caminho de saída ABSOLUTO (relativo cai na pasta do Blender). Vitrine em 1080p leva ~2 s por quadro; laço ~0,5 s.
"""
import json, math, random, sys
import bmesh, bpy
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]; C = json.load(open(a[0], encoding='utf8')); MODO = C['modo']; F0, F1 = C.get('quadros', {'vitrine': [0, 140], 'laco': [0, 129], 'queda': [0, 90]}[MODO]); SC = C.get('escala', 1.); FPS = C.get('fps', 60)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'
p = bpy.context.preferences.addons['cycles'].preferences
for tipo in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'NONE'):
    try: p.compute_device_type = tipo
    except TypeError: continue
    p.get_devices()
    for d in p.devices: d.use = d.type == tipo
    if any(d.use for d in p.devices): break
S.cycles.device = 'GPU' if tipo != 'NONE' else 'CPU'; S.cycles.samples = C.get('amostras', 48); S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'; S.cycles.use_persistent_data = False
S.render.film_transparent = True; S.cycles.film_transparent_glass = True; S.view_settings.view_transform = 'Standard'; S.render.fps = FPS; S.cycles.max_bounces = 8; S.cycles.transparent_max_bounces = 16; S.cycles.transmission_bounces = 6; S.cycles.caustics_reflective = S.cycles.caustics_refractive = False
I = S.render.image_settings; I.file_format = 'PNG'; I.color_mode = 'RGBA'; I.compression = 30; S.render.use_motion_blur = True; S.render.motion_blur_shutter = .45

W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; nt = W.node_tree; bg = nt.nodes['Background']; gr = nt.nodes.new('ShaderNodeTexGradient'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); cr = nt.nodes.new('ShaderNodeValToRGB')
mp.inputs['Rotation'].default_value = (0, math.radians(90), 0)
for x, y in ((tc.outputs['Generated'], mp.inputs['Vector']), (mp.outputs['Vector'], gr.inputs['Vector']), (gr.outputs['Color'], cr.inputs['Fac']), (cr.outputs['Color'], bg.inputs['Color'])): nt.links.new(x, y)
LUZ = {'fria': ((.55, .8, 1), (.5, .85, 1), (.6, .85, 1)), 'quente': ((1, .7, .6), (1, .5, .5), (1, .6, .6)), 'neutra': ((.85, .92, 1), (1, 1, 1), (.9, .95, 1))}[C.get('luz', 'neutra')]
cr.color_ramp.elements[0].color = (.18, .28, .45, 1); cr.color_ramp.elements[1].color = (1, 1, 1, 1); bg.inputs['Strength'].default_value = .9


def light(loc, e, size, col=(1, 1, 1)):
    l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = size; l.color = col; o = bpy.data.objects.new('l', l); o.location = loc; o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); S.collection.objects.link(o)


def srgb(h): f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4; return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))


def pixels(png):
    im = bpy.data.images.load(png); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; P = list(im.pixels); d = {}
    if h > w: h0 = h - w; h = w                                                      # textura animada: usa o primeiro quadro
    else: h0 = 0
    for y in range(h):
        for x in range(w):
            i = 4 * ((y + h0) * w + x); r, g, b, al = P[i:i + 4]
            if al > .1: d[(x, y)] = '%02x%02x%02x' % (round(r * 255), round(g * 255), round(b * 255))
    return d, w, h


_c, _m = {}, {}


def cubo(bev):
    if bev not in _c:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=3, affect='EDGES', profile=.6); m = bpy.data.meshes.new('c'); bm.to_mesh(m)
        for f in m.polygons: f.use_smooth = True
        _c[bev] = m
    return _c[bev]


def mat(h, kind):
    if (h, kind) in _m: return _m[(h, kind)]
    m = bpy.data.materials.new(h + kind); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; c = srgb(h); I = b.inputs; I['Base Color'].default_value = (*c, 1)
    V = dict(gelo=(.10, .45, .8, .38, 0), geada=(.35, .3, 0, .55, 0), linha=(.3, 0, .35, .15, 0), brilho=(.22, 0, .6, .45, 0), escuro=(.3, 0, .4, 0, 0), metal=(.28, 0, .5, .22, .55), neutro=(.45, 0, .15, .12, 0))[kind]
    for n, v in zip(('Roughness', 'Transmission Weight', 'Coat Weight', 'Emission Strength', 'Metallic'), V): I[n].default_value = v
    I['Emission Color'].default_value = (.75, .93, 1, 1) if kind == 'geada' else (*c, 1); I['Coat Roughness'].default_value = .05
    if kind == 'gelo':                                                               # relevo e veios de geada por dentro
        I['IOR'].default_value = 1.31; n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.2; n.inputs['Detail'].default_value = 8; n.inputs['Roughness'].default_value = .7
        bu = t.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .28; bu.inputs['Distance'].default_value = .12; tc = t.nodes.new('ShaderNodeTexCoord'); oi = t.nodes.new('ShaderNodeObjectInfo'); ad = t.nodes.new('ShaderNodeVectorMath'); mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; rp = t.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .54; rp.color_ramp.elements[1].position = .66
        for x, y in ((tc.outputs['Object'], ad.inputs[0]), (oi.outputs['Random'], ad.inputs[1]), (ad.outputs[0], n.inputs['Vector']), (n.outputs['Fac'], bu.inputs['Height']), (bu.outputs['Normal'], I['Normal']), (n.outputs['Fac'], rp.inputs['Fac']), (rp.outputs['Color'], mx.inputs['Factor']), (mx.outputs['Result'], I['Base Color'])): t.links.new(x, y)
        mx.inputs['A'].default_value = (*c, 1); mx.inputs['B'].default_value = (.86, .97, 1, 1)
    _m[(h, kind)] = m; return m


def ob(mesh, m, par, loc, sc):
    o = bpy.data.objects.new('o', mesh); o.location = loc; o.scale = sc; S.collection.objects.link(o); o.parent = par
    if not o.material_slots: mesh.materials.append(None)
    o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m; return o


cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co; co.rotation_euler = (math.radians(90), 0, 0); cam.lens = 50


def res(w, h): S.render.resolution_x = int(w * SC); S.render.resolution_y = int(h * SC); S.render.resolution_percentage = 100


eo = lambda t: 1 - (1 - t) ** 3
clamp = lambda x: max(0, min(1, x))
def back(t, s=1.9): t -= 1; return 1 + (s + 1) * t ** 3 + s * t * t


rnd = random.Random(7); cel = {}
for c in C['camadas']:
    d, w, h = pixels(c['png']); cel.update((k, (c.get('material', 'neutro'), c.get('cor') or v)) for k, v in d.items())
E = 9 / max(max(x for x, _ in cel) - min(x for x, _ in cel) + 1, max(y for _, y in cel) - min(y for _, y in cel) + 1)      # qualquer textura ocupa o mesmo espaço na tela
MX, MY = (max(x for x, _ in cel) + min(x for x, _ in cel)) / 2, (max(y for _, y in cel) + min(y for _, y in cel)) / 2


def novo_pai(): r = bpy.data.objects.new('r', None); S.collection.objects.link(r); return r
def chave(o, f, *q):
    for k in q or ('location', 'rotation_euler', 'scale'): o.keyframe_insert(k, frame=f)


if MODO == 'queda':
    tl = C.get('tela', [820, 700]); res(*tl); co.location = (0, -60, 0); light((-14, -24, 24), 9000, 10); light((22, -12, 4), 4000, 8, LUZ[0]); light((0, 20, 14), 6000, 10, LUZ[1]); light((4, -20, -18), 1800, 8, LUZ[2]); It = []
    k0 = 16 / 9 * E
    for X, Z, Y, dl in ((-7.0, -5.6, 0, 0), (7.2, -3.6, 1.4, 5), (-1.6, 5.6, -.8, 10)):
        r = novo_pai(); It.append((r, X, Z, Y, dl))
        for (x, y), (m, c) in cel.items(): ob(cubo(.05), mat(c, m), r, (x - MX, 0, y - MY), (1.003, 1.5, 1.003))
    for f in range(F0, F1 + 1):
        for n, (r, X, Z, Y, dl) in enumerate(It):
            k = clamp((f - dl) / 16); z = max(.001, back(k, 2.3)) * min(1, k0); r.scale = (z,) * 3; r.location = (X, Y, Z + (1 - eo(k)) * 16 + .35 * math.sin((f + n * 14) / 13)); r.rotation_euler = (math.radians(8), 0, math.radians((1 - eo(k)) * -240 + 26 * math.sin((f - dl) / 21 + n * .7))); chave(r, f)
else:
    root = novo_pai(); V = []; prof = 1.7; vit = MODO == 'vitrine'
    for (x, y), (m, c) in cel.items():
        X, Z = x - MX, y - MY
        for i in range(2):
            for j in range(2):
                for k in range(2):
                    sy = prof / 2 * (1. if m in ('linha', 'escuro') else .86); loc = Vector((X + (i - .5) / 2, (k - .5) * sy, Z + (j - .5) / 2)); V.append((ob(cubo(.035 if vit else .05), mat(c, m), root, loc, (.502, sy * 1.004, .502)), loc, (.5, sy, .5)))
    if vit and C.get('pingentes'):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, segments=6, radius1=.5, radius2=.02, depth=1, cap_ends=True); cone = bpy.data.meshes.new('k'); bm.to_mesh(cone); cols = {}
        for x, y in cel: cols.setdefault(x, []).append(y)
        for x, ys in cols.items():
            X = x - MX; zb, zt = min(ys) - MY - .5, max(ys) - MY + .5
            for q in range(7):
                baixo = q < 3; L = rnd.uniform(.35, 1.15) if baixo else rnd.uniform(.18, .5); r = rnd.uniform(.10, .2) if baixo else rnd.uniform(.08, .17)
                o = ob(cone, mat('bfeaff' if baixo else 'e6f8ff', 'geada'), root, (X + rnd.uniform(-.42, .42), rnd.uniform(-.6, .6), zb - L / 2 + .08 if baixo else zt + L / 2 - .06), (r * 2, r * 2, L)); o.rotation_euler = (math.pi, 0, 0) if baixo else (rnd.uniform(-.35, .35), rnd.uniform(-.35, .35), 0); V.append((o, Vector(o.location), tuple(o.scale)))
    light((-6, -9, 8), 900 if vit else 800, 5); light((8, -4, 2), 500, 3, LUZ[0]); light((0, 8, 5), 1100, 5, LUZ[1]); light((0, -8, -6), 260, 5, LUZ[2]); vel = []
    for o, loc, sc in V:
        d = Vector((loc.x, -rnd.uniform(.4, 3.2) if rnd.random() < .72 else rnd.uniform(.2, 2), loc.z * .9 + rnd.uniform(0, 1.2))).normalized(); vel.append((d * rnd.uniform(7, 24), Vector([rnd.uniform(-1, 1) for _ in range(3)]) * rnd.uniform(4, 13)))
    if vit:
        res(*C.get('tela', [1920, 1080])); co.location = (0, -30, 0); cam.sensor_fit = 'VERTICAL' if C.get('tela', [2, 1])[0] < C.get('tela', [2, 1])[1] else 'AUTO'; TQ = C.get('quebra', 1.78); TS = 1e9 if TQ is None else TQ; base = .80 * E
        if cam.sensor_fit == 'VERTICAL': cam.sensor_height = 36; base *= .95
        for f in range(F0, F1 + 1):
            t = f / FPS; u = min(t, TS); z = back(clamp(u / .30), 2.2) * base; q = clamp((u - .42) / .90); q = q * q * (3 - 2 * q); ang = -250 * (1 - eo(clamp(u / .50))) + 360 * q + 9 * math.sin(max(0, u - 1.2) * 7); sh = 0
            if TS - .42 < u < TS: k = (u - (TS - .42)) / .42; sh = .16 * k; z *= 1 + .10 * k
            r = random.Random(f); root.scale = (max(z, .001),) * 3; root.rotation_euler = (math.radians(6), math.radians(16 * math.exp(-u * 4) * math.cos(u * 14)), math.radians(ang)); root.location = (r.uniform(-sh, sh), 0, .55 + .18 * math.sin(u * 4.2) + r.uniform(-sh, sh)); chave(root, f)
            for (o, loc, sc), (v, w_) in zip(V, vel):
                if t <= TS:
                    o.location = loc * (1 + .10 * clamp((t - (TS - .42)) / .42)); o.keyframe_insert('location', frame=f)                                  # as rachaduras abrem antes de explodir
                    if f == F0: chave(o, f, 'rotation_euler', 'scale')
                else:
                    if 'e0' not in o: o['e0'] = list(o.rotation_euler)
                    d = t - TS; o.location = loc * 1.10 + v * (1 - math.exp(-2.6 * d)) / 2.6 + Vector((0, 0, -9.0 * d * d)); e0 = o['e0']; o.rotation_euler = tuple(e0[i] + w_[i] * d for i in range(3)); o.scale = tuple(s * (1 - .75 * clamp(d / .62)) for s in sc); chave(o, f)
    else:
        res(*C.get('tela', [640, 640])); co.location = (0, -30, 0); cam.lens = 64
        for f in range(F0, F1 + 1):
            t = max(0, (f - 93) / 60) if f >= 93 else None
            if f < 90: z = max(.001, back(clamp(f / 13), 2.6)) if f < 30 else 1; ang = (-200 * (1 - eo(clamp(f / 20))) if f < 30 else 0) + 24 * math.sin(2 * math.pi * (f - 30) / 60)
            else: z = 1 + .12 * clamp((f - 90) / 3); ang = 0
            root.scale = (z * .82 * E,) * 3; root.rotation_euler = (math.radians(8), 0, math.radians(ang)); chave(root, f, 'scale', 'rotation_euler')
            for (o, loc, sc), (v, w_) in zip(V, vel):
                if t is None: o.location, o.rotation_euler, o.scale = loc, (0, 0, 0), sc
                else: o.location = loc + v * (1 - math.exp(-4 * t)) / 4 * .62 + Vector((0, 0, -14 * t * t)); o.rotation_euler = tuple(w_ * t * 1.2); o.scale = tuple(s * (1 - clamp((t - .12) / .48)) for s in sc)
                if f == F0 or f >= 89: chave(o, f)
for act in bpy.data.actions:
    for fc in getattr(act, 'fcurves', []):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
for f in ([int(x) for x in a[1].split(',')] if len(a) > 1 else range(F0, F1 + 1)):
    S.frame_set(f); S.render.filepath = f'{C["saida"]}/{f:04d}.png'; bpy.ops.render.render(write_still=True)
print('PRONTO', C['saida'])
