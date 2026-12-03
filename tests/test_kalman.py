"""Valida o nosso Kalman contra cv2.KalmanFilter (exigência do enunciado).

Gera uma trajetória sintética com ruído, dt variável e trechos sem medição
(oclusão), roda os dois filtros com as mesmas matrizes e compara estado e
covariância a cada passo.

Uso:  python tests/test_kalman.py
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from kalman import KalmanFilter  # noqa: E402


def run(model):
    rng = np.random.default_rng(0)
    ours = KalmanFilter(model=model, sigma_proc=400.0, sigma_meas=4.0)
    n = ours.n
    ref = cv2.KalmanFilter(n, 2, 0, cv2.CV_64F)
    ref.measurementMatrix = ours.M.copy()
    ref.measurementNoiseCov = ours.Sm.copy()

    # Trajetória parabólica (bola lançada) em pixels.
    p = np.array([50.0, 400.0]); v = np.array([250.0, -600.0]); g = np.array([0.0, 900.0])
    z0 = p + rng.normal(0, 4, 2)
    ours.init(z0)
    ref.statePost = ours.x.copy()
    ref.errorCovPost = ours.S.copy()

    worst = 0.0
    for k in range(120):
        dt = rng.choice([1, 2, 3]) / 30.0            # dt variável (quadros perdidos, webcam irregular)
        p = p + v * dt + 0.5 * g * dt * dt
        v = v + g * dt
        z = p + rng.normal(0, 4, 2)
        occluded = 40 <= k < 60                       # 20 passos sem medição

        ours.predict(dt)
        ref.transitionMatrix = ours.D(dt)
        ref.processNoiseCov = ours.Sd(dt)
        ref.predict()
        if not occluded:
            ours.correct(z)
            ref.correct(z.reshape(2, 1))
            x_ref, S_ref = ref.statePost, ref.errorCovPost
        else:
            # Sem medição: o cv2 guarda a predição em statePre/errorCovPre.
            x_ref, S_ref = ref.statePre, ref.errorCovPre

        ex = np.max(np.abs(ours.x - x_ref))
        eS = np.max(np.abs(ours.S - S_ref) / (np.abs(S_ref) + 1e-9))
        worst = max(worst, ex, eS)
        assert np.allclose(ours.x, x_ref, rtol=1e-7, atol=1e-6), (model, k, ex)
        assert np.allclose(ours.S, S_ref, rtol=1e-7, atol=1e-6), (model, k, eS)
    return worst


if __name__ == "__main__":
    for m in ("cv", "ca"):
        print(f"modelo {m}: OK, maior diferença = {run(m):.2e}")
