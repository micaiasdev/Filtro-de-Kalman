"""Experimentos da Pessoa A (Fase 2). Resultados em output/experimentos/.

Uso:
    python src/experimentos.py oclusao [--refazer]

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
"""
import argparse
import csv
import glob
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from detector import ColorBallDetector  # noqa: E402
from kalman import KalmanFilter  # noqa: E402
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
# ~130 px/s entre os quadros 180 e 267, e para de repente no quadro ~268.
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


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="exp", required=True)
    p = sub.add_parser("oclusao", help="(iii) oclusão proposital com o anteparo virtual")
    p.add_argument("--refazer", action="store_true", help="roda o track.py de novo mesmo se já houver log")
    args = ap.parse_args()
    if args.exp == "oclusao":
        exp_oclusao(args.refazer)


if __name__ == "__main__":
    main()
