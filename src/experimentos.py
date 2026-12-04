"""Experimentos da Pessoa A (Fase 2). Resultados em output/experimentos/.

Uso:
    python src/experimentos.py oclusao [--refazer]
    python src/experimentos.py anotacao [--refazer]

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
permanente, com a velocidade atrasada (calculado em cv_lag).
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

from detector import ColorBallDetector  # noqa: E402
from kalman import KalmanFilter  # noqa: E402
from medir_ruido import detect_all  # noqa: E402
from track import ANTEPARO_COLOR, scale_rect  # noqa: E402

SRC = os.path.dirname(os.path.abspath(__file__))
WIDTH, FPS, BALL_MM = 960, 60.0, 40.0
OUT = os.path.join("output", "experimentos")
FIG_RELATORIO = os.path.join("relatorio", "figuras")       # figuras que vão para o relatório (versionadas)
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
# cores das figuras novas: paleta categórica validada (ordem fixa) e tinta/grade recessivas
SERIE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"


# ============================================================== utilidades
def run_track(video, out_dir, extra=(), refazer=False):
    """Roda o track.py (sem vídeo) e devolve o caminho do log.csv. Reaproveita a
    rodada anterior, a não ser que refazer=True."""
    logs = glob.glob(os.path.join(out_dir, "*", "log.csv"))
    if logs and not refazer:
        return logs[0]
    cmd = [sys.executable, os.path.join(SRC, "track.py"), video, "--no-video", "--out", out_dir,
           *map(str, extra)]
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


def cv_lag(acc, sigma_proc=800.0, sigma_meas=2.0, n=600):
    """Atraso do filtro CV em regime permanente seguindo, sem ruído, uma bola com
    aceleração constante acc (px/s²). Devolve (erro de posição, erro de velocidade)
    depois da correção: o quanto a estimativa fica "para trás" da bola real."""
    kf, dt = KalmanFilter("cv", sigma_proc, sigma_meas), 1.0 / FPS
    kf.init((0.0, 0.0))
    for k in range(1, n + 1):
        kf.predict(dt)
        kf.correct((0.0, 0.5 * acc * (k * dt) ** 2))
    t = n * dt
    return kf.position()[1] - 0.5 * acc * t * t, kf.velocity()[1] - acc * t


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
    lag_p, lag_v = cv_lag(g)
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
    """Erro da medição e da estimativa contra a anotação nos quadros em que TODOS os σm mediram a
    bola com a trilha já estabelecida (fora do quadro de confirmação)."""
    ks = set.intersection(*({k for k, c in cats[sm].items() if c == "na_bola"} for sm in SIGMAS_M))
    ks = sorted(k for k in ks if all(logs[sm]["status"][k] == logs[sm]["status"][k - 1] == "medido"
                                     for sm in SIGMAS_M))
    ax, ay = np.array([ann[k][1] for k in ks]), np.array([ann[k][2] for k in ks])
    res = {}
    for sm in SIGMAS_M:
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
    """Mosaico de recortes para conferir anotações. Verde: clique da anotação; azul: medição da
    trilha; laranja: estimativa (σm = 2); cinza: candidatos do detector."""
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
        vis, xa, ya, _ = raw[k]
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
        tag = f"q{k} anot:{'vis' if vis else 'invis'} {log['status'][k]} {notes.get(k, '')}"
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


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="exp", required=True)
    for name, desc in (("oclusao", "(iii) oclusão proposital com o anteparo virtual"),
                       ("anotacao", "conferência da referência manual e rastreador x anotação")):
        p = sub.add_parser(name, help=desc)
        p.add_argument("--refazer", action="store_true", help="roda o track.py de novo mesmo se já houver log")
    args = ap.parse_args()
    if args.exp == "oclusao":
        exp_oclusao(args.refazer)
    elif args.exp == "anotacao":
        exp_anotacao(args.refazer)


if __name__ == "__main__":
    main()
