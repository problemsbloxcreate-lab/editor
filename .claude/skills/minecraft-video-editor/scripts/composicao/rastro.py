"""Rastreio: círculo, seta, brilho ou texto que INDICA algo no jogo fica preso naquilo quando a câmera do jogador mexe.

    import rastro
    H = rastro.cena(lambda t: quadro_bgr(t), 283.78, 284.41, ref=284.05, caixa=(700, 250, 1250, 950), evita=[(0, 380, 330, 640)])   # chão, parede, buraco, bloco
    p = rastro.leva(H, t, [(x, y), ...])            # pontos marcados no quadro `ref` -> onde estão em t (coordenada do bruto; depois passe pela matriz da câmera)
    P = rastro.escuro(lambda t: ..., 432.88, 433.58, caixa=(1150, 0, 1920, 600))                                                     # personagem escuro que anda
Marque SEMPRE num quadro de referência e confira numa folha com 6+ quadros do trecho: posição fixa na tela é erro.
"""
import cv2, numpy as np
FPS = 60


def _passo(a, b, caixa, evita):
    h, w = a.shape; m = np.zeros((h, w), np.uint8); x0, y0, x1, y1 = [int(v) for v in (max(0, caixa[0]), max(0, caixa[1]), min(w, caixa[2]), min(h, caixa[3]))]; m[y0:y1, x0:x1] = 255
    for q in evita: m[q[1]:q[3], q[0]:q[2]] = 0
    p = cv2.goodFeaturesToTrack(a, 600, .004, 9, mask=m)
    if p is None or len(p) < 12: return None
    q, st, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None, winSize=(31, 31), maxLevel=5); v, sv, _ = cv2.calcOpticalFlowPyrLK(b, a, q, None, winSize=(31, 31), maxLevel=5); ok = (st[:, 0] & sv[:, 0] & (np.linalg.norm(v - p, axis=2)[:, 0] < 1.)) > 0
    if ok.sum() < 10: return None
    return cv2.findHomography(p[ok], q[ok], cv2.RANSAC, 2.5)[0]


def cena(pega, t0, t1, ref, caixa, evita=(), fps=FPS):
    """homografia ref -> cada quadro. Serve para o que está parado no mundo"""
    n0, n1, nr = round(t0 * fps), round(t1 * fps), round(ref * fps); G = {n: cv2.cvtColor(pega(n / fps), cv2.COLOR_BGR2GRAY) for n in range(min(n0, nr), max(n1, nr) + 1)}; H = {nr: np.eye(3)}; c = np.float32([[caixa[0], caixa[1]], [caixa[2], caixa[1]], [caixa[2], caixa[3]], [caixa[0], caixa[3]]])
    for sg, fim in ((1, max(G)), (-1, min(G))):
        n = nr
        while n != fim:
            b = cv2.perspectiveTransform(c[None], H[n])[0]; h = _passo(G[n], G[n + sg], (*(b.min(0) - 40), *(b.max(0) + 40)), evita)
            if h is None: print(f'RASTRO perdido em {(n + sg) / fps:.2f}s'); h = np.eye(3)
            n += sg; H[n] = h @ H[n - sg]
    return H


def leva(H, t, pontos, fps=FPS):
    n = min(max(round(t * fps), min(H)), max(H)); return cv2.perspectiveTransform(np.float32(pontos)[None], H[n])[0]


def escuro(pega, t0, t1, caixa, teto=26, fps=FPS, alisa=2.):
    """centro da maior mancha escura por quadro (personagem de skin preta). Para outro personagem, troque a máscara"""
    r = []; x0, y0, x1, y1 = caixa; ns = list(range(round(t0 * fps), round(t1 * fps) + 1)); ant = None
    for n in ns:
        f = pega(n / fps)[y0:y1, x0:x1]; m = cv2.morphologyEx((f.max(2) < teto).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5))); k, _, st, ce = cv2.connectedComponentsWithStats(m)
        if k > 1:
            nota = st[1:, 4].astype(float)
            if ant is not None: nota *= np.exp(-np.linalg.norm(ce[1:] - ant, axis=1) / 120)
            ant = ce[1 + int(nota.argmax())]
        r.append(ant if ant is not None else (np.nan, np.nan))
    r = np.array(r) + (x0, y0); g = np.exp(-np.arange(-6, 7) ** 2 / (2 * alisa ** 2)); g /= g.sum(); r = np.stack([np.convolve(np.pad(r[:, i], 6, 'edge'), g, 'valid') for i in (0, 1)], 1); return {n: tuple(v) for n, v in zip(ns, r)}
