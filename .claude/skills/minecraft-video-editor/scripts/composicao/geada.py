"""Geada procedural na borda da tela: cresce, recua e estoura em cacos. Funciona em qualquer formato.

    from geada import Geada
    g = Geada()                                  # monta os mapas uma vez (uns 20 s) e guarda em cache
    f8 = g.aplica(f8, L, t)                      # sobre o gameplay: refrata e embaça o que está atrás (melhor)
    g.camada(c, L, t)                            # em camada transparente: sem refração, para overlay no Premiere
    g.cacos(f, t, t0)                            # cacos de gelo que se soltam e caem a partir de t0

L = quantidade de gelo: 0 nada, 1 moldura cheia, 1.4 fecha bastante a tela. Anime L com as curvas do núcleo.
"""
import math, os, sys
import cv2
import numpy as np
import nucleo as N

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))


def _pasta():
    try:
        import paths as P
        return P.cache_dir('geada')
    except Exception:
        d = os.path.join(os.path.expanduser('~'), '.cache', 'composicao-geada'); os.makedirs(d, exist_ok=True); return d


def _monta(arq, W, H, S):
    r = np.random.default_rng(11); T = np.full((H, W), 9999., np.float32); Cv = np.zeros((H, W), np.float32); Ht = np.zeros((H, W), np.float32); segs = []

    def ramo(x, y, a, L, w, u, lv):                                                 # dendrito: ramos a ~60 graus, como gelo de verdade
        st = (9 if lv == 0 else 7) * S; n = max(2, int(L / st))
        for i in range(n):
            k = i / n; a += r.normal(0, .028 if lv == 0 else .04); x1 = x + math.cos(a) * st; y1 = y + math.sin(a) * st
            segs.append((u, u + st, x, y, x1, y1, max(.7, w * (1 - k) ** .8), lv)); u += st; x, y = x1, y1
            if lv < 3 and i >= 1 and i % (2 if lv < 2 else 3) == 0:
                l2 = (L * (1 - k)) * (.50 if lv == 0 else .46) * r.uniform(.65, 1.15) * (min(1, i / 4))
                if l2 > 11 * S:
                    for sg in (1, -1): ramo(x, y, a + sg * (1.02 + r.normal(0, .05)), l2, w * .62, u, lv + 1)

    per = 2 * (W + H); qt = int(round(62 * per / (6000 * S)))
    for i in range(qt):
        p = (i + r.uniform(-.38, .38)) * per / qt % per; m = 12 * S
        if p < W: x, y, a = p, -m, math.pi / 2
        elif p < W + H: x, y, a = W + m, p - W, math.pi
        elif p < 2 * W + H: x, y, a = 2 * W + H - p, H + m, -math.pi / 2
        else: x, y, a = -m, per - p, 0
        ca = math.atan2(H / 2 - y, W / 2 - x); d = math.atan2(math.sin(ca - a), math.cos(ca - a)); a += d * r.uniform(.15, .75) + r.normal(0, .16)
        canto = (abs(x - W / 2) / (W / 2)) * (abs(y - H / 2) / (H / 2)); L = (r.uniform(95, 200) + canto ** 2 * 190) * S
        ramo(x, y, a, L * (1.35 if r.random() < .16 else 1), 6.2 * S, 0, 0)

    pt = lambda s: ((int(s[2] * 16), int(s[3] * 16)), (int(s[4] * 16), int(s[5] * 16)))
    segs.sort(key=lambda s: -s[0])
    for s in segs: cv2.line(T, *pt(s), float(s[0] / S), max(1, int(round(s[6]))) + 2, cv2.LINE_8, 4)
    for s in reversed(segs): cv2.line(Cv, *pt(s), float([1, .86, .72, .6][s[7]]), max(1, int(round(s[6]))), cv2.LINE_AA, 4)
    for lv in (3, 2, 1, 0):
        l = np.zeros((H, W), np.float32)
        for s in segs:
            if s[7] == lv: cv2.line(l, *pt(s), float([1, .75, .55, .4][lv]), max(1, int(round(s[6] * (1.6 if lv == 0 else 1.2)))), cv2.LINE_AA, 4)
        Ht = np.maximum(Ht, cv2.GaussianBlur(l, (0, 0), [2.2, 1.5, 1.1, .8][lv] * S))

    def fbm(s0, oc, seed):
        q = np.random.default_rng(seed); o = np.zeros((H, W), np.float32); a = 1; tot = 0
        for k in range(oc):
            s = s0 * S / 2 ** k; gw, gh = int(W / s) + 3, int(H / s) + 3
            o += a * cv2.resize(q.random((gh, gw)).astype(np.float32), (max(W, int(gw * s)), max(H, int(gh * s))), interpolation=cv2.INTER_CUBIC)[:H, :W]; tot += a; a *= .55
        return o / tot

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    de = np.minimum(np.minimum(xx, W - xx), np.minimum(yy * 1.12, (H - yy) * 1.12)) / S; cx = np.abs(xx - W / 2) / (W / 2); cy = np.abs(yy - H / 2) / (H / 2); cor = cx ** 2.2 * cy ** 2.2
    n1 = fbm(260, 5, 1); n2 = fbm(60, 5, 2); n3 = fbm(14, 3, 3); crosta = de - (n1 - .5) * 260 - (n2 - .5) * 110 - cor * 240       # distância em que a crosta chega
    sub = cv2.Subdiv2D((0, 0, W, H)); nv = int(5200 * W * H / (1920 * 1080 * S * S))
    for a, b in np.c_[r.uniform(0, W - 1, nv), r.uniform(0, H - 1, nv)]: sub.insert((float(a), float(b)))
    nx = np.zeros((H, W), np.float32); ny = nx.copy(); ed = nx.copy()
    for f in sub.getVoronoiFacetList([])[0]:
        f = f.astype(np.int32); cv2.fillConvexPoly(nx, f, float(r.normal(0, .20))); cv2.fillConvexPoly(ny, f, float(r.normal(0, .20))); cv2.polylines(ed, [f], True, 1., 1, cv2.LINE_AA)
    sob = lambda m, a, b: cv2.Sobel(m, cv2.CV_32F, a, b, ksize=3) / 8; h2 = n2 * 26 + n3 * 7
    np.savez(arq, T=T, Cv=Cv, crosta=crosta.astype(np.float32), nx=cv2.GaussianBlur(nx, (0, 0), .8) + sob(h2, 1, 0) * .8, ny=cv2.GaussianBlur(ny, (0, 0), .8) + sob(h2, 0, 1) * .8,
             hx=sob(Ht * 9, 1, 0), hy=sob(Ht * 9, 0, 1), ed=ed, n2=n2, n3=n3, cor=cor)


class Geada:
    def __init__(s):
        s.S = N.U(); arq = os.path.join(_pasta(), f'geada_{N.W}x{N.H}.npz')
        if not os.path.exists(arq): _monta(arq, N.W, N.H, s.S)
        z = np.load(arq); s.__dict__.update({k: z[k] for k in z.files})
        r = np.random.default_rng(5); s.sp = [(r.integers(0, N.W), r.integers(0, N.H), r.uniform(0, 6.28), r.uniform(3, 8), r.uniform(6, 20) * s.S) for _ in range(1400)]; s._cacos = None

    def mascaras(s, L):
        """(crosta, dendrito) 0..1"""
        c = np.clip((-170 + L * 262 - s.crosta) / 120, 0, 1); return c * c * (3 - 2 * c), np.clip((L * 1.15 * 430 - s.T) / 26, 0, 1) * s.Cv

    def _luz(s, c, d, t):
        """cor do gelo, opacidade do corpo e brilho especular; a luz passeia devagar"""
        a = -2.2 + .5 * math.sin(t * 1.1); lx, ly = math.cos(a), math.sin(a); nl = s.nx * c * .8 + s.hx * d * 1.05; ml = s.ny * c * .8 + s.hy * d * 1.05; nz = 1 / np.sqrt(1 + nl * nl + ml * ml)
        dif = np.clip((-(nl * lx + ml * ly) * .55 + .80) * nz + .14, 0, 1.3); spec = np.clip(-(nl * lx + ml * ly) * .8 * nz + .58 * nz, 0, 1) ** 22
        corpo = np.clip(c ** 1.25 * (.42 + .62 * s.n2 + .45 * (s.n3 - .5)) + d * (.80 + .2 * s.n2), 0, 1); beira = np.clip(1 - np.abs(c - .42) / .34, 0, 1) * (c > 0); corpo = np.clip(corpo + beira * .22 * (.4 + s.n3), 0, 1)
        return np.stack([dif + .08, .965 * dif + .04, .88 * dif - .02], -1), corpo, spec * (c * .45 + d * .6)

    def _brilhos(s, f, c, d, t):
        for x, y, p, sp, sz in s.sp:
            b = max(0, math.sin(t * sp + p)) ** 18
            if b > .12 and (c[y, x] > .35 or d[y, x] > .4): N.place(f, _cruz(), x, y, sz * b / 20, op=b)

    def aplica(s, img8, L, t, vinheta=1.):
        if L <= .003: return img8
        W, H, S = N.W, N.H, s.S; f = N.f32(img8); c, d = s.mascaras(L); halo = cv2.GaussianBlur(np.maximum(c, d * .8), (0, 0), 26 * S)
        dx = ((s.nx * 15 * c + s.hx * 16 * d) * S).astype(np.float32); dy = ((s.ny * 15 * c + s.hy * 16 * d) * S).astype(np.float32)
        bl = cv2.resize(cv2.GaussianBlur(cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 4.5 * S), (W, H), interpolation=cv2.INTER_CUBIC)
        rm = lambda m, k: cv2.remap(m, N.XX + dx * k, N.YY + dy * k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        nit = rm(f, 2); hz = np.clip(halo * 1.25, 0, 1)[..., None]; f = f * (1 - hz * .75) + bl * hz * .75         # bafo perto do gelo
        k = np.clip(c * 1.15, 0, 1)[..., None]; f = f * (1 - k) + (nit * .25 + rm(bl, 3) * .75) * k                 # refração
        cor, corpo, esp = s._luz(c, d, t); f = f * (1 - c[..., None] * .40) + np.array([.96, .80, .55], np.float32) * c[..., None] * .40
        f = f * (1 - corpo[..., None]) + cor * corpo[..., None] + esp[..., None] * np.array([1, .98, .92], np.float32) + (s.ed * c * .07)[..., None]
        v = np.clip(halo * .55 + s.cor * .5 * min(1, L * 1.4), 0, 1)[..., None] * vinheta; f = (f * (1 - v * np.array([.04, .14, .26], np.float32))).astype(np.float32)
        s._brilhos(f, c, d, t); return N.u8(f)

    def camada(s, dst, L, t, op=1.):
        if L <= .003: return
        c, d = s.mascaras(L); cor, corpo, esp = s._luz(c, d, t); halo = cv2.GaussianBlur(np.maximum(c, d * .8), (0, 0), 26 * s.S)
        N.tinta(dst, np.clip(halo * .30 * op, 0, 1), (1., .92, .80)); a = np.clip(np.maximum(corpo, c * .62), 0, 1) * op
        dst *= 1 - a[..., None]; dst[..., :3] += np.clip(cor, 0, 1) * a[..., None]
        if dst.shape[2] == 4: dst[..., 3:] += a[..., None]
        N.luz(dst, (esp[..., None] * np.array([1, .98, .92], np.float32) * op).astype(np.float32)); s._brilhos(dst, c, d, t)

    def cacos(s, dst, t, t0, dur=.64, qtd=95):
        """t0 = quando o primeiro caco solta; os outros saem ao longo de `dur`. Suma com L junto (L 1 -> 0 no mesmo tempo)"""
        W, H, S = N.W, N.H, s.S
        if s._cacos is None:
            r = np.random.default_rng(21); b = np.zeros((H, W, 3), np.uint8); b[:] = (214, 176, 128); tex = N.f32(s.aplica(b, 1.7, .3, 0)); s._cacos = []
            for _ in range(qtd):
                p = r.uniform(0, 2 * (W + H)); d = r.uniform(8, 95) * S
                if p < W: x, y, nx, ny = p, d, 0, 1
                elif p < W + H: x, y, nx, ny = W - d, p - W, -1, 0
                elif p < 2 * W + H: x, y, nx, ny = 2 * W + H - p, H - d, 0, -1
                else: x, y, nx, ny = d, 2 * (W + H) - p, 1, 0
                R = r.uniform(13, 44) * S; m = int(r.integers(4, 7)); an = np.sort(r.uniform(0, 6.28, m)); P = np.c_[np.cos(an), np.sin(an)] * R * r.uniform(.6, 1.15, (m, 1)); Q = int(R * 1.3) + 3
                cx, cy = int(N.clamp(x, Q, W - Q - 1)), int(N.clamp(y, Q, H - Q - 1)); c = tex[cy - Q:cy + Q + 1, cx - Q:cx + Q + 1]; a = np.zeros(c.shape[:2], np.uint8); e = a.copy(); pol = [((P + Q) * 16).astype(np.int32)]
                cv2.fillPoly(a, pol, 255, cv2.LINE_AA, 4); cv2.polylines(e, pol, True, 255, 2, cv2.LINE_AA, 4); a = a.astype(np.float32) / 255; e = (e.astype(np.float32) / 255 * .8 * a)[..., None]
                q = np.dstack([np.clip(c * 1.06 * (1 - e) + e, 0, 1) * a[..., None] * .93, a * .93]).astype(np.float32)
                s._cacos.append((q, x, y, r.random(), (-nx * r.uniform(60, 420) + r.normal(0, 160)) * S, (-ny * r.uniform(40, 300) - r.uniform(-60, 240)) * S, r.uniform(-420, 420)))
        for q, x, y, at, vx, vy, w in s._cacos:
            u = t - t0 - at * dur
            if 0 <= u < .75: N.place(dst, q, x + vx * u, y + vy * u + 1500 * S * u * u, 1 - .25 * u, w * u, 1, blur=(0, min(26, int(30 * u))))


_CR = None


def _cruz():
    global _CR
    if _CR is None:
        a = np.abs(np.arange(-20, 21)) / 20; g = np.clip(1 - a[None], 0, 1) ** 2 * np.clip(1 - a[:, None] * 6, 0, 1) + np.clip(1 - a[:, None], 0, 1) ** 2 * np.clip(1 - a[None] * 6, 0, 1)
        g = np.clip(g, 0, 1); _CR = np.dstack([g, g, g * .95, g]).astype(np.float32)
    return _CR
