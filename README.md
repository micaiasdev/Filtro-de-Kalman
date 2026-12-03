# Rastreamento da bola de ping-pong com filtro de Kalman

Trabalho final de Visão Computacional (UFPI, 2026.2), **Opção 01**: rastreamento de um
objeto colorido com oclusões e predição de trajetória.

Um detector por cor (HSV) encontra a bola laranja, e um filtro de Kalman implementado
pela dupla suaviza a trajetória e segue a bola durante as oclusões. O objetivo final é
**calcular o placar da partida em tempo real**.

> Em construção. Primeiro vem a entrega mínima (rastreamento, oclusão e experimentos);
> depois a detecção de quique e o placar. O passo a passo está em `Plano_de_Trabalho.md`.

## Instalação

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Estrutura

| Arquivo | O que faz |
|---|---|
| `src/kalman.py` | Filtro de Kalman da dupla (modelos de velocidade e de aceleração constante, dt variável, região de busca) |
| `src/detector.py` | Detector da bola laranja: HSV + morfologia + componentes conectados + centroide |
| `src/track.py` | Programa principal: captura → detecção → predição → gating → correção → vídeo anotado e `log.csv` |
| `src/annotate.py` | Anotação manual da bola e dos eventos (quique, rede): a referência dos experimentos |
| `tests/test_kalman.py` | Confere o nosso filtro contra o `cv2.KalmanFilter` (os resultados devem coincidir) |
| `Roteiro_Gravacao.md` | Como os clipes foram (e devem ser) gravados |
| `Plano_de_Trabalho.md` | Fases do trabalho e divisão da dupla |

Os vídeos gravados pela dupla ficam em `files/`. Essa pasta não vai para o GitHub por
causa do tamanho (link: _a definir_).

## Uso

```powershell
# 1. validar o filtro
.venv\Scripts\python tests\test_kalman.py

# 2. rastrear a partir de um vídeo gravado
.venv\Scripts\python src\track.py files\V04_pontos_take1_60fps.MOV --show

# 2b. rastrear ao vivo pela webcam (comece com a cena vazia por ~1 s)
.venv\Scripts\python src\track.py 0 --show

# 3. anotar a referência manual (1 a cada 3 quadros)
.venv\Scripts\python src\annotate.py files\V03_rolando_take1_60fps.MOV --step 3
```

Principais opções do `track.py`:

| Opção | Padrão | Significado |
|---|---|---|
| `--model cv` ou `ca` | `cv` | Velocidade constante ou aceleração constante (gravidade) |
| `--sigma-proc` | 800 | Ruído de processo Σd: pequeno = filtro "teimoso", grande = "nervoso" |
| `--sigma-meas` | 2 | Ruído de medição Σm (px) |
| `--max-dark` | 15 | Máximo de quadros seguidos só com predição |
| `--width` | 960 | Largura de processamento em pixels |
| `--anteparo` | — | Oclusão virtual `x0,y0,x1,y1` em pixels originais (retângulo cinza antes do detector) |
| `--no-video` | — | Não grava o vídeo, só o `log.csv` |

Saída em `output/<clipe>_<modelo>_<sigma>/` (ou `_ant_<x0>_<y0>_<x1>_<y1>` com `--anteparo`): `video.mp4` e `log.csv` (uma linha por quadro).

## Cores do vídeo de saída

- **Azul:** medição do detector
- **Vermelho:** predição e região de busca (elipse)
- **Laranja:** estimativa corrigida e trajetória
- **Cinza:** candidatos descartados pela região de busca

Uma faixa vermelha embaixo indica que o filtro está "no escuro" (só predição).
