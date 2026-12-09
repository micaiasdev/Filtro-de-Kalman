// Ciclo de vida da trilha da bola, traduzido linha a linha de src/tracker.py (mesmos nomes e constantes).
// Os candidatos chegam como [x, y, área], como no JSON dos trechos (apresentacao/dados/).
import { KalmanFilter } from "./kalman.js";

export const CHI2_99 = 9.21;      // gating: quantil 99% da qui-quadrado com 2 graus de liberdade

/** Uma hipótese de bola: um filtro de Kalman + contadores do ciclo de vida. */
export class Track {
  constructor(kf, meas) {
    this.kf = kf;
    this.meas = meas;       // último ponto do detector associado a esta trilha
    this.hits = 1;          // medições associadas
    this.dark = 0;          // quadros seguidos só com predição ("no escuro")
    this.confirmed = false;
  }
}

/**
 * Mantém uma trilha confirmada (a bola) e trilhas tentativas criadas a partir dos candidatos do detector.
 * - Tentativa vira confirmada com `confirm_hits` associações seguidas e velocidade mínima.
 * - Tentativa que perde uma medição é apagada.
 * - Confirmada sem medição segue só com a predição ("no escuro") por até `max_dark` quadros.
 * - No escuro, uma tentativa confirmada com os candidatos de fora da região de busca substitui a trilha
 *   (status "nova_trilha").
 */
export class BallTracker {
  constructor(make_kf, max_dark = 15, confirm_hits = 3, min_speed = 60.0) {
    this.make_kf = make_kf;
    this.max_dark = max_dark;
    this.confirm_hits = confirm_hits;
    this.min_speed = min_speed;            // px/s
    this.ball = null;                      // trilha confirmada
    this.tentative = [];
  }

  /** Associa os candidatos às tentativas, cria tentativas novas com os que sobraram e devolve a primeira
   *  que puder ser confirmada. O Python percorre o set de índices em ordem crescente; aqui também. */
  _grow_tentative(pts, dt) {
    const free = new Set(pts.map((_, i) => i));
    const survivors = [];
    for (const tr of this.tentative) {
      tr.kf.predict(dt);
      let melhor = null;                                  // min((d², i)) entre os de d² <= CHI2_99
      for (const i of free) {
        const d2 = tr.kf.mahalanobis2(pts[i]);
        if (d2 <= CHI2_99 && (melhor === null || d2 < melhor[0])) melhor = [d2, i];
      }
      if (melhor === null) continue;                      // tentativa sem medição morre
      const i = melhor[1];
      free.delete(i);
      tr.kf.correct(pts[i]);
      tr.meas = pts[i];
      tr.hits += 1;
      survivors.push(tr);
    }
    for (const i of free) {                               // candidato novo -> nova tentativa
      const kf = this.make_kf();
      kf.init(pts[i]);
      survivors.push(new Track(kf, pts[i]));
    }
    this.tentative = survivors;

    for (const tr of [...this.tentative].sort((a, b) => b.hits - a.hits)) {    // sort estável, como o sorted
      if (tr.hits >= this.confirm_hits && Math.hypot(...tr.kf.velocity()) >= this.min_speed) {
        tr.confirmed = true;
        this.tentative = [];
        return tr;
      }
    }
    return null;
  }

  /** Processa um quadro. Devolve o que aconteceu: status, medição, predição, estimativa, candidatos
   *  descartados, região de busca ([centro, [semi-eixos], ângulo]) e quadros no escuro. */
  step(dets, dt) {
    const out = { status: "procurando", meas: null, pred: null, est: null, rejected: [], gate: null, dark: 0 };
    const pts = dets.map((d) => [d[0], d[1]]);

    if (this.ball !== null) {
      const kf = this.ball.kf;
      out.pred = kf.predict(dt);
      out.gate = kf.gate_ellipse(CHI2_99);
      const d2 = pts.map((p) => kf.mahalanobis2(p));
      const inside = [];
      d2.forEach((v, i) => { if (v <= CHI2_99) inside.push(i); });
      out.rejected = pts.filter((_, i) => !inside.includes(i));
      if (inside.length) {                                // vizinho mais próximo no gate
        let best = inside[0];
        for (const i of inside) if (d2[i] < d2[best]) best = i;
        out.meas = this.ball.meas = pts[best];
        out.est = kf.correct(pts[best]);
        this.ball.dark = 0;
        this.ball.hits += 1;
        this.tentative = [];                              // a bola voltou: descarta as tentativas
        out.status = "medido";
        return out;
      }

      // sem medição no gate: segue só com a predição ...
      this.ball.dark += 1;
      out.est = out.pred;
      out.status = "no_escuro";
      out.dark = this.ball.dark;
      // ... mas continua procurando uma bola nova fora da região de busca
      const nova = this._grow_tentative(pts, dt);
      if (nova !== null) {
        this.ball = nova;
        Object.assign(out, { status: "nova_trilha", meas: nova.meas, est: nova.kf.position(),
                             pred: null, gate: null, rejected: [], dark: 0 });
      } else if (this.ball.dark > this.max_dark) {
        this.ball = null;
        out.status = "perdido";
        out.dark = this.max_dark + 1;
      }
      return out;
    }

    // ---- sem bola confirmada
    const nova = this._grow_tentative(pts, dt);
    if (nova !== null) {
      this.ball = nova;
      Object.assign(out, { status: "medido", meas: nova.meas, est: nova.kf.position() });
    }
    return out;
  }
}

/**
 * Roda o rastreador sobre os candidatos de cada quadro, como o rodar_rastreador() de src/experimentos.py:
 * cfg = [modelo, σd, max-dark]. Devolve a saída do step() de cada quadro.
 */
export function rodar_rastreador(cands, cfg, dt, sigma_meas = 2.0) {
  const [model, sigma_proc, max_dark] = cfg;
  const tr = new BallTracker(() => new KalmanFilter(model, sigma_proc, sigma_meas), max_dark);
  return cands.map((c) => tr.step(c, dt));
}
