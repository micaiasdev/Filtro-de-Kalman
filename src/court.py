"""Geometria da quadra: lente, homografia imagem -> chão e máscara da imagem.

Sistema de coordenadas da quadra (metros), visto de cima:
    x: largura, 0 = linha lateral esquerda (vista da câmera), W = direita
    y: comprimento, 0 = linha de fundo do lado da câmera, L = fundo oposto
    A rede fica em y = L/2.

A homografia só vale para pontos NO CHÃO. Por isso ela é usada apenas no
instante em que a bola toca a areia (pouso), nunca com a bola no ar.

Calibração (ver calibrate.py) usa três tipos de informação marcada na imagem:
    1. faixas da rede (retas): dão a distorção da lente e o ponto de fuga da
       direção da rede (paralela às linhas de fundo);
    2. pontos de referência com coordenadas conhecidas (ex.: canto da quadra);
    3. um ponto QUALQUER de uma linha da quadra (ex.: lateral direita, x = W),
       útil quando o canto daquela linha não aparece.
"""
import json

import cv2
import numpy as np

# Pontos de referência com coordenadas conhecidas:
# (nome, descrição para a tela, função que dá (x, y) na quadra a partir de W, L)
REFERENCE_POINTS = [
    ("rede_esq", "chao sob a REDE na linha lateral ESQUERDA", lambda W, L: (0.0, L / 2)),
    ("rede_dir", "chao sob a REDE na linha lateral DIREITA", lambda W, L: (W, L / 2)),
    ("fundo_longe_esq", "canto do FUNDO OPOSTO, ESQUERDA", lambda W, L: (0.0, L)),
    ("fundo_longe_dir", "canto do FUNDO OPOSTO, DIREITA", lambda W, L: (W, L)),
    ("fundo_perto_esq", "canto do fundo PERTO, ESQUERDA", lambda W, L: (0.0, 0.0)),
    ("fundo_perto_dir", "canto do fundo PERTO, DIREITA", lambda W, L: (W, 0.0)),
]

# Linhas da quadra das quais basta UM ponto qualquer (1 equação cada):
# (nome, descrição, eixo fixo (0 = x, 1 = y), função que dá o valor a partir de W, L)
REFERENCE_LINES = [
    ("lateral_esq", "um ponto QUALQUER da linha lateral ESQUERDA", 0, lambda W, L: 0.0),
    ("lateral_dir", "um ponto QUALQUER da linha lateral DIREITA", 0, lambda W, L: W),
    ("fundo_longe", "um ponto QUALQUER da linha de FUNDO OPOSTO", 1, lambda W, L: L),
    ("fundo_perto", "um ponto QUALQUER da linha de fundo PERTO", 1, lambda W, L: 0.0),
]

# Faixas da rede: retas no mundo, paralelas às linhas de fundo (direção x).
NET_BANDS = [
    ("topo", "FAIXA DE CIMA da rede"),
    ("baixo", "FAIXA DE BAIXO da rede"),
]

# Faixas com logotipos/data do "beach replay", em fração da imagem (x0, y0, x1, y1).
DEFAULT_OVERLAYS = [
    (0.0, 0.0, 1.0, 0.08),     # topo: beach replay / Ibiza
    (0.0, 0.83, 1.0, 1.0),     # base: patrocinadores
    (0.0, 0.0, 0.07, 0.20),    # data/hora na lateral esquerda (câmera B)
]


def _homog(pts):
    pts = np.asarray(pts, float).reshape(-1, 2)
    return np.c_[pts, np.ones(len(pts))]


def fit_line(pts):
    """Reta (a, b, c) com a² + b² = 1 por mínimos quadrados totais."""
    pts = np.asarray(pts, float)
    m = pts.mean(0)
    n = np.linalg.svd(pts - m)[2][-1]
    return np.r_[n, -n @ m]


class Lens:
    """Distorção radial da lente, modelo de divisão de um parâmetro (Fitzgibbon):

        p_sem = c + (p_img - c) / (1 + lam * r²),   r = |p_img - c| / R

    c = centro da imagem e R = meia diagonal (r = 1 no canto). lam < 0 é a
    distorção "barril" das câmeras grande-angulares: as retas curvam para fora.
    lam = 0 não muda nada.
    """

    def __init__(self, size, lam=0.0):
        w, h = size
        self.c = np.array([w / 2.0, h / 2.0])
        self.R = float(np.hypot(w / 2.0, h / 2.0))
        self.lam = float(lam)

    def undistort(self, pts):
        """Pixels da imagem -> pixels sem distorção (retas ficam retas)."""
        d = (np.asarray(pts, float).reshape(-1, 2) - self.c) / self.R
        return self.c + self.R * d / (1 + self.lam * (d ** 2).sum(1))[:, None]

    def distort(self, pts):
        """Pixels sem distorção -> pixels da imagem. Retorna (pontos, válidos).

        Inverte o modelo resolvendo lam*ru*rd² - rd + ru = 0 para rd.
        """
        d = (np.asarray(pts, float).reshape(-1, 2) - self.c) / self.R
        ru = np.hypot(d[:, 0], d[:, 1])
        if self.lam == 0:
            return self.c + self.R * d, np.ones(len(d), bool)
        disc = 1 - 4 * self.lam * ru ** 2
        valid = disc >= 0                       # sempre verdadeiro para lam < 0
        with np.errstate(divide="ignore", invalid="ignore"):
            rd = (1 - np.sqrt(np.maximum(disc, 0))) / (2 * self.lam * ru)
            k = np.where(ru > 1e-12, rd / ru, 1.0)
        return self.c + self.R * d * k[:, None], valid

    @staticmethod
    def estimate(lines, size, lo=-0.6, hi=0.3):
        """Método das retas de prumo (plumb-line): escolhe lam que deixa as
        retas marcadas o mais retas possível depois de corrigidas.

        Custo de cada reta = (menor / maior valor singular)², que não depende
        da escala (a correção "estica" a imagem e isso não pode ser premiado).
        """
        lines = [np.asarray(l, float) for l in lines if len(l) >= 3]
        if not lines:
            return 0.0

        def cost(lam):
            lens, total = Lens(size, lam), 0.0
            for l in lines:
                u = lens.undistort(l)
                s = np.linalg.svd(u - u.mean(0), compute_uv=False)
                total += (s[-1] / s[0]) ** 2
            return total

        grid = np.linspace(lo, hi, 181)
        best = grid[int(np.argmin([cost(g) for g in grid]))]
        step = grid[1] - grid[0]
        fine = np.linspace(best - step, best + step, 41)
        return float(fine[int(np.argmin([cost(g) for g in fine]))])


def fit_homography(points, line_pts=(), vp=None):
    """Homografia imagem (px sem distorção) -> quadra (m) pelo DLT normalizado,
    aceitando três tipos de restrição, todas lineares nos 9 elementos de H:

        points    [(p, (X, Y))]     ponto com coordenadas conhecidas: 2 equações
        line_pts  [(p, eixo, v)]    ponto na linha x = v (eixo 0) ou y = v (eixo 1): 1 equação
        vp        ponto de fuga (homogêneo) da direção x da quadra: H vp ∝ (1, 0, 0),
                  ou seja, linhas 2 e 3 de H zeram vp: 2 equações

    São necessárias pelo menos 8 equações independentes.
    """
    img = [p for p, _ in points] + [p for p, _, _ in line_pts]
    img = np.asarray(img, float).reshape(-1, 2)
    m = img.mean(0)
    s = np.sqrt(2) / np.mean(np.linalg.norm(img - m, axis=1))
    Ti = np.array([[s, 0, -s * m[0]], [0, s, -s * m[1]], [0, 0, 1.0]])
    crt = np.asarray([c for _, c in points], float).reshape(-1, 2)
    cm = crt.mean(0) if len(crt) else np.zeros(2)
    cs = 1.0 / max(np.abs(crt - cm).max(), 1e-9) if len(crt) else 1.0
    Tc = np.array([[cs, 0, -cs * cm[0]], [0, cs, -cs * cm[1]], [0, 0, 1.0]])

    rows, z = [], np.zeros(3)
    for p, (X, Y) in points:
        q = Ti @ np.r_[p, 1.0]
        X, Y = cs * (X - cm[0]), cs * (Y - cm[1])
        rows += [np.r_[q, z, -X * q], np.r_[z, q, -Y * q]]
    for p, axis, v in line_pts:
        q = Ti @ np.r_[p, 1.0]
        v = cs * (v - cm[axis])
        rows.append(np.r_[q, z, -v * q] if axis == 0 else np.r_[z, q, -v * q])
    if vp is not None:
        q = Ti @ np.asarray(vp, float)
        q = q / np.linalg.norm(q)
        rows += [np.r_[z, q, z], np.r_[z, z, q]]
    A = np.array([r / np.linalg.norm(r) for r in rows])
    Hn = np.linalg.svd(A)[2][-1].reshape(3, 3)
    H = np.linalg.inv(Tc) @ Hn @ Ti
    return H / np.linalg.norm(H)


class Court:
    def __init__(self, cfg):
        self.cfg = cfg
        self.W, self.L = cfg["court_size_m"]
        self.frame_size = tuple(cfg["frame_size"])            # (largura, altura) original
        self.overlays = cfg.get("overlays", DEFAULT_OVERLAYS)

        bands = [b for b in cfg.get("net_bands", {}).values() if len(b) >= 3]
        self.lens = Lens(self.frame_size, Lens.estimate(bands, self.frame_size))
        self.vp = None                                         # ponto de fuga da direção x
        if len(bands) >= 2:
            l1, l2 = (fit_line(self.lens.undistort(b)) for b in bands[:2])
            self.vp = np.cross(l1, l2)

        self.H = None                                          # imagem sem distorção -> quadra (m)
        self.Hinv = None                                       # quadra (m) -> imagem sem distorção
        points, line_pts = self._constraints()
        if self.n_equations() >= 8:
            self.H = fit_homography(points, line_pts, vp=self.vp)
            # A homografia vale a menos de um fator de escala, inclusive o SINAL.
            # Fixamos o sinal para que w > 0 nos pontos marcados (que estão
            # visíveis, portanto na frente da câmera).
            p0 = (points or line_pts)[0][0]
            if (self.H @ np.r_[p0, 1.0])[2] < 0:
                self.H = -self.H
            self.Hinv = np.linalg.inv(self.H)

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f))

    def _constraints(self):
        """Pontos marcados, já sem distorção, no formato de fit_homography."""
        und = lambda p: self.lens.undistort([p])[0]
        marked = self.cfg.get("points_img", {})
        points = [(und(marked[n]), fn(self.W, self.L)) for n, _, fn in REFERENCE_POINTS if n in marked]
        lpts = self.cfg.get("line_points", {})
        line_pts = [(und(lpts[n]), ax, fn(self.W, self.L)) for n, _, ax, fn in REFERENCE_LINES if n in lpts]
        return points, line_pts

    def n_equations(self):
        points, line_pts = self._constraints()
        return 2 * len(points) + len(line_pts) + (2 if self.vp is not None else 0)

    # --------------------------------------------------------------- máscara
    def mask(self, size):
        """Máscara (uint8, 255 = usar) do tamanho de trabalho size=(w, h), sem os logos."""
        w, h = size
        m = np.full((h, w), 255, np.uint8)
        for x0, y0, x1, y1 in self.overlays:
            m[int(y0 * h):int(np.ceil(y1 * h)), int(x0 * w):int(np.ceil(x1 * w))] = 0
        return m

    # ------------------------------------------------------------ homografia
    def to_court(self, pt, scale=1.0):
        """Ponto na imagem de trabalho -> (x, y) em metros na quadra.
        scale = largura_trabalho / largura_original."""
        if self.H is None:
            return None
        u = self.lens.undistort([(pt[0] / scale, pt[1] / scale)])[0]
        q = self.H @ np.r_[u, 1.0]
        return float(q[0] / q[2]), float(q[1] / q[2])

    def to_image_undistorted(self, pts_m):
        """Pontos da quadra (metros) -> pixels SEM distorção. Retorna (pontos, válidos);
        inválidos são os que ficam atrás da câmera (w <= 0)."""
        p = _homog(pts_m) @ self.Hinv.T
        valid = p[:, 2] > 1e-12
        return p[:, :2] / np.where(valid, p[:, 2], 1.0)[:, None], valid

    def to_image(self, pts_m, scale=1.0):
        """Pontos da quadra (metros) -> pixels na imagem de trabalho (com a
        distorção da lente). Retorna (pontos, válidos)."""
        u, ok1 = self.to_image_undistorted(pts_m)
        xy, ok2 = self.lens.distort(u)
        return xy * scale, ok1 & ok2

    def estimate_missing(self):
        """Pontos de referência NÃO marcados, deduzidos pela homografia e pelas
        medidas padrão da quadra (W x L). Ex.: os cantos do fundo perto da
        câmera, que ficam fora da imagem.

        Retorna {nome: {"xy": [x, y] em px originais (ou None se atrás da
        câmera), "na_imagem": bool}}. Fora da imagem a posição é extrapolada
        pelo modelo da lente e serve só de referência.
        """
        if self.H is None:
            return {}
        w, h = self.frame_size
        marked = self.cfg.get("points_img", {})
        out = {}
        for name, _, fn in REFERENCE_POINTS:
            if name in marked:
                continue
            (x, y), ok = (v[0] for v in self.to_image([fn(self.W, self.L)]))
            out[name] = {"xy": [round(float(x), 1), round(float(y), 1)] if ok else None,
                         "na_imagem": bool(ok and 0 <= x < w and 0 <= y < h)}
        return out

    def classify_landing(self, xy_m, margin=0.0):
        """Decide o pouso: de que lado da rede e se foi dentro ou fora."""
        x, y = xy_m
        side = "perto" if y < self.L / 2 else "longe"
        inside = (-margin <= x <= self.W + margin) and (-margin <= y <= self.L + margin)
        return side, inside

    def lines_m(self):
        """Segmentos (em metros) das linhas da quadra e da rede."""
        W, L = self.W, self.L
        return [((0, 0), (W, 0)), ((W, 0), (W, L)), ((W, L), (0, L)), ((0, L), (0, 0)),
                ((0, L / 2), (W, L / 2))]

    def draw(self, img, scale=1.0, color=(0, 255, 255)):
        """Desenha as linhas da quadra (projetadas e com a curvatura da lente) sobre img."""
        if self.H is None:
            return img
        for a, b in self.lines_m():
            pts, valid = self.to_image(np.linspace(a, b, 60), scale)
            pts = pts[valid].astype(np.int32)
            if len(pts) >= 2:
                cv2.polylines(img, [pts], False, color, 1, cv2.LINE_AA)
        return img
