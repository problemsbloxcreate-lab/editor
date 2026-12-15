# Composição e gráficos por quadro (12/12/2026)

Técnica do trecho que o Matheus chamou de "sua melhor edição de Minecraft da história". Vale para **qualquer canal**; a identidade
(fonte, cores, legenda, figuras, vozes) vem SEMPRE da skill ou da marca do canal, nunca daqui.

Código: `scripts/composicao/` (testado em 1920×1080 60 fps e 1080×1920 30 fps). Cada arquivo traz o uso no topo.

## Índice
1. O que fez diferença · 2. Ordem de trabalho · 3. Medir a referência · 4. Cortes e ângulos · 5. Câmera e zoom ·
6. Inserts · 7. Gráficos · 8. Legenda · 9. Áudio · 10. Entrega (Premiere, MP4, Short) · 11. Regras por canal ·
12. Conferência · 13. Erros já cometidos · 14. Exemplo

## 1. O que fez diferença
- **Medir antes de criar.** Cada corte, fala e zoom da referência foi medido no quadro. Primeiro igualar a estrutura, depois melhorar.
- **Todo efeito nasce da fala ou da cena.** "Meus corações estão congelados": zoom no HUD, corações congelados, coração 3D de gelo.
- **Motivo que evolui.** O gelo fecha a tela, quebra em cacos, vira objeto 3D, explode e volta de leve na lembrança. Repetir o
  mesmo efeito igual cansa; repetir evoluindo conta história.
- **Nada parado e nada tremendo à toa.** Todo plano tem deriva lenta; o movimento forte fica para a palavra forte.
- **Borrão de movimento de verdade** em todo movimento rápido (`nucleo.warp`). É o que separa zoom caro de zoom de aplicativo.
- **Som em tudo que se mexe**, alinhado no quadro.

## 2. Ordem de trabalho
1. Brief e regras do canal. 2. Medir a referência (se houver). 3. Áudio: falas no lugar, sem silêncio morto. 4. Lista de planos
(início, arquivo, segundo do arquivo). 5. Câmera de cada plano. 6. Legenda. 7. Inserts e gráficos. 8. Som e música.
9. `nucleo.folha()` a cada etapa: olhar antes de renderizar. 10. Render em pedaços. 11. Conferência. 12. Entrega.

Direção de motion novo (inventar um gráfico) passa pela skill `motion-design`; este kit é o motor quando o gráfico precisa estar
colado no gameplay (acompanhar a câmera, o HUD ou a cabeça do personagem).

## 3. Medir a referência
`medir_referencia.py`: `cortes` (lista e folha antes/depois), `voz` (de que arquivo e segundo saiu cada fala), `imagem` (arquivo,
segundo, zoom e centro de cada quadro), `zooms` (início, fim e tamanho de cada movimento, a referência contra o meu).
- Separe a voz da música (demucs) antes de `voz`. Nota acima de 0,9 é exata; abaixo de 0,6 não é a mesma tomada.
- Detector de corte confunde clarão e punch-in com corte, e perde corte entre planos parecidos. **Olhe a folha.**
- Não confie em resumo ("cortes de 0,5 s"): uma vez isso estava errado e custou a primeira versão inteira.
- Sem referência: use a gramática do canal e as regras abaixo.

## 4. Cortes e ângulos
- **Quem fala decide o ângulo.** Protagonista: POV dele, com HUD. Outro personagem: câmera de fora nele, sem HUD. Amigo: POV dele.
- Ritmo medido em gameplay falado: **plano de ~3 s em média** (1,4 a 5 s). Punch-in dentro do plano conta como ritmo, não como corte.
- Corte na troca de fala ou no começo da frase nova. A imagem nova pode entrar 2 a 4 quadros antes da voz.
- Corte na mesma câmera só com salto visível de tamanho (≥ 25%) ou tempo; senão parece defeito.
- Voz cortada por **silêncio medido** (`audio.silencios`), com 20 ms de entrada e 50 a 70 ms de cauda. O tempo do Whisper come fim de palavra.
- Vãos sem fala acima de ~0,3 s só com ação na tela.
- Abertura: 8 a 10 s de prévia com 3 ou 4 planos longos (2 a 3 s) e falas inteiras funcionam melhor que rajada de cortes.

## 5. Câmera e zoom
Tempos para 1080p; `t0` = quadro do corte ou da palavra.

| Movimento | Receita | Quando |
|---|---|---|
| Deriva | zoom 1,00 → 1,04 a 1,07 no plano inteiro, `ss` | todo plano calmo |
| Punch-in | ×1,3 a 1,45 em 0,15 a 0,25 s, `eo` p=3, e FICA (+0,03 a 0,07 de deriva) | palavra forte, reação |
| Degraus | 1,45 → 1,82 → 2,58, um por frase, 0,17 a 0,20 s cada | personagem mandando ou ameaçando |
| Abre | 2,40 → 1,00 em 0,60 s, `eio` p=3 | fim da sequência de degraus |
| Chegada | começa 10 a 22% maior e assenta em 0,2 s, `eo` | primeiro quadro de plano novo |
| Mergulho no HUD | até ×3,4 a 5,8 em 0,24 a 0,26 s, `eio` p=4, depois deriva e 0,5° de giro | fala cita vida, fome, item |
| Câmera na mão | `wob`: 13 a 15 px, 0,7°, 2,5 Hz | susto, perseguição (calmo: 4 a 5 px) |
| Tremor | `shake` 24 a 34 px, 0,35 a 0,5 s, uma vez | impacto, aparição |
| Borrão radial | 0,30 → 0 em 0,3 s | acordar, chegar |

- **Enquadre o assunto:** ao aproximar, leve o rosto para ~40% da altura (a legenda ocupa a parte de baixo). Centro de zoom errado
  foi a falha da primeira v2: imagem 130 a 235 px mais baixa que a referência.
- O zoom começa **na** palavra, nem antes. Seis quadros adiantados já se percebem.
- Duas câmeras no mesmo plano: misture as matrizes com `mixM`, não some zooms.
- No fim do plano a câmera ainda se move: nunca parar antes do corte.
- Gráfico preso ao HUD ou ao mundo: desenhe na placa antes do `warp`, ou leve o ponto com `nucleo.ponto(M, x, y)`.

## 6. Inserts
- Entram **na palavra** (±2 quadros), com entrada diferente da anterior, e saem em 0,1 s.
- Objeto citado aparece: dinheiro caindo, aviso de conquista, coração. Tamanho de 30 a 45% da altura, fora do rosto e da legenda.
- Emoção forte: figura de reação (onde o canal permite), linhas de velocidade e tremor juntos. Só uma figura por vez; para trocar,
  use a entrada `troca`.
- Contagem: um por um, 0,07 s entre as entradas e 0,12 s entre as saídas, com o tom do som subindo e descendo.
- Nos primeiros 40 s, algo novo a cada 2 ou 3 s; depois, só com motivo.

## 7. Gráficos
| Efeito | Função | Motivo típico | Overlay com alfa? |
|---|---|---|---|
| Geada que cresce e recua | `Geada.aplica` / `.camada` | frio, congelado, medo | sim (sem refração) |
| Gelo quebrando em cacos | `Geada.cacos` | libertou, acordou | sim |
| Linhas de velocidade | `linhas` | susto, choque | sim |
| Cintilação | `brilho` | item valioso, gelo, metal | sim |
| Clarão | `clarao` | corte forte, lembrança | sim |
| Objeto 3D de textura 16×16 | `blender_voxel.py` + `sequencia` | item ou coração citado | sim |
| Vários objetos que estouram | `estouram` + `em_roda` | "perdi todos" | sim |
| Aviso de conquista | `vanilla.aviso` + `painel_lado` | trabalho, conquista, regra nova | sim |
| Vapor | `vapor` | raiva | sim |
| Interferência | `glitch` | prévia, erro | não |
| Onda de choque | `onda` (`frio=True`) | poder, explosão | não |
| Fundo cinza, assunto em cor | `cor_seletiva` + `mascara_sam.py` | prévia, foco | não |
| Cabeça vermelha e inchada | `cabeca_inchada` | fúria | não |
| Lembrança | `lembranca` + `clarao` + música abafada | flashback | não |
| Memória que flutua | `moldura` + `memoria` + `interrogacoes` | "não lembro" | não |
| HUD trocado | `coracoes_hud` | vida congelada, envenenada | não |

Objeto 3D: 1) entra girando (0,3 s), 2) mostra (~1 s), 3) racha e treme (0,4 s), 4) explode no golpe da fala. Renderize 4 quadros
com 24 amostras e olhe antes do completo (48 amostras). Texturas e sons do jogo vêm da instalação local (`vanilla.py`) e **nunca
entram na skill nem no repositório**.

Misture no máximo 2 efeitos fortes ao mesmo tempo. Se a tela já tem geada e zoom, não ponha linhas.

## 8. Legenda
`legenda.py` desenha em vetor no Chrome e anima. O estilo é do canal (arquivo JSON).
- 1 a 3 palavras, trocando na palavra falada; trecho novo começa no ataque da voz (±2 quadros).
- Ordem das camadas: **sombra, traço, cor**. Confira ampliando uma letra: sombra por cima do traço deixa a letra suja.
- Uma cor por personagem ajuda quando a conversa é rápida.
- Entrada `impulso`: 1º quadro esticado e borrado, 2º quase lá, 3º assenta. `forte` só em grito.

## 9. Áudio
`audio.py` (para MP4 final). **No Premiere continuam valendo os ganhos fixos e regras do canal** (`sfx_levels.py`).
- Voz: −20 dB RMS com porta, passa-alta 85 Hz, compressão 2,6:1. Voz gerada ou seca ganha sala curta (10%); andamento até 1,2×.
- Música nunca some. Troca por cruzamento; a **virada da música cai num corte importante** (escolha o `src` pela conta).
  Rode `audio.buracos()` antes: tema com pausas a cada poucos segundos parece falha.
- Debaixo da voz: música −5,5 dB, efeitos −2 dB, começando 60 ms antes. Antes de um grito, música −5 a −7 dB.
- Lembrança: `abafa` (420 Hz) em vez de parar a música.
- Efeito: ataque no quadro do evento; whoosh com o **pico** no corte. Camadas: gelo = vidro + cristal + grave.
- Mesmo som repetido: varie o tom (escala subindo ou descendo) e o lado.
- Mix final entre −16 e −14 LUFS, pico real ≤ −1 dBTP.

## 10. Entrega
**Premiere (padrão para Problems e vídeos longos).** O corte continua editável; nada disto substitui a sequência.
- Zooms: recrie a curva como quadros-chave no plano (`fx`/`Z()` do `build_edit3.py`), com os números da seção 5.
- Coluna "sim" acima: `N.render(..., alfa=True)` → ProRes 4444, sem áudio, em `brolls` (V3+). Pesa ~80 MB/s em 1080p60: renderize só
  a duração do efeito.
- Coluna "não": **trecho composto**. Renderize só aquele plano (H.264) e ponha como clipe só de vídeo por cima do original, sem
  zoom extra no Premiere. O áudio e o plano original ficam intactos embaixo.
- Marcador com o motivo de cada um, e o `.py` do trecho guardado na pasta do projeto para refazer.

**MP4 pronto (teste de cliente, sem Premiere):** `N.render` em pedaços + `audio.Mesa` + `N.junta`.

**Short com motor Remotion:** overlay com alfa = gráfico `camada`; trecho composto = plano `video`.

Render em pedaços: 3 s cada, para com segurança e continua de onde parou. Corrigir um ponto = apagar só os pedaços dele. Comece
sempre em múltiplo do passo. Sobrou `.lock` de um processo morto: apague. Com pouca RAM, um processo só.

## 11. Regras por canal (a regra do canal vence este arquivo)
- **Problems:** figura PNG e Villager nunca; zoom fica até o corte; poucos efeitos sonoros (~1 a cada 7 s), com ganho da tabela; tudo
  editável. Bons candidatos: objeto 3D citado, aviso de conquista, onda de choque, geada quando o tema pede, lembrança.
- **Matteeoo:** `matteeoo-longos.md` (longos) e a skill `shorts-matteeoo` (Shorts).
- **Canal novo:** pergunte ou meça antes: tem figura de reação? legenda o tempo todo? quantos efeitos por minuto?

## 12. Conferência
`conferir.py video.mp4 --ref ref.mp4 --proibido claquete.png`: preto, congelado, som que some, quadro proibido, cortes e folhas lado
a lado. Depois olhe **todas** as folhas e veja em tamanho real: 1 quadro de cada efeito, 1 de cada legenda nova, o 1º e o último
quadro de cada plano. Eu não ouço: diga ao Matheus o que no som é aposta.

## 13. Erros já cometidos
1. Sombra da legenda pintada sobre o traço. 2. Música parando na abertura animada. 3. Prévia sem fala. 4. Quadros de claquete do
arquivo da intro aparecendo. 5. Voz cortada pelo tempo do Whisper. 6. Cama musical com pausas próprias. 7. Zoom 4 a 6 quadros
adiantado e assunto baixo demais. 8. Aceitar descrição da referência sem olhar quadro a quadro. 9. RAM cheia com render único.
10. Pedaços que não encaixavam por começarem fora do múltiplo.

### Lições da reedição de 15/12/2026 (vídeo de 27 min, 2 POVs, tudo montado no Premiere)
- **Bloco preto ao lado do gráfico só dentro do Premiere:** alfa do `prores_ks` com fatia de 8 blocos. Use `-mbs_per_slice 4` (já está em `nucleo.saida`).
  O ffmpeg lê o arquivo sem defeito, então a conferência tem de ser num trecho exportado pelo Premiere.
- **Brilho suave vira disco de borda dura:** a sequência compõe em cor linear. Desligue: `st=S.getSettings(); st.compositeLinearColor=false; S.setSettings(st)`.
- **Gancho também passa pelo detector de chat.** O take do futuro escolhido depois da varredura tinha "Set own game mode to Spectator" no canto. Rode
  a checagem de chat e de HUD sem corações na tabela FINAL de planos, com a câmera aplicada, e não só no corpo.
- **HUD de criativo** (slot sem corações nem fome) entrega o bastidor mesmo sem menu: feche o quadro até 0,945 da altura.
- **WAV em sequência de 60 qps:** `setInPoint` do item arredonda para 25 qps. Insira e depois grave `clip.inPoint` exato e `clip.end`. Vídeo: use (quadro+0,3)/60.
- **Corte de conteúdo (baú, menu) também parte frase.** Para cada trecho removido, confira as palavras do ASR que cruzam a borda nas DUAS vozes; se cruzar,
  a fala entra inteira por cima da imagem vizinha (J/L-cut) sem mudar a duração. Depois: Potência constante de 8 quadros nas junções novas e 4 nas herdadas.
- **Reconstruir a sequência perde as transições de áudio** da versão anterior: compare `transitions.numItems` das duas.
- **Teto de pico de SFX:** meça no arquivo do efeito, nunca no stem já corrigido (rodar duas vezes desfaz o teto).
- **Limitador pesado:** o volume do clipe vem antes; quem manda no pico é a Amplitude máxima (0,89 ≈ −9,9 dB; 0,931 ≈ −6,2). Com 0,931 a mixagem saiu em −15,9 LUFS e −1,1 dBTP.
- **Objeto 3D sem Blender:** `scripts/composicao/vox.py` desenha item e moldura em cubinhos direto da textura do jogo (Blender passou de 10 s por quadro com pouca memória).
- **Tela final e promo são do canal dono da arte.** Não leve a de um canal para o vídeo de outro.

## 14. Exemplo
```python
import sys; sys.path.insert(0, r'<skill>/scripts/composicao')
import nucleo as N
N.tela(1920, 1080, 60)
import graficos as G, vanilla as V
from geada import Geada
from legenda import Legendas

PLANOS = [(0.0, 'a', 'pov.mp4', 12.20), (2.9, 'b', 'fora.mp4', 3.73)]        # início, nome, arquivo, segundo no arquivo
R, gelo, leg = N.Leitor(), Geada(), Legendas('legenda/'); item = N.img(V.textura('item/diamond'))

def cam(s, t):
    if s == 'a': return N.A(N.lerp(1.0 + .05 * N.ss(t, 0, 2.9), 1.45, N.eo(t, 1.60, 1.82)), (960, 430))   # deriva e punch na palavra
    x = N.wob(t, 3); sh = N.shake(t, 2.9, 28, .45); return N.A(1.06 + .18 * (1 - N.eo(t, 2.9, 3.1)), None, None, x[2] + sh[2], x[0] + sh[0], x[1] + sh[1])

def quadro(n):
    t = n / N.FPS; t0, s, arq, seg = [p for p in PLANOS if N.fr(p[0]) <= n][-1]
    f8 = R.get(arq, seg + t - t0)
    if s == 'a': f8 = gelo.aplica(f8, 1 - N.ss(t, .9, 1.5), t)                # na placa: acompanha a câmera
    g, M = N.warp(f8, lambda u: cam(s, u), t, t0); f = G.gradacao(N.f32(g))
    if s == 'a': gelo.cacos(f, t, .9)                                         # na tela
    else: G.linhas(f, t, 2.9, 4.2, (960, 430)); G.clarao(f, t, 2.9, .6)
    leg.desenha(f, n); return f

if __name__ == '__main__':
    N.folha(quadro, [0, 1, 1.7, 2.92, 3.2, 4], 'folha.jpg')                   # olhe
    N.render(quadro, 'pedacos', 0, N.fr(5)); N.junta('pedacos', 'trecho.mp4', 'mix/final.wav')
```
