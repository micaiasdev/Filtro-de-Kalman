"""Filtro de Kalman implementado pela equipe (NumPy puro).

Notação da aula:
    x   vetor de estado                 Σ   covariância do estado
    D   matriz de transição (dinâmica)  Σd  covariância do ruído de processo
    M   matriz de medição               Σm  covariância do ruído de medição

Modelos disponíveis:
    "cv"  velocidade constante   x = [px, py, vx, vy]^T
    "ca"  aceleração constante   x = [px, py, vx, vy, ax, ay]^T
          (a gravidade aparece como ay aproximadamente constante)

A medição é sempre só a posição z = [px, py]^T, vinda do detector.

O intervalo de tempo dt (em segundos) é passado a cada predição porque os
vídeos têm quadros duplicados: depois de descartá-los, o tempo entre dois
quadros úteis varia (1/30 s, 2/30 s, ...). D e Σd são recalculados com o dt real.
"""
import numpy as np


class KalmanFilter:
    def __init__(self, model="cv", sigma_proc=500.0, sigma_meas=3.0,
                 sigma_vel0=300.0, sigma_acc0=1000.0):
        """
        model       "cv" ou "ca".
        sigma_proc  desvio do ruído de processo. No modelo CV é a aceleração
                    não modelada (px/s²); no CA é o "jerk" não modelado (px/s³).
                    Pequeno -> filtro "teimoso" (elefante, confia no modelo).
                    Grande  -> filtro "nervoso" (peixinho-dourado, segue a medição).
        sigma_meas  desvio do ruído do detector, em pixels (define Σm).
        sigma_vel0, sigma_acc0  incerteza inicial de velocidade/aceleração.
        """
        if model not in ("cv", "ca"):
            raise ValueError("model deve ser 'cv' ou 'ca'")
        self.model = model
        self.n = 4 if model == "cv" else 6           # dimensão do estado
        self.sigma_proc = float(sigma_proc)
        self.sigma_vel0 = float(sigma_vel0)
        self.sigma_acc0 = float(sigma_acc0)

        # M: extrai a posição do estado (medimos só px, py).
        self.M = np.zeros((2, self.n))
        self.M[0, 0] = 1.0
        self.M[1, 1] = 1.0

        # Σm: ruído do detector, independente em x e y.
        self.Sm = (float(sigma_meas) ** 2) * np.eye(2)

        self.x = None          # estado (n x 1)
        self.S = None          # covariância Σ (n x n)

    # ------------------------------------------------------------------ modelo
    def D(self, dt):
        """Matriz de transição para um passo de dt segundos."""
        D = np.eye(self.n)
        D[0, 2] = D[1, 3] = dt                       # p += v*dt
        if self.model == "ca":
            D[0, 4] = D[1, 5] = 0.5 * dt * dt        # p += a*dt²/2
            D[2, 4] = D[3, 5] = dt                   # v += a*dt
        return D

    def Sd(self, dt):
        """Σd = G (σ² I) G^T.

        Supõe que, durante dt, age uma perturbação constante e aleatória na
        derivada mais alta do modelo (aceleração no CV, jerk no CA). G diz como
        essa perturbação se espalha pelo estado.
        """
        G = np.zeros((self.n, 2))
        if self.model == "cv":
            G[0, 0] = G[1, 1] = 0.5 * dt * dt
            G[2, 0] = G[3, 1] = dt
        else:
            G[0, 0] = G[1, 1] = dt ** 3 / 6.0
            G[2, 0] = G[3, 1] = 0.5 * dt * dt
            G[4, 0] = G[5, 1] = dt
        return (self.sigma_proc ** 2) * (G @ G.T)

    # ---------------------------------------------------------------- execução
    def init(self, z, v0=None):
        """Inicializa o estado com a primeira medição z = (px, py)."""
        self.x = np.zeros((self.n, 1))
        self.x[0, 0], self.x[1, 0] = z
        if v0 is not None:
            self.x[2, 0], self.x[3, 0] = v0
        var = [self.Sm[0, 0], self.Sm[1, 1], self.sigma_vel0 ** 2, self.sigma_vel0 ** 2]
        if self.model == "ca":
            var += [self.sigma_acc0 ** 2] * 2
        self.S = np.diag(var)

    def predict(self, dt):
        """Etapa de predição: x⁻ = D x ; Σ⁻ = D Σ D^T + Σd."""
        D = self.D(dt)
        self.x = D @ self.x
        self.S = D @ self.S @ D.T + self.Sd(dt)
        return self.position()

    def innovation(self, z):
        """Inovação r = z - M x⁻ e sua covariância Σr = M Σ⁻ M^T + Σm."""
        z = np.asarray(z, dtype=float).reshape(2, 1)
        r = z - self.M @ self.x
        Sr = self.M @ self.S @ self.M.T + self.Sm
        return r, Sr

    def mahalanobis2(self, z):
        """Distância de Mahalanobis² da medição z à predição (usada no gating)."""
        r, Sr = self.innovation(z)
        return (r.T @ np.linalg.solve(Sr, r)).item()

    def correct(self, z):
        """Etapa de correção:
            K  = Σ⁻ M^T (M Σ⁻ M^T + Σm)^-1     (ganho de Kalman)
            x  = x⁻ + K (z - M x⁻)
            Σ  = (I - K M) Σ⁻
        """
        r, Sr = self.innovation(z)
        K = self.S @ self.M.T @ np.linalg.inv(Sr)
        self.x = self.x + K @ r
        self.S = (np.eye(self.n) - K @ self.M) @ self.S
        return self.position()

    # ------------------------------------------------------------- utilidades
    def position(self):
        return float(self.x[0, 0]), float(self.x[1, 0])

    def velocity(self):
        return float(self.x[2, 0]), float(self.x[3, 0])

    def predict_ahead(self, dt):
        """Posição prevista daqui a dt segundos, sem alterar o filtro."""
        x = self.D(dt) @ self.x
        return float(x[0, 0]), float(x[1, 0])

    def gate_ellipse(self, chi2=9.21):
        """Elipse da região de busca: {z : (z - Mx)^T Σr^-1 (z - Mx) <= chi2}.

        chi2 = 9.21 é o quantil de 99% da qui-quadrado com 2 graus de
        liberdade: uma medição verdadeira cai dentro da elipse 99% das vezes.
        Retorna (centro, (semi-eixo1, semi-eixo2), ângulo em graus), no formato
        de cv2.ellipse. Quanto mais tempo sem medição, maior Σ⁻ e maior a elipse.
        """
        Sr = self.M @ self.S @ self.M.T + self.Sm
        vals, vecs = np.linalg.eigh(Sr)
        axes = np.sqrt(np.maximum(vals, 0) * chi2)
        angle = np.degrees(np.arctan2(vecs[1, 1], vecs[0, 1]))
        return self.position(), (float(axes[1]), float(axes[0])), float(angle)
