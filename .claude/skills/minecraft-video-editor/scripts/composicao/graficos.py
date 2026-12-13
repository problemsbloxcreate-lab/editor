"""Inserts e efeitos do kit. Tudo em função do tempo, com medidas em px de um quadro de 1080 (escalam sozinhas).

POR CIMA (destino = placa float32 BGR ou `N.camada()` transparente, então também sai como overlay para o Premiere):
    linhas, brilho, clarao, adesivo, em_roda, estouram, vapor, interrogacoes, painel_lado, e N.sequencia para objeto 3D
NA PLACA (deformam ou recolorem o gameplay, então só existem em trecho composto):
    glitch, onda, radial, cor_seletiva, cabeca_inchada, lembranca, moldura + memoria, gradacao, coracoes_hud

Cada função diz para que serve. Efeito sem motivo na fala ou na cena não entra.
"""
import functools, math
import cv2
import numpy as np
import nucleo as N


def _px(v): return v * N.U()


# ================================================================== POR CIMA
@functools.lru_cache(60)
def _linhas(v, cx, cy, W, H, qtd, S):
    r = np.random.default_rng(100 + v); a = np.zeros((H, W), np.uint8); sh = a.copy()
    for i in range(qtd):
        th = 2 * math.pi * (i + r.uniform(-.42, .42)) / qtd; L = r.uniform(.05, .24) if r.random() < .72 else r.uniform(.22, .40); wd = r.uniform(5, 24) * S
        dx, dy = math.cos(th), math.sin(th); e = min(((W - cx) if dx > 0 else cx) / max(abs(dx), 1e-6), ((H - cy) if dy > 0 else cy) / max(abs(dy), 1e-6))
        p0 = (cx + dx * e * (1 - L), cy + dy * e * (1 - L)); p1 = (cx + dx * (e + 60), cy + dy * (e + 60)); nx, ny = -dy * wd / 2, dx * wd / 2
        P = np.array([p0, (p1[0] + nx, p1[1] + ny), (p1[0] - nx, p1[1] - ny)]); cv2.fillPoly(a, [(P * 16).astype(np.int32)], int(r.uniform(190, 255)), cv2.LINE_AA, 4)
        cv2.fillPoly(sh, [((P + np.array([4, 5]) * S) * 16).astype(np.int32)], 90, cv2.LINE_AA, 4)
    return a.astype(np.float32) / 255, sh.astype(np.float32) / 255


def linhas(dst, t, a, b, foco=None, cor=(.98, .995, 1.), qtd=74, troca=20):
    """Linhas de velocidade de mangá apontando para `foco`. SUSTO ou reação forte, do corte até o fim da fala de choque.
    troca = desenhos novos por segundo (20 = um a cada 3 quadros em 60 fps)."""
    if not a <= t < b: return
    f = foco or (N.W / 2, N.H * .42); l, sh = _linhas(int(t * troca) % 9, float(f[0]), float(f[1]), N.W, N.H, qtd, N.U()); op = N.clamp((t - a) / .05) * N.clamp((b - t) / .12)
    N.tinta(dst, sh * op * .8, (0, 0, 0)); N.tinta(dst, l * op, cor)


@functools.lru_cache(4)
def _estrela(R=90):
    y, x = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32) / R
    g = np.clip(1 - np.abs(x), 0, 1) ** 2.2 * np.exp(-(y * 11) ** 2 * (1 + 6 * np.abs(x))) + np.clip(1 - np.abs(y), 0, 1) ** 2.2 * np.exp(-(x * 11) ** 2 * (1 + 6 * np.abs(y))) + .9 * np.exp(-(x * x + y * y) * 46)
    g = np.clip(g, 0, 1); return np.dstack([g, g, g, g]).astype(np.float32)


def brilho(dst, x, y, t, t0, d=.42, R=70, cor=None):
    """Cintilação de 4 pontas. Item valioso, gelo, metal: 2 a 5 por objeto, escalonadas, nunca todas juntas."""
    if t0 <= t < t0 + d:
        k = (t - t0) / d; N.place(dst, _estrela() if cor is None else _estrela() * np.array([*cor, 1], np.float32), x, y, math.sin(math.pi * k) ** .8 * _px(R) / 90, 40 * k)


def clarao(dst, t, t0, forca=.8, queda=14, cor=(1, 1, 1)):
    """Tela branca que morre sozinha, no quadro do corte. forca .45 troca de lugar, .8 susto, 1.0 entrar em lembrança (queda 6.5)."""
    if t0 - .001 <= t < t0 + .7: N.tinta(dst, np.full((N.H, N.W), forca * math.exp(-(t - t0) * queda), np.float32), cor)


_SOMBRA = {}


def _sombra(im, sigma):
    ch = (id(im), round(sigma, 2))
    if ch not in _SOMBRA:
        q = np.zeros_like(im); q[..., 3] = cv2.GaussianBlur(im[..., 3], (0, 0), sigma); _SOMBRA[ch] = (q, im)              # guarda im para o id não ser reaproveitado
    return _SOMBRA[ch][0]


def adesivo(dst, im, t, a, b, x, y, entra='lado', vivo='calmo', z=1.):
    """Figura de reação ou item (sprite premultiplicado) com entrada, respiração e saída. x, y = centro em repouso.

    entra: 'lado' (vem da direita com mola), 'salto' (cresce do canto), 'baixo' (sobe), 'troca' (só um tranco: troca de figura
    no mesmo lugar sem piscar). vivo: 'calmo', 'treme' (medo, frio, choro), 'choque' (treme forte), 'ri' (pula).
    Confira as regras do canal antes: há canal em que figura PNG é proibida.
    """
    if not a <= t < b: return
    S = N.U(); k = N.spring(t, a, .26, 1.9); u, v = t - a, b - t; o = N.eo(v, 0, .11, 2); dx = dy = rot = 0.; zz = z; bl = (0, 0)
    if entra == 'lado': dx, dy, rot = (1 - k) * 560 * S, (1 - k) * 220 * S, (1 - k) * 14
    elif entra == 'baixo': dx, dy, rot = (1 - k) * 120 * S, (1 - k) * 520 * S, (1 - k) * 14
    elif entra == 'salto': dx, dy, rot, zz = (1 - k) * 72 * S, (1 - k) * 260 * S, (1 - k) * 14, z * (.35 + .65 * k)
    else: zz = z * (.90 + .10 * N.spring(t, a, .20, 2.6))
    if entra != 'troca' and u < .13: bl = (46 * S * (1 - min(1, k)), 22 * S * (1 - min(1, k)))
    dy += (1 - o) * 640 * S; rot += (1 - o) * 10; zy = 1 + .012 * math.sin(u * 6.2); zx = 1 - .008 * math.sin(u * 6.2); r2 = 1.3 * math.sin(u * 3.1)
    if vivo in ('treme', 'choque'): q = (5. if vivo == 'choque' else 2.2) * S; dx += q * math.sin(t * 88); dy += q * .6 * math.cos(t * 71)
    if vivo == 'ri': dy -= 7 * S * abs(math.sin(u * 13)); r2 *= 1.6
    N.place(dst, _sombra(im, 13 * S), x + dx + 16 * S, y + dy + 14 * S, zz, rot + r2, .38, zx=zz * zx, zy=zz * zy)
    N.place(dst, im, x + dx, y + dy, zz, rot + r2, 1, zx=zz * zx, zy=zz * zy, blur=bl)


def em_roda(n, cx=None, cy=None, rx=None, ry=None, falta=.5):
    """n posições em elipse, sentido horário a partir do alto (deixa o rosto livre no meio)"""
    cx = N.W / 2 if cx is None else cx; cy = N.H * .463 if cy is None else cy; rx = N.W * .383 if rx is None else rx; ry = N.H * .344 if ry is None else ry
    return [(cx + rx * math.sin(2 * math.pi * (i + falta) / n), cy - ry * math.cos(2 * math.pi * (i + falta) / n)) for i in range(n)]


def estouram(dst, pasta, t, pos, entra, estoura, passo_e=.072, passo_s=.118, z=1., quadros=(30, 90, 130), fps_seq=60):
    """Objetos 3D (blender_voxel modo `laco`) que surgem um a um e estouram um a um. CONTAGEM na fala: 'perdi todos os corações'.
    entra / estoura = instante do primeiro. Som sobe de tom na entrada e desce no estouro."""
    ent, laco, fim = quadros
    for i, (x, y) in enumerate(pos):
        a, b = entra + passo_e * i, estoura + passo_s * i
        if t < a: continue
        g, h = int(round((t - a) * fps_seq)), int(round((t - b) * fps_seq)); q = laco + h if h >= 0 else g if g < ent else ent + (g - ent + i * 6) % (laco - ent)
        if q >= fim: continue
        ck = N.clamp((t - (b - .16)) / .16) if h < 0 else 0
        N.sequencia(dst, pasta, q, x + ck * _px(5) * math.sin(t * 140 + i), y + _px(7) * math.sin(t * 3.4 + i * 1.1), z * (1 + .08 * ck)); brilho(dst, x, y, t, b - .02, .2, 150 * z, (.75, .8, 1))


@functools.lru_cache(1)
def _puffs():
    r = np.random.default_rng(3); out = []
    for _ in range(6):
        S = 160; y, x = np.mgrid[-1:1:S * 1j, -1:1:S * 1j]; n = np.zeros((S, S), np.float32)
        for g, a in ((4, 1), (8, .6), (16, .35)): n += a * cv2.resize(r.random((g, g)).astype(np.float32), (S, S), interpolation=cv2.INTER_CUBIC)
        d = np.sqrt(x * x + y * y); a = np.clip((1 - d * 1.05 - .32 * (n / 1.95 - .5) * 2) * 2.1, 0, 1); a = a * a * (3 - 2 * a); sh = np.clip(.82 + .22 * (-y) + .16 * (n / 1.95 - .5), 0, 1)
        out.append(np.dstack([a * sh, a * sh, a * sh, a]).astype(np.float32))
    return out


def vapor(dst, t, t0, dur, esq, dir_, forca=1.):
    """Jatos de vapor dos dois lados da cabeça (pontos já na TELA: use N.ponto). Par da cabeca_inchada: personagem FURIOSO."""
    r = np.random.default_rng(9); n = int(dur / .021); S = N.U() * forca
    for j in range(n):
        at = t0 + j * .021 + r.uniform(0, .01); sd = 1 if j % 2 else -1; sp = r.uniform(380, 640) * S; va = r.uniform(-.42, .02); vida = r.uniform(.34, .60); rr = r.uniform(-200, 200); u = t - at
        if 0 <= u < vida:
            k = u / vida; p = dir_ if sd > 0 else esq; d = sp * (1 - math.exp(-3.2 * u)) / 2.2
            N.place(dst, _puffs()[j % 6], p[0] + sd * d * math.cos(va), p[1] + d * math.sin(va) - 270 * S * u * u, (.16 + .95 * k ** .7) * .85 * S, rr * u, (1 - k) ** .8 * .80)


def interrogacoes(dst, t, fonte, cores=((70, 235, 205), (255, 255, 255)), texto='?', qtd=17):
    """'?' subindo devagar nas laterais. DÚVIDA ou lembrança que falta. Use a fonte e as cores (RGB) do canal."""
    r = np.random.default_rng(31); S = N.U(); sp = [_glifo(texto, fonte, int(230 * S), tuple(c)) for c in cores]; alt = N.H * 1.2
    for i in range(qtd):
        y0 = r.uniform(0, alt); z = r.uniform(.22, .85); v = r.uniform(60, 170) * S; ph = r.uniform(0, 6.28); c = int(r.integers(0, len(sp)))
        x = r.uniform(-.01, .078) * N.W if i % 2 else r.uniform(.922, 1.01) * N.W; xm = r.uniform(.1, .89) * N.W
        if i % 4 == 0: x = xm; z *= .45
        N.place(dst, sp[c], x, (y0 - v * t) % alt - .1 * N.H, z, 16 * math.sin(t * 2 + ph), .30 + .25 * math.sin(t * 3 + ph))


@functools.lru_cache(32)
def _glifo(s, fonte, tam, cor):
    from PIL import Image, ImageDraw, ImageFont
    ft = ImageFont.truetype(fonte, tam); b = ft.getbbox(s, anchor='mm'); im = Image.new('RGBA', (int(b[2] - b[0] + 12), int(b[3] - b[1] + 12)))
    ImageDraw.Draw(im).text((6 - b[0], 6 - b[1]), s, font=ft, fill=cor + (255,), anchor='mm'); return N.de_pil(im)


def painel_lado(dst, im, t, a, b, y, margem=20):
    """Painel que entra e sai pela direita: aviso de conquista (vanilla.aviso), recibo, carta."""
    if a <= t < b: N.over(dst, im, N.W - N.spring(t, a, .34, .9) * (1 - N.ei(t, b - .28, b, 2)) * (im.shape[1] + _px(margem)), y)


# ================================================================== NA PLACA
def glitch(f, n, a, b, seed=1):
    """Transição de interferência nos quadros [a, b) em torno do corte (~0,22 s, corte no meio). Só entre planos de TRAILER ou
    quando algo dá errado na história; em gameplay corrido vira ruído."""
    if not a <= n < b: return f
    W, H, S = N.W, N.H, N.U(); k = (n - a + .5) / (b - a); amp = math.sin(math.pi * k); r = np.random.default_rng(seed * 97 + n); o = f.copy(); y = 0
    while y < H:
        h = int((r.integers(3, 16) if r.random() < .5 else r.integers(18, 90)) * S) + 1; dx = int(r.normal(0, 150 * S * amp)) if r.random() < .75 else 0; o[y:y + h] = np.roll(f[y:y + h], dx, 1); y += h
    s = int(34 * S * amp) + 2; o[..., 2] = np.roll(o[..., 2], s, 1); o[..., 0] = np.roll(o[..., 0], -s, 1); o *= 1 - .45 * amp
    for _ in range(int(16 * amp) + 2):
        y = int(r.integers(0, H)); h = int(r.choice([2, 3, 5, 8, 22, 60], p=[.26, .24, .2, .14, .1, .06]) * S) + 1; x0 = int(r.integers(-500, int(.78 * W))); w = int(r.integers(300, 2200))
        cor = [(1, 1, 1), (1, .86, .45), (.35, .2, 1)][int(r.choice(3, p=[.62, .26, .12]))]; al = r.uniform(.5, 1) * min(1, amp * 1.4); d = o[y:y + h, max(0, x0):max(0, x0 + w)]; d *= 1 - al; d += np.array(cor, np.float32) * al
    yy = np.abs(np.arange(H) - N.lerp(-.24 * H, 1.24 * H, k)) / (.213 * H); faixa = (np.clip(1 - yy, 0, 1) ** 1.5 * .95 * amp ** .4)[:, None, None] * (r.random((H, 1, 1)) > .16)
    o = o * (1 - faixa) + faixa * np.array([1, .985, .96]); o[::3] *= .86; return np.clip(o, 0, 1).astype(np.float32)


def onda(f, t, a, b, cx, cy, frio=False):
    """Onda de choque que empurra a imagem. PODER soltando, explosão, chefe entrando. b - a ~ 0,55 s. frio=True: azul no lugar do fogo."""
    if not a <= t < b: return f
    S, XX, YY = N.U(), N.XX, N.YY; k = (t - a) / (b - a); R = .681 * math.hypot(N.W, N.H) * (1 - (1 - k) ** 2.1); th = (150 * (1 - k) ** .6 + 34) * S; d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2); an = np.arctan2(YY - cy, XX - cx)
    u = d + (7 * np.sin(an * 9 + t * 40) + 6 * np.sin(an * 23 - t * 63)) * S - R; pu = np.exp(-(u / (th * 1.1)) ** 2) * 70 * S * (1 - k * .4)
    f = cv2.remap(f.astype(np.float32), (XX - (XX - cx) / (d + 1) * pu).astype(np.float32), (YY - (YY - cy) / (d + 1) * pu).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    nuc = np.clip(1 - np.abs(u) / (th * .5), 0, 1); nuc = nuc * nuc * (3 - 2 * nuc); halo = np.exp(-np.abs(u) / (th * 1.25)); raios = (.5 + .5 * np.sin(an * 61 + np.sin(an * 17) * 3)) ** 6 * np.clip(1 - np.abs(u - th * .9) / (th * 2.1), 0, 1)
    quente = ([.03, .05, .95], [.05, .35, 1.], [.12, .58, 1.], [.75, .4, 0], [.6, .85, 1]); gelo = ([.95, .45, .05], [1., .75, .25], [1., .85, .35], [0, .15, .6], [1, .9, .7]); C = [np.array(c, np.float32) for c in (gelo if frio else quente)]
    f = f * (1 - .35 * (1 - k)); f = f + halo[..., None] * C[0] * 1.05 + raios[..., None] * C[1] * .7; f = f * (1 - nuc[..., None]) + nuc[..., None] * C[2] + (nuc ** 6)[..., None] * C[3]
    f += math.exp(-k * 9) * .9 * np.exp(-(d / (520 * S)) ** 2)[..., None] * C[4]; return np.clip(f, 0, 1.2).astype(np.float32)


def radial(f8, cx, cy, forca, K=9):
    """Borrão de zoom que some em ~0,3 s depois do corte (acordar, chegar correndo, impacto): forca .30 -> 0"""
    if forca < .01: return f8
    acc = np.zeros((N.H, N.W, 3), np.float32)
    for k in range(K): acc += cv2.warpAffine(f8, N.A(1 + forca * k / K, (cx, cy)), (N.W, N.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return (acc / K).astype(np.uint8)


def cor_seletiva(f8, masc, k=1.):
    """Fundo cinza, só o assunto em cor. Linguagem de TRAILER ou de lembrança. masc = uint8 (mascara_sam.py ou mascara_cor)"""
    a = cv2.GaussianBlur(cv2.resize(masc, (N.W, N.H), interpolation=cv2.INTER_LINEAR), (0, 0), 1.6 * N.U()).astype(np.float32)[..., None] / 255
    g = np.clip((cv2.cvtColor(f8, cv2.COLOR_BGR2GRAY).astype(np.float32) - 118) * 1.12 + 114, 0, 255)[..., None]; c = f8.astype(np.float32); mu = c.mean(2, keepdims=True); c = np.clip((c - mu) * 1.18 + mu * 1.06, 0, 255)
    return np.clip(c * a + (g * k + f8 * (1 - k)) * (1 - a), 0, 255).astype(np.uint8)


def mascara_cor(f8, h0, h1, smin, vmin=0):
    """máscara rápida por matiz (OpenCV: H 0..179) quando o assunto tem cor própria"""
    h = cv2.cvtColor(cv2.resize(f8, (N.W // 2, N.H // 2), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2HSV); m = ((h[..., 0] >= h0) & (h[..., 0] <= h1) & (h[..., 1] > smin) & (h[..., 2] > vmin)).astype(np.uint8) * 255
    e = np.ones((3, 3), np.uint8); return cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_OPEN, e), e)


def caixa_da(masc):
    """(cx, cy, larg, alt) na placa a partir de uma máscara menor. Faça a média de ±4 quadros para a deformação não tremer"""
    ys, xs = np.where(masc > 127)
    if len(ys) < 50: return None
    e = N.W / masc.shape[1]; return xs.mean() * e, (ys.min() + ys.max()) / 2 * e, (xs.max() - xs.min()) * e, (ys.max() - ys.min()) * e


def cabeca_inchada(f8, t, masc, caixa, k):
    """A cabeça do personagem fica vermelha, incha e pulsa. RAIVA. masc = máscara da cabeça; caixa = caixa_da() suavizada;
    k = 0..1 (N.ss em ~0,9 s). Junte com vapor() quando k passar de ~0,5."""
    if k <= 0: return f8
    a = cv2.GaussianBlur(cv2.resize(masc, (N.W, N.H)), (0, 0), 2.2 * N.U()).astype(np.float32) / 255; c = N.f32(f8); lu = c @ np.array([.2, .45, .35], np.float32)
    verm = np.dstack([lu * .10, lu * .10 + lu ** 2 * .25, np.clip(lu * 2.1 + .06, 0, 1)]); w = (a * k * .88)[..., None]; c = c * (1 - w) + verm * w
    gl = cv2.GaussianBlur(a, (0, 0), 34 * N.U()) * (k * .34 * (1 + .25 * math.sin(t * 34))); c = c + (gl * (1 - a * .6))[..., None] * np.array([.02, .05, 1.], np.float32)
    pw = .13 * k + .025 * k * math.sin(t * 26); dx, dy = N.XX - caixa[0], N.YY - caixa[1]; d = np.sqrt((dx / (caixa[2] * .80)) ** 2 + (dy / (caixa[3] * .80)) ** 2); g = np.clip(1 - d, 0, 1); z = 1 - pw * g * g * (3 - 2 * g) * 1.55
    return N.u8(cv2.remap(c.astype(np.float32), (caixa[0] + dx * z).astype(np.float32), (caixa[1] + dy * z).astype(np.float32), cv2.INTER_LINEAR))


def lembranca(f8, tom=(1.16, 1.0, .86)):
    """LEMBRANÇA (flashback): frio, contrastado e com névoa de luz. Entre com clarao(forca=1, queda=6.5) e abafe a música.
    tom em BGR; (.80, 1.0, 1.14) dá lembrança quente."""
    c = N.f32(f8); c = np.clip(c.mean(2, keepdims=True) * np.array(tom, np.float32) * .62 + c * .30, 0, 1); c = np.clip((c - .42) * 1.45 + .42, 0, 1).astype(np.float32)
    b = cv2.resize(cv2.GaussianBlur(cv2.resize(c, (N.W // 4, N.H // 4)), (0, 0), 9 * N.U()), (N.W, N.H)); return N.u8(1 - (1 - c) * (1 - np.clip(b, 0, 1) * .30))


def moldura(f8, larg=9, cor=(245, 245, 245)):
    """foto: cor um pouco lavada e contorno claro. Use antes do warp com zoom < 1 e depois memoria()"""
    c = N.f32(f8); l = c.mean(2, keepdims=True); q = N.u8((l + (c - l) * .62) * np.array([1.03, 1.0, .95], np.float32)); cv2.rectangle(q, (0, 0), (N.W - 1, N.H - 1), cor, int(_px(larg))); return q


def memoria(g, M, cor_fundo=(.20, .085, .05), atras=None):
    """O quadro encolhe e boia sobre um fundo, como foto na cabeça do personagem: 'não lembro disso'.
    g, M = N.warp(moldura(f8), cam, t, t0, borda=cv2.BORDER_CONSTANT) com zoom < 1; atras(f) desenha no fundo (interrogacoes)."""
    a = cv2.warpAffine(np.full((N.H, N.W), 255, np.uint8), M, (N.W, N.H)).astype(np.float32) / 255
    b = (np.array(cor_fundo, np.float32) * (1 - .75 * np.clip(np.hypot((N.XX - N.W / 2) / (.573 * N.W), (N.YY - N.H / 2) / (.593 * N.H)), 0, 1))[..., None]).astype(np.float32)
    if atras: atras(b)
    sh = cv2.GaussianBlur(np.roll(a, (int(_px(16)), int(_px(10))), (0, 1)), (0, 0), 22 * N.U()) * .75; b *= (1 - sh)[..., None]; return (b * (1 - a[..., None]) + N.f32(g) * a[..., None]).astype(np.float32)


def gradacao(f, vinheta=.16, sat=1.07):
    """acabamento leve do gameplay: +7% de cor, curva em S suave e vinheta quase invisível (.16 jogo, .55 trailer, .80 lembrança)"""
    m = f.mean(2, keepdims=True); f = np.clip(m + (f - m) * sat, 0, 1); return ((f * .80 + .20 * (f * f * (3 - 2 * f))) * (1 - N.VIG * vinheta)[..., None]).astype(np.float32)


def coracoes_hud(f8, t, x0, y0, passo, sprite, somem, ondas=(), tam=27):
    """Troca a fila de corações da HUD gravada por outro sprite (congelado, envenenado), com onda de brilho e tremor antes de sumir.
    Desenhe ANTES da câmera, para o zoom levar junto. x0, y0 = canto do 1º coração e passo = distância entre eles, medidos no bruto
    (GUI 3 em 1080p: 24 px, sprite de 27). somem = instante em que cada um quebra. sprite = BGRA uint8 já em tam x tam."""
    for i, v in enumerate(somem):
        if t >= v + .01: continue
        x, y, gl = int(x0 + passo * i), int(y0), 0.
        for w0 in ondas:
            k = (t - w0 - i * .045) / .16
            if 0 < k < 1: y -= int(round(2.2 * math.sin(math.pi * k))) * 3; gl = max(gl, math.sin(math.pi * k))
        if t > somem[0] - .54: x += int(round(1.2 * math.sin(t * 90 + i * 2)))
        gl = max(gl, N.clamp((t - (v - .12)) / .12) * .9); d = f8[y:y + tam, x:x + tam]; c = sprite[..., :3].astype(np.float32); np.copyto(d, (c * (1 - .75 * gl) + 255 * .75 * gl).astype(np.uint8), where=sprite[..., 3:] > 20)
    return f8
