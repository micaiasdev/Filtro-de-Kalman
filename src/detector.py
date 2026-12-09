"""Detector da bola de ping-pong (o "sensor" do filtro de Kalman).

A bola é LARANJA, então a separação é feita pela cor, no espaço HSV
(Opção 01 do trabalho):

    1. segmentação HSV com a faixa medida no clipe V01:
       bola H 16-20, S ~200-255 | pele H 9-15 | presilha da rede H 5-7 |
       parede bege H 15, S ~120 (fica de fora com S >= 150)
    2. remoção do laranja FIXO da cena, aprendido nos quadros do início de cada
       clipe (um objeto parado com a cor da bola; nos nossos clipes, só pegou a
       própria bola parada antes do lance, e no V04 saiu vazio)
    3. fechamento (junta a bola borrada) e abertura (tira pontinhos)
    4. componentes conectados filtrados por área e alongamento -> centroide

O detector devolve TODOS os candidatos; quem escolhe qual é a bola é o
rastreador, usando a região de busca (gating) do filtro de Kalman. Assim a
pele e a raquete, que às vezes passam na faixa de cor, são descartadas.

Os limites de área valem para a largura de processamento padrão (960 px).
"""
from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class Detection:
    x: float
    y: float
    area: float
    w: int
    h: int


class ColorBallDetector:
    def __init__(self, mask=None, lo=(16, 150, 140), hi=(24, 255, 255), min_area=6, max_area=600,
                 max_elong=3.5):
        """
        mask        imagem uint8 (255 = procurar) do tamanho de trabalho, ou None
        lo, hi      faixa HSV da bola (OpenCV: H 0-179, S e V 0-255)
        min_area, max_area  área do componente em pixels
        max_elong   maior lado / menor lado da caixa (bola borrada vira elipse)
        """
        self.mask = mask
        self.lo, self.hi = np.array(lo), np.array(hi)
        self.min_area, self.max_area, self.max_elong = min_area, max_area, max_elong
        self.static = None
        self.k_morph = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        self.k_dil = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))

    def segment(self, frame):
        """Máscara binária dos pixels com a cor da bola."""
        return cv2.inRange(cv2.cvtColor(frame, cv2.COLOR_BGR2HSV), self.lo, self.hi)

    def learn_static(self, frames):
        """Laranja presente na mediana dos primeiros quadros = objeto parado com a
        cor da bola. Essa região fica fora da busca."""
        med = np.median(np.stack(frames), axis=0).astype(np.uint8)
        self.static = cv2.dilate(self.segment(med), self.k_dil)

    def color_mask(self, frame):
        """Passos 1 e 2: a máscara HSV, só dentro da região de busca e sem o laranja fixo."""
        m = self.segment(frame)
        if self.mask is not None:
            m = cv2.bitwise_and(m, self.mask)
        if self.static is not None:
            m[self.static > 0] = 0
        return m

    def clean(self, m):
        """Passo 3: fechamento (junta a bola borrada) e abertura (tira pontinhos)."""
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, self.k_morph)
        return cv2.morphologyEx(m, cv2.MORPH_OPEN, self.k_morph)

    def components(self, m):
        """Passo 4: componentes conectados filtrados por área e alongamento -> candidatos."""
        n, _, stats, cents = cv2.connectedComponentsWithStats(m, connectivity=8)
        dets = []
        for i in range(1, n):
            x, y, w, h, area = stats[i]
            if not (self.min_area <= area <= self.max_area):
                continue
            if max(w, h) / max(1, min(w, h)) > self.max_elong:
                continue
            dets.append(Detection(float(cents[i][0]), float(cents[i][1]), float(area), int(w), int(h)))
        return dets

    def detect(self, frame):
        """Retorna (lista de Detection, máscara binária usada)."""
        m = self.clean(self.color_mask(frame))
        return self.components(m), m
