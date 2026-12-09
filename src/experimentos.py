"""Experimentos da Pessoa A (Fase 2). Resultados em output/experimentos/.

Uso:
    python src/experimentos.py oclusao [--refazer]
    python src/experimentos.py anotacao [--refazer]
    python src/experimentos.py sigma_d [--refazer]      (depois dos dois acima)
    python src/experimentos.py trajetoria [--refazer]   (depois do anotacao)
    python src/experimentos.py predicao [--refazer]     (reaproveita as rodadas do trajetoria)
    python src/experimentos.py deteccao [--refazer]

Passos do detector e faixa HSV (Figura 2 do relatório)
------------------------------------------------------
Nos dois quadros do V04 take2 com distrator escolhidos no B4, a Figura 2 mostra o quadro, a máscara HSV e a
máscara depois do fechamento e da abertura, recortadas em volta da bola e do distrator. A faixa é conferida
de três jeitos: (1) a cor do miolo da bola nos quadros anotados e a de caixas desenhadas dentro de cada objeto
que poderia se passar pela bola (CAIXAS_COR); (2) um limite da faixa por vez, um passo para dentro e um para
fora (VARIACOES_HSV), e também o padrão sem a morfologia: a bola continua detectada nos quadros anotados? Em
quantos quadros aparece candidato a mais? (3) o laranja fixo que o track.py aprende no início de cada clipe.

Erro da predição a k quadros (relatório da Opção 01)
----------------------------------------------------
Quanto a predição erra quando o filtro olha k quadros à frente só com o modelo, sem medir, como numa
oclusão de k quadros. Partida: cada quadro em que a trilha já estabelecida mediu a bola. Dali o filtro
repete k vezes a etapa de predição (x⁻ = D·x, Σ⁻ = D·Σ·Dᵀ + Σd), e a posição prevista é comparada com a
anotação do quadro t + k, para k = 1 a 30 (0,5 s). O log.csv não tem o estado inteiro (falta a aceleração
do CA) nem a covariância. Por isso o rastreador do track.py (tracker.BallTracker) roda aqui de novo, sobre
os candidatos em cache, e cada rodada é conferida, quadro a quadro, contra o log.csv da rodada do (i).
Configurações do (i): CV 800 e CA 6000. Cenários: a bola rolando (V03), o voo livre entre dois quiques
(V02), o voo com um quique no caminho (V02) e o jogo (V04). Para cada k: a mediana e o p90 do erro, o raio
da região de busca (χ² 99%) depois de k quadros no escuro e a fração das anotações que caem dentro dela.
Se a covariância declarar a incerteza que o filtro de fato tem, essa fração fica perto de 99%.

(i) Trajetória bruta do detector x trajetória filtrada
------------------------------------------------------
A trajetória bruta é a do detector sozinho: em cada quadro, o centroide do
maior componente conectado (a medição definida no enunciado), sem filtro e sem
região de busca. A filtrada é a estimativa do rastreador (medindo ou só
predizendo, no escuro), com os padrões do track.py para cada modelo depois do
(ii): CA 6000 com max-dark 20 e CV 800 com max-dark 30 (CONFIGS_I).
    1. variância da posição na bola rolando (V03): desvio perpendicular à
       reta e à parábola ajustadas à trajetória (como no medir_ruido.py) e o
       tremor std(Δ²)/√6. Separa o que a trajetória tem de curva real (lente,
       perspectiva), que o filtro deve manter, do ruído, que ele deve cortar;
    2. cobertura e erro médio contra a anotação, nos quadros com a bola
       visível (V03, V02, V04): quantos quadros cada trajetória tem perto da
       bola, os quadros que o filtro recupera (o detector não achou nada e a
       predição está na bola) e os que perde (o detector achou a bola, mas a
       região de busca a recusou); o erro com o filtro medindo e no escuro;
    3. atraso introduzido pelo filtro nos voos do V02 (como no (ii));
    4. no V04 take2 inteiro: quantos quadros têm mais de um candidato e se o
       maior componente é o candidato que a trilha mede.

(ii) Ruído de processo: elefante x peixinho-dourado, e CV x CA
---------------------------------------------------------------
Σd diz quanto o movimento real pode fugir do modelo a cada quadro. Pequeno: o
filtro confia no modelo (elefante): a estimativa treme pouco, mas atrasa
quando a bola acelera e a região de busca é estreita. Grande: o filtro segue a
medição (peixinho-dourado): copia o ruído, quase não atrasa e a região de
busca é larga. Três níveis para cada modelo (CONFIGS_II), com σm = 2:
    1. teoria em regime permanente: raio da busca, ruído e tremor que passam
       para a estimativa, atraso e inovação sob a gravidade medida no V02;
    2. variância: tremor std(Δ²)/√6 da medição e da estimativa (V03 rolando,
       V02 longe dos quiques);
    3. erro e cobertura contra a anotação (V03, V02, V04);
    4. atraso nos voos do V02: velocidade estimada x derivada da parábola
       ajustada ao detector; e o teste de consistência quadro a quadro (NIS);
    5. comportamento nos quiques do V02;
    6. as oclusões do experimento (iii) refeitas com cada configuração;
    7. o preço da região de busca larga: retomadas da mesma trilha depois de
       muito tempo no escuro e com salto grande, no V04 take2 inteiro,
       conferidas na imagem (RETOMADA_CONFERIDA);
    8. o candidato (CA 6000) com σm 1 e 4 e com max-dark 20.

(iii) Oclusão proposital com o anteparo virtual
------------------------------------------------
Durante a oclusão o filtro só prediz (x⁻ = D·x, Σ⁻ = D·Σ·Dᵀ + Σd). A predição
de velocidade constante (CV) erra pelo quanto o movimento real se afasta de
uma reta percorrida com velocidade constante; a região de busca (χ² 99%)
cresce com Σ⁻. A bola é reencontrada pela MESMA trilha se, ao reaparecer,
cair dentro da região de busca; senão, uma trilha nova a assume (ou a trilha
é perdida). Quatro situações, da mais fácil para a mais difícil para o CV:

    a) V03, bola rolando (desaceleração pequena): oclusões de ~10, 20, 30 e
       45 quadros, todas começando no mesmo quadro (mesmo estado do filtro).
       Mais um caso de falha: a bola PARA atrás do anteparo.
    b) V02, bola em voo (gravidade): oclusões de 8, 12 e 16 quadros centradas
       no ápice do voo mais longo e uma de 4 quadros na subida (no ápice a bola
       quase não se move, e um anteparo que a cubra inteira esconde no mínimo
       ~8 quadros). Só pela gravidade (crescimento_busca.py), a bola sairia da
       região de busca depois de ~8 a 10 quadros.

O erro da predição ao reaparecer é decomposto em três termos. Se o filtro
para de medir no quadro k0 com erro de posição e0 e erro de velocidade δv, e
a bola tem aceleração a (que o CV não modela), depois de t segundos:

    erro(t) = e0 + δv·t − ½·a·t²

O δv não é ruído: um filtro CV que segue uma bola acelerada fica, em regime
permanente, com a velocidade atrasada (calculado em lag_regime).
    c) V02, quique atrás do anteparo (impulso: a velocidade inverte num quadro).
    d) V04, falhas naturais de medição nos três takes de pontos (mão, corpo,
       borrão, saída do quadro, mudança brusca): sem anteparo e sem referência.

Referência: a posição da bola no vídeo SEM anteparo, dada pelo detector (o
candidato mais perto da estimativa da rodada sem anteparo). No V03, esse
detector erra ~0,2 px (medir_ruido.py), então serve como "verdade".
Quadros escondidos: o detector, rodando no quadro com o anteparo pintado
exatamente como o track.py pinta, não encontra a bola perto da referência.
O anteparo de cada caso é dimensionado automaticamente para esconder o número
de quadros desejado.

Referência manual (anotação da Pessoa B, src/annotate.py)
---------------------------------------------------------
A anotação também é uma medição, com erro próprio. Se o erro do clique e o do
filtro são independentes, os quadrados se somam (erro medido² = erro real² +
erro do clique²): a anotação só serve de "verdade" para erros bem maiores que
o do clique. Por isso ela é conferida antes de ser usada:
    1. mesmo quadro: o annotate.py pula para o quadro (busca no vídeo) e o
       track.py lê em sequência; a anotação deslocada de -3 a +3 quadros deve
       bater melhor com o detector no deslocamento 0;
    2. precisão: diferença anotação - detector (viés e espalhamento) e, no V03,
       o tremor do clique de quadro a quadro (2ª diferença, como no Σm);
    3. anotações suspeitas, conferidas na imagem (ANOT_ERRADA, ANOT_AMBIGUA).
Depois, com σm = 1, 2, 4 e 8, cada quadro anotado vira uma categoria: a trilha
mediu a bola ou outro objeto; ficou no escuro com a bola detectada (fora da
região de busca) ou não detectada; não tinha trilha; ou mediu algo com a bola
invisível. Também: se cada trilha nova nasce na bola, o erro da medição e da
estimativa nos quadros em que todos os σm mediram a bola, o experimento (iii)
refeito contra a anotação e os quiques/rede anotados x quebras da trilha.
"""
import argparse
import copy
import csv
import glob
import os
import pickle
import shutil
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import patheffects as pe  # noqa: E402

from crescimento_busca import semi_axes  # noqa: E402
from detector import ColorBallDetector, Detection  # noqa: E402
from kalman import KalmanFilter  # noqa: E402
from medir_ruido import detect_all, perp_residual  # noqa: E402
from track import ANTEPARO_COLOR, scale_rect  # noqa: E402
from tracker import CHI2_99, BallTracker  # noqa: E402

SRC = os.path.dirname(os.path.abspath(__file__))
WIDTH, FPS, BALL_MM = 960, 60.0, 40.0
OUT = os.path.join("output", "experimentos")
FIG_RELATORIO = os.path.join("relatorio", "figuras")       # figuras que vão para o relatório (versionadas)
# Configuração comum das rodadas (a do cabeçalho de relatorio/resultados.md), fixada aqui em vez de vir dos
# padrões do track.py, que mudaram depois do (ii): assim os números registrados continuam reproduzíveis.
# Cada rodada passa só o que varia, e o argparse fica com a última ocorrência de cada opção.
COMUM = ["--model", "cv", "--sigma-proc", 800, "--sigma-meas", 2, "--max-dark", 30]
FIGS_OCLUSAO = ["erro_v03_rolando.png", "erro_v02_voo.png", "serie_v02_quique.png", "serie_v03_parada.png",
                "cena_v03_30.png", "cena_v02_apice_12.png", "v04_falhas_naturais.png"]

V02 = "files/V02_quiques_take2_60fps.MOV"
V03 = "files/V03_rolando_take1_60fps.MOV"
V04 = {"take1": "files/V04_pontos_take1_60fps.MOV",
       "take2": "files/V04_pontos_take2_60fps.MOV",
       "take3": "files/V04_pontos_take2_60fps(1).MOV"}

# ---- (iii-a) V03: a bola rola da direita para a esquerda, desacelerando de ~430 para
# ~130 px/s entre os quadros 180 e 267, e para no quadro ~268 ao bater na rede
# (evento "rede" no q269 da anotação).
V03_TRECHO = (190, 340)
V03_INICIO = 200            # bola a ~300 px/s, trilha confirmada há ~20 quadros
CASOS_V03 = [("v03_10", 10, 30), ("v03_20", 20, 30), ("v03_30", 30, 30),
             ("v03_45", 45, 30), ("v03_45_md60", 45, 60)]
V03_PARADA = (255, 332)     # anteparo cobre o fim do trajeto: a bola para atrás dele
# ---- (iii-b, c) V02 take2: voo mais longo entre os quiques dos quadros ~401 e ~434
V02_TRECHO = (390, 445)
V02_VOO = (403, 431)        # bola no ar (para estimar a gravidade na imagem)
V02_APICE = 417
V02_SUBIDA = 406            # início da oclusão curta, com a bola subindo rápido
CASOS_V02_VOO = [("v02_subida_4", V02_SUBIDA, 4, "start"), ("v02_apice_8", V02_APICE, 8, "center"),
                 ("v02_apice_12", V02_APICE, 12, "center"), ("v02_apice_16", V02_APICE, 16, "center")]
V02_QUIQUE = 401            # quadro em que a bola toca a mesa

# ---- referência manual: um CSV do annotate.py por vídeo (coordenadas da resolução original)
ANOT = {"V03": (V03, "anotacoes/V03_rolando_take1_60fps.csv"),
        "V02": (V02, "anotacoes/V02_quiques_take2_60fps.csv"),
        "V04": (V04["take2"], "anotacoes/V04_pontos_take2_60fps.csv")}
# Quadros deixados fora das métricas, todos conferidos na imagem (anotacao/suspeitas_*.png):
ANOT_ERRADA = {"V02": set(range(532, 559)),   # cliques a 25–117 px da bola (q532–552); bola à vista marcada invisível (q554–558)
               "V04": {11114, 11495}}         # bola à vista no ar (borrada), marcada invisível
ANOT_AMBIGUA = {"V04": {327, 591, 594, 597, 11000, 11003, 11006, 11009, 11012, 11321, 11324}}  # bola na raquete,
                                              # na mão ou saindo do quadro, marcada invisível (o detector a vê em parte)
ANOT_CONFERIDA = {"V04": {11126, 11294, 11297}}  # suspeitas que estão certas: bola borrada, o clique numa ponta
                                              # do rastro fica a 5–10 px do centroide da mancha
SIGMAS_M = (1, 2, 4, 8)
R_BOLA = 10.0               # px (~1 diâmetro a 960): a medição "está na bola" se fica a até R_BOLA da anotação
V03_ROLANDO = (180, 267)    # trecho anotado com a bola rolando (tremor do clique)
CATS = [("na_bola", "trilha mediu a bola"), ("escuro_detectada", "no escuro, o detector viu a bola"),
        ("escuro_nao_detectada", "no escuro, o detector não viu a bola"), ("sem_trilha", "sem trilha confirmada"),
        ("outro_objeto", "trilha mediu outro objeto"),
        ("falso", "bola invisível, trilha mediu algo"), ("vazio", "bola invisível, trilha não mediu")]
FIGS_ANOTACAO = ["categorias.png", "sigma_m.png"]
# ---- (ii) ruído de processo. Para cada modelo, três níveis: teimoso, intermediário e nervoso. Os
# valores do CA (jerk, px/s³) foram escolhidos para deixar passar o mesmo ruído que o CV ao lado
# (ruido_regime): assim a comparação CV × CA isola o modelo, com a mesma confiança na medição.
CONFIGS_II = [("cv", 100), ("cv", 800), ("cv", 5000), ("ca", 200), ("ca", 6000), ("ca", 80000)]
CASOS_II = ["v02_subida_4", "v02_apice_8", "v02_apice_12", "v02_apice_16", "v02_quique", "v03_30"]
V03_TREMOR = (200, 268)     # bola rolando, trilha estabelecida em todas as configurações (fim exclusivo)
VOO_MIN = 20                # voos do V02 (entre quiques) com pelo menos 20 quadros entram no atraso
VOO_RESIDUO = 1.5           # px: resíduo RMS máximo da parábola (voo livre); os voos de verdade ficam em 0,2–0,9
FIGS_SIGMA_D = ["serie.png", "resumo.png", "oclusao.png"]
CANDIDATO = ("ca", 6000)    # o CA intermediário, rodado também com outro σm e com max-dark menor (V02 e V04)
VARIANTES = {"sm1": dict(nome="σm 1", sigma_meas=1.0, max_dark=30),
             "sm4": dict(nome="σm 4", sigma_meas=4.0, max_dark=30),
             "md20": dict(nome="max-dark 20", sigma_meas=2.0, max_dark=20)}   # max-dark 20: raio de ~80 px no fim,
                                                                             # o mesmo do CV 800 com 30 (§9)
RETOMADA_ESCURO = 4         # retomada da mesma trilha depois de pelo menos 4 quadros no escuro...
RETOMADA_SALTO = 30.0       # ...e com inovação acima de 30 px (~3 diâmetros da bola): suspeita, conferida na imagem
# Retomadas suspeitas no V04 take2 inteiro, conferidas uma a uma (sigma_d/retomadas_*.png, fora do git porque
# mostram pessoas). "objeto": cabo de raquete, mão ou madeira, sem a bola à vista; "mao": a bola na mão
# (ambíguo, como na anotação); "bola": a bola, quase sempre borrada. As outras rodadas só têm a contagem.
RETOMADA_CONFERIDA = {
    ("cv", 800): dict(bola={2407, 2593, 2681, 5325, 6559, 6680, 8019}, mao=set(), objeto={2882}),
    ("cv", 5000): dict(bola={2674, 3849, 6783, 7398, 7993, 8019, 8098, 8163, 8679, 11311, 11480},
                       mao={591, 2478, 3110, 4520, 6017, 7240, 7924},
                       objeto={1142, 1155, 1768, 1780, 1800, 1806, 2882, 2900, 2942, 3551, 5397, 9196, 10105,
                               10890, 10946}),
    ("ca", 6000): dict(bola={3185, 3849, 8019, 8163}, mao={1813, 3110, 6017, 9217}, objeto={1102, 2882, 5397}),
    # as 6 do CA 6000 com até 20 quadros no escuro: mesmo quadro, mesmo trecho no escuro e mesma inovação
    ("ca", 6000, "md20"): dict(bola={8019, 8163}, mao={6017, 9217}, objeto={1102, 2882}),
}
# ---- (i) trajetória bruta x filtrada. As filtradas são os padrões do track.py para cada modelo depois do (ii)
# (modelo, σd, max-dark), fixados aqui para os números continuarem reproduzíveis se os padrões mudarem.
CONFIGS_I = [("cv", 800, 30), ("ca", 6000, 20)]
JANELAS_I = {"V03": (180, 331), "V02": (395, 481), "V04": (11180, 11331)}   # trechos da figura x(t), y(t)
FIGS_TRAJETORIA = ["xy.png", "residuo.png"]
# ---- erro da predição a k quadros (relatório da Opção 01), com as configurações do (i)
K_MAX = 30                  # 0,5 s a 60 fps; o voo mais longo do V02, de quique a quique, tem ~33 quadros
KS_TABELA = (1, 5, 10, 15, 20, 30)
MIN_PARES = 10              # com menos pares (t, k) que isso, o k fica fora das tabelas e da figura
VOO_CONVERGIDO = 8          # quadros depois do quique a partir dos quais o CA já reaprendeu a aceleração
CENARIOS_K = [("V03", "rolando", "V03, bola rolando"), ("V02", "voo", "V02, voo livre entre dois quiques"),
              ("V02", "quique", "V02, com um quique no caminho"), ("V04", "jogo", "V04, jogo")]
FIGS_PREDICAO = ["erro_k.png"]
# cores das figuras novas: paleta categórica validada (ordem fixa) e tinta/grade recessivas
SERIE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
NIVEIS = ["teimoso", "intermediário", "nervoso"]             # (ii): os três níveis de cada modelo
COR_MODELO = {"cv": SERIE[0], "ca": SERIE[1]}               # a cor segue o modelo em todas as figuras do (ii)
TRACO_NIVEL = [":", "-", "--"]
# ---- passos do detector e faixa HSV (V04 take2)
QUADROS_DETECTOR = {11240: "cabo", 11420: "banqueta"}      # quadros com distrator escolhidos no B4 e o que ele é
CAIXAS_COR = [  # (objeto, quadro, (x0, y0, x1, y1) a 960 px): caixas por inteiro dentro do objeto, conferidas na imagem
    ("pele", 11420, (770, 182, 840, 202)),                  # antebraço do jogador da frente
    ("pele", 11240, (905, 360, 916, 385)),                  # dedo do jogador da frente
    ("cabo (madeira escura)", 11240, (908, 304, 918, 332)),
    ("presilha da rede", 11240, (157, 288, 165, 298)),
    ("borracha da raquete", 11420, (585, 200, 625, 265)),
    ("parede bege", 11240, (20, 20, 130, 150)),
    ("parede bege", 11240, (610, 20, 730, 140))]
RAIO_MIOLO = 2.0            # px do centro anotado: o miolo da bola, sem a borda misturada com o fundo
VARIACOES_HSV = [("H ≥ 15", "lo", 0, 15), ("H ≥ 17", "lo", 0, 17), ("S ≥ 120", "lo", 1, 120),
                 ("S ≥ 180", "lo", 1, 180), ("V ≥ 100", "lo", 2, 100), ("V ≥ 180", "lo", 2, 180),
                 ("H ≤ 22", "hi", 0, 22), ("H ≤ 28", "hi", 0, 28)]  # um limite por vez, a partir da faixa padrão
SEM_MORFOLOGIA = "padrão sem fechamento e abertura"
NA_BOLA, LONGE = 6.0, 20.0  # px da anotação: candidato na bola / candidato em outro objeto
LADO_RECORTE = 32           # px dos recortes da Figura 2
FIGS_DETECCAO = ["passos.png"]


# ============================================================== utilidades
def run_track(video, out_dir, extra=(), refazer=False):
    """Roda o track.py (sem vídeo) com a configuração COMUM mais as opções de extra, e
    devolve o caminho do log.csv. Reaproveita a rodada anterior, a não ser que refazer=True."""
    logs = glob.glob(os.path.join(out_dir, "*", "log.csv"))
    if logs and not refazer:
        return logs[0]
    cmd = [sys.executable, os.path.join(SRC, "track.py"), video, "--no-video", "--out", out_dir,
           *map(str, COMUM), *map(str, extra)]
    subprocess.run(cmd, check=True, capture_output=True)
    return glob.glob(os.path.join(out_dir, "*", "log.csv"))[0]


def load_log(path):
    """log.csv -> dicionário de vetores indexados pelo número do quadro (NaN = vazio)."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    num = lambda k: np.array([float(r[k]) if r[k] != "" else np.nan for r in rows])  # noqa: E731
    log = {k: num(k) for k in ("meas_x", "meas_y", "pred_x", "pred_y", "est_x", "est_y",
                               "vx", "vy", "gate_a", "gate_b", "dark", "n_cand")}
    log["status"] = [r["status"] for r in rows]
    return log


def runs_of(frames):
    """Quebra uma lista ordenada de quadros em trechos consecutivos."""
    out = []
    for k in frames:
        if out and k == out[-1][-1] + 1:
            out[-1].append(k)
        else:
            out.append([k])
    return out


class Clip:
    """Quadros de um trecho do vídeo na largura de trabalho, com o detector igual ao
    do track.py (fundo aprendido nos 30 primeiros quadros)."""

    def __init__(self, video, f0, f1):
        cap = cv2.VideoCapture(video)
        w0, h0 = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        self.src_size = (int(w0), int(h0))
        self.size = (WIDTH, int(round(h0 * WIDTH / w0)))
        self.scale = w0 / WIDTH
        self.det = ColorBallDetector()
        self.frames, first, k = {}, [], -1
        while k < f1:
            ok, fr = cap.read()
            if not ok:
                break
            k += 1
            if k < 30 or k >= f0:
                small = cv2.resize(fr, self.size, interpolation=cv2.INTER_AREA)
                if k < 30:
                    first.append(small)
                if k >= f0:
                    self.frames[k] = small
        cap.release()
        self.det.learn_static(first)

    def reference(self, log, maxdist=30.0):
        """Quadro -> (x, y, diâmetro) da bola: o candidato do detector mais perto da
        estimativa da rodada sem anteparo."""
        ref = {}
        for k, fr in self.frames.items():
            gx, gy = log["est_x"][k], log["est_y"][k]
            if np.isnan(gx):
                continue
            dets, _ = self.det.detect(fr)
            if not dets:
                continue
            d = min(dets, key=lambda d: (d.x - gx) ** 2 + (d.y - gy) ** 2)
            if np.hypot(d.x - gx, d.y - gy) <= maxdist:
                ref[k] = (d.x, d.y, 2 * np.sqrt(d.area / np.pi))
        return ref

    def hidden(self, rect, ref):
        """Quadros em que o detector não acha a bola com o anteparo pintado."""
        r = scale_rect(rect, self.src_size, self.size)
        out = []
        for k, (x, y, dia) in ref.items():
            if x + dia < r[0] or x - dia > r[2] or y + dia < r[1] or y - dia > r[3]:
                continue                                   # longe do anteparo: visível
            fr = self.frames[k].copy()
            cv2.rectangle(fr, (r[0], r[1]), (r[2], r[3]), ANTEPARO_COLOR, -1)
            dets, _ = self.det.detect(fr)
            if not any(np.hypot(d.x - x, d.y - y) <= dia for d in dets):
                out.append(k)
        return sorted(out)


def rect_for(ref, frames, scale, margin=1.0):
    """Retângulo (pixels originais) que cobre a bola nos quadros dados."""
    pts = np.array([ref[k] for k in frames if k in ref])
    rad = np.median(pts[:, 2]) / 2 + margin
    x0, y0 = pts[:, 0].min() - rad, pts[:, 1].min() - rad
    x1, y1 = pts[:, 0].max() + rad, pts[:, 1].max() + rad
    return (int(np.floor(x0 * scale)), int(np.floor(y0 * scale)),
            int(np.ceil(x1 * scale)), int(np.ceil(y1 * scale)))


def block_near(hidden, anchor):
    """O trecho de quadros escondidos que contém o quadro âncora (ou o mais próximo)."""
    rs = runs_of(hidden)
    if not rs:
        return []
    return min(rs, key=lambda r: 0 if r[0] <= anchor <= r[-1] else min(abs(r[0] - anchor), abs(r[-1] - anchor)))


def design(clip, ref, anchor, n_target, mode):
    """Procura a janela de quadros cujo retângulo esconde ~n_target quadros seguidos.
    mode "start": a oclusão começa na âncora; "center": fica centrada nela."""
    best = None
    for n in range(1, n_target + 1):
        a = anchor if mode == "start" else anchor - n // 2
        rect = rect_for(ref, range(a, a + n), clip.scale)
        blk = block_near(clip.hidden(rect, ref), anchor)
        err = abs(len(blk) - n_target)
        if best is None or err < best[0]:
            best = (err, rect, blk)
        if len(blk) >= n_target:
            break
    return best[1], best[2]


# ============================================================== análise
OUTCOME = {"mesma": "mesma trilha", "nova": "trilha nova", "perdida": "perdida e readquirida",
           "nao": "não reencontrou"}


def analyze(log, ref, block, kinematic=True, horizon=40):
    """Métricas de uma oclusão: erro da predição nos quadros escondidos, quadros
    recuperados (erro < 2 diâmetros) e como/quando a bola foi reencontrada."""
    st = log["status"]
    h0, h1 = block[0], block[-1]
    e, e_mm, gate = [], [], []
    for k in block:
        x, y, dia = ref[k]
        ex, ey = log["est_x"][k], log["est_y"][k]
        err = np.hypot(ex - x, ey - y)                          # NaN se a trilha já morreu
        e.append(err)
        e_mm.append(err * BALL_MM / dia)
        gate.append(np.nanmax([log["gate_a"][k], log["gate_b"][k]]) if st[k] == "no_escuro" else np.nan)
    e, e_mm = np.array(e), np.array(e_mm)
    dias = np.array([ref[k][2] for k in block])
    res = dict(escondidos=len(block), q0=h0, q1=h1,
               so_predicao=sum(st[k] == "no_escuro" for k in block),
               assoc_errada=sum(st[k] in ("medido", "nova_trilha") for k in block),
               erro_medio=np.nanmean(e) if np.isfinite(e).any() else np.nan,
               erro_max=np.nanmax(e) if np.isfinite(e).any() else np.nan,
               erro_max_mm=np.nanmax(e_mm) if np.isfinite(e_mm).any() else np.nan,
               recuperados=int(np.sum(e < 2 * dias)), diametro=float(np.median(dias)))
    # reaparecimento: primeiro quadro visível depois do bloco que tem referência
    v0 = next((k for k in range(h1 + 1, h1 + horizon) if k in ref), None)
    res["v0"] = v0
    res["inov_v0"] = res["gate_v0"] = np.nan
    if v0 is not None and not np.isnan(log["pred_x"][v0]):
        res["inov_v0"] = np.hypot(log["pred_x"][v0] - ref[v0][0], log["pred_y"][v0] - ref[v0][1])
        res["gate_v0"] = np.nanmax([log["gate_a"][v0], log["gate_b"][v0]])
    res["desfecho"], res["atraso"] = OUTCOME["nao"], np.nan
    if v0 is not None:
        lost = False
        for k in range(h0, v0 + horizon):
            if k >= len(st):
                break
            lost |= st[k] == "perdido"
            if k < v0 or k not in ref:
                continue
            ok = st[k] in ("medido", "nova_trilha") and \
                np.hypot(log["meas_x"][k] - ref[k][0], log["meas_y"][k] - ref[k][1]) < ref[k][2]
            if ok:
                res["desfecho"] = OUTCOME["nova" if st[k] == "nova_trilha" else ("perdida" if lost else "mesma")]
                res["atraso"] = k - v0
                break
    # decomposição do erro: e0 + δv·t − ½·a·t², a partir do último quadro medido k0.
    # A bola real é aproximada por uma parábola (posição, velocidade e aceleração
    # constantes) ajustada à referência em volta da oclusão.
    k0 = h0 - 1
    for key in ("e0", "dv", "acc", "termo_pos", "termo_vel", "termo_acc", "modelo_v0"):
        res[key] = np.nan
    fit = [k for k in range(k0 - 3, (v0 if v0 is not None else h1) + 4) if k in ref]
    if kinematic and k0 in ref and st[k0] in ("medido", "nova_trilha") and len(fit) >= 5:
        t = (np.array(fit) - k0) / FPS
        cx = np.polyfit(t, [ref[k][0] for k in fit], 2)
        cy = np.polyfit(t, [ref[k][1] for k in fit], 2)
        e0 = np.array([log["est_x"][k0] - cx[2], log["est_y"][k0] - cy[2]])
        dv = np.array([log["vx"][k0] - cx[1], log["vy"][k0] - cy[1]])
        acc = 2 * np.array([cx[0], cy[0]])
        res["model"] = (e0, dv, acc)
        res.update(e0=np.hypot(*e0), dv=np.hypot(*dv), acc=np.hypot(*acc))
        if v0 is not None:
            tv = (v0 - k0) / FPS
            res.update(termo_pos=np.hypot(*e0), termo_vel=np.hypot(*dv) * tv,
                       termo_acc=0.5 * np.hypot(*acc) * tv ** 2,
                       modelo_v0=np.hypot(*(e0 + dv * tv - 0.5 * acc * tv ** 2)))
    res["erros"], res["gates"] = e, np.array(gate)
    return res


def lag_regime(acc, model="cv", sigma_proc=800.0, sigma_meas=2.0, n=1200):
    """Filtro em regime permanente seguindo, sem ruído, uma bola com aceleração constante acc
    (px/s²). Devolve (erro de posição, erro de velocidade) depois da correção, o quanto a
    estimativa fica "para trás" da bola real, e o erro da predição antes da correção, que é a
    inovação. O CV atrasa; o CA, que tem a aceleração no estado, não."""
    kf, dt = KalmanFilter(model, sigma_proc, sigma_meas), 1.0 / FPS
    kf.init((0.0, 0.0))
    for k in range(1, n + 1):
        kf.predict(dt)
        z = 0.5 * acc * (k * dt) ** 2
        inov = z - kf.position()[1]
        kf.correct((0.0, z))
    t = n * dt
    return kf.position()[1] - 0.5 * acc * t * t, kf.velocity()[1] - acc * t, inov


def natural(log):
    """Falhas naturais: trechos "no escuro" e como cada um terminou."""
    st, n, out = log["status"], len(log["status"]), []
    k = 0
    while k < n:
        if st[k] != "no_escuro":
            k += 1
            continue
        j = k
        while j < n and st[j] == "no_escuro":
            j += 1
        end = st[j] if j < n else "fim"
        if end == "medido":
            jump = np.hypot(log["meas_x"][j] - log["pred_x"][j], log["meas_y"][j] - log["pred_y"][j])
        elif end == "nova_trilha":
            jump = np.hypot(log["meas_x"][j] - log["est_x"][j - 1], log["meas_y"][j] - log["est_y"][j - 1])
        else:
            jump = np.nan
        out.append((min(j - k, 30), {"medido": "mesma", "nova_trilha": "nova"}.get(end, "perdida"), jump))
        k = j
    return out


# ============================================================== figuras
def fig_erros(cases, title, path, theory=None, model=None):
    fig, ax = plt.subplots(figsize=(7, 4.2))
    colors = plt.cm.viridis(np.linspace(0, 0.85, len(cases)))
    for (label, r), c in zip(cases, colors):
        n = np.arange(1, len(r["erros"]) + 1)
        ax.plot(n, r["erros"], "-o", ms=3, color=c, label=f"{label}: erro ({r['desfecho']})")
        ax.plot(n, r["gates"], "--", color=c, lw=1)
    if theory is not None:
        n = np.arange(1, max(len(r["erros"]) for _, r in cases) + 1)
        ax.plot(n, theory(n), ":", color="k", lw=1.5, label="só a gravidade: ½·g·t²")
    if model is not None and "model" in model:
        e0, dv, acc = model["model"]
        t = np.arange(1, len(model["erros"]) + 1) / FPS
        ax.plot(t * FPS, np.hypot(*(e0[:, None] + dv[:, None] * t - 0.5 * acc[:, None] * t ** 2)), "-.",
                color="k", lw=1.5, label=f"modelo e0 + δv·t − ½·a·t² ({model['caso']})")
    ax.plot([], [], "--", color="gray", lw=1, label="raio da região de busca (χ² 99%)")
    ax.set_xlabel("quadros escondidos")
    ax.set_ylabel("pixels (largura 960)")
    ax.set_title(title)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_serie(log, ref, block, axis, title, path, span=12):
    """Uma coordenada no tempo: referência, estimativa e predição no escuro."""
    i = 0 if axis == "x" else 1
    ks = range(block[0] - span, block[-1] + span + 1)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.axvspan(block[0] - 0.5, block[-1] + 0.5, color="0.85", label="bola escondida")
    rk = [k for k in ks if k in ref]
    ax.plot(rk, [ref[k][i] for k in rk], "k.", label="referência (sem anteparo)")
    est = log["est_" + axis]
    dark = [k for k in ks if log["status"][k] == "no_escuro"]
    lit = [k for k in ks if log["status"][k] in ("medido", "nova_trilha")]
    ax.plot(lit, est[lit], "o", ms=4, mfc="none", color="tab:orange", label="estimativa corrigida")
    ax.plot(dark, est[dark], "x", color="tab:red", label="só predição (no escuro)")
    new = [k for k in ks if log["status"][k] == "nova_trilha"]
    if new:
        ax.plot(new, est[new], "s", ms=7, mfc="none", color="tab:blue", label="trilha nova")
    if axis == "y":
        ax.invert_yaxis()                                  # y da imagem cresce para baixo
    ax.set_xlabel("quadro")
    ax.set_ylabel(f"{axis} (px, largura 960)")
    ax.set_title(title)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_cena(clip, log, ref, block, rect, title, path, span=6, zoom=3):
    """O quadro do meio da oclusão com o anteparo, a trajetória real e a predição."""
    mid = block[len(block) // 2]
    img = clip.frames[mid].copy()
    r = scale_rect(rect, clip.src_size, clip.size)
    cv2.rectangle(img, (r[0], r[1]), (r[2], r[3]), ANTEPARO_COLOR, -1)
    ks = [k for k in range(block[0] - span, block[-1] + span + 1) if k in clip.frames]
    pts = np.array([ref[k][:2] for k in ks if k in ref] +
                   [[log["est_x"][k], log["est_y"][k]] for k in ks if not np.isnan(log["est_x"][k])] +
                   [[r[0], r[1]], [r[2], r[3]]])
    x0, y0 = np.maximum(pts.min(0) - 25, 0).astype(int)
    x1, y1 = np.minimum(pts.max(0) + 25, [img.shape[1], img.shape[0]]).astype(int)
    crop = cv2.resize(img[y0:y1, x0:x1], None, fx=zoom, fy=zoom, interpolation=cv2.INTER_CUBIC)
    to = lambda x, y: (int(round((x - x0) * zoom)), int(round((y - y0) * zoom)))  # noqa: E731
    for k in ks:
        if k in ref:
            cv2.circle(crop, to(*ref[k][:2]), 4, (0, 0, 0), -1, cv2.LINE_AA)
        if np.isnan(log["est_x"][k]):
            continue
        p = to(log["est_x"][k], log["est_y"][k])
        if log["status"][k] == "no_escuro":
            cv2.drawMarker(crop, p, (0, 0, 255), cv2.MARKER_TILTED_CROSS, 12, 2, cv2.LINE_AA)
        elif log["status"][k] == "nova_trilha":
            cv2.drawMarker(crop, p, (255, 0, 0), cv2.MARKER_SQUARE, 16, 2, cv2.LINE_AA)
        else:
            cv2.circle(crop, p, 7, (0, 165, 255), 2, cv2.LINE_AA)
    fig, ax = plt.subplots(figsize=(6, 6 * crop.shape[0] / crop.shape[1]))
    ax.imshow(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
    ax.set_title(title + "\npreto: bola real · laranja: estimativa · vermelho: só predição · azul: trilha nova",
                 fontsize=8)
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ============================================================== experimento (iii)
def fmt(v, nd=1):
    return "—" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:.{nd}f}"


def exp_oclusao(refazer):
    out = os.path.join(OUT, "oclusao")
    runs = os.path.join(out, "runs")
    os.makedirs(runs, exist_ok=True)
    pool = ThreadPoolExecutor(max_workers=6)
    job = lambda video, name, extra=(): pool.submit(run_track, video, os.path.join(runs, name), extra, refazer)  # noqa: E731

    # 1. rodadas sem anteparo (as do V04 vão rodando em paralelo)
    f_v04 = {t: job(v, f"v04_{t}") for t, v in V04.items()}
    log_v03, log_v02 = load_log(job(V03, "base_v03").result()), load_log(job(V02, "base_v02").result())

    # 2. referência e desenho dos anteparos
    print("Dimensionando os anteparos...")
    c03, c02 = Clip(V03, *V03_TRECHO), Clip(V02, *V02_TRECHO)
    ref03, ref02 = c03.reference(log_v03), c02.reference(log_v02)
    cases = []                                    # (id, clip, vídeo, ref, rect, bloco, max_dark)
    for cid, n, md in CASOS_V03:
        rect, blk = design(c03, ref03, V03_INICIO, n, "start")
        cases.append((cid, c03, V03, ref03, rect, blk, md))
    rect = rect_for(ref03, range(*V03_PARADA), c03.scale)
    cases.append(("v03_parada", c03, V03, ref03, rect, block_near(c03.hidden(rect, ref03), V03_PARADA[0]), 30))
    for cid, anchor, n, mode in CASOS_V02_VOO:
        rect, blk = design(c02, ref02, anchor, n, mode)
        cases.append((cid, c02, V02, ref02, rect, blk, 30))
    rect, blk = design(c02, ref02, V02_QUIQUE, 6, "center")
    cases.append(("v02_quique", c02, V02, ref02, rect, blk, 30))

    # 3. rodadas com anteparo
    futs = {c[0]: job(c[2], c[0], ["--anteparo", ",".join(map(str, c[4])), "--max-dark", c[6]]) for c in cases}
    results = {}
    for cid, clip, video, ref, rect, blk, md in cases:
        log = load_log(futs[cid].result())
        r = analyze(log, ref, blk, kinematic=cid not in ("v02_quique", "v03_parada"))
        r.update(caso=cid, max_dark=md, anteparo=",".join(map(str, rect)))
        results[cid] = (r, log, clip, ref, blk, rect)

    # gravidade na imagem, pela parábola do voo de referência
    ks = [k for k in range(*V02_VOO) if k in ref02]
    t = (np.array(ks) - ks[0]) / FPS
    g = 2 * np.polyfit(t, [ref02[k][1] for k in ks], 2)[0]

    # 4. tabela
    cols = ["caso", "escondidos", "q0", "q1", "so_predicao", "max_dark", "erro_medio", "erro_max",
            "erro_max_mm", "recuperados", "diametro", "inov_v0", "gate_v0", "desfecho", "atraso",
            "assoc_errada", "e0", "dv", "acc", "termo_pos", "termo_vel", "termo_acc", "modelo_v0", "anteparo"]
    with open(os.path.join(out, "tabela_oclusao.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r, *_ in results.values():
            w.writerow([fmt(r[c], 2) if isinstance(r[c], float) else r[c] for c in cols])
    lag_p, lag_v, _ = lag_regime(g)
    print(f"\nGravidade estimada no voo do V02: {g:.0f} px/s² (largura 960)")
    print(f"Atraso do CV em regime permanente com essa aceleração: posição {lag_p:.1f} px, velocidade {lag_v:.0f} px/s")
    print("\n| Caso | Escondidos | Só predição (max-dark) | Erro médio | Erro máx | Recuperados (< 2 diâm.) "
          "| Inovação × raio da busca ao reaparecer | Desfecho | Atraso |")
    print("|---|---|---|---|---|---|---|---|---|")
    for r, *_ in results.values():
        print(f"| {r['caso']} | {r['escondidos']} (q{r['q0']}–{r['q1']}) | {r['so_predicao']} ({r['max_dark']}) "
              f"| {fmt(r['erro_medio'])} px | {fmt(r['erro_max'])} px ({fmt(r['erro_max_mm'], 0)} mm) "
              f"| {r['recuperados']}/{r['escondidos']} | {fmt(r['inov_v0'])} × {fmt(r['gate_v0'])} px "
              f"| {r['desfecho']} | {fmt(r['atraso'], 0)} |")

    print("\nDecomposição do erro ao reaparecer (termos e módulo da soma vetorial e0 + δv·t − ½·a·t²):")
    print("| Caso | t até reaparecer | e0 | δv | a | termo e0 | termo δv·t | termo ½·a·t² | modelo | medido |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r, *_ in results.values():
        if np.isnan(r["modelo_v0"]):
            continue
        tv = (r["v0"] - r["q0"] + 1) / FPS
        print(f"| {r['caso']} | {tv * 1000:.0f} ms | {fmt(r['e0'])} px | {fmt(r['dv'], 0)} px/s | {fmt(r['acc'], 0)} px/s² "
              f"| {fmt(r['termo_pos'])} | {fmt(r['termo_vel'])} | {fmt(r['termo_acc'])} | {fmt(r['modelo_v0'])} "
              f"| {fmt(r['inov_v0'])} px |")

    # 5. figuras
    pick = lambda ids: [(i, results[i][0]) for i in ids]  # noqa: E731
    fig_erros(pick([c[0] for c in CASOS_V02_VOO]), "V02 (bola em voo): erro da predição no escuro",
              os.path.join(out, "erro_v02_voo.png"), theory=lambda n: 0.5 * g * (n / FPS) ** 2,
              model=results["v02_apice_16"][0])
    fig_erros(pick([c[0] for c in CASOS_V03]), "V03 (bola rolando): erro da predição no escuro",
              os.path.join(out, "erro_v03_rolando.png"), model=results["v03_45_md60"][0])
    for cid, axis, title in (("v02_quique", "y", "V02: quique atrás do anteparo"),
                             ("v03_parada", "x", "V03: bola para atrás do anteparo"),
                             ("v02_apice_12", "y", "V02: 12 quadros escondidos no ápice do voo"),
                             ("v03_30", "x", "V03: 30 quadros escondidos, bola rolando")):
        r, log, clip, ref, blk, rect = results[cid]
        fig_serie(log, ref, blk, axis, title, os.path.join(out, f"serie_{cid}.png"))
        fig_cena(clip, log, ref, blk, rect, title, os.path.join(out, f"cena_{cid}.png"))

    # 6. falhas naturais do V04
    bins = [(1, 2), (3, 5), (6, 10), (11, 20), (21, 30)]       # 30 = max-dark: depois disso, perdida
    tab = []
    for take, fut in f_v04.items():
        log = load_log(fut.result())
        st, nat = log["status"], natural(log)
        row = dict(take=take, quadros=len(st), medido=st.count("medido") / len(st),
                   escuro=st.count("no_escuro") / len(st), trechos=len(nat))
        for a, b in bins:
            sel = [x for x in nat if a <= x[0] <= b]
            for kind in ("mesma", "nova", "perdida"):
                row[f"{kind}_{a}"] = sum(1 for x in sel if x[1] == kind)
            jumps = [x[2] for x in sel if x[1] == "mesma" and np.isfinite(x[2])]
            row[f"salto_{a}"] = float(np.median(jumps)) if jumps else np.nan
        tab.append(row)
    with open(os.path.join(out, "tabela_v04_natural.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(tab[0]))
        w.writeheader()
        w.writerows(tab)
    print("\nV04, falhas naturais (trechos no escuro, por duração): mesma trilha / trilha nova / perdida")
    for row in tab:
        parts = [f"{a}-{b}: {row[f'mesma_{a}']}/{row[f'nova_{a}']}/{row[f'perdida_{a}']}"
                 for a, b in bins]
        print(f"  {row['take']}: {row['quadros']} quadros, medido {100 * row['medido']:.1f}%, "
              f"{row['trechos']} trechos | " + " | ".join(parts))
    tot = {k: sum(r[k] for r in tab) for k in tab[0] if k.split("_")[0] in ("mesma", "nova", "perdida")}
    fig, ax = plt.subplots(figsize=(7, 4))
    labels = [f"{a}–{b}" for a, b in bins]
    bottom = np.zeros(len(bins))
    for kind, color, name in (("mesma", "tab:green", "mesma trilha"), ("nova", "tab:blue", "trilha nova"),
                              ("perdida", "tab:gray", "perdida")):
        vals = np.array([tot[f"{kind}_{a}"] for a, _ in bins])
        ax.bar(labels, vals, bottom=bottom, color=color, label=name)
        bottom += vals
    ax.set_xlabel("duração do trecho no escuro (quadros)")
    ax.set_ylabel("número de trechos (3 takes do V04)")
    ax.set_title("V04: como terminam as falhas naturais de medição")
    ax.legend()
    ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "v04_falhas_naturais.png"), dpi=150)
    plt.close(fig)
    pool.shutdown()
    os.makedirs(FIG_RELATORIO, exist_ok=True)
    for name in FIGS_OCLUSAO:
        shutil.copy(os.path.join(out, name), os.path.join(FIG_RELATORIO, f"oclusao_{name}"))
    print(f"\nTabelas e figuras em {out} (as do relatório também em {FIG_RELATORIO})")


# ============================================================== referência manual
def video_width(video):
    cap = cv2.VideoCapture(video)
    w = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    cap.release()
    if not w:
        raise SystemExit(f"Não consegui abrir {video}")
    return w


def video_fps(video):
    """A taxa de quadros que o track.py usa no dt = 1/fps. Nos nossos vídeos é 59,96 a 59,97, não 60 exatos."""
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    return fps or 30.0


def load_anot(path, src_w):
    """CSV do annotate.py -> {quadro: (visível, x, y, evento)} na largura de trabalho. O resize do
    track.py leva o centro do pixel i da imagem original para (i + 0,5)·s − 0,5."""
    s, out = WIDTH / src_w, {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            vis = r["visible"] == "1" and r["x"] != ""
            x = (float(r["x"]) + 0.5) * s - 0.5 if vis else np.nan
            y = (float(r["y"]) + 0.5) * s - 0.5 if vis else np.nan
            out[int(r["frame"])] = (vis, x, y, r["event"])
    return out


def detections(video, cache, refazer):
    """Candidatos do detector em todos os quadros (igual ao track.py), guardados em cache."""
    if os.path.exists(cache) and not refazer:
        with open(cache, "rb") as f:
            return pickle.load(f)
    dets = detect_all(video, WIDTH)
    with open(cache, "wb") as f:
        pickle.dump(dets, f)
    return dets


def nearest(cands, x, y):
    """Candidato (x, y, área) mais perto de (x, y) e a distância (inf se não há candidato)."""
    if not cands:
        return None, np.inf
    c = min(cands, key=lambda c: (c[0] - x) ** 2 + (c[1] - y) ** 2)
    return c, float(np.hypot(c[0] - x, c[1] - y))


def segments(frames, gap=3):
    """Trechos anotados: quadros separados por no máximo `gap` quadros."""
    out = []
    for k in sorted(frames):
        if out and k - out[-1][1] <= gap:
            out[-1][1] = k
        else:
            out.append([k, k])
    return out


def check_anot(ann, dets, rolling=None):
    """Conferência da anotação contra o detector: defasagem de quadros, viés e espalhamento e,
    num trecho de bola rolando, o tremor do clique de quadro a quadro (std(Δ²)/√6)."""
    vis = [(k, a[1], a[2]) for k, a in sorted(ann.items()) if a[0]]
    res = {}
    for o in range(-3, 4):
        d = np.array([nearest(dets[k + o], x, y)[1] if 0 <= k + o < len(dets) else np.inf for k, x, y in vis])
        res[f"defasagem_{o:+d}"] = float(np.median(d[np.isfinite(d)]))
    rows = []
    for k, x, y in vis:
        c, d = nearest(dets[k], x, y)
        if d <= 5:                                   # mais longe que isso, a bola não foi detectada
            rows.append((x - c[0], y - c[1], 2 * np.sqrt(c[2] / np.pi)))
    R = np.array(rows)
    dist = np.hypot(R[:, 0], R[:, 1])
    res.update(pares=len(R), mediana=float(np.median(dist)), rms=float(np.sqrt(np.mean(dist ** 2))),
               p95=float(np.percentile(dist, 95)), vies_x=float(R[:, 0].mean()), vies_y=float(R[:, 1].mean()),
               diametro=float(np.median(R[:, 2])))
    if rolling:
        ks = range(rolling[0], rolling[1] + 1)
        A = np.array([ann[k][1:3] for k in ks])
        D = np.array([nearest(dets[k], *ann[k][1:3])[0][:2] for k in ks])
        d2 = lambda Z, j: float(np.std(Z[2:, j] - 2 * Z[1:-1, j] + Z[:-2, j]) / np.sqrt(6))  # noqa: E731
        res.update(tremor_x=d2(A, 0), tremor_y=d2(A, 1), tremor_det_x=d2(D, 0), tremor_det_y=d2(D, 1))
    return res


def classify(log, ann, dets):
    """Categoria (CATS) de cada quadro anotado numa rodada do track.py."""
    cat = {}
    for k, (vis, x, y, _) in ann.items():
        st = log["status"][k]
        measured = st in ("medido", "nova_trilha")
        if not vis:
            cat[k] = "falso" if measured else "vazio"
        elif measured:
            near = np.hypot(log["meas_x"][k] - x, log["meas_y"][k] - y) <= R_BOLA
            cat[k] = "na_bola" if near else "outro_objeto"
        elif st == "no_escuro":
            cat[k] = "escuro_detectada" if nearest(dets[k], x, y)[1] <= R_BOLA else "escuro_nao_detectada"
        else:
            cat[k] = "sem_trilha"
    return cat


def anot_at(ann, k):
    """Posição anotada no quadro k ou, se ele não foi anotado, interpolada entre os quadros
    anotados vizinhos (a até 3 quadros). None se a bola está invisível ou não há vizinhos."""
    if k in ann:
        return ann[k][1:3] if ann[k][0] else None
    prv = max((j for j in ann if k - 3 <= j < k), default=None)
    nxt = min((j for j in ann if k < j <= k + 3), default=None)
    if prv is None or nxt is None or not (ann[prv][0] and ann[nxt][0]):
        return None
    w = (k - prv) / (nxt - prv)
    return (1 - w) * ann[prv][1] + w * ann[nxt][1], (1 - w) * ann[prv][2] + w * ann[nxt][2]


def swaps(log, ann, dets):
    """Cada nova_trilha dentro de um trecho anotado: a trilha nova nasceu na mancha da bola? O
    ponto que a confirmou (meas no quadro da troca) tem de ser o candidato do detector mais perto
    da posição anotada, a até 2·R_BOLA dela. (Uma distância fixa falharia nas rebatidas: a
    interpolação entre quadros anotados corta a curva quando a bola inverte a direção.)"""
    out = []
    for a, b in segments(ann):
        for k in range(a, b + 1):
            if log["status"][k] != "nova_trilha":
                continue
            ref = anot_at(ann, k)
            if ref is None:
                out.append((k, "bola invisível"))
                continue
            c, d = nearest(dets[k], *ref)
            same = c is not None and np.hypot(c[0] - log["meas_x"][k], c[1] - log["meas_y"][k]) < 0.05
            out.append((k, "na bola" if same and d <= 2 * R_BOLA else "fora da bola"))
    return out


def accuracy_common(logs, cats, ann):
    """Erro da medição e da estimativa contra a anotação nos quadros em que TODAS as rodadas (as
    chaves de logs: os σm, ou as configurações do filtro) mediram a bola com a trilha já
    estabelecida (fora do quadro de confirmação)."""
    ks = set.intersection(*({k for k, c in cats[sm].items() if c == "na_bola"} for sm in logs))
    ks = sorted(k for k in ks if all(logs[sm]["status"][k] == logs[sm]["status"][k - 1] == "medido"
                                     for sm in logs))
    ax, ay = np.array([ann[k][1] for k in ks]), np.array([ann[k][2] for k in ks])
    res = {}
    for sm in logs:
        L = logs[sm]
        em = np.hypot(L["meas_x"][ks] - ax, L["meas_y"][ks] - ay)
        ee = np.hypot(L["est_x"][ks] - ax, L["est_y"][ks] - ay)
        res[sm] = dict(quadros=len(ks), med_medicao=float(np.median(em)), p90_medicao=float(np.percentile(em, 90)),
                       med_estimativa=float(np.median(ee)), p90_estimativa=float(np.percentile(ee, 90)))
    return res


def events_vs_breaks(log, ann):
    """Quiques/rede anotados x quebras da trilha (nova_trilha): quantos eventos têm uma quebra
    entre −3 e +4 quadros, e quantas quebras dos trechos anotados ficam longe (> 4) de um evento."""
    ev = sorted(k for k, a in ann.items() if a[3])
    breaks = [k for a, b in segments(ann) for k in range(a, b + 1) if log["status"][k] == "nova_trilha"]
    kinds = Counter(ann[q][3] for q in ev)
    return dict(quiques=kinds.get("quique", 0), redes=kinds.get("rede", 0), eventos=len(ev),
                eventos_com_quebra=sum(any(log["status"][i] == "nova_trilha" for i in range(q - 3, q + 5))
                                       for q in ev),
                quebras=len(breaks), quebras_longe=sum(1 for k in breaks if not ev or min(abs(k - q) for q in ev) > 4))


def suspicious(raw, dets, logs):
    """Anotações a conferir na imagem: bola visível, mas o candidato mais perto está a mais de
    5 px; ou bola marcada invisível num quadro em que a trilha de algum σm mediu algo."""
    out = []
    for k, (vis, x, y, _) in sorted(raw.items()):
        if vis:
            if 5 < nearest(dets[k], x, y)[1] < np.inf:
                out.append(k)
        elif any(logs[sm]["status"][k] in ("medido", "nova_trilha") for sm in SIGMAS_M):
            out.append(k)
    return out


def oclusao_manual(ann, dets, cases, trecho):
    """Experimento (iii) refeito com a referência manual: nos quadros só com predição de cada
    caso, o erro contra a anotação x contra o detector no vídeo sem anteparo."""
    rows = []
    for cid in cases:
        logs = glob.glob(os.path.join(OUT, "oclusao", "runs", cid, "*", "log.csv"))
        if not logs:
            continue
        log, ea, ed = load_log(logs[0]), [], []
        for k in range(trecho[0], trecho[1] + 1):
            if log["status"][k] != "no_escuro" or k not in ann or not ann[k][0]:
                continue
            c, d = nearest(dets[k], *ann[k][1:3])
            if d > 5:
                continue
            ex, ey = log["est_x"][k], log["est_y"][k]
            ea.append(np.hypot(ex - ann[k][1], ey - ann[k][2]))
            ed.append(np.hypot(ex - c[0], ey - c[1]))
        if ea:
            ea, ed = np.array(ea), np.array(ed)
            rows.append(dict(caso=cid, quadros=len(ea), media_anotacao=ea.mean(), media_detector=ed.mean(),
                             max_anotacao=ea.max(), max_detector=ed.max(), dif_max=np.max(np.abs(ea - ed))))
    return rows


def style(ax):
    """Grade e eixos recessivos: linhas finas e claras, sem moldura em cima e à direita."""
    ax.grid(color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    ax.tick_params(colors=AXIS, labelcolor=INK2)
    ax.xaxis.label.set_color(INK2)
    ax.yaxis.label.set_color(INK2)
    ax.title.set_color(INK)


def fig_categorias(cats, path, sm=2):
    """Barras 100% empilhadas: para onde vão os quadros com a bola visível, por vídeo."""
    keys = ["na_bola", "escuro_detectada", "escuro_nao_detectada", "sem_trilha", "outro_objeto"]
    names, drawn = dict(CATS), set()
    fig, ax = plt.subplots(figsize=(8, 2.8))
    for i, v in enumerate(cats):
        cnt = Counter(cats[v][sm].values())
        n, left = sum(cnt[c] for c in keys), 0.0
        for c, color in zip(keys, SERIE):
            pct = 100 * cnt[c] / n
            if pct == 0:
                continue
            ax.barh(i, pct, left=left, height=0.56, color=color, edgecolor="white", linewidth=1.5,
                    label=None if c in drawn else names[c])
            drawn.add(c)
            if pct >= 7:                             # rótulo só onde cabe
                ax.text(left + pct / 2, i, f"{pct:.0f}%", ha="center", va="center", fontsize=8,
                        color="#0b0b0b" if color == SERIE[3] else "white")
            left += pct
        ax.text(101.5, i, f"{n} quadros", va="center", fontsize=8, color=INK2, clip_on=False)
    ax.set_yticks(range(len(cats)), list(cats))
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("% dos quadros anotados com a bola visível")
    ax.set_title(f"Para onde vão os quadros com a bola visível (σm = {sm})", fontsize=10, loc="left")
    style(ax)
    ax.grid(False, axis="y")
    ax.tick_params(axis="y", length=0, labelcolor=INK)
    ax.legend(fontsize=7.5, ncol=2, loc="upper left", bbox_to_anchor=(0, -0.3), frameon=False)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig_sigma(cov, acc, path):
    """σm: quadros medidos na bola e erro da estimativa, em dois painéis (cada um com o seu eixo)."""
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.9))
    xs = np.array(SIGMAS_M, float)
    for v, color in zip(cov, SERIE):
        a1.plot(xs, [cov[v][sm] for sm in SIGMAS_M], "-o", color=color, lw=2, ms=6, label=v)
        a1.annotate(v, (xs[-1], cov[v][SIGMAS_M[-1]]), xytext=(7, 0), textcoords="offset points",
                    va="center", fontsize=8, color=INK)
        a2.plot(xs, [acc[v][sm]["med_estimativa"] for sm in SIGMAS_M], "-o", color=color, lw=2, ms=6,
                label=f"{v}: mediana")
        a2.plot(xs, [acc[v][sm]["p90_estimativa"] for sm in SIGMAS_M], "-o", color=color, lw=1, ms=6,
                mfc="white", label=f"{v}: p90")
    raw = np.mean([acc[v][SIGMAS_M[0]]["med_medicao"] for v in acc])
    a2.set_ylim(0, None)
    a2.axhline(raw, color=INK2, lw=1)
    a2.annotate(f"medição crua do detector (mediana ≈ {raw:.1f} px)".replace(".", ","), (xs[0], raw),
                xytext=(0, -3), textcoords="offset points", va="top", fontsize=7.5, color=INK2)
    for ax in (a1, a2):
        ax.set_xscale("log", base=2)
        ax.set_xticks(xs, [f"{s:g}" for s in xs])
        ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
        ax.set_xlabel("σm (px)")
        style(ax)
    a1.set_xlim(xs[0] / 1.25, xs[-1] * 1.6)
    a1.set_ylabel("% dos quadros com a bola visível")
    a1.set_title("A trilha mediu a bola", fontsize=10, loc="left")
    a2.set_ylabel("erro contra a anotação (px, largura 960)")
    a2.set_title("Erro da estimativa (quadros em que todos os σm mediram)", fontsize=10, loc="left")
    a1.legend(fontsize=7.5, frameon=False, loc="lower right")
    a2.legend(fontsize=7.5, frameon=False, ncol=2, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_suspeitas(video, frames, raw, dets, log, notes, path, half=60, zoom=2, cols=6):
    """Mosaico de recortes para conferir anotações (ou quadros sem anotação: "anot:-"). Verde: clique
    da anotação; azul: medição da trilha; laranja: estimativa; cinza: candidatos do detector."""
    want, tiles, k = set(frames), {}, -1
    cap = cv2.VideoCapture(video)
    w0, h0 = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    size = (WIDTH, int(round(h0 * WIDTH / w0)))
    while want:
        ok, fr = cap.read()
        if not ok:
            break
        k += 1
        if k not in want:
            continue
        want.discard(k)
        img = cv2.resize(fr, size, interpolation=cv2.INTER_AREA)
        vis, xa, ya, _ = raw.get(k, (False, np.nan, np.nan, ""))
        pts = ([(xa, ya)] if vis else []) + [(log[p + "_x"][k], log[p + "_y"][k]) for p in ("meas", "est")
                                             if not np.isnan(log[p + "_x"][k])]
        cx, cy = np.mean(pts, axis=0) if pts else (dets[k][0][:2] if dets[k] else (size[0] / 2, size[1] / 2))
        x0 = int(np.clip(cx - half, 0, size[0] - 2 * half))
        y0 = int(np.clip(cy - half, 0, size[1] - 2 * half))
        crop = cv2.resize(img[y0:y0 + 2 * half, x0:x0 + 2 * half], None, fx=zoom, fy=zoom,
                          interpolation=cv2.INTER_CUBIC)
        P = lambda x, y: (int(round((x - x0) * zoom)), int(round((y - y0) * zoom)))  # noqa: E731
        for c in dets[k]:
            cv2.circle(crop, P(c[0], c[1]), 5, (160, 160, 160), 1, cv2.LINE_AA)
        if not np.isnan(log["est_x"][k]):
            cv2.circle(crop, P(log["est_x"][k], log["est_y"][k]), 8, (48, 114, 244), 2, cv2.LINE_AA)
        if not np.isnan(log["meas_x"][k]):
            cv2.drawMarker(crop, P(log["meas_x"][k], log["meas_y"][k]), (224, 125, 37), cv2.MARKER_CROSS, 18, 2,
                           cv2.LINE_AA)
        if vis:
            cv2.drawMarker(crop, P(xa, ya), (0, 170, 0), cv2.MARKER_TILTED_CROSS, 18, 2, cv2.LINE_AA)
        anot = "-" if k not in raw else "vis" if vis else "invis"      # o putText só escreve ASCII
        tag = f"q{k} anot:{anot} {log['status'][k]} {notes.get(k, '')}"
        cv2.rectangle(crop, (0, 0), (crop.shape[1], 18), (0, 0, 0), -1)
        cv2.putText(crop, tag, (4, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 255, 255), 1, cv2.LINE_AA)
        tiles[k] = crop
    cap.release()
    tiles = [tiles[k] for k in sorted(tiles)]
    blank = np.zeros_like(tiles[0])
    tiles += [blank] * (-len(tiles) % cols)
    cv2.imwrite(path, np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]))


def exp_anotacao(refazer):
    out = os.path.join(OUT, "anotacao")
    runs = os.path.join(out, "runs")
    os.makedirs(runs, exist_ok=True)
    pool = ThreadPoolExecutor(max_workers=6)
    f_det = {v: pool.submit(detections, video, os.path.join(out, f"det_{v}.pkl"), refazer)
             for v, (video, _) in ANOT.items()}
    f_log = {(v, sm): pool.submit(run_track, video, os.path.join(runs, f"{v}_sm{sm}"), ["--sigma-meas", sm], refazer)
             for v, (video, _) in ANOT.items() for sm in SIGMAS_M}
    res = {}
    for v, (video, path) in ANOT.items():
        raw = load_anot(path, video_width(video))
        bad = ANOT_ERRADA.get(v, set()) | ANOT_AMBIGUA.get(v, set())
        ann = {k: a for k, a in raw.items() if k not in bad}
        dets = f_det[v].result()
        logs = {sm: load_log(f_log[(v, sm)].result()) for sm in SIGMAS_M}
        cats = {sm: classify(logs[sm], ann, dets) for sm in SIGMAS_M}
        res[v] = dict(raw=raw, ann=ann, dets=dets, logs=logs, cats=cats,
                      swaps={sm: swaps(logs[sm], ann, dets) for sm in SIGMAS_M},
                      check=check_anot(ann, dets, V03_ROLANDO if v == "V03" else None),
                      acc=accuracy_common(logs, cats, ann), events=events_vs_breaks(logs[2], ann),
                      suspeitas=suspicious(raw, dets, logs))
    pool.shutdown()
    keys = [c for c, _ in CATS]

    # 1. cobertura e conferência da anotação
    print("\nCobertura da anotação:")
    print("| Vídeo | Trechos | Passo | Anotados | Bola visível | Quiques | Rede | Errados | Ambíguos |")
    print("|---|---|---|---|---|---|---|---|---|")
    for v, r in res.items():
        raw, ev = r["raw"], Counter(a[3] for a in r["raw"].values() if a[3])
        step = Counter(np.diff(sorted(raw))).most_common(1)[0][0]
        print(f"| {v} | {', '.join(f'{a}–{b}' for a, b in segments(raw))} | {step} | {len(raw)} "
              f"| {sum(a[0] for a in raw.values())} | {ev.get('quique', 0)} | {ev.get('rede', 0)} "
              f"| {len(ANOT_ERRADA.get(v, set()) & set(raw))} | {len(ANOT_AMBIGUA.get(v, set()) & set(raw))} |")
    print("\nAnotação contra o detector (largura 960; pares a até 5 px):")
    print("| Vídeo | Mediana com defasagem −3…+3 quadros | Pares | Mediana | RMS | p95 | Viés x, y | Diâmetro |")
    print("|---|---|---|---|---|---|---|---|")
    for v, r in res.items():
        c = r["check"]
        dfs = " / ".join(fmt(c[f"defasagem_{o:+d}"], 1) for o in range(-3, 4))
        print(f"| {v} | {dfs} | {c['pares']} | {fmt(c['mediana'], 2)} | {fmt(c['rms'], 2)} | {fmt(c['p95'], 2)} "
              f"| {c['vies_x']:+.2f}, {c['vies_y']:+.2f} | {fmt(c['diametro'])} |")
    c = res["V03"]["check"]
    print(f"Tremor de quadro a quadro (V03, q{V03_ROLANDO[0]}–{V03_ROLANDO[1]}, std(Δ²)/√6): clique x {c['tremor_x']:.2f} "
          f"y {c['tremor_y']:.2f} px; detector x {c['tremor_det_x']:.2f} y {c['tremor_det_y']:.2f} px")
    for v, r in res.items():
        notes = {k: "[errada]" if k in ANOT_ERRADA.get(v, ()) else "[ambígua]" if k in ANOT_AMBIGUA.get(v, ())
                 else "[certa]" if k in ANOT_CONFERIDA.get(v, ()) else "[NÃO CONFERIDA]" for k in r["suspeitas"]}
        print(f"Suspeitas {v} ({len(r['suspeitas'])}): " + ", ".join(f"{k}{notes[k]}" for k in r["suspeitas"]))
        if r["suspeitas"]:
            fig_suspeitas(ANOT[v][0], r["suspeitas"], r["raw"], r["dets"], r["logs"][2], notes,
                          os.path.join(out, f"suspeitas_{v}.png"))

    # 2. rastreador contra a anotação
    print("\nRastreador contra a anotação (sem os quadros errados/ambíguos):")
    print("| Vídeo | σm | " + " | ".join(n for _, n in CATS) + " | Trilhas novas na bola |")
    print("|---|---|" + "---|" * len(CATS) + "---|")
    tab = []
    for v, r in res.items():
        for sm in SIGMAS_M:
            cnt, sw = Counter(r["cats"][sm].values()), r["swaps"][sm]
            nb = sum(1 for _, s in sw if s == "na bola")
            print(f"| {v} | {sm} | " + " | ".join(str(cnt.get(c, 0)) for c in keys) + f" | {nb}/{len(sw)} |")
            tab.append(dict(video=v, sigma_m=sm, **{c: cnt.get(c, 0) for c in keys}, trocas=len(sw), trocas_na_bola=nb))
            odd = [k for k, c in sorted(r["cats"][sm].items()) if c in ("outro_objeto", "falso")]
            if odd or nb < len(sw):
                print(f"    σm {sm}: outro objeto/falso em {odd}; trocas fora da bola: "
                      f"{[(k, s) for k, s in sw if s != 'na bola']}")
    with open(os.path.join(out, "categorias.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(tab[0]))
        w.writeheader()
        w.writerows(tab)

    print("\nMedição e estimativa contra a anotação, nos quadros em que todos os σm mediram a bola:")
    print("| Vídeo | Quadros | σm | Medição: mediana / p90 | Estimativa: mediana / p90 |")
    print("|---|---|---|---|---|")
    tab = []
    for v, r in res.items():
        for sm in SIGMAS_M:
            a = r["acc"][sm]
            print(f"| {v} | {a['quadros']} | {sm} | {fmt(a['med_medicao'], 2)} / {fmt(a['p90_medicao'], 2)} "
                  f"| {fmt(a['med_estimativa'], 2)} / {fmt(a['p90_estimativa'], 2)} |")
            tab.append(dict(video=v, sigma_m=sm, **a))
    with open(os.path.join(out, "precisao_sigma.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(tab[0]))
        w.writeheader()
        w.writerows(tab)

    # 3. experimento (iii) com a referência manual
    rows = (oclusao_manual(res["V03"]["ann"], res["V03"]["dets"], [c[0] for c in CASOS_V03] + ["v03_parada"],
                           V03_TRECHO) +
            oclusao_manual(res["V02"]["ann"], res["V02"]["dets"], [c[0] for c in CASOS_V02_VOO] + ["v02_quique"],
                           V02_TRECHO))
    if rows:
        print("\nExperimento (iii) com a referência manual (quadros só com predição, erro da estimativa):")
        print("| Caso | Quadros | Média: anotação × detector | Máx.: anotação × detector | Maior diferença |")
        print("|---|---|---|---|---|")
        for r in rows:
            print(f"| {r['caso']} | {r['quadros']} | {fmt(r['media_anotacao'])} × {fmt(r['media_detector'])} "
                  f"| {fmt(r['max_anotacao'])} × {fmt(r['max_detector'])} | {fmt(r['dif_max'])} |")
        with open(os.path.join(out, "oclusao_manual.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    else:
        print("\n(Sem as rodadas do experimento (iii): rode antes `experimentos.py oclusao`.)")

    # 4. eventos anotados x quebras da trilha (σm = 2)
    print("\nQuiques e rede anotados x quebras da trilha (nova_trilha), σm = 2:")
    print("| Vídeo | Quiques | Rede | Eventos com quebra (−3 a +4 quadros) | Quebras nos trechos anotados | Longe de um evento |")
    print("|---|---|---|---|---|---|")
    for v, r in res.items():
        e = r["events"]
        print(f"| {v} | {e['quiques']} | {e['redes']} | {e['eventos_com_quebra']}/{e['eventos']} | {e['quebras']} "
              f"| {e['quebras_longe']} |")

    # 5. figuras
    vis_keys = ["na_bola", "escuro_detectada", "escuro_nao_detectada", "sem_trilha", "outro_objeto"]
    fig_categorias({v: r["cats"] for v, r in res.items()}, os.path.join(out, "categorias.png"))
    cov = {}
    for v in ("V02", "V04"):
        cov[v] = {}
        for sm in SIGMAS_M:
            cnt = Counter(res[v]["cats"][sm].values())
            cov[v][sm] = 100 * cnt["na_bola"] / sum(cnt[c] for c in vis_keys)
    fig_sigma(cov, {v: res[v]["acc"] for v in cov}, os.path.join(out, "sigma_m.png"))
    os.makedirs(FIG_RELATORIO, exist_ok=True)
    for name in FIGS_ANOTACAO:
        shutil.copy(os.path.join(out, name), os.path.join(FIG_RELATORIO, f"anotacao_{name}"))
    print(f"\nTabelas e figuras em {out} (as do relatório também em {FIG_RELATORIO})")


# ============================================================== experimento (ii)
def nome(cfg):
    """("ca", 6000) -> "CA 6000"; ("ca", 6000, "md20") -> "CA 6000, max-dark 20"."""
    return f"{cfg[0].upper()} {cfg[1]:g}" + (f", {VARIANTES[cfg[2]]['nome']}" if len(cfg) > 2 else "")


def sigma_meas_de(cfg):
    return VARIANTES[cfg[2]]["sigma_meas"] if len(cfg) > 2 else 2.0


def ruido_regime(model, sigma_proc, sigma_meas=2.0, n=6000, seed=0):
    """Bola parada medida com ruído branco: quanto do ruído passa para a estimativa (desvio da
    estimativa / desvio da medição) e a razão entre os tremores, std(Δ²), da estimativa e da medição."""
    rng, kf, dt = np.random.default_rng(seed), KalmanFilter(model, sigma_proc, sigma_meas), 1.0 / FPS
    kf.init((0.0, 0.0))
    z, est = rng.normal(0.0, 1.0, n), []
    for k in range(n):
        kf.predict(dt)
        kf.correct((z[k], 0.0))
        est.append(kf.position()[0])
    z, est = z[1000:], np.array(est[1000:])          # descarta o começo (antes do regime)
    d2 = lambda v: np.std(v[2:] - 2 * v[1:-1] + v[:-2])  # noqa: E731
    return float(np.std(est) / np.std(z)), float(d2(est) / d2(z))


def tremor(log, frames):
    """Tremor da medição e da estimativa: std(Δ²)/√6 em cada eixo (média quadrática dos dois), nos
    trios de quadros seguidos dentro de `frames` em que a trilha mediu. Na medição é o desvio do
    ruído (fundamentacao.md §8); na estimativa, que é filtrada (ruído correlacionado), é um índice
    de quanto ela treme, na mesma escala."""
    ok = {k for k in frames if log["status"][k] == "medido"}
    mid = sorted(k for k in ok if k - 1 in ok and k + 1 in ok)
    res = dict(trios=len(mid))
    for p in ("meas", "est"):
        var = [np.var([log[f"{p}_{a}"][k + 1] - 2 * log[f"{p}_{a}"][k] + log[f"{p}_{a}"][k - 1] for k in mid]) / 6
               for a in ("x", "y")] if mid else [np.nan]
        res[p] = float(np.sqrt(np.mean(var)))
    return res


def voos(ann, dets):
    """Voos livres do V02 entre quiques anotados (pelo menos VOO_MIN quadros). A bola em voo tem
    aceleração constante (a gravidade): ajusta uma parábola aos pontos do detector mais perto da
    anotação. Entre duas sequências de quiques a bola vai para a mão; esses intervalos não são voo e
    saem pelo resíduo da parábola (> VOO_RESIDUO). Devolve [(quadros da conta, k0, coef. x, coef. y)],
    com t = (k − k0)/FPS."""
    qs = sorted(k for k, a in ann.items() if a[3] == "quique")
    out = []
    for a, b in zip(qs, qs[1:]):
        if b - a < VOO_MIN:
            continue
        pts = []
        for k in range(a + 2, b - 1):                 # o quadro do quique tem ±1 quadro de incerteza
            r = anot_at(ann, k)
            c, d = nearest(dets[k], *r) if r is not None else (None, np.inf)
            if d <= 5:
                pts.append((k, c[0], c[1]))
        if len(pts) < 8:
            continue
        P = np.array(pts)
        t = (P[:, 0] - a) / FPS
        cx, cy = np.polyfit(t, P[:, 1], 2), np.polyfit(t, P[:, 2], 2)
        res = np.hypot(P[:, 1] - np.polyval(cx, t), P[:, 2] - np.polyval(cy, t))
        if np.sqrt(np.mean(res ** 2)) <= VOO_RESIDUO:
            out.append((list(range(a + 6, b - 2)), a, cx, cy))
    return out


def atraso(log, flights):
    """Atraso nos voos: erro de velocidade δv = v estimada − v da parábola e erro de posição,
    projetados na direção da aceleração â. Em quadros, τ = −δv·â / (|a|·dt): a velocidade estimada é
    a que a bola tinha τ quadros antes. Só quadros medidos com a trilha medindo no quadro anterior."""
    tau, dv, pos = [], [], []
    for frames, k0, cx, cy in flights:
        acc = 2 * np.array([cx[0], cy[0]])
        ah = acc / np.linalg.norm(acc)
        for k in frames:
            if not log["status"][k] == log["status"][k - 1] == "medido":
                continue
            t = (k - k0) / FPS
            v = np.array([np.polyval(np.polyder(cx), t), np.polyval(np.polyder(cy), t)])
            d = (np.array([log["vx"][k], log["vy"][k]]) - v) @ ah
            e = (np.array([log["est_x"][k] - np.polyval(cx, t), log["est_y"][k] - np.polyval(cy, t)])) @ ah
            tau.append(-d / (np.linalg.norm(acc) / FPS))
            dv.append(d)
            pos.append(e)
    med = lambda v: float(np.median(v)) if v else np.nan  # noqa: E731
    return dict(quadros=len(tau), tau=med(tau), dv=med(dv), pos=med(pos))


def quiques(log, ann):
    """Cada quique anotado: velocidade da bola antes dele (anotação em q−4 e q−2); o desfecho para a
    trilha entre q−2 e q+6 (atravessou medindo, ficou no escuro e a mesma trilha voltou, uma trilha
    nova assumiu, ou ficou sem trilha); os quadros no escuro; e a resposta: quadros até a trilha
    medir a bola com a velocidade estimada já para cima (vy < 0; o y da imagem cresce para baixo)."""
    st, out = log["status"], []
    for q in sorted(k for k, a in ann.items() if a[3] == "quique"):
        p1, p2 = anot_at(ann, q - 4), anot_at(ann, q - 2)
        v = np.hypot(p2[0] - p1[0], p2[1] - p1[1]) * FPS / 2 if p1 is not None and p2 is not None else np.nan
        if all(s == "medido" for s in st[q - 2:q + 7]):
            kind, dark = "atravessou", 0
        else:
            k = next(k for k in range(q - 2, q + 7) if st[k] != "medido")
            j = k
            while j < len(st) and st[j] == "no_escuro":
                j += 1
            dark = j - k
            kind = {"medido": "escuro_mesma", "nova_trilha": "nova"}.get(st[j] if j < len(st) else "", "sem_trilha")
        resp = np.nan
        for k in range(q, min(q + 30, len(st))):
            if st[k] in ("medido", "nova_trilha") and log["vy"][k] < 0:
                r = anot_at(ann, k)
                if r is None or np.hypot(log["meas_x"][k] - r[0], log["meas_y"][k] - r[1]) <= R_BOLA:
                    resp = k - q
                    break
        out.append(dict(q=q, v=v, desfecho=kind, escuro=dark, resposta=resp))
    return out


def consistencia(log):
    """Teste de consistência quadro a quadro (NIS): d² = rᵀ·Σr⁻¹·r, com r = medição − predição, nos
    quadros medidos pela trilha que já existia. Se o filtro declara a incerteza que de fato tem, d²
    segue uma qui-quadrado com 2 graus de liberdade: média 2 (devolvemos média/2, perto de 1) e
    mediana 1,39. Os modelos são iguais em x e y, então Σr é isotrópica (semi-eixos a = b) e
    d² = |r|²·χ²/a². O gating corta os d² > 9,21: um filtro confiante demais parece menos do que é."""
    d = [((log["meas_x"][k] - log["pred_x"][k]) ** 2 + (log["meas_y"][k] - log["pred_y"][k]) ** 2)
         * CHI2_99 / log["gate_a"][k] ** 2
         for k, s in enumerate(log["status"]) if s == "medido" and not np.isnan(log["pred_x"][k])]
    return dict(nis=float(np.mean(d) / 2), mediana=float(np.median(d)), quadros=len(d))


def retomadas(log):
    """Cada retomada da mesma trilha: o primeiro quadro medido depois de um trecho no escuro.
    Devolve [(quadro, quadros no escuro, inovação |medição − predição|, raio da busca nesse quadro)].
    A região de busca cresce no escuro; uma retomada com inovação grande depois de muito tempo no
    escuro pode ser outro objeto laranja que caiu dentro dela."""
    st, out = log["status"], []
    for run in runs_of([k for k, s in enumerate(st) if s == "no_escuro"]):
        j = run[-1] + 1
        if j < len(st) and st[j] == "medido":
            out.append((j, len(run), float(np.hypot(log["meas_x"][j] - log["pred_x"][j],
                                                    log["meas_y"][j] - log["pred_y"][j])),
                        float(max(log["gate_a"][j], log["gate_b"][j]))))
    return out


def conferidas(cfg, suspeitas):
    """Classes (RETOMADA_CONFERIDA) das retomadas suspeitas de uma rodada: Counter de bola, mao,
    objeto e "falta" (ainda não conferida), mais os quadros conferidos que não são mais suspeitos
    (a rodada mudou). None se a rodada não foi conferida."""
    if cfg not in RETOMADA_CONFERIDA:
        return None, set()
    cls = {q: k for k, qs in RETOMADA_CONFERIDA[cfg].items() for q in qs}
    qs = {q for q, *_ in suspeitas}
    return Counter(cls.get(q, "falta") for q in qs), set(cls) - qs


def ref_detector(ann, dets, ks):
    """Quadro -> (x, y) do candidato do detector mais perto da anotação (ou da interpolação), a até 5 px."""
    out = {}
    for k in ks:
        r = anot_at(ann, k)
        c, d = nearest(dets[k], *r) if r is not None else (None, np.inf)
        if d <= 5:
            out[k] = c[:2]
    return out


def fig_sigma_serie(logs, ann, dets, path, janela=(395, 471)):
    """V02, y(t) em três quiques: a bola (detector) e a estimativa de cada configuração."""
    ks = list(range(*janela))
    ref = ref_detector(ann, dets, ks)
    qs = [k for k in ks if k in ann and ann[k][3] == "quique"]
    fig, axes = plt.subplots(2, 3, figsize=(11, 5.4), sharex=True, sharey=True)
    for i, c in enumerate(CONFIGS_II):
        ax, L, col = axes[i // 3, i % 3], logs[c], COR_MODELO[c[0]]
        st = np.array(L["status"])[ks]
        for q in qs:
            ax.axvline(q, color=AXIS, lw=0.8, zorder=0)
        ax.plot(list(ref), [p[1] for p in ref.values()], "o", ms=2.5, color="#b0b0b0", zorder=1)
        lit = np.isin(st, ["medido", "nova_trilha"])
        ax.plot(ks, np.where(lit, L["est_y"][ks], np.nan), "-", color=col, lw=1.6, zorder=2)
        dark = st == "no_escuro"
        ax.plot(np.array(ks)[dark], L["est_y"][ks][dark], "x", ms=4, mew=1.2, color=col, zorder=3)
        new = st == "nova_trilha"
        ax.plot(np.array(ks)[new], L["est_y"][ks][new], "s", ms=6, mfc="none", mec=INK, mew=1.1, zorder=4)
        ax.set_title(f"{nome(c)} ({NIVEIS[i % 3]})", fontsize=9.5, loc="left")
        style(ax)
    ys = [p[1] for p in ref.values()]
    axes[0, 0].set_ylim(max(ys) + 40, min(ys) - 25)        # y da imagem cresce para baixo
    for ax in axes[1]:
        ax.set_xlabel("quadro")
    for ax in axes[:, 0]:
        ax.set_ylabel("y (px, largura 960)")
    h = [plt.Line2D([], [], ls="", marker="o", ms=4, color="#b0b0b0"),
         plt.Line2D([], [], color=SERIE[0], lw=1.6), plt.Line2D([], [], color=SERIE[1], lw=1.6),
         plt.Line2D([], [], ls="", marker="x", ms=5, mew=1.2, color=INK2),
         plt.Line2D([], [], ls="", marker="s", ms=6, mfc="none", mec=INK),
         plt.Line2D([], [], color=AXIS, lw=0.8)]
    fig.legend(h, ["bola (detector)", "estimativa CV", "estimativa CA", "só predição (no escuro)", "trilha nova",
                   "quique anotado"], loc="lower center", ncol=6, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_sigma_resumo(teo, trem, lag, cov, acc, path):
    """Elefante × peixinho-dourado em quatro números, do teimoso ao nervoso (CV e CA)."""
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.6))
    xs = np.arange(3)
    paineis = [("Tremor que passa para a estimativa\n(V03, % do tremor da medição)",
                lambda c: 100 * trem[c][0]["est"] / trem[c][0]["meas"], lambda c: 100 * teo[c]["tremor"]),
               ("Atraso da velocidade nos voos\n(V02, quadros)", lambda c: lag[c]["tau"], lambda c: teo[c]["tau"]),
               ("A trilha mediu a bola\n(V04, % dos quadros com a bola visível)", lambda c: cov[c], None),
               ("Erro da estimativa contra a anotação\n(V04, mediana, px)", lambda c: acc[c]["med_estimativa"], None)]
    for ax, (title, med, teor) in zip(axes, paineis):
        for m in ("cv", "ca"):
            cs = [c for c in CONFIGS_II if c[0] == m]
            ax.plot(xs, [med(c) for c in cs], "-o", color=COR_MODELO[m], lw=2, ms=6, label=f"{m.upper()} (medido)")
            if teor is not None:
                ax.plot(xs, [teor(c) for c in cs], "--o", color=COR_MODELO[m], lw=1, ms=6, mfc="white",
                        label=f"{m.upper()} (teoria)")
        ax.set_xticks(xs, NIVEIS)
        ax.set_xlim(-0.3, 2.3)
        ax.set_ylim(0, None)
        ax.set_title(title, fontsize=9, loc="left")
        style(ax)
    raw = acc[CONFIGS_II[0]]["med_medicao"]
    axes[3].axhline(raw, color=INK2, lw=1)
    axes[3].annotate(f"medição crua ({raw:.1f} px)".replace(".", ","), (2.25, raw), xytext=(0, -3),
                     textcoords="offset points", ha="right", va="top", fontsize=7.5, color=INK2)
    axes[0].legend(fontsize=7.5, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_sigma_oclusao(oc, path, cfgs=(("cv", 800), ("cv", 5000), ("ca", 6000))):
    """Erro da predição no escuro e raio da busca: voo (V02, 12 quadros no ápice) e bola rolando
    (V03, 30 quadros), para o CV intermediário e nervoso e o CA intermediário."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.9))
    for ax, (cid, title) in zip(axes, (("v02_apice_12", "V02: 12 quadros escondidos no ápice do voo"),
                                       ("v03_30", "V03: 30 quadros escondidos, bola rolando"))):
        top = 0.0
        for c in cfgs:
            r = oc[(cid, c)]
            n = np.arange(1, len(r["erros"]) + 1)
            ls = TRACO_NIVEL[CONFIGS_II.index(c) % 3]
            ax.plot(n, r["erros"], ls, color=COR_MODELO[c[0]], lw=2, label=f"{nome(c)}: erro ({r['desfecho']})")
            ax.plot(n, r["gates"], ls, color=COR_MODELO[c[0]], lw=0.9, alpha=0.6)
            top = max(top, np.nanmax(r["erros"]))
        ax.plot([], [], color=INK2, lw=0.9, alpha=0.6, label="linha fina: raio da região de busca")
        ax.set_ylim(0, 1.6 * top)
        ax.set_xlabel("quadros escondidos")
        ax.set_ylabel("px (largura 960)")
        ax.set_title(title, fontsize=9.5, loc="left")
        ax.legend(fontsize=7.5, frameon=False, loc="upper left")
        style(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def exp_sigma_d(refazer):
    out = os.path.join(OUT, "sigma_d")
    runs = os.path.join(out, "runs")
    os.makedirs(runs, exist_ok=True)
    casos, tab_oc = {}, os.path.join(OUT, "oclusao", "tabela_oclusao.csv")
    if os.path.exists(tab_oc):
        with open(tab_oc, newline="", encoding="utf-8") as f:
            casos = {r["caso"]: r for r in csv.DictReader(f) if r["caso"] in CASOS_II}
    pool = ThreadPoolExecutor(max_workers=6)
    flags = lambda c: ["--model", c[0], "--sigma-proc", c[1]]  # noqa: E731
    f_log = {(v, c): pool.submit(run_track, video, os.path.join(runs, f"{v}_{c[0]}{c[1]}"), flags(c), refazer)
             for v, (video, _) in ANOT.items() for c in CONFIGS_II}
    f_oc = {(cid, c): pool.submit(run_track, V02 if cid.startswith("v02") else V03,
                                  os.path.join(runs, f"oc_{cid}_{c[0]}{c[1]}"),
                                  flags(c) + ["--anteparo", casos[cid]["anteparo"]], refazer)
            for cid in casos for c in CONFIGS_II}
    f_det = {v: pool.submit(detections, video, os.path.join(OUT, "anotacao", f"det_{v}.pkl"), refazer)
             for v, (video, _) in ANOT.items()}
    f_var = {(v, var): pool.submit(run_track, ANOT[v][0], os.path.join(runs, f"{v}_{CANDIDATO[0]}{CANDIDATO[1]}_{var}"),
                                   flags(CANDIDATO) + ["--sigma-meas", p["sigma_meas"], "--max-dark", p["max_dark"]],
                                   refazer)
             for v in ("V02", "V04") for var, p in VARIANTES.items()}
    res = {}
    for v, (video, path) in ANOT.items():
        raw = load_anot(path, video_width(video))
        bad = ANOT_ERRADA.get(v, set()) | ANOT_AMBIGUA.get(v, set())
        ann = {k: a for k, a in raw.items() if k not in bad}
        dets = f_det[v].result()
        logs = {c: load_log(f_log[(v, c)].result()) for c in CONFIGS_II}
        cats = {c: classify(logs[c], ann, dets) for c in CONFIGS_II}
        res[v] = dict(raw=raw, ann=ann, dets=dets, logs=logs, cats=cats, acc=accuracy_common(logs, cats, ann),
                      swaps={c: swaps(logs[c], ann, dets) for c in CONFIGS_II})
    var_logs = {v: {CANDIDATO + (var,): load_log(f_var[(v, var)].result()) for var in VARIANTES} for v in ("V02", "V04")}
    vis_keys = ["na_bola", "escuro_detectada", "escuro_nao_detectada", "sem_trilha", "outro_objeto"]

    # 1. teoria: o filtro em regime permanente, com a gravidade medida nos voos do V02
    a2, d2 = res["V02"]["ann"], res["V02"]["dets"]
    flights = voos(a2, d2)
    g = float(np.median([np.hypot(2 * cx[0], 2 * cy[0]) for _, _, cx, cy in flights]))
    teo = {}
    for c in CONFIGS_II:
        gates = semi_axes(c[0], c[1], 2.0, FPS, 11)
        ruido, trem = ruido_regime(*c)
        lp, lv, inov = lag_regime(g, *c)
        teo[c] = dict(raio=gates[0], raio_10=gates[10], ruido=ruido, tremor=trem, pos=lp, vel=lv,
                      tau=-lv / (g / FPS), inov=inov, d2=(inov / (gates[0] / np.sqrt(CHI2_99))) ** 2)
    print(f"\nGravidade na imagem (V02, mediana de {len(flights)} voos): {g:.0f} px/s²")
    print("\nTeoria: o filtro em regime permanente (σm = 2 px, 60 fps)")
    print("| Configuração | Raio da busca | Busca após 10 quadros no escuro | Ruído que passa (desvio) | Tremor que passa "
          "| Atraso sob a gravidade: posição / velocidade / quadros | Inovação sob a gravidade (d²) |")
    print("|---|---|---|---|---|---|---|")
    for c, t in teo.items():
        print(f"| {nome(c)} | {fmt(t['raio'])} px | {fmt(t['raio_10'])} px | {fmt(100 * t['ruido'], 0)}% "
              f"| {fmt(100 * t['tremor'], 0)}% | {t['pos']:+.1f} px / {t['vel']:+.0f} px/s / {fmt(t['tau'])} "
              f"| {fmt(t['inov'])} px ({fmt(t['d2'], 1)}) |")

    # 2. variância: tremor na bola rolando (V03) e nos voos do V02 (longe dos quiques)
    qs2 = [k for k, a in a2.items() if a[3] == "quique"]
    fr02 = [k for k in range(len(res["V02"]["logs"][CONFIGS_II[0]]["status"]))
            if anot_at(a2, k) is not None and all(abs(k - q) > 6 for q in qs2)]
    trem = {c: (tremor(res["V03"]["logs"][c], range(*V03_TREMOR)), tremor(res["V02"]["logs"][c], fr02))
            for c in CONFIGS_II}
    print(f"\nTremor, std(Δ²)/√6 (V03 q{V03_TREMOR[0]}–{V03_TREMOR[1] - 1}; V02 longe dos quiques):")
    print("| Configuração | V03: medição / estimativa (trios) | V02: medição / estimativa (trios) |")
    print("|---|---|---|")
    for c, (t3, t2) in trem.items():
        print(f"| {nome(c)} | {fmt(t3['meas'], 3)} / {fmt(t3['est'], 3)} px ({t3['trios']}) "
              f"| {fmt(t2['meas'], 2)} / {fmt(t2['est'], 2)} px ({t2['trios']}) |")

    # 3. erro contra a anotação e cobertura
    print("\nRastreador contra a anotação (σm = 2):")
    print("| Vídeo | Configuração | " + " | ".join(n for _, n in CATS) + " | Trilhas novas na bola |")
    print("|---|---|" + "---|" * len(CATS) + "---|")
    tab = []
    for v, r in res.items():
        for c in CONFIGS_II:
            cnt, sw = Counter(r["cats"][c].values()), r["swaps"][c]
            nb = sum(1 for _, s in sw if s == "na bola")
            print(f"| {v} | {nome(c)} | " + " | ".join(str(cnt.get(k, 0)) for k, _ in CATS) + f" | {nb}/{len(sw)} |")
            tab.append(dict(video=v, modelo=c[0], sigma_d=c[1], **{k: cnt.get(k, 0) for k, _ in CATS},
                            trocas=len(sw), trocas_na_bola=nb))
            odd = [k for k, x in sorted(r["cats"][c].items()) if x in ("outro_objeto", "falso")]
            if odd or nb < len(sw):
                print(f"    {nome(c)}: outro objeto/falso em {odd}; trocas fora da bola ou sem referência: "
                      f"{[(k, s) for k, s in sw if s != 'na bola']}")
    with open(os.path.join(out, "categorias.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(tab[0]))
        w.writeheader()
        w.writerows(tab)
    print("\nMedição e estimativa contra a anotação, nos quadros em que todas as configurações mediram a bola:")
    print("| Vídeo | Quadros | Medição: mediana / p90 | " + " | ".join(nome(c) for c in CONFIGS_II) + " |")
    print("|---|---|---|" + "---|" * len(CONFIGS_II))
    for v, r in res.items():
        a = r["acc"]
        a0 = a[CONFIGS_II[0]]
        print(f"| {v} | {a0['quadros']} | {fmt(a0['med_medicao'], 2)} / {fmt(a0['p90_medicao'], 2)} | "
              + " | ".join(f"{fmt(a[c]['med_estimativa'], 2)} / {fmt(a[c]['p90_estimativa'], 2)}" for c in CONFIGS_II)
              + " |")

    # 4. atraso nos voos do V02 (medido x teoria) e consistência
    print(f"\nAtraso nos voos do V02 ({len(flights)} voos com ≥ {VOO_MIN} quadros) e consistência (NIS médio / 2, "
          "mediana de d²; consistente: 1 e 1,39):")
    print("| Configuração | Quadros | Atraso medido: quadros / δv / posição | Teoria: quadros / δv / posição "
          "| Consistência V02 | Consistência V04 |")
    print("|---|---|---|---|---|---|")
    lag, cons = {}, {}
    for c in CONFIGS_II:
        lag[c] = atraso(res["V02"]["logs"][c], flights)
        cons[c] = {v: consistencia(res[v]["logs"][c]) for v in ("V02", "V04")}
        L, t = lag[c], teo[c]
        print(f"| {nome(c)} | {L['quadros']} | {fmt(L['tau'])} / {L['dv']:+.0f} px/s / {L['pos']:+.1f} px "
              f"| {fmt(t['tau'])} / {t['vel']:+.0f} px/s / {t['pos']:+.1f} px | "
              + " | ".join(f"{fmt(cons[c][v]['nis'], 2)} / {fmt(cons[c][v]['mediana'], 2)} ({cons[c][v]['quadros']})"
                           for v in ("V02", "V04")) + " |")

    # 5. quiques do V02
    bq = {c: quiques(res["V02"]["logs"][c], a2) for c in CONFIGS_II}
    faixas = [("≥ 300 px/s", 300, np.inf), ("100–300 px/s", 100, 300), ("< 100 px/s", 0, 100)]
    kinds = [("atravessou", "atravessou"), ("escuro_mesma", "escuro e a mesma trilha"), ("nova", "trilha nova"),
             ("sem_trilha", "sem trilha")]
    print("\nQuiques do V02 (velocidade antes do quique pela anotação):")
    print("| Configuração | Faixa | Quiques | " + " | ".join(n for _, n in kinds) + " | Quadros no escuro (mediana) "
          "| Resposta em quadros (mediana) |")
    print("|---|---|---|" + "---|" * len(kinds) + "---|---|")
    for c in CONFIGS_II:
        for fname, lo, hi in faixas:
            sel = [b for b in bq[c] if lo <= b["v"] < hi]
            cnt = Counter(b["desfecho"] for b in sel)
            dk = [b["escuro"] for b in sel if b["desfecho"] != "atravessou"]
            rs = [b["resposta"] for b in sel if np.isfinite(b["resposta"])]
            print(f"| {nome(c)} | {fname} | {len(sel)} | " + " | ".join(str(cnt.get(k, 0)) for k, _ in kinds)
                  + f" | {fmt(float(np.median(dk)) if dk else np.nan, 0)} | {fmt(float(np.median(rs)) if rs else np.nan, 0)} |")
    sem_v = [b["q"] for b in bq[CONFIGS_II[0]] if np.isnan(b["v"])]
    if sem_v:
        print(f"    sem velocidade (anotação incompleta antes do quique): {sem_v}")

    # 6. oclusões do experimento (iii) com cada configuração
    if casos:
        base = {"V02": res["V02"]["logs"][("cv", 800)], "V03": res["V03"]["logs"][("cv", 800)]}
        clips = {"V02": Clip(V02, *V02_TRECHO), "V03": Clip(V03, *V03_TRECHO)}
        refs = {v: clips[v].reference(base[v]) for v in clips}
        print("\nOclusões do experimento (iii) com cada configuração: desfecho, inovação × raio da busca ao reaparecer")
        print("| Caso | " + " | ".join(nome(c) for c in CONFIGS_II) + " |")
        print("|---|" + "---|" * len(CONFIGS_II))
        oc = {}
        for cid, row in casos.items():
            v = "V02" if cid.startswith("v02") else "V03"
            blk = list(range(int(row["q0"]), int(row["q1"]) + 1))
            cells = []
            for c in CONFIGS_II:
                r = analyze(load_log(f_oc[(cid, c)].result()), refs[v], blk, kinematic=False)
                oc[(cid, c)] = r
                cells.append(f"{r['desfecho']}: {fmt(r['inov_v0'])} × {fmt(r['gate_v0'])}")
            print(f"| {cid} ({len(blk)}) | " + " | ".join(cells) + " |")
        fig_sigma_oclusao(oc, os.path.join(out, "oclusao.png"))
    else:
        print("\n(Sem a tabela do experimento (iii): rode antes `experimentos.py oclusao`.)")

    # 7. retomadas da mesma trilha no V04 take2 inteiro: o risco de distrator da região de busca larga
    logs04 = {**res["V04"]["logs"], **var_logs["V04"]}
    ret = {c: retomadas(L) for c, L in logs04.items()}
    sus = {c: [r for r in rs if r[1] >= RETOMADA_ESCURO and r[2] > RETOMADA_SALTO] for c, rs in ret.items()}
    print(f"\nRetomadas da mesma trilha no V04 take2 inteiro ({len(logs04[CONFIGS_II[0]]['status'])} quadros). "
          f"Suspeitas: inovação > {RETOMADA_SALTO:g} px depois de ≥ {RETOMADA_ESCURO} quadros no escuro.")
    print(f"| Rodada | Retomadas | Depois de ≥ {RETOMADA_ESCURO} no escuro | Raio da busca nelas ÷ raio do regime "
          "(mediana / máx.) | Suspeitas | Acima de 60 px | Conferidas: bola / bola na mão / outro objeto |")
    print("|---|---|---|---|---|---|---|")
    tab, f_mos = [], []
    for c, rs in ret.items():
        teo_gate = semi_axes(c[0], c[1], sigma_meas_de(c), FPS, max(r[1] for r in rs) + 1)
        longas = [r for r in rs if r[1] >= RETOMADA_ESCURO]
        razao = [g / teo_gate[d] for _, d, _, g in longas]
        n, sobra = conferidas(c, sus[c])
        print(f"| {nome(c)} | {len(rs)} | {len(longas)} | {fmt(float(np.median(razao)), 2)} / {fmt(max(razao))} "
              f"| {len(sus[c])} | {sum(r[2] > 60 for r in sus[c])} | "
              + ("—" if n is None else f"{n['bola']} / {n['mao']} / {n['objeto']}") + " |")
        if n is not None and (n["falta"] or sobra):
            print(f"    {nome(c)}: a conferência não bate com a rodada. Faltam conferir "
                  f"{sorted(q for q, *_ in sus[c] if q not in set().union(*RETOMADA_CONFERIDA[c].values()))}; "
                  f"conferidas que não são mais suspeitas: {sorted(sobra)}")
        cls = {q: k for k, qs in RETOMADA_CONFERIDA.get(c, {}).items() for q in qs}
        tab += [dict(rodada=nome(c), quadro=q, escuro=d, inovacao=round(s, 1), raio=round(g, 1),
                     conferida=cls.get(q, "")) for q, d, s, g in sus[c]]
        mos = os.path.join(out, f"retomadas_{'_'.join(map(str, c))}.png")
        if c in RETOMADA_CONFERIDA and sus[c] and (refazer or n["falta"] or not os.path.exists(mos)):
            notes = {q: f"{d}esc {s:.0f}px {cls.get(q, 'NAO CONFERIDA')}" for q, d, s, _ in sus[c]}
            f_mos.append(pool.submit(fig_suspeitas, V04["take2"], [q for q, *_ in sus[c]], res["V04"]["raw"],
                                     res["V04"]["dets"], logs04[c], notes, mos, 70))
    with open(os.path.join(out, "retomadas_suspeitas.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(tab[0]))
        w.writeheader()
        w.writerows(tab)

    # 8. o candidato com outro σm e com max-dark menor
    print(f"\n{nome(CANDIDATO)} com outro σm e com max-dark menor (erro nos quadros em que as quatro rodadas mediram "
          "a bola):")
    print("| Rodada | Raio da busca: regime / após 20 no escuro | V04: mediu a bola | V04: erro da estimativa "
          "(mediana / p90) | V02: mediu a bola | V02: erro da estimativa (mediana / p90) | Consistência V02 / V04 "
          "| Retomadas suspeitas no V04 (acima de 60 px) |")
    print("|---|---|---|---|---|---|---|---|")
    cand = {v: {CANDIDATO: res[v]["logs"][CANDIDATO], **var_logs[v]} for v in ("V02", "V04")}
    cats_c = {v: {c: classify(L, res[v]["ann"], res[v]["dets"]) for c, L in cand[v].items()} for v in cand}
    acc_c = {v: accuracy_common(cand[v], cats_c[v], res[v]["ann"]) for v in cand}
    for c in cand["V04"]:
        g = semi_axes(c[0], c[1], sigma_meas_de(c), FPS, 21)
        cells = []
        for v in ("V04", "V02"):
            cnt, a = Counter(cats_c[v][c].values()), acc_c[v][c]
            cells += [f"{cnt['na_bola']} ({fmt(100 * cnt['na_bola'] / sum(cnt[k] for k in vis_keys), 0)}%)",
                      f"{fmt(a['med_estimativa'], 2)} / {fmt(a['p90_estimativa'], 2)} px"]
        print(f"| {nome(c)} | {fmt(g[0])} / {fmt(g[20])} px | " + " | ".join(cells) + " | "
              + " / ".join(fmt(consistencia(cand[v][c])["nis"], 2) for v in ("V02", "V04"))
              + f" | {len(sus[c])} ({sum(r[2] > 60 for r in sus[c])}) |")
    print(f"    ({acc_c['V04'][CANDIDATO]['quadros']} quadros comuns no V04 e {acc_c['V02'][CANDIDATO]['quadros']} no V02)")
    for fu in f_mos:
        fu.result()
    pool.shutdown()

    # 9. figuras
    fig_sigma_serie(res["V02"]["logs"], a2, d2, os.path.join(out, "serie.png"))
    cov = {}
    for c in CONFIGS_II:
        cnt = Counter(res["V04"]["cats"][c].values())
        cov[c] = 100 * cnt["na_bola"] / sum(cnt[k] for k in vis_keys)
    fig_sigma_resumo(teo, trem, lag, cov, res["V04"]["acc"], os.path.join(out, "resumo.png"))
    os.makedirs(FIG_RELATORIO, exist_ok=True)
    for name in FIGS_SIGMA_D:
        if os.path.exists(os.path.join(out, name)):
            shutil.copy(os.path.join(out, name), os.path.join(FIG_RELATORIO, f"sigma_d_{name}"))
    print(f"\nTabelas e figuras em {out} (as do relatório também em {FIG_RELATORIO})")


# ============================================================== experimento (i)
def nome_i(cfg):
    """("ca", 6000, 20) -> "CA 6000"."""
    return f"{cfg[0].upper()} {cfg[1]:g}"


def maior(cands):
    """Trajetória bruta num quadro: o candidato de maior área (o centroide do maior componente conectado, a
    medição do enunciado), sem filtro e sem região de busca. None se o detector não achou nada."""
    return max(cands, key=lambda c: c[2]) if cands else None


def filtrada(log):
    """Trajetória filtrada: quadro -> (x, y, medindo?) nos quadros em que a trilha tem estimativa, medindo
    (medido, nova_trilha) ou só predizendo (no_escuro)."""
    return {k: (log["est_x"][k], log["est_y"][k], s != "no_escuro") for k, s in enumerate(log["status"])
            if s in ("medido", "nova_trilha", "no_escuro")}


def desvios(P):
    """Variância da posição de uma trajetória (n×2, quadros seguidos): desvio-padrão perpendicular à reta e
    à parábola ajustadas a ela (medir_ruido.perp_residual) e o tremor std(Δ²)/√6 (média quadrática dos dois
    eixos), que mede só a parte que muda de um quadro para o outro."""
    d2 = P[2:] - 2 * P[1:-1] + P[:-2]
    return dict(reta=float(perp_residual(P, 1).std()), parabola=float(perp_residual(P, 2).std()),
                tremor=float(np.sqrt(np.mean(d2.var(axis=0) / 6))))


def residuo_comum(ref, trajs, degree=2):
    """Desvio perpendicular de cada trajetória (n×2) à parábola ajustada à trajetória de referência: todas
    contra a mesma curva, para comparar no gráfico."""
    c = ref.mean(0)
    _, _, vt = np.linalg.svd(ref - c)
    coef = np.polyfit((ref - c) @ vt[0], (ref - c) @ vt[1], degree)
    return [(P - c) @ vt[1] - np.polyval(coef, (P - c) @ vt[0]) for P in trajs]


def comparar(traj, ann):
    """Uma trajetória ({quadro: (x, y, medindo?)}) contra a anotação. Com a bola visível: os quadros com
    ponto, os perto da bola (até R_BOLA) e o erro (média, mediana, quadros) em todos, medindo e no escuro.
    Com a bola invisível: os pontos medidos (falsos positivos). A predição no escuro não conta como falso
    positivo: prever onde está a bola escondida é o papel do filtro."""
    err = {k: float(np.hypot(traj[k][0] - a[1], traj[k][1] - a[2])) for k, a in ann.items() if a[0] and k in traj}
    resumo = lambda v: (float(np.mean(v)), float(np.median(v)), len(v)) if v else (np.nan, np.nan, 0)  # noqa: E731
    return dict(visiveis=sum(1 for a in ann.values() if a[0]), com=set(err),
                perto={k for k, e in err.items() if e <= R_BOLA}, todos=resumo(list(err.values())),
                medindo=resumo([e for k, e in err.items() if traj[k][2]]),
                escuro=resumo([e for k, e in err.items() if not traj[k][2]]),
                falsos=sum(1 for k, a in ann.items() if not a[0] and k in traj and traj[k][2]))


def residuos_voo(log, dets, flights):
    """Nos voos do V02: erro ao longo da gravidade, (posição − parábola do voo)·â, da trajetória bruta e da
    filtrada (só nos quadros medindo), por quadros desde o quique. Negativo: a posição ficou para trás, do
    lado oposto ao da aceleração."""
    out = []
    for frames, k0, cx, cy in flights:
        acc = 2 * np.array([cx[0], cy[0]])
        ah = acc / np.linalg.norm(acc)
        rows = []
        for k in range(k0 + 2, frames[-1] + 1):
            t = (k - k0) / FPS
            p = np.array([np.polyval(cx, t), np.polyval(cy, t)])
            b = maior(dets[k])
            rb = (np.array(b[:2]) - p) @ ah if b is not None else np.nan
            rf = ((np.array([log["est_x"][k], log["est_y"][k]]) - p) @ ah
                  if log["status"][k] in ("medido", "nova_trilha") else np.nan)
            rows.append((k - k0, rb, rf))
        out.append(np.array(rows))
    return out


def fig_trajetoria_xy(res, path, cfg=CONFIGS_I[1]):
    """x(t) e y(t): a trajetória bruta (detector) e a filtrada, na bola rolando (V03), nos voos e quiques
    (V02) e numa jogada (V04)."""
    titulos = {"V03": "V03, bola rolando", "V02": "V02, voos e quiques", "V04": "V04, jogada"}
    fig, axes = plt.subplots(3, 2, figsize=(11, 8.6))
    col = COR_MODELO[cfg[0]]
    for i, v in enumerate(("V03", "V02", "V04")):
        r, (a, b) = res[v], JANELAS_I[v]
        ks = np.arange(a, b)
        bruta = {k: maior(r["dets"][k]) for k in ks}
        kb = [k for k in ks if bruta[k] is not None]
        L = r["logs"][cfg]
        st = np.array(L["status"])[ks]
        ev = [k for k in ks if k in r["raw"] and r["raw"][k][3]]
        for j, eixo in enumerate(("x", "y")):
            ax = axes[i, j]
            for q in ev:
                ax.axvline(q, color=AXIS, lw=0.8, zorder=0)
            vals = [bruta[k][j] for k in kb]
            ax.plot(kb, vals, "o", ms=2.6, color="#9e9e9e", zorder=1)
            est = L[f"est_{eixo}"][ks]
            ax.plot(ks, np.where(np.isin(st, ["medido", "nova_trilha"]), est, np.nan), "-", color=col, lw=1.5,
                    zorder=2)
            dark, new = st == "no_escuro", st == "nova_trilha"
            ax.plot(ks[dark], est[dark], "x", ms=4, mew=1.1, color=col, zorder=3)
            ax.plot(ks[new], est[new], "s", ms=5.5, mfc="none", mec=INK, mew=1.0, zorder=4)
            pad = 0.12 * (max(vals) - min(vals)) + 5          # limites pela bruta: a predição no escuro pode sair
            ax.set_ylim(min(vals) - pad, max(vals) + pad)
            if eixo == "y":
                ax.invert_yaxis()                             # y da imagem cresce para baixo
            ax.set_title(f"{titulos[v]}: {eixo}(t)", fontsize=9.5, loc="left")
            ax.set_ylabel(f"{eixo} (px, largura 960)")
            style(ax)
    for ax in axes[2]:
        ax.set_xlabel("quadro")
    h = [plt.Line2D([], [], ls="", marker="o", ms=4, color="#9e9e9e"), plt.Line2D([], [], color=col, lw=1.5),
         plt.Line2D([], [], ls="", marker="x", ms=5, mew=1.1, color=col),
         plt.Line2D([], [], ls="", marker="s", ms=5.5, mfc="none", mec=INK), plt.Line2D([], [], color=AXIS, lw=0.8)]
    fig.legend(h, ["bruta (detector, maior componente)", f"filtrada ({nome_i(cfg)}, medindo)",
                   "filtrada, só predição (no escuro)", "trilha nova", "quique ou rede anotado"],
               loc="lower center", ncol=5, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_trajetoria_residuo(res, flights, path):
    """(a) V03: desvio perpendicular à parábola ajustada à trajetória bruta; (b) V02: erro ao longo da
    gravidade nos voos, por quadros desde o quique (o atraso do CV)."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.0))
    r3, ks = res["V03"], list(range(*V03_TREMOR))
    B = np.array([maior(r3["dets"][k])[:2] for k in ks])
    F = [np.array([[r3["logs"][c]["est_x"][k], r3["logs"][c]["est_y"][k]] for k in ks]) for c in CONFIGS_I]
    rb, *rf = residuo_comum(B, [B] + F)
    ax = axes[0]
    ax.plot(ks, rb, "-o", ms=2.6, lw=0.7, color="#9e9e9e", label="bruta (detector)")
    for c, rr in zip(CONFIGS_I, rf):
        ax.plot(ks, rr, "-", lw=1.6, color=COR_MODELO[c[0]], label=f"filtrada {nome_i(c)}")
    ax.axhline(0, color=AXIS, lw=0.8, zorder=0)
    todos = np.concatenate([rb, *rf])
    ax.set_ylim(todos.min() - 0.05, todos.max() + 0.16)          # espaço para a legenda em cima
    ax.set_xlabel("quadro")
    ax.set_ylabel("desvio perpendicular (px)")
    ax.set_title("V03, bola rolando: desvio perpendicular à parábola\nda trajetória bruta", fontsize=9.5, loc="left")
    ax.legend(fontsize=7.5, frameon=False, loc="upper left", ncol=3)
    style(ax)
    ax = axes[1]
    d2 = res["V02"]["dets"]
    for s in residuos_voo(res["V02"]["logs"][CONFIGS_I[0]], d2, flights):    # a bruta é a mesma nas duas rodadas
        ax.plot(s[:, 0], s[:, 1], "o", ms=2.2, color="#9e9e9e", zorder=1)
    for c in CONFIGS_I:
        por_quadro = {}
        for s in residuos_voo(res["V02"]["logs"][c], d2, flights):
            ax.plot(s[:, 0], s[:, 2], "-", lw=0.7, alpha=0.35, color=COR_MODELO[c[0]], zorder=2)
            for x, y in s[:, [0, 2]]:
                if not np.isnan(y):
                    por_quadro.setdefault(int(x), []).append(y)
        xs = sorted(por_quadro)
        ax.plot(xs, [np.median(por_quadro[x]) for x in xs], "-", lw=2.2, color=COR_MODELO[c[0]], zorder=3,
                label=f"filtrada {nome_i(c)} (mediana dos voos)")
    ax.plot([], [], "o", ms=3, color="#9e9e9e", label="bruta (detector)")
    ax.axhline(0, color=AXIS, lw=0.8, zorder=0)
    ax.set_xlabel("quadros desde o quique")
    ax.set_ylabel("erro ao longo da gravidade (px)")
    ax.set_title(f"V02, {len(flights)} voos: posição − parábola do voo, na direção da\naceleração "
                 "(negativo: atrasada)", fontsize=9.5, loc="left")
    ax.legend(fontsize=7.5, frameon=False, loc="upper left")
    style(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def exp_trajetoria(refazer):
    out = os.path.join(OUT, "trajetoria")
    runs = os.path.join(out, "runs")
    os.makedirs(runs, exist_ok=True)
    os.makedirs(os.path.join(OUT, "anotacao"), exist_ok=True)     # cache dos candidatos, o mesmo do anotacao
    pool = ThreadPoolExecutor(max_workers=6)
    f_log = {(v, c): pool.submit(run_track, video, os.path.join(runs, f"{v}_{c[0]}{c[1]}_md{c[2]}"),
                                 ["--model", c[0], "--sigma-proc", c[1], "--max-dark", c[2]], refazer)
             for v, (video, _) in ANOT.items() for c in CONFIGS_I}
    f_det = {v: pool.submit(detections, video, os.path.join(OUT, "anotacao", f"det_{v}.pkl"), refazer)
             for v, (video, _) in ANOT.items()}
    res = {}
    for v, (video, path) in ANOT.items():
        raw = load_anot(path, video_width(video))
        bad = ANOT_ERRADA.get(v, set()) | ANOT_AMBIGUA.get(v, set())
        ann = {k: a for k, a in raw.items() if k not in bad}
        dets = f_det[v].result()
        logs = {c: load_log(f_log[(v, c)].result()) for c in CONFIGS_I}
        trajs = {"bruta": {k: (b[0], b[1], True) for k, b in enumerate(map(maior, dets)) if b is not None}}
        trajs.update({c: filtrada(logs[c]) for c in CONFIGS_I})
        res[v] = dict(raw=raw, ann=ann, dets=dets, logs=logs, cmp={t: comparar(T, ann) for t, T in trajs.items()})
    pool.shutdown()
    rotulo = lambda t: "bruta (detector)" if t == "bruta" else f"filtrada {nome_i(t)}"  # noqa: E731

    # 1. variância da posição na bola rolando (V03), com a trilha estabelecida nas duas rodadas
    r3, ks = res["V03"], list(range(*V03_TREMOR))
    if any(maior(r3["dets"][k]) is None or any(r3["logs"][c]["status"][k] != "medido" for c in CONFIGS_I)
           for k in ks):
        raise SystemExit(f"V03 q{ks[0]}–{ks[-1]}: falta medição em algum quadro; o desvio precisa de quadros seguidos")
    P = {"bruta": np.array([maior(r3["dets"][k])[:2] for k in ks])}
    P.update({c: np.array([[r3["logs"][c]["est_x"][k], r3["logs"][c]["est_y"][k]] for k in ks]) for c in CONFIGS_I})
    P["anotacao"] = np.array([r3["ann"][k][1:3] for k in ks])
    var = {t: desvios(p) for t, p in P.items()}
    print(f"\nVariância da posição na bola rolando (V03 q{ks[0]}–{ks[-1]}, {len(ks)} quadros seguidos):")
    print("| Trajetória | Desvio em torno da reta | Desvio em torno da parábola | Tremor, std(Δ²)/√6 |")
    print("|---|---|---|---|")
    for t, d in var.items():
        nm = "anotação (clique)" if t == "anotacao" else rotulo(t)
        print(f"| {nm} | {fmt(d['reta'], 3)} px | {fmt(d['parabola'], 3)} px | {fmt(d['tremor'], 3)} px |")

    # 2. cobertura e erro contra a anotação, nos quadros com a bola visível
    print("\nCobertura nos quadros com a bola visível (perto: até 10 px da anotação). Recuperados: o detector não "
          "achou nada e a filtrada está perto da bola; perdidos: a bruta está perto da bola e a filtrada não.")
    print("| Vídeo | Bola visível | Trajetória | Com ponto | Perto da bola | Recuperados / perdidos "
          "| Pontos medidos com a bola invisível |")
    print("|---|---|---|---|---|---|---|")
    tab = []
    for v, r in res.items():
        cb = r["cmp"]["bruta"]
        for t, cm in r["cmp"].items():
            rec, perd = (cm["perto"] - cb["com"], cb["perto"] - cm["perto"]) if t != "bruta" else (set(), set())
            pct = lambda n: f"{n} ({fmt(100 * n / cm['visiveis'], 0)}%)"  # noqa: E731
            print(f"| {v} | {cm['visiveis']} | {rotulo(t)} | {pct(len(cm['com']))} | {pct(len(cm['perto']))} | "
                  + ("—" if t == "bruta" else f"{len(rec)} / {len(perd)}") + f" | {cm['falsos']} |")
            tab.append(dict(video=v, trajetoria=rotulo(t), visiveis=cm["visiveis"], com_ponto=len(cm["com"]),
                            perto=len(cm["perto"]), recuperados=len(rec), perdidos=len(perd), falsos=cm["falsos"],
                            **{f"{p}_{s}": round(cm[p][i], 3) for p in ("todos", "medindo", "escuro")
                               for i, s in enumerate(("media", "mediana", "quadros"))}))
    print("\nErro contra a anotação, média / mediana (quadros), nos quadros com a bola visível:")
    print("| Vídeo | Trajetória | Todos os quadros com ponto | Filtro medindo | Filtro no escuro (só predição) |")
    print("|---|---|---|---|---|")
    cel = lambda e: f"{fmt(e[0], 2)} / {fmt(e[1], 2)} px ({e[2]})" if e[2] else "—"  # noqa: E731
    for v, r in res.items():
        for t, cm in r["cmp"].items():
            print(f"| {v} | {rotulo(t)} | {cel(cm['todos'])} | " + ("—" if t == "bruta" else cel(cm["medindo"]))
                  + f" | {'—' if t == 'bruta' else cel(cm['escuro'])} |")
    with open(os.path.join(out, "cobertura_erro.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(tab[0]))
        w.writeheader()
        w.writerows(tab)
    with open(os.path.join(out, "variancia.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["trajetoria", "reta", "parabola", "tremor"])
        for t, d in var.items():
            w.writerow(["anotacao" if t == "anotacao" else rotulo(t), *(round(d[s], 4) for s in ("reta", "parabola",
                                                                                                  "tremor"))])

    # 3. atraso introduzido pelo filtro nos voos do V02 (a bruta não tem memória: atraso zero)
    flights = voos(res["V02"]["ann"], res["V02"]["dets"])
    print(f"\nAtraso nos voos do V02 ({len(flights)} voos; quadros medidos com a trilha medindo no anterior):")
    print("| Trajetória | Quadros | Atraso: quadros / δv / posição |")
    print("|---|---|---|")
    print("| bruta (detector) | — | 0 (o detector não tem memória) |")
    for c in CONFIGS_I:
        L = atraso(res["V02"]["logs"][c], flights)
        print(f"| {rotulo(c)} | {L['quadros']} | {fmt(L['tau'])} / {L['dv']:+.0f} px/s / {L['pos']:+.1f} px |")

    # 4. V04 take2 inteiro: mais de um candidato, e o maior componente é o que a trilha mede?
    d4 = res["V04"]["dets"]
    nc = Counter(min(len(c), 3) for c in d4)
    print(f"\nV04 take2 inteiro ({len(d4)} quadros): candidatos 0 / 1 / 2 / 3 ou mais: "
          + " / ".join(f"{nc[i]} ({fmt(100 * nc[i] / len(d4), 1)}%)" for i in range(4)))
    for c in CONFIGS_I:
        L = res["V04"]["logs"][c]
        med = [k for k, s in enumerate(L["status"]) if s == "medido"]
        dif = [k for k in med if np.hypot(maior(d4[k])[0] - L["meas_x"][k], maior(d4[k])[1] - L["meas_y"][k]) > 0.05]
        print(f"    {rotulo(c)}: mediu em {len(med)} quadros; o maior componente não era o candidato medido em "
              f"{len(dif)} ({fmt(100 * len(dif) / len(med), 1)}%)")

    # 5. figuras
    fig_trajetoria_xy(res, os.path.join(out, "xy.png"))
    fig_trajetoria_residuo(res, flights, os.path.join(out, "residuo.png"))
    os.makedirs(FIG_RELATORIO, exist_ok=True)
    for name in FIGS_TRAJETORIA:
        shutil.copy(os.path.join(out, name), os.path.join(FIG_RELATORIO, f"trajetoria_{name}"))
    print(f"\nTabelas e figuras em {out} (as do relatório também em {FIG_RELATORIO})")


# ============================================================== erro da predição a k quadros
def rodar_rastreador(dets, cfg, dt, sigma_meas=2.0):
    """Roda o rastreador do track.py (tracker.BallTracker com o nosso KalmanFilter) sobre os candidatos em
    cache, quadro a quadro e com o mesmo dt do track.py, e guarda o que o log.csv não tem: uma cópia do filtro
    da trilha depois da correção, com o estado x inteiro (a aceleração do CA) e a covariância Σ, nos quadros em
    que ela mediu. Devolve (status, medição, estimativa, {quadro: filtro})."""
    tr = BallTracker(lambda: KalmanFilter(cfg[0], cfg[1], sigma_meas), max_dark=cfg[2])
    status, meas, est, post = [], [], [], {}
    for k, cands in enumerate(dets):
        out = tr.step([Detection(c[0], c[1], c[2], 0, 0) for c in cands], dt)
        status.append(out["status"])
        meas.append(out["meas"])
        est.append(out["est"])
        if out["status"] == "medido":
            post[k] = copy.deepcopy(tr.ball.kf)
    return status, meas, est, post


def conferir_rodada(status, est, log, rotulo):
    """A rodada daqui tem de reproduzir o log.csv do track.py: os mesmos status em todos os quadros e a mesma
    estimativa (o log arredonda a 0,01 px). Devolve a maior diferença de posição."""
    E = np.array([(np.nan, np.nan) if p is None else p for p in est], dtype=float)
    L = np.column_stack([log["est_x"], log["est_y"]])
    if status != log["status"] or E.shape != L.shape or not np.array_equal(np.isnan(E), np.isnan(L)):
        raise SystemExit(f"{rotulo}: o rastreador rodado aqui não reproduz o log.csv do track.py")
    d = float(np.nanmax(np.abs(E - L)))
    if d > 0.006:
        raise SystemExit(f"{rotulo}: a estimativa difere do log.csv em até {d:.3f} px")
    return d


def predicoes(post, status, meas, ann, dt, k_max=K_MAX):
    """Partida: cada quadro t em que a trilha já estabelecida mediu a bola (medido em t − 1 e em t, com a
    medição a até R_BOLA da anotação). Dali o filtro só prediz, como no escuro, e cada predição é comparada
    com a anotação do quadro t + k (bola visível). Uma linha por par: t, k, erro = |predição − anotação|
    (px), d² = distância de Mahalanobis² da anotação à predição, com Σr = M·Σ⁻·Mᵀ + Σm (o teste do gating:
    d² ≤ 9,21 é dentro da região de busca), e o raio da região de busca (o maior semi-eixo)."""
    rows = []
    for t, kf0 in sorted(post.items()):
        r = anot_at(ann, t)
        if t == 0 or status[t - 1] != "medido" or r is None or np.hypot(*np.subtract(meas[t], r)) > R_BOLA:
            continue
        kf = copy.deepcopy(kf0)
        for k in range(1, k_max + 1):
            kf.predict(dt)
            a = ann.get(t + k)
            if a is not None and a[0]:
                p = kf.position()
                rows.append((t, k, np.hypot(p[0] - a[1], p[1] - a[2]), kf.mahalanobis2(a[1:3]),
                             max(kf.gate_ellipse(CHI2_99)[1])))
    return np.array(rows)


def voo_da_partida(t, raw, flights):
    """Para cada partida t (V02): os quiques a, que abre o voo livre em que t está, b, que o fecha, e c, o
    seguinte; NaN fora dos voos. Os voos são os do (ii) (a parábola cabe nos pontos). Os quiques vêm da anotação
    inteira, com os quadros deixados fora das métricas: um quique no caminho não pode passar despercebido. O
    quadro do quique tem ±1 quadro de incerteza, então t fica a pelo menos 2 quadros dele."""
    qs = sorted(q for q, a in raw.items() if a[3] == "quique")
    A = np.full((len(t), 3), np.nan)
    for _, a, _, _ in flights:
        b = next(q for q in qs if q > a)
        A[(t >= a + 2) & (t <= b - 2)] = (a, b, next((q for q in qs if q > b), np.inf))
    return A


def cenarios_k(v, P, raw, flights):
    """Máscaras dos pares (t, k) de um vídeo em cada cenário de CENARIOS_K. No V02, o alvo t + k fica no mesmo
    voo da partida (voo livre) ou depois do quique que fecha o voo e antes do seguinte (um quique no caminho),
    sempre a pelo menos 2 quadros de um quique."""
    t, k = P[:, 0], P[:, 1]
    if v == "V03":                                    # rolando, antes de a bola parar na rede (q268)
        return {"rolando": (t >= V03_ROLANDO[0]) & (t + k <= V03_ROLANDO[1])}
    if v == "V04":
        return {"jogo": np.ones(len(P), bool)}
    _, b, c = voo_da_partida(t, raw, flights).T      # NaN (fora dos voos) dá falso nas comparações
    return {"voo": t + k <= b - 2, "quique": (t + k >= b + 2) & (t + k <= c - 2)}


def resumo_k(P, k_max=K_MAX):
    """Por k: pares, mediana e p90 do erro, mediana do raio da região de busca e % das anotações dentro dela."""
    out = []
    for k in range(1, k_max + 1):
        Q = P[P[:, 1] == k] if len(P) else P
        n = len(Q)
        out.append(dict(k=k, pares=n, mediana=float(np.median(Q[:, 2])) if n else np.nan,
                        p90=float(np.percentile(Q[:, 2], 90)) if n else np.nan,
                        raio=float(np.median(Q[:, 4])) if n else np.nan,
                        dentro=float(100 * np.mean(Q[:, 3] <= CHI2_99)) if n else np.nan))
    return out


def tabela_k(titulo, linhas, cel):
    """Tabela markdown com uma linha por (rótulo, configuração, resumo_k) e uma coluna por k de KS_TABELA.
    Um k com menos de MIN_PARES pares fica com "—"."""
    print(f"\n{titulo}")
    print("| Cenário | Modelo | " + " | ".join(f"k = {k}" for k in KS_TABELA) + " |")
    print("|---|---|" + "---|" * len(KS_TABELA))
    for rot, c, S in linhas:
        S = {s["k"]: s for s in S}
        print(f"| {rot} | {nome_i(c)} | "
              + " | ".join(cel(S[k]) if S[k]["pares"] >= MIN_PARES else "—" for k in KS_TABELA) + " |")


def teoria_voo(flights, lag):
    """Erro da predição do CV num voo livre, pela decomposição do (iii): |e0 + δv·t − ½·g·t²|, com o atraso
    medido nos voos (e0 e δv, medianas de atraso()) e a gravidade mediana dos voos. Devolve (g, erro por k)."""
    g = float(np.median([np.hypot(2 * cx[0], 2 * cy[0]) for _, _, cx, cy in flights]))
    t = np.arange(1, K_MAX + 1) / FPS
    return g, np.abs(lag["pos"] + lag["dv"] * t - 0.5 * g * t ** 2)


def fig_predicao(stats, teoria, path):
    """Por k: o erro da predição (mediana) e o raio da região de busca (mediana), CV × CA, nos quatro cenários."""
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.4))
    for ax, (_, cen, titulo) in zip(axes.flat, CENARIOS_K):
        for c in CONFIGS_I:
            S = [s for s in stats[(cen, c)] if s["pares"] >= MIN_PARES]
            ks = [s["k"] for s in S]
            ax.plot(ks, [s["mediana"] for s in S], "-", lw=1.8, color=COR_MODELO[c[0]], zorder=3)
            ax.plot(ks, [s["raio"] for s in S], ":", lw=1.6, color=COR_MODELO[c[0]], zorder=2)
        if cen == "voo":                              # por cima da linha do CV, que ela quase cobre
            ax.plot(ks, teoria[np.array(ks) - 1], ls=(0, (4, 3)), lw=1.1, color=INK, zorder=4)
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(matplotlib.ticker.LogLocator(subs=(1.0, 2.0, 5.0)))
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda y, _: f"{y:g}"))
        ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_xlim(0, K_MAX + 1)
        ax.set_title(titulo, fontsize=9.5, loc="left")
        ax.set_ylabel("px (largura 960)")
        style(ax)
    for ax in axes[1]:
        ax.set_xlabel("k: quadros à frente, só com a predição (60 fps)")
    h = [plt.Line2D([], [], color=COR_MODELO[c[0]], lw=1.8) for c in CONFIGS_I]
    h += [plt.Line2D([], [], color=COR_MODELO[c[0]], lw=1.6, ls=":") for c in CONFIGS_I]
    h += [plt.Line2D([], [], color=INK, lw=1.1, ls=(0, (4, 3)))]
    fig.legend(h, [f"erro, {nome_i(c)} (mediana)" for c in CONFIGS_I]
               + [f"raio da região de busca, {nome_i(c)}" for c in CONFIGS_I]
               + ["teoria do CV no voo: |e0 + δv·t − ½·g·t²|"],
               loc="lower center", ncol=3, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def exp_predicao(refazer):
    out = os.path.join(OUT, "predicao")
    os.makedirs(out, exist_ok=True)
    os.makedirs(os.path.join(OUT, "anotacao"), exist_ok=True)     # cache dos candidatos, o mesmo do anotacao
    runs = os.path.join(OUT, "trajetoria", "runs")                 # as rodadas do (i): as mesmas configurações
    pool = ThreadPoolExecutor(max_workers=6)
    f_log = {(v, c): pool.submit(run_track, video, os.path.join(runs, f"{v}_{c[0]}{c[1]}_md{c[2]}"),
                                 ["--model", c[0], "--sigma-proc", c[1], "--max-dark", c[2]], refazer)
             for v, (video, _) in ANOT.items() for c in CONFIGS_I}
    f_det = {v: pool.submit(detections, video, os.path.join(OUT, "anotacao", f"det_{v}.pkl"), refazer)
             for v, (video, _) in ANOT.items()}
    pares, desde, flights, lag = {}, {}, [], None
    print("O rastreador rodado aqui reproduz o log.csv do track.py? (status de todos os quadros e estimativa)")
    for v, (video, path) in ANOT.items():
        raw = load_anot(path, video_width(video))
        bad = ANOT_ERRADA.get(v, set()) | ANOT_AMBIGUA.get(v, set())
        ann = {k: a for k, a in raw.items() if k not in bad}
        dets, dt = f_det[v].result(), 1.0 / video_fps(video)
        if v == "V02":
            flights = voos(ann, dets)
        P = {}
        for c in CONFIGS_I:
            status, meas, est, post = rodar_rastreador(dets, c, dt)
            log = load_log(f_log[(v, c)].result())
            d = conferir_rodada(status, est, log, f"{v} {nome_i(c)}")
            print(f"    {v} {nome_i(c)}: {len(status)} quadros com o mesmo status; estimativa igual até {d:.3f} px")
            if v == "V02" and c[0] == "cv":
                lag = atraso(log, flights)
            P[c] = predicoes(post, status, meas, ann, dt)
        # CV × CA a partir dos mesmos quadros: cada modelo só tem partida onde a trilha dele mediu a bola
        comum = sorted(set.intersection(*(set(P[c][:, 0].astype(int)) for c in CONFIGS_I)))
        for c in CONFIGS_I:
            Q = P[c][np.isin(P[c][:, 0].astype(int), comum)]
            for cen, m in cenarios_k(v, Q, raw, flights).items():
                pares[(cen, c)] = Q[m]
                if cen == "voo":
                    desde[c] = Q[m][:, 0] - voo_da_partida(Q[m][:, 0], raw, flights)[:, 0]
    pool.shutdown()
    stats = {(cen, c): resumo_k(pares[(cen, c)]) for _, cen, _ in CENARIOS_K for c in CONFIGS_I}
    rot = {cen: f"{titulo} ({len(set(pares[(cen, CONFIGS_I[0])][:, 0]))} partidas)" for _, cen, titulo in CENARIOS_K}

    linhas = [(rot[cen] if i == 0 else "", c, stats[(cen, c)]) for _, cen, _ in CENARIOS_K
              for i, c in enumerate(CONFIGS_I)]
    tabela_k("Erro da predição a k quadros, mediana (p90) em px. Partidas: quadros em que as trilhas dos dois "
             "modelos, já estabelecidas, mediram a bola.", linhas,
             lambda s: f"{fmt(s['mediana'])} ({fmt(s['p90'])})")
    tabela_k("Região de busca depois de k quadros no escuro: raio mediano e % das anotações dentro dela (χ² 99%); "
             "entre colchetes, os pares.", linhas,
             lambda s: f"{fmt(s['raio'], 0)} px · {fmt(s['dentro'], 0)}% [{s['pares']}]")
    corte = {c: desde[c] < VOO_CONVERGIDO for c in CONFIGS_I}
    tabela_k(f"V02, voo livre: erro mediano (pares) pela distância da partida ao quique que abriu o voo. Até "
             f"{VOO_CONVERGIDO - 1} quadros depois do quique, o CA ainda está reaprendendo a aceleração.",
             [(f"partida {p}" if i == 0 else "", c, resumo_k(pares[("voo", c)][sel[c]]))
              for p, sel in ((f"2 a {VOO_CONVERGIDO - 1} quadros depois", corte),
                             (f"{VOO_CONVERGIDO} ou mais quadros depois", {c: ~corte[c] for c in CONFIGS_I}))
              for i, c in enumerate(CONFIGS_I)],
             lambda s: f"{fmt(s['mediana'])} ({s['pares']})")
    g, teo = teoria_voo(flights, lag)
    print(f"\nTeoria do CV no voo livre, |e0 + δv·t − ½·g·t²|, com o atraso do CV 800 nos voos (e0 = {lag['pos']:+.1f} px, "
          f"δv = {lag['dv']:+.0f} px/s) e g = {g:.0f} px/s² (mediana dos {len(flights)} voos): "
          + ", ".join(f"k = {k}: {fmt(teo[k - 1])} px" for k in KS_TABELA))

    with open(os.path.join(out, "erro_k.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["cenario", "modelo", "k", "pares", "mediana", "p90", "raio", "dentro_pct"])
        for _, cen, _ in CENARIOS_K:
            for c in CONFIGS_I:
                for s in stats[(cen, c)]:
                    w.writerow([cen, nome_i(c), s["k"], s["pares"],
                                *(round(s[x], 3) for x in ("mediana", "p90", "raio", "dentro"))])
    fig_predicao(stats, teo, os.path.join(out, "erro_k.png"))
    os.makedirs(FIG_RELATORIO, exist_ok=True)
    for name in FIGS_PREDICAO:
        shutil.copy(os.path.join(out, name), os.path.join(FIG_RELATORIO, f"predicao_{name}"))
    print(f"\nTabela e figura em {out} (a do relatório também em {FIG_RELATORIO})")


# ============================================================== passos do detector e faixa HSV
def detectores_hsv():
    """O detector padrão e uma variação da faixa para cada linha de VARIACOES_HSV."""
    dets = {"padrão": ColorBallDetector()}
    for nome, lim, canal, valor in VARIACOES_HSV:
        d = ColorBallDetector()
        getattr(d, lim)[canal] = valor
        dets[nome] = d
    return dets


def varredura_deteccao(video, vis, cache, refazer):
    """Uma passada pelo vídeo, como no track.py: os candidatos de cada variação da faixa (e do padrão sem a
    morfologia) em todos os quadros, os pixels HSV do miolo da bola nos quadros anotados (vis: quadro -> x, y)
    e os quadros da Figura 2. Guardada em cache."""
    if os.path.exists(cache) and not refazer:
        with open(cache, "rb") as f:
            return pickle.load(f)
    dets = detectores_hsv()
    padrao = dets["padrão"]
    cap = cv2.VideoCapture(video)
    w0, h0 = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    size = (WIDTH, int(round(h0 * WIDTH / w0)))
    first = []
    for _ in range(30):
        ok, fr = cap.read()
        if not ok:
            break
        first.append(cv2.resize(fr, size, interpolation=cv2.INTER_AREA))
    for d in dets.values():
        d.learn_static(first)
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

    def candidatos(small):
        c = {nome: [(o.x, o.y) for o in d.detect(small)[0]] for nome, d in dets.items()}
        c[SEM_MORFOLOGIA] = [(o.x, o.y) for o in padrao.components(padrao.color_mask(small))]
        return c

    res, miolo, k, fim = {"cands": [], "quadros": {}, "static": padrao.static}, [], 0, False
    with ThreadPoolExecutor(max_workers=8) as pool:
        while not fim:                         # em blocos: o vídeo inteiro não cabe na memória
            bloco = []
            while len(bloco) < 64:
                ok, fr = cap.read()
                if not ok:
                    fim = True
                    break
                bloco.append(cv2.resize(fr, size, interpolation=cv2.INTER_AREA))
            for small, c in zip(bloco, pool.map(candidatos, bloco)):
                res["cands"].append(c)
                if k in QUADROS_DETECTOR:
                    res["quadros"][k] = small
                if k in vis:
                    x, y = vis[k]
                    x0, y0 = max(int(x - RAIO_MIOLO), 0), max(int(y - RAIO_MIOLO), 0)
                    win = cv2.cvtColor(small[y0:int(y + RAIO_MIOLO) + 2, x0:int(x + RAIO_MIOLO) + 2],
                                       cv2.COLOR_BGR2HSV)
                    py, px = np.mgrid[y0:y0 + win.shape[0], x0:x0 + win.shape[1]]
                    miolo.append(win[np.hypot(px - x, py - y) <= RAIO_MIOLO])
                k += 1
    cap.release()
    res["miolo"] = np.concatenate(miolo)
    with open(cache, "wb") as f:
        pickle.dump(res, f)
    return res


def resumo_hsv(px, det):
    """Mediana e p5–p95 de H, S e V, a % dos pixels dentro da faixa do detector e, para os de fora, o limite que
    os tira, nesta ordem: H mínimo, H máximo, S mínimo e V mínimo (o primeiro que falha)."""
    px = np.asarray(px).reshape(-1, 3).astype(int)
    out = {"n": len(px), "dentro": 100 * np.all((px >= det.lo) & (px <= det.hi), axis=1).mean()}
    for i, c in enumerate("HSV"):
        out[c] = (np.median(px[:, i]), np.percentile(px[:, i], 5), np.percentile(px[:, i], 95))
    resto, fora = np.ones(len(px), bool), {}
    for nome, falha in (("H<", px[:, 0] < det.lo[0]), ("H>", px[:, 0] > det.hi[0]),
                        ("S<", px[:, 1] < det.lo[1]), ("V<", px[:, 2] < det.lo[2])):
        fora[nome] = 100 * (resto & falha).mean()
        resto &= ~falha
    out["fora"] = fora
    return out


def alvos_figura(det, img, bola):
    """Componentes da máscara limpa que viram candidatos: (rótulo, máscara do componente, candidato), com a
    bola (o candidato mais perto da anotação) primeiro e o distrator (o mais longe) depois."""
    limpa = det.clean(det.color_mask(img))
    n, lab, _, cents = cv2.connectedComponentsWithStats(limpa, connectivity=8)
    cands = sorted(det.components(limpa), key=lambda d: np.hypot(d.x - bola[0], d.y - bola[1]))
    if len(cands) < 2 or np.hypot(cands[0].x - bola[0], cands[0].y - bola[1]) > NA_BOLA:
        raise SystemExit("O quadro da Figura 2 deveria ter a bola e um distrator como candidatos")
    comp = lambda d: lab == 1 + int(np.argmin(np.hypot(cents[1:, 0] - d.x, cents[1:, 1] - d.y)))
    return [(comp(d), d) for d in (cands[0], cands[-1])]


def fig_passos(quadros, bolas, det, path, tinta=INK, tinta2=INK2, fundo="white"):
    """Figura 2, no tamanho de impressão (176 mm): em cada quadro, a imagem inteira e, para a bola e o
    distrator, o recorte em cor, a máscara HSV (passos 1 e 2 do detector) e a máscara depois do fechamento e da
    abertura (passo 3), em que azul é o que a morfologia apagou e laranja o que ela acrescentou. As cores do
    texto e do fundo mudam para a versão da apresentação, de fundo escuro (src/apresentacao.py)."""
    mm = 1 / 25.4
    W, H, tw, gt, g = 176.0, 31.5, 44.0, 3.2, 0.7                 # mm: figura, miniatura, vão, espaço
    th = tw * 9 / 16
    c = (th - g) / 2                                              # lado de cada recorte
    meia = tw + gt + 3 * c + 2 * g
    apagado, acrescentado = (np.array(matplotlib.colors.to_rgb(s)) * 255 for s in SERIE[:2])
    fig = plt.figure(figsize=(W * mm, H * mm))

    def eixo(x, y, w, h):
        a = fig.add_axes([x / W, y / H, w / W, h / H])
        a.set_axis_off()
        return a

    for i, (k, nome) in enumerate(QUADROS_DETECTOR.items()):
        x0 = 0 if i == 0 else W - 1.2 - meia                      # 1,2 mm de margem para o título da coluna
        img = quadros[k]
        bruta = det.color_mask(img)
        limpa = det.clean(bruta)
        a = eixo(x0, 0, tw, th)
        a.imshow(img[:, :, ::-1])
        a.set_title(f"quadro {k}", fontsize=7, color=tinta, pad=2, loc="left")
        for j, (rot, (_, d)) in enumerate(zip(("bola", nome), alvos_figura(det, img, bolas[k]))):
            cx = min(max(int(round(d.x)) - LADO_RECORTE // 2, 0), img.shape[1] - LADO_RECORTE)
            cy = min(max(int(round(d.y)) - LADO_RECORTE // 2, 0), img.shape[0] - LADO_RECORTE)
            a.add_patch(plt.Rectangle((cx - 0.5, cy - 0.5), LADO_RECORTE, LADO_RECORTE, fill=False, ec="white",
                                      lw=0.7, path_effects=[pe.withStroke(linewidth=1.6, foreground=INK)]))
            sl = np.s_[cy:cy + LADO_RECORTE, cx:cx + LADO_RECORTE]
            depois = np.zeros((LADO_RECORTE, LADO_RECORTE, 3), np.uint8)
            depois[limpa[sl] > 0] = 255
            depois[(bruta[sl] > 0) & (limpa[sl] == 0)] = apagado
            depois[(limpa[sl] > 0) & (bruta[sl] == 0)] = acrescentado
            y = (1 - j) * (c + g)
            for col, p in enumerate((img[sl][:, :, ::-1], np.repeat(bruta[sl][:, :, None], 3, 2), depois)):
                b = eixo(x0 + tw + gt + col * (c + g), y, c, c)
                b.imshow(p, interpolation="nearest")
                if j == 0:
                    b.set_title(("cor", "máscara\nHSV", "fechamento\ne abertura")[col], fontsize=6, color=tinta2,
                                pad=1.5, linespacing=0.95)
            fig.text((x0 + tw + gt - 0.6) / W, (y + c / 2) / H, rot, rotation=90, ha="right", va="center",
                     fontsize=6, color=tinta2)
    fig.savefig(path, dpi=300, facecolor=fundo)
    plt.close(fig)


def mascaras_estaticas():
    """O laranja fixo que o track.py aprende em cada clipe (mediana dos 30 primeiros quadros): quantos pixels,
    onde, de que cor e, nos clipes anotados, quantas bolas anotadas depois do quadro 30 encostam nele."""
    anotados = {os.path.normpath(v): p for v, p in ANOT.values()}
    print("\nLaranja fixo aprendido no início de cada clipe (a região apagada da máscara):")
    for video in sorted(glob.glob(os.path.join("files", "*.MOV"))):
        cap = cv2.VideoCapture(video)
        w0, h0 = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        size = (WIDTH, int(round(h0 * WIDTH / w0)))
        first = [cv2.resize(cap.read()[1], size, interpolation=cv2.INTER_AREA) for _ in range(30)]
        cap.release()
        det = ColorBallDetector()
        det.learn_static(first)
        ys, xs = np.nonzero(det.static)
        txt = f"    {os.path.basename(video)}: {len(xs)} px"
        if len(xs):
            med = np.median(np.stack(first), axis=0).astype(np.uint8)
            cor = np.median(cv2.cvtColor(med, cv2.COLOR_BGR2HSV)[det.segment(med) > 0], axis=0)
            txt += (f" em x {xs.min()}–{xs.max()}, y {ys.min()}–{ys.max()}; HSV mediano "
                    f"{', '.join(str(int(v)) for v in cor)}")
        path = anotados.get(os.path.normpath(video))
        if path:
            toca = [k for k, (v, x, y, _) in load_anot(path, w0).items() if v and k >= 30
                    and det.static[max(int(y) - 5, 0):int(y) + 6, max(int(x) - 5, 0):int(x) + 6].any()]
            txt += f"; bolas anotadas que encostam nele depois do q30: {len(toca)} {toca[:10]}"
        print(txt)


def exp_deteccao(refazer):
    out = os.path.join(OUT, "deteccao")
    os.makedirs(out, exist_ok=True)
    video, path = ANOT["V04"]
    bad = ANOT_ERRADA.get("V04", set()) | ANOT_AMBIGUA.get("V04", set())
    ann = {k: a for k, a in load_anot(path, video_width(video)).items() if k not in bad}
    vis = {k: (x, y) for k, (v, x, y, _) in ann.items() if v}
    res = varredura_deteccao(video, vis, os.path.join(out, "varredura.pkl"), refazer)
    det = ColorBallDetector()                     # o detector padrão, com o laranja fixo aprendido na varredura
    det.static = res["static"]

    cands = res["cands"]
    print(f"\nFaixa HSV: um limite por vez, V04 take2 ({len(vis)} quadros anotados com a bola visível; "
          f"{len(cands)} quadros no total)\n")
    print("| Faixa | bola detectada (anotados) | candidato em outro objeto (anotados) | quadros com 2+ candidatos |")
    print("|---|---|---|---|")
    for nome in cands[0]:
        perto = [[np.hypot(cx - x, cy - y) for cx, cy in cands[k][nome]] for k, (x, y) in vis.items()]
        print(f"| {nome} | {fmt(100 * np.mean([any(d <= NA_BOLA for d in p) for p in perto]))}% "
              f"| {fmt(100 * np.mean([any(d > LONGE for d in p) for p in perto]))}% "
              f"| {fmt(100 * np.mean([len(c[nome]) >= 2 for c in cands]), 2)}% |")

    grupos = {f"bola (miolo, {len(vis)} quadros anotados)": [res["miolo"]]}
    for obj, k, (x0, y0, x1, y1) in CAIXAS_COR:
        grupos.setdefault(obj, []).append(cv2.cvtColor(res["quadros"][k], cv2.COLOR_BGR2HSV)[y0:y1, x0:x1])
    distr = "madeira clara (os distratores da Figura 2)"
    for k in QUADROS_DETECTOR:
        hsv = cv2.cvtColor(res["quadros"][k], cv2.COLOR_BGR2HSV)
        comp, _ = alvos_figura(det, res["quadros"][k], vis[k])[1]
        grupos.setdefault(distr, []).append(hsv[comp])
    print(f"\nCor de cada objeto (HSV do OpenCV), mediana (p5–p95), e % dos pixels dentro da faixa "
          f"H {det.lo[0]}–{det.hi[0]}, S ≥ {det.lo[1]}, V ≥ {det.lo[2]}\n")
    print("| Objeto | pixels | H | S | V | na faixa | fora pelo H mínimo / H máximo / S / V |")
    print("|---|---|---|---|---|---|---|")
    for obj, partes in grupos.items():
        r = resumo_hsv(np.concatenate([p.reshape(-1, 3) for p in partes]), det)
        print(f"| {obj} | {r['n']} | " + " | ".join(f"{r[c][0]:.0f} ({r[c][1]:.0f}–{r[c][2]:.0f})" for c in "HSV")
              + f" | {fmt(r['dentro'], 0)}% | " + " / ".join(f"{fmt(v, 0)}%" for v in r["fora"].values()) + " |")

    print("\nComponentes da Figura 2 (área antes e depois do fechamento e da abertura):")
    for k in QUADROS_DETECTOR:
        img = res["quadros"][k]
        bruta = det.color_mask(img)
        n_bruta, lab = cv2.connectedComponents(bruta, connectivity=8)
        partes = []
        for comp, d in alvos_figura(det, img, vis[k]):
            antes = int(np.isin(lab, np.setdiff1d(lab[comp], [0])).sum())   # componentes da máscara HSV que viraram este
            partes.append(f"({d.x:.0f}, {d.y:.0f}): {antes} → {int(d.area)} px²")
        print(f"    q{k}: {n_bruta - 1} componentes na máscara HSV inteira; " + "; ".join(partes))
    mascaras_estaticas()

    fig_passos(res["quadros"], vis, det, os.path.join(out, "passos.png"))
    os.makedirs(FIG_RELATORIO, exist_ok=True)
    for name in FIGS_DETECCAO:
        shutil.copy(os.path.join(out, name), os.path.join(FIG_RELATORIO, f"deteccao_{name}"))
    print(f"\nFigura em {out} (a do relatório também em {FIG_RELATORIO})")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="exp", required=True)
    for name, desc in (("oclusao", "(iii) oclusão proposital com o anteparo virtual"),
                       ("anotacao", "conferência da referência manual e rastreador x anotação"),
                       ("sigma_d", "(ii) ruído de processo (elefante x peixinho-dourado) e CV x CA"),
                       ("trajetoria", "(i) trajetória bruta do detector x filtrada"),
                       ("predicao", "erro da predição a k quadros (relatório da Opção 01)"),
                       ("deteccao", "passos do detector e faixa HSV (Figura 2 do relatório)")):
        p = sub.add_parser(name, help=desc)
        p.add_argument("--refazer", action="store_true", help="roda o track.py de novo mesmo se já houver log")
    args = ap.parse_args()
    {"oclusao": exp_oclusao, "anotacao": exp_anotacao, "sigma_d": exp_sigma_d,
     "trajetoria": exp_trajetoria, "predicao": exp_predicao, "deteccao": exp_deteccao}[args.exp](args.refazer)


if __name__ == "__main__":
    main()
