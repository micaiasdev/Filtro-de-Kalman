"""Testes da geometria da quadra (lente, DLT com linhas e ponto de fuga).

Uso:  python tests/test_court.py
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from court import Court, Lens, fit_homography  # noqa: E402

SIZE = (1080, 1920)
W, L = 8.0, 16.0


def camera():
    """Câmera pinhole sintética: elevada, atrás da linha de fundo, um pouco à
    esquerda, olhando para o meio da quadra. Retorna (K, R, t)."""
    f = 1300.0
    K = np.array([[f, 0, 540.0], [0, f, 960.0], [0, 0, 1]])
    pos, target = np.array([2.0, -4.0, 4.5]), np.array([4.5, 9.0, 0.0])
    fwd = (target - pos) / np.linalg.norm(target - pos)
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right)
    down = np.cross(fwd, right)
    Rm = np.array([right, down, fwd])
    return K, Rm, -Rm @ pos


def project3d(X):
    """Pontos 3D (x, y, altura) em metros -> pixels sem distorção."""
    K, Rm, t = camera()
    c = np.asarray(X, float) @ Rm.T + t
    u = c @ K.T
    return u[:, :2] / u[:, 2:]


def camera_homography():
    """Homografia quadra (m, plano do chão) -> imagem (px)."""
    K, Rm, t = camera()
    return K @ np.c_[Rm[:, 0], Rm[:, 1], t]


def project(Hc2i, pts):
    p = np.c_[np.asarray(pts, float), np.ones(len(pts))] @ Hc2i.T
    return p[:, :2] / p[:, 2:]


def test_lens_roundtrip():
    rng = np.random.default_rng(0)
    pts = rng.uniform([0, 0], SIZE, (500, 2))
    for lam in (-0.3, -0.2, -0.05, 0.0, 0.05):
        lens = Lens(SIZE, lam)
        back, ok = lens.distort(lens.undistort(pts))
        assert ok.all() and np.abs(back - pts).max() < 1e-8, lam


def test_lens_estimate():
    """Retas distorcidas com lam = -0.2 devem dar lam ≈ -0.2 de volta."""
    lens = Lens(SIZE, -0.2)
    lines = []
    for (x0, y0), (x1, y1) in [((-200, 500), (1300, 300)), ((-100, 650), (1250, 560))]:
        und = np.linspace((x0, y0), (x1, y1), 40)
        d, _ = lens.distort(und)
        inside = (d[:, 0] >= 0) & (d[:, 0] < SIZE[0])
        lines.append(d[inside])
    lam = Lens.estimate(lines, SIZE)
    assert abs(lam - (-0.2)) < 0.005, lam


def test_dlt_points_line_vp():
    """3 cantos + 1 ponto da lateral direita + ponto de fuga recuperam H exatamente
    (é a situação da câmera B: rede_dir fora da imagem)."""
    Hc2i = camera_homography()
    pts = {(0, L / 2): None, (0, L): None, (W, L): None}
    points = [(project(Hc2i, [c])[0], c) for c in pts]
    line_pts = [(project(Hc2i, [(W, 13.0)])[0], 0, W)]
    vp = Hc2i @ np.array([1.0, 0.0, 0.0])                # imagem do ponto no infinito em x
    H = fit_homography(points, line_pts, vp=vp)
    grid = np.array([(x, y) for x in np.linspace(0, W, 5) for y in np.linspace(0, L, 9)])
    img = project(Hc2i, grid)
    back = project(H, img)
    assert np.abs(back - grid).max() < 1e-6, np.abs(back - grid).max()


def test_court_with_lens():
    """Court completo: faixas curvas pela lente + pontos -> to_court/to_image consistentes."""
    Hc2i = camera_homography()
    lens = Lens(SIZE, -0.2)

    def img(c):                                          # quadra -> pixel com distorção
        return lens.distort(project(Hc2i, [c]))[0][0].tolist()

    # faixas da rede: retas a 2,4 m e 1,4 m de altura (paralelas à direção x)
    bands = {}
    for name, z in (("topo", 2.4), ("baixo", 1.4)):
        X = np.c_[np.linspace(-0.5, W + 0.5, 30), np.full(30, L / 2), np.full(30, z)]
        d, _ = lens.distort(project3d(X))
        bands[name] = d[(d[:, 0] >= 0) & (d[:, 0] < SIZE[0])].tolist()
    cfg = {"frame_size": list(SIZE), "court_size_m": [W, L], "net_bands": bands,
           "points_img": {"rede_esq": img((0, L / 2)), "fundo_longe_esq": img((0, L)),
                          "fundo_longe_dir": img((W, L))},
           "line_points": {"lateral_dir": img((W, 12.5))}}
    court = Court(cfg)
    assert abs(court.lens.lam + 0.2) < 0.01, court.lens.lam
    for c in [(1.0, 2.0), (6.5, 5.0), (4.0, 12.0)]:
        x, y = court.to_court(img(c))
        assert np.hypot(x - c[0], y - c[1]) < 0.05, (c, x, y)


def test_four_points_unchanged():
    """Sem faixas nem linhas, Court continua igual à homografia de 4 pontos."""
    Hc2i = camera_homography()
    corners = [(0, L / 2), (W, L / 2), (0, L), (W, L)]
    names = ["rede_esq", "rede_dir", "fundo_longe_esq", "fundo_longe_dir"]
    pts = project(Hc2i, corners)
    court = Court({"frame_size": list(SIZE), "court_size_m": [W, L],
                   "points_img": dict(zip(names, pts.tolist()))})
    ref = np.linalg.inv(Hc2i)                            # imagem -> quadra verdadeira
    assert court.lens.lam == 0 and court.vp is None
    for p in [(500, 1200), (100, 800)]:
        a = np.array(court.to_court(p))
        b = project(ref, [p])[0]
        assert np.abs(a - b).max() < 1e-6, (a, b)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"{name}: OK")
