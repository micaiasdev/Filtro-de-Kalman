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
| `src/tracker.py` | Ciclo de vida da trilha: confirmação, gating χ² 99%, "no escuro" e troca por uma bola nova |
| `src/track.py` | Programa principal: captura → detecção → predição → gating → correção → vídeo anotado e `log.csv` |
| `src/annotate.py` | Anotação manual da bola e dos eventos (quique, rede): a referência dos experimentos |
| `src/mesa.py` | Fase 4: marca os 4 cantos do tampo e a base da rede, salva `mesa.json` (base da homografia) |
| `tests/test_kalman.py` | Confere o nosso filtro contra o `cv2.KalmanFilter` (os resultados devem coincidir) |
| `tests/test_tracker.py` | Confere o ciclo de vida da trilha com detecções sintéticas |
| `tests/test_anteparo.py` | Confere o anteparo virtual, o contorno da estimativa e os padrões do `track.py` (num vídeo sintético) |
| `tests/test_mesa.py` | Confere a escala dos cliques e o JSON do `mesa.py` (sem GUI) |
| `tests/test_apresentacao.py` | Confere o filtro e o rastreador em JavaScript da apresentação contra os do Python, quadro a quadro, a oclusão do slide contra a Tabela 4, o laboratório simulado contra a teoria de regime do relatório e as contagens do slide bruta × filtrada contra as regras do experimento (i) (precisa do Node) |
| `src/medir_ruido.py` | Mede o ruído do detector (bola parada no V01, rolando no V03) para escolher o Σm |
| `src/crescimento_busca.py` | Calcula o crescimento da região de busca no escuro (justifica o `--max-dark`) |
| `src/experimentos.py` | Experimentos da Fase 2 (`oclusao`: anteparo virtual no V03 e V02 e falhas naturais do V04; `anotacao`: conferência da referência manual e rastreador × anotação; `sigma_d`: três níveis de Σd nos modelos CV e CA, elefante × peixinho-dourado; `trajetoria`: trajetória bruta do detector × filtrada, com variância, erro contra a anotação, quadros recuperados e atraso; `predicao`: erro da predição a k quadros, CV × CA, e a região de busca depois de k quadros no escuro; `deteccao`: passos intermediários do detector (Figura 2), cor de cada objeto, sensibilidade da faixa HSV e laranja fixo de cada clipe); saída em `output/experimentos/` |
| `anotacoes/` | Referência manual feita com o `annotate.py`: V03 (q180–330), V02 take2 e 2 jogadas do V04 take2, com os quiques e a rede |
| `relatorio/fundamentacao.md` | Rascunho da Fundamentação Teórica: modelo, escolha de Σm e de max-dark, validação |
| `relatorio/resultados.md` | Rascunho dos Resultados e Discussão (figuras em `relatorio/figuras/`) |
| `relatorio/relatorio.html` | Relatório em PDF (4 a 6 páginas), em HTML; `python relatorio/gerar_pdf.py` imprime `output/relatorio/relatorio.pdf` com o Chrome ou o Edge |
| `apresentacao/` | Apresentação em slides HTML (reveal.js), com o filtro rodando no navegador; ver a seção Apresentação |
| `src/apresentacao.py` | Gera o que a apresentação usa: fontes do modelo, figuras, trechos de vídeo em H.264 e dados em JSON |
| `Roteiro_Gravacao.md` | Como os clipes foram (e devem ser) gravados |
| `Plano_de_Trabalho.md` | Fases do trabalho e divisão da dupla |

Os vídeos gravados pela dupla ficam em `files/`. Essa pasta não vai para o GitHub por
causa do tamanho; os originais estão no Google Drive:

<https://drive.google.com/drive/folders/1hI6yRyRwKIwhXp1KErJS84v8nhU0duhL?usp=sharing>

O arquivo `V04_pontos_take2_60fps(1).MOV` (outro take, não um pedaço do take2) foi
renomeado para **take3** no Drive.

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

# 4. marcar a mesa (Fase 4): clique esquerdo nos 6 pontos; s salva o mesa.json
.venv\Scripts\python src\mesa.py files\V04_pontos_take2_60fps.MOV --frame 100
```

Principais opções do `track.py`:

| Opção | Padrão | Significado |
|---|---|---|
| `--model ca` ou `cv` | `ca` | Aceleração constante (segue a gravidade) ou velocidade constante |
| `--sigma-proc` | 6000 no CA, 800 no CV | Ruído de processo Σd (px/s³ no CA, px/s² no CV): pequeno = filtro "teimoso", grande = "nervoso" |
| `--sigma-meas` | 2 | Ruído de medição Σm (px) |
| `--max-dark` | 20 no CA, 30 no CV | Máximo de quadros seguidos só com predição |
| `--width` | 960 | Largura de processamento em pixels |
| `--anteparo` | — | Oclusão virtual `x0,y0,x1,y1` em pixels originais (retângulo cinza antes do detector) |
| `--no-video` | — | Não grava o vídeo, só o `log.csv` |

Os padrões foram escolhidos no experimento (ii) (`relatorio/resultados.md`). Com `--model cv`, o
rastreador volta à configuração usada nos outros experimentos (σd = 800, max-dark 30).

Saída em `output/<clipe>_<modelo>_<sigma>/` (ou `_ant_<x0>_<y0>_<x1>_<y1>` com `--anteparo`): `video.mp4` e `log.csv` (uma linha por quadro).

## Apresentação

Slides em HTML (reveal.js) para a apresentação de até 10 minutos, com vídeos que avançam quadro a quadro e o
filtro rodando no navegador. Ficam em `apresentacao/`, no branch `pessoa-a/apresentacao` (ainda fora da `main`).
As fontes, as figuras e os dados já estão no repositório; os três trechos de vídeo não, e saem dos MOV originais.

### Como rodar, do zero (Windows)

1. Baixe o repositório e passe para o branch da apresentação. Quem já tem o clone roda só `git fetch origin` e o
   `git switch`:

   ```powershell
   git clone https://github.com/micaiasdev/Filtro-de-Kalman.git
   cd Filtro-de-Kalman
   git switch pessoa-a/apresentacao
   ```

2. Crie o ambiente Python, como na seção Instalação, se ainda não tiver o `.venv`.
3. Do Google Drive (link na seção Estrutura), copie para a pasta `files/` os três vídeos que os slides usam:
   `V02_quiques_take2_60fps.MOV`, `V03_rolando_take1_60fps.MOV` e `V04_pontos_take2_60fps.MOV` (este é o take2
   original, e não o que o Drive chama de take3).
4. Gere os trechos de vídeo. O script lê cada MOV desde o começo, então leva alguns minutos; no fim, ele confere
   cada trecho e imprime a distância ao cache. Saem ~26 MB em `apresentacao/videos/`, que não vão para o git:

   ```powershell
   .venv\Scripts\python src\apresentacao.py videos
   ```

5. Abra a apresentação. O comando sobe um servidor local e abre o navegador em
   <http://127.0.0.1:8000/apresentacao/> (ou na próxima porta livre); Ctrl+C no terminal fecha o servidor:

   ```powershell
   .venv\Scripts\python apresentacao\abrir.py
   ```

Cuidados:

- **Abra sempre pelo `abrir.py`.** Aberto com dois cliques no `index.html`, o navegador bloqueia as fontes e
  os módulos JavaScript.
- **Navegador:** use o Chrome ou o Edge, onde a apresentação foi testada.
- **Internet:** precisa dela, porque o reveal.js, o KaTeX e o D3 vêm de CDN.
- **Sem Windows ou sem os MOV:** o passo 4 não roda, porque o recorte usa o codificador H.264 do Media
  Foundation, que só existe no Windows. Os slides abrem do mesmo jeito, mas os de vídeo (1, 10, 11 e 12) mostram
  um aviso no lugar da imagem. Basta copiar os três MP4 de `apresentacao/videos/` de quem já os gerou para a mesma
  pasta.
- **Para refazer tudo:** `src\apresentacao.py` sem etapa refaz também as fontes, as figuras e os dados.
  Isso pede os caches dos experimentos em `output/` e não é preciso para apresentar.
- **PDF de reserva:** `.venv\Scripts\python apresentacao\abrir.py --pdf` imprime os 15 slides, um por página,
  em `output/apresentacao/apresentacao.pdf` (fora do git), pelo Chrome ou pelo Edge, sem abrir janela. Os vídeos
  saem parados num quadro, e o slide 12 no fim da jogada, com o gráfico inteiro. O PDF traz sempre todos os
  slides, mesmo os ocultos com a tecla M.

### Teclas e demonstrações

- **Navegação:** as setas passam os slides, **S** abre a janela do apresentador (notas, tempo de cada slide e
  cronômetro; permita a janela pop-up) e **O** mostra todos os slides.
- **Cronômetro:** fica no canto de baixo, ao lado do número do slide. Começa ao sair da capa, para no Obrigado
  e fica vermelho depois dos 10 minutos. Voltar à capa o pausa sem zerar; **Z** o zera.
- **Ocultar slides:** **M** abre a lista dos slides, com o tempo de cada um nas notas e o total previsto.
  Desmarcar um slide o tira da apresentação, da numeração e da barra de progresso; marcar o põe de volta no lugar.
  A escolha fica salva no navegador e vale também para a janela do apresentador. Ela depende do endereço: se o
  `abrir.py` abrir em outra porta (8001, com a 8000 ocupada), a lista começa de novo com todos os slides.
- **Slides com vídeo:** **espaço** ou **K** toca e pausa, **vírgula** e **ponto** andam 1 quadro, **J** e
  **L** andam 10 e **H** volta ao início do trecho.
- **Filtro dos slides:** é o `apresentacao/js/kalman.js` e o `tracker.js`, a tradução do `src/kalman.py` e do
  `src/tracker.py`, conferida pelo `tests/test_apresentacao.py`.
- **Laboratório simulado (slide 9):** uma bola com a gravidade e a restituição do V02 passa pelo filtro sozinho
  (`apresentacao/js/simulacao.js`). Passar o mouse nos gráficos mostra aquele quadro na cena; com o foco neles
  (Tab), as setas andam quadro a quadro.
- **Oclusão (slide 11):** arraste o retângulo cinza ou puxe um canto. Com o foco nele (Tab), as setas o
  movem, Shift e as setas mudam o tamanho, e Esc devolve as setas aos slides.
- **Bruta × filtrada (slide 12):** o gráfico da altura da bola se desenha junto com o vídeo, para a frente e
  para trás, e um clique nele leva o vídeo àquele quadro. Os botões trocam o modelo da filtrada (CV 800 ou
  CA 6000), e as contagens embaixo do vídeo seguem as regras do experimento (i) (`apresentacao/js/comparacao.js`).
  Um clique num item da legenda embaixo do vídeo tira ou põe aquela marcação, e o último botão tira ou põe todas.
- **Experimentos (slide 13):** a seta para a direita revela um painel por vez, com os números do relatório
  (`apresentacao/dados/resultados.json`); passar o mouse num ponto ou numa linha mostra os valores.

## Cores do vídeo de saída

- **Azul:** medição do detector
- **Vermelho:** predição e região de busca (elipse)
- **Laranja:** estimativa corrigida e trajetória
- **Cinza:** candidatos descartados pela região de busca

Uma faixa vermelha embaixo indica que o filtro está "no escuro" (só predição). No `log.csv`, o
status `nova_trilha` marca o quadro em que uma bola nova substituiu a trilha que estava no escuro.
