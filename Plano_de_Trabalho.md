# Plano de trabalho: rastreamento da bola e placar do ping-pong em tempo real

Trabalho final de Visão Computacional, **Opção 01** (objeto colorido com oclusões e
predição de trajetória).

**Objetivo final:** calcular o placar da partida **em tempo real**.

**Estratégia em duas etapas:**
1. **Entrega mínima** (Fases 1 a 3): o que o PDF exige. Vai para o SIGAA primeiro.
2. **Placar em tempo real** (Fases 4 a 7): construído em cima do mínimo, sem refazê-lo.

Para a etapa 2 não exigir retrabalho, tudo o que entra no mínimo já funciona "ao vivo":
- processa quadro a quadro, sem olhar quadros futuros;
- aprende o fundo no primeiro segundo;
- roda acima de 15 fps.

Dupla:
- **Pessoa A: Filtro, Experimentos e Regras** (nome: ________)
- **Pessoa B: Visão, Dados e Entrega** (nome: ________)

**Divisão revista em 2026-12-07:** a Pessoa A passou a escrever todo o relatório, as justificativas e a metodologia, e a fazer o vídeo de entrega e o README final. A Pessoa B ficou com as tarefas manuais da entrega mínima (Fase 3) e manda o resultado de cada uma para a Pessoa A.

---

## 1. O que o PDF exige e onde estamos

Legenda: ✅ pronto · ⚠️ falta ajustar ou escrever · ❌ falta fazer

| # | Requisito (PDF) | Na prática | Situação | Dono |
|---|---|---|---|---|
| R1 | Dupla, divisão de tarefas no relatório, os dois explicam qualquer parte | Este plano + "aula cruzada" (seção 6) | ⚠️ | Ambos |
| R2 | Captura própria (vídeos públicos só como complemento) | V01–V04 são da dupla. A OSAI é só teste complementar | ✅ | — |
| R3 | Detector com técnica da disciplina | HSV + abertura/fechamento + centroide (`src/detector.py`) | ✅ código (B) · ✅ faixa HSV justificada (A2: Tabela 1 e Figura 2 do relatório) | A |
| R4 | Kalman da dupla: x, D, M, Σd e Σm explícitos e justificados, estado `[px, py, vx, vy]`, validado contra `cv2.KalmanFilter` | `src/kalman.py` + `tests/test_kalman.py` (coincide até 1e-10) | ✅ código · ✅ justificativa escrita em `relatorio/fundamentacao.md` | A |
| R5 | Falha de detecção: só predição por N quadros no máximo, depois retoma; região de busca vinda da covariância prevista | `BallTracker` em `src/tracker.py`, com gating χ² 99% e troca por bola nova durante o escuro | ✅ `--max-dark 20` (0,33 s) com o CA 6000, o padrão, e 30 (0,5 s) com o CV 800, justificados em `relatorio/fundamentacao.md` §9 | A |
| R6 | Vídeo: medição azul, predição vermelha, estimativa laranja, trajetória, aviso de "no escuro" | `track.py` desenha tudo | ✅ · ✅ contorno preto no ponto laranja, para ele não sumir sobre a bola | B |
| R7(i) | Trajetória bruta × filtrada | Gráficos + métricas | ✅ `src/experimentos.py trajetoria`, `relatorio/resultados.md` (2026-12-05) | A |
| R7(ii) | ≥ 3 valores de Σd (teimoso, intermediário, nervoso), discussão elefante × peixinho-dourado | 3 valores de `--sigma-proc` nos modelos CV e CA | ✅ `src/experimentos.py sigma_d`, `relatorio/resultados.md` · ✅ novo padrão do `track.py`: CA 6000, max-dark 20 (2026-12-05) · ⚠️ avisar B, porque muda o vídeo da entrega | A |
| R7(iii) | ≥ 1 oclusão proposital de 10 a 30 quadros | **Anteparo virtual** sobre os clipes gravados (não há regravação) + oclusões naturais do V04 | ✅ `src/experimentos.py oclusao`, conferido com a anotação | B implementa, A analisa |
| R7(métricas) | Erro contra referência à mão, variância, atraso, quadros recuperados | `anotacoes/` (Pessoa B) + `src/experimentos.py anotacao` | ✅ anotação conferida e rastreador × anotação · ✅ usada em (i) e (ii) · ⚠️ corrigir 16 quadros da anotação (fora do mínimo: os experimentos já excluem esses quadros) | B anota, A calcula |
| R8 | Python/OpenCV/NumPy, ≥ 15 fps a 640×480, sem rastreador pronto nem rede neural | ~85 fps a 960×540 | ✅ · ⚠️ B mede a 640 px no notebook dele e A registra (Fase 3, B1) | B · A |
| O1 | Relatório da Opção 01: comparação CV × CA, efeito de Σd na suavidade e no atraso, comportamento em oclusões de diferentes durações e **erro da predição a k quadros** | (ii) compara CV × CA e o efeito de Σd; (iii) cobre as oclusões. O erro a k quadros é uma tarefa da Fase 2 | ✅ CV × CA, Σd e oclusões · ✅ erro da predição a k quadros (`experimentos.py predicao`) | A |
| E1 | Relatório PDF de 4 a 6 páginas | — | ❌ | A (B revisa) |
| E2 | Código público + README (rodar com vídeo gravado) + vídeos da dupla (ou link) | Repositório `micaiasdev/Filtro-de-Kalman` (público); README de ping-pong | ✅ vídeos no Google Drive, link no README (A5 ainda registra o fps) | B · A |
| E3 | Vídeo de 1 a 3 min com sobreposições e trecho de oclusão | — | ❌ | A (B escolhe a jogada) |

Pesos da nota: Kalman 30% · integração e falhas 20% · experimentos 30% · clareza 20%.

---

## 2. Material

| Clipe | Situação | Serve para | Observação |
|---|---|---|---|
| V01 calibração (28 s) | ✅ | Faixa HSV, Σm parado, escala | Bola H 16–20; centroide parado varia 0,1–0,9 px; diâmetro 13–30 px = 40 mm |
| V02 quiques (3 takes) | ✅ | Atraso no quique (exp. ii), aceleração constante e detecção de quique (Fase 5) | — |
| V03 rolando (23 s) | ⚠️ **limitado** | Exp. (i) e (ii) | Só **1 passagem limpa**: a bola rola de verdade nos quadros 175–267 (620 → 119 px/s) e para no q~268, quando bate na rede (evento anotado no q269). Como a câmera está na diagonal, "y constante" não vale. O ruído é medido em relação à curva suave da trajetória (0,17 px em relação a uma parábola; 0,87 px em relação a uma reta, por causa da lente). Os voos do V02 completam os dados |
| V04 pontos (take1, take2, take2(1)) | ✅ | Falhas naturais (mão, corpo), distratores (pele, raquete), vídeo de entrega, placar (Fase 6) | O `take2(1)` **não é** um pedaço do take2: é outro take. Sugestão: renomear para `take3` (o `anotacoes.csv` cita "take2" duas vezes; confirmar qual). A referência manual do V04 é do `V04_pontos_take2_60fps.MOV` (conferido: contra o `take2(1)` nada bate) |
| V05 oclusão | ❌ **não será gravado** | Exp. (iii) | Substituído pelo **anteparo virtual**: um retângulo cinza pintado antes do detector, com a mesma passagem sem anteparo como gabarito. Detalhes em `orientacoes.md`, seção 3.1 |
| V06, V07 | ❌ não serão gravados | — | — |
| OSAI OpenTTGames | ✅ `Downloads\openttgames` | Teste complementar de eventos (Fase 5) | 120 fps, vista lateral, bola branca. Bola marcada só em volta de cada quique ou rede (−4 a +12 quadros) |

### Restrição: não há regravação
Os clipes ficam como estão, com a câmera **na diagonal**. Consequências:
- **Oclusão proposital:** feita com o anteparo virtual (declarado no relatório).
- **Ruído e atraso:** medidos em relação a retas, a curvas ajustadas e à anotação manual, em vez do "y constante" do roteiro.
- **Placar:** a homografia do tampo (Fase 4) compensa a perspectiva. O quique ainda aparece como
  inversão do movimento vertical na imagem.
- **Validação do placar:** com os pontos falados nos V04, os quiques do V02 e os eventos da OSAI.

---

## 3. Papéis da dupla

### Pessoa A: Filtro, Experimentos e Regras
- **Dona de:** `src/kalman.py`, `tests/test_kalman.py`, a classe `BallTracker` em `src/track.py`
  e os futuros `src/experimentos.py`, `src/eventos.py` e `src/placar.py`; desde 2026-12-07, também o README.
- **Mínimo:** justifica o modelo; mede o Σm; roda os experimentos (i), (ii) e (iii) e o erro a k quadros. Desde 2026-12-07, também justifica a faixa HSV e o uso de todos os componentes, faz o vídeo de entrega e cuida do README final.
- **Placar:** velocidade × aceleração constante, detecção de eventos (quique, rede, rebatida) e as regras do ponto.
- **Relatório:** todo o relatório, desde 2026-12-07 (antes: Fundamentação Teórica e Resultados).

### Pessoa B: Visão, Dados e Entrega
- **Dona de:** `src/detector.py`, o laço principal e o desenho em `src/track.py`, `src/annotate.py`,
  os vídeos e a futura ferramenta de geometria da mesa.
- **Mínimo:** fez o anteparo virtual e anotou a referência. Desde 2026-12-07, faz as tarefas manuais da Fase 3: mede o fps no notebook dele, passa as condições de captura, sobe os vídeos e manda o link, escolhe os trechos e quadros e revisa o PDF e o vídeo.
- **Placar:** marca a mesa e a rede na imagem, transcreve os pontos falados nos V04, desenha o placar na tela e cuida do modo ao vivo.
- **Relatório:** revisa o PDF e o vídeo, desde 2026-12-07 (antes: Introdução e Metodologia).

### Os dois juntos
Aula cruzada (seção 6). Desde 2026-12-07, a conclusão e a divisão de tarefas ficam com a Pessoa A, e a Pessoa B revisa.

---

## 4. Fases

### Fase 0: arrumar a casa ✅ (feita)
- Removido todo o experimento de vôlei: calibração da quadra (`court.py`, `calibrate.py`, `config/`),
  detector por movimento, descarte de quadros repetidos e saídas antigas. Os arquivos versionados
  continuam no histórico do git; as saídas antigas foram para a Lixeira.
- `track.py` usa só o detector laranja, processa todos os quadros e aprende o fundo no primeiro
  segundo (já serve para webcam). Largura padrão: 960 px.
- `annotate.py` não descarta quadros e marca **quique** (`k`) e **rede** (`r`), já pensando no placar.
- README reescrito para o ping-pong.
- **Pendente:**
  - fazer o commit e o push ✅ (PR #1);
  - decidir se o PDF do enunciado deve continuar no repositório público;
  - colocar o link dos vídeos.

### Fase 1: pipeline mínimo, sem gravação (≈ 2–3 dias)
| Tarefa | Dono |
|---|---|
| **Anteparo virtual** no `track.py` (`--anteparo x0,y0,x1,y1`): retângulo cinza pintado antes do detector, testado na passagem do V03 ✅ (na main desde 2026-12-03; usado no experimento (iii) no V03 e no V02 e conferido por `tests/test_anteparo.py`) | B |
| Mover `BallTracker` para `src/tracker.py`, para os dois não editarem o mesmo arquivo ✅ | A |
| Registrar a faixa HSV (tabela bola × pele × presilha × parede) e salvar imagens intermediárias: quadro, máscara, máscara após a morfologia → desde 2026-12-07, tarefa A2 da Fase 3, com os quadros escolhidos por B (B4) ✅ | A |
| Justificar "todos os componentes + gating" em vez de "maior componente", mostrando no V04 que o maior seria braço ou raquete. O experimento (i) já dá o número: no V04 take2 inteiro, o maior componente não era o candidato medido em 0,8% dos quadros; no q11239, conferido na imagem, era o cabo da raquete → desde 2026-12-07, tarefa A2 da Fase 3 ✅ | A |
| Visualização: contorno preto no ponto laranja da estimativa ✅ | B |
| Medir o fps com `--width 640` e anotar a máquina → tarefa B1 da Fase 3 | B |
| Escrever a justificativa de x, D(dt), M, Σd = G·σ²·Gᵀ e Σm = σm²·I, e citar o teste contra o OpenCV ✅ (`relatorio/fundamentacao.md`) | A |
| Medir o Σm: bola parada (V01) e bola rolando (desvio em relação à reta, na passagem do V03) ✅ σm = 2 px (`src/medir_ruido.py`) | A |
| Aumentar o `--max-dark` (ex.: 40) e justificar pelo crescimento da região de busca ✅ 30, depois de corrigir a trilha fantasma que bloqueava a bola nova (`src/tracker.py`); 20 com o CA 6000, depois do experimento (ii) | A |

**Pronto quando:** o anteparo virtual funciona e o `track.py` gera o vídeo com as 3 cores e o aviso de "no escuro".

### Fase 2: experimentos mínimos (≈ 3–4 dias)
| Tarefa | Dono |
|---|---|
| Anotar a referência com `annotate.py`: passagem do V03 (quadros ~180–330), V02 take2, marcando os quiques com `k`, e 2 ou 3 jogadas do V04. Entregar os CSVs em `anotacoes/` ✅ (conferida em `relatorio/resultados.md`, seção "Referência manual") | B |
| Corrigir a anotação: V02 q532–552 (cliques fora da bola) e q554–558 (bola à vista marcada invisível); V04 q11114 e q11495 (bola à vista no ar, borrada, marcada invisível). Combinar com A a convenção para a bola na mão, na raquete ou saindo do quadro (hoje marcada invisível). Imagens: `output/experimentos/anotacao/suspeitas_*.png`. Fora do mínimo: os experimentos já excluem esses quadros (`ANOT_ERRADA` em `src/experimentos.py`) | B |
| `src/experimentos.py`: lê os `log.csv` e as anotações e gera gráficos e tabelas em `output/experimentos/` ✅ (`oclusao`, `anotacao`, `sigma_d` e `trajetoria`) | A |
| **(i)** x(t) e y(t) bruto × filtrado; erro médio × referência; variância em torno da reta (bola rolando) ✅ (`src/experimentos.py trajetoria`, `relatorio/resultados.md`): bruta = maior componente do detector, filtradas = CA 6000 e CV 800; também a variância em torno da parábola e o tremor, quadros recuperados e perdidos pelo filtro e o atraso nos voos | A |
| **(ii)** 3 valores de `--sigma-proc` (ex.: 100, 800, 5000): variância, erro, atraso em quadros e comportamento no quique (V02) ✅ (`src/experimentos.py sigma_d`, `relatorio/resultados.md`): CV 100, 800 e 5000 e CA 200, 6000 e 80.000, com as oclusões do (iii) e as retomadas no escuro do V04; o CA 6000 também com σm 1 e 4 e max-dark 20 | A |
| **(iii)** Anteparo virtual com larguras que escondem a bola por ~10, 20, 30 e mais de 30 quadros (V03, V02 e V04): erro da predição, quadros recuperados, se reencontrou a bola e em quantos quadros; mostrar onde falha (oclusão longa, quique atrás do anteparo). Complementar com as oclusões naturais do V04 ✅ (`src/experimentos.py oclusao`, `relatorio/resultados.md`), conferido com a referência manual (`experimentos.py anotacao`) | A |
| **Erro da predição a k quadros** (pedido no relatório da Opção 01): a partir da estimativa de um quadro, prever a posição k quadros à frente só com o modelo, sem medir, e comparar com a anotação; CV 800 × CA 6000; erro por k, separando a bola rolando (V03), os voos e quiques (V02) e o jogo (V04); comparar o erro com a incerteza prevista pela covariância. Opcional, como na extensão sugerida do PDF: prever onde a bola cruza uma linha (a da rede, por exemplo). ✅ feito: `python src/experimentos.py predicao`, seção "Erro da predição a k quadros" do `relatorio/resultados.md`; o opcional não foi feito | A |

**Pronto quando:** `output/experimentos/` responde (i), (ii), (iii) e o erro a k quadros com números.

### Fase 3: entregáveis mínimos (≈ 2–3 dias) ← **ENTREGA MÍNIMA**
Divisão revista em 2026-12-07: a Pessoa B faz as tarefas manuais e manda o resultado de cada uma para a Pessoa A, que escreve e monta tudo. As tarefas B1 a B4 não esperam nada; quanto antes chegarem, menos a Pessoa A espera.

| # | Tarefa | Dono | Espera |
|---|---|---|---|
| B1 | Medir o fps no notebook da Pessoa B: `.venv\Scripts\python src\track.py files\V04_pontos_take2_60fps.MOV --width 640 --no-video` e o mesmo comando sem `--no-video` (o fps sai na última linha); conferir no vídeo se a bola do fundo da mesa continua detectada. Mandar os dois valores, o processador, a memória e o sistema ✅ (ver `anotacoes/medicoes_pessoa_b.md`) | B | — |
| B2 | Passar as condições de captura para a Metodologia: modelo do celular, posição da câmera (altura, distância, ângulo), iluminação e data. A gravação é 1920×1080 a 60 fps ✅ (metadados em `anotacoes/medicoes_pessoa_b.md`) | B | — |
| B3 | Subir os 8 vídeos de `files/` e mandar o link ✅ [Google Drive](https://drive.google.com/drive/folders/1hI6yRyRwKIwhXp1KErJS84v8nhU0duhL?usp=sharing) (o `take2(1)` virou `take3` no Drive) | B | — |
| B4 | Escolher os trechos: uma jogada do V04 para o vídeo, de preferência com a bola passando atrás da mão ou do corpo, e 1 ou 2 quadros com a bola e um distrator (pele, presilha) à vista, para as imagens intermediárias. Mandar o início e o fim da jogada e os números dos quadros ✅ (`anotacoes/trechos_entrega.csv`) | B | — |
| B5 | Revisar o PDF e o vídeo | B | A3, A4 |
| A1 | Erro da predição a k quadros, que o relatório da Opção 01 pede. ✅ feito: `python src/experimentos.py predicao`, seção "Erro da predição a k quadros" do `relatorio/resultados.md` | A | — |
| A2 | Imagens intermediárias (quadro → máscara HSV → máscara após a morfologia) e as justificativas da faixa HSV e de "todos os componentes + gating" (o experimento (i) já dá o número). ✅ feito: `python src/experimentos.py deteccao` (Figura 2, cor de cada objeto, sensibilidade da faixa, com e sem morfologia, e laranja fixo de cada clipe); no relatório, Tabela 1, Figura 2 e seção 4.1 | A | B4 |
| A3 | Relatório em PDF, 4 a 6 páginas: Introdução, Fundamentação, Metodologia (fluxograma captura → detecção → predição → gating → correção → visualização, implementação e condições de captura), Resultados e Discussão, Conclusão, divisão de tarefas e os nomes | A | A1, A2, B1, B2 |
| A4 | Vídeo de 1 a 3 min: a jogada de B4 com as sobreposições, um trecho com o anteparo virtual (como no experimento (iii)) e legendas para as cores e o "no escuro" | A | B4 |
| A5 | README final: link dos vídeos e fps | A | B1, B3 |
| A6 | Mesclar o último PR e enviar no SIGAA: PDF, link do repositório e vídeo | A | B5 |
| — | Aula cruzada (seção 6): a Pessoa B estuda as perguntas do filtro, e os dois ensaiam juntos | Ambos | — |

**Pronto quando:** PDF + código + vídeo enviados no SIGAA.

### Fase 4: geometria da mesa (≈ 1–2 dias)
Para dar ponto, o sistema precisa saber **onde a bola quicou**: em qual lado, no tampo ou fora.
| Tarefa | Dono |
|---|---|
| Ferramenta simples (`src/mesa.py`): clicar uma vez por posição de câmera os 4 cantos do tampo e a base da rede, e salvar em `mesa.json` ✅ implementada em 2026-12-07 (`tests/test_mesa.py` confere a escala e o JSON; falta a Pessoa B rodar e clicar) | B |
| A partir dos cliques: polígono do tampo, linha da rede (lado esquerdo × direito) e homografia do tampo (2,74 × 1,525 m) para converter o ponto do quique em metros | A |

### Fase 5: eventos (≈ 3–4 dias)
| Tarefa | Dono |
|---|---|
| Comparar velocidade × aceleração constante no V02 (gravidade como aceleração constante), que é o que a Opção 01 pede ✅ feito no experimento (ii) (`relatorio/resultados.md`): CV e CA em três níveis de Σd, com o atraso nos voos e os quiques do V02 | A |
| `src/eventos.py`, que olha a trilha do Kalman a cada quadro e detecta:<br>• **quique:** a bola descia e passa a subir, sobre o tampo<br>• **rebatida:** mudança brusca de direção perto de um jogador<br>• **rede:** a bola volta antes de passar da rede<br>• **chão:** a bola passa abaixo do tampo<br>• **bola parada:** na mão, fim de jogada | A |
| Validar os quiques e a rede: com a **OSAI** (eventos anotados, 120 fps, vista lateral), com o V02 (quiques contados) e com as anotações `k`/`r` dos nossos clipes. Métricas: acertos, falsos alarmes, atraso | A |
| Variante do detector para a **bola branca** da OSAI (outra faixa HSV), para testar o pipeline completo lá | B |

### Fase 6: regras e placar (≈ 2–3 dias)
| Tarefa | Dono |
|---|---|
| Transcrever os pontos falados nos V04 ("ponto direita, A") para `anotacoes/pontos_V04.csv` (tempo, lado, tipo) | B |
| `src/placar.py`, uma máquina de estados da jogada: quem bateu por último, quiques de cada lado; tipos A–D dão ponto e o tipo E não dá | A |
| Placar desenhado no vídeo e um log com os pontos marcados | B |
| Avaliar no V04: acerto por tipo (A–D), falsos positivos no tipo E, tempo até marcar o ponto | A |

### Fase 7: tempo real (≈ 1–2 dias)
Sem regravação, "tempo real" quer dizer que o sistema processa **quadro a quadro, sem olhar o
futuro**, mais rápido que o vídeo.
| Tarefa | Dono |
|---|---|
| Demonstração: rodar os V04 em velocidade normal (`--show`), com o placar na tela, a ≥ 15 fps | B |
| Medir a latência (do quique até o placar mudar) e a robustez nas jogadas dos V04 | A |

---

## 5. Entregas entre os dois

- **B → A:** anteparo virtual (Fase 1) ✅, CSVs de referência (Fase 2) ✅, fps, condições de captura, link dos vídeos e trechos escolhidos (Fase 3, B1 a B4), `mesa.json` (Fase 4), `pontos_V04.csv` (Fase 6).
- **A → B:** valores finais de `--sigma-proc`, `--sigma-meas` e `--max-dark` (fim da Fase 2) ✅ viraram o padrão do `track.py` em 2026-12-05 (CA, σd = 6000, σm = 2, max-dark 20), o PDF e o vídeo para a revisão (Fase 3, B5), eventos e placar para desenhar (Fases 5–6).

---

## 6. Aula cruzada: perguntas que os dois precisam saber responder

**A explica para B (filtro):**
1. O que está no vetor de estado e por que medimos só a posição?
2. O que é a matriz D e por que ela muda com o dt?
3. O que Σd representa? O que acontece com Σd muito pequeno (elefante) e muito grande (peixinho-dourado)?
4. Como sai a elipse da região de busca e por que o limiar é 9,21?
5. Por que o resultado bate com o `cv2.KalmanFilter`?

**B explica para A (visão):**
1. Por que HSV e não RGB? Por que H 16–24 e S ≥ 150?
2. Para que servem a abertura e o fechamento?
3. Por que removemos o laranja que está parado no primeiro segundo?
4. Por que o detector devolve todos os componentes e não só o maior?
5. O que acontece quando a bola fica 20 quadros atrás da mão? E 50?

(Para o placar, acrescentar depois: como o quique é detectado e como a máquina de estados decide o ponto.)

---

## 7. Checklist da entrega mínima

- [ ] Relatório de 4 a 6 páginas com as 5 seções, a divisão de tarefas e o nome dos dois
- [ ] Código público com README (rodar a partir de vídeo gravado)
- [x] Vídeos da dupla junto do código ou por link
- [ ] Vídeo de 1 a 3 min com um trecho de oclusão
- [ ] Tabelas e gráficos de (i), (ii) e (iii), com números
- [ ] Erro da predição a k quadros, que o relatório da Opção 01 pede
- [x] fps ≥ 15 a 640×480 registrado
- [ ] Os dois ensaiaram as perguntas da seção 6
