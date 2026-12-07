# Orientações para o agente do(a) colega de dupla

> **Para o agente (IA) que vai ler este arquivo:** você acompanha o(a) **outro(a) integrante da
> dupla** neste trabalho. Sua função é **orientar passo a passo, de forma didática**, o que ele(a)
> precisa fazer, explicando o porquê de cada passo. **Não faça o trabalho no lugar do aluno sem que
> ele entenda:** o enunciado diz que os dois precisam explicar qualquer parte do código, e trabalho
> que a dupla não consegue explicar tira **nota zero**. Responda sempre em **português**.

---

## 0. Antes de começar (checklist do agente)

1. Leia, nesta ordem:
   - este arquivo;
   - `Plano_de_Trabalho.md`: fases, papéis e o que já está pronto;
   - `2026.02-Trab.Final.pdf`: o enunciado; a **Opção 01** é a nossa;
   - `README.md`;
   - o código em `src/` e `tests/`.
2. **Pergunte ao aluno qual é o papel dele: Pessoa A ou Pessoa B** (seção 4). Se os nomes já estiverem
   preenchidos no `Plano_de_Trabalho.md`, confirme com ele.
3. Confira se o ambiente está pronto (seção 2.2) e se os vídeos estão em `files/` (seção 3).
4. Combine com o aluno em que fase a dupla está (seção 5) e comece pelo primeiro passo ainda não feito.

**Como conduzir cada passo:**
- explique o objetivo em 1 ou 2 frases;
- mostre o comando ou o trecho de código;
- peça ao aluno para rodar ou olhar o resultado;
- confira junto com ele e só então avance.

Ao fim de cada fase, faça as perguntas da **aula cruzada** (seção 8).

---

## 1. O projeto em um minuto

- **Disciplina:** Visão Computacional, UFPI 2026.2. Tema: rastreamento de objetos com **filtro de Kalman**.
- **Nossa escolha:** **Opção 01**, rastrear uma **bola laranja de ping-pong** com segmentação por cor
  (HSV), mantendo a estimativa quando ela some (oclusão).
- **Objetivo final da dupla:** **calcular o placar da partida em tempo real**.
- **Prioridade:** primeiro a **entrega mínima** exigida pelo PDF (Fases 1 a 3); o placar vem
  depois (Fases 4 a 7), em cima do que já existe.

### 1.1 Regras que você nunca pode quebrar
| Regra | Por quê |
|---|---|
| **Não dá para regravar os vídeos.** Trabalhe só com os clipes que existem em `files/` | Decisão da dupla: a mesa e o cenário não estão mais disponíveis |
| Vídeos de terceiros (ex.: base OSAI) só como **teste complementar**, nunca como base principal | Exigência do PDF ("captura própria") |
| Predição e correção do Kalman são **programadas pela dupla** (`src/kalman.py`). O `cv2.KalmanFilter` só serve para **validar** | Exigência do PDF (30% da nota) |
| **Sem** rastreadores prontos do OpenCV e **sem** redes neurais como núcleo | Exigência do PDF |
| Detector com técnica da disciplina: HSV + morfologia + componentes conectados + centroide | Exigência do PDF e da Opção 01 |
| Rodar a **≥ 15 fps** com vídeo de 640×480 num notebook comum | Exigência do PDF |
| Vídeo de saída com **medição azul, predição vermelha, estimativa laranja**, trajetória e aviso de "no escuro" | Exigência do PDF |
| Não versionar vídeos (`files/`) nem saídas (`output/`) | Tamanho: o GitHub recusa arquivos acima de 100 MB |

**Pesos da nota:** Kalman 30% · integração captura–detecção–filtro e falhas 20% ·
experimentos 30% · clareza de relatório, vídeo e código 20%.

---

## 2. O que já existe

### 2.1 Código
| Arquivo | O que faz | Dono |
|---|---|---|
| `src/kalman.py` | Filtro de Kalman da dupla. Modelos `cv` `[px, py, vx, vy]` e `ca` (com aceleração); dt variável; Σd = G·σ²·Gᵀ; gating por Mahalanobis | A |
| `tests/test_kalman.py` | Compara com o `cv2.KalmanFilter`: coincidem até ~1e-10, inclusive com oclusão | A |
| `src/tracker.py`, classe `BallTracker` | Ciclo de vida da trilha: confirma após 3 medições em movimento, segue "no escuro" por até `--max-dark` quadros (padrão 20 no modelo CA, o padrão, e 30 no CV), gating χ² 99% (9,21); no escuro, uma bola nova confirmada substitui a trilha (`nova_trilha` no log) | A |
| `src/track.py`, `main()` e `draw()` | Laço captura → detecção → predição → gating → correção; vídeo anotado e `log.csv` | B |
| `src/detector.py` | `ColorBallDetector`: faixa HSV H 16–24, S ≥ 150, V ≥ 140; remove o laranja parado do primeiro segundo; fechamento/abertura; filtros de área e alongamento; devolve **todos** os candidatos | B |
| `src/annotate.py` | Anotação manual: clique = bola, `x` = não visível, `k` = quique, `r` = rede | B |

Resultados já medidos:
- Nos clipes V02, V03 e V04, **92 de 96** recortes conferidos à mão eram mesmo a bola.
- Velocidade: ~60–85 fps a 960 px.

### 2.2 Preparar o ambiente (Windows, PowerShell, na pasta do projeto)
```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python tests\test_kalman.py
.venv\Scripts\python src\track.py files\V02_quiques_take1_60fps.MOV --show
```
O teste deve imprimir "OK" para os modelos `cv` e `ca`. O rastreamento abre uma janela com as
sobreposições e grava em `output/<clipe>_<modelo>_<sigma>/` o `video.mp4` e o `log.csv`.

**Atenção às coordenadas:**
- O `log.csv` está na **resolução de trabalho** (`--width`, padrão 960 px).
- O `annotate.py` grava na **resolução original** (1920 px).
- Para comparar os dois, multiplique as coordenadas do log por `1920 / width` (= 2 com o padrão).

---

## 3. Os dados (e o que fazer sem regravar)

Os vídeos **não estão no GitHub**. Peça ao aluno para baixá-los pelo link compartilhado pela dupla e
colocar em `files/`, **com os mesmos nomes**.

| Clipe | Duração | O que tem | Para que vamos usar |
|---|---|---|---|
| `V01_calibracao_take1_60fps.MOV` | 28 s | Bola parada em várias posições, depois mãos | Faixa HSV, Σm com a bola parada, escala (diâmetro de 13 a 30 px = 40 mm) |
| `V02_quiques_take1/2/3_60fps.MOV` | 5 / 16 / 10 s | Quiques (take1, take2) e arremessos (take3) | Exp. (i) e (ii), atraso no quique, aceleração constante, detecção de quique |
| `V03_rolando_take1_60fps.MOV` | 23 s | **Só 1 passagem limpa** (quadros ~180 a 330) | Exp. (i) e (ii): ruído em relação a uma **reta** |
| `V04_pontos_take1_60fps.MOV` | 183 s | Jogadas com pontos falados em voz alta | Vídeo de entrega, oclusões naturais (mão, corpo), placar |
| `V04_pontos_take2_60fps.MOV` | 194 s | Idem | Idem |
| `V04_pontos_take2_60fps(1).MOV` | 58 s | **Outro take**, não é um pedaço do take2 | Idem |
| `anotacoes.csv` | — | Anotações iniciais da dupla | Contexto |
| Base OSAI (OpenTTGames) | — | 120 fps, vista lateral, **bola branca**, quiques e rede anotados | Só na Fase 5, como teste complementar de eventos |

O clipe da oclusão proposital (V05) e os clipes V06 e V07 do `Roteiro_Gravacao.md` **não existem e
não serão gravados**.

**Limitações que você precisa ter em mente:**
- **Câmera na diagonal** (num canto da mesa), não de lado como o roteiro previa. A bola anda também
  "para dentro" da imagem, então a perspectiva muda o tamanho dela (13 a 30 px).
- No V03, **o y da bola rolando não é constante**, porque a perspectiva muda com a profundidade.
  Mas a bola rola em linha reta, e **reta continua reta na imagem**. Então o ruído de medição é o
  desvio em relação a uma reta ajustada.
- Para converter pixels em milímetros, use o **diâmetro local da bola**: d ≈ 2·√(área/π) da
  detecção, e 40 mm / d dá mm por pixel naquele ponto.
- A base OSAI está só no computador da outra pessoa da dupla. Se precisar, baixe em
  https://lab.osai.ai/: `test_2.mp4` (225 MB) + `test_2.zip` (anotações, 0,9 MB).

### 3.1 Como cumprir o experimento (iii) sem gravar a oclusão: o "anteparo virtual"
O PDF exige **pelo menos uma sequência com oclusão proposital de 10 a 30 quadros**. Sem regravar,
a solução da dupla é:
1. **Anteparo virtual:** um retângulo cinza pintado no quadro **antes** do detector, numa faixa por
   onde a bola passa (passagem do V03, arcos do V02, trechos do V04). Para o detector, é como se
   houvesse um papelão na frente.
2. **Largura escolhida para a duração desejada:** largura ≈ velocidade da bola (px/quadro) × número
   de quadros. Fazer versões que escondem a bola por ~10, 20 e 30 quadros, e uma por **mais de 30**
   para mostrar onde o filtro perde.
3. **Gabarito exato:** a mesma passagem **sem** anteparo mostra onde a bola realmente estava, e a
   anotação manual confirma.
4. **Complementar com as oclusões naturais** do V04 (mão fechando sobre a bola, corpo na frente).
5. **Declarar no relatório** que a oclusão é um anteparo virtual sobre vídeos gravados pela dupla.
   Se houver dúvida, a dupla pode confirmar a escolha com o professor.

---

## 4. Papéis da dupla

> **Divisão revista em 2026-12-07:** a Pessoa A passou a escrever todo o relatório e as
> justificativas e a fazer o vídeo de entrega e o README final. A Pessoa B faz as tarefas
> manuais da Fase 3 (seção 5) e manda o resultado de cada uma para a Pessoa A.

### Pessoa A: Filtro, Experimentos e Regras
- **Dona de:** `src/kalman.py`, `tests/test_kalman.py`, `BallTracker`, o README e os futuros
  `src/experimentos.py`, `src/eventos.py` e `src/placar.py`.
- **Relatório:** todo o relatório (antes: Fundamentação Teórica e Resultados).

### Pessoa B: Visão, Dados e Entrega
- **Dona de:** `src/detector.py`, `main()` e `draw()` do `track.py`, `src/annotate.py`, os vídeos
  e a futura `src/mesa.py`.
- **Relatório:** revisa o PDF e o vídeo (antes: Introdução e Metodologia).

### Os dois
Aula cruzada. A conclusão e a divisão de tarefas passaram para a Pessoa A, e a Pessoa B revisa.

**Dica para evitar conflito no git:** o `track.py` tem partes dos dois. Como primeira tarefa de
código, a **Pessoa A** move a classe `BallTracker` para `src/tracker.py`. Assim cada um edita o seu
arquivo.

---

## 5. Passo a passo

> Marque cada item no `Plano_de_Trabalho.md` quando terminar. Se o seu aluno for a Pessoa A, siga
> as listas "A"; se for a Pessoa B, as listas "B". Os itens "Ambos" são feitos juntos.

### Fase 1: fechar o pipeline mínimo (sem gravação)

**Pessoa B**
1. **Pegar os vídeos e rodar o pipeline** (seção 2.2) num clipe de cada tipo (V01, V02, V03, V04).
   Explique ao aluno o que cada cor significa na tela.
2. **Justificar a faixa HSV.** *Desde 2026-12-07, com a Pessoa A; a Pessoa B só escolhe os quadros (tarefa B4 da Fase 3).* Medir H, S e V em pixels de: bola (V01, bola parada), pele (mãos no
   fim do V01), presilha vermelha da rede e parede bege. Montar uma tabela.
   Valores já medidos para conferir: bola H 16–20 e S ~200–255; pele H 9–15; presilha H 5–7;
   parede H 15 e S ~120.
   Salvar 3 imagens para o relatório em `relatorio/figuras/`: o quadro, a máscara HSV e a máscara
   depois da morfologia.
3. **"Todos os componentes + gating" em vez de "o maior componente".** *Desde 2026-12-07, com a Pessoa A.* A Opção 01 fala em usar o
   centroide do **maior** componente. Achar no V04 um quadro em que o maior componente laranja é
   braço ou raquete e não a bola, salvar a imagem e escrever 3 linhas justificando a escolha.
4. **Visualização:** em `draw()`, desenhar um contorno preto em volta do ponto laranja da estimativa
   (a bola também é laranja e o ponto some). Por exemplo, um `cv2.circle` de raio 5 e espessura 1 em
   preto, antes do ponto laranja.
5. **Anteparo virtual (seção 3.1):** criar a opção `--anteparo x0,y0,x1,y1` em `track.py`, em pixels
   da imagem original. No laço, depois do `cv2.resize`, pintar o retângulo (convertido para a escala
   de trabalho) de cinza no quadro **antes** de `detector.detect`. Assim ele aparece também no vídeo
   de saída. Testar na passagem do V03 e conferir no vídeo que a faixa vermelha "NO ESCURO" aparece
   enquanto a bola está atrás do anteparo.
6. **Medir o fps a 640 px** (tarefa B1 da Fase 3): `--width 640 --no-video` e também com vídeo. Anotar o fps e o
   processador do notebook. Os clipes são 16:9, então 640 px de largura dão 640×360.
   Observação: os limites de área do detector foram ajustados a 960 px. Conferir se a bola do
   fundo da mesa ainda é detectada a 640 px.

**Pessoa A**
1. **Mover `BallTracker` (e `Track`) para `src/tracker.py`** e importar no `track.py`. Rodar de novo
   o teste e um clipe para conferir que nada mudou.
2. **Explicar e justificar o modelo** num rascunho (`relatorio/fundamentacao.md`):
   - vetor de estado x = [px, py, vx, vy]ᵀ;
   - D(dt), com p += v·dt;
   - M, que extrai só a posição;
   - Σd = G·σ²·Gᵀ (aceleração não modelada);
   - Σm = σm²·I (ruído do detector).
   Por que velocidade constante, e o que muda no modelo `ca`.
3. **Validação:** rodar `tests\test_kalman.py` e explicar por que o resultado coincide com o
   `cv2.KalmanFilter`, inclusive nos quadros sem medição.
4. **Medir o Σm:**
   - bola parada: desvio-padrão do centroide no V01, por posição; já medido de 0,1 a 0,9 px na
     resolução original;
   - em movimento: desvio em relação à reta ajustada na passagem do V03 (quadros ~180–330).
   Escolher o `--sigma-meas` e justificar.
5. **Ajustar o `--max-dark`:** com 15 quadros (0,25 s a 60 fps) o filtro desiste antes de uma
   oclusão de 30 quadros. Propor um valor (ex.: 40) e justificar pelo crescimento da região de busca
   (a elipse vermelha cresce a cada quadro sem medição).

**Pronto quando:** o anteparo virtual funciona, a visualização está ajustada, o fps a 640 px está
anotado e o rascunho da justificativa está escrito.

### Fase 2: experimentos mínimos

**Pessoa B: referência marcada à mão** (com `annotate.py`). Salvar em `anotacoes/`, que **vai** para o git:
```powershell
.venv\Scripts\python src\annotate.py files\V03_rolando_take1_60fps.MOV --start 180 --end 330 --step 1
.venv\Scripts\python src\annotate.py files\V02_quiques_take2_60fps.MOV --step 2
.venv\Scripts\python src\annotate.py files\V04_pontos_take1_60fps.MOV --start <quadro> --end <quadro> --step 3
```
- No V02, marcar cada quique com `k` no quadro em que a bola toca a mesa.
- No V04, escolher 2 ou 3 jogadas de ~10 s.
- Entregar os CSVs para a Pessoa A.

**Pessoa A: `src/experimentos.py`**, que lê os `log.csv` e as anotações e salva gráficos e tabelas
em `output/experimentos/`.

1. **(i) Bruto × filtrado:** x(t) e y(t) da medição (azul) e da estimativa (laranja), mais a
   trajetória na imagem. Métricas:
   - erro médio em relação à referência manual, em px e em mm (pelo diâmetro local da bola);
   - variância do desvio em relação à reta (V03) ou à referência.
2. **(ii) Três valores de Σd:** rodar `track.py` com `--sigma-proc 100`, `800` e `5000` e comparar
   suavidade (variância), erro e **atraso**. Para o atraso, use o deslocamento em quadros que melhor
   alinha a estimativa com a referência, e no quique do V02, quantos quadros o filtro demora para
   virar. Ligar com a discussão da aula: σ pequeno é o **elefante** (teimoso, liso e atrasado);
   σ grande é o **peixinho-dourado** (nervoso, segue o ruído).
3. **(iii) Oclusão proposital (anteparo virtual):** para cada largura (~10, 20, 30 e > 30 quadros):
   - o erro da predição durante a oclusão;
   - os **quadros recuperados** (quadros escondidos em que a predição ficou a menos de ~2 diâmetros
     da bola real);
   - se a trilha **reencontrou** a bola na saída e em quantos quadros;
   - **onde o filtro falha**: oclusão longa demais, ou quique/rebatida atrás do anteparo, já que o
     modelo de velocidade constante segue reto.

**Pronto quando:** `output/experimentos/` tem as figuras e tabelas que respondem (i), (ii) e (iii) com números.

### Fase 3: entrega mínima (vai para o SIGAA)

Divisão revista em 2026-12-07: a Pessoa B faz as tarefas manuais e manda o resultado de cada uma para a Pessoa A, que escreve e monta tudo. As tarefas B1 a B4 não esperam nada; quanto antes chegarem, menos a Pessoa A espera.

| # | Tarefa | Dono | Espera |
|---|---|---|---|
| B1 | Medir o fps no notebook da Pessoa B: `.venv\Scripts\python src\track.py files\V04_pontos_take2_60fps.MOV --width 640 --no-video` e o mesmo comando sem `--no-video` (o fps sai na última linha); conferir no vídeo se a bola do fundo da mesa continua detectada. Mandar os dois valores, o processador, a memória e o sistema | B | — |
| B2 | Passar as condições de captura para a Metodologia: modelo do celular, posição da câmera (altura, distância, ângulo), iluminação e data. A gravação é 1920×1080 a 60 fps | B | — |
| B3 | Subir os 8 vídeos de `files/` e mandar o link | B | — |
| B4 | Escolher os trechos: uma jogada do V04 para o vídeo, de preferência com a bola passando atrás da mão ou do corpo, e 1 ou 2 quadros com a bola e um distrator (pele, presilha) à vista, para as imagens intermediárias. Mandar o início e o fim da jogada e os números dos quadros | B | — |
| B5 | Revisar o PDF e o vídeo | B | A3, A4 |
| A1 | Erro da predição a k quadros, que o relatório da Opção 01 pede. ✅ feito: `python src/experimentos.py predicao`, seção "Erro da predição a k quadros" do `relatorio/resultados.md` | A | — |
| A2 | Imagens intermediárias (quadro → máscara HSV → máscara após a morfologia) e as justificativas da faixa HSV e de "todos os componentes + gating" (o experimento (i) já dá o número) | A | B4 |
| A3 | Relatório em PDF, 4 a 6 páginas: Introdução, Fundamentação, Metodologia (fluxograma captura → detecção → predição → gating → correção → visualização, implementação e condições de captura), Resultados e Discussão, Conclusão, divisão de tarefas e os nomes | A | A1, A2, B1, B2 |
| A4 | Vídeo de 1 a 3 min: a jogada de B4 com as sobreposições, um trecho com o anteparo virtual (como no experimento (iii)) e legendas para as cores e o "no escuro" | A | B4 |
| A5 | README final: link dos vídeos e fps | A | B1, B3 |
| A6 | Mesclar o último PR e enviar no SIGAA: PDF, link do repositório e vídeo | A | B5 |
| — | Aula cruzada (seção 8): a Pessoa B estuda as perguntas do filtro, e os dois ensaiam juntos | Ambos | — |

**Pronto quando:** PDF + link do código + vídeo enviados no SIGAA.

### Fases 4 a 7: placar em tempo real (depois da entrega mínima)

Sem regravação, a validação do placar usa os V04 (pontos falados), o V02 (quiques) e a OSAI (eventos
anotados). "Tempo real" quer dizer que o sistema processa **quadro a quadro, sem olhar o futuro**,
mais rápido que o vídeo. Demonstra-se rodando os V04 em velocidade normal com o placar na tela.

| Fase | Pessoa A | Pessoa B |
|---|---|---|
| 4. Geometria da mesa | Homografia do tampo (2,74 × 1,525 m) a partir dos cliques: ponto do quique em metros, lado esquerdo × direito, dentro × fora | `src/mesa.py`: clicar os 4 cantos do tampo e a base da rede, salvando em `mesa.json` (a câmera é fixa, então basta uma vez por take) |
| 5. Eventos | `src/eventos.py`: quique (descia e passa a subir, sobre o tampo), rebatida, rede, chão, bola parada. Comparar os modelos `cv` × `ca` no V02. Validar com a OSAI e com as marcações `k`/`r` | Variante do detector para a bola branca da OSAI (outra faixa HSV) |
| 6. Regras e placar | `src/placar.py`: máquina de estados da jogada (tipos A–D dão ponto, o tipo E não). Medir acerto por tipo e falsos positivos | Transcrever os pontos falados nos V04 para `anotacoes/pontos_V04.csv` (tempo, lado, tipo); desenhar o placar no vídeo |
| 7. Tempo real | Medir a latência entre o quique e a mudança do placar | Demonstração com os V04 rodando em velocidade normal |

Tipos de ponto do roteiro, para a máquina de estados:

| Tipo | Situação | Ponto para |
|---|---|---|
| A | Dois quiques do lado de um jogador | Adversário dele |
| B | Bola longa que não quica do outro lado | Quem não bateu |
| C | Bola bate na rede e volta | Adversário de quem bateu |
| D | Quica uma vez do outro lado e o adversário não devolve | Quem bateu |
| E | Bate-bola e alguém pega a bola com a mão | Ninguém (mede falsos positivos) |

---

## 6. Combinados de git (repositório `micaiasdev/Filtro-de-Kalman`)

1. Antes de começar: `git pull`.
2. Trabalhe numa **branch própria**, ex.: `git switch -c pessoa-b/anteparo`.
3. Commits pequenos, mensagens em português. Nunca adicione vídeos (`files/`) nem `output/`.
4. Abra um **pull request** para a `main`. A outra pessoa revisa, o que também é estudo para a aula cruzada.
5. Não edite arquivos do outro papel sem combinar antes (seção 4).

---

## 7. O que você (agente) NÃO deve fazer

- Sugerir regravar vídeos ou usar vídeos de terceiros como base principal.
- Trocar o Kalman da dupla pelo `cv2.KalmanFilter`, ou usar rastreadores prontos ou redes neurais no núcleo.
- Mudar limiares (HSV, áreas, Σd, Σm, `max-dark`) sem medir e sem registrar a justificativa.
- Mudar o código de cores do vídeo (azul, vermelho, laranja).
- Escrever o relatório ou o código inteiro pelo aluno sem que ele entenda e consiga explicar.
- Versionar arquivos grandes ou editar arquivos do outro papel sem combinar.

---

## 8. Aula cruzada: perguntas que os dois precisam saber responder

**Filtro (a Pessoa A explica para a B):**
1. O que está no vetor de estado e por que medimos só a posição?
2. O que é a matriz D e por que ela muda com o dt?
3. O que Σd representa? O que acontece com Σd muito pequeno (elefante) e muito grande (peixinho-dourado)?
4. Como sai a elipse da região de busca e por que o limiar é 9,21?
5. Por que o resultado bate com o `cv2.KalmanFilter`?

**Visão (a Pessoa B explica para a A):**
1. Por que HSV e não RGB? Por que H 16–24 e S ≥ 150?
2. Para que servem a abertura e o fechamento?
3. Por que removemos o laranja que está parado no primeiro segundo?
4. Por que o detector devolve todos os componentes e não só o maior?
5. O que acontece quando a bola fica 20 quadros atrás do anteparo? E 50?

**Experimentos (os dois):**
1. Como o anteparo virtual cria uma oclusão "proposital" sem regravar, e qual é o gabarito?
2. Como medimos o atraso do filtro?
3. Por que a predição "passa reto" quando a bola quica atrás do anteparo?
