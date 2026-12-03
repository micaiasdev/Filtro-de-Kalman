"""Quanto a região de busca cresce quando o filtro fica "no escuro" (só predição).

Leva o filtro ao regime permanente com medições de uma bola em movimento
uniforme e depois roda só predições. A cada quadro sem medição, Σ⁻ cresce,
e com ele o semi-eixo da elipse de gating (χ² 99%, 9,21). Compara esse
crescimento com o erro que a predição de velocidade constante comete quando
a bola, na verdade, está sob a gravidade (½·g·t²).

Uso:
    python src/crescimento_busca.py [--sigma-proc 800] [--sigma-meas 2] [--fps 60]
                                    [--out output/max_dark]
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from kalman import KalmanFilter  # noqa: E402
from tracker import CHI2_99  # noqa: E402

G_PX = (1600, 3700)       # gravidade na imagem a 960 px (bola de 40 mm com 6,5 a 15 px)


def semi_axes(model, sigma_proc, sigma_meas, fps, n_dark, warmup=120):
    kf = KalmanFilter(model, sigma_proc, sigma_meas)
    dt = 1.0 / fps
    kf.init((100.0, 100.0))
    for k in range(1, warmup + 1):                   # regime permanente
        kf.predict(dt)
        kf.correct((100.0 + 300.0 * k * dt, 100.0))
    out = []
    for _ in range(n_dark):
        kf.predict(dt)
        _, (a, b), _ = kf.gate_ellipse(CHI2_99)
        out.append(max(a, b))
    return np.array(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sigma-proc", type=float, default=800.0)
    ap.add_argument("--sigma-meas", type=float, default=2.0)
    ap.add_argument("--fps", type=float, default=60.0)
    ap.add_argument("--out", default=os.path.join("output", "max_dark"))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    n = np.arange(1, 61)
    t = n / args.fps
    cv = semi_axes("cv", args.sigma_proc, args.sigma_meas, args.fps, len(n))
    drop = [0.5 * g * t ** 2 for g in G_PX]

    print(f"CV, σd={args.sigma_proc:g}, σm={args.sigma_meas:g}, {args.fps:g} fps")
    print(" quadros  tempo   semi-eixo da busca   queda ½gt² (g = 1600 a 3700 px/s²)")
    for k in (1, 5, 10, 15, 20, 30, 40, 50, 60):
        print(f"   {k:3d}   {t[k-1]:.2f} s   {cv[k-1]:7.1f} px          {drop[0][k-1]:6.1f} a {drop[1][k-1]:6.1f} px")

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(n, cv, color="tab:red", label=f"semi-eixo da busca (CV, σd={args.sigma_proc:g})")
    ax.fill_between(n, drop[0], drop[1], color="tab:gray", alpha=0.3, label="queda pela gravidade ½·g·t²")
    for k in (15, 40):
        ax.axvline(k, color="k", ls=":", lw=1)
        ax.text(k + 0.5, ax.get_ylim()[1] * 0.9 if k == 15 else ax.get_ylim()[1] * 0.8, f"max-dark {k}")
    ax.set_xlabel("quadros sem medição (60 fps)")
    ax.set_ylabel("pixels (largura 960)")
    ax.set_title("Crescimento da região de busca no escuro")
    ax.legend(loc="upper left")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    path = os.path.join(args.out, "crescimento_busca.png")
    fig.savefig(path, dpi=150)
    print(f"Figura em {path}")


if __name__ == "__main__":
    main()
