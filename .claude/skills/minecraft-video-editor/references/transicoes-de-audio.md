# Transições de áudio e rastreio (regra 22, feedback do Matheus em 17/12/2026)

Pedido dele, válido para TODA edição (qualquer canal): "você costuma cortar áudios muito bruscamente, seja efeito sonoro, música ou voz; seja mais suave, sutil e atencioso".
Onde esta página contrariar as regras antigas de "cama sem fade" e "SFX sem fade", vale esta. O ganho fixo do SFX continua: o que muda é a ponta do som.

## Voz
- O corte sai depois da CAUDA da palavra. Palavra com f, s, t ou "ti" no fim tem um vão de ~0,2 s no meio ("Minecraf-ti"): cortar no vão come o fim. O Whisper transcreve a palavra inteira mesmo cortada, então transcrição NÃO prova que está certo. Prova: `audio.confere_pontas([(arq, entra, sai)])`.
- A voz pode passar por cima do plano seguinte (L-cut). Não cortar a voz só porque a imagem trocou.
- Tirar silêncio: pausa > 0,20 s entre falas em perseguição, briga ou explicação sai, deixando 0,08 a 0,12 s. Vale para os "poucos frames" também. Retirar só onde os dois lados estão abaixo de −44 dB: `confere_emendas(voz, fora)`. Junta com cruzamento curto: `emenda()`.
- Animação terminando NÃO justifica silêncio: acelere a animação para acabar junto com a fala.

## Trecho sem fala (1 s ou mais)
- A música sobe 4 a 6 dB em curva S (~0,4 s) logo que a fala acaba e já voltou ao nível quando a próxima começa: `m.passeio(a, b, 5.5, .4, .6)`.

## Troca de música
- Nunca parar uma e começar outra no mesmo quadro. `m.trilhas([...])`: a que sai perde agudo e volume antes do corte e deixa cauda de sala; a que entra já vem por baixo e o ataque dela cai no corte.
- Virada de cena, de ponto de vista ou de clima pede ANTECIPAÇÃO: riser de 1 a 2 s terminando no corte (`m.sobe(t, 1.6)` + riser da biblioteca com `encosta='pico'`), a música que sai perde o grave (`sobe=1.3`), impacto no corte com a cauda inteira. Na imagem, a câmera acelera para dentro do assunto e a cena nova abre do mesmo movimento. Pode ganhar ~0,5 s de respiro: com preparo não é silêncio.
- Virada leve (mesma cena, outro assunto): cruzamento longo (`antes` .9 a 1.3, `sai` 1.6 a 2.1), sem impacto.
- Parada seca só de propósito (baú vazio, record scratch), com o efeito cobrindo a parada.
- Final: música e efeitos descem juntos em ~0,9 s.

## Efeito sonoro
- Deixar tocar até o fim, por baixo da voz. Não usar `dur` para "limpar": abaixe o nível.
- Som em ciclo (alarme, sirene): terminar no VALE entre um toque e outro, nunca no meio. Se precisar encurtar, cauda ≥ 0,25 s.
- Som que tem subida própria (reveal, whoosh): `encosta='pico'`, a subida vira antecipação.

## No Premiere
- Música em 2 trilhas alternadas com sobreposição e "Potência constante" nas duas pontas (0,5 a 1,5 s); riser e impacto em trilha de SFX. SFX com ganho fixo, sem keyframe; só quem foi encurtado leva "Potência constante" no fim. Voz: cauda inteira + transição curta.

## Indicação na tela (círculo, seta, brilho)
- Ele aprovou o recurso. Sempre RASTREADO: se a câmera do jogador mexe, o desenho acompanha o lugar. `rastro.cena` (parado no mundo, por homografia: o círculo deita junto com o chão) e `rastro.escuro` (personagem). O círculo contorna o objeto inteiro; abra o zoom se não couber. Confira em 6+ quadros do trecho.

## Conferência obrigatória antes de entregar
1. `confere_pontas` e `confere_emendas`. 2. `confere_quedas(musica, sfx, voz)`: na música a lista sai VAZIA (a v1 reprovada tinha 12 quedas secas). 3. Lista de vãos sem fala do `mixa`: cada vão > 0,25 s precisa de um motivo (música subindo, antecipação, zoom). 4. Transcrever a mixagem.
