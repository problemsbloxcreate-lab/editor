"""Mesa de som offline para trecho composto ou vídeo entregue pronto (MP4). No Premiere, siga os ganhos da skill do canal.

    import audio as S
    m = S.Mesa(91.5)
    m.voz('bruto.mp4', 38.80, 41.62, 34.10)                     # trecho do bruto -> instante na timeline
    m.voz('fala.mp3', 0, 2.5, 42.96, trilha='npc', tempo=1.05, sala=.10)
    m.cama('tema.mp3', 0, 34.7, src=86.8 - 10.23, lufs=-18.4)   # src escolhido para a virada da música cair no corte de 10,23 s
    m.passeio(0, 10, +4); m.abafa(58.3, 60.0)
    m.fx('random/glass1', 38.66, -14); m.fx('whoosh.mp3', 40.22, -24, encosta='pico')
    m.mixa('mix/final.wav')                                     # grava também os stems
"""
import os, subprocess, sys
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt

SR = 48000
AQUI = os.path.dirname(os.path.abspath(__file__)); BIB = os.path.join(AQUI, '..', '..', 'library'); sys.path.insert(0, AQUI)
db = lambda v: 10 ** (v / 20)
_filtro = lambda x, f, tipo, o=2: sosfilt(butter(o, f, tipo, fs=SR, output='sos'), x, axis=0)
_c = {}


def achar(p):
    """caminho direto, som da biblioteca da skill (library/sfx, library/music) ou som do jogo ('random/glass1')"""
    if os.path.exists(p): return p
    for d in ('sfx', 'music'):
        q = os.path.join(BIB, d, p)
        if os.path.exists(q): return q
    import vanilla
    return vanilla.som(p)


def ler(p, ss=None, t=None, canais=2, tom=1.):
    p = achar(p); k = (p, ss, t, canais, tom)
    if k not in _c:
        c = ['ffmpeg', '-v', 'error'] + (['-ss', str(ss)] if ss else []) + (['-t', str(t)] if t else []) + ['-i', p, '-map', '0:a:0', '-af', f'aresample={SR},asetrate={int(SR * tom)},aresample={SR}', '-ac', str(canais), '-f', 'f32le', '-']
        _c[k] = np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.float32).astype(np.float64).reshape(-1, canais)
    return _c[k].copy()


def env(x, h=480):
    """RMS a cada 10 ms"""
    n = len(x) // h; return np.sqrt((x[:n * h].reshape(n, -1) ** 2).mean(1)) if n else np.array([1e-9])


def fade(x, a, b):
    x = x.copy(); na, nb = min(len(x), int(a * SR)), min(len(x), int(b * SR)); r = lambda n: np.sin(np.linspace(0, np.pi / 2, n))[:, None] ** 2
    if na: x[:na] *= r(na)
    if nb: x[-nb:] *= r(nb)[::-1]
    return x


def comprime(x, limiar=-24, razao=2.6, at=.004, rl=.09):
    h = 48; m = len(x) // h + 1; p = np.pad(np.abs(x).max(1), (0, m * h - len(x))).reshape(m, h).max(1); g = np.zeros(m); s = 0; ka, kr = np.exp(-h / SR / at), np.exp(-h / SR / rl)
    for i, v in enumerate(p):
        k = ka if v > s else kr; s = k * s + (1 - k) * v; g[i] = -max(0, 20 * np.log10(s + 1e-9) - limiar) * (1 - 1 / razao)
    return x * db(np.interp(np.arange(len(x)), np.arange(m) * h, g))[:, None]


def nivel_fala(x):
    """RMS só de onde há voz: compara falas curtas e longas pela mesma régua"""
    r = env(x, 960); r = r[r > r.max() * .12]; return 20 * np.log10(np.sqrt((r ** 2).mean()) + 1e-9)


def estica(x, k):
    """muda o andamento sem mudar o tom. Acima de ~1,2 a fala perde naturalidade"""
    if abs(k - 1) < .004: return x
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'rubberband=tempo={k}:transients=crisp:pitchq=quality:formant=preserved', '-f', 'f32le', '-'], input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).astype(np.float64)[:, None]


def ambiente(x, quanto=.10, rt=.28, seed=1):
    """reverberação curta de ambiente: cola voz gerada ou gravada seca na cena. .10 normal, .16 trailer"""
    r = np.random.default_rng(seed); n = int(rt * 1.6 * SR); h = _filtro(r.standard_normal(n) * np.exp(-6.9 * np.arange(n) / SR / rt), [250, 5200], 'band'); h /= np.sqrt((h ** 2).sum()); h = np.r_[np.zeros(int(.012 * SR)), h]
    return np.r_[x, np.zeros((len(h) - 1, 1))] + quanto * fftconvolve(x[:, 0], h)[:, None]


def loudness(x):
    """loudness aproximado com porta: régua para alinhar músicas diferentes"""
    y = _filtro(x, 90, 'high'); h = int(.4 * SR); r = np.array([(y[i:i + h] ** 2).sum(1).mean() for i in range(0, max(1, len(y) - h), h // 4)]); r = r[r > r.max() * .01]; return -.691 + 10 * np.log10(r.mean() + 1e-12)


def silencios(p, ss=None, t=None, abaixo=14, minimo=.08):
    """ilhas de som medidas pela energia: [(início, fim)]. CORTE DE VOZ SAI DAQUI, não do tempo do Whisper (ele come fim de palavra)"""
    x = _filtro(ler(p, ss, t, 1), [120, 8000], 'band', 4); e = 20 * np.log10(env(x) + 1e-9); th = max(np.percentile(e, 10) + abaixo, -48); on = e > th; out = []; i = 0; g0 = int(minimo * 100)
    while i < len(on):
        if not on[i]: i += 1; continue
        j = i; g = 0
        while j < len(on) and g < g0: g = 0 if on[j] else g + 1; j += 1
        out.append((round((ss or 0) + i / 100, 2), round((ss or 0) + (j - g) / 100, 2))); i = j
    return out


def buracos(p, ss=0, t=None, queda=12, minimo=.35):
    """vãos dentro de uma música (tema com pausas a cada poucos segundos parece falha sob a fala). Lista vazia = serve de cama"""
    e = 20 * np.log10(env(ler(p, ss, t), 4800) + 1e-9); ref = np.percentile(e, 70); r = []; i = 0
    while i < len(e):
        j = i
        while j < len(e) and e[j] < ref - queda: j += 1
        if (j - i) * .1 >= minimo: r.append((round(ss + i * .1, 1), round(ss + j * .1, 1)))
        i = max(j, i + 1)
    return r


def limita(x, teto=-1.2):
    c = db(teto); la = int(.004 * SR); pk = np.abs(x).max(1); fr = np.lib.stride_tricks.sliding_window_view(np.r_[pk, np.zeros(la)], la + 1).max(1); pr = np.minimum(1, c / np.maximum(fr, 1e-9)); g = np.empty(len(x)); s = 1.; r = np.exp(-1 / (.09 * SR))
    for k in range(len(x)): s = pr[k] if pr[k] < s else pr[k] + (s - pr[k]) * r; g[k] = s
    j = np.hanning(la + 2)[1:-1]; j /= j.sum(); sm = np.convolve(np.r_[np.full(la - 1, g[0]), g], j, 'valid')[:len(x)]; return np.clip(x * np.minimum(sm, 1)[:, None], -c * 1.02, c * 1.02), 20 * np.log10(g.min())


class Mesa:
    def __init__(s, dur): s.T, s.n = dur, int(dur * SR); s.mus, s.sfx = np.zeros((s.n, 2)), np.zeros((s.n, 2)); s.vozes = {}; s.falas = []

    def _poe(s, bus, x, t):
        i = int(round(t * SR)); j = max(0, -i); i = max(0, i); n = min(len(x) - j, s.n - i)
        if n > 0: bus[i:i + n] += x[j:j + n]

    def voz(s, p, a, b, em, trilha='principal', tempo=1., sala=0., nivel=-20, ganho=0., fi=.02, fo=.06, hp=85):
        """trecho [a, b] do arquivo entra em `em`. Nivelada, comprimida e com fades que não comem a última sílaba. Devolve o fim"""
        x = ler(p, a, b - a, 1); x = estica(fade(x, fi, fo), tempo); x = comprime(_filtro(x, hp, 'high', 3)); x = x * db(nivel + ganho - nivel_fala(x)); fim = em + len(x) / SR
        if sala: x = ambiente(x, sala)
        s._poe(s.vozes.setdefault(trilha, np.zeros((s.n, 1))), x, em); s.falas.append((round(em, 3), round(fim, 3), trilha)); return fim

    def cama(s, p, a, b, src=0., lufs=-22.5, fi=.05, fo=.5):
        """música de a até b na timeline, começando em `src` do arquivo"""
        x = ler(p, src, b - a + .1)[:int((b - a) * SR)]; x *= db(lufs - loudness(x)); s._poe(s.mus, fade(x, fi, fo), a)

    def passeio(s, a, b, g, ra=.12, rb=.25):
        """sobe ou desce a música entre a e b (dB). -7 antes de um grito deixa o grito maior"""
        t = np.arange(s.n) / SR; k = np.clip((t - a) / ra, 0, 1) * np.clip((b - t) / rb + 1, 0, 1); s.mus *= db(g * k)[:, None]

    def abafa(s, a, b, corte=420):
        """música debaixo d'água: lembrança, tontura. Melhor do que parar a música"""
        lo = sosfiltfilt(butter(2, corte, 'low', fs=SR, output='sos'), s.mus, axis=0) * 1.5; t = np.arange(s.n) / SR; k = (np.clip((t - a) / .05, 0, 1) * np.clip((b - t) / .02 + 1, 0, 1))[:, None]; s.mus = s.mus * (1 - k) + lo * k

    def fx(s, p, t, nivel, encosta='inicio', tom=1., dur=None, pan=0., fo=.06, grave=None, agudo=None):
        """nivel = RMS do trecho de 10 ms mais forte (dBFS). encosta='inicio': o ataque cai no instante; 'pico': o auge cai no instante (whoosh no corte)"""
        x = ler(p, tom=tom); e = env(x); k = (np.where(e > e.max() * .12)[0][0] if encosta == 'inicio' else e.argmax()) * 480; off = 0
        if encosta == 'inicio': x = x[max(0, k - 96):]
        else: off = k / SR
        if dur: x = x[:int((dur + off) * SR)]
        if grave: x = _filtro(x, grave, 'low')
        if agudo: x = _filtro(x, agudo, 'high')
        s.cru(fade(x, 0, min(fo, len(x) / SR)), t - off, nivel, pan)

    def cru(s, x, t, nivel, pan=0.):
        """som sintetizado (array mono ou estéreo)"""
        x = np.atleast_2d(x.T).T; x = np.repeat(x, 2, 1) if x.shape[1] == 1 else x.copy(); x *= db(nivel - 20 * np.log10(env(x).max() + 1e-9)); x[:, 0] *= np.sqrt(1 - pan); x[:, 1] *= np.sqrt(1 + pan); s._poe(s.sfx, x, t)

    def mixa(s, out, ganho_voz=2.6, baixa_musica=-5.5, baixa_sfx=-2., teto=-1.2, stems=True):
        import soundfile as sf
        vo = sum(s.vozes.values(), np.zeros((s.n, 1))) * db(ganho_voz); h = 480; n = s.n // h; at = 20 * np.log10(env(vo) + 1e-9) > -38; g = np.zeros(n); q = 0
        for k in range(n): a = float(at[min(n - 1, k + 6)]); q += (a - q) * (.16 if a > q else .035); g[k] = q                     # abaixa 60 ms antes da voz, volta devagar
        dk = np.interp(np.arange(s.n), np.arange(n) * h, g)[:, None]; mu, fx = s.mus * db(baixa_musica * dk), s.sfx * db(baixa_sfx * dk); x, red = limita(np.repeat(vo, 2, 1) + mu + fx, teto); os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); sf.write(out, x, SR, subtype='PCM_24')
        if stems:
            for nm, b in (('voz', vo), ('musica', mu), ('sfx', fx)): sf.write(f'{os.path.splitext(out)[0]}_{nm}.wav', b, SR, subtype='PCM_24')
        r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', out, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr.split('Summary:')[-1]; v = [l.split()[1] for l in r.splitlines() if l.strip().startswith(('I:', 'Peak:'))]
        F = sorted(s.falas); vaos = [(a[1], b[0]) for a, b in zip(F, F[1:]) if b[0] - a[1] > .30]
        print(f'{out}: {v[0]} LUFS, pico real {v[1]} dBTP, limitador segurou {red:.1f} dB | vãos sem fala > 0,30 s: {vaos}'); return x
