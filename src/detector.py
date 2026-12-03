"""Detector da bola (o "sensor" do filtro de Kalman) e filtro de quadros duplicados.

A areia destes vídeos é quase branca (saturação mediana ~11), então cor sozinha
não separa a bola do fundo. O detector usa principalmente MOVIMENTO:

    1. subtração de fundo (MOG2) -> máscara do que se moveu
    2. remoção das faixas de logotipo (máscara da quadra)
    3. abertura (tira ruído de compressão e grãos de areia) e fechamento
       (fecha buracos da bola borrada)
    4. componentes conectados -> candidatos filtrados por área, alongamento e
       preenchimento (jogadores são grandes demais, ruído é pequeno demais)
    5. teste de cor no espaço HSV: a bola tem um núcleo BRANCO, mais claro que
       a areia (V alto) e sem cor (S baixo). Areia levantada é escura demais e
       camisetas coloridas são saturadas demais.

O detector devolve TODOS os candidatos; quem escolhe qual é a bola é o
rastreador, usando a região de busca (gating) do filtro de Kalman.
"""
from dataclasses import dataclass

import cv2
import numpy as np


class FrameDeduplicator:
    """Detecta quadros repetidos (o vídeo tem ~16 quadros reais por segundo
    gravados a 30 fps; quase metade é cópia do anterior).

    Um quadro duplicado não traz medição nova. Se fosse usado, o filtro
    "aprenderia" que a bola parou. Por isso ele é descartado, e o próximo
    quadro novo entra com dt maior.
    """

    def __init__(self, threshold=0.5):
        self.threshold = threshold        # diferença média (níveis de cinza)
        self.prev = None

    def is_duplicate(self, frame):
        g = cv2.cvtColor(cv2.resize(frame, (90, 160)), cv2.COLOR_BGR2GRAY).astype(np.int16)
        dup = self.prev is not None and float(np.abs(g - self.prev).mean()) < self.threshold
        if not dup:
            self.prev = g
        return dup


@dataclass
class Detection:
    x: float
    y: float
    area: float
    w: int
    h: int


class BallDetector:
    def __init__(self, mask, min_area=10, max_area=500, max_elong=4.0, min_fill=0.35,
                 min_v90=215, max_s50=50, history=300, var_threshold=24):
        self.mask = mask
        self.min_area, self.max_area = min_area, max_area
        self.max_elong = max_elong            # bola borrada vira elipse, não linha
        self.min_fill = min_fill              # área / área da caixa
        self.min_v90 = min_v90                # percentil 90 do brilho V do componente
        self.max_s50 = max_s50                # mediana da saturação S do componente
        self.bg = cv2.createBackgroundSubtractorMOG2(history=history,
                                                     varThreshold=var_threshold,
                                                     detectShadows=False)
        self.k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        self.k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

    def detect(self, frame):
        """Retorna (lista de Detection, máscara binária usada)."""
        fg = self.bg.apply(frame)
        fg = cv2.bitwise_and(fg, self.mask)
        fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, self.k_open)
        fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, self.k_close)

        n, labels, stats, cents = cv2.connectedComponentsWithStats(fg, connectivity=8)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        dets = []
        for i in range(1, n):
            x, y, w, h, area = stats[i]
            if not (self.min_area <= area <= self.max_area):
                continue
            if max(w, h) / max(1, min(w, h)) > self.max_elong:
                continue
            if area / float(w * h) < self.min_fill:
                continue
            pix = hsv[y:y + h, x:x + w][labels[y:y + h, x:x + w] == i]
            if np.percentile(pix[:, 2], 90) < self.min_v90 or np.median(pix[:, 1]) > self.max_s50:
                continue
            dets.append(Detection(float(cents[i][0]), float(cents[i][1]), float(area), int(w), int(h)))
        return dets, fg
