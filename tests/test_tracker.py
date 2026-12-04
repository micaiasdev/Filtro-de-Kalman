"""Testa o ciclo de vida da trilha (src/tracker.py) com detecções sintéticas.

Uso:  python tests/test_tracker.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from detector import Detection  # noqa: E402
from kalman import KalmanFilter  # noqa: E402
from tracker import BallTracker  # noqa: E402

DT = 1 / 60


def det(x, y):
    return Detection(x, y, 50.0, 8, 8)


def make(max_dark):
    return BallTracker(lambda: KalmanFilter("cv", 800.0, 2.0), max_dark=max_dark)


def confirm_ball_a(tr, frames=20):
    """Bola A rola para a direita a 300 px/s até ser confirmada."""
    for k in range(frames):
        out = tr.step([det(100 + 300 * k * DT, 300)], DT)
    assert out["status"] == "medido" and tr.ball is not None
    return frames


def test_bola_nova_durante_o_escuro():
    """A some; B aparece longe, em movimento. B deve virar a bola em poucos
    quadros, sem esperar os 60 quadros de max_dark da trilha de A."""
    tr = make(max_dark=60)
    confirm_ball_a(tr)
    status = []
    for k in range(10):
        out = tr.step([det(700 - 300 * k * DT, 100)], DT)
        status.append(out["status"])
    assert "nova_trilha" in status, status
    i = status.index("nova_trilha")
    assert i <= 3, status                                  # 3 medições confirmam a trilha nova
    assert all(s == "medido" for s in status[i + 1:]), status
    x, y = tr.ball.kf.position()
    assert abs(x - (700 - 300 * 9 * DT)) < 5 and abs(y - 100) < 5


def test_mesma_bola_volta_depois_do_escuro():
    """A some por 10 quadros e volta onde a predição esperava: continua a
    mesma trilha (medido), sem criar trilha nova."""
    tr = make(max_dark=40)
    n = confirm_ball_a(tr)
    ball = tr.ball
    for k in range(n, n + 10):
        assert tr.step([], DT)["status"] == "no_escuro"
    for k in range(n + 10, n + 15):
        out = tr.step([det(100 + 300 * k * DT, 300)], DT)
        assert out["status"] == "medido", out["status"]
    assert tr.ball is ball


def test_confirmacao_registra_o_ponto_medido():
    """No quadro em que uma trilha é confirmada ("medido" depois de procurar, ou
    "nova_trilha"), 'meas' é o ponto do detector, não a estimativa do filtro."""
    tr = make(max_dark=60)
    for k in range(20):
        p = (100 + 300 * k * DT, 300)
        out = tr.step([det(*p)], DT)
        if out["status"] == "medido":
            break
    assert out["meas"] == p and out["est"] != p, out
    for k in range(10):
        p = (700 - 300 * k * DT, 100)
        out = tr.step([det(*p)], DT)
        if out["status"] == "nova_trilha":
            break
    assert out["status"] == "nova_trilha" and out["meas"] == p and out["est"] != p, out


def test_laranja_parado_nao_substitui():
    """Uma mancha laranja PARADA fora da região de busca não substitui a bola
    no escuro (a confirmação exige movimento)."""
    tr = make(max_dark=30)
    confirm_ball_a(tr)
    ball = tr.ball
    statuses = [tr.step([det(800, 50)], DT)["status"] for _ in range(31)]
    assert "nova_trilha" not in statuses
    assert statuses[:30] == ["no_escuro"] * 30 and statuses[30] == "perdido"
    assert tr.ball is None and ball is not None


if __name__ == "__main__":
    test_bola_nova_durante_o_escuro()
    test_mesma_bola_volta_depois_do_escuro()
    test_confirmacao_registra_o_ponto_medido()
    test_laranja_parado_nao_substitui()
    print("tracker: OK")
