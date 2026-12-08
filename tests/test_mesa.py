"""Testa as partes sem GUI do src/mesa.py (escala dos cliques e o JSON).

A parte interativa (janela + cliques) não roda aqui: é a Pessoa B quem marca os pontos.

Uso:  python tests/test_mesa.py
"""
import os
import sys
import tempfile

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import mesa  # noqa: E402


def test_fit_scale():
    assert abs(mesa.fit_scale(1920, 1080, 1400) - 1400 / 1920) < 1e-12
    assert mesa.fit_scale(800, 600, 1400) == 1.0            # nunca aumenta
    assert mesa.fit_scale(1400, 800, 1400) == 1.0


def test_ida_e_volta_da_escala():
    scale = 1400 / 1920
    for x, y in [(0, 0), (1919.6, 1079.4), (960.3, 540.7)]:
        dx, dy = mesa.to_display(x, y, scale)
        ox, oy = mesa.to_original(dx, dy, scale)
        assert abs(ox - x) < 1.0 / scale and abs(oy - y) < 1.0 / scale, (x, y, ox, oy)


def test_missing_points():
    cheios = {lab: [0, 0] for lab, _ in mesa.LABELS}
    assert mesa.missing_points(cheios) == []
    parciais = {lab: [0, 0] for lab, _ in mesa.LABELS[:3]}
    assert mesa.missing_points(parciais) == [lab for lab, _ in mesa.LABELS[3:]]


def test_salvar_e_carregar():
    data = dict(source="clipe.MOV", frame=10, width=1920, height=1080,
                points={lab: [100.5, 200.25] for lab, _ in mesa.LABELS},
                corners_order=mesa.CORNERS, table_m=list(mesa.TABLE_M),
                net_height_m=mesa.NET_HEIGHT_M)
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "mesa.json")
        mesa.save_mesa(path, data)
        lido = mesa.load_mesa(path)
    assert lido == data, lido


def test_read_frame_de_imagem():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "quadro.png")
        img = np.zeros((120, 200, 3), np.uint8)
        cv2.imwrite(path, img)
        lido = mesa.read_frame(path, 0)
    assert lido.shape == (120, 200, 3), lido.shape


if __name__ == "__main__":
    test_fit_scale()
    test_ida_e_volta_da_escala()
    test_missing_points()
    test_salvar_e_carregar()
    test_read_frame_de_imagem()
    print("mesa: OK")
