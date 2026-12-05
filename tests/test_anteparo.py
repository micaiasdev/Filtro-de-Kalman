"""Testa o anteparo virtual (--anteparo), o contorno preto na estimativa e os padrões do track.py.

Gera um vídeo sintético com uma bola laranja rolando em frente a um fundo
uniforme e executa src/track.py com e sem --anteparo, conferindo o log.csv
e a visualização gerada.

Uso:  python tests/test_anteparo.py
"""
import argparse
import csv
import os
import subprocess
import sys
import tempfile

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from track import ANTEPARO_COLOR, BLACK, ORANGE, draw, parse_anteparo, parse_args, scale_rect  # noqa: E402


def test_padroes_por_modelo():
    a = parse_args(["v.mp4"])
    assert (a.model, a.sigma_proc, a.sigma_meas, a.max_dark) == ("ca", 6000.0, 2.0, 20)
    a = parse_args(["v.mp4", "--model", "cv"])
    assert (a.sigma_proc, a.max_dark) == (800.0, 30)
    a = parse_args(["v.mp4", "--model", "cv", "--sigma-proc", "5000", "--max-dark", "40"])
    assert (a.sigma_proc, a.max_dark) == (5000.0, 40)
    # o experimentos.py passa a configuração comum e depois o que varia: vale a última ocorrência
    a = parse_args(["v.mp4", "--model", "cv", "--sigma-proc", "800", "--max-dark", "30", "--model", "ca"])
    assert (a.model, a.sigma_proc, a.max_dark) == ("ca", 800.0, 30)


def test_parse_and_scale():
    assert parse_anteparo("800, 100, 1000, 900") == (800, 100, 1000, 900)
    assert parse_anteparo("1000,900,800,100") == (800, 100, 1000, 900)
    for bad in ("1,2,3", "a,b,c,d", "100,100,100,500"):
        try:
            parse_anteparo(bad)
            raise AssertionError(f"esperava erro para {bad!r}")
        except argparse.ArgumentTypeError:
            pass
    assert scale_rect((800, 100, 1000, 900), (1920, 1080), (960, 540)) == (400, 50, 500, 450)
    assert scale_rect((2000, 100, 2200, 900), (1920, 1080), (960, 540)) is None


def test_draw_black_outline():
    frame = np.full((120, 120, 3), ORANGE, dtype=np.uint8)
    out = {"rejected": [], "gate": None, "meas": None, "pred": None,
           "est": (60.0, 60.0), "status": "medido", "dark": 0}
    draw(frame, out, [], "teste", 15)
    assert tuple(int(c) for c in frame[60, 60]) == ORANGE
    assert tuple(int(c) for c in frame[60, 65]) == BLACK


def make_synthetic_video(path, w=1920, h=1080, fps=60.0):
    orange_bgr = tuple(
        int(c) for c in cv2.cvtColor(np.uint8([[[18, 230, 230]]]), cv2.COLOR_HSV2BGR)[0, 0]
    )
    bg_bgr = (50, 40, 20)
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    assert writer.isOpened(), "não foi possível criar o vídeo sintético"
    # 30 quadros de cena vazia (para learn_static) + 120 quadros com bola movendo
    for _ in range(30):
        writer.write(np.full((h, w, 3), bg_bgr, dtype=np.uint8))
    for k in range(120):
        fr = np.full((h, w, 3), bg_bgr, dtype=np.uint8)
        cx = int(120 + k * 14)
        cv2.circle(fr, (cx, 540), 20, orange_bgr, -1)
        writer.write(fr)
    writer.release()


def read_log(csv_path):
    with open(csv_path, newline="") as f:
        return list(csv.DictReader(f))


def test_end_to_end_anteparo():
    track_py = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src", "track.py"))
    with tempfile.TemporaryDirectory() as tmp:
        vid = os.path.join(tmp, "bola.mp4")
        out_dir = os.path.join(tmp, "out")
        make_synthetic_video(vid)

        base_cmd = [sys.executable, track_py, vid, "--out", out_dir,
                    "--model", "ca", "--sigma-proc", "6000", "--max-dark", "30"]
        subprocess.run(base_cmd + ["--no-video"], check=True)
        subprocess.run(base_cmd + ["--anteparo", "840,200,1120,880"], check=True)

        rows_clean = read_log(os.path.join(out_dir, "bola_ca_6000", "log.csv"))
        rows_ant = read_log(os.path.join(out_dir, "bola_ca_6000_ant_840_200_1120_880", "log.csv"))

        assert len(rows_clean) == 150
        assert len(rows_ant) == 150

        # Sem anteparo, a bola é medida do início ao fim da passagem (após confirmação).
        clean_measured = [int(r["frame"]) for r in rows_clean if r["status"] == "medido"]
        assert len(clean_measured) > 100

        # Com anteparo (x=840..1120 em 1920 px -> ~20 quadros), entra em "no_escuro" e depois retoma.
        dark_frames = [int(r["frame"]) for r in rows_ant if r["status"] == "no_escuro"]
        assert 15 <= len(dark_frames) <= 25, f"quadros no escuro inesperados: {len(dark_frames)}"
        assert all(r["status"] != "perdido" for r in rows_ant), "não deveria perder a trilha"

        first_dark, last_dark = dark_frames[0], dark_frames[-1]
        assert any(r["status"] == "medido" and int(r["frame"]) < first_dark for r in rows_ant)
        assert any(r["status"] == "medido" and int(r["frame"]) > last_dark for r in rows_ant)

        # Vídeo gerado deve exibir o retângulo cinza do anteparo.
        cap = cv2.VideoCapture(os.path.join(out_dir, "bola_ca_6000_ant_840_200_1120_880", "video.mp4"))
        assert cap.isOpened()
        ok, frame = cap.read()
        cap.release()
        assert ok
        # Ponto dentro do anteparo (450, 150 em 960x540), longe da trajetória da bola (y=270).
        pixel = frame[150, 450]
        assert np.all(np.abs(pixel.astype(int) - np.array(ANTEPARO_COLOR)) < 10), pixel


if __name__ == "__main__":
    test_padroes_por_modelo()
    test_parse_and_scale()
    test_draw_black_outline()
    test_end_to_end_anteparo()
    print("anteparo e visualizacao: OK")
