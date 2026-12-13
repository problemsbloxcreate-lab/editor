"""Legenda em vetor (desenhada pelo Chrome) com traço e sombra corretos, animada no compositor ou exportada em camada.

    python legenda.py legenda.json saida/            # gera um PNG por trecho + manifesto.json
    L = Legendas('saida/'); L.desenha(dst, n)        # no compositor (placa ou N.camada())

legenda.json (o ESTILO vem do canal ou do cliente; nada aqui é padrão de marca):
{
 "estilo": {"fonte": "C:/.../fonte.otf", "tam": 140, "traco": 17, "cor_traco": "#FFFFFF", "sombra": [11, 12], "espaco": 1.0,
            "canto": "miter" | "round", "maiusculas": true, "y": 0.80, "entrada": "impulso" | "pop" | "seca"},
 "falantes": {"a": {"cor": "#FFFFFF", "sombra": "#202020"}, "b": {"cor": "#FFE14D", "sombra": "#4A3A00"}},
 "falas": [{"q": "a", "i": 0.00, "f": 0.64, "t": "TEXTO CURTO", "forte": false}]
}
y = altura do CENTRO das letras (fração da tela). Ordem das camadas: sombra, depois traço, depois cor. Com a sombra por cima do
traço a letra fica suja (erro já cometido). `forte` = treme ao entrar; guarde para grito de verdade.
"""
import base64, json, math, os, sys
import cv2
import numpy as np

PAD = 60


def gerar(spec, pasta):
    from playwright.sync_api import sync_playwright
    sp = json.load(open(spec, encoding='utf8')) if isinstance(spec, str) else spec; e = sp['estilo']; os.makedirs(pasta, exist_ok=True)
    f64 = base64.b64encode(open(e['fonte'], 'rb').read()).decode(); dx, dy = e.get('sombra', [0, 0]); cx = (lambda s: s.upper()) if e.get('maiusculas', True) else (lambda s: s)
    esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;'); ct = e.get('cor_traco', '#FFFFFF')
    h = (f'<!doctype html><meta charset=utf-8><style>@font-face{{font-family:F;src:url(data:font/otf;base64,{f64})}}body{{margin:0;background:transparent}}'
         f'.c{{position:relative;display:inline-block;padding:{PAD}px;font:{e["tam"]}px/1.25 F;letter-spacing:{e.get("espaco", 0)}px;white-space:pre}}'
         f'.c div{{paint-order:stroke fill;-webkit-text-stroke:{e["traco"]}px {ct};stroke-linejoin:{e.get("canto", "miter")}}}.s{{position:absolute;left:{PAD + dx}px;top:{PAD + dy}px}}.f{{position:relative}}</style>')
    itens = [(sp['falantes'][x['q']], cx(x['t'])) for x in sp['falas']]
    for i, (q, t) in enumerate(itens):
        s = f'<div class=s style="color:{q["sombra"]};-webkit-text-stroke-color:{q["sombra"]}">{esc(t)}</div>' if (dx or dy) and q.get('sombra') else ''
        h += f'<div><div class=c id=c{i}>{s}<div class=f style="color:{q["cor"]}">{esc(t)}</div></div></div>'
    h += '<div><div class=c id=cal><div class=f style="color:#000">H</div></div></div>'
    html = os.path.abspath(os.path.join(pasta, '_legenda.html')); open(html, 'w', encoding='utf8').write(h)
    with sync_playwright() as p:
        try: b = p.chromium.launch()
        except Exception: b = p.chromium.launch(channel='chrome')
        pg = b.new_page(viewport=dict(width=2400, height=1200)); pg.goto('file:///' + html.replace('\\', '/')); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(400)
        for i in range(len(itens)): pg.locator(f'#c{i}').screenshot(path=f'{pasta}/{i:04d}.png', omit_background=True)
        pg.locator('#cal').screenshot(path=f'{pasta}/_cal.png', omit_background=True); b.close()
    a = cv2.imread(f'{pasta}/_cal.png', -1)[..., 3]; ys = np.where((a > 128).any(1))[0]
    man = dict(estilo={k: v for k, v in e.items() if k != 'fonte'}, centro=float((ys[0] + ys[-1]) / 2), falas=sp['falas']); json.dump(man, open(f'{pasta}/manifesto.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    for i in range(len(itens)):
        w = cv2.imread(f'{pasta}/{i:04d}.png', -1).shape[1] - 2 * PAD
        if w > 1080 * .94 and w > e.get('larg_max', 1e9): print('LARGA DEMAIS', w, 'px:', itens[i][1])
    print(len(itens), 'trechos em', pasta); return man


class Legendas:
    def __init__(s, pasta):
        import nucleo as N
        s.N, s.pasta = N, pasta; m = json.load(open(f'{pasta}/manifesto.json', encoding='utf8')); s.falas, s.e, s.centro = m['falas'], m['estilo'], m['centro']

    def desenha(s, dst, n):
        N = s.N; modo = s.e.get('entrada', 'pop'); S = N.U()
        for i, c in enumerate(s.falas):
            a, b = N.fr(c['i']), N.fr(c['f'])
            if not a <= n < b: continue
            im = N.img(f'{s.pasta}/{i:04d}.png'); h, w = im.shape[:2]; k = (n - a) * 60 / N.FPS; cy = N.H * s.e.get('y', .80); X, Y = N.W / 2 - w / 2, cy - s.centro
            ant = s.falas[i - 1] if i else None; nova = not ant or ant['q'] != c['q'] or c['i'] - ant['f'] > .05 or ant['t'][-1] in '!?.'
            C = dict(cx=N.W / 2, cy=Y + h / 2)
            if modo == 'impulso' and k < 1: N.place(dst, im, C['cx'], C['cy'], 1, 0, .62, zx=1.22, zy=.92, blur=(70 * S, 0)); continue
            if modo == 'impulso' and k < 2: N.place(dst, im, C['cx'], C['cy'], 1, 0, .92, zx=1.09, zy=1.02, blur=(26 * S, 0)); continue
            if modo == 'seca': z = 1.
            elif modo == 'pop': z = 1 - .30 * math.exp(-k / 1.6) * math.cos(k / 2.2) if nova else 1 + .05 * math.exp(-k / 2.4)
            else: z = 1 + (.075 if nova else .035) * math.exp(-(k - 2) / 2.6) * math.cos((k - 2) / 3.1)
            q = math.exp(-k / 9.) if c.get('forte') else 0
            if q > .03: N.place(dst, im, C['cx'] + 5 * S * q * math.sin(k * 2.4), C['cy'] + 4 * S * q * math.cos(k * 2.9), z + .10 * q, 1.6 * q * math.sin(k * 1.5))
            elif abs(z - 1) < .002: N.over(dst, im, X, Y)
            else: N.place(dst, im, C['cx'], C['cy'], z)


if __name__ == '__main__':
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    gerar(sys.argv[1], sys.argv[2])
