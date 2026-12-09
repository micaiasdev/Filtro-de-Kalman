// Anteparo virtual e as métricas da oclusão, com as definições do experimento de oclusão (analyze() do
// src/experimentos.py). Lá, o anteparo é pintado no quadro antes do detector; aqui só há os candidatos já
// detectados, então a pintura é emulada: cada bola vira o disco de mesma área, e o candidato passa a ser a parte
// do disco que o retângulo não cobre, depois da abertura 3 × 3 do detector (src/detector.py), com a área mínima
// e o alongamento máximo dele. Importa: com a bola meio coberta, o centro visto recua, a velocidade estimada cai
// e a predição no escuro muda. Assim, os 11 anteparos da Tabela 4 dão os mesmos quadros escondidos e o mesmo
// desfecho que no Python, e o erro a menos de 1 px ou 5% (tests/test_apresentacao.py).

export const DESFECHO = {
  mesma: "mesma trilha", nova: "trilha nova", perdida: "perdida e readquirida", nao: "não reencontrou",
};
const HORIZONTE = 40;                       // quadros procurando a bola depois que ela reaparece, como lá
const MIN_AREA = 6, MAX_ELONG = 3.5;        // os do ColorBallDetector
const CRUZ = [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]];   // o elemento elíptico 3 × 3 do OpenCV

const coberto = (i, j, r) => i >= r[0] && i <= r[2] && j >= r[1] && j <= r[3];

/**
 * O candidato c = [x, y, área] com o retângulo r = [x0, y0, x1, y1] (pixels, inclusive, como o cv2.rectangle)
 * pintado por cima: c mesmo, se o retângulo não toca a bola; a parte visível, se sobra uma; null, se não sobra.
 */
export function cobrir(c, r) {
  const [x, y, area] = c;
  const raio = Math.sqrt(area / Math.PI);
  if (x + raio < r[0] - 1 || x - raio > r[2] + 1 || y + raio < r[1] - 1 || y - raio > r[3] + 1) return c;
  const disco = [];
  for (let j = Math.floor(y - raio); j <= Math.ceil(y + raio); j++) {
    for (let i = Math.floor(x - raio); i <= Math.ceil(x + raio); i++) {
      if ((i - x) ** 2 + (j - y) ** 2 <= raio * raio) disco.push([i, j]);
    }
  }
  if (!disco.some(([i, j]) => coberto(i, j, r))) return c;
  // abertura (erosão e dilatação com a cruz) da parte visível: tira as lascas finas
  const chave = (i, j) => `${i},${j}`;
  const visivel = new Set(disco.filter(([i, j]) => !coberto(i, j, r)).map(([i, j]) => chave(i, j)));
  const aberto = new Map();
  for (const [i, j] of disco) {
    if (CRUZ.every(([di, dj]) => visivel.has(chave(i + di, j + dj)))) {
      for (const [di, dj] of CRUZ) aberto.set(chave(i + di, j + dj), [i + di, j + dj]);
    }
  }
  const pts = [...aberto.values()];
  if (pts.length < MIN_AREA) return null;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  const w = Math.max(...xs) - Math.min(...xs) + 1, h = Math.max(...ys) - Math.min(...ys) + 1;
  if (Math.max(w, h) / Math.min(w, h) > MAX_ELONG) return null;
  // o centro recua o quanto o centro da parte visível se afasta do centro do disco inteiro
  const media = (v) => v.reduce((a, b) => a + b, 0) / v.length;
  const cx = media(disco.map((p) => p[0])), cy = media(disco.map((p) => p[1]));
  return [x + media(xs) - cx, y + media(ys) - cy, pts.length];
}

/** Os candidatos de cada quadro com o anteparo pintado. */
export function esconder(cands, rect) {
  return cands.map((quadro) => quadro.map((c) => cobrir(c, rect)).filter((c) => c !== null));
}

/**
 * A bola de cada quadro sem o anteparo, {x, y, dia}: o maior candidato (nos trechos do V02 e do V03 há um só por
 * quadro), com o diâmetro tirado da área; e `escondida`, se com o anteparo pintado o detector não acha nada a
 * menos de um diâmetro dela. null nos quadros sem candidato.
 */
export function referencia(cands, rect) {
  return cands.map((quadro) => {
    if (quadro.length === 0) return null;
    const c = quadro.reduce((a, b) => (b[2] > a[2] ? b : a));
    const dia = 2 * Math.sqrt(c[2] / Math.PI), v = cobrir(c, rect);
    return { x: c[0], y: c[1], dia, escondida: v === null || Math.hypot(v[0] - c[0], v[1] - c[1]) > dia };
  });
}

/**
 * Métricas da oclusão mais longa entre os quadros q0 e q1 do trecho. ref: a referencia() com o anteparo; saidas:
 * o rastreador rodado com ele; as duas a partir do quadro pre. Devolve null se o anteparo não esconde a bola.
 * desfecho é uma chave de DESFECHO; v0, o quadro em que a bola reaparece (null se não reaparece); atraso, quantos
 * quadros depois de v0 uma trilha a mede de novo.
 */
export function medirOclusao({ pre, q0, q1 }, ref, saidas) {
  const bola = (k) => ref[k - pre], s = (k) => saidas[k - pre];
  const ultimo = pre + ref.length - 1;
  // o trecho mais longo de quadros seguidos com a bola escondida
  let bloco = null, inicio = null;
  for (let k = q0; k <= q1 + 1; k++) {
    const e = k <= q1 && bola(k)?.escondida === true;
    if (e && inicio === null) inicio = k;
    if (!e && inicio !== null) {
      if (bloco === null || k - inicio > bloco[1] - bloco[0] + 1) bloco = [inicio, k - 1];
      inicio = null;
    }
  }
  if (bloco === null) return null;
  const [h0, h1] = bloco;

  const erros = [];
  let soPredicao = 0;
  for (let k = h0; k <= h1; k++) {
    const b = bola(k), est = s(k).est;
    if (est !== null) erros.push(Math.hypot(est[0] - b.x, est[1] - b.y));
    if (s(k).status === "no_escuro") soPredicao += 1;
  }
  const res = {
    h0, h1, escondidos: h1 - h0 + 1, soPredicao,
    erroMedio: erros.length ? erros.reduce((a, b) => a + b) / erros.length : null,
    erroMax: erros.length ? Math.max(...erros) : null,
    desfecho: "nao", v0: null, atraso: null,
  };
  // a bola reaparece no primeiro quadro com ela depois do bloco; o desfecho é o do primeiro quadro, desde então,
  // em que uma trilha mede a bola (a menos de um diâmetro dela)
  for (let k = h1 + 1; k < h1 + HORIZONTE && k <= ultimo; k++) {
    if (bola(k) !== null) { res.v0 = k; break; }
  }
  if (res.v0 === null) return res;
  let perdida = false;
  for (let k = h0; k < res.v0 + HORIZONTE && k <= ultimo; k++) {
    const o = s(k), b = bola(k);
    perdida ||= o.status === "perdido";
    if (k < res.v0 || b === null) continue;
    if ((o.status === "medido" || o.status === "nova_trilha") && Math.hypot(o.meas[0] - b.x, o.meas[1] - b.y) < b.dia) {
      res.desfecho = o.status === "nova_trilha" ? "nova" : perdida ? "perdida" : "mesma";
      res.atraso = k - res.v0;
      break;
    }
  }
  return res;
}
