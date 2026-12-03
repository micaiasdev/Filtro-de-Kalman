"""Ferramenta de calibração da quadra (feita uma vez por ângulo de câmera).

Mostra o fundo do vídeo (mediana de vários quadros, para tirar os jogadores) e
pede, em etapas:

  1. FAIXAS DA REDE (de cima e de baixo): 6 ou mais cliques ao longo de cada
     uma, de ponta a ponta. Elas são retas no mundo; a curvatura que aparecem
     na imagem dá a distorção da lente, e o encontro das duas dá o ponto de
     fuga da direção da rede.
  2. PONTOS DE REFERÊNCIA com coordenadas conhecidas (rede x lateral, cantos).
  3. UM PONTO QUALQUER de cada linha da quadra que aparece (lateral esquerda,
     lateral direita, fundo oposto, fundo perto). Serve quando o canto daquela
     linha está fora da imagem.

Pule (s) tudo o que não aparece. NUNCA marque a borda da imagem no lugar de um
ponto escondido. Com pelo menos 8 equações (ponto = 2, ponto de linha = 1,
duas faixas da rede = 2) a homografia é calculada; os pontos de referência
pulados são estimados e gravados em "points_estimated".

Depois das faixas, a tela mostra a imagem SEM distorção: as linhas da quadra
(amarelo) devem ficar retas e em cima das fitas.

Uso:
    python src/calibrate.py VIDEO --out config/camera_A.json [--court 8 16]

Teclas:
    clique  marca (nas faixas, acrescenta um ponto)   s  próxima etapa / pula
    a       etapa anterior     z  apaga o ponto da etapa atual (faixa: o último)
    v       visão ampliada (quadra inteira, inclusive fora da imagem)
    Enter   salva              Esc  sai sem salvar
"""
import argparse
import json
import os

import cv2
import numpy as np

from court import DEFAULT_OVERLAYS, NET_BANDS, REFERENCE_LINES, REFERENCE_POINTS, Court, Lens

DISPLAY_H = 900
DISPLAY_W_MAX = 1600

# Etapas: (tipo, nome, texto). tipo: "band" (vários cliques), "point", "line".
STEPS = ([("band", n, f"6+ cliques ao longo da {d}, de ponta a ponta") for n, d in NET_BANDS]
         + [("point", n, d) for n, d, _ in REFERENCE_POINTS]
         + [("line", n, d) for n, d, _, _ in REFERENCE_LINES])
N_BAND_STEPS = len(NET_BANDS)
STORE = {"band": "net_bands", "point": "points_img", "line": "line_points"}


def median_background(path, n=25):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise SystemExit(f"Não consegui abrir {path}")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frames = []
    for k in np.linspace(0, total - 1, n).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(k))
        ok, fr = cap.read()
        if ok:
            frames.append(fr)
    return np.median(frames, axis=0).astype(np.uint8)


def image_border(w, h, n=40):
    t = np.linspace(0, 1, n)
    return np.r_[np.c_[t * w, 0 * t], np.c_[w + 0 * t, t * h],
                 np.c_[(1 - t) * w, h + 0 * t], np.c_[0 * t, (1 - t) * h]]


class View:
    """Janela em coordenadas SEM distorção: o ponto u aparece em (u - o) * s.
    O fundo é reamostrado (remap) a partir da imagem original."""

    def __init__(self, bg, lens, court, wide):
        h, w = bg.shape[:2]
        self.lens = lens
        border = lens.undistort(image_border(w, h))
        pts = border
        if wide and court.H is not None:
            W, L = court.W, court.L
            c, ok = court.to_image([(0, 0), (W, 0), (W, L), (0, L)])
            pts = np.vstack([border, lens.undistort(c[ok])])
        (x0, y0), (x1, y1) = pts.min(0), pts.max(0)
        m = 0.04 * max(x1 - x0, y1 - y0)
        self.o = np.array([x0 - m, y0 - m])
        self.s = min(DISPLAY_H / (y1 - y0 + 2 * m), DISPLAY_W_MAX / (x1 - x0 + 2 * m))
        self.size = (max(500, int((x1 - x0 + 2 * m) * self.s)), int((y1 - y0 + 2 * m) * self.s))
        self.border = border
        self.key = (round(lens.lam, 6), *np.round(self.o, 3), round(self.s, 6), self.size)

    def canvas(self, bg, cache):
        if cache.get("key") != self.key:
            W, H = self.size
            gx, gy = np.meshgrid(np.arange(W), np.arange(H))
            u = np.c_[gx.ravel(), gy.ravel()] / self.s + self.o
            d, ok = self.lens.distort(u)
            d[~ok] = -1
            cache["maps"] = (d[:, 0].reshape(H, W).astype(np.float32), d[:, 1].reshape(H, W).astype(np.float32))
            cache["key"] = self.key
        img = cv2.remap(bg, *cache["maps"], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                        borderValue=(40, 40, 40))
        cv2.polylines(img, [self.T_und(self.border)], True, (200, 200, 200), 1)
        return img

    def T_und(self, u):
        """Pixels sem distorção -> janela."""
        return np.int32((np.asarray(u, float).reshape(-1, 2) - self.o) * self.s)

    def T_img(self, p):
        """Pixels da imagem original -> janela."""
        return self.T_und(self.lens.undistort(p))

    def to_image(self, x, y):
        """Clique na janela -> pixel da imagem original."""
        d, ok = self.lens.distort([np.array([x, y]) / self.s + self.o])
        return d[0], bool(ok[0])


def render(bg, court, cfg, view, cache, step):
    canvas = view.canvas(bg, cache)
    # Tudo é desenhado a partir de pixels da imagem original (court.to_image) e
    # levado à janela pela lente da tela, que pode ser a identidade.
    if court.H is not None:
        for a, b in court.lines_m():
            p, ok = court.to_image(np.linspace(a, b, 60))
            if ok.sum() >= 2:
                cv2.polylines(canvas, [view.T_img(p[ok])], False, (0, 255, 255), 1, cv2.LINE_AA)
        named = {n: fn(court.W, court.L) for n, _, fn in REFERENCE_POINTS}
        for nm in court.estimate_missing():                          # pontos estimados
            p, ok = court.to_image([named[nm]])
            if ok[0]:
                c = tuple(view.T_img(p)[0])
                cv2.circle(canvas, c, 7, (255, 255, 0), 2)
                cv2.putText(canvas, nm + " (estimado)", (c[0] + 8, c[1] - 8), 0, 0.42, (255, 255, 0), 1)
    cur = step[1] if step else None
    for nm, pts in cfg.get("net_bands", {}).items():                 # faixas da rede
        col = (0, 255, 0) if nm == cur else (0, 140, 0)
        for c in (view.T_img(pts) if pts else []):
            cv2.circle(canvas, tuple(c), 3, col, -1)
    for nm, p in cfg.get("points_img", {}).items():                  # pontos marcados
        c = tuple(view.T_img([p])[0])
        cv2.circle(canvas, c, 7 if nm == cur else 5, (0, 0, 255), -1)
        cv2.putText(canvas, nm, (c[0] + 6, c[1] - 6), 0, 0.45, (0, 0, 255), 1)
    for nm, p in cfg.get("line_points", {}).items():                 # pontos de linha
        c = tuple(view.T_img([p])[0])
        cv2.rectangle(canvas, (c[0] - 5, c[1] - 5), (c[0] + 5, c[1] + 5), (255, 0, 255), 2)
        cv2.putText(canvas, nm, (c[0] + 7, c[1] + 15), 0, 0.45, (255, 0, 255), 1)

    if step:
        kind, nm, desc = step
        data = cfg.get(STORE[kind], {}).get(nm)
        state = f"({len(data or [])} pontos)" if kind == "band" else ("(marcado)" if data else "")
        msg = f"{nm}: {desc} {state}"
    else:
        msg = "Fim da lista. Enter = salvar"
    cv2.rectangle(canvas, (0, 0), (canvas.shape[1], 46), (0, 0, 0), -1)
    cv2.putText(canvas, msg, (6, 18), 0, 0.48, (255, 255, 255), 1)
    eq = court.n_equations()
    cv2.putText(canvas, f"equacoes: {eq}/8  lente: {court.lens.lam:+.3f}  "
                        f"[s]prox [a]ant [z]apagar [v]ampliar [Enter]salvar [Esc]sair",
                (6, 38), 0, 0.42, (200, 200, 200) if eq >= 8 else (80, 80, 255), 1)
    return canvas


def report(court, cfg):
    """Imprime o resumo da calibração: lente, resíduos e pontos estimados."""
    W, L = court.W, court.L
    bands = cfg.get("net_bands", {})
    if bands:
        per = ", ".join(f"{n}: {Lens.estimate([b], court.frame_size):+.3f}" for n, b in bands.items() if len(b) >= 3)
        print(f"  lente (lambda): {court.lens.lam:+.3f}   cada faixa sozinha -> {per}")
        print("  (valores parecidos entre as faixas = modelo de lente consistente)")
    named = {n: fn(W, L) for n, _, fn in REFERENCE_POINTS}
    for n, p in cfg.get("points_img", {}).items():
        q, _ = court.to_image([named[n]])
        print(f"  resíduo {n}: {np.hypot(*(q[0] - p)):.1f} px")
    for nm, e in court.estimate_missing().items():
        onde = "na imagem" if e["na_imagem"] else "FORA da imagem"
        print(f"  estimado {nm}: {e['xy']} ({onde})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out", required=True)
    ap.add_argument("--court", nargs=2, type=float, default=[8.0, 16.0],
                    metavar=("LARGURA", "COMPRIMENTO"),
                    help="medidas da quadra em metros (padrão do vôlei de praia: 8 x 16)")
    args = ap.parse_args()

    bg = median_background(args.video)
    h, w = bg.shape[:2]

    cfg = {"frame_size": [w, h], "court_size_m": args.court, "net_bands": {}, "points_img": {},
           "line_points": {}, "overlays": DEFAULT_OVERLAYS, "videos": [os.path.basename(args.video)]}
    if os.path.exists(args.out):                       # reabre uma calibração já feita
        with open(args.out, encoding="utf-8") as f:
            old = json.load(f)
        for key in STORE.values():
            cfg[key] = old.get(key, {})
        cfg["videos"] = sorted(set(old.get("videos", []) + cfg["videos"]))
        print("Calibração existente carregada; começa na primeira etapa sem marcação.")

    def has(i):
        kind, nm, _ = STEPS[i]
        return bool(cfg[STORE[kind]].get(nm))

    state = {"i": next((i for i in range(len(STEPS)) if not has(i)), len(STEPS)), "wide": False}
    cache, ref = {}, {"view": None}

    def current():
        return STEPS[state["i"]] if state["i"] < len(STEPS) else None

    def on_mouse(event, x, y, *_):
        step, view = current(), ref["view"]
        if event != cv2.EVENT_LBUTTONDOWN or not step or view is None:
            return
        p, ok = view.to_image(x, y)
        if not ok or not (0 <= p[0] < w and 0 <= p[1] < h):
            return                                     # clique fora da imagem real
        kind, nm, _ = step
        p = [round(float(p[0]), 1), round(float(p[1]), 1)]
        if kind == "band":
            cfg["net_bands"].setdefault(nm, []).append(p)
        else:
            cfg[STORE[kind]][nm] = p
            state["i"] += 1

    win = "Calibracao da quadra"
    cv2.namedWindow(win)
    cv2.setMouseCallback(win, on_mouse)

    while True:
        court = Court(cfg)
        # Durante as faixas a tela fica sem correção (senão ela "pularia" a cada clique).
        lens = court.lens if state["i"] >= N_BAND_STEPS else Lens((w, h), 0.0)
        ref["view"] = View(bg, lens, court, state["wide"])
        cv2.imshow(win, render(bg, court, cfg, ref["view"], cache, current()))

        k = cv2.waitKey(30) & 0xFF
        step = current()
        if k == 27:
            print("Saiu sem salvar.")
            break
        if k == ord("v"):
            state["wide"] = not state["wide"]
        elif k == ord("s"):
            state["i"] = min(state["i"] + 1, len(STEPS))
        elif k == ord("a"):
            state["i"] = max(state["i"] - 1, 0)
        elif k == ord("z") and step:
            kind, nm, _ = step
            store = cfg[STORE[kind]]
            if kind == "band" and store.get(nm):
                store[nm].pop()
            else:
                store.pop(nm, None)
        elif k in (13, 10):
            if court.H is None:
                print(f"Faltam equações: {court.n_equations()}/8. Marque mais pontos.")
                continue
            for key in STORE.values():                 # não grava etapas vazias
                cfg[key] = {n: v for n, v in cfg[key].items() if v}
            cfg["lens_lambda"] = round(court.lens.lam, 4)
            cfg["points_estimated"] = court.estimate_missing()
            os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=2, ensure_ascii=False)
            cv2.imwrite(os.path.splitext(args.out)[0] + "_bg.png", bg)
            print(f"Calibração salva em {args.out}")
            report(court, cfg)
            break
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
