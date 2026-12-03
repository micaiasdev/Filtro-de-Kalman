"""Ferramenta de anotação manual (a "referência" exigida nos experimentos).

Percorre os quadros ÚTEIS do vídeo (sem os duplicados) e registra:
    - a posição real da bola (clique), ou que ela não está visível
    - os pousos: quadro em que a bola toca a areia e o veredito real

Uso:
    python src/annotate.py VIDEO [--start 0] [--step 1] [--out anotacoes/<video>.csv]

Teclas:
    clique      marca a bola neste quadro e avança
    x           bola NÃO visível (oculta/fora do quadro) e avança
    espaço / d  avança sem anotar        a  volta um quadro
    p           POUSO: tecle p, clique na bola no quadro do toque na areia
                e depois tecle  i = dentro  ou  f = fora
    q / Esc     salva e sai

As coordenadas são gravadas em pixels da resolução ORIGINAL do vídeo.
"""
import argparse
import csv
import os

import cv2

from detector import FrameDeduplicator

DISPLAY_H = 900


def useful_frames(path):
    """Lista os índices dos quadros que não são duplicados."""
    cap, dd, idx, keep = cv2.VideoCapture(path), FrameDeduplicator(), -1, []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        idx += 1
        if not dd.is_duplicate(fr):
            keep.append(idx)
    return keep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--start", type=int, default=0, help="quadro inicial")
    ap.add_argument("--step", type=int, default=1, help="anotar 1 a cada N quadros úteis")
    ap.add_argument("--out")
    args = ap.parse_args()
    out = args.out or os.path.join("anotacoes", os.path.splitext(os.path.basename(args.video))[0] + ".csv")

    print("Procurando quadros duplicados...")
    frames = [f for f in useful_frames(args.video) if f >= args.start][::args.step]
    ann = {}                                            # frame -> dict
    if os.path.exists(out):
        with open(out, newline="") as f:
            for r in csv.DictReader(f):
                ann[int(r["frame"])] = r

    cap = cv2.VideoCapture(args.video)
    H0 = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    s = DISPLAY_H / H0
    pos = {"i": 0, "click": None}

    def on_mouse(event, x, y, *_):
        if event == cv2.EVENT_LBUTTONDOWN:
            pos["click"] = (x / s, y / s)

    win = "Anotacao"
    cv2.namedWindow(win)
    cv2.setMouseCallback(win, on_mouse)
    waiting_verdict = landing_armed = False

    while 0 <= pos["i"] < len(frames):
        fidx = frames[pos["i"]]
        cap.set(cv2.CAP_PROP_POS_FRAMES, fidx)
        ok, fr = cap.read()
        if not ok:
            break
        view = cv2.resize(fr, None, fx=s, fy=s)
        a = ann.get(fidx)
        if a and a["visible"] == "1":
            cv2.circle(view, (int(float(a["x"]) * s), int(float(a["y"]) * s)), 8, (0, 255, 0), 2)
        msg = f"q{fidx} ({pos['i'] + 1}/{len(frames)})"
        if a:
            msg += "  [bola]" if a["visible"] == "1" else "  [nao visivel]"
            if a.get("event"):
                msg += f"  POUSO:{a.get('verdict', '?')}"
        if waiting_verdict:
            msg += "  -> i=dentro f=fora"
        elif landing_armed:
            msg += "  POUSO: clique na bola"
        cv2.rectangle(view, (0, 0), (view.shape[1], 24), (0, 0, 0), -1)
        cv2.putText(view, msg, (6, 17), 0, 0.5, (255, 255, 255), 1)
        cv2.imshow(win, view)

        k = cv2.waitKey(20) & 0xFF
        if pos["click"] is not None and not waiting_verdict:
            x, y = pos["click"]
            pos["click"] = None
            ann[fidx] = {"frame": fidx, "x": f"{x:.1f}", "y": f"{y:.1f}", "visible": "1",
                         "event": "", "verdict": ""}
            if landing_armed:                  # clique de pouso: espera o veredito
                waiting_verdict = True
            else:
                pos["i"] += 1
            continue
        if k in (27, ord("q")):
            break
        if waiting_verdict and k in (ord("i"), ord("f")):
            ann[fidx]["event"] = "pouso"
            ann[fidx]["verdict"] = "dentro" if k == ord("i") else "fora"
            waiting_verdict = landing_armed = False
            pos["i"] += 1
        elif k == ord("p"):
            if a and a["visible"] == "1":      # bola já marcada neste quadro
                landing_armed = waiting_verdict = True
            else:                              # clique na bola em seguida
                landing_armed = True
        elif k == ord("x"):
            ann[fidx] = {"frame": fidx, "x": "", "y": "", "visible": "0", "event": "", "verdict": ""}
            pos["i"] += 1
        elif k in (ord(" "), ord("d")):
            pos["i"] += 1
        elif k == ord("a"):
            pos["i"] = max(0, pos["i"] - 1)

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["frame", "x", "y", "visible", "event", "verdict"])
        w.writeheader()
        for k in sorted(ann):
            w.writerow(ann[k])
    cv2.destroyAllWindows()
    print(f"{len(ann)} quadros anotados salvos em {out}")


if __name__ == "__main__":
    main()
