"""Núcleo do kit de composição: curvas, câmera com obturador, camadas, leitura e render em pedaços.

    import nucleo as N
    N.tela(1920, 1080, 60)            # ou (1080, 1920, 30) para Short. Chame ANTES de usar os outros módulos.

Convenções (valem no kit inteiro):
- tempo `t` em segundos da timeline final; quadro `n` inteiro; t = n / N.FPS
- imagem base ("placa") em uint8 BGR, do tamanho da tela; imagem em trabalho `f` em float32 BGR 0..1
- sprite = float32 BGRA PREMULTIPLICADO 0..1 (img() já entrega assim)
- destino de 3 canais = por cima do gameplay; destino de 4 canais (`camada()`) = overlay transparente para o Premiere
"""
import functools, math, os, subprocess, time
import cv2
import numpy as np

cv2.setNumThreads(4)
W, H, FPS = 1920, 1080, 60
YY = XX = VIG = None


def tela(w=1920, h=1080, fps=60):
    """Define tamanho e fps do projeto inteiro e refaz os mapas que dependem disso."""
    global W, H, FPS, YY, XX, VIG
    W, H, FPS = w, h, fps
    YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
    VIG = (np.clip((np.hypot((XX - W / 2) / (W * .573), (YY - H / 2) / (H * .648)) - .62) / .75, 0, 1) ** 1.6).astype(np.float32)


def U():
    """Unidade de escala: 1.0 = quadro com lado menor de 1080 px. Multiplique medidas em px por ela."""
    return min(W, H) / 1080


# ------------------------------------------------------------------ curvas
fr = lambda t: int(round(t * FPS))
clamp = lambda x, a=0., b=1.: max(a, min(b, x))
lerp = lambda a, b, k: a + (b - a) * k


def ss(t, a, b):
    """suave dos dois lados: deriva lenta de câmera"""
    k = clamp((t - a) / (b - a)); return k * k * (3 - 2 * k)


def eo(t, a, b, p=3):
    """ease-out: chega rápido e assenta. É a curva do punch-in"""
    return 1 - (1 - clamp((t - a) / (b - a))) ** p


def ei(t, a, b, p=3):
    """ease-in: acelera até o corte (saída de plano, queda)"""
    return clamp((t - a) / (b - a)) ** p


def eio(t, a, b, p=4):
    """mergulho: parte parado, voa, chega parado (zoom até o HUD)"""
    k = clamp((t - a) / (b - a)); return .5 * (2 * k) ** p if k < .5 else 1 - .5 * (2 - 2 * k) ** p


def spring(t, a, d=.30, s=1.7):
    """passa do ponto e volta: entrada de elemento gráfico"""
    k = clamp((t - a) / d) - 1; return 1 + (s + 1) * k ** 3 + s * k * k if t > a else 0.


def wob(t, seed, ax=14, ay=9, ar=.5, f=2.3):
    """câmera na mão: (dx, dy, graus). Nunca repete igual entre planos se a seed mudar"""
    n = lambda p, q: math.sin(t * f * p + seed * q) * .6 + math.sin(t * f * p * 1.83 + seed * q * 1.7 + 1.3) * .4
    return ax * n(1.9, 1.3), ay * n(2.3, 2.1), ar * n(1.6, 3.7)


def shake(t, t0, amp, dur=.35):
    """tremor de impacto que morre sozinho: (dx, dy, graus)"""
    if t < t0 or t > t0 + dur: return 0., 0., 0.
    k = (1 - (t - t0) / dur) ** 2
    return amp * k * math.sin((t - t0) * 131 + 1), amp * k * math.cos((t - t0) * 113), amp * .03 * k * math.sin((t - t0) * 97)


# ------------------------------------------------------------------ câmera (matriz afim placa -> tela)
def A(z, c=None, d=None, r=0., dx=0., dy=0.):
    """zoom z em torno do ponto c da placa, colocando esse ponto em d na tela (padrão: fica onde está)"""
    c = c or (W / 2, H / 2); d = d or c; a = math.radians(r); ca, sa = math.cos(a) * z, math.sin(a) * z
    return np.array([[ca, -sa, d[0] + dx - ca * c[0] + sa * c[1]], [sa, ca, d[1] + dy - sa * c[0] - ca * c[1]]], np.float64)


def mixM(M0, M1, k): return M0 * (1 - k) + M1 * k


def warp(img8, cam, t, t0=-1e9, borda=cv2.BORDER_REFLECT_101, obturador=1.):
    """Aplica a câmera `cam(t) -> matriz` com borrão de movimento acumulado (obturador 1.0 = 360 graus).

    t0 = início do plano: o borrão não pode enxergar a câmera do plano anterior. Devolve (imagem, matriz).
    """
    M = cam(t); m = .5 * obturador / FPS; lo, hi = max(t - m, t0), t + m; Ma, Mb = cam(lo), cam(hi)
    cant = np.array([[0, 0, 1], [W, 0, 1], [0, H, 1], [W, H, 1], [W / 2, H / 2, 1]], np.float64).T
    P = np.vstack([cv2.invertAffineTransform(M) @ cant, np.ones(5)]); d = np.abs(Ma @ P - Mb @ P).max()
    it = cv2.INTER_CUBIC if np.hypot(M[0, 0], M[1, 0]) > 1.3 else cv2.INTER_LINEAR
    if d < .5 and np.abs(M - np.array([[1, 0, 0], [0, 1, 0]])).max() < .02: return img8, M
    if d < 3: return cv2.warpAffine(img8, M, (W, H), flags=it, borderMode=borda), M
    K = int(min(44, 4 + d / 7)); acc = np.zeros((H, W, 3), np.float32)
    for k in range(K): acc += cv2.warpAffine(img8, cam(lerp(lo, hi, (k + .5) / K)), (W, H), flags=cv2.INTER_LINEAR, borderMode=borda)
    return (acc / K + .5).astype(np.uint8), M


def ponto(M, x, y):
    """onde um ponto da placa caiu na tela depois da câmera"""
    p = M @ np.array([x, y, 1.]); return float(p[0]), float(p[1])


# ------------------------------------------------------------------ camadas e sprites
def camada(): return np.zeros((H, W, 4), np.float32)
def f32(img8): return img8.astype(np.float32) / 255
def u8(f): return (np.clip(f, 0, 1) * 255 + .5).astype(np.uint8)


def over(dst, src, x, y, op=1.):
    """cola o sprite com o canto em (x, y), sem reamostrar"""
    x, y = int(round(x)), int(round(y)); h, w = src.shape[:2]; x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or op <= 0: return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]; d = dst[y0:y1, x0:x1]; d *= 1 - s[..., 3:] * op; d += s[..., :dst.shape[2]] * op


def tinta(dst, masc, cor):
    """pinta `cor` (BGR 0..1) por cima, com a máscara 0..1 do tamanho da tela. Serve para placa e para camada"""
    m = masc[..., None].astype(np.float32); dst *= 1 - m; dst[..., :3] += m * np.asarray(cor, np.float32)
    if dst.shape[2] == 4: dst[..., 3:] += m


def luz(dst, rgb):
    """soma luz (BGR 0..1). Na camada transparente a luz vira cor com alfa = canal mais forte"""
    if dst.shape[2] == 3: dst += rgb; return
    a = np.clip(rgb.max(2, keepdims=True), 0, 1); dst *= 1 - a; dst[..., :3] += np.clip(rgb, 0, 1); dst[..., 3:] += a


@functools.lru_cache(64)
def img(p):
    """PNG -> sprite premultiplicado (em cache)"""
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if im is None: raise FileNotFoundError(p)
    if im.ndim == 2: im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGRA)
    if im.shape[2] == 3: im = cv2.cvtColor(im, cv2.COLOR_BGR2BGRA)
    im = im.astype(np.float32) / 255; im[..., :3] *= im[..., 3:]; return im


def de_pil(im):
    q = np.array(im.convert('RGBA')).astype(np.float32) / 255; q = np.ascontiguousarray(q[..., [2, 1, 0, 3]]); q[..., :3] *= q[..., 3:]; return q


def place(dst, im, cx, cy, z=1., r=0., op=1., zx=None, zy=None, blur=(0, 0)):
    """cola o sprite com o CENTRO em (cx, cy), com escala, rotação, opacidade e borrão direcional (px)"""
    h, w = im.shape[:2]; zx = z if zx is None else zx; zy = z if zy is None else zy
    if abs(zx) < .004 or abs(zy) < .004 or op <= 0: return
    a = math.radians(r); R = int(math.hypot(w * abs(zx), h * abs(zy)) / 2 + abs(blur[0]) + abs(blur[1]) + 4) if abs(r) > .01 else 0
    hw, hh = (R, R) if R else (int(w * abs(zx) / 2 + abs(blur[0]) + 3), int(h * abs(zy) / 2 + abs(blur[1]) + 3))
    ix, iy = math.floor(cx), math.floor(cy); M = np.array([[math.cos(a) * zx, -math.sin(a) * zy, 0], [math.sin(a) * zx, math.cos(a) * zy, 0]])
    c = M[:, :2] @ np.array([w / 2 - .5, h / 2 - .5]); M[0, 2] = hw - c[0] + (cx - ix); M[1, 2] = hh - c[1] + (cy - iy)
    if abs(zx) < .6: im = cv2.GaussianBlur(im, (0, 0), .35 / max(abs(zx), .06))
    q = cv2.warpAffine(im, M, (2 * hw, 2 * hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    ln = math.hypot(*blur)
    if ln > 2:
        L = int(ln) | 1; k = np.zeros((L, L), np.float32); u = np.array(blur) / ln; m = L // 2
        cv2.line(k, (int(round(m - u[0] * m)), int(round(m - u[1] * m))), (int(round(m + u[0] * m)), int(round(m + u[1] * m))), 1, 1); q = cv2.filter2D(q, -1, k / k.sum())
    over(dst, q, ix - hw, iy - hh, op)


def bbox(im, pad=2):
    """caixa do que é visível no sprite (x0, y0, x1, y1) ou None"""
    a = im[..., 3] > .004; ys = np.where(a.any(1))[0]; xs = np.where(a.any(0))[0]
    return (max(0, xs[0] - pad), max(0, ys[0] - pad), xs[-1] + pad + 1, ys[-1] + pad + 1) if len(ys) else None


def sequencia(dst, pasta, f, x=None, y=None, z=1., op=1.):
    """quadro f de uma sequência PNG (Blender). Sem x/y = sequência de tela cheia"""
    im = img(f'{pasta}/{f:04d}.png')
    if x is None:
        b = bbox(im)
        if b: over(dst, im[b[1]:b[3], b[0]:b[2]], b[0], b[1], op)
    else: place(dst, im, x, y, z, 0, op)


# ------------------------------------------------------------------ leitura e escrita
class Leitor:
    """Lê vídeo quadro a quadro, sempre no tamanho e fps do projeto. get(arquivo, tempo_no_arquivo)."""
    k = None; p = None

    def get(s, src, t):
        fi = max(0, int(round(t * FPS)))
        if s.k == (src, fi): return s.ult.copy()
        if s.k != (src, fi - 1):
            s.fecha()
            vf = f'fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:in_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int,crop={W}:{H}'
            s.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{max(0, (fi - .25) / FPS):.5f}', '-i', src, '-an', '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=W * H * 6)
        b = s.p.stdout.read(W * H * 3); s.k = (src, fi)
        if len(b) < W * H * 3:
            if not hasattr(s, 'ult'): raise RuntimeError(f'{src}: sem quadro em {t:.2f} s')
            print('FIM DO ARQUIVO', src, round(t, 2), '(quadro repetido: o plano passou do fim do clipe)', flush=True); return s.ult.copy()
        s.ult = np.frombuffer(b, np.uint8).reshape(H, W, 3); return s.ult.copy()

    def fecha(s):
        if s.p: s.p.kill(); s.p = None


def saida(out, alfa=False, crf=13):
    """abre o ffmpeg. alfa=False -> H.264 bt709 (trecho composto); alfa=True -> ProRes 4444 com transparência, sem áudio
    (mbs_per_slice 4: com o padrão 8 o Premiere pinta blocos pretos de 128x16 ao lado do desenho)"""
    base = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra' if alfa else 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-an', '-vf']
    cor = ['-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv']
    sc = 'scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int,format='
    if alfa: return subprocess.Popen(base + [sc + 'yuva444p10le', '-c:v', 'prores_ks', '-profile:v', '4444', '-alpha_bits', '16', '-mbs_per_slice', '4', '-qscale:v', '9', '-vendor', 'apl0', '-bsf:v', 'prores_metadata=color_primaries=bt709:color_trc=bt709:colorspace=bt709'] + cor + [out], stdin=subprocess.PIPE)
    return subprocess.Popen(base + [sc + 'yuv420p', '-c:v', 'libx264', '-crf', str(crf), '-preset', 'veryfast', '-g', str(FPS)] + cor + [out], stdin=subprocess.PIPE)


def bytes_quadro(q, alfa=False):
    """float BGR(A) premultiplicado ou uint8 BGR -> bytes. No ProRes o alfa vai DIRETO (straight), que é como o Premiere lê"""
    if not alfa: return (q if q.dtype == np.uint8 else u8(q)).tobytes()
    q = np.clip(q, 0, 1); a = q[..., 3:]; c = np.where(a > 1e-4, q[..., :3] / np.maximum(a, 1e-4), 0)
    return (np.clip(np.dstack([c, a]), 0, 1) * 255 + .5).astype(np.uint8).tobytes()


def render(quadro, pasta, a, b, alfa=False, passo=None):
    """Renderiza quadro(n) de a até b em pedaços de `passo` quadros. Pode parar e continuar; vários processos dividem a mesma pasta.

    Refazer um trecho = apagar só os pedaços dele. Mantenha a sempre múltiplo do passo, senão os pedaços não encaixam.
    """
    passo = passo or 3 * FPS; ext = 'mov' if alfa else 'mp4'; os.makedirs(pasta, exist_ok=True)
    for i in range(a, b, passo):
        o = f'{pasta}/{i:06d}.{ext}'; lk = o + '.lock'
        if os.path.exists(o): continue
        try: os.close(os.open(lk, os.O_CREAT | os.O_EXCL))
        except FileExistsError: continue
        t0 = time.time(); part = f'{pasta}/{i:06d}.part.{ext}'; p = saida(part, alfa); fim = min(i + passo, b)
        try:
            for n in range(i, fim): p.stdin.write(bytes_quadro(quadro(n), alfa))
            p.stdin.close()
            if p.wait(): raise RuntimeError('ffmpeg falhou em ' + part)
            os.replace(part, o)
        finally:
            if os.path.exists(lk): os.remove(lk)
        print(f'{i}-{fim}', round((time.time() - t0) / (fim - i) * 1000), 'ms/quadro', flush=True)


def junta(pasta, out, audio=None, alfa=False, crf=16):
    """cola os pedaços em ordem. Com áudio = arquivo final; alfa = cópia sem recomprimir"""
    ext = 'mov' if alfa else 'mp4'; L = sorted(x for x in os.listdir(pasta) if x.endswith('.' + ext) and '.part.' not in x)
    if any(x.endswith('.lock') for x in os.listdir(pasta)): raise SystemExit(f'há pedaço em andamento em {pasta} (.lock)')
    lst = f'{pasta}/lista.txt'; open(lst, 'w', encoding='utf8').write(''.join(f"file '{x}'\n" for x in L))
    c = ['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst] + (['-i', audio] if audio else [])
    nq = sum(int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=nb_frames', '-of', 'csv=p=0', f'{pasta}/{x}'], capture_output=True, text=True).stdout.strip().strip(',')) for x in L)
    c += ['-map', '0:v'] + (['-map', '1:a', '-c:a', 'aac', '-b:a', '320k'] if audio else []) + ['-t', f'{nq / FPS:.4f}']          # áudio mais longo não estica o vídeo
    c += ['-c:v', 'copy', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709'] if alfa else ['-c:v', 'libx264', '-crf', str(crf), '-preset', 'medium', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart']
    subprocess.run(c + [out], check=True); return out


def folha(quadro, tempos, out, cols=4, larg=480, fundo=(60, 130, 60)):
    """folha de quadros com o tempo escrito. Olhe SEMPRE antes de renderizar. Camada transparente sai sobre `fundo`"""
    r = []
    for t in tempos:
        q = quadro(fr(t)); q = f32(q) if q.dtype == np.uint8 else q
        if q.shape[2] == 4: q = q[..., :3] + (1 - q[..., 3:]) * np.array(fundo, np.float32) / 255
        q = cv2.resize(u8(q), (larg, int(round(larg * H / W))), interpolation=cv2.INTER_AREA)
        cv2.putText(q, f'{t:.2f}', (8, 26), 0, .8, (0, 0, 0), 5); cv2.putText(q, f'{t:.2f}', (8, 26), 0, .8, (0, 255, 255), 2); r.append(q)
    while len(r) % cols: r.append(np.zeros_like(r[0]))
    cv2.imwrite(out, np.vstack([np.hstack(r[i:i + cols]) for i in range(0, len(r), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 92]); return out


tela()
