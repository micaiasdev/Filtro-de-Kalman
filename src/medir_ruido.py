"""Mede o ruído de medição do detector, para escolher o Σm = σm²·I do filtro.

Duas situações, na resolução de trabalho do track.py (960 px por padrão):

1. Bola PARADA (V01): a posição real não muda, então toda a variação do
   centroide é ruído. Cada trecho parado dá um desvio-padrão em x e em y.
2. Bola ROLANDO (V03): a posição real muda, mas de forma suave.
   - Desvio em relação à trajetória: uma bola rolando em linha reta sobre a
     mesa vira uma curva suave na imagem; ajustamos uma reta e uma parábola
     e medimos a distância perpendicular a elas.
   - Segunda diferença: z[k+1] - 2 z[k] + z[k-1] = a·dt² + (ruído). A 60 fps,
     a·dt² é desprezível para a bola rolando, e o ruído branco de desvio σ
     vira ruído de desvio σ·√6. Logo σ ≈ std(Δ²z)/√6, sem precisar de modelo.

Uso:
    python src/medir_ruido.py [--width 960] [--out output/ruido]
"""
import argparse
import csv
import os

import cv2
import numpy as np

from detector import ColorBallDetector

V01 = "files/V01_calibracao_take1_60fps.MOV"
V03 = "files/V03_rolando_take1_60fps.MOV"
V03_PASSAGEM = (150, 350)   # única passagem limpa, rolando em linha reta (ver Plano_de_Trabalho.md)


def detect_all(path, width):
    """Roda o detector em todos os quadros (aprendendo o fundo como o track.py).
    Retorna uma lista, por quadro, de (x, y, área) dos candidatos."""
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise SystemExit(f"Não consegui abrir {path}")
    w0, h0 = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    size = (width, int(round(h0 * width / w0)))
    det, first = ColorBallDetector(), []
    for _ in range(30):
        ok, fr = cap.read()
        if not ok:
            break
        first.append(cv2.resize(fr, size, interpolation=cv2.INTER_AREA))
    det.learn_static(first)
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        ds, _ = det.detect(cv2.resize(fr, size, interpolation=cv2.INTER_AREA))
        frames.append([(d.x, d.y, d.area) for d in ds])
    cap.release()
    return frames


def single_track(frames):
    """Quadros com exatamente um candidato: (quadro, x, y, área)."""
    return np.array([(i, *c[0]) for i, c in enumerate(frames) if len(c) == 1])


def runs(a, ok_step):
    """Divide em trechos de quadros consecutivos cujo passo satisfaz ok_step(px por quadro)."""
    out, cur = [], [0]
    for k in range(1, len(a)):
        step = np.hypot(a[k, 1] - a[k - 1, 1], a[k, 2] - a[k - 1, 2])
        if a[k, 0] == a[k - 1, 0] + 1 and ok_step(step):
            cur.append(k)
        else:
            out.append(cur)
            cur = [k]
    out.append(cur)
    return [a[r] for r in out]


def sigma_d2(z):
    """Desvio do ruído branco pela segunda diferença: std(Δ²z)/√6."""
    d2 = z[2:] - 2 * z[1:-1] + z[:-2]
    return d2.std() / np.sqrt(6)


def perp_residual(xy, degree):
    """Distância perpendicular à reta principal, depois de tirar um polinômio do grau dado."""
    c = xy.mean(0)
    _, _, vt = np.linalg.svd(xy - c)
    along, perp = (xy - c) @ vt[0], (xy - c) @ vt[1]
    return perp - np.polyval(np.polyfit(along, perp, degree), along)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=int, default=960)
    ap.add_argument("--out", default=os.path.join("output", "ruido"))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    fps, rows = 60.0, []

    # ---- 1. bola parada (V01): passo < 0,5 px por quadro durante >= 2 s
    v01 = single_track(detect_all(V01, args.width))
    print(f"V01 bola parada ({args.width} px)")
    for s in runs(v01, lambda st: st < 0.5):
        if len(s) < 2 * fps:
            continue
        diam = 2 * np.sqrt(np.median(s[:, 3]) / np.pi)
        row = dict(clipe="V01", situacao="parada", q0=int(s[0, 0]), q1=int(s[-1, 0]), n=len(s),
                   x=round(np.median(s[:, 1])), y=round(np.median(s[:, 2])), diam_px=round(diam, 1),
                   std_x=s[:, 1].std(), std_y=s[:, 2].std(),
                   d2_x=sigma_d2(s[:, 1]), d2_y=sigma_d2(s[:, 2]), perp_reta=None, perp_parabola=None)
        rows.append(row)
        print(f"  q{row['q0']}-{row['q1']}  bola com {diam:4.1f} px  std x={row['std_x']:.2f} y={row['std_y']:.2f}"
              f"   Δ²/√6 x={row['d2_x']:.2f} y={row['d2_y']:.2f}")

    # ---- 2. bola rolando (V03): na passagem limpa, o maior trecho com 50 a 1200 px/s
    v03 = single_track(detect_all(V03, args.width))
    v03 = v03[(v03[:, 0] >= V03_PASSAGEM[0]) & (v03[:, 0] <= V03_PASSAGEM[1])]
    s = max(runs(v03, lambda st: 50 / fps < st < 1200 / fps), key=len)
    xy = s[:, 1:3]
    speed = np.hypot(*np.diff(xy, axis=0).T) * fps
    row = dict(clipe="V03", situacao="rolando", q0=int(s[0, 0]), q1=int(s[-1, 0]), n=len(s),
               x=round(np.median(s[:, 1])), y=round(np.median(s[:, 2])),
               diam_px=round(2 * np.sqrt(np.median(s[:, 3]) / np.pi), 1),
               std_x=None, std_y=None, d2_x=sigma_d2(xy[:, 0]), d2_y=sigma_d2(xy[:, 1]),
               perp_reta=perp_residual(xy, 1).std(), perp_parabola=perp_residual(xy, 2).std())
    rows.append(row)
    print(f"V03 bola rolando: q{row['q0']}-{row['q1']} ({row['n']} quadros, {speed.max():.0f} -> {speed[-5:].mean():.0f} px/s)")
    print(f"  desvio perpendicular: à reta {row['perp_reta']:.2f} px, à parábola {row['perp_parabola']:.2f} px")
    print(f"  Δ²/√6: x={row['d2_x']:.2f}  y={row['d2_y']:.2f} px")

    path = os.path.join(args.out, f"ruido_{args.width}.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.3f}" if isinstance(v, float) else v) for k, v in r.items()})
    print(f"Tabela em {path}")


if __name__ == "__main__":
    main()
