"""Mede um vídeo de referência com exatidão de quadro, em vez de adivinhar pelo olho.

    python medir_referencia.py cortes ref.mp4 [--ate 90] [--folha cortes.jpg]
    python medir_referencia.py voz voz_ref.wav bruto1.mp4 bruto2.mp4 [--de 0 --ate 90]
    python medir_referencia.py imagem ref.mp4 bruto1.mp4 ... --em 35.0,36.9,41.2
    python medir_referencia.py zooms ref.mp4 [meu.mp4] --de 45 --ate 56

cortes: todo corte seco, com folha "antes | depois" para conferir no olho. Punch-in forte e clarão também acusam: olhe a folha.
voz:    de que arquivo e de que segundo saiu cada fala da referência (correlação da onda; acima de 0,9 = exato).
        Separe a voz da música antes: python -m demucs -n htdemucs --two-stems vocals -o dem ref.wav
imagem: de que arquivo e segundo saiu cada quadro, com zoom e deslocamento (é a câmera da referência, pronta para copiar).
zooms:  quando cada movimento de zoom começa, termina e quanto anda; com dois vídeos, compara lado a lado.
"""
import argparse, subprocess
import cv2
import numpy as np

cv2.setNumThreads(4)


def quadros(p, ss=0., t=None, w=480, h=270, fps=None, gray=True):
    vf = (f'fps={fps},' if fps else '') + f'scale={w}:{h}'; c = ['ffmpeg', '-v', 'error', '-ss', f'{max(0, ss):.4f}'] + (['-t', f'{t:.4f}'] if t else []) + ['-i', p, '-an', '-vf', vf, '-pix_fmt', 'gray' if gray else 'bgr24', '-f', 'rawvideo', '-']
    raw = subprocess.run(c, capture_output=True, check=True).stdout; return np.frombuffer(raw, np.uint8).reshape((-1, h, w) if gray else (-1, h, w, 3))


def info(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate,width,height', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout.strip().split(',')
    a, b = r[2].split('/'); return int(r[0]), int(r[1]), float(a) / float(b)


def menor(p, lado=480): w, h, f = info(p); e = lado / max(w, h); return int(w * e) // 2 * 2, int(h * e) // 2 * 2, f


def cortes(p, ate=None, folha=None, limiar=1.0):
    w, h, fps = menor(p); R = quadros(p, 0, ate, w, h, gray=False)
    H = np.array([np.concatenate([np.histogram(x[..., c], 24, (0, 256))[0] for c in range(3)]) for x in R]) / (w * h); dh = np.abs(np.diff(H, axis=0)).sum(1); dp = np.array([np.abs(R[i + 1].astype(np.int16) - R[i]).mean() for i in range(len(R) - 1)])
    viz = lambda v, i: np.r_[v[max(0, i - 8):max(0, i - 1)], v[i + 2:i + 9]]; c = []
    for i in range(len(dh)):
        calmo = viz(dp, i); pico = dp[i] > 9 and dp[i] == dp[max(0, i - 8):i + 9].max() and dp[i] > 2.2 * (np.median(calmo) if len(calmo) else 0) + 2
        if dh[i] > limiar or (pico and dh[i] > .22): c.append(i + 1)
    c = [x for k, x in enumerate(c) if k == 0 or x - c[k - 1] > 3]; print(f'{len(c)} cortes | duração dos planos: média {np.mean(np.diff([0] + c + [len(R)])) / fps:.2f} s'); print([round(x / fps, 3) for x in c])
    if folha and c:
        q = []
        for x in c: a = cv2.resize(np.hstack([R[x - 1], R[x]]), None, fx=.75, fy=.75, interpolation=cv2.INTER_AREA); cv2.putText(a, f'{x / fps:.3f}', (6, 22), 0, .65, (0, 255, 255), 2); q.append(a)
        while len(q) % 3: q.append(np.zeros_like(q[0]))
        cv2.imwrite(folha, np.vstack([np.hstack(q[i:i + 3]) for i in range(0, len(q), 3)])); print('folha:', folha)
    return [x / fps for x in c]


def voz(ref, brutos, de=0., ate=None, jan=.4, passo=.1, piso=.4):
    from scipy.signal import butter, oaconvolve, sosfilt
    SR = 16000; sos = butter(4, [200, 4000], 'band', fs=SR, output='sos'); ler = lambda p: sosfilt(sos, np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-map', '0:a:0', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)).astype(np.float32)
    r = ler(ref); W = int(jan * SR); ate = ate or len(r) / SR; T = np.arange(de, min(ate, len(r) / SR - jan), passo); melhor = {}
    for p in brutos:
        raw = ler(p); cs = np.r_[0, np.cumsum(raw.astype(np.float64) ** 2)]; e0 = cs[W:] - cs[:-W]
        for t in T:
            w = r[int(t * SR):int(t * SR) + W]; en = (w ** 2).sum()
            if en < 1e-3: continue
            n = np.abs(oaconvolve(raw, w[::-1], "valid")) / (np.sqrt(np.maximum(e0, 0) * en) + 1e-3); k = int(n.argmax())
            if n[k] > max(piso, melhor.get(round(t, 2), (0,))[0]): melhor[round(t, 2)] = (float(n[k]), p, k / SR - t)
    g = []
    for t in sorted(melhor):
        s, p, o = melhor[t]
        if g and g[-1]['p'] == p and abs(g[-1]['o'] - o) < .03 and t - g[-1]['b'] < .6: g[-1]['b'] = t; g[-1]['s'].append(s)
        else: g.append(dict(a=t, b=t, p=p, o=o, s=[s]))
    g = [x for x in g if len(x['s']) >= 3]
    for x in g: print(f"ref {x['a']:.2f}-{x['b'] + jan:.2f}  <-  {x['p']} em {x['a'] + x['o']:.2f} s  (nota {np.mean(x['s']):.2f})")
    print('Confira o fim de cada fala na onda do bruto: o corte fino vem de audio.silencios().'); return g


def _orb(im, orb, masc=None): k, d = orb.detectAndCompute(im, masc); return np.float32([x.pt for x in k]), d


def _liga(a, b, bf, r=.75):
    if a[1] is None or b[1] is None or len(a[1]) < 8 or len(b[1]) < 8: return None
    m = [(x[0].queryIdx, x[0].trainIdx) for x in bf.knnMatch(a[1], b[1], k=2) if len(x) == 2 and x[0].distance < r * x[1].distance]
    if len(m) < 6: return None
    M, inl = cv2.estimateAffinePartial2D(b[0][[j for _, j in m]], a[0][[i for i, _ in m]], ransacReprojThreshold=3); return None if M is None else (int(inl.sum()), M)


def imagem(ref, brutos, em, fps_busca=2):
    w, h, fr = menor(ref, 640); orb = cv2.ORB_create(1500); bf = cv2.BFMatcher(cv2.NORM_HAMMING); masc = np.full((h, w), 255, np.uint8); masc[int(h * .72):] = 0; K = 1920 / w if w > h else 1080 / w     # sem a faixa da legenda
    idx = [(p, i / fps_busca, _orb(q, orb)) for p in brutos for i, q in enumerate(quadros(p, 0, None, w, h, fps_busca))]; print('quadros dos brutos indexados:', len(idx)); out = []
    for t in em:
        f = quadros(ref, t, 2.5 / fr, w, h)[0]; a = _orb(f, orb, masc); c = [(m[0], p, s) for p, s, b in idx if (m := _liga(a, b, bf))]
        if not c: print(f'{t:.2f}: não achei'); continue
        _, p, s = max(c); fb = info(p)[2]; s0 = max(0, s - .7); melhor = None
        for i, q in enumerate(quadros(p, s0, 1.4, w, h)):
            m = _liga(a, _orb(q, orb), bf)
            if not m: continue
            e = float(np.abs(cv2.warpAffine(q, m[1], (w, h)).astype(np.float32) - f)[masc > 0].mean())
            if melhor is None or e < melhor[0]: melhor = (e, s0 + i / fb, m[1])
        if not melhor: print(f'{t:.2f}: {p} perto de {s:.1f} s (sem encaixe fino)'); continue
        e, s, M = melhor; z = float(np.hypot(M[0, 0], M[1, 0])); cx = (w / 2 - M[0, 2]) / z; cy = (h / 2 - M[1, 2]) / z
        print(f'ref {t:.2f}  <-  {p} em {s:.3f} s  zoom {z:.2f}  centro ({cx * K:.0f}, {cy * K:.0f})  erro {e:.1f}'); out.append((t, p, s, z, cx * K, cy * K))
    return out


def eventos_zoom(p, de, ate):
    w, h, fps = menor(p, 960); Q = quadros(p, de, ate - de, w, h); orb = cv2.ORB_create(1200); bf = cv2.BFMatcher(cv2.NORM_HAMMING); pr = None; ev = []; cur = None
    for i, q in enumerate(Q):
        k = _orb(q[int(h * .07):int(h * .74)], orb); m = _liga(k, pr, bf, .8) if pr else None; pr = k
        if not m or m[0] < 20: continue
        s = float(np.hypot(m[1][0, 0], m[1][1, 0]))
        if abs(s - 1) > .0045 * 60 / fps and .7 < s < 1.4:
            if cur and i - cur[1] <= 4 and (s > 1) == (cur[2] > 1): cur[1] = i; cur[2] *= s
            else:
                if cur: ev.append(cur)
                cur = [i, i, s]
    if cur: ev.append(cur)
    return [f'{de + a / fps:.2f}-{de + b / fps:.2f} x{z:.2f}' for a, b, z in ev if abs(z - 1) > .035]


if __name__ == '__main__':
    A = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); A.add_argument('modo', choices=['cortes', 'voz', 'imagem', 'zooms']); A.add_argument('ref'); A.add_argument('outros', nargs='*'); A.add_argument('--de', type=float, default=0); A.add_argument('--ate', type=float); A.add_argument('--em'); A.add_argument('--folha'); x = A.parse_args()
    if x.modo == 'cortes': cortes(x.ref, x.ate, x.folha)
    elif x.modo == 'voz': voz(x.ref, x.outros, x.de, x.ate)
    elif x.modo == 'imagem': imagem(x.ref, x.outros, [float(v) for v in x.em.split(',')])
    else:
        for p in [x.ref] + x.outros: print(p); print('  ', eventos_zoom(p, x.de, x.ate))
