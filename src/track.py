"""Rastreamento da bola: captura -> detecção -> predição -> gating -> correção -> visualização.

Uso:
    python src/track.py files/V04_pontos_take1_60fps.MOV [--model cv|ca]
                        [--sigma-proc 800] [--sigma-meas 2] [--max-dark 15]
                        [--width 960] [--anteparo x0,y0,x1,y1] [--show]
    python src/track.py 0 --show          # webcam (comece com a cena vazia)

Os primeiros 30 quadros (cena vazia) ensinam ao detector o laranja que fica
parado na cena; depois o vídeo é processado do início.

Saídas em output/<nome>_<modelo>_<sigma>/:
    video.mp4   vídeo com as sobreposições
    log.csv     uma linha por quadro (usado pelos experimentos)

Código de cores (da aula): medição = AZUL, predição = VERMELHO,
estimativa corrigida = LARANJA. Candidatos descartados pelo gating = cinza.
"""
import argparse
import csv
import os
import time

import cv2
import numpy as np

from detector import ColorBallDetector
from kalman import KalmanFilter

BLUE, RED, ORANGE, GRAY = (255, 0, 0), (0, 0, 255), (0, 165, 255), (160, 160, 160)
BLACK, ANTEPARO_COLOR = (0, 0, 0), (120, 120, 120)
CHI2_99 = 9.21          # gating: quantil 99% da qui-quadrado com 2 graus de liberdade


class Track:
    """Uma hipótese de bola: um filtro de Kalman + contadores do ciclo de vida."""

    def __init__(self, kf):
        self.kf = kf
        self.hits = 1           # medições associadas
        self.dark = 0           # quadros seguidos só com predição ("no escuro")
        self.confirmed = False


class BallTracker:
    """Mantém uma trilha confirmada (a bola) e, enquanto ela não existe,
    várias trilhas tentativas criadas a partir dos candidatos do detector.

    - Tentativa vira confirmada com `confirm_hits` associações seguidas e
      velocidade mínima (a bola em jogo se move; ruído parado não).
    - Tentativa que perde uma medição é apagada.
    - Confirmada sem medição segue só com a predição por até `max_dark`
      quadros; depois disso é descartada e a busca recomeça.
    """

    def __init__(self, make_kf, max_dark=15, confirm_hits=3, min_speed=60.0):
        self.make_kf = make_kf
        self.max_dark = max_dark
        self.confirm_hits = confirm_hits
        self.min_speed = min_speed          # px/s
        self.ball = None                    # trilha confirmada
        self.tentative = []

    def step(self, dets, dt):
        """Processa um quadro. Retorna um dicionário com o que aconteceu."""
        out = {"status": "procurando", "meas": None, "pred": None, "est": None,
               "rejected": [], "gate": None}
        pts = [(d.x, d.y) for d in dets]

        if self.ball is not None:
            kf = self.ball.kf
            out["pred"] = kf.predict(dt)
            out["gate"] = kf.gate_ellipse(CHI2_99)
            d2 = [kf.mahalanobis2(p) for p in pts]
            inside = [i for i, v in enumerate(d2) if v <= CHI2_99]
            out["rejected"] = [pts[i] for i in range(len(pts)) if i not in inside]
            if inside:                                         # vizinho mais próximo no gate
                best = min(inside, key=lambda i: d2[i])
                out["meas"] = pts[best]
                out["est"] = kf.correct(pts[best])
                self.ball.dark = 0
                self.ball.hits += 1
                out["status"] = "medido"
            else:                                              # sem medição: só predição
                self.ball.dark += 1
                out["est"] = out["pred"]
                out["status"] = "no_escuro"
                if self.ball.dark > self.max_dark:
                    self.ball = None
                    out["status"] = "perdido"
            out["dark"] = self.ball.dark if self.ball else self.max_dark + 1
            return out

        # ---- sem bola confirmada: associa candidatos às trilhas tentativas
        free = set(range(len(pts)))
        survivors = []
        for tr in self.tentative:
            tr.kf.predict(dt)
            cands = [(tr.kf.mahalanobis2(pts[i]), i) for i in free]
            cands = [c for c in cands if c[0] <= CHI2_99]
            if not cands:
                continue                                       # tentativa sem medição morre
            _, i = min(cands)
            free.discard(i)
            tr.kf.correct(pts[i])
            tr.hits += 1
            survivors.append(tr)
        for i in free:                                         # candidato novo -> nova tentativa
            kf = self.make_kf()
            kf.init(pts[i])
            survivors.append(Track(kf))
        self.tentative = survivors

        for tr in sorted(self.tentative, key=lambda t: -t.hits):
            if tr.hits >= self.confirm_hits and np.hypot(*tr.kf.velocity()) >= self.min_speed:
                tr.confirmed = True
                self.ball, self.tentative = tr, []
                out.update(status="medido", meas=tr.kf.position(), est=tr.kf.position())
                break
        out["dark"] = 0
        return out


def draw(frame, out, trail, info, max_dark):
    for p in out["rejected"]:
        cv2.circle(frame, (int(p[0]), int(p[1])), 3, GRAY, 1)
    if out["gate"] is not None:
        (cx, cy), (a, b), ang = out["gate"]
        if max(a, b) < 4 * frame.shape[0]:
            cv2.ellipse(frame, (int(cx), int(cy)), (int(a), int(b)), ang, 0, 360, RED, 1, cv2.LINE_AA)
    if len(trail) >= 2:
        cv2.polylines(frame, [np.int32(trail)], False, ORANGE, 1, cv2.LINE_AA)
    if out["meas"] is not None:
        cv2.circle(frame, (int(out["meas"][0]), int(out["meas"][1])), 7, BLUE, 2)
    if out["pred"] is not None:
        x, y = int(out["pred"][0]), int(out["pred"][1])
        cv2.drawMarker(frame, (x, y), RED, cv2.MARKER_CROSS, 12, 2)
    if out["est"] is not None:
        center = (int(out["est"][0]), int(out["est"][1]))
        cv2.circle(frame, center, 5, BLACK, -1)
        cv2.circle(frame, center, 4, ORANGE, -1)

    h, w = frame.shape[:2]
    cv2.rectangle(frame, (0, 0), (w, 22), (0, 0, 0), -1)
    cv2.putText(frame, info, (4, 15), 0, 0.4, (255, 255, 255), 1, cv2.LINE_AA)
    if out["status"] == "no_escuro":
        cv2.rectangle(frame, (0, h - 30), (w, h), (0, 0, 120), -1)
        cv2.putText(frame, f"NO ESCURO: so predicao ({out['dark']}/{max_dark})", (6, h - 10),
                    0, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    elif out["status"] == "perdido":
        cv2.rectangle(frame, (0, h - 30), (w, h), (60, 60, 60), -1)
        cv2.putText(frame, "TRILHA PERDIDA - reiniciando busca", (6, h - 10), 0, 0.5,
                    (255, 255, 255), 1, cv2.LINE_AA)


def parse_anteparo(spec):
    """Converte 'x0,y0,x1,y1' (pixels originais) em tupla normalizada."""
    parts = [p.strip() for p in spec.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("use o formato x0,y0,x1,y1 (4 valores separados por vírgula)")
    try:
        x0, y0, x1, y1 = (int(round(float(p))) for p in parts)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("coordenadas do anteparo devem ser numéricas") from exc
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    if x0 == x1 or y0 == y1:
        raise argparse.ArgumentTypeError("o anteparo precisa ter largura e altura maiores que zero")
    return x0, y0, x1, y1


def scale_rect(rect, src_size, dst_size):
    """Converte um retângulo da resolução original para a escala de trabalho."""
    w0, h0 = src_size
    w1, h1 = dst_size
    x0, y0, x1, y1 = rect
    if x1 <= 0 or x0 >= w0 or y1 <= 0 or y0 >= h0:
        return None
    sx0 = max(0, min(w1 - 1, int(round(x0 * w1 / w0))))
    sy0 = max(0, min(h1 - 1, int(round(y0 * h1 / h0))))
    sx1 = max(0, min(w1 - 1, int(round(x1 * w1 / w0))))
    sy1 = max(0, min(h1 - 1, int(round(y1 * h1 / h0))))
    return sx0, sy0, sx1, sy1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", help="caminho do vídeo ou índice da webcam (0)")
    ap.add_argument("--model", choices=["cv", "ca"], default="cv")
    ap.add_argument("--sigma-proc", type=float, default=800.0,
                    help="ruído de processo (px/s² no CV, px/s³ no CA)")
    ap.add_argument("--sigma-meas", type=float, default=2.0, help="ruído do detector (px)")
    ap.add_argument("--max-dark", type=int, default=15, help="máx. de quadros só com predição")
    ap.add_argument("--width", type=int, default=960, help="largura de processamento (px)")
    ap.add_argument("--anteparo", type=parse_anteparo, default=None,
                    help="oclusão virtual x0,y0,x1,y1 em pixels da imagem original")
    ap.add_argument("--out", default="output")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--no-video", action="store_true", help="não grava o vídeo (só o log)")
    args = ap.parse_args()

    src = int(args.video) if args.video.isdigit() else args.video
    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        raise SystemExit(f"Não consegui abrir {args.video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    W0, H0 = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    scale = args.width / W0
    size = (args.width, int(round(H0 * scale)))
    ant_rect = None if args.anteparo is None else scale_rect(args.anteparo, (W0, H0), size)

    detector = ColorBallDetector()
    first = []                                   # os clipes começam com a cena vazia
    for _ in range(30):
        ok, fr = cap.read()
        if not ok:
            break
        first.append(cv2.resize(fr, size, interpolation=cv2.INTER_AREA))
    if first:
        detector.learn_static(first)
    if isinstance(src, str):
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)      # vídeo gravado: processa desde o início
    tracker = BallTracker(lambda: KalmanFilter(args.model, args.sigma_proc, args.sigma_meas),
                          max_dark=args.max_dark)

    name = "webcam" if isinstance(src, int) else os.path.splitext(os.path.basename(args.video))[0].replace("(", "_").replace(")", "")
    suffix = "" if args.anteparo is None else f"_ant_{'_'.join(map(str, args.anteparo))}"
    run_dir = os.path.join(args.out, f"{name}_{args.model}_{int(args.sigma_proc)}{suffix}")
    os.makedirs(run_dir, exist_ok=True)
    writer = None if args.no_video else cv2.VideoWriter(
        os.path.join(run_dir, "video.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), fps, size)
    logf = open(os.path.join(run_dir, "log.csv"), "w", newline="")
    log = csv.writer(logf)
    log.writerow(["frame", "t", "status", "n_cand", "meas_x", "meas_y", "pred_x", "pred_y",
                  "est_x", "est_y", "vx", "vy", "gate_a", "gate_b", "dark"])

    trail, idx, dt = [], -1, 1.0 / fps
    t0, n_frames = time.perf_counter(), 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        idx += 1
        n_frames += 1

        small = cv2.resize(frame, size, interpolation=cv2.INTER_AREA)
        if ant_rect is not None:
            cv2.rectangle(small, (ant_rect[0], ant_rect[1]), (ant_rect[2], ant_rect[3]),
                          ANTEPARO_COLOR, -1)
        dets, _ = detector.detect(small)
        out = tracker.step(dets, dt)

        if out["est"] is not None:
            trail.append(out["est"])
            trail = trail[-60:]
        elif out["status"] in ("perdido", "procurando"):
            trail = []

        kf = tracker.ball.kf if tracker.ball else None
        g = out["gate"][1] if out["gate"] else None
        v = kf.velocity() if kf else None
        r = lambda p, k: None if p is None else round(p[k], 2)
        log.writerow([idx, round(idx / fps, 4), out["status"], len(dets),
                      r(out["meas"], 0), r(out["meas"], 1), r(out["pred"], 0), r(out["pred"], 1),
                      r(out["est"], 0), r(out["est"], 1), r(v, 0), r(v, 1), r(g, 0), r(g, 1),
                      out["dark"]])

        if writer is not None or args.show:
            proc_fps = n_frames / (time.perf_counter() - t0)
            ant_tag = "  [anteparo]" if ant_rect is not None else ""
            info = f"{args.model.upper()} sd={args.sigma_proc:g} sm={args.sigma_meas:g}  q{idx}  {proc_fps:.0f} fps{ant_tag}"
            draw(small, out, trail, info, args.max_dark)
            if writer is not None:
                writer.write(small)
            if args.show:
                cv2.imshow("rastreamento", small)
                if cv2.waitKey(1) & 0xFF in (27, ord("q")):
                    break

    elapsed = time.perf_counter() - t0
    cap.release()
    logf.close()
    if writer is not None:
        writer.release()
    cv2.destroyAllWindows()
    print(f"{n_frames} quadros em {elapsed:.1f} s -> {n_frames / elapsed:.1f} fps")
    print(f"Resultados em {run_dir}")


if __name__ == "__main__":
    main()
