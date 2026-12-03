# Rastreamento da bola de vôlei de praia com filtro de Kalman

Trabalho final de Visão Computacional (UFPI, 2026.2). Um detector por movimento e
cor encontra a bola, um filtro de Kalman implementado pela equipe suaviza e prevê a
trajetória, e a homografia da quadra decide onde a bola pousou.

> Em construção: falta a detecção do pouso, a decisão de ponto e os experimentos.

## Instalação

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Estrutura

| Arquivo | O que faz |
|---|---|
| `src/kalman.py` | Filtro de Kalman próprio (modelos CV e CA, dt variável, gating) |
| `src/detector.py` | Detector da bola (MOG2 + morfologia + HSV) e filtro de quadros duplicados |
| `src/court.py` | Quadra: distorção da lente, homografia imagem→chão, máscara dos logotipos, dentro/fora |
| `src/calibrate.py` | Marcação das faixas da rede e dos pontos da quadra (uma vez por câmera) |
| `src/annotate.py` | Anotação manual da bola e dos pousos (referência dos experimentos) |
| `src/track.py` | Programa principal: rastreia e grava vídeo anotado e `log.csv` |
| `tests/test_kalman.py` | Confere nosso filtro contra `cv2.KalmanFilter` |
| `tests/test_court.py` | Confere a lente e a homografia com uma câmera sintética |

## Uso

```powershell
# 1. validar o filtro e a geometria
.venv\Scripts\python tests\test_kalman.py
.venv\Scripts\python tests\test_court.py

# 2. calibrar a quadra (uma vez por ângulo de câmera)
.venv\Scripts\python src\calibrate.py CAMINHO\video.mp4 --out config\camera_A.json --court 8 16

# 3. anotar a referência (posição da bola e pousos)
.venv\Scripts\python src\annotate.py CAMINHO\video.mp4 --step 2

# 4. rastrear (a partir de vídeo gravado ou da webcam: use 0 no lugar do caminho)
.venv\Scripts\python src\track.py CAMINHO\video.mp4 --calib config\camera_A.json --model cv --sigma-proc 800 --show
```

### Calibração

A quadra tem a medida padrão do vôlei de praia (16 × 8 m, rede em 8 m). A ferramenta pede,
em etapas (pule com `s` tudo o que não aparece):

1. **Faixas da rede** (de cima e de baixo): 6 ou mais cliques ao longo de cada uma, de ponta
   a ponta. São retas no mundo. A curvatura que mostram na imagem dá a **distorção da lente**
   (grande-angular, tipo barril), pelo modelo de divisão `p_sem = c + (p − c)/(1 + λr²)`
   ajustado pelo método das retas de prumo. O encontro das duas dá o **ponto de fuga** da
   direção da rede.
2. **Pontos de referência** com coordenadas conhecidas (rede × lateral, cantos).
3. **Um ponto qualquer** de cada linha da quadra visível (lateral esquerda/direita, fundos).
   Serve quando o canto dessa linha está fora da imagem.

A homografia sai de um DLT normalizado que aceita os três tipos de restrição: ponto = 2
equações, ponto de linha = 1, ponto de fuga = 2. São necessárias pelo menos 8. **Nunca
marque a borda da imagem no lugar de um ponto escondido.** Os pontos de referência pulados
são estimados e gravados em `points_estimated`; `lens_lambda` guarda a distorção. Depois das
faixas, a tela mostra a imagem corrigida: as linhas amarelas devem ficar retas e em cima das
fitas. A tecla `v` mostra a quadra inteira.

| Câmera | Lente (λ) | Restrições | Incerteza (Monte Carlo, mediana / p90) |
|---|---|---|---|
| A | sem correção (falta marcar as faixas) | 4 pontos | ~0,2 m perto da rede, ~0,3 m perto da câmera |
| B | −0,30 (faixas: −0,305 e −0,289) | 3 pontos + lateral direita + ponto de fuga | 0,08–0,18 m / 0,15–0,34 m |

Na câmera B o cruzamento da rede com a lateral direita fica fora da imagem e é deduzido.

Cores no vídeo de saída: **azul** = medição, **vermelho** = predição e região de busca,
**laranja** = estimativa corrigida e trajetória. Uma faixa vermelha embaixo indica
"no escuro" (só predição).
