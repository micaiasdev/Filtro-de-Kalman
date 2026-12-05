"""Rastreamento da bola: captura -> detecção -> predição -> gating -> correção -> visualização.

Uso:
    python src/track.py files/V04_pontos_take1_60fps.MOV [--model ca|cv]
                        [--sigma-proc 6000] [--sigma-meas 2] [--max-dark 20]
                        [--width 960] [--anteparo x0,y0,x1,y1] [--show]
    python src/track.py 0 --show          # webcam (comece com a cena vazia)

Padrão: modelo CA, σd = 6000 px/s³, σm = 2 px, max-dark 20, escolhidos no experimento (ii)
(relatorio/resultados.md). Com --model cv, o padrão passa a σd = 800 px/s² e max-dark 30.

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
from tracker import BallTracker

BLUE, RED, ORANGE, GRAY = (255, 0, 0), (0, 0, 255), (0, 165, 255), (160, 160, 160)
BLACK, ANTEPARO_COLOR = (0, 0, 0), (120, 120, 120)

# Padrões de cada modelo. O σd tem unidade diferente em cada um (px/s² no CV, px/s³ no CA), e o
# max-dark acompanha o crescimento da região de busca no escuro (relatorio/fundamentacao.md §9).
# O CV 800 e o CA 6000 deixam passar o mesmo ruído para a estimativa; o CA é o padrão desde o
# experimento (ii).
PADROES = {"ca": dict(sigma_proc=6000.0, max_dark=20), "cv": dict(sigma_proc=800.0, max_dark=30)}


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


def parse_args(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("video", help="caminho do vídeo ou índice da webcam (0)")
    ap.add_argument("--model", choices=["cv", "ca"], default="ca",
                    help="ca: aceleração constante (padrão); cv: velocidade constante")
    ap.add_argument("--sigma-proc", type=float, default=None,
                    help="ruído de processo: px/s³ no CA (padrão 6000), px/s² no CV (padrão 800)")
    ap.add_argument("--sigma-meas", type=float, default=2.0, help="ruído do detector (px)")
    ap.add_argument("--max-dark", type=int, default=None,
                    help="máx. de quadros só com predição: 20 no CA, 30 no CV (relatorio/fundamentacao.md §9)")
    ap.add_argument("--width", type=int, default=960, help="largura de processamento (px)")
    ap.add_argument("--anteparo", type=parse_anteparo, default=None,
                    help="oclusão virtual x0,y0,x1,y1 em pixels da imagem original")
    ap.add_argument("--out", default="output")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--no-video", action="store_true", help="não grava o vídeo (só o log)")
    args = ap.parse_args(argv)
    for k, v in PADROES[args.model].items():   # o que não foi passado vem do padrão do modelo
        if getattr(args, k) is None:
            setattr(args, k, v)
    return args


def main():
    args = parse_args()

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

        if out["status"] == "nova_trilha":
            trail = []                           # outra bola: não liga com a trilha antiga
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
