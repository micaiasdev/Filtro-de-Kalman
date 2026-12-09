// Filtro de Kalman da dupla, traduzido linha a linha de src/kalman.py para rodar no navegador: os mesmos
// nomes, as mesmas constantes e as contas na mesma ordem. tests/test_apresentacao.py confere que este arquivo
// e o tracker.js dão o mesmo resultado que o Python, quadro a quadro.
//
// Notação da aula:
//   x   vetor de estado                 S (Σ)   covariância do estado
//   D   matriz de transição (dinâmica)  Sd (Σd) covariância do ruído de processo
//   M   matriz de medição               Sm (Σm) covariância do ruído de medição
// Modelos: "cv" x = [px, py, vx, vy]; "ca" x = [px, py, vx, vy, ax, ay]. Mede-se só a posição.

// ------------------------------------------------------------------ matrizes pequenas (arrays de linhas)
const zeros = (r, c) => Array.from({ length: r }, () => new Array(c).fill(0));

function eye(n) {
  const I = zeros(n, n);
  for (let i = 0; i < n; i++) I[i][i] = 1;
  return I;
}

const T = (A) => A[0].map((_, j) => A.map((linha) => linha[j]));
const add = (A, B) => A.map((linha, i) => linha.map((v, j) => v + B[i][j]));
const sub = (A, B) => A.map((linha, i) => linha.map((v, j) => v - B[i][j]));
const scale = (A, s) => A.map((linha) => linha.map((v) => s * v));

function mul(A, B) {
  const n = A.length, m = B[0].length, p = B.length;
  const C = zeros(n, m);
  for (let i = 0; i < n; i++) {
    for (let j = 0; j < m; j++) {
      let s = 0;
      for (let k = 0; k < p; k++) s += A[i][k] * B[k][j];
      C[i][j] = s;
    }
  }
  return C;
}

function inv2(A) {
  const [[a, b], [c, d]] = A;
  const det = a * d - b * c;
  return [[d / det, -b / det], [-c / det, a / det]];
}

// Autovalores (em ordem crescente) e autovetores (nas colunas) de uma 2 × 2 simétrica, como o np.linalg.eigh.
function eigh2(A) {
  const [[a, b], [, d]] = A;
  const media = (a + d) / 2, raio = Math.hypot((a - d) / 2, b);
  const vals = [media - raio, media + raio];
  // autovetor do maior autovalor λ: (λ − d, b) ou (b, λ − a), o de conta mais estável
  let [v0, v1] = b === 0 ? (a > d ? [1, 0] : [0, 1])
    : Math.abs(vals[1] - d) >= Math.abs(vals[1] - a) ? [vals[1] - d, b] : [b, vals[1] - a];
  const n = Math.hypot(v0, v1);
  v0 /= n;
  v1 /= n;
  return [vals, [[-v1, v0], [v0, v1]]];                 // coluna 0: o menor; coluna 1: o maior
}

// ------------------------------------------------------------------ o filtro
export class KalmanFilter {
  /**
   * model       "cv" ou "ca".
   * sigma_proc  desvio do ruído de processo: no CV, a aceleração não modelada (px/s²); no CA, o jerk (px/s³).
   *             Pequeno: filtro "teimoso" (elefante). Grande: filtro "nervoso" (peixinho-dourado).
   * sigma_meas  desvio do ruído do detector, em pixels (define Σm).
   * sigma_vel0, sigma_acc0  incerteza inicial de velocidade e aceleração.
   */
  constructor(model = "cv", sigma_proc = 500.0, sigma_meas = 3.0, sigma_vel0 = 300.0, sigma_acc0 = 1000.0) {
    if (model !== "cv" && model !== "ca") throw new Error("model deve ser 'cv' ou 'ca'");
    this.model = model;
    this.n = model === "cv" ? 4 : 6;                     // dimensão do estado
    this.sigma_proc = sigma_proc;
    this.sigma_vel0 = sigma_vel0;
    this.sigma_acc0 = sigma_acc0;

    // M: extrai a posição do estado (medimos só px, py).
    this.M = zeros(2, this.n);
    this.M[0][0] = 1.0;
    this.M[1][1] = 1.0;

    // Σm: ruído do detector, independente em x e y.
    this.Sm = scale(eye(2), sigma_meas ** 2);

    this.x = null;          // estado (n x 1)
    this.S = null;          // covariância Σ (n x n)
    this.K = null;          // último ganho de Kalman (só para os gráficos; o Python não guarda)
  }

  // ---------------------------------------------------------------- modelo
  /** Matriz de transição para um passo de dt segundos. */
  D(dt) {
    const D = eye(this.n);
    D[0][2] = D[1][3] = dt;                               // p += v*dt
    if (this.model === "ca") {
      D[0][4] = D[1][5] = 0.5 * dt * dt;                  // p += a*dt²/2
      D[2][4] = D[3][5] = dt;                             // v += a*dt
    }
    return D;
  }

  /** Σd = G (σ² I) G^T: uma perturbação constante e aleatória na derivada mais alta, durante dt. */
  Sd(dt) {
    const G = zeros(this.n, 2);
    if (this.model === "cv") {
      G[0][0] = G[1][1] = 0.5 * dt * dt;
      G[2][0] = G[3][1] = dt;
    } else {
      G[0][0] = G[1][1] = dt ** 3 / 6.0;
      G[2][0] = G[3][1] = 0.5 * dt * dt;
      G[4][0] = G[5][1] = dt;
    }
    return scale(mul(G, T(G)), this.sigma_proc ** 2);
  }

  // ---------------------------------------------------------------- execução
  /** Inicializa o estado com a primeira medição z = [px, py]. */
  init(z, v0 = null) {
    this.x = zeros(this.n, 1);
    this.x[0][0] = z[0];
    this.x[1][0] = z[1];
    if (v0 !== null) {
      this.x[2][0] = v0[0];
      this.x[3][0] = v0[1];
    }
    const vars = [this.Sm[0][0], this.Sm[1][1], this.sigma_vel0 ** 2, this.sigma_vel0 ** 2];
    if (this.model === "ca") vars.push(this.sigma_acc0 ** 2, this.sigma_acc0 ** 2);
    this.S = zeros(this.n, this.n);
    vars.forEach((v, i) => { this.S[i][i] = v; });
  }

  /** Etapa de predição: x⁻ = D x ; Σ⁻ = D Σ D^T + Σd. */
  predict(dt) {
    const D = this.D(dt);
    this.x = mul(D, this.x);
    this.S = add(mul(mul(D, this.S), T(D)), this.Sd(dt));
    return this.position();
  }

  /** Inovação r = z - M x⁻ e sua covariância Σr = M Σ⁻ M^T + Σm. */
  innovation(z) {
    const r = sub([[z[0]], [z[1]]], mul(this.M, this.x));
    const Sr = add(mul(mul(this.M, this.S), T(this.M)), this.Sm);
    return [r, Sr];
  }

  /** Distância de Mahalanobis² da medição z à predição (usada no gating). */
  mahalanobis2(z) {
    const [r, Sr] = this.innovation(z);
    return mul(T(r), mul(inv2(Sr), r))[0][0];
  }

  /**
   * Etapa de correção:
   *   K = Σ⁻ M^T (M Σ⁻ M^T + Σm)^-1   (ganho de Kalman)
   *   x = x⁻ + K (z - M x⁻)
   *   Σ = (I - K M) Σ⁻
   */
  correct(z) {
    const [r, Sr] = this.innovation(z);
    const K = mul(mul(this.S, T(this.M)), inv2(Sr));
    this.x = add(this.x, mul(K, r));
    this.S = mul(sub(eye(this.n), mul(K, this.M)), this.S);
    this.K = K;
    return this.position();
  }

  // ------------------------------------------------------------- utilidades
  position() { return [this.x[0][0], this.x[1][0]]; }

  velocity() { return [this.x[2][0], this.x[3][0]]; }

  /** Posição prevista daqui a dt segundos, sem alterar o filtro. */
  predict_ahead(dt) {
    const x = mul(this.D(dt), this.x);
    return [x[0][0], x[1][0]];
  }

  /**
   * Elipse da região de busca {z : (z - Mx)^T Σr^-1 (z - Mx) <= chi2}: 9,21 é o quantil de 99% da χ² com 2
   * graus de liberdade. Devolve [centro, [semi-eixo maior, semi-eixo menor], ângulo do eixo maior em graus].
   */
  gate_ellipse(chi2 = 9.21) {
    const Sr = add(mul(mul(this.M, this.S), T(this.M)), this.Sm);
    const [vals, vecs] = eigh2(Sr);
    const axes = vals.map((v) => Math.sqrt(Math.max(v, 0) * chi2));
    const angle = Math.atan2(vecs[1][1], vecs[0][1]) * 180 / Math.PI;
    return [this.position(), [axes[1], axes[0]], angle];
  }
}
