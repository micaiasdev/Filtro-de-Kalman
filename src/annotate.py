"""Ferramenta de anotação manual (a "referência marcada à mão" dos experimentos).

Percorre os quadros do vídeo (todos, ou 1 a cada N) e registra:
    - a posição real da bola (clique), ou que ela não está visível
    - eventos no quadro: quique na mesa e bola na rede

Uso:
    python src/annotate.py files/V03_rolando_take1_60fps.MOV [--start 0] [--end 600] [--step 3]
                           [--out anotacoes/<video>.csv]

Teclas:
    clique      marca a bola neste quadro e avança
    x           bola NÃO visível (escondida ou fora do quadro) e avança
    k           marca/desmarca QUIQUE neste quadro
    r           marca/desmarca REDE neste quadro
    espaço / d  avança sem anotar        a  volta um quadro
    q / Esc     salva e sai

As coordenadas são gravadas em pixels da resolução ORIGINAL do vídeo. Uma
anotação já existente é carregada e pode ser corrigida.
"""
import argparse
import csv
import os

import cv2

DISPLAY_H, DISPLAY_W = 900, 1600
FIELDS = ["frame", "x", "y", "visible", "event"]
EVENT_KEYS = {ord("k"): "quique", ord("r"): "rede"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--start", type=int, default=0, help="primeiro quadro")
    ap.add_argument("--end", type=int, default=None, help="último quadro (padrão: fim do vídeo)")
    ap.add_argument("--step", type=int, default=1, help="anotar 1 a cada N quadros")
    ap.add_argument("--out")
    args = ap.parse_args()
    out = args.out or os.path.join("anotacoes", os.path.splitext(os.path.basename(args.video))[0] + ".csv")

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise SystemExit(f"Não consegui abrir {args.video}")
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    end = min(n - 1, args.end if args.end is not None else n - 1)
    frames = list(range(args.start, end + 1, args.step))
    s = min(DISPLAY_H / cap.get(cv2.CAP_PROP_FRAME_HEIGHT), DISPLAY_W / cap.get(cv2.CAP_PROP_FRAME_WIDTH))

    ann = {}                                            # quadro -> linha do CSV
    if os.path.exists(out):
        with open(out, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                ann[int(r["frame"])] = {k: r.get(k, "") for k in FIELDS}

    pos = {"i": 0, "click": None}

    def on_mouse(event, x, y, *_):
        if event == cv2.EVENT_LBUTTONDOWN:
            pos["click"] = (x / s, y / s)

    win = "Anotacao"
    cv2.namedWindow(win)
    cv2.setMouseCallback(win, on_mouse)

    while 0 <= pos["i"] < len(frames):
        fidx = frames[pos["i"]]
        cap.set(cv2.CAP_PROP_POS_FRAMES, fidx)
        ok, fr = cap.read()
        if not ok:
            break
        view = cv2.resize(fr, None, fx=s, fy=s)
        a = ann.get(fidx)
        if a and a["visible"] == "1":
            cv2.circle(view, (int(float(a["x"]) * s), int(float(a["y"]) * s)), 10, (0, 255, 0), 2)
        msg = f"q{fidx} ({pos['i'] + 1}/{len(frames)})"
        if a:
            msg += "  [bola]" if a["visible"] == "1" else "  [nao visivel]"
            if a.get("event"):
                msg += f"  EVENTO: {a['event']}"
        cv2.rectangle(view, (0, 0), (view.shape[1], 26), (0, 0, 0), -1)
        cv2.putText(view, msg + "   clique=bola  x=sem bola  k=quique  r=rede  a/d=voltar/avancar  q=sair",
                    (6, 18), 0, 0.5, (255, 255, 255), 1)
        cv2.imshow(win, view)

        k = cv2.waitKey(20) & 0xFF
        if pos["click"] is not None:
            x, y = pos["click"]
            pos["click"] = None
            old = ann.get(fidx, {})
            ann[fidx] = {"frame": fidx, "x": f"{x:.1f}", "y": f"{y:.1f}", "visible": "1",
                         "event": old.get("event", "")}
            pos["i"] += 1
        elif k in (27, ord("q")):
            break
        elif k in EVENT_KEYS:
            rec = ann.setdefault(fidx, {"frame": fidx, "x": "", "y": "", "visible": "", "event": ""})
            rec["event"] = "" if rec["event"] == EVENT_KEYS[k] else EVENT_KEYS[k]
        elif k == ord("x"):
            old = ann.get(fidx, {})
            ann[fidx] = {"frame": fidx, "x": "", "y": "", "visible": "0", "event": old.get("event", "")}
            pos["i"] += 1
        elif k in (ord(" "), ord("d")):
            pos["i"] += 1
        elif k == ord("a"):
            pos["i"] = max(0, pos["i"] - 1)

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for k in sorted(ann):
            w.writerow(ann[k])
    cv2.destroyAllWindows()
    print(f"{len(ann)} quadros anotados salvos em {out}")


if __name__ == "__main__":
    main()
