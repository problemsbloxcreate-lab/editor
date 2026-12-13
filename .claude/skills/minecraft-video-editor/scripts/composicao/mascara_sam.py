"""Recorta um personagem ou objeto do gameplay ao longo do plano (SAM 2). Serve para cor_seletiva, cabeca_inchada e texto atrás do personagem.

    python mascara_sam.py clipe.mp4 12.40 150 "[[[480,200],[470,330]]]" "[[1,1]]" mascaras/heroi.npy

Argumentos: vídeo, segundo inicial, nº de quadros, pontos e rótulos (1 = dentro, 0 = fora), saída. Pontos em um quadro de 960 de
largura. Dois objetos = duas listas, as DUAS com o mesmo número de pontos (senão o SAM quebra).
Saída: uint8 (quadros, altura, largura) na metade da resolução; leia com np.load(arq, mmap_mode='r').
Confira a máscara por cima do vídeo em 3 quadros antes de usar: em giro rápido o SAM troca de personagem.
Baixa o modelo sam2.1_s.pt na primeira vez. Na CPU leva ~1 s por quadro.
"""
import ast, os, subprocess, sys, time
import cv2
import numpy as np


def recorta(src, t0, n, pts, labs, out, fps=60, imgsz=640, modelo='sam2.1_s.pt', device=None):
    from ultralytics.models.sam import SAM2VideoPredictor
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); tmp = out + '.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t0:.4f}', '-i', src, '-frames:v', str(n), '-an', '-vf', f'fps={fps},scale=960:-2', '-c:v', 'libx264', '-crf', '8', '-preset', 'veryfast', tmp], check=True)
    if device is None:
        import torch
        device = 0 if torch.cuda.is_available() and torch.cuda.mem_get_info()[0] > 3.5e9 else 'cpu'
    p = SAM2VideoPredictor(overrides=dict(conf=.25, task='segment', mode='predict', imgsz=imgsz, model=modelo, device=device, save=False, verbose=False)); t = time.time(); r = []
    for q in p(source=tmp, points=pts, labels=labs, stream=True):
        h, w = q.orig_shape; m = q.masks.data.cpu().numpy() if q.masks is not None else np.zeros((1, h, w)); m = (m.max(0) > 0).astype(np.uint8); r.append((m if m.shape == (h, w) else cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)) * 255)
    np.save(out, np.stack(r)); os.remove(tmp); print(out, len(r), 'quadros', round(time.time() - t, 1), 's', '| área média', round(float(np.mean([x.mean() / 255 for x in r])), 3)); return out


if __name__ == '__main__':
    if len(sys.argv) < 7: raise SystemExit(__doc__)
    recorta(sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), ast.literal_eval(sys.argv[4]), ast.literal_eval(sys.argv[5]), sys.argv[6])
