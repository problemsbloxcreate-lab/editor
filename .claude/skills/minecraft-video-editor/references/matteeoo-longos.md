# Matteeoo: vídeos longos com a técnica de composição (12/12/2026)

O Matheus quer nos vídeos do Matteeoo a mesma qualidade do trecho que aprovou como a melhor edição de Minecraft. A técnica está em
`composicao-e-graficos.md`. Aqui está só o que muda por ser o Matteeoo. Shorts: skill `shorts-matteeoo`.

## Identidade (nada de outro canal entra)
- Público de 13 a 17 anos: humor seco, não infantil. Voz sempre real.
- Legenda: Fredoka One branca, caixa normal, traço marrom `#774300`, sem cor por personagem. Palavra por palavra só nos ~5
  primeiros segundos (centro em 0,842 da altura). Não legendar o vídeo inteiro.
- Textos de HUD e contadores: Minecraftia. **Letreiro vermelho com contorno laranja é proibido.**
- Poucos memes e nunca na frente do rosto. Figura de reação desenhada não é linguagem do canal: use close no rosto da skin,
  punch-in e som.
- Cores e marca: skill `black-studios-empresa`, `clientes/matteeoo/`.

`legenda.json`: `{"traco": 16, "cor_traco": "#774300", "canto": "round", "maiusculas": false, "y": 0.842, "entrada": "pop"}`,
falante `{"cor": "#FFFFFF", "sombra": "#2b1800"}`.

## O que aplicar
1. **Gancho (0 a 40 s):** takes do futuro, cinemáticas do mod e 2 a 4 gráficos compostos ligados à mecânica do vídeo. É onde o
   trabalho de composição rende mais.
2. **Motivo do vídeo:** escolha UM elemento da premissa (água, gelo, vazio) e faça evoluir: borda da tela, objeto 3D, HUD, clímax.
   Para outro elemento que não gelo, use `geada.py` como modelo de estrutura (mapas fixos, quantidade L, versão em camada).
3. **HUD citado:** mergulho no coração, fome ou item na palavra.
4. **Dois jogadores:** POV alternado segue valendo. Quem fala ou age decide o ângulo, com "chegada" no primeiro quadro e deriva.
5. **Objeto 3D** para o item ou objetivo do vídeo, reaparecendo mais forte a cada marco.
6. **Miolo (depois de ~40 s):** câmera viva em todo plano; gráfico composto só em marco, morte, virada e clímax (cerca de 1 por minuto).
7. **Cinemática do CineCam** continua para cena com ação. Composição não a substitui.

## Entrega
Sempre montado no Premiere, editável: overlays com alfa nas faixas de cima e trechos compostos só de vídeo sobre o original. Ele já
pediu para não renderizar o vídeo inteiro. Painel de direção, menus e telas proibidas nunca aparecem (POV ALTERNADO no SKILL.md);
passe um print de cada tela em `conferir.py --proibido`.

## Tela final
A `endcard_veja_mais_videos.mp4` e o promo são do canal Problems: não entram em vídeo do Matteeoo. Sem arte própria, o vídeo termina na última fala com a
música saindo em ~1,5 s.
