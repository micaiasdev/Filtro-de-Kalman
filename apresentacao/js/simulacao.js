// Laboratório do slide 8: uma bola simulada, com a gravidade e a restituição medidas no V02, e o nosso filtro de
// Kalman sozinho sobre as medições. Aqui toda medição corrige, porque não há a região de busca do rastreador. O que
// se vê é só o filtro, contra a posição verdadeira, que a simulação conhece. Sem DOM: roda no navegador e no Node
// (tests/test_apresentacao.py).
import { KalmanFilter } from "./kalman.js";

// A cena, em pixels do vídeo reduzido (960 × 540), como os candidatos dos trechos. A bola é lançada da esquerda: sobe,
// cai, quica na mesa uma vez e sobe de novo. O x não acelera, e o CV e o CA o seguem igual; a velocidade horizontal só
// espalha a trajetória pela cena. O que separa os filtros é o y, com a gravidade. A oclusão fica no ápice do primeiro
// voo, e não do segundo: depois do quique, a aceleração que o CA estima leva uns 35 quadros para voltar à gravidade, e
// uma oclusão nesse intervalo mostraria só esse transitório. No primeiro voo, os três CA já a acharam no quadro 20.
export const CENA = {
  quadros: 96,           // 1,6 s a 60 fps: até pouco depois do ápice do segundo voo
  mesa: 452,             // y da mesa
  raio: 7,               // raio da bola, como no V03 (~150 px² de área)
  x0: 60, vx: 520,       // px e px/s
  h0: 30, u0: 960,       // altura sobre a mesa (px) e velocidade para cima (px/s) no lançamento
};
const SEMENTE = 7;
const CHI2_99 = 9.21;

// gerador com semente (mulberry32): o mesmo ruído e as mesmas falhas a cada rodada
function sorteador(semente) {
  let a = semente;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * A bola e o que o detector simulado mede dela. fisica: {gravidade, restituicao, fps} (dados/simulacao.json).
 *   ruido    desvio do ruído da medição, em px (o nosso detector: ~2 px)
 *   falhas   fração dos quadros em que o detector não acha a bola, sorteados
 *   oclusao  quadros seguidos com a bola escondida, em torno do ápice do primeiro voo
 * O ruído e as falhas são sorteados uma vez, com semente fixa: mudar um controle não sorteia de novo, e a
 * diferença que aparece nos gráficos vem só do controle.
 */
export function simular(fisica, { ruido = 2, falhas = 0, oclusao = 12 } = {}) {
  const { gravidade: g, restituicao: e, fps } = fisica;
  const { quadros: n, mesa, x0, vx, h0, u0 } = CENA;
  const tq = (u0 + Math.sqrt(u0 * u0 + 2 * g * h0)) / g;     // a bola chega à mesa
  const uq = e * (g * tq - u0);                                // e volta a subir: velocidade de chegada × restituição
  const voos = [[0, h0, u0], [tq, 0, uq]];                     // [início (s), altura, velocidade para cima]
  const apice = Math.round(u0 / g * fps);
  const escondida = [apice - Math.floor(oclusao / 2), apice - Math.floor(oclusao / 2) + oclusao];   // [de, até)

  const rnd = sorteador(SEMENTE);
  const normal = () => Math.sqrt(-2 * Math.log(1 - rnd())) * Math.cos(2 * Math.PI * rnd());
  const sorteio = Array.from({ length: n }, () => [normal(), normal(), rnd()]);

  const verdade = [], vel = [], medicoes = [];
  for (let k = 0; k < n; k++) {
    const t = k / fps, [t0, ha, ua] = t < tq ? voos[0] : voos[1], d = t - t0;
    const p = [x0 + vx * t, mesa - (ha + ua * d - g * d * d / 2)];
    verdade.push(p);
    vel.push([vx, -(ua - g * d)]);                             // no y da imagem, para baixo é positivo
    const [nx, ny, u] = sorteio[k];
    const sem = (k >= escondida[0] && k < escondida[1]) || u < falhas;
    medicoes.push(sem ? null : [p[0] + ruido * nx, p[1] + ruido * ny]);
  }
  return { fps, gravidade: g, n, verdade, vel, medicoes, escondida, quique: tq * fps };
}

/**
 * O filtro sobre as medições, quadro a quadro, como o rastreador faz com a bola confirmada: prevê, e corrige se há
 * medição; no escuro segue só com a predição, e com mais de max-dark quadros no escuro desiste e começa de novo na
 * medição seguinte. cfg: {modelo, sigmaD, sigmaM, maxDark}. Devolve, por quadro, os campos do rastreador (status,
 * meas, pred, est, gate, dark) e mais o ganho K da posição, a incerteza da posição (desvio, px) e a velocidade.
 */
export function filtrar(sim, { modelo, sigmaD, sigmaM, maxDark }, medicoes = sim.medicoes) {
  const dt = 1 / sim.fps;
  let kf = null, escuro = 0;
  return medicoes.map((z) => {
    const s = { status: "procurando", meas: z, pred: null, est: null, gate: null, dark: 0, K: null, sigma: null, vel: null };
    if (kf === null) {
      if (z === null) return s;
      kf = new KalmanFilter(modelo, sigmaD, sigmaM);
      kf.init(z);
      Object.assign(s, { status: "nova_trilha", est: kf.position() });
    } else {
      s.pred = kf.predict(dt);
      s.gate = kf.gate_ellipse(CHI2_99);
      if (z !== null) {
        Object.assign(s, { status: "medido", est: kf.correct(z), K: kf.K[1][1] });   // x e y têm o mesmo ganho
        escuro = 0;
      } else {
        escuro += 1;
        Object.assign(s, { status: escuro > maxDark ? "perdido" : "no_escuro", est: s.pred, dark: escuro });
      }
    }
    s.sigma = Math.sqrt(kf.S[1][1]);
    s.vel = kf.velocity();
    if (s.status === "perdido") kf = null;
    return s;
  });
}

const media = (v) => (v.length ? v.reduce((a, b) => a + b, 0) / v.length : null);

/**
 * Os números do painel, como no experimento (ii) do relatório:
 *   erroEst, erroMed  erro médio da estimativa e da medição contra a posição verdadeira (px)
 *   tremor            quanto do tremor de quadro a quadro, std(Δ²), da medição passa para a estimativa (fração).
 *                     O filtro é linear nas medições: a estimativa com ruído menos a estimativa sem ruído é só o
 *                     ruído filtrado, sem o atraso do modelo
 *   atraso            de quantos quadros atrás é a velocidade que o filtro estima, nos voos (sem ruído): a
 *                     diferença para a velocidade verdadeira, dividida pelo que a gravidade muda nela num quadro
 * saidas: filtrar() sobre as medições; limpas: filtrar() sobre a posição verdadeira, nos mesmos quadros.
 */
export function medir(sim, saidas, limpas) {
  const { verdade, vel, medicoes, fps, gravidade, quique } = sim;
  const dist = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]);
  const erroEst = media(saidas.flatMap((s, k) => (s.est ? [dist(s.est, verdade[k])] : [])));
  const erroMed = media(medicoes.flatMap((z, k) => (z ? [dist(z, verdade[k])] : [])));

  const ruidoEst = (k, a) => saidas[k].est[a] - limpas[k].est[a];
  const ruidoMed = (k, a) => medicoes[k][a] - verdade[k][a];
  const d2 = (f, k, a) => f(k + 1, a) - 2 * f(k, a) + f(k - 1, a);
  // fora dos 10 primeiros quadros de cada começo, em que o ganho ainda vem caindo do valor inicial
  let est = 0, med = 0, inicio = 0;
  for (let k = 1; k < saidas.length - 1; k++) {
    if (saidas[k - 1].status === "nova_trilha") inicio = k - 1;
    if (k - 1 < inicio + 10 || ![k - 1, k, k + 1].every((j) => saidas[j].status === "medido")) continue;
    for (const a of [0, 1]) {
      est += d2(ruidoEst, k, a) ** 2;
      med += d2(ruidoMed, k, a) ** 2;
    }
  }
  const tremor = med > 0 ? Math.sqrt(est / med) : null;

  // nos voos: longe do quique (de 2 quadros antes a 6 depois, como no relatório) e 10 quadros depois do começo
  const taus = [];
  inicio = 0;
  limpas.forEach((s, k) => {
    if (s.status === "nova_trilha") inicio = k;
    if (s.status !== "medido" || limpas[k - 1].status !== "medido" || k < inicio + 10) return;
    if (k >= quique - 2 && k < quique + 6) return;
    taus.push((vel[k][1] - s.vel[1]) / (gravidade / fps));
  });
  taus.sort((a, b) => a - b);
  const atraso = taus.length ? taus[taus.length >> 1] : null;
  return { erroEst, erroMed, tremor, atraso };
}
