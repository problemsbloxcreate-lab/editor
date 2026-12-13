"""Texturas, fonte e sons do próprio Minecraft, tirados da instalação desta máquina (nada da Mojang fica guardado na skill).

    import vanilla as V
    V.textura('gui/sprites/hud/heart/frozen_full')  -> caminho de um PNG em cache (aceita o nome novo ou o antigo)
    V.som('random/glass1')                          -> caminho de um .ogg em cache
    V.aviso('Novo trabalho!', 'Vendedor', 'item/iron_ingot')  -> sprite do aviso de conquista com a fonte do jogo
    python vanilla.py texturas heart      |  python vanilla.py sons amethyst      (procura nomes)
"""
import glob, json, os, re, sys, zipfile
import numpy as np

META = os.path.join(os.environ.get('APPDATA', ''), 'ModrinthApp', 'meta'); MC = os.path.join(os.environ.get('APPDATA', ''), '.minecraft')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))


def _cache():
    try:
        import paths as P
        return P.cache_dir('vanilla')
    except Exception:
        d = os.path.join(os.path.expanduser('~'), '.cache', 'composicao-vanilla'); os.makedirs(d, exist_ok=True); return d


_Z = None


def jar(versao='1.20.1'):
    """o jar pedido; sem ele, o mais novo instalado"""
    global _Z
    if _Z is None:
        js = [j for d in (os.path.join(META, 'versions'), os.path.join(MC, 'versions')) for j in glob.glob(os.path.join(d, '*', '*.jar'))]
        num = lambda j: [int(x) for x in re.findall(r'\d+', os.path.basename(os.path.dirname(j)).split('-')[0])]
        for j in sorted(js, key=lambda j: (versao in j, num(j)), reverse=True):
            try:
                z = zipfile.ZipFile(j)
                if 'assets/minecraft/textures/font/ascii.png' in z.namelist(): _Z = z; break
            except (OSError, zipfile.BadZipFile): continue
        if _Z is None: raise SystemExit('nenhum jar do Minecraft encontrado em ' + META)
    return _Z


def textura(nome):
    z = jar(); p = f'assets/minecraft/textures/{nome}.png'
    if p not in z.namelist(): raise FileNotFoundError(f'{nome}: não existe em {os.path.basename(z.filename)} (python vanilla.py texturas <parte do nome>)')
    o = os.path.join(_cache(), os.path.basename(z.filename)[:-4], nome + '.png')
    if not os.path.exists(o): os.makedirs(os.path.dirname(o), exist_ok=True); open(o, 'wb').write(z.read(p))
    return o


def recorte(nome, x, y, w, h, escala=1):
    """pedaço de uma folha de sprites (ex.: coração na gui/icons da 1.20.1) já ampliado sem suavizar -> uint8 BGRA"""
    import cv2
    return cv2.resize(cv2.imread(textura(nome), -1)[y:y + h, x:x + w], (w * escala, h * escala), interpolation=cv2.INTER_NEAREST)


_IDX = None


def _indice():
    global _IDX
    if _IDX is None:
        fs = sorted((f for d in (os.path.join(META, 'assets'), os.path.join(MC, 'assets')) for f in glob.glob(os.path.join(d, 'indexes', '*.json'))), key=os.path.getsize)
        if not fs: raise SystemExit('índice de sons do Minecraft não encontrado')
        _IDX = (os.path.dirname(os.path.dirname(fs[-1])), json.load(open(fs[-1]))['objects'])
    return _IDX


def som(nome):
    raiz, ob = _indice(); k = f'minecraft/sounds/{nome}.ogg'
    if k not in ob: raise FileNotFoundError(f'{nome}: som não existe (python vanilla.py sons <parte do nome>)')
    h = ob[k]['hash']; src = os.path.join(raiz, 'objects', h[:2], h)
    if not os.path.exists(src): raise FileNotFoundError(f'{nome}: o jogo ainda não baixou este som')
    o = os.path.join(_cache(), 'sons', nome.replace('/', '_') + '.ogg')
    if not os.path.exists(o): os.makedirs(os.path.dirname(o), exist_ok=True); open(o, 'wb').write(open(src, 'rb').read())
    return o


def _fonte():
    z = jar(); n = z.namelist(); f = 'assets/minecraft/font/include/default.json'; J = json.loads(z.read(f if f in n else 'assets/minecraft/font/default.json'))['providers']
    return [(p['file'].split(':')[-1][:-4], p['chars'], p.get('height', 8), p.get('ascent', 7)) for p in J if p.get('type') == 'bitmap']


def texto(im, s, x, y, cor, sombra=False):
    """escreve com a fonte bitmap do jogo (com acentos) numa imagem PIL RGBA; devolve o x final"""
    from PIL import Image
    if sombra: texto(im, s, x + 1, y + 1, tuple(c // 4 for c in cor))
    fs = _fonte()
    for ch in s:
        if ch == ' ': x += 4; continue
        for arq, chars, alt, asc in fs:
            l = next((i for i, r in enumerate(chars) if ch in r), None)
            if l is None: continue
            F = Image.open(textura(arq)).convert('RGBA'); cw, chh = F.width // len(chars[0]), F.height // len(chars); c = chars[l].index(ch); g = F.crop((c * cw, l * chh, c * cw + cw, l * chh + chh))
            a = np.array(g)[..., 3]; im.paste(Image.new('RGBA', g.size, cor + (255,)), (x, y + 7 - asc), Image.fromarray(a)); x += int(np.where(a.any(0))[0].max()) + 2; break
        else: print('sem letra na fonte do jogo:', repr(ch))
    return x


def aviso(titulo, linha, icone='item/diamond', escala=4, cor_titulo=(255, 255, 0)):
    """aviso de conquista do jogo (160x32) -> sprite premultiplicado ampliado. Use com graficos.painel_lado"""
    from PIL import Image
    import nucleo as N
    n = jar().namelist(); nova = 'gui/sprites/toast/advancement'
    T = Image.open(textura(nova)).convert('RGBA').copy() if f'assets/minecraft/textures/{nova}.png' in n else Image.open(textura('gui/toasts')).convert('RGBA').crop((0, 0, 160, 32))
    fim = max(texto(T, titulo, 30, 7, cor_titulo), texto(T, linha, 30, 18, (255, 255, 255)))
    if fim > 156: print(f'aviso: texto passa da borda do painel ({fim} de 156 px), encurte')
    T.alpha_composite(Image.open(textura(icone)).convert('RGBA').crop((0, 0, 16, 16)), (8, 8)); return N.de_pil(T.resize((160 * escala, 32 * escala), 0))


if __name__ == '__main__':
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    if sys.argv[1] == 'sons': print('\n'.join(k[17:-4] for k in sorted(_indice()[1]) if k.startswith('minecraft/sounds/') and sys.argv[2] in k))
    else: print(os.path.basename(jar().filename)); print('\n'.join(k[26:-4] for k in jar().namelist() if k.startswith('assets/minecraft/textures/') and k.endswith('.png') and sys.argv[2] in k))
