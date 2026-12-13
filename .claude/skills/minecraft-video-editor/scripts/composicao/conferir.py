"""Conferência do render antes de entregar: o que quebra confiança e passa batido no olho.

    python conferir.py meu.mp4 [--ref referencia.mp4] [--proibido claquete.png ...] [--pasta conf/] [--passo 1.3]

- quadros pretos, imagem congelada e som que some no meio
- quadro PROIBIDO (claquete da intro, menu, tela de carregamento): passe um print e ele procura no vídeo todo
- cortes do vídeo contra os da referência, e folhas lado a lado (REF | MEU) em --pasta. Abra e olhe todas.
"""
import argparse, os, subprocess
import cv2
import numpy as np
from medir_referencia import cortes, info, menor, quadros


def confere(p, ref=None, proibido=(), pasta='conferencia', passo=1.3):
    w, h, fps = menor(p, 160); A = quadros(p, 0, None, w, h, gray=False).astype(np.int16); ok = True; print(f'{p}: {len(A)} quadros, {len(A) / fps:.2f} s, {info(p)}')
    pr = np.where(A.mean((1, 2, 3)) < 8)[0]
    if len(pr): ok = False; print('PRETO em', sorted({round(x / fps, 1) for x in pr}))
    d = np.abs(np.diff(A, axis=0)).mean((1, 2, 3)); n = 0
    for i, v in enumerate(d):
        n = n + 1 if v < .05 else 0
        if n == int(fps / 3): ok = False; print(f'CONGELADO a partir de {(i - n) / fps:.2f} s')
    for q in proibido:
        e = np.abs(A - cv2.resize(cv2.imread(q), (w, h), interpolation=cv2.INTER_AREA).astype(np.int16)).mean((1, 2, 3)); k = int(e.argmin()); ruim = e[k] < 10; ok &= not ruim; print(('PROIBIDO APARECE' if ruim else 'proibido não aparece') + f': {q}, mais parecido em {k / fps:.2f} s (diferença {e[k]:.1f})')
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-map', '0:a:0?', '-ac', '1', '-ar', '8000', '-f', 'f32le', '-'], capture_output=True).stdout; x = np.frombuffer(raw, np.float32)
    if len(x): r = 20 * np.log10(np.sqrt((x[:len(x) // 800 * 800].reshape(-1, 800) ** 2).mean(1)) + 1e-9); m = np.where(r[2:-3] < -55)[0] + 2; print('SOM SOME em' if len(m) else 'som contínuo', sorted({round(i * .1, 1) for i in m}) if len(m) else ''); ok &= not len(m)
    else: print('sem áudio')
    ca = cortes(p)
    if ref:
        cb = cortes(ref, len(A) / fps); falta = [round(b, 2) for b in cb if min((abs(a - b) for a in ca), default=9) > .1]; sobra = [round(a, 2) for a in ca if min((abs(a - b) for b in cb), default=9) > .1]; print('cortes da referência que faltam no meu:', falta, '| cortes só meus:', sobra)
        os.makedirs(pasta, exist_ok=True); W, H, _ = menor(p, 400); a, b = cv2.VideoCapture(p), cv2.VideoCapture(ref); T = list(np.arange(.4, len(A) / fps - .2, passo)); fr = b.get(cv2.CAP_PROP_FPS)
        for k in range(0, len(T), 18):
            L = []
            for t in T[k:k + 18]:
                a.set(1, int(t * fps)); b.set(1, int(t * fr)); oa, x = a.read(); ob, y = b.read()
                if not (oa and ob): continue
                y = cv2.resize(y, (W, H)); cv2.putText(y, f'REF {t:.2f}', (6, 20), 0, .6, (0, 255, 255), 2); L.append(np.hstack([y, cv2.resize(x, (W, H))]))
            while len(L) % 3: L.append(np.zeros_like(L[0]))
            o = f'{pasta}/lado_a_lado_{k // 18}.jpg'; cv2.imwrite(o, np.vstack([np.hstack(L[i:i + 3]) for i in range(0, len(L), 3)])); print('olhe:', o)
    print('SEM PROBLEMA AUTOMÁTICO (falta olhar as folhas)' if ok else 'HÁ PROBLEMA ACIMA'); return ok


if __name__ == '__main__':
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); P.add_argument('video'); P.add_argument('--ref'); P.add_argument('--proibido', nargs='*', default=[]); P.add_argument('--pasta', default='conferencia'); P.add_argument('--passo', type=float, default=1.3); x = P.parse_args(); confere(x.video, x.ref, x.proibido, x.pasta, x.passo)
