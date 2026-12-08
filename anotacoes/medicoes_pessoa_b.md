# Medições da Pessoa B — Fase 3 (entrega mínima)

Autor: Luis Felipe Ferreira de Castro (Pessoa B). Data: 2026-12-07.

Este arquivo reúne o que a Pessoa B mediu/escolheu para a Pessoa A usar no relatório
(A3), no vídeo (A4) e no README (A5). Dados brutos em `anotacoes/trechos_entrega.csv`;
imagens em `relatorio/figuras/b4_*.png`.

## B1 — fps a 640 px (V04 take2, CA 6000, σm = 2, max-dark 20)

Comando, com a largura de trabalho `--width`; o fps é a última linha do `track.py`:

| Largura | Altura | fps só com `--no-video` | fps gravando vídeo | Observação |
|---|---|---|---|---|
| 640 | 360 | **64,6** | **59,5** | 16:9 → 640×360. A bola do fundo (pequena) se perde em parte |
| 854 | 480 | **55,5** | — | 854×480. Mantém a bola do fundo |

Máquina: **Acer Nitro ANV15-41**, AMD **Ryzen 7 7735HS** (8 núcleos / 16 threads),
**15,3 GB** de RAM, **Windows 11** (10.0.26200, 64 bits). Todos os valores ficam bem
acima do mínimo de 15 fps.

**Detecção na bola do fundo (largura de trabalho).** Nos 333 quadros anotados com a
bola visível do V04 take2:

| Largura | Com candidato do detector | Bola pequena (< 7 px de diâmetro a 960) |
|---|---|---|
| 640 | 97,6% | **82%** |
| 854 | 99,7% | **98%** |

Os limites de área do detector (`min_area = 6 px`) foram calibrados a 960 px. A 640 a
área da bola cai para ~44%: a menor bola do fundo (3,7–4,2 px de diâmetro a 960) fica
abaixo do limite. Exemplo: no **q342** a 640 o detector não acha a bola e a trilha fica
"NO ESCURO" (imagem `output/b1_640_frame_q342.png`, não versionada). A 854 isso quase
não acontece.

**Sugestão para o A3/A5:** registrar os dois números e explicar que o vídeo é 16:9 —
a 640 px de largura sai **640×360** (64,6 fps sem gravar, 59,5 com vídeo); a **854×480**
sai a **55,5 fps** e mantém a bola do fundo. Assim o requisito "≥ 15 fps" é atendido com
folga em qualquer das duas.

## B2 — condições de captura

Extraído dos metadados dos próprios `.MOV` (átomo `moov`) e do vídeo:

| Campo | Valor |
|---|---|
| Aparelho | Apple **iPhone 12** (câmera traseira) |
| Lente | `iPhone 12 back camera 1.55mm f/2.4` → **ultra-wide 0,5×** |
| Software | iPhone OS **18.6.2** (build 22G100) |
| Data/hora | **2026-12-01, 11:15 (−03:00)** (os arquivos foram copiados em 02/12) |
| Resolução | **1920×1080** |
| Taxa de quadros | **59,96–59,97 fps** (nominal 60, não exato) |
| Altura da câmera | **1,5 m** |
| Distância | **40 cm** (assumida câmera → borda próxima da mesa) |
| Ângulo | não informado — a câmera está na **diagonal**, levemente para baixo |
| Iluminação | não informada — luz interna do ambiente |

## B4 — trechos escolhidos (V04 take2)

- **Jogada para o vídeo:** **q11117–11318** (~3,4 s). Rally com 4 quiques
  (q11150, q11198, q11246, q11294) e um smash perto do q11310.
- **Perto do corpo:** **q11288–11296** (9 quadros no escuro; a trilha reencontra a bola
  em q11297). Ressalva: há um quique em q11294, então a escuridão vem da mudança de
  direção, não de uma oclusão física. A oclusão do vídeo (A4) continua sendo o
  **anteparo virtual**.
- **Quadros com distrator** (para as imagens intermediárias do A2, `quadro → máscara HSV
  → máscara após a morfologia`):
  - **q11240**: bola + cabo de madeira/mão, 2 candidatos, distrator a 703 px.
  - **q11420**: bola + mão/raquete ao fundo, 2 candidatos, distrator a 452 px.

Arquivos (versão a 960 px de largura):

| Arquivo | Conteúdo |
|---|---|
| `relatorio/figuras/b4_quadro_q11240.png` | quadro inteiro do q11240 |
| `relatorio/figuras/b4_quadro_q11420.png` | quadro inteiro do q11420 |
| `relatorio/figuras/b4_distrator_q11240.png` | recorte com a bola e o cabo/mão |
| `relatorio/figuras/b4_distrator_q11420.png` | recorte com a bola e a mão/raquete |

(Dados em `anotacoes/trechos_entrega.csv`, tempos calculados a 59,97 fps.)

## Fase 4 — `mesa.json` (geometria da mesa)

A ferramenta `src/mesa.py` foi implementada e o `mesa.json` foi salvo (quadro 0 do
`V04_pontos_take2_60fps.MOV`, 1920×1080). Conferência geométrica feita:

- Os 4 cantos formam um quadrilátero **convexo** e batem com o tampo na imagem.
- Com a homografia e a correspondência abaixo, a **rede cai no meio do comprimento**:
  `rede_esquerda → (1,35 m; 0,03 m)` e `rede_direita → (1,34 m; 1,53 m)`. Isto é,
  x ≈ 1,34 m (ideal 1,37) e y cobrindo a largura (0 a 1,525 m) — erro de ~3 cm.
- Correspondência usada (comprimento em **x**, largura em **y**):
  `fundo_esquerdo = (0, 0)`, `fundo_direito = (0, 1,525)`,
  `frente_direito = (2,74, 1,525)`, `frente_esquerdo = (2,74, 0)`.

Observação: os rótulos são só a ordem dos cliques; o canto `frente_esquerdo` fica em
y = 1079 (quase na borda inferior), mas dentro do quadro. A conferência completa pode ser
refeita com `python src/mesa.py ... --frame 0` e a imagem `output/mesa_check.png`.

## Pendências da Pessoa B

- **B3 (feito):** os 8 vídeos de `files/` (~843 MB) estão no Google Drive:
  <https://drive.google.com/drive/folders/1hI6yRyRwKIwhXp1KErJS84v8nhU0duhL?usp=sharing>
  O `V04_pontos_take2_60fps(1).MOV` foi renomeado para **take3** no Drive. O link já está
  no `README.md`. Os quadros e recortes do B4 também estão no repositório.
- **B5:** revisar o PDF (A3) e o vídeo (A4) quando a Pessoa A entregar.
