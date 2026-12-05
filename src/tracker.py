"""Ciclo de vida da trilha da bola (Pessoa A).

Separa a lógica de rastreamento (quais candidatos viram a bola, quando seguir
só com a predição e quando desistir) do laço de vídeo e do desenho, que ficam
em track.py (Pessoa B). Assim cada um edita o seu arquivo.
"""
import numpy as np

CHI2_99 = 9.21          # gating: quantil 99% da qui-quadrado com 2 graus de liberdade


class Track:
    """Uma hipótese de bola: um filtro de Kalman + contadores do ciclo de vida."""

    def __init__(self, kf, meas):
        self.kf = kf
        self.meas = meas        # último ponto do detector associado a esta trilha
        self.hits = 1           # medições associadas
        self.dark = 0           # quadros seguidos só com predição ("no escuro")
        self.confirmed = False


class BallTracker:
    """Mantém uma trilha confirmada (a bola) e trilhas tentativas criadas a
    partir dos candidatos do detector.

    - Tentativa vira confirmada com `confirm_hits` associações seguidas e
      velocidade mínima (a bola em jogo se move; ruído parado não).
    - Tentativa que perde uma medição é apagada.
    - Confirmada sem medição segue só com a predição ("no escuro") por até
      `max_dark` quadros; depois disso é descartada e a busca recomeça.
    - Enquanto a confirmada está no escuro, as tentativas continuam sendo
      criadas com os candidatos de fora da região de busca. Se uma delas for
      confirmada, ela substitui a trilha no escuro (status "nova_trilha"):
      uma bola nova (outro saque, outro lugar) não espera a trilha antiga
      morrer, e um max_dark grande deixa de bloquear a aquisição.
    """

    def __init__(self, make_kf, max_dark=15, confirm_hits=3, min_speed=60.0):
        self.make_kf = make_kf
        self.max_dark = max_dark
        self.confirm_hits = confirm_hits
        self.min_speed = min_speed          # px/s
        self.ball = None                    # trilha confirmada
        self.tentative = []

    def _grow_tentative(self, pts, dt):
        """Associa os candidatos às trilhas tentativas, cria tentativas novas
        com os que sobraram e devolve a primeira que puder ser confirmada."""
        free = set(range(len(pts)))
        survivors = []
        for tr in self.tentative:
            tr.kf.predict(dt)
            cands = [(tr.kf.mahalanobis2(pts[i]), i) for i in free]
            cands = [c for c in cands if c[0] <= CHI2_99]
            if not cands:
                continue                                       # tentativa sem medição morre
            _, i = min(cands)
            free.discard(i)
            tr.kf.correct(pts[i])
            tr.meas = pts[i]
            tr.hits += 1
            survivors.append(tr)
        for i in free:                                         # candidato novo -> nova tentativa
            kf = self.make_kf()
            kf.init(pts[i])
            survivors.append(Track(kf, pts[i]))
        self.tentative = survivors

        for tr in sorted(self.tentative, key=lambda t: -t.hits):
            if tr.hits >= self.confirm_hits and np.hypot(*tr.kf.velocity()) >= self.min_speed:
                tr.confirmed = True
                self.tentative = []
                return tr
        return None

    def step(self, dets, dt):
        """Processa um quadro. Retorna um dicionário com o que aconteceu."""
        out = {"status": "procurando", "meas": None, "pred": None, "est": None,
               "rejected": [], "gate": None, "dark": 0}
        pts = [(d.x, d.y) for d in dets]

        if self.ball is not None:
            kf = self.ball.kf
            out["pred"] = kf.predict(dt)
            out["gate"] = kf.gate_ellipse(CHI2_99)
            d2 = [kf.mahalanobis2(p) for p in pts]
            inside = [i for i, v in enumerate(d2) if v <= CHI2_99]
            out["rejected"] = [pts[i] for i in range(len(pts)) if i not in inside]
            if inside:                                         # vizinho mais próximo no gate
                best = min(inside, key=lambda i: d2[i])
                out["meas"] = self.ball.meas = pts[best]
                out["est"] = kf.correct(pts[best])
                self.ball.dark = 0
                self.ball.hits += 1
                self.tentative = []                            # a bola voltou: descarta as tentativas
                out["status"] = "medido"
                return out

            # sem medição no gate: segue só com a predição ...
            self.ball.dark += 1
            out["est"] = out["pred"]
            out["status"] = "no_escuro"
            out["dark"] = self.ball.dark
            # ... mas continua procurando uma bola nova fora da região de busca
            new = self._grow_tentative(pts, dt)
            if new is not None:
                self.ball = new
                out.update(status="nova_trilha", meas=new.meas, est=new.kf.position(),
                           pred=None, gate=None, rejected=[], dark=0)
            elif self.ball.dark > self.max_dark:
                self.ball = None
                out["status"] = "perdido"
                out["dark"] = self.max_dark + 1
            return out

        # ---- sem bola confirmada
        new = self._grow_tentative(pts, dt)
        if new is not None:
            self.ball = new
            out.update(status="medido", meas=new.meas, est=new.kf.position())
        return out
