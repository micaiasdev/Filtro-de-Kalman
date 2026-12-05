# Fundamentação Teórica (rascunho da Pessoa A)

Notação da aula: **x** estado, **Σ** covariância do estado, **D** matriz de transição,
**M** matriz de medição, **Σd** ruído de processo, **Σm** ruído de medição.
Implementação: `src/kalman.py` (filtro) e `src/tracker.py` (associação e ciclo de vida).

## 1. O problema
O detector HSV entrega, a cada quadro, só a **posição** do centroide de cada mancha laranja.
Essa posição tem ruído, às vezes falta (mão, corpo, anteparo) e às vezes vem errada (pele,
presilha da rede). Queremos uma estimativa suave da posição da bola, uma predição de onde ela
estará no próximo quadro e uma medida de confiança nessa predição. O filtro de Kalman entrega
as três coisas, desde que o movimento e o ruído sejam aproximadamente lineares e gaussianos.

## 2. Vetor de estado
Modelo de partida, **velocidade constante (CV)**:

    x = [px, py, vx, vy]ᵀ        (px, py em pixels; vx, vy em px/s)

- A posição é o que o detector mede.
- A velocidade **não é medida**: o filtro a deduz da sequência de posições. Ela é o que
  permite prever a bola quando não há medição (oclusão) e posicionar a região de busca.
- Coordenadas na resolução de trabalho (960 px de largura). Não convertemos para metros nesta
  etapa: a câmera está na diagonal, e a escala muda ao longo da mesa (a bola de 40 mm tem
  ~6,5 px no fundo e ~15 px na frente). A conversão para a mesa fica para a homografia (Fase 4).

Modelo adotado depois do experimento (ii) (§3), **aceleração constante (CA)**:
x = [px, py, vx, vy, ax, ay]ᵀ. A aceleração também não é medida: o filtro a deduz de como a
velocidade muda de um quadro para o outro.

## 3. Modelo de movimento: D(dt)
Cinemática em um intervalo dt:

    CV:  p_k = p_{k-1} + v_{k-1}·dt                 v_k = v_{k-1}

         D = | 1 0 dt 0  |
             | 0 1 0  dt |
             | 0 0 1  0  |
             | 0 0 0  1  |

    CA:  p_k = p + v·dt + ½·a·dt²    v_k = v + a·dt    a_k = a

O dt é o tempo real entre quadros (1/60 s nos nossos clipes, 1/120 s na base OSAI, irregular na
webcam), e D é recalculada a cada passo.

**Por que começar com velocidade constante.** A 60 fps, dt ≈ 16,7 ms. Nesse intervalo a velocidade da bola
quase não muda, exceto em eventos curtos (quique, rebatida, rede). Tudo o que o modelo não
descreve (gravidade, atrito, quiques) é tratado como **aceleração aleatória não modelada**, que
entra em Σd. O modelo CV tem só 4 estados, converge com poucas medições e reage bem a mudanças
bruscas de direção.

**O que muda no modelo CA.** A gravidade vira um estado (ay ≈ constante), o que descreve melhor a
parábola no ar e deve reduzir o atraso nesse trecho. Em troca:
- são 6 estados a estimar, o que exige mais medições para convergir;
- no quique, a aceleração é um impulso (muda de sinal em um quadro), o que viola o modelo mais
  do que no CV;
- durante a oclusão, a predição extrapola uma aceleração estimada com ruído, e o erro cresce com t².

**Escolha, depois do experimento (ii): modelo CA, σd = 6000 px/s³** (padrão do `track.py`;
`resultados.md`). O CA 6000 deixa passar para a estimativa o mesmo ruído que o CV 800 e tem a mesma
região de busca em regime (~8 px). Com isso, a comparação isola o modelo. O CA não atrasa no ar (o
CV 800 atrasa 3,8 quadros), mede mais quadros com a bola (79% contra 73% no V04), erra menos (p90
de 3,1 contra 5,0 px) e reencontra a bola escondida perto do ápice. Os custos previstos acima
apareceram assim:
- as trilhas jovens, que ainda estão aprendendo a aceleração, têm região de busca maior;
- no quique, os dois modelos atravessam os mesmos 16 dos 34 quiques do V02; nos outros, o CA troca
  de trilha um pouco mais (16 contra 13 trilhas novas);
- no escuro, a região de busca cresce mais rápido, o que pede um max-dark menor (§9), e a bola
  rolando escondida por muito tempo é extrapolada pior (103 contra 25 px em 30 quadros).

O CV continua disponível (`--model cv`, com σd = 800 e max-dark 30). As análises de σm (§8) e de
max-dark (§9) foram feitas com ele e depois conferidas com o CA.

## 4. Modelo de medição: M e Σm
O detector mede só a posição:

    z = M·x + ruído,      M = | 1 0 0 0 |
                              | 0 1 0 0 |

    Σm = σm²·I₂

Supomos que o erro do centroide tem a mesma variância em x e y, é independente entre os eixos e
é independente de um quadro para o outro. σm (em px) é **medido** (ver §8), não chutado.

## 5. Ruído de processo: Σd = G·σ²·Gᵀ
Hipótese: durante cada dt age uma aceleração desconhecida a ~ N(0, σ²), constante no intervalo,
independente em x e y. O efeito dela no estado é

    Δp = ½·a·dt²,   Δv = a·dt    ⇒   G = | ½dt²  0   |
                                         | 0    ½dt² |
                                         | dt    0   |
                                         | 0     dt  |

    Σd = σ²·G·Gᵀ

Assim Σd tem a forma certa (posição e velocidade correlacionadas) e escala corretamente com dt.
No modelo CA o mesmo raciocínio vale para o "jerk" (derivada da aceleração), com
G = [dt³/6, dt²/2, dt]ᵀ por eixo.

**Ordem de grandeza (CV, σ = 800 px/s², a 60 fps).** A cada quadro, a perturbação de 1σ é de
~0,11 px na posição e ~13 px/s na velocidade. Pela escala local da bola, 800 px/s² equivale a
~2 a 5 m/s², abaixo da gravidade (9,8 m/s² ≈ 1600 a 3700 px/s² na imagem). Por isso, no ar, o
modelo CV com σ = 800 deve atrasar um pouco em relação à parábola. O experimento (ii) varia σ.

**Conferido no experimento (ii)** (`resultados.md`). Nos voos do V02, o CV 800 atrasa 3,8 quadros
(−127 px/s), exatamente o que a simulação prevê para a gravidade medida ali (2072 px/s²). No
modelo CA, σ é o jerk, em px/s³. Os valores testados (200, 6000 e 80.000 px/s³) deixam passar
para a estimativa o mesmo ruído que o CV com 100, 800 e 5000 px/s². O CA não atrasa sob a
gravidade, mas o erro da aceleração estimada entra na predição com t², e por isso a região de
busca no escuro cresce mais rápido do que no CV.

**Ordem de grandeza (CA, σ = 6000 px/s³, o padrão).** A cada quadro, a perturbação de 1σ é de
~100 px/s² na aceleração (0,8 px/s na velocidade e 0,005 px na posição). As perturbações de quadros
diferentes são independentes, então em 1 s a aceleração pode mudar ~100·√60 ≈ 770 px/s², cerca de
um terço da gravidade medida no V02. Isso dá folga para a gravidade aparente mudar com a
profundidade, já que a escala da imagem muda ao longo da mesa. Não dá folga para o quique, que
inverte a velocidade num quadro.

## 6. As equações do filtro
**Predição** (sempre, a cada quadro):

    x⁻ = D·x
    Σ⁻ = D·Σ·Dᵀ + Σd

**Correção** (só quando há medição associada):

    K = Σ⁻·Mᵀ·(M·Σ⁻·Mᵀ + Σm)⁻¹      (ganho de Kalman)
    x = x⁻ + K·(z − M·x⁻)
    Σ = (I − K·M)·Σ⁻

O ganho K pondera duas incertezas:
- **Σd pequeno** (ou Σm grande): Σ⁻ fica pequeno, K fica pequeno e o filtro confia no modelo.
  É o **elefante**: trajetória lisa, mas atrasada nas mudanças.
- **Σd grande** (ou Σm pequeno): K → 1 e o filtro segue a medição. É o **peixinho-dourado**:
  responde rápido, mas copia o ruído.

**Sem medição** (oclusão), só a predição roda. Σ⁻ cresce a cada quadro (o Σd se acumula e a
incerteza da velocidade se propaga para a posição), e é isso que faz a região de busca crescer.

**Inicialização.** A posição vem da primeira medição, com variância σm². A velocidade começa em
0, com desvio σ_v0 = 300 px/s, ou seja, "não sei a velocidade". As primeiras medições a estimam.

## 7. Associação de dados (gating) e ciclo de vida
O detector devolve **todos** os candidatos laranja. Para cada um calculamos a inovação e sua
covariância:

    r = z − M·x⁻,     Σr = M·Σ⁻·Mᵀ + Σm,     d² = rᵀ·Σr⁻¹·r   (distância de Mahalanobis)

Se a bola estiver de fato onde o modelo diz, d² segue uma qui-quadrado com 2 graus de liberdade.
Aceitamos só d² ≤ 9,21 (quantil de 99%): a elipse vermelha do vídeo é exatamente essa região.
Entre os aceitos, escolhemos o de menor d² (vizinho mais próximo). Assim, um braço ou uma raquete
fora da elipse não "puxam" o filtro, mesmo sendo maiores que a bola.

Ciclo de vida (`src/tracker.py`):
- **Tentativa → confirmada:** 3 associações seguidas e velocidade ≥ 60 px/s. A bola em jogo se
  move; ruído laranja parado, não.
- **No escuro:** a trilha confirmada sem medição segue só com a predição por até `max_dark`
  quadros. Depois é descartada e a busca recomeça (ver §9).
- **Troca por uma bola nova:** enquanto a trilha está no escuro, os candidatos de fora da região
  de busca continuam gerando trilhas tentativas. Se uma delas for confirmada (as mesmas 3 medições
  em movimento), ela substitui a trilha no escuro (status `nova_trilha` no log).

**Conferido com a anotação manual** (`resultados.md`, seção "Referência manual"): no V02 e nas
2 jogadas anotadas do V04, as 89 trilhas novas (σm = 2) nasceram na bola, e em nenhum quadro a
trilha mediu outro objeto ou mediu algo com a bola invisível.

## 8. Escolha de σm
σm é o desvio-padrão do erro do centroide. Medimos em duas etapas (script `src/medir_ruido.py`,
tabela em `output/ruido/ruido_960.csv`, valores a 960 px de largura).

**(a) Ruído "de bancada": quanto o centroide treme em condições boas.**

| Situação | Trecho | Bola (diâmetro) | Desvio |
|---|---|---|---|
| Parada, V01 (5 posições, ~3 s cada) | q208–1212 | 5,8 a 12,6 px | 0,09 a 0,44 px (std por posição) |
| Parada, V01, só a parte que muda de quadro a quadro | idem | idem | 0,03 a 0,06 px (Δ²/√6) |
| Rolando, V03 (620 → 119 px/s) | q175–267 | ~9 px | 0,17 px perpendicular à trajetória; 0,10 a 0,20 px (Δ²/√6) |

- Na bola parada, a variação rápida (quadro a quadro) é minúscula, ~0,05 px. O desvio maior,
  até 0,44 px, vem de variações lentas (luz, compressão do vídeo), e é maior quando a bola é
  pequena (no fundo da mesa), porque cada pixel de borda pesa mais no centroide.
- Na bola rolando, a trajetória na imagem não é uma reta perfeita (0,87 px em relação à reta),
  mas é uma curva suave (0,17 px em relação à parábola). A curvatura vem da lente e da trajetória
  real, não do detector.
- O estimador da segunda diferença usa z[k+1] − 2z[k] + z[k−1] = a·dt² + ruído. A 60 fps, a·dt²
  é desprezível, e o ruído branco de desvio σ vira desvio σ·√6. Por isso σ ≈ std(Δ²z)/√6, sem
  precisar ajustar nenhum modelo.

Conclusão de (a): em condições boas, o detector erra **0,1 a 0,5 px**.

**(b) Erro efetivo durante o jogo.** No V04 a bola chega a milhares de px/s, fica borrada (a
mancha se alonga e perde saturação nas bordas) e é parcialmente coberta por mão e raquete. Além
disso, a inovação do filtro mistura erro de medição e erro de modelo (quique, rebatida). Para
escolher σm, rodamos o V04 take1 (10.991 quadros, CV, σd = 800) com quatro valores e usamos o
**teste de consistência do filtro**: se Σd e Σm descrevem bem os erros, a inovação r = z − M·x⁻
tem covariância Σr, logo **E[rᵀr] = tr(Σr)**. A razão E|r|²/E tr(Σr) deve ficar perto de 1.
Acima de 1, o filtro está "confiante demais" (erros maiores do que ele espera); abaixo de 1,
está "cauteloso demais".

Primeira medição, com a versão original do ciclo de vida (max-dark 15):

| σm (px) | Quadros medidos | Perdas da trilha | \|r\| mediana | \|r\| p95 | E\|r\|²/tr(Σr) |
|---|---|---|---|---|---|
| 0,5 | 14,0% | 208 | 1,1 px | 2,3 px | **1,81** |
| 1 | 17,2% | 200 | 1,8 px | 4,0 px | **1,39** |
| 2 | 20,5% | 192 | 2,7 px | 7,0 px | **1,01** |
| 4 | 25,0% | 178 | 4,9 px | 13,2 px | **0,92** |

Repetida com o ciclo de vida corrigido (troca por bola nova, §7) e max-dark 30 (§9):

| σm (px) | Quadros medidos | Trocas (`nova_trilha`) | Perdas | \|r\| mediana | \|r\| p95 | E\|r\|²/tr(Σr) |
|---|---|---|---|---|---|---|
| 0,5 | 25,8% | 561 | 48 | 1,4 px | 2,4 px | **2,08** |
| 1 | 31,4% | 423 | 45 | 2,3 px | 4,1 px | **1,51** |
| 2 | 35,6% | 353 | 42 | 3,3 px | 7,2 px | **1,08** |
| 4 | 40,1% | 291 | 40 | 5,6 px | 13,3 px | **1,03** |

(Os quadros que não são "medidos" incluem os momentos sem bola em cena: entre pontos, bola fora do quadro.)

**Escolha: σm = 2 px** (padrão do `track.py`).
- O filtro fica **consistente** nas duas versões do ciclo de vida (razão 1,01 e 1,08): a
  incerteza que ele declara bate com os erros que de fato acontecem no jogo.
- Com σm igual ao ruído de bancada (0,5 px), o filtro confia demais em cada medição (razão 2),
  a região de busca fica estreita e a bola real cai fora dela com mais frequência: menos quadros
  medidos e muito mais trocas de trilha.
- σm = 4 px também é consistente (1,03) e mede mais quadros, porque a elipse maior segura a bola
  em mais rebatidas. Mas a elipse com o dobro do tamanho também aceita candidatos mais longe da
  predição, o que aumenta o risco de associar pele ou raquete. Sem a referência manual (Fase 2)
  não dava para saber quantos desses quadros a mais eram a bola de verdade; por isso ficamos com o
  menor valor consistente e deixamos 2 × 4 para reavaliar com a anotação manual.

**Reavaliação com a anotação manual** (`resultados.md`, seção "Referência manual"). Nas 2 jogadas
anotadas do V04 take2 (345 quadros com a bola visível):

| σm (px) | Raio da busca (regime permanente) | A trilha mediu a bola | Mediu outro objeto | No escuro com a bola no detector | Erro da estimativa: mediana / p90 |
|---|---|---|---|---|---|
| 1 | 4 px | 61% | 0 | 118 quadros | 1,9 / 3,4 px |
| **2** | **8 px** | **73%** | **0** | **79 quadros** | **2,4 / 5,0 px** |
| 4 | 14 px | 79% | 0 | 60 quadros | 3,4 / 7,8 px |
| 8 | 27 px | 85% | 0 | 40 quadros | 4,8 / 16,1 px |

(Raio: semi-eixo maior da elipse χ² 99% com a bola medida a cada quadro, `crescimento_busca.py`.
Erro nos 121 quadros em que os quatro σm mediram a bola; a medição crua do detector erra
1,2 / 2,2 px nesses quadros.)

- **O risco não apareceu.** Com nenhum σm a trilha mediu outro objeto, e todas as trilhas novas
  nasceram na bola, mesmo com o raio da busca indo de 8 para 27 px. Nessas jogadas, nenhum
  distrator chegou tão perto da predição.
- **A cobertura a mais vem só da região de busca.** Os quadros em que o detector tinha a bola,
  mas ela estava fora da elipse, caem de 79 para 60 e 40; os quadros em que o detector não viu a
  bola ficam em 12 com qualquer σm. Ou seja, o σm maior compensa a bola que muda de direção
  (quique, rebatida) e que o modelo CV não prevê, e não o ruído do detector.
- **O custo aparece na precisão.** O σm também entra no ganho: com σm maior, o filtro confia
  mais na predição do CV, que atrasa quando a bola acelera (o atraso de velocidade do
  experimento (iii), §9). De 2 para 4, a trilha mede 5,5 pontos percentuais a mais dos quadros
  com a bola visível, mas o p90 do erro vai de 5,0 para 7,8 px.
- **Decisão: σm = 2 fica até o experimento (ii).** Usar o σm para compensar a mudança de direção
  é tratar um erro do modelo como se fosse ruído de medição. O experimento (ii) testa o remédio
  direto (modelo CA e σd maior), e o σm será reavaliado junto, porque o ganho depende do par
  (σd, σm).

**Limitações.** A consistência depende do par (σd, σm), e aqui σd ficou fixo em 800. O ganho do
filtro depende da razão entre os dois (índice de manobra λ = σd·dt²/σm). Por isso o σm foi
conferido de novo no experimento (ii), que varia σd (abaixo). A anotação cobre só 2 jogadas de um
take do V04 (~18 s): "nenhum distrator" vale para essas jogadas.

**Depois do experimento (ii)** (`resultados.md`).
- **Consistência quadro a quadro.** A razão E|r|²/E tr(Σr) das tabelas acima é uma razão entre
  somas: equivale a uma média dos d² ponderada pelo tamanho de Σr, dominada pelos quadros de
  incerteza grande (trilhas jovens, retomadas depois do escuro). O teste usual é o NIS quadro a
  quadro: d² = rᵀ·Σr⁻¹·r em cada quadro medido, com média 2 se o filtro for consistente
  (NIS/2 ≈ 1). Com o CV 800 e σm = 2, NIS/2 = 1,21 (take1), 1,48 (take2) e 1,43 (take3): o filtro
  é um pouco confiante demais no jogo, por causa dos quiques e das rebatidas. A escolha não muda.
- **σm com o modelo CA** (CA 6000, o CA com o mesmo ruído do CV 800; V04 take2 e V02):

| σm (px) | Raio da busca | V04: a trilha mediu a bola | V04: erro da estimativa (mediana / p90) | NIS/2: V02 / V04 |
|---|---|---|---|---|
| 1 | 4 px | 74% | 1,4 / 2,8 px | 0,33 / 0,61 |
| **2** | **8 px** | **79%** | **1,7 / 3,2 px** | **0,25 / 0,51** |
| 4 | 15 px | 85% | 2,9 / 5,4 px | 0,24 / 0,54 |

  - A troca é a mesma do CV: com σm maior, a trilha mede mais quadros e a estimativa erra mais.
  - Sem o atraso do CV, o NIS fica abaixo de 1 com qualquer σm. As inovações têm cauda pesada:
    são minúsculas na maioria dos quadros (detector preciso, modelo certo) e enormes nos quiques e
    rebatidas, e o gating corta justamente a cauda. Nenhuma gaussiana com um único σm descreve as
    duas partes. Com o CV 800, era o atraso do modelo que inflava a inovação típica e levava a
    razão para perto de 1. Com o CA, o teste de consistência deixa de servir para escolher o σm.
  - **σm = 2 fica**, também com o CA: é o meio da troca entre cobertura e precisão.

## 9. Escolha de max-dark
`max_dark` é o número máximo de quadros seguidos em que a trilha confirmada segue só com a
predição antes de ser descartada.

**(a) Teoria: a região de busca cresce, mas devagar.** Sem medição, Σ⁻ = D·Σ·Dᵀ + Σd cresce a
cada quadro: a incerteza da velocidade passa para a posição (cresce com t) e o Σd acumulado
cresce com t^1,5. O semi-eixo da elipse (χ² 99%) foi calculado por `src/crescimento_busca.py`
(figura `output/max_dark/crescimento_busca.png`) e comparado com o quanto uma bola no ar se afasta
de uma reta pela gravidade, ½·g·t², com g ≈ 1600 a 3700 px/s² na imagem:

| Quadros no escuro | Tempo | Semi-eixo da busca (CV, σd = 800) | Queda ½·g·t² |
|---|---|---|---|
| 5 | 0,08 s | 12 px | 6 a 13 px |
| 10 | 0,17 s | 21 px | 22 a 51 px |
| 15 | 0,25 s | 32 px | 50 a 116 px |
| 30 | 0,50 s | 77 px | 200 a 463 px |
| 40 | 0,67 s | 113 px | 356 a 822 px |

Consequência: com o modelo CV e σd = 800, **uma bola no ar escondida por mais de ~8 a 10 quadros
sai da elipse de busca**, qualquer que seja o max-dark. Aumentar o max-dark só ajuda quando o
movimento escondido é quase uniforme (bola rolando, trecho horizontal). Para voos longos, o
gargalo é o modelo (CA, experimento ii) ou o σd, não o max-dark.

**Correção depois do experimento (iii)** (`resultados.md`): a conta acima considera só a
gravidade (½·g·t²) e supõe que o filtro conhecia a velocidade certa no início da oclusão. Não
conhece: um filtro CV que segue uma bola acelerada fica, em regime permanente, com a velocidade
**atrasada** em relação à real. Para a gravidade medida no V02 (1881 px/s²), esse atraso é de
118 px/s (simulação com o nosso filtro, σd = 800, σm = 2), proporcional à aceleração. O erro da
predição é e0 + δv·t − ½·a·t², e o termo δv·t é tão grande quanto o da gravidade nos primeiros
quadros. Na prática, uma bola em voo escondida por mais de **~3 a 4 quadros** já sai da região
de busca.

**(b) Bola rolando atrás do anteparo virtual (V03, max-dark 40):** a trilha foi recuperada depois
de 9, 19 e 27 quadros no escuro (erro médio de 14, 6 e 6 px). Com 40 quadros, a bola parou atrás
do anteparo e a predição seguiu em frente: trilha perdida. Com o padrão 15, a oclusão de
19 quadros já perde a trilha.

**(c) Primeira tentativa no jogo real: a trilha fantasma.** No V04 take1 (10.991 quadros, CV,
σd = 800, σm = 2), com a versão original do ciclo de vida:

| max-dark | Quadros medidos | No escuro | Recuperações | Perdas |
|---|---|---|---|---|
| 15 | **20,5%** | 27,6% | 28 | 192 |
| 30 | 16,9% | 38,5% | 33 | 131 |
| 40 | 14,0% | 44,7% | 33 | 113 |
| 60 | 10,6% | 52,4% | 30 | 87 |

Aumentar o max-dark quase não aumentava as recuperações e **reduzia** os quadros medidos. O motivo
estava no ciclo de vida: enquanto existia uma trilha confirmada, nenhuma tentativa era criada. Se
a bola tinha ido embora (fim do ponto, novo saque) ou mudado de direção (rebatida, quique) e saído
da elipse, a trilha "fantasma" bloqueava a aquisição por até max-dark quadros. As recuperações
depois de mais de 15 quadros tinham saltos de 38 a 120 px entre predição e medição (a bola tem
~10 px), coerentes com a parte (a).

**(d) Correção: trocar a trilha no escuro por uma bola nova (§7).** Mesmo V04 take1, depois da correção:

| max-dark | Quadros medidos | No escuro | Procurando | Recuperações | Trocas (`nova_trilha`) | Perdas |
|---|---|---|---|---|---|---|
| 15 | 35,1% | 17,6% | 43,7% | 32 | 331 | 66 |
| 30 | 35,6% | 25,4% | 35,5% | 35 | 353 | 42 |
| 40 | 35,5% | 29,2% | 31,6% | 36 | 362 | 33 |
| 60 | 35,5% | 34,6% | 26,4% | 36 | 369 | 26 |

- Os quadros medidos passaram de 20,5% para ~35% e **deixaram de depender do max-dark**.
- Nas trocas (max-dark 40), a trilha antiga ficou no escuro por só 2 quadros (mediana), e a
  nova nasceu a 25 px da última estimativa (mediana): 218 de 362 trocas a menos de 30 px. Na
  maior parte das vezes é **a mesma bola depois de uma rebatida ou de um quique**: a predição de
  velocidade constante segue reto, a bola sai da elipse estreita do regime permanente (~8 a 12 px
  de semi-eixo) e uma tentativa a reencontra em 3 quadros. Esse é o limite do modelo CV que o
  experimento (ii) explora. As trocas também são candidatas naturais a **eventos** para o placar
  (Fase 5).
- 44 trocas aconteceram a mais de 100 px: bola nova (outro saque) ou distrator. 56 trilhas novas
  duraram 3 quadros ou menos. Só a referência manual vai dizer quantas foram erradas.
- No V03 com o anteparo (bola rolando, max-dark 40), não houve troca durante a passagem: o
  `log.csv` é idêntico ao da versão anterior até o quadro 408 (ou 603), bem depois da passagem
  (175–267). A trilha continua sendo recuperada depois de cada oclusão, menos na de 40 quadros, em
  que a bola para atrás do anteparo. As diferenças aparecem só depois, em outros movimentos do
  clipe.

**Escolha com o CV 800: max-dark = 30 quadros (0,5 s a 60 fps).**
- Com a correção, um max-dark maior não custa mais quadros medidos: a bola nova não espera.
- 30 quadros cobrem as oclusões naturais curtas (mão, corpo) e as larguras de ~10, 20 e 30
  quadros do experimento (iii).
- Mais do que isso não compensa. Em 30 quadros, o semi-eixo da busca já tem 77 px (~8 diâmetros
  da bola), e de 30 para 60 houve só 1 recuperação a mais, com salto de 104 px. Pela parte (a),
  uma bola no ar não está mais dentro da elipse depois de tanto tempo; o que se recupera tão longe
  é mais provavelmente outra coisa laranja. Além disso, a predição fantasma desenhada no vídeo
  passa de 25% para 35% dos quadros.
- No experimento (iii), oclusões com mais de 30 quadros são rodadas com `--max-dark` maior, para
  mostrar onde a predição falha.

**Com o modelo CA, adotado no experimento (ii): max-dark = 20 quadros (0,33 s), o padrão do
`track.py`** (`resultados.md`). A região de busca do CA 6000 chega aos
~80 px do CV 800 com 30 quadros já com 20 quadros no escuro (85 px). As trilhas jovens, que ainda
carregam a incerteza inicial da aceleração (±1000 px/s²), ficam com raios até 2,7 vezes maiores
que o do regime. Pelo critério desta seção, o max-dark que corresponde ao CA 6000 é **20 quadros**.
Rodando o CA 6000 com max-dark 20 no V04 take2, as retomadas suspeitas (salto acima de 30 px
depois de 4 ou mais quadros no escuro) caem de 11 para 6, e as acima de 60 px, de 6 para 1, sem
mudar a cobertura nos trechos anotados do V04. O custo: oclusões de 21 a 30 quadros, que o CV 800
atravessava com a mesma trilha, passam a terminar com uma trilha nova, 2 a 3 quadros depois de a
bola reaparecer.

## 10. Validação da implementação
O enunciado exige que o filtro seja implementado pela equipe. Para mostrar que as equações da §6
estão certas, `tests/test_kalman.py` roda o nosso filtro e o `cv2.KalmanFilter` lado a lado, com
as mesmas matrizes, e compara o estado x e a covariância Σ **a cada passo**.

Cenário sintético, escolhido para exercitar os casos difíceis:
- trajetória parabólica com gravidade (a bola lançada), medida com ruído gaussiano de 4 px;
- **dt variável** (1, 2 ou 3 quadros a 30 fps), como numa webcam que perde quadros;
- **20 passos sem medição** (oclusão), em que só a predição roda;
- 120 passos, nos modelos CV e CA.

A cada passo, D(dt) e Σd(dt) do nosso filtro são copiadas para o OpenCV, que faz `predict()` e,
quando há medição, `correct()`. Nos passos sem medição, comparamos com `statePre`/`errorCovPre`,
porque é onde o OpenCV guarda a predição.

Resultado (OpenCV 5.1.0, NumPy 2.5.5):

É **um único cenário** com tudo ao mesmo tempo: 120 passos, dos quais 100 com medição (correção)
e 20 sem (passos 40 a 59, só predição). As diferenças são o máximo sobre todos os passos e todos
os elementos:

| Modelo | Estado x (todos os passos) | Só a posição | Σ (relativa) | Passos sem medição: x / Σ |
|---|---|---|---|---|
| CV | 2,0 × 10⁻¹¹ (passo 83) | 1,8 × 10⁻¹² px | 2,0 × 10⁻¹³ | 1,4 × 10⁻¹² / 4,6 × 10⁻¹⁶ |
| CA | 5,5 × 10⁻¹⁰ (passo 97) | 3,3 × 10⁻¹¹ px | 3,4 × 10⁻¹¹ | 3,9 × 10⁻¹¹ / 2,0 × 10⁻¹² |

A maior diferença aparece na velocidade (CV) ou na aceleração (CA), componentes com valores
grandes (centenas a milhares de px/s ou px/s²), em passos com medição.

As diferenças são da ordem do erro de arredondamento em ponto flutuante (a ordem das operações e
a forma de inverter Σr são diferentes nas duas implementações), inclusive durante a oclusão, em
que o erro de uma predição mal feita se acumularia passo a passo.

**O que o teste prova e o que não prova.** Ele prova que predição, ganho, correção e propagação
da covariância estão implementados corretamente. Como D e Σd são passadas ao OpenCV, o teste não
verifica essas matrizes: elas se justificam pela dedução das §3 e §5. Também não diz se o modelo
é *adequado* à bola real; isso é o papel dos experimentos (i)–(iii).
