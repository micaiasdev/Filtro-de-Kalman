# Resultados e Discussão (rascunho da Pessoa A)

Configuração comum, salvo indicação: modelo de velocidade constante (CV), σd = 800 px/s²,
σm = 2 px, max-dark = 30 quadros, largura de processamento 960 px, vídeos a 60 fps.
Escolha desses valores: `relatorio/fundamentacao.md` (§8 e §9).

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
  (`fundamentacao.md` §8), então serve como "verdade". A referência manual da Pessoa B ainda não
  existe.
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
   perdida (89 de 132): a bola saiu de jogo (fim do ponto, fora do quadro).
6. **Para o placar (Fase 5):** os mesmos eventos que quebram a trilha (quique, rebatida) são os
   que o placar precisa detectar. Uma trilha nova que nasce perto da anterior, depois de 1 ou
   2 quadros no escuro, é candidata natural a evento.

### Limitações
- A referência é o detector no vídeo sem anteparo, não a anotação manual. No V03 isso é preciso
  (~0,2 px); no V02, com borrão, é menos preciso.
- Cada caso é uma única oclusão (uma passagem do V03, um voo do V02), sem repetição. Os números
  mostram o comportamento, mas não têm barra de erro.
- Nas bordas do anteparo a bola fica parcialmente coberta, e o centroide da parte visível desloca
  um pouco a última medição antes da oclusão (afeta o e0, ~2 px).
- No V04 não há como separar oclusões reais (mão, corpo) de borrão ou de saída do quadro sem a
  referência manual.
