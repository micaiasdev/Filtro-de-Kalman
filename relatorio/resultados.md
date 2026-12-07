# Resultados e Discussão (rascunho da Pessoa A)

Configuração comum, salvo indicação: modelo de velocidade constante (CV), σd = 800 px/s²,
σm = 2 px, max-dark = 30 quadros, largura de processamento 960 px, vídeos a 60 fps.
Escolha desses valores: `relatorio/fundamentacao.md` (§8 e §9). Era o padrão do `track.py` até o
experimento (ii). Depois dele, o padrão passou a ser o modelo CA com σd = 6000 px/s³ e
max-dark = 20 (Discussão do (ii)). O `experimentos.py` fixa a configuração comum em cada rodada,
então os números abaixo continuam reproduzíveis.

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

## (ii) Ruído de processo: elefante × peixinho-dourado, e CV × CA

Reprodução: `python src/experimentos.py sigma_d` (depois do `oclusao` e do `anotacao`). Tabelas em
`output/experimentos/sigma_d/`; figuras em `relatorio/figuras/sigma_d_*.png`.

### Método
- **O que o σd faz.** Σd = σd²·G·Gᵀ é a variância do que o modelo não explica em um quadro
  (`fundamentacao.md` §5). Ele entra na predição, Σ⁻ = D·Σ·Dᵀ + Σd, e daí no ganho K e na região
  de busca. Com σd pequeno, o filtro confia no modelo (o **elefante**): a estimativa treme pouco,
  mas atrasa quando a bola acelera, e a região de busca é estreita. Com σd grande, o filtro segue
  a medição (o **peixinho-dourado**): copia o ruído, quase não atrasa, e a região de busca é
  larga, inclusive no escuro.
- **Seis configurações**, todas com σm = 2 e max-dark 30: três níveis (teimoso, intermediário e
  nervoso) em cada modelo. No CV, σd é a aceleração não modelada: 100, 800 e 5000 px/s². No CA, a
  gravidade já está no estado e σd é o jerk, a variação da aceleração: 200, 6000 e
  80.000 px/s³. Os valores do CA foram escolhidos para deixar passar para a estimativa o mesmo
  ruído que o CV do mesmo nível (tabela abaixo). Assim, em cada nível, a diferença entre CV e CA
  é só o modelo, com a mesma confiança na medição.
- **Métricas:**
  - **variância:** o tremor de quadro a quadro, std(Δ²)/√6 (o mesmo estimador do σm,
    `fundamentacao.md` §8), da medição e da estimativa, no V03 (bola rolando, q200–267) e nos
    voos do V02;
  - **erro e cobertura** contra a referência manual (V03, V02 e as 2 jogadas do V04 take2), com
    as categorias da seção "Referência manual";
  - **atraso** nos voos livres do V02. Entre dois quiques, a bola só tem a gravidade, então uma
    parábola ajustada ao detector dá a velocidade real. O atraso em quadros é τ = −δv·â/(|a|·dt),
    com δv = velocidade estimada − real e â a direção da aceleração: a velocidade estimada é a
    que a bola tinha τ quadros antes. Entram 9 voos com 20 quadros ou mais e resíduo da parábola
    de até 1,5 px (os voos de verdade ficam entre 0,2 e 0,9 px; os intervalos com a bola na mão,
    acima de 3,6 px, saem por aí);
  - **consistência:** o NIS quadro a quadro (abaixo);
  - **quiques** do V02, separados pela velocidade da bola antes do quique;
  - as **oclusões do (iii)**, refeitas com cada configuração;
  - **retomadas suspeitas** no V04 take2 inteiro: o risco da região de busca larga.

### Teoria: o filtro em regime permanente
Com a bola medida a cada quadro, o filtro converge para um ganho fixo. Simulando o nosso filtro
(σm = 2 px, 60 fps) com a gravidade medida nos voos do V02 (2072 px/s², mediana de 9 voos):

| Configuração | Raio da busca | Busca após 10 quadros no escuro | Ruído que passa (desvio) | Tremor que passa | Atraso sob a gravidade: posição / velocidade / quadros | Inovação sob a gravidade (d²) |
|---|---|---|---|---|---|---|
| CV 100 | 6,6 px | 8,1 px | 34% | 9% | −38,1 px / −397 px/s / 11,5 | 45,0 px (429) |
| CV 800 | 7,7 px | 23,0 px | 54% | 24% | −4,1 px / −130 px/s / 3,8 | 6,6 px (6,7) |
| CV 5000 | 10,9 px | 104,7 px | 77% | 51% | −0,5 px / −44 px/s / 1,3 | 1,5 px (0,2) |
| CA 200 | 6,6 px | 7,9 px | 34% | 9% | 0 | 0 |
| CA 6000 | 7,7 px | 29,8 px | 57% | 25% | 0 | 0 |
| CA 80000 | 10,7 px | 187,1 px | 79% | 50% | 0 | 0 |

- **Ruído e tremor que passam:** bola parada, medida com ruído branco. "Ruído" é o desvio da
  estimativa dividido pelo da medição; "tremor" é a mesma razão para a segunda diferença, a parte
  que muda de um quadro para o outro. O filtro corta mais o tremor que o desvio: alisa as
  variações rápidas e deixa passar as lentas.
- **Atraso:** sob aceleração constante, o CV fica com a velocidade atrasada. Em quadros, o
  atraso não depende da aceleração, só do filtro; em px/s e em px, é proporcional a ela. O CA tem
  a aceleração no estado e não atrasa.
- **Inovação sob a gravidade:** em regime, a bola em voo aparece a essa distância da predição. No
  CV 100, d² = 429, muito acima do limiar de 9,21: **o elefante não consegue seguir uma bola em
  voo**, que sai da região de busca logo no começo. No CV 800, d² = 6,7 cabe no limiar, mas gasta
  quase toda a folga: qualquer perturbação a mais (um quique, uma rebatida) joga a bola para fora.
- **No escuro**, a região de busca do nervoso explode: 105 px (CV 5000) e 187 px (CA 80000)
  depois de 10 quadros. No CA, ela cresce mais rápido do que no CV com o mesmo ruído (30 contra
  23 px no intermediário), porque o erro da aceleração entra na posição com t².

### Variância: o tremor

| Configuração | V03: medição / estimativa | Fração que passa: medida (teoria) | V02: medição / estimativa |
|---|---|---|---|
| CV 100 | 0,109 / 0,015 px | 14% (9%) | 0,22 / 0,08 px |
| CV 800 | 0,109 / 0,028 px | 26% (24%) | 0,25 / 0,11 px |
| CV 5000 | 0,109 / 0,058 px | 53% (51%) | 0,29 / 0,18 px |
| CA 200 | 0,109 / 0,014 px | 13% (9%) | 0,23 / 0,11 px |
| CA 6000 | 0,109 / 0,029 px | 27% (25%) | 0,23 / 0,12 px |
| CA 80000 | 0,109 / 0,056 px | 51% (50%) | 0,29 / 0,17 px |

(66 trios de quadros seguidos no V03; 246 a 326 nos voos do V02, longe dos quiques.)

- No V03, o tremor segue a teoria: o elefante deixa passar ~1/7 do tremor da medição; o nervoso,
  ~1/2. Os teimosos ficam um pouco acima da teoria porque o ruído real não é todo branco: parte
  dele é lenta (luz, compressão), e o filtro não corta variações lentas.
- Em valor absoluto, o efeito é minúsculo: o detector treme 0,11 px, ~1/90 do diâmetro da bola,
  e o elefante tira 0,09 px disso. **Alisar não é o problema deste rastreador.** O que pesa são o
  atraso e a região de busca (abaixo).
- No V02, a medição treme mais (0,22 a 0,29 px: bola menor e mais rápida), e a estimativa fica
  entre 1/3 e 2/3 dela. Ali a segunda diferença também pega a curvatura que sobra da gravidade e
  os desvios do modelo, então o índice é menos limpo.

### Erro e cobertura contra a anotação

| Configuração | V03: mediu a bola (de 151) | V02: mediu a bola (de 394) | V04: mediu a bola (de 345) | Trilhas novas nascidas na bola (V02; V04) |
|---|---|---|---|---|
| CV 100 | 89 | 323 (82%) | 236 (68%) | 38 de 38; 82 de 82 |
| CV 800 | 151 | 344 (87%) | 253 (73%) | 25 de 25; 64 de 64 |
| CV 5000 | 151 | 369 (94%) | 281 (81%) | 8 de 8; 33 de 33 |
| CA 200 | 94 | 343 (87%) | 269 (78%) | 19 de 19; 44 de 44 |
| CA 6000 | 151 | 347 (88%) | 271 (79%) | 19 de 19; 38 de 39* |
| CA 80000 | 151 | 365 (93%) | 281 (81%) | 9 de 9; 33 de 33 |

\* A outra nasceu num quadro com a bola marcada invisível (q11019), sem referência.

Erro contra a anotação (mediana / p90, px), nos quadros em que as seis configurações mediram a
bola com a trilha já estabelecida:

| Vídeo (quadros) | Medição crua | CV 100 | CV 800 | CV 5000 | CA 200 | CA 6000 | CA 80000 |
|---|---|---|---|---|---|---|---|
| V03 (87) | 0,76 / 1,63 | 2,22 / 3,85 | 0,81 / 1,52 | 0,74 / 1,60 | 2,83 / 4,26 | 0,94 / 1,75 | 0,77 / 1,65 |
| V02 (253) | 1,07 / 2,08 | 1,62 / 4,11 | 1,70 / 4,33 | 1,18 / 2,21 | 1,30 / 2,43 | 1,24 / 2,42 | 1,19 / 2,23 |
| V04 (150) | 1,20 / 2,27 | 2,36 / 5,05 | 2,31 / 4,98 | 1,42 / 2,47 | 1,66 / 3,44 | 1,62 / 3,06 | 1,34 / 2,40 |

- **V03:** o CV 100 e o CA 200 perdem a bola quando ela para na rede (q~268), uma parada brusca
  que o elefante não acompanha. Os outros medem os 151 quadros. Nos quadros comuns, os teimosos
  também erram mais (2,2 e 2,8 px): o CV 100 atrasa na desaceleração, e o CA 200 demora a aprender
  a aceleração.
- **A cobertura cresce com o σd,** e nos níveis teimoso e intermediário o CA cobre mais que o CV:
  no V04, 10 e 6 pontos percentuais a mais. No nível nervoso, empatam.
- **Nenhuma configuração fica mais perto da anotação do que a medição crua.** As mais próximas são
  as nervosas (K perto de 1: quase copiam a medição) e as CA (sem atraso). O CV 800, padrão até aqui,
  tem no V04 mais que o dobro do p90 da medição (5,0 contra 2,3 px): é o atraso.
- Nos trechos anotados, nenhuma configuração mediu outro objeto, exceto o CA 80000 num quadro
  (q336), e todas as trilhas novas conferíveis nasceram na bola.

![](figuras/sigma_d_resumo.png)

### Atraso nos voos e consistência

| Configuração | Atraso medido: quadros / δv / posição | Teoria: quadros / δv / posição | Consistência V02 | Consistência V04 |
|---|---|---|---|---|
| CV 100 | 3,8 / −128 px/s / −2,3 px | 11,5 / −397 px/s / −38,1 px | 0,65 | 1,15 |
| CV 800 | 3,8 / −127 px/s / −3,4 px | 3,8 / −130 px/s / −4,1 px | 0,98 | 1,48 |
| CV 5000 | 1,3 / −43 px/s / −0,5 px | 1,3 / −44 px/s / −0,5 px | 0,18 | 0,27 |
| CA 200 | 0,4 / −13 px/s / −0,6 px | 0 | 0,22 | 0,61 |
| CA 6000 | 0,3 / −10 px/s / −0,5 px | 0 | 0,25 | 0,51 |
| CA 80000 | −0,1 / +2 px/s / −0,1 px | 0 | 0,23 | 0,22 |

(111 a 181 quadros dos 9 voos. Consistência: NIS médio / 2, que deve ficar perto de 1.)

- **No CV 800 e no CV 5000, a teoria acerta o atraso:** 3,8 e 1,3 quadros, medidos e previstos.
  É o mesmo atraso que o (iii) encontrou ao esconder a bola no ápice.
- **No CV 100, o atraso medido (3,8) fica bem abaixo do teórico (11,5) por seleção.** Com d² = 429,
  a bola sai da região de busca no começo de cada voo e o filtro nunca chega ao regime. Os quadros
  que entram na conta são de trilhas novas (38 no V02), que ainda não acumularam o atraso.
- **No CA, o atraso some.** O resíduo (0,3 a 0,4 quadro) vem do começo de cada trilha nova, que
  nasce com aceleração zero e leva alguns quadros para aprender a gravidade.
- **Consistência (NIS).** Para cada quadro medido, d² = rᵀ·Σr⁻¹·r, com r = medição − predição. Se o
  filtro declara a incerteza que de fato tem, d² segue uma qui-quadrado com 2 graus de liberdade,
  de média 2 (NIS/2 ≈ 1) e mediana 1,39. Acima de 1, o filtro está confiante demais; abaixo,
  cauteloso demais. (O gating corta os d² acima de 9,21, então um filtro confiante demais parece
  menos do que é.)
  - O CV 800 é consistente no V02 (0,98) e um pouco confiante demais no V04 (1,48): no jogo, os
    quiques e as rebatidas produzem erros que o modelo não espera.
  - O CV 5000 e os três CA ficam entre 0,2 e 0,6: declaram bem mais incerteza do que erram. Sem o
    atraso, o que sobra na inovação é o erro do detector, menor do que os 2 px do σm. No CV 800,
    era o atraso do modelo que "enchia" esse σm. Por isso o σm foi reavaliado com o CA (seção
    "O candidato: CA 6000 com outro σm e outro max-dark", abaixo).

### Quiques

Quiques do V02 que a trilha atravessou medindo (a mesma trilha, sem quadro no escuro), pela
velocidade da bola antes do quique:

| Configuração | ≥ 300 px/s (10 quiques) | 100–300 px/s (11) | < 100 px/s (13) | Resposta (mediana, quadros): ≥ 300 / 100–300 / < 100 |
|---|---|---|---|---|
| CV 100 | 0 | 4 | 11 | 3 / 4 / 10 |
| CV 800 | 0 | 5 | 11 | 3 / 4 / 4 |
| CV 5000 | 0 | 8 | 12 | 2 / 2 / 2 |
| CA 200 | 0 | 4 | 11 | 2 / 4 / 2 |
| CA 6000 | 0 | 4 | 12 | 2 / 4 / 4 |
| CA 80000 | 0 | 7 | 12 | 2 / 3 / 3 |

(34 dos 35 quiques anotados; o q562 não tem anotação suficiente antes dele para a velocidade.
"Resposta": quadros desde o quique até a trilha medir a bola com a velocidade estimada já para
cima.) Quando a trilha não atravessa, a bola fica 1 a 2 quadros no escuro e, nos quiques rápidos,
uma trilha nova a assume quase sempre.

- **O quique é um impulso:** a velocidade vertical inverte num único quadro. A predição continua
  descendo e a bola sobe, então a inovação no primeiro quadro depois do quique é de 1 a 2 vezes
  v·dt (10 a 20 px a 600 px/s), contra um raio de busca de ~8 px nos intermediários (d² ≈ 62 na
  simulação, no CV 800 e no CA 6000).
- **Nenhum dos dois modelos prevê o impulso:** a aceleração do CA é a da gravidade, não a da mesa.
  Só a região de busca maior dos nervosos alcança os quiques médios; os rápidos escapam de todos.
  O custo, em qualquer configuração, é de 2 a 4 quadros até a trilha voltar a seguir a bola.

![](figuras/sigma_d_serie.png)

### As oclusões do (iii) com cada configuração
Desfecho e inovação × raio da busca ao reaparecer (px):

| Caso | CV 100 | CV 800 | CV 5000 | CA 200 | CA 6000 | CA 80000 |
|---|---|---|---|---|---|---|
| V02, 4 na subida | mesma: 10,1 × 12,7 | mesma: 9,9 × 14,3 | mesma: 4,8 × 38,8 | mesma: 7,7 × 24,2 | mesma: 7,6 × 24,6 | mesma: 1,4 × 51,3 |
| V02, 8 no ápice | nova: 56,1 × 11,0 | nova: 41,6 × 19,0 | mesma: 19,1 × 80,4 | mesma: 2,7 × 32,0 | mesma: 1,7 × 34,2 | mesma: 21,0 × 128,0 |
| V02, 12 no ápice | nova: 76,6 × 13,7 | nova: 71,0 × 27,7 | mesma: 43,5 × 131,4 | mesma: 18,2 × 67,5 | mesma: 16,9 × 71,2 | mesma: 31,0 × 261,2 |
| V02, 16 no ápice | nova: 107,0 × 20,6 | nova: 104,8 × 38,7 | mesma: 84,0 × 190,3 | mesma: 64,8 × 130,5 | mesma: 63,7 × 136,1 | mesma: 0,6 × 461,6 |
| V02, quique escondido (6) | nova: 50,7 × 15,3 | nova: 44,4 × 15,2 | mesma: 54,6 × 58,3 | nova: 75,1 × 15,7 | nova: 75,0 × 18,7 | mesma: 67,5 × 81,4 |
| V03, 30 rolando | mesma: 30,7 × 87,5 | mesma: 24,9 × 80,2 | mesma: 34,0 × 446,5 | perdida: 108,3 × 48,3 | mesma: 102,9 × 178,3 | mesma: 342,4 × 1707,1 |

("mesma": a mesma trilha reencontrou a bola; "nova": uma trilha nova a assumiu; "perdida": a
trilha foi descartada e a bola, readquirida depois.)

- **No ápice, o CA reencontra a bola com a mesma trilha nos três casos.** Com 8 quadros
  escondidos, a predição do CA 6000 erra 1,7 px, contra 41,6 px do CV 800: os termos δv·t e
  ½·a·t² da decomposição do (iii) vão a zero. Com 16 quadros, o CA também erra (64 px), mas a
  região de busca dele cresceu junto (136 px).
- **No quique escondido, só os nervosos** (CV 5000 e CA 80000) mantêm a trilha: a região de busca
  deles é maior que o erro do impulso.
- **Na bola rolando, o CA é pior que o CV:** 103 contra 25 px depois de 30 quadros. A desaceleração
  real é pequena (~200 px/s²), e o CV, que supõe aceleração zero, erra pouco. O CA extrapola a
  aceleração estimada, com o erro dela, por t²: um erro de ~800 px/s² vira 100 px em 0,5 s. É o
  dilema **viés × variância**: o modelo mais rico não tem o viés do atraso, mas a extrapolação dele
  é mais ruidosa. O CA 6000 ainda reencontra a bola (raio de 178 px); o CA 200, com raio de 48 px,
  a perde.

![](figuras/sigma_d_oclusao.png)

### O preço da região de busca larga: retomadas no escuro
A referência manual cobre só 2 jogadas do V04, e nelas nenhum distrator apareceu. Para ver o risco
da região de busca larga no vídeo inteiro, contamos as **retomadas**: o primeiro quadro em que a
mesma trilha volta a medir depois de um trecho no escuro. Uma retomada com salto grande (a
inovação, distância entre a medição e a predição) depois de muito tempo no escuro pode ser outro
objeto laranja que caiu na região de busca. As **suspeitas** (salto acima de 30 px, ~3 diâmetros
da bola, depois de pelo menos 4 quadros no escuro) foram conferidas uma a uma na imagem, no V04
take2 inteiro (11.610 quadros, ~3 min):

| Configuração | Retomadas | Depois de ≥ 4 quadros no escuro | Suspeitas | Acima de 60 px | Conferidas: bola / bola na mão / outro objeto | Raio da busca na retomada ÷ raio do regime (mediana) |
|---|---|---|---|---|---|---|
| CV 100 | 65 | 22 | 2 | 0 | — | 2,3 |
| CV 800 | 69 | 25 | 8 | 1 | 7 / 0 / 1 | 1,0 |
| CV 5000 | 129 | 55 | 33 | 18 | 11 / 7 / **15** | 1,0 |
| CA 200 | 84 | 36 | 14 | 7 | — | 5,5 |
| CA 6000 | 86 | 35 | 11 | 6 | 4 / 4 / 3 | 1,7 |
| CA 80000 | 153 | 78 | 59 | 42 | — | 1,0 |

("Outro objeto": cabo de raquete, mão ou madeira, sem a bola à vista. "Bola na mão": ambíguo,
como na anotação. A lista está no código, em `RETOMADA_CONFERIDA`. Os mosaicos usados na
conferência ficam em `output/experimentos/sigma_d/` e não vão para o repositório, porque mostram
os jogadores.)

- **O nervoso paga a cobertura com objetos errados.** O CV 5000, que mede 81% da bola nas jogadas
  anotadas, retomou a trilha em 15 objetos no resto do vídeo, em geral o cabo de madeira da
  raquete ou a mão, depois de 5 a 28 quadros no escuro e com saltos de até 334 px. A região de
  busca dele passa de 100 px em 10 quadros no escuro e chega a 446 px em 30. O CA 80000 é ainda
  pior: 42 saltos acima de 60 px, de até 1578 px, mais que a largura da imagem (a predição saiu do
  quadro). Esses não foram conferidos um a um.
- **O CV 800 errou 1 (q2882, o cabo da raquete), e o CA 6000, 3.**
- **Trilhas jovens têm região de busca maior que a do regime.** Uma trilha recém-confirmada ainda
  carrega a incerteza inicial: velocidade ±300 px/s e, no CA, aceleração ±1000 px/s²
  (`src/kalman.py`). No escuro, essa incerteza entra na posição com t e com t²/2. Em 20 quadros,
  ½·1000·(0,33 s)² = 56 px de desvio só por causa da aceleração inicial, um raio de ~170 px. Por
  isso até o CA 200, cujo raio de regime fica em 16 px depois de 30 quadros, fez 7 retomadas
  acima de 60 px: nelas, o raio era 5,5 vezes o de regime (mediana), e chegou a 25 vezes. No
  CV 800 e no CV 5000, a razão fica em 1: a velocidade inicial é aprendida nas 3 medições da
  confirmação. No V04, as trilhas são quase sempre jovens, porque cada quique ou rebatida cria uma
  trilha nova.

### O candidato: CA 6000 com outro σm e outro max-dark
O CA 6000 é o CA com o mesmo ruído do CV 800, o padrão até aqui. Ficaram duas perguntas:
- O σm = 2, escolhido com o CV 800 (`fundamentacao.md` §8), continua bom sem o atraso?
- O max-dark de 30 quadros foi escolhido pelo raio de busca do CV 800 no fim do escuro (~80 px,
  §9). No CA 6000, o raio chega a esse tamanho em 20 quadros. O max-dark deve acompanhar?

Rodamos o CA 6000 com σm 1 e 4 e com max-dark 20, no V02 e no V04:

| Rodada | Raio da busca: regime / após 20 no escuro | V04: mediu a bola | V04: erro (mediana / p90) | V02: mediu a bola | V02: erro (mediana / p90) | Consistência V02 / V04 | Retomadas suspeitas no V04 (acima de 60 px) |
|---|---|---|---|---|---|---|---|
| **CA 6000 (σm 2, max-dark 30)** | 7,7 / 84,5 px | 271 (79%) | 1,69 / 3,18 px | 347 (88%) | 1,31 / 2,54 px | 0,25 / 0,51 | 11 (6) |
| σm 1 | 4,1 / 72,4 px | 255 (74%) | 1,39 / 2,75 px | 335 (85%) | 1,22 / 2,28 px | 0,33 / 0,61 | 9 (6) |
| σm 4 | 14,7 / 101,7 px | 292 (85%) | 2,90 / 5,43 px | 357 (91%) | 1,60 / 3,48 px | 0,24 / 0,54 | 16 (9) |
| max-dark 20 | 7,7 / 84,5 px | 271 (79%) | 1,69 / 3,18 px | 343 (87%) | 1,31 / 2,54 px | 0,25 / 0,51 | 6 (1) |

(Erro nos 225 quadros do V04 e nos 294 do V02 em que as quatro rodadas mediram a bola; por isso o
erro do CA 6000 difere um pouco do da tabela das seis configurações.)

- **σm: a mesma troca do CV.** O σm controla, ao mesmo tempo, o ganho e o tamanho da região de
  busca. Com σm 1, a estimativa fica mais precisa (p90 de 2,8 contra 3,2 px no V04), mas a trilha
  mede 5 pontos percentuais a menos da bola. Com σm 4, mede 6 pontos a mais, mas o p90 vai a 5,4 px
  e as retomadas suspeitas sobem para 16 (estas não foram conferidas). O σm = 2 continua no meio
  da troca.
- **A consistência não decide o σm aqui.** O NIS fica abaixo de 1 com qualquer σm. As inovações
  têm cauda pesada: são minúsculas na maioria dos quadros (detector preciso, modelo certo) e
  enormes nos quiques e rebatidas. O gating corta justamente a cauda, e nenhuma gaussiana com um
  único σm descreve as duas partes. Com o CV 800, era o atraso do modelo que inflava a inovação
  típica e levava a razão para perto de 1 (`fundamentacao.md` §8).
- **O max-dark 20 tira as retomadas mais longas sem perder cobertura.** Saem as 5 retomadas
  suspeitas que vinham depois de mais de 20 quadros no escuro (2 na bola, 2 na mão e 1 objeto,
  q5397). Sobram 6: 2 na bola, 2 na mão e 2 objetos (q1102, a mão de um jogador, e q2882, o mesmo
  cabo de raquete do CV 800). A cobertura nos trechos anotados não muda no V04 e cai 4 quadros no
  V02. O custo está nas oclusões de 21 a 30 quadros, como a da bola rolando no V03: a trilha é
  descartada, e uma trilha nova reencontra a bola 2 a 3 quadros depois de ela reaparecer (como no
  caso de 45 quadros do (iii)).

### Discussão
1. **Elefante × peixinho-dourado, nos números.**
   - O elefante (CV 100) treme pouco: deixa passar 14% do tremor da medição. Mas não segue uma bola
     em voo: em regime, a inovação sob a gravidade seria de 45 px, contra uma região de busca de
     6,6 px. Ele perde a bola em todo voo e na parada na rede, e mede só 68% da bola no V04.
   - O peixinho-dourado (CV 5000) segue quase tudo: atrasa 1,3 quadro, atravessa 8 dos 11 quiques
     médios e mede 81% da bola no V04. Mas, no escuro, a região de busca dele passa de 100 px em
     10 quadros, e no vídeo inteiro ele retomou a trilha em 15 objetos errados.
   - O intermediário (CV 800) fica no meio: mede 73% da bola e erra 1 objeto, mas atrasa
     3,8 quadros e perde a bola no ápice com 8 quadros escondidos.
2. **O que limita este rastreador não é o ruído, e sim o modelo.** O detector treme 0,1 px, e
   nenhuma configuração fica mais perto da anotação do que a medição crua. O erro da estimativa vem
   do atraso do CV, e a perda da bola vem da região de busca, que não alcança a bola depois de uma
   mudança de movimento. Alisar mais não ajuda; seguir melhor a física, sim.
3. **O CA tira o atraso com o mesmo ruído.** No nível intermediário, contra o CV 800, o CA 6000
   mede 6 pontos percentuais a mais da bola no V04 (79% contra 73%), erra menos (p90 de 3,1 contra
   5,0 px) e reencontra a bola no ápice com a mesma trilha (1,7 px de erro com 8 quadros
   escondidos, contra 41,6 px). É a resposta direta ao (iii): a gravidade e o atraso eram os dois
   termos que derrubavam o CV no voo.
4. **O CA não resolve tudo.** O quique continua sendo um impulso que nenhum dos dois modelos prevê:
   os intermediários atravessam 4 ou 5 dos 11 quiques médios e nenhum rápido. E, quando a aceleração
   real é pequena, o CA extrapola pior: na bola rolando escondida por 30 quadros, erra 103 px,
   contra 25 px do CV.
5. **O preço do CA está no escuro.** A região de busca do CA cresce mais rápido, principalmente nas
   trilhas jovens, que no jogo são a maioria. Com max-dark 20, o raio máximo volta aos ~80 px que a
   §9 da fundamentação aceitou para o CV 800, e as retomadas suspeitas caem para 6, com 2 objetos
   (o CV 800 tem 1). Com números tão pequenos, é na prática o mesmo risco.
6. **O σm continua em 2.** Com o CA, o σm troca precisão por cobertura do mesmo jeito que com o CV,
   e o teste de consistência deixou de servir para escolhê-lo.
7. **Decisão: modelo CA, σd = 6000 px/s³, σm = 2 px, max-dark 20, o novo padrão do `track.py`.**
   Em relação ao padrão anterior (CV 800, max-dark 30): mais cobertura, p90 do erro de 5,0 para
   3,1 px, sem atraso e com a bola reencontrada no ápice, com o mesmo risco de distrator. O custo são
   as oclusões de 21 a 30 quadros, que passam a terminar com uma trilha nova. O CV 800 continua
   disponível com `--model cv`, que já traz σd = 800 e max-dark 30.

### Limitações
- A conferência das retomadas é visual, feita por uma pessoa, num único take (V04 take2, ~3 min).
  Os números de objetos errados são pequenos (1 a 3 nas configurações intermediárias), então
  diferenças de 1 ou 2 não são significativas. A bola na mão fica como ambígua.
- Os quiques são só os do V02 (a bola sozinha, sem rebatida), com 10 a 13 quiques por faixa de
  velocidade.
- Os valores do CA foram casados com os do CV pelo ruído que deixam passar, e valores
  intermediários não foram testados. A inicialização da aceleração (zero, ±1000 px/s²) também não
  foi variada: começar com a gravidade aproximada encurtaria o aprendizado e a região de busca das
  trilhas jovens.
- A teoria de regime supõe aceleração constante e ruído branco. As trilhas jovens não estão em
  regime.
- σm 1 e 4 e max-dark 20 foram rodados só com o CA 6000, no V02 e no V04, e não nas oclusões do
  (iii).

## (i) Trajetória bruta do detector × trajetória filtrada

Reprodução: `python src/experimentos.py trajetoria` (depois do `anotacao`). Tabelas em
`output/experimentos/trajetoria/`; figuras em `relatorio/figuras/trajetoria_*.png`.

### Método
- **As duas trajetórias:**
  - **bruta:** o detector sozinho. Em cada quadro, o centroide do maior componente conectado da
    máscara (a medição definida no enunciado), sem filtro e sem região de busca. Quando o detector
    não acha nada, não há ponto;
  - **filtrada:** a estimativa do rastreador, medindo (estimativa corrigida) ou no escuro (só
    predição, até o max-dark). Usamos os padrões do `track.py` para cada modelo, escolhidos no
    (ii): CA 6000 com max-dark 20 e CV 800 com max-dark 30, os dois com σm = 2.
- **Métricas:**
  - **variância da posição** na bola rolando (V03, q200–267, a mesma janela do tremor do (ii)),
    de três jeitos:
    - o desvio perpendicular à **reta** ajustada à trajetória;
    - o desvio perpendicular à **parábola** ajustada, como no `medir_ruido.py`. A câmera está na
      diagonal e a lente curva a imagem, então a bola que rola em linha reta na mesa faz uma curva
      suave na imagem (`fundamentacao.md` §8);
    - o **tremor**, std(Δ²)/√6, que só vê a parte que muda de um quadro para o outro;
  - **cobertura e erro médio contra a anotação** (V03, V02 e V04), nos quadros com a bola
    visível:
    - quantos quadros cada trajetória tem perto da bola (até 10 px, ~1 diâmetro);
    - os quadros **recuperados** pelo filtro: o detector não achou nada, e a predição caiu na bola;
    - os quadros **perdidos** pelo filtro: o detector achou a bola, mas a região de busca a recusou
      e a predição foi para outro lugar;
    - o erro, separado entre os quadros em que o filtro mede e os em que ele só prediz;
  - o **atraso** do filtro nos voos do V02, pelo método do (ii);
  - no V04 take2 inteiro, sem anotação: quantos quadros têm mais de um candidato e se o maior
    componente é o candidato que a trilha mede.

### O que a teoria prevê
- **O filtro corta o ruído rápido e deixa passar o lento.** Em regime, ele é um filtro linear de
  ganho fixo: a estimativa é uma média ponderada entre a predição do modelo e a medição. O que
  muda de um quadro para o outro (o ruído branco do detector) é cortado. O que muda devagar passa,
  seja movimento real, seja ruído lento (luz, compressão). Pela teoria do (ii), o CV 800 e o
  CA 6000 deixam passar ~1/4 do tremor e ~1/2 do desvio do ruído branco.
- **Por isso, em torno da reta, o desvio não deve mudar.** Ele mede sobretudo a curva real da
  trajetória na imagem, e o filtro deve mantê-la. Em torno da parábola sobra o ruído, com uma parte
  lenta: o desvio deve cair, mas menos que o tremor.
- **Contra a anotação, o filtro não tem como parecer melhor que o detector.** O erro medido soma o
  do clique: erro medido² = erro real² + erro do clique² (seção "Referência manual"). Com o clique
  errando ~1,2 px e o detector ~0,1 a 0,2 px, a trajetória bruta já aparece com ~1,2 px.
- **A predição só acerta onde o modelo vale.** O detector falha justamente onde o movimento muda de
  repente (quique, rebatida, bola na mão, borrão), e é aí que a predição erra.

### Variância da posição na bola rolando (V03)

| Trajetória | Desvio em torno da reta | Desvio em torno da parábola | Tremor, std(Δ²)/√6 |
|---|---|---|---|
| Bruta (detector) | 0,389 px | 0,133 px | 0,108 px |
| Filtrada CV 800 | 0,375 px | 0,093 px | 0,028 px |
| Filtrada CA 6000 | 0,382 px | 0,098 px | 0,029 px |
| Anotação (clique) | 0,684 px | 0,476 px | 0,532 px |

(q200–267: 68 quadros seguidos, com a trilha medindo em todos. O tremor da bruta é o mesmo da
medição no (ii), 0,109 px. A diferença vem do arredondamento do `log.csv` a 0,01 px.)

- **Em torno da reta, nada muda** (de 0,389 para 0,375 e 0,382 px). Esse desvio é a curva real da
  trajetória na imagem, e o filtro a mantém, como deve.
- **Em torno da parábola, o desvio cai 26% a 30%** (de 0,133 para 0,093 e 0,098 px). Já o **tremor
  cai 73% a 74%** (de 0,108 para 0,028 e 0,029 px), perto da teoria do (ii), em que passam 24% e 25%.
  A diferença entre as duas quedas é o ruído lento. Na figura abaixo, à esquerda, a filtrada alisa
  os saltos de um quadro para o outro, mas acompanha as ondulações que duram vários quadros: o
  filtro não tem como separar um ruído lento de um movimento real.
- **Tudo isso fica abaixo de 1 px.** O desvio de 0,13 px da bruta é ~1/70 do diâmetro da bola
  (9,6 px), e o clique da anotação treme 5 vezes mais que o detector (0,53 contra 0,11 px).

![](figuras/trajetoria_residuo.png)

### Atraso nos voos do V02

| Trajetória | Quadros | Atraso: quadros / δv / posição |
|---|---|---|
| Bruta (detector) | — | 0 (o detector não tem memória) |
| Filtrada CV 800 | 160 | 3,8 / −127 px/s / −3,4 px |
| Filtrada CA 6000 | 179 | 0,3 / −10 px/s / −0,5 px |

São os mesmos números do (ii): nos voos, o max-dark não muda nada. Na figura acima, à direita, o
CV vai ficando para trás da parábola nos ~10 quadros depois do quique e se estabiliza a ~3,5 px.
O CA fica ~1 px para trás enquanto aprende a gravidade (a trilha nova nasce com aceleração zero) e
depois acompanha a bruta.

### Cobertura e erro contra a anotação
Quadros com a bola visível. "Perto": até 10 px da anotação. "Recuperados": o detector não achou
nada, e a filtrada está perto da bola. "Perdidos": a bruta está perto da bola, e a filtrada não.

| Vídeo (bola visível) | Trajetória | Com ponto | Perto da bola | Recuperados / perdidos | Pontos medidos com a bola invisível |
|---|---|---|---|---|---|
| V03 (151) | bruta | 151 (100%) | 151 (100%) | — | — |
| | CV 800 | 151 (100%) | 151 (100%) | 0 / 0 | — |
| | CA 6000 | 151 (100%) | 151 (100%) | 0 / 0 | — |
| V02 (394) | bruta | 380 (96%) | 380 (96%) | — | 1 de 26 |
| | CV 800 | 387 (98%) | 363 (92%) | 10 / 27 | 0 de 26 |
| | CA 6000 | 384 (97%) | 353 (90%) | 7 / 34 | 0 de 26 |
| V04 (345) | bruta | 333 (97%) | 333 (97%) | — | 2 de 12 |
| | CV 800 | 344 (100%) | 266 (77%) | 0 / 67 | 0 de 12 |
| | CA 6000 | 339 (98%) | 278 (81%) | 5 / 60 | 0 de 12 |

Erro contra a anotação, média / mediana (quadros):

| Vídeo | Trajetória | Todos os quadros com ponto | Filtro medindo | Filtro no escuro (só predição) |
|---|---|---|---|---|
| V03 | bruta | 1,17 / 1,22 px (151) | — | — |
| | CV 800 | 1,19 / 1,17 px (151) | 1,19 / 1,17 px (151) | — |
| | CA 6000 | 1,31 / 1,26 px (151) | 1,31 / 1,26 px (151) | — |
| V02 | bruta | 1,29 / 1,16 px (380) | — | — |
| | CV 800 | 3,96 / 2,19 px (387) | 2,42 / 1,95 px (344) | 16,3 / 11,6 px (43) |
| | CA 6000 | 4,53 / 1,54 px (384) | 1,54 / 1,39 px (343) | 29,6 / 19,7 px (41) |
| V04 | bruta | 1,55 / 1,32 px (333) | — | — |
| | CV 800 | 41,0 / 3,54 px (344) | 2,77 / 2,61 px (253) | 147 / 46 px (91) |
| | CA 6000 | 31,9 / 2,16 px (339) | 1,97 / 1,77 px (271) | 151 / 55 px (68) |

![](figuras/trajetoria_xy.png)

- **Bola rolando (V03): empate.** As três trajetórias têm a bola nos 151 quadros, e o erro (1,2 a
  1,3 px) é o do clique. Rolando (q200–267), a filtrada CV fica até um pouco mais perto da anotação
  que a bruta (0,76 contra 0,85 px de média). A média maior da filtrada vem da parada brusca na rede
  (q268–289): o filtro passa do ponto por alguns quadros (1,9 px no CV e 2,3 px no CA, contra
  1,6 px da bruta).
- **Voos e quiques (V02) e jogo (V04): a bruta ganha.** Medindo, o CA fica perto da bruta (1,4
  contra 1,2 px de mediana no V02; 1,8 contra 1,3 px no V04). O CV fica mais longe (2,0 e 2,6 px):
  é o atraso. Mas o filtro passa 41 quadros (V02) e 68 (V04) no escuro, a maioria logo depois de um
  quique ou de uma rebatida (no V04, outra parte com a bola na mão ou saindo do quadro). A predição
  segue a direção antiga, a bola vai para outro lado, e a região de busca recusa a bola que o
  detector está vendo. Nesses quadros o erro chega a dezenas
  de pixels (mediana de 20 px no V02 e 55 px no V04, com o CA), e é ele que domina o erro médio da
  filtrada (4,5 e 32 px, contra 1,3 e 1,6 px da bruta). Na figura, no V04, as cruzes seguem em linha
  reta enquanto os pontos da bruta fazem a curva.
- **O filtro perde mais quadros do que recupera.** O detector não acha a bola em 14 quadros do V02 e
  em 12 do V04:
  - no V04, 8 deles caem em rebatidas e quiques e 4 na bola rápida e borrada;
  - no V02, eles caem no começo (a bola parada na mão entra no fundo aprendido), perto da mesa nos
    quiques baixos do fim de cada sequência e no fim do vídeo.

  A predição do CA só cai na bola em 7 (V02) e 5 (V04) deles. Em troca, a região de busca recusa a
  bola em 34 e 60 quadros em que o detector a tinha. O ponto isolado da bruta no q11311 da figura é
  um desses: a própria bola, borrada, na rebatida do jogador da frente.
- **No escuro, o CA erra mais que o CV** (mediana de 20 contra 12 px no V02). Depois do quique, a
  predição do CA continua acelerando para baixo com a gravidade (o termo ½·a·t²), enquanto a bola
  sobe; a do CV segue em linha reta. Em compensação, o CA mede mais quadros (271 contra 253 no V04)
  e erra menos quando mede.
- **Onde o filtro ganha: falsos positivos e escolha do candidato.**
  - Com a bola invisível, a bruta marcou um ponto em 1 dos 26 quadros do V02 e em 2 dos 12 do V04;
    a trilha, em nenhum.
  - No V04 take2 inteiro (11.610 quadros), o detector acha mais de um candidato em 5,6% dos
    quadros. Nos quadros em que a trilha mediu, o maior componente não era o candidato medido em
    0,8% (44 com o CV e 48 com o CA). No q11239 da figura, conferido na imagem, o maior componente
    é o cabo de madeira da raquete do jogador da frente (104 px² contra 89 px² da bola), a ~690 px
    da bola, e a trilha mediu a bola. Os outros quadros não foram conferidos um a um.

### Discussão
1. **O filtro alisa, mas o detector já é preciso.** Na bola rolando, o filtro corta ~3/4 do tremor
   e mantém a curva real, como a teoria prevê. Só que o detector treme 0,1 px, e o que sobra para
   cortar é invisível na imagem e na anotação.
2. **Nos quiques e rebatidas, a trajetória filtrada é pior que a bruta.** A predição não sabe do
   impulso, e a região de busca, derivada dela, recusa a bola. Com o CA, o erro médio da filtrada é
   3,5 vezes o da bruta no V02 e 20 vezes no V04, por causa dos quadros no escuro.
3. **O valor do filtro está onde o detector sozinho não tem resposta:** na oclusão, em que a bruta
   não tem ponto nenhum atrás do anteparo e o filtro mantém a estimativa até reencontrar a bola
   (experimento (iii)), e na escolha entre candidatos, em que a bruta pega o cabo da raquete e a
   trilha não.
4. **Para o placar (Fase 5):** os quiques e as rebatidas são, ao mesmo tempo, os eventos do placar e
   o ponto fraco do filtro. Com a bola medida a cada quadro, a própria trajetória bruta mostra o
   quique (a velocidade vertical inverte sobre a mesa). Tratar esse evento, em vez de deixar a
   trilha seguir no escuro, é o caminho para melhorar as duas coisas.

### Limitações
- A anotação do V04 cobre 2 jogadas, a cada 3 quadros. Os pontos da bruta em outros objetos que caem
  entre quadros anotados, como o do q11239, não entram na cobertura.
- A variância foi medida num único trecho de 68 quadros (V03), o único com a bola rolando limpa.
- Dos quadros do V04 em que o maior componente não era o candidato medido, só o q11239 foi conferido
  na imagem.

## Erro da predição a k quadros

Reprodução: `python src/experimentos.py predicao` (reaproveita as rodadas do `trajetoria`). Tabela em
`output/experimentos/predicao/erro_k.csv`; figura em `relatorio/figuras/predicao_erro_k.png`.

### Método
- **A pergunta**, que o relatório da Opção 01 pede: quanto a predição erra quando o filtro olha k
  quadros à frente só com o modelo, sem medir. É o que acontece numa oclusão de k quadros, e é a base
  da extensão sugerida no enunciado (prever onde a bola vai estar).
- **Partidas:** os quadros t em que a trilha, já estabelecida, mediu a bola (status "medido" em
  t − 1 e em t, com a medição a até 10 px da anotação). CV e CA partem dos mesmos quadros: só entram
  os quadros em que as trilhas dos dois mediram a bola.
- **Predição:** dali, o filtro repete k vezes só a etapa de predição (x⁻ = D·x e Σ⁻ = D·Σ·Dᵀ + Σd),
  como no escuro, para k = 1 a 30 (0,5 s). A posição prevista é comparada com a anotação do quadro
  t + k, com a bola visível.
- **O estado inteiro:** o `log.csv` não guarda a aceleração do CA nem a covariância. Por isso o
  rastreador do `track.py` (`tracker.BallTracker` com o nosso filtro) roda de novo dentro do
  `experimentos.py`, sobre os candidatos do detector em cache. Cada rodada foi conferida contra o
  `log.csv` do `track.py`: o mesmo status nos 13.966 quadros dos três vídeos e a mesma estimativa,
  até o arredondamento do log (0,005 px). A conferência mostrou um detalhe: os vídeos têm 59,96 a
  59,97 fps, e não 60. O `track.py` usa o dt do vídeo, e a rodada daqui também.
- **Configurações:** os padrões do (i), CV 800 (max-dark 30) e CA 6000 (max-dark 20), com σm = 2.
- **Cenários:**
  - **bola rolando** (V03, q180–267, antes de a bola parar na rede);
  - **voo livre** (V02): a partida e o alvo no mesmo voo, entre dois quiques, nos 9 voos do (ii) (os
    que cabem numa parábola);
  - **um quique no caminho** (V02): a partida num desses voos e o alvo depois do quique que o fecha,
    antes do seguinte;
  - **jogo** (V04): todas as partidas. As rebatidas não foram anotadas, então o jogo não é separado
    por evento.

  A partida e o alvo ficam a pelo menos 2 quadros de um quique, porque o quadro anotado do quique
  tem ±1 quadro de incerteza.
- **Métricas, para cada k:**
  - a mediana e o p90 do erro, |predição − anotação|;
  - o raio da região de busca (χ² 99%) depois de k quadros no escuro;
  - a fração das anotações que caem dentro dela, pelo mesmo teste do gating (d² ≤ 9,21). Se a
    covariância declara a incerteza que o filtro de fato tem, essa fração fica perto de 99%.

  Um k com menos de 10 pares (partida, alvo) fica de fora.

### O que a teoria prevê
- **Predizer k quadros é aplicar D k vezes.** Nos nossos modelos, D(dt)^k = D(k·dt): o CV prevê uma
  reta percorrida com velocidade constante, e o CA, uma parábola com aceleração constante.
- **O erro cresce com k, e o termo que domina depende do modelo.** Pela decomposição do (iii), depois
  de t = k·dt segundos o erro é e0 + δv·t + ½·δa·t², em que δa é a aceleração que o modelo erra:
  - **no CV,** δa é a própria aceleração da bola: a gravidade no voo, o atrito na bola rolando. E δv
    é o atraso do CV em regime (−127 px/s nos voos do V02, pelo (i));
  - **no CA,** δa é só o erro da aceleração estimada. Com σd = 6000, nervoso o bastante para seguir os
    quiques, essa estimativa é ruidosa. Logo depois de um quique, ela está errada: o impulso do quique
    parece uma aceleração enorme;
  - **num quique ou numa rebatida,** a velocidade muda de uma vez, e nenhum dos dois modelos prevê
    isso. O erro passa a crescer com |Δv| vezes o tempo depois do evento.
- **A região de busca cresce com k** (§9 da fundamentação): a incerteza da velocidade passa para a
  posição (∝ t), a da aceleração do CA também (∝ t²), e o Σd se acumula. Se o modelo vale e o Σd é
  honesto, ~99% das bolas caem dentro dela.

### Resultados
Erro da predição, mediana (p90), em px. Entre parênteses, junto do cenário, as partidas:

| Cenário (partidas) | Modelo | k = 1 | k = 5 | k = 10 | k = 15 | k = 20 | k = 30 |
|---|---|---|---|---|---|---|---|
| V03, bola rolando (87) | CV 800 | 0,8 (1,9) | 1,6 (6,7) | 4,4 (17) | 8,6 (28) | 15 (45) | 31 (83) |
| | CA 6000 | 0,9 (2,1) | 1,3 (5,7) | 1,9 (13) | 3,1 (27) | 5,5 (44) | 14 (95) |
| V02, voo livre (169) | CV 800 | 6,5 (8,2) | 21 (24) | 51 (64) | 97 (117) | 164 (185) | — |
| | CA 6000 | 2,0 (3,7) | 5,5 (14) | 19 (38) | 51 (83) | 111 (147) | — |
| V02, um quique no caminho (171) | CV 800 | — | — | 24 (68) | 41 (84) | 59 (126) | 120 (227) |
| | CA 6000 | — | — | 68 (126) | 110 (187) | 147 (270) | 188 (445) |
| V04, jogo (580) | CV 800 | 5,2 (8,3) | 21 (42) | 56 (115) | 106 (199) | 167 (282) | 284 (572) |
| | CA 6000 | 2,7 (5,0) | 12 (44) | 42 (141) | 96 (245) | 174 (351) | 348 (746) |

Região de busca depois de k quadros no escuro: raio mediano e fração das anotações dentro dela:

| Cenário (partidas) | Modelo | k = 1 | k = 5 | k = 10 | k = 15 | k = 20 | k = 30 |
|---|---|---|---|---|---|---|---|
| V03, bola rolando (87) | CV 800 | 7,7 px · 100% | 12 px · 100% | 21 px · 95% | 32 px · 93% | 46 px · 90% | 77 px · 88% |
| | CA 6000 | 7,7 px · 100% | 13 px · 100% | 26 px · 100% | 48 px · 100% | 78 px · 100% | 167 px · 100% |
| V02, voo livre (169) | CV 800 | 7,7 px · 83% | 12 px · 7% | 21 px · 0% | 33 px · 0% | 48 px · 0% | — |
| | CA 6000 | 8,3 px · 100% | 18 px · 100% | 48 px · 100% | 100 px · 100% | 195 px · 100% | — |
| V02, um quique no caminho (171) | CV 800 | — | — | 21 px · 44% | 32 px · 40% | 46 px · 41% | 77 px · 27% |
| | CA 6000 | — | — | 26 px · 9% | 48 px · 22% | 80 px · 35% | 213 px · 56% |
| V04, jogo (580) | CV 800 | 7,8 px · 85% | 12 px · 22% | 21 px · 14% | 33 px · 12% | 46 px · 13% | 77 px · 13% |
| | CA 6000 | 8,3 px · 97% | 17 px · 73% | 35 px · 53% | 59 px · 45% | 103 px · 41% | 213 px · 42% |

(Pares por k, iguais nos dois modelos: de 87 a 58 na bola rolando; de 86 a 12 no voo livre, que só
tem 10 pares ou mais até k = 22; de 16 a 67 com um quique no caminho, a partir de k = 6; de 175 a 199
no jogo.)

![](figuras/predicao_erro_k.png)

No voo livre, pela distância entre a partida e o quique que abriu o voo (erro mediano, px):

| Partida | Modelo | k = 1 | k = 5 | k = 10 | k = 15 |
|---|---|---|---|---|---|
| 2 a 7 quadros depois do quique | CV 800 | 3,4 | 16 | 44 | 96 |
| | CA 6000 | 3,1 | 13 | 38 | 77 |
| 8 ou mais quadros depois | CV 800 | 6,8 | 22 | 53 | 109 |
| | CA 6000 | 1,7 | 3,8 | 13 | 26 |

(Pares: 14, 14, 10 e 13 até 7 quadros depois do quique; 72, 55, 38 e 16 depois disso.)

- **Onde o modelo vale, o erro cresce como a teoria prevê.**
  - No voo livre, o erro do CV segue a conta |e0 + δv·t − ½·g·t²| quase exatamente: 21, 51 e
    164 px a 5, 10 e 20 quadros, contra 21, 53 e 161 px da teoria. A conta usa o atraso medido no (i)
    (e0 = −3,4 px, δv = −127 px/s) e g = 2072 px/s², a mediana dos 9 voos. Na figura, a linha
    tracejada cobre a do CV.
  - O CA, que prevê a gravidade, erra 3 a 4 vezes menos até 5 quadros (2,0 contra 6,5 px a 1; 5,5
    contra 21 a 5), 2,7 vezes menos a 10 (19 contra 51) e 1,5 vez menos a 20 (111 contra 164 px).
  - Na bola rolando, o CV erra por não prever o atrito. Com a bola indo de ~430 para ~130 px/s entre
    os quadros 180 e 267 (a ≈ 200 px/s²), ½·a·t² dá ~26 px a 30 quadros, e o erro medido é de 31 px.
    O CA erra 14 px. Mas a cauda do CA é mais pesada: a 30 quadros, o p90 dele é de 95 px, contra
    83 px do CV.
- **A covariância do CA é honesta onde o modelo vale; a do CV, não.**
  - Rolando e no voo livre, 100% das anotações caem dentro da região do CA, em todos os k.
  - A região do CV é estreita demais no voo: 83% das bolas dentro a 1 quadro, 37% a 2, 7% a 5 e
    nenhuma a partir de 10. O Σd do CV não cobre a gravidade. A §9 da fundamentação já dizia que a
    bola no ar sai da região do CV depois de ~3 a 4 quadros; aqui isso foi medido em todos os voos.
  - O teste de consistência do (ii) achou o CV 800 consistente no V02 (NIS/2 = 0,98), mas ele só vê
    os quadros que passaram pelo gating. Contra a anotação, já a 1 quadro, 17% das bolas em voo
    ficam fora da região do CV.
- **Depois de um quique, o CA leva ~8 quadros para reaprender a aceleração.** Partindo a 8 ou mais
  quadros do quique, o CA erra 13 px a 10 quadros; partindo de 2 a 7 quadros depois, 38 px. O CV não
  melhora (53 contra 44 px), porque o atraso dele já está em regime.
- **Nenhum modelo prevê o quique.** Com um quique no caminho, o erro cresce com o tempo depois dele, e
  o CA erra mais que o CV (68 contra 24 px a 10 quadros). Depois do quique, o CA continua prevendo a
  queda, acelerada pela gravidade, enquanto a bola sobe. A reta do CV fica entre as duas, porque
  ignorar a gravidade compensa parte do quique perdido. Não é mérito do CV, é a geometria do quique.
  Nos dois modelos, a bola sai da região de busca na maioria dos casos (a 10 quadros, 44% dentro no
  CV e 9% no CA).
- **No jogo (V04), o CA prevê melhor até ~10 quadros e perde a vantagem depois.**
  - Até 10 quadros, o erro mediano do CA é menor (2,7 contra 5,2 px a 1 quadro; 12 contra 21 a 5;
    42 contra 56 a 10), mas a cauda já é mais pesada (p90 de 44 contra 42 px a 5 quadros). A 15
    quadros, os dois ficam próximos (96 e 106 px), e de 20 em diante o CA erra mais (348 contra
    284 px a 30): quiques e rebatidas entram no caminho, e o CA extrapola a aceleração.
  - Depois de 10 quadros no escuro, a bola cai dentro da região do CA em 53% dos casos, e na do CV em
    14%. Com 20 quadros, o max-dark do CA, em 41% e 13%.

### Discussão
1. **A predição a k quadros vale num horizonte curto.** Com o CA, no voo livre, o erro mediano fica
   abaixo de 1 diâmetro da bola (9,6 px) até ~7 quadros (0,12 s) e em ~2 diâmetros a 10 quadros
   (0,17 s; 19 px, ou 13 px se a partida está a 8 ou mais quadros do quique). Prever mais longe, ou
   através de um quique, exige modelar o quique, isto é, conhecer a mesa (Fase 4).
2. **O CA ganha onde a bola acelera e o modelo vale** (voo e bola rolando), e nesses trechos a
   covariância dele diz a verdade: a região de busca do CA conteve a bola em todas as oclusões sem
   evento no meio que medimos (até 30 quadros rolando e 22 no voo). A do CV, no voo, já perde a
   maioria das bolas com 2 quadros.
3. **O preço do CA aparece depois dos eventos.** Logo depois de um quique, a aceleração estimada fica
   errada por ~8 quadros, e a predição a 10 quadros erra 3 vezes mais. No jogo, isso faz o CA perder
   a vantagem a partir de ~15 quadros.
4. **Para o max-dark e para o placar.** No jogo, com 20 quadros no escuro, menos da metade das bolas
   ainda está dentro da região do CA. Isso confirma o que a §9 da fundamentação e o (i) viram: depois
   de um quique ou de uma rebatida, a bola sai da região de busca, e quem a reencontra é uma trilha
   nova. Para o placar, a predição só ajuda até ~10 quadros e entre eventos: os quiques e as
   rebatidas precisam ser detectados, não previstos.

### Limitações
- A referência é a anotação, com o erro do próprio clique (~0,8 px na bola rolando). Ele só pesa em
  k = 1.
- Os pares (partida, alvo) não são independentes: partidas vizinhas, e uma mesma partida com vários
  k, seguem o mesmo trecho. O número de pares exagera a amostra. No voo livre, são 9 voos, e só os
  mais longos chegam a k = 20.
- No V04, as rebatidas não foram anotadas, então o jogo não foi separado em "com" e "sem" evento no
  caminho.
- Só os padrões (CV 800 e CA 6000). O efeito do Σd na predição a k quadros não foi medido: um CA
  teimoso estimaria melhor a aceleração no voo, mas demoraria mais para se recuperar do quique.
- O opcional do enunciado, prever onde a bola cruza uma linha (a da rede, por exemplo), não foi
  feito.
