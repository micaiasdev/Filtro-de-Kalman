# Resultados e Discussão (rascunho da Pessoa A)

Configuração comum, salvo indicação: modelo de velocidade constante (CV), σd = 800 px/s²,
σm = 2 px, max-dark = 30 quadros, largura de processamento 960 px, vídeos a 60 fps.
Escolha desses valores: `relatorio/fundamentacao.md` (§8 e §9).

## Referência manual (anotação da Pessoa B)

Reprodução: `python src/experimentos.py anotacao` (depois do `oclusao`). Tabelas em
`output/experimentos/anotacao/`; figuras em `relatorio/figuras/anotacao_*.png`.

### O que foi anotado
A Pessoa B clicou na bola com o `src/annotate.py`, quadro a quadro ou a cada 2 ou 3 quadros,
marcando "não visível" e os eventos de quique (`k`) e rede (`r`):

| Vídeo | Quadros | Passo | Anotados | Bola visível | Quiques | Rede |
|---|---|---|---|---|---|---|
| V03, rolando | 180–330 | 1 | 151 | 151 | — | 1 (q269) |
| V02 take2, quiques | 0–950 | 2 | 434 | 405 | 35 | — |
| V04 take2, pontos | 0–600 e 11000–11507 (2 jogadas) | 3 | 370 | 345 | 13 | 1 |

A rede do V03 explica a parada brusca da bola no q~268: ela rola até bater na rede.

### A anotação também erra
A anotação é uma medição feita à mão, com erro próprio. Se o erro do clique e o do rastreador são
independentes, os quadrados se somam:

    erro medido² = erro real² + erro do clique²

Com o clique errando ~1,3 px, um erro real de 20 px aparece como 20,04 px (a anotação não
atrapalha), mas um erro real de 0,5 px aparece como ~1,4 px (o clique domina). Por isso a
anotação foi conferida antes de ser usada como "verdade", sempre contra o detector, que no V03
erra só 0,1 a 0,2 px (`fundamentacao.md` §8):

- **Mesmo quadro.** O `annotate.py` pula direto para cada quadro (busca no vídeo), enquanto o
  `track.py` lê em sequência; num vídeo de celular a busca pode cair noutro quadro. Deslocando a
  anotação de −3 a +3 quadros, a diferença mediana para o detector é mínima no deslocamento 0 nos
  três vídeos. No V04, por exemplo: 29,6 / 20,2 / 10,7 / **1,3** / 9,4 / 19,3 / 28,5 px. Um
  quadro de defasagem já daria um erro do tamanho do deslocamento da bola em um quadro.
- **Vídeo certo.** A anotação do V04 é do `V04_pontos_take2_60fps.MOV`; contra o `take2(1)`, nada
  bate (~200 px).
- **Precisão** (largura 960; pares anotação–detector a até 5 px):

| Vídeo | Pares | Diferença mediana | RMS | p95 | Viés (x, y) | Diâmetro da bola |
|---|---|---|---|---|---|---|
| V03 | 151 | 1,22 px | 1,28 px | 1,83 px | −0,68, +0,23 px | 9,6 px |
| V02 | 380 | 1,16 px | 1,49 px | 2,59 px | −0,28, +0,66 px | 7,5 px |
| V04 | 330 | 1,31 px | 1,76 px | 3,49 px | −0,22, +0,63 px | 9,4 px |

  - A diferença é de ~1/8 do diâmetro da bola.
  - De um quadro para o outro (V03, q180–267, pela segunda diferença, como no Σm), o clique treme
    0,77 px em x e 0,42 px em y; o detector, 0,11 e 0,10 px. Parte do tremor vem da ferramenta: a
    janela mostra o vídeo a 83%, então os cliques caem numa grade de 1,2 px da imagem original
    (0,6 px a 960).
  - O clique fica, em média, ~0,6 px abaixo do centroide do detector no V02 e no V04.
    Provavelmente a parte de baixo da bola, na sombra, sai da máscara HSV e puxa o centroide para
    cima.
- **Anotações erradas e ambíguas.** Os quadros em que a anotação discorda do detector ou do
  rastreador (bola visível com o candidato mais perto a mais de 5 px, ou bola marcada invisível
  enquanto alguma trilha mede algo) foram conferidos na imagem (`suspeitas_*.png`):
  - **16 erros** (1,7% dos 955 quadros): no V02, q532–552, os cliques estão de 25 a 117 px da
    bola, sobre a mesa vazia (o mesmo ponto repetido 9 vezes), e q554–558 foram marcados
    invisíveis com a bola à vista; no V04, q11114 e q11495 têm a bola à vista no ar, borrada, e
    foram marcados invisíveis;
  - **11 ambíguos** no V04: a bola na raquete (q327), na mão (q591–597, q11000–11012) ou saindo
    do quadro (q11321–11324), marcada invisível, mas em parte visível para o detector;
  - 3 quadros do V04 (q11126, 11294, 11297) parecem suspeitos, mas estão certos: com a bola
    borrada, o clique numa ponta do rastro fica a 5–10 px do centroide da mancha.

  Os 27 quadros errados ou ambíguos ficam fora das métricas abaixo (lista no código:
  `ANOT_ERRADA` e `ANOT_AMBIGUA`).

**Conclusão:** a referência manual é boa para medir erros a partir de ~3 px (predição no escuro,
associação, trocas de trilha). Para diferenças abaixo de 1 px, como o efeito do filtro na bola
rolando do V03, o detector com uma curva suave continua sendo a melhor referência.

### O experimento (iii) contra a referência manual
Nos quadros só com predição de cada caso, o erro da estimativa contra a anotação e contra o
detector (a referência usada no (iii)):

| Caso | Quadros | Erro médio: anotação × detector | Erro máx.: anotação × detector | Maior diferença |
|---|---|---|---|---|
| V03, 10 | 10 | 4,3 × 3,4 px | 5,9 × 3,8 px | 3,0 px |
| V03, 20 | 20 | 4,3 × 4,2 px | 9,3 × 9,7 px | 3,0 px |
| V03, 30 | 30 | 8,2 × 8,3 px | 21,6 × 23,2 px | 3,0 px |
| V03, 45 (max-dark 30) | 30 | 8,8 × 8,9 px | 23,8 × 25,3 px | 3,0 px |
| V03, 45 (max-dark 60) | 45 | 19,2 × 19,4 px | 54,1 × 54,5 px | 3,0 px |
| V03, bola para atrás do anteparo | 30 | 9,7 × 9,6 px | 29,2 × 30,2 px | 1,7 px |
| V02, 4 na subida | 4 | 7,0 × 7,5 px | 15,6 × 16,4 px | 1,8 px |
| V02, 8 no ápice | 7 | 18,4 × 18,4 px | 41,3 × 41,6 px | 1,8 px |
| V02, 12 no ápice | 9 | 27,6 × 27,6 px | 71,1 × 71,0 px | 1,8 px |
| V02, 16 no ápice | 11 | 38,8 × 38,6 px | 106,5 × 104,8 px | 1,8 px |
| V02, quique escondido | 5 | 22,2 × 22,6 px | 56,9 × 58,2 px | 2,0 px |

(Aqui entram todos os quadros no escuro do trecho, inclusive os depois do reaparecimento, e no
V02 só os quadros anotados, um a cada 2; por isso os valores não são os da tabela do (iii).)
As médias coincidem com diferença de até 1 px, e a maior diferença num quadro é de 3 px.
**As conclusões do (iii) não mudam.**

### O rastreador contra a anotação
Cada quadro anotado vira uma categoria. Com a bola visível:
- **a trilha mediu a bola:** a medição associada está a até 10 px (~1 diâmetro) do clique;
- **a trilha mediu outro objeto;**
- **no escuro, o detector viu a bola:** o detector tinha a bola, mas ela estava fora da região de
  busca. Falha do modelo de movimento, não do detector;
- **no escuro, o detector não viu a bola:** oclusão, borrão forte ou saída do quadro;
- **sem trilha confirmada.**

Com a bola invisível, a trilha mediu algo (falso positivo) ou não. Além disso, para cada
`nova_trilha`, conferimos se a trilha nova nasceu na bola: o ponto que a confirmou é a mancha do
detector mais perto da posição anotada (interpolada entre os quadros anotados vizinhos), a até
2 diâmetros dela.

| σm = 2 | V03 | V02 | V04 |
|---|---|---|---|
| Quadros com a bola visível | 151 | 394 | 345 |
| A trilha mediu a bola | 151 (100%) | 344 (87%) | 253 (73%) |
| A trilha mediu outro objeto | 0 | 0 | 0 |
| No escuro, o detector viu a bola | 0 | 32 (8%) | **79 (23%)** |
| No escuro, o detector não viu a bola | 0 | 11 (3%) | 12 (3%) |
| Sem trilha confirmada | 0 | 7 (2%) | 1 |
| Bola invisível e a trilha mediu algo | — | 0 de 26 | 0 de 12 |
| Trilhas novas nascidas na bola | — | 25 de 25 | 64 de 64 |

![](figuras/anotacao_categorias.png)

### σm contra a anotação
O σm entra em dois lugares do filtro:
- **no ganho:** K = Σ⁻·Mᵀ·(M·Σ⁻·Mᵀ + Σm)⁻¹. Com σm maior, o filtro confia mais na predição do
  CV, que atrasa quando a bola acelera (o δv do experimento (iii));
- **na região de busca:** Σr = M·Σ⁻·Mᵀ + Σm. Com σm maior, a elipse cresce e alcança a bola
  depois de um quique ou de uma rebatida. Com a bola medida a cada quadro, o raio da busca é de
  4, 8, 14 e 27 px para σm = 1, 2, 4 e 8.

Rodando o `track.py` com σm = 1, 2, 4 e 8 (erro da estimativa nos quadros em que os quatro
mediram a bola, com a trilha já estabelecida):

| σm | V04: mediu a bola | V04: erro da estimativa (mediana / p90) | V02: mediu a bola | V02: erro da estimativa (mediana / p90) |
|---|---|---|---|---|
| 1 | 212 (61%) | 1,87 / 3,36 px | 329 (84%) | 1,66 / 3,15 px |
| **2** | **253 (73%)** | **2,43 / 5,04 px** | **344 (87%)** | **1,93 / 4,72 px** |
| 4 | 272 (79%) | 3,41 / 7,76 px | 362 (92%) | 1,86 / 8,33 px |
| 8 | 292 (85%) | 4,77 / 16,10 px | 369 (94%) | 1,80 / 14,55 px |
| *medição crua do detector* | | *1,19 / 2,21 px* | | *1,07 / 2,08 px* |

(121 quadros comuns no V04 e 267 no V02.) Com nenhum σm a trilha mediu outro objeto ou mediu algo
com a bola invisível, e todas as trilhas novas nasceram na bola. No V03, todos os σm medem os 151
quadros, e o erro da estimativa (1,17 a 1,58 px) fica no nível do erro do clique.

![](figuras/anotacao_sigma_m.png)

### Quiques e rede anotados × quebras da trilha
Uma "quebra" é uma `nova_trilha` (σm = 2). Um evento "tem quebra" se há uma entre 3 quadros antes
e 4 depois dele:

| Vídeo | Quiques | Rede | Eventos com quebra | Quebras nos trechos anotados | Quebras longe (> 4 quadros) de um evento |
|---|---|---|---|---|---|
| V02 | 35 | — | 14 de 35 | 25 | 10 |
| V04 | 13 | 1 | 8 de 14 | 64 | 55 |
| V03 | — | 1 | 0 de 1 | 0 | 0 |

- **V02:** os quiques altos, do começo de cada sequência, quebram a trilha (2 a 3 quadros no
  escuro e uma trilha nova). Os baixos, no fim de cada sequência, não quebram. Das 10 quebras
  longe de um quique anotado, 5 são quebras de um quique que só se completam 5 a 6 quadros depois
  dele, 4 são perto do ápice dos voos e 1 é na queda logo depois de soltar a bola.
- **V04:** a rede e 7 dos 9 quiques da segunda jogada quebram a trilha. Os 4 quiques pequenos
  depois da rede, no fim da primeira jogada, não quebram, e 2 quiques caem num trecho em que a
  trilha já estava no escuro. As 55 quebras longe de um evento são, em boa parte, rebatidas, que
  não foram anotadas (o `annotate.py` só marca quique e rede).

### Discussão
1. **A troca de trilha funciona.** As 89 trilhas novas dos trechos anotados do V02 e do V04
   (σm = 2) nasceram na bola, e em nenhum quadro a trilha mediu outro objeto ou mediu algo com a
   bola invisível. A
   "trilha fantasma" corrigida na Fase 1 não volta, e o gating χ² segura os distratores (mão,
   raquete, pele) nessas jogadas.
2. **No jogo, o gargalo não é o detector, e sim a região de busca depois de uma mudança de
   direção.** No V04, a bola visível ficou sem medição em 92 quadros (27%). Em 79 deles o
   detector tinha a bola, mas ela estava fora da elipse: depois de um quique ou de uma rebatida, a
   predição do CV segue em frente e a bola vai para o outro lado. O detector falhou em só 12
   quadros (3%). Isso confirma, agora com a referência manual, a leitura das falhas naturais no
   (iii): a falha típica é a mudança brusca de direção, não a oclusão.
3. **O filtro não melhora a posição quando a bola é medida.** Nos três vídeos, a medição crua fica
   mais perto da anotação do que a estimativa (no V04, 1,2 contra 2,4 px de mediana com σm = 2).
   O detector erra bem menos do que os 2 px que o filtro supõe, e o modelo CV atrasa quando a
   bola acelera. Aqui o valor do filtro não está em "limpar" a medição, e sim na predição: seguir
   a bola no escuro e decidir qual candidato é a bola.
4. **σm: cobertura × precisão.** O mesmo σm controla o ganho e o tamanho da região de busca. De 2
   para 4, a trilha mede 5,5 pontos percentuais a mais dos quadros com a bola visível no V04 (4,6
   no V02) e não associa nenhum distrator. O receio que fazia preferir 2 a 4
   (`fundamentacao.md` §8) não apareceu. Em troca, a estimativa piora: no V04, a mediana vai de
   2,4 para 3,4 px e o p90 de 5,0 para 7,8 px. Com σm = 8, o p90 chega a 14–16 px. Por ora, o σm
   fica em 2 (`fundamentacao.md` §8): a cobertura a mais compensa um erro do modelo (a mudança de
   direção), que o experimento (ii) ataca direto.
5. **Quebra da trilha não é detector de quique.** Os quiques pequenos não quebram a trilha, e
   ápices e rebatidas quebram. A Fase 5 precisa de um detector próprio (a velocidade vertical
   passa de descendo para subindo, sobre o tampo). A anotação dá 48 quiques e 2 redes para
   validá-lo, com resolução de 2 a 3 quadros.

### Limitações
- Do V04, só 2 jogadas do take2 foram anotadas (~18 s de vídeo). "Nenhum distrator" vale para
  essas jogadas; outros takes têm outras roupas, mãos e fundos.
- A anotação a cada 2 ou 3 quadros limita a resolução no tempo dos eventos (±1 quadro), e a
  posição nos quadros não anotados é interpolada.
- O limite de 10 px para "mediu a bola" é ~1 diâmetro: com a bola borrada, o clique e o centroide
  chegam a 5–10 px de distância. Com 5 px, um quadro borrado a mais contaria como erro.
- No começo do V02, a bola parada na mão entra no fundo que o detector aprende nos 30 primeiros
  quadros, e só é detectada depois que cai (q0–44, parte dos quadros "sem trilha").
- Os 27 quadros errados ou ambíguos estão fora das métricas; quando a Pessoa B os corrigir, os
  números podem mudar um pouco.

## (iii) Oclusão proposital com o anteparo virtual

Reprodução: `python src/experimentos.py oclusao`. Tabelas em `output/experimentos/oclusao/`;
figuras em `relatorio/figuras/oclusao_*.png`.

### Método
- **Oclusão:** como não há regravação, a oclusão física (clipes V05) foi substituída por um
  **anteparo virtual**: um retângulo cinza pintado no quadro antes do detector
  (`track.py --anteparo`). Para o detector e o filtro, o efeito é o mesmo de um objeto na frente
  da bola.
- **Referência:** a posição da bola no mesmo vídeo **sem** o anteparo, dada pelo detector (o
  candidato mais perto da estimativa da rodada sem anteparo). No V03 esse detector erra ~0,2 px
  (`fundamentacao.md` §8), então serve como "verdade". A referência manual da Pessoa B chegou
  depois e confirmou os números (seção "Referência manual", acima).
- **Quadros escondidos:** quadros em que o detector, com o anteparo pintado exatamente como o
  `track.py` pinta, não encontra a bola perto da referência. O tamanho do anteparo é procurado
  automaticamente para esconder o número de quadros desejado.
- **Métricas:**
  - erro da predição em cada quadro escondido, em px e em mm (pela escala local da bola de 40 mm);
  - **quadros recuperados:** quadros escondidos em que a predição ficou a menos de 2 diâmetros
    da bola real;
  - ao reaparecer, a **inovação** (distância entre a bola e a predição) comparada com o **raio da
    região de busca** (χ² 99%);
  - **desfecho:** a bola foi reencontrada pela *mesma trilha*, por uma *trilha nova* ou depois de
    a trilha ser *perdida*; e o **atraso**, em quadros, até reencontrá-la.

### Resultados

| Situação | Caso | Quadros escondidos | Erro médio | Erro máx. | Recuperados | Inovação × raio da busca ao reaparecer | Desfecho | Atraso |
|---|---|---|---|---|---|---|---|---|
| Rolando (V03) | 10 | 10 | 3,4 px | 3,8 px (12 mm) | 10/10 | 3,6 × 23,1 px | mesma trilha | 0 |
| | 20 | 20 | 4,2 px | 9,7 px (33 mm) | 20/20 | 10,6 × 48,5 px | mesma trilha | 0 |
| | 30 | 30 | 8,3 px | 23,2 px (86 mm) | 29/30 | 24,9 × 80,2 px | mesma trilha | 0 |
| | 45 (max-dark 30) | 45 | 9,5 px* | 27,0 px* | 28/45 | — (trilha já perdida) | perdida e readquirida | 2 |
| | 45 (max-dark 60) | 45 | 19,4 px | 54,5 px (216 mm) | 28/45 | 56,4 × 137,0 px | mesma trilha | 0 |
| | bola para atrás do anteparo | 79 | 10,4 px* | 32,3 px* (139 mm) | 24/79 | — | não reapareceu | — |
| Voo (V02) | 4, na subida | 4 | 3,3 px | 6,7 px (34 mm) | 4/4 | 9,9 × 14,3 px | mesma trilha | 0 |
| | 8, no ápice | 8 | 17,7 px | 35,1 px (172 mm) | 4/8 | **41,6 × 19,0 px** | trilha nova | 2 |
| | 12, no ápice | 12 | 27,9 px | 62,3 px (325 mm) | 4/12 | **71,0 × 27,7 px** | trilha nova | 2 |
| | 16, no ápice | 16 | 39,4 px | 94,6 px (489 mm) | 5/16 | **104,8 × 38,7 px** | trilha nova | 2 |
| Quique (V02) | quique escondido | 6 | 11,6 px | 30,3 px (149 mm) | 4/6 | **44,4 × 15,2 px** | trilha nova | 2 |

\* Só nos quadros em que a trilha ainda existia (até o max-dark).

No ápice do voo não dá para esconder menos de 8 quadros com um anteparo que cubra a bola inteira:
ali a bola quase não se move. Por isso o caso curto (4 quadros) foi posto na subida.

![](figuras/oclusao_erro_v03_rolando.png)
![](figuras/oclusao_erro_v02_voo.png)

### Por que o erro cresce: decomposição
Durante a oclusão, a predição do CV é uma reta: p̂(t) = p̂₀ + v̂₀·t. A bola real segue, em trechos
curtos, p(t) = p₀ + v₀·t + ½·a·t². A diferença tem três termos:

    erro(t) = e0 + δv·t − ½·a·t²

- **e0:** erro de posição no último quadro medido;
- **δv:** erro da velocidade estimada nesse quadro;
- **½·a·t²:** a aceleração que o modelo CV não representa (desaceleração no V03, gravidade no V02).

Ajustando uma parábola à referência para obter p₀, v₀ e a, a fórmula prevê a inovação medida
ao reaparecer com diferença de no máximo 0,5 px:

| Caso | t até reaparecer | δv | a | termo e0 | termo δv·t | termo ½·a·t² | Previsto | Medido |
|---|---|---|---|---|---|---|---|---|
| V03, 10 | 183 ms | 22 px/s | 276 px/s² | 2,5 | 4,0 | 4,6 | 3,6 px | 3,6 px |
| V03, 20 | 350 ms | 14 px/s | 238 px/s² | 2,0 | 5,0 | 14,6 | 10,7 px | 10,6 px |
| V03, 30 | 517 ms | 11 px/s | 211 px/s² | 2,2 | 5,9 | 28,2 | 24,8 px | 24,9 px |
| V03, 45 (max-dark 60) | 767 ms | 12 px/s | 180 px/s² | 2,1 | 8,8 | 52,8 | 56,9 px | 56,4 px |
| V02, 4 na subida | 83 ms | 47 px/s | 1862 px/s² | 0,7 | 3,9 | 6,5 | 9,7 px | 9,9 px |
| V02, 8 no ápice | 150 ms | 115 px/s | 1975 px/s² | 2,1 | 17,2 | 22,2 | 41,5 px | 41,6 px |
| V02, 12 no ápice | 217 ms | 109 px/s | 1930 px/s² | 1,6 | 23,6 | 45,3 | 70,5 px | 71,0 px |
| V02, 16 no ápice | 283 ms | 95 px/s | 1909 px/s² | 1,1 | 26,9 | 76,6 | 104,5 px | 104,8 px |

(O "previsto" é o módulo da soma vetorial, por isso não é a soma das colunas: no V03 os termos
apontam em direções um pouco diferentes; no V02 estão quase alinhados.)

O δv **não é ruído**: um filtro CV que segue uma bola acelerada fica, em regime permanente, com
a velocidade atrasada. Simulando o nosso filtro (σd = 800, σm = 2) numa parábola sem ruído com a
gravidade medida no V02 (1881 px/s²), o atraso de regime é de **118 px/s** na velocidade e
3,7 px na posição. É o mesmo valor medido no voo (95 a 115 px/s). No V03, a desaceleração é
~8 vezes menor, e o atraso também (11 a 22 px/s): **o atraso é proporcional à aceleração**.

### Falhas naturais de medição nos V04 (sem anteparo)
Trechos "no escuro" nos três takes de pontos (26.064 quadros), por duração e por desfecho:

| Duração (quadros) | Mesma trilha | Trilha nova | Perdida | Total |
|---|---|---|---|---|
| 1–2 | 70 | 729 | 0 | 799 |
| 3–5 | 25 | 41 | 0 | 66 |
| 6–10 | 13 | 46 | 0 | 59 |
| 11–20 | 10 | 65 | 0 | 75 |
| 21–30 | 5 | 38 | 89 | 132 |
| **Total** | **123 (11%)** | **919 (81%)** | **89 (8%)** | **1131** |

Quadros medidos: 35,6% (take1), 45,0% (take2) e 25,7% (take3).

![](figuras/oclusao_v04_falhas_naturais.png)

### Discussão
1. **Bola rolando: quem limita é o max-dark, não o modelo.** Com desaceleração pequena (~200 a
   280 px/s²), o erro cresce devagar e fica sempre bem dentro da região de busca: 25 px contra um
   raio de 80 px aos 30 quadros. A mesma trilha reencontrou a bola em todas as oclusões até o
   max-dark e, com max-dark 60, até na de 45 quadros. A predição, porém, se degrada: só 28 dos 45
   quadros ficaram a menos de 2 diâmetros, e o erro chegou a 54 px (~216 mm). Ou seja, o filtro
   reencontra a bola, mas a posição "chutada" no meio de uma oclusão longa é pouco útil para medir
   algo nela.
2. **Bola em voo: quem limita é o modelo.** No ápice, a trilha não reencontrou a bola nem com
   8 quadros escondidos (a hipótese só com a gravidade dizia 8 a 10). Pela decomposição, metade
   do erro aos 8 quadros vem do **atraso de velocidade** do CV, que já existia antes da oclusão;
   na figura, o erro passa o raio da busca depois de só ~3 a 4 quadros. O caso de 4 quadros na
   subida funcionou porque a trilha era nova (nascida num quique 4 quadros antes) e o atraso
   ainda não tinha se formado (47 px/s). Isso motiva o modelo de **aceleração constante (CA)**,
   que inclui a gravidade no estado: em princípio, elimina tanto o termo ½·a·t² quanto o atraso.
   Comparar CV × CA e os valores de σd é o experimento (ii).
3. **Quique: falha mesmo curto.** No quique a velocidade vertical inverte num único quadro (um
   impulso), o que nenhum dos dois modelos prevê. A predição atravessa a mesa
   (`serie_v02_quique.png`). A bola reapareceu a 44 px da predição contra um raio de 15 px, e uma
   trilha nova a assumiu 2 quadros depois. É o mesmo que acontece **sem** anteparo em todo quique
   do V02 (2 quadros no escuro e uma trilha nova): o anteparo só tornou a falha visível.
4. **Bola que para atrás do anteparo:** o filtro não tem como saber que a bola parou. A predição
   seguiu a ~120 px/s por mais 30 quadros, chegou a 32 px de erro e a trilha foi descartada no
   max-dark. Sem medição, qualquer mudança de velocidade escondida passa despercebida.
5. **No jogo real (V04), a falha típica não é a oclusão longa, e sim a mudança brusca de
   direção.** 71% dos trechos no escuro duram 1 ou 2 quadros, e quase todos eles (729 de 799)
   terminam com uma trilha nova: é a assinatura do item 3 (quiques e rebatidas), em que a região de busca do CV, de ~8 px em
   regime permanente, não alcança a bola que mudou de direção. A mesma trilha só reencontrou a
   bola em 11% dos trechos. Os trechos longos (21 a 30 quadros) terminam na maioria com a trilha
   perdida (89 de 132): a bola saiu de jogo (fim do ponto, fora do quadro). A referência manual
   confirma isso nas 2 jogadas anotadas: em 79 dos 91 quadros no escuro com a bola visível (87%),
   o detector tinha a bola, mas fora da região de busca.
6. **Para o placar (Fase 5):** os mesmos eventos que quebram a trilha (quique, rebatida) são os
   que o placar precisa detectar. Uma trilha nova que nasce perto da anterior, depois de 1 ou
   2 quadros no escuro, é candidata natural a evento.

### Limitações
- A referência é o detector no vídeo sem anteparo. Contra a anotação manual, as médias mudam até
  1 px e o erro num quadro até 3 px (seção "Referência manual"), sem mudar as conclusões.
- Cada caso é uma única oclusão (uma passagem do V03, um voo do V02), sem repetição. Os números
  mostram o comportamento, mas não têm barra de erro.
- Nas bordas do anteparo a bola fica parcialmente coberta, e o centroide da parte visível desloca
  um pouco a última medição antes da oclusão (afeta o e0, ~2 px).
- Nos V04, a separação entre falha da região de busca e falha do detector (oclusão por mão ou
  corpo, borrão, saída do quadro) só existe nas 2 jogadas anotadas, ~18 s dos ~7 min dos três
  takes.
