// Slide "Laboratório simulado". Tem três partes:
//   - a bola simulada (simulacao.js) numa cena em SVG, com as formas do player;
//   - três gráficos: erro, ganho K e incerteza;
//   - o painel.
// Cada mudança refaz a simulação e o filtro (96 quadros, menos de 1 ms) e redesenha tudo. O ponteiro nos gráficos, ou
// as setas com o foco neles (Tab), escolhe um quadro, e a cena mostra o filtro naquele quadro. "Lançar a bola" desenha
// tudo de novo no tempo da bola, a 0,5×.
import { CENA, simular, filtrar, medir } from "./simulacao.js";
import { GraficoTempo, numero } from "./graficos.js";
import { ligarControles, plural } from "./ao-vivo.js";
import { PADROES } from "./player.js";

const VELOCIDADE = 30;                          // quadros por segundo ao lançar a bola: 0,5×
// o pedaço da cena que aparece (x, y, largura, altura), em px do vídeo: com folga em cima, para a predição do CV no
// escuro, que segue reta para o alto enquanto a bola cai
const VISTA = [-10, 118, 1000, 384];
const ESTADO = {
  medido: "medida", no_escuro: "no escuro", perdido: "perdida", nova_trilha: "começo", procurando: "sem filtro",
};
const f1 = numero.format(",.1f"), f2 = numero.format(",.2f"), curto = numero.format(",.1~f");
const px = (v) => (v === null ? "–" : `${f1(v)} px`);
const dist = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]);
const cruz = (p, r, classe) => `<path class="${classe}" d="M${p[0] - r},${p[1]}H${p[0] + r}M${p[0]},${p[1] - r}V${p[1] + r}"/>`;

// os quadros sem medição, juntos em intervalos [de, até)
function semMedicao(medicoes) {
  const faixas = [];
  medicoes.forEach((z, k) => {
    if (z !== null) return;
    if (faixas.length && faixas.at(-1)[1] === k) faixas.at(-1)[1] = k + 1;
    else faixas.push([k, k + 1]);
  });
  return faixas;
}

export async function montarLab(raiz) {
  const resposta = await fetch("dados/simulacao.json");
  if (!resposta.ok) throw new Error(`dados/simulacao.json (${resposta.status})`);
  const fisica = await resposta.json();
  const $ = (s) => raiz.querySelector(s);
  const css = getComputedStyle(document.documentElement);
  const cor = Object.fromEntries(["medicao", "estimativa"].map((c) => [c, css.getPropertyValue(`--${c}`).trim()]));
  const n = CENA.quadros;

  $(".lab-cena").innerHTML = `<svg class="cena" viewBox="${VISTA.join(" ")}" role="img"
    aria-label="Cena simulada: a bola lançada, as medições, a estimativa do filtro e a predição no escuro">
    <g class="fixo"></g><g class="historia"></g><g class="marcas"></g></svg>`;
  const [fixo, historia, marcas] = ["fixo", "historia", "marcas"].map((c) => $(`.cena .${c}`));
  const graficos = {
    erro: new GraficoTempo($('[data-grafico="erro"]'), { n, piso: 10 }),
    ganho: new GraficoTempo($('[data-grafico="ganho"]'), { n, dominio: [0, 1], formato: ",.1f" }),
    incerteza: new GraficoTempo($('[data-grafico="incerteza"]'), { n, piso: 5 }),
  };
  const dica = $(".dica");

  let sim, saidas, erroEst, erroMed;
  let revelado = n - 1, cursor = null, apontado = graficos.erro, animacao = null;

  // ---------------------------------------------------------------- a cena
  function desenharCena() {
    const { verdade, medicoes, escondida: [a, b] } = sim, [x0, y0, w, h] = VISTA;
    let anteparo = "";
    if (b > a) {                                 // o anteparo cobre a bola nos quadros escondidos
      const xs = verdade.slice(a, b).map((p) => p[0]), ys = verdade.slice(a, b).map((p) => p[1]), m = CENA.raio + 8;
      const [ax, ay] = [Math.min(...xs) - m, Math.min(...ys) - m];
      anteparo = `<rect class="anteparo-cena" x="${ax}" y="${ay}" width="${Math.max(...xs) + m - ax}" height="${Math.max(...ys) + m - ay}"/>`;
    }
    fixo.innerHTML = `<rect class="fundo" x="${x0}" y="${y0}" width="${w}" height="${h}"/>
      <line class="mesa" x1="${x0}" x2="${x0 + w}" y1="${CENA.mesa}" y2="${CENA.mesa}"/>
      <text class="rotulo" x="${x0 + w - 12}" y="${CENA.mesa + 26}" text-anchor="end">mesa</text>${anteparo}`;
    let trilha = "", aberta = false, med = "", escuro = "";
    for (let k = 0; k <= revelado; k++) {
      const s = saidas[k];
      if (medicoes[k]) med += `<circle class="med" cx="${medicoes[k][0]}" cy="${medicoes[k][1]}" r="3.2"/>`;
      if (s.status === "nova_trilha") aberta = false;            // uma trilha que recomeça não liga com a anterior
      if (!s.est) { aberta = false; continue; }
      trilha += `${aberta ? "L" : "M"}${s.est[0].toFixed(1)},${s.est[1].toFixed(1)}`;
      aberta = true;
      if (s.status === "no_escuro" || s.status === "perdido") escuro += cruz(s.est, 4, "pred-hist");
    }
    const pontos = verdade.slice(0, revelado + 1).map((p) => p.map((v) => v.toFixed(1)).join(",")).join(" ");
    historia.innerHTML = `<polyline class="verdade" points="${pontos}"/>${med}<path class="trilha" d="${trilha}"/>${escuro}`;
  }

  // o filtro no quadro k, como o player desenha: bola, região de busca, medição, predição e estimativa
  function desenharMarcas(k) {
    if (k === null) { marcas.innerHTML = ""; return; }
    const s = saidas[k], [x, y] = sim.verdade[k], [a, b] = sim.escondida;
    let h = k >= a && k < b ? `<circle class="bola-escondida" cx="${x}" cy="${y}" r="${CENA.raio + 2}"/>`
      : `<circle class="bola" cx="${x}" cy="${y}" r="${CENA.raio}"/>`;
    if (s.gate) {
      const [[cx, cy], [ea, eb], ang] = s.gate;
      if (Math.max(ea, eb) < 2000) h += `<ellipse class="busca" cx="${cx}" cy="${cy}" rx="${ea}" ry="${eb}" transform="rotate(${ang} ${cx} ${cy})"/>`;
    }
    if (s.meas) h += `<circle class="med-atual" cx="${s.meas[0]}" cy="${s.meas[1]}" r="10"/>`;
    if (s.pred) h += cruz(s.pred, 7, "pred");
    if (s.est) h += `<circle class="est-borda" cx="${s.est[0]}" cy="${s.est[1]}" r="5.5"/><circle class="est" cx="${s.est[0]}" cy="${s.est[1]}" r="4.2"/>`;
    marcas.innerHTML = h;
  }

  // ---------------------------------------------------------------- gráficos, dica e painel
  function atualizarGraficos() {
    erroMed = sim.medicoes.map((z, k) => (z ? dist(z, sim.verdade[k]) : null));
    erroEst = saidas.map((s, k) => (s.est ? dist(s.est, sim.verdade[k]) : null));
    const faixas = semMedicao(sim.medicoes);
    const marcasT = [{ quadro: sim.quique, rotulo: "quique" },
      ...saidas.flatMap((s, k) => (s.status === "perdido" ? [{ quadro: k, rotulo: "perdida" }] : []))];
    graficos.erro.atualizar({ series: [{ cor: cor.medicao, valores: erroMed }, { cor: cor.estimativa, valores: erroEst }],
      faixas, marcas: marcasT });
    graficos.ganho.atualizar({ series: [{ cor: cor.estimativa, valores: saidas.map((s) => s.K) }], faixas, marcas: marcasT });
    graficos.incerteza.atualizar({ series: [{ cor: cor.estimativa, valores: saidas.map((s) => s.sigma) }], faixas,
      marcas: marcasT, referencias: [{ valor: lab.cfg.sigmaM, cor: cor.medicao }] });
  }

  // uma dica só, com os números dos três gráficos no quadro k, ao lado do cursor no gráfico apontado
  function mostrarDica(k) {
    dica.hidden = k === null;
    if (k === null) return;
    const s = saidas[k];
    const linhas = [
      [cor.estimativa, px(erroEst[k]), "erro da estimativa"],
      [cor.medicao, px(erroMed[k]), "erro da medição"],
      [cor.estimativa, s.K === null ? "–" : f2(s.K), "ganho K"],
      [cor.estimativa, px(s.sigma), "incerteza"],
    ];
    const titulo = document.createElement("b");
    titulo.textContent = `q${k} · ${ESTADO[s.status]}${s.status === "no_escuro" ? ` ${s.dark}/${lab.cfg.maxDark}` : ""}`;
    dica.replaceChildren(titulo, ...linhas.map(([c, valor, rotulo]) => {
      const li = document.createElement("div"), chave = document.createElement("i"), v = document.createElement("b");
      chave.style.setProperty("--cor", c);
      v.textContent = valor;
      li.append(chave, v, ` ${rotulo}`);
      return li;
    }));
    const fig = apontado.svg.node().parentElement, area = dica.parentElement;
    const x = fig.offsetLeft + apontado.fracao(k) * fig.offsetWidth;
    dica.style.left = `${x + 16 + dica.offsetWidth > area.offsetWidth ? x - 16 - dica.offsetWidth : x + 16}px`;
  }

  function apontar(k, comDica = true) {
    cursor = k;
    for (const g of Object.values(graficos)) g.cursor(k);
    desenharMarcas(k);
    mostrarDica(comDica ? k : null);
  }

  function resumo(m) {
    const atraso = m.atraso === null ? "–" : f1(Math.abs(m.atraso) < 0.05 ? 0 : m.atraso);
    $("#lab-resumo").innerHTML = `
      <div><b>${px(m.erroEst)}</b><span>erro médio da estimativa</span></div>
      <div><b>${px(m.erroMed)}</b><span>erro médio da medição</span></div>
      <div><b>${m.tremor === null ? "–" : `${Math.round(100 * m.tremor)}%`}</b><span>do tremor passa</span></div>
      <div><b>${atraso}</b><span>quadros de atraso no voo</span></div>`;
  }

  // o alvo dos controles do filtro (ligarControles), como o player do slide 10
  const lab = {
    cfg: { modelo: "cv", ...PADROES.cv, sigmaM: 2, ruido: 2, falhas: 0, oclusao: 12 },
    rodar(mudancas = {}) {
      Object.assign(this.cfg, mudancas);
      sim = simular(fisica, this.cfg);
      saidas = filtrar(sim, this.cfg);
      const limpas = filtrar(sim, this.cfg, sim.medicoes.map((z, k) => z && sim.verdade[k]));
      resumo(medir(sim, saidas, limpas));
      atualizarGraficos();
      desenharCena();
      apontar(cursor, animacao === null);
    },
  };

  // ---------------------------------------------------------------- lançar a bola
  function revelar(k) {
    revelado = k;
    desenharCena();
    for (const g of Object.values(graficos)) g.revelar(k);
  }

  function parar() {
    if (animacao === null) return;
    cancelAnimationFrame(animacao);
    animacao = null;
    revelar(n - 1);
  }

  function lancar() {
    parar();
    // O relógio começa no primeiro quadro desenhado. O carimbo que o navegador passa a cada quadro pode ser anterior
    // ao clique; com o performance.now() do clique como origem, o primeiro k às vezes dava -1, o desenho do quadro
    // quebrava e a bola não saía.
    let t0 = null;
    const passo = (agora) => {
      t0 ??= agora;
      const k = Math.floor((agora - t0) / 1000 * VELOCIDADE);
      if (k >= n - 1) {
        animacao = null;
        revelar(n - 1);
        apontar(null);
        return;
      }
      revelar(k);
      apontar(k, false);
      animacao = requestAnimationFrame(passo);
    };
    animacao = requestAnimationFrame(passo);
  }

  // ---------------------------------------------------------------- ligações
  lab.rodar();
  ligarControles(raiz.querySelector(".painel"), lab, "lab");
  const TEXTO = { ruido: (v) => `${curto(v)} px`, falhas: (v) => `${Math.round(100 * v)}%`,
                  oclusao: (v) => plural(v, "quadro", "quadros") };
  for (const [nome, texto] of Object.entries(TEXTO)) {
    const controle = $(`#lab-${nome}`), saida = $(`#lab-${nome}-valor`);
    const mostrar = () => {
      controle.value = lab.cfg[nome];
      saida.textContent = texto(lab.cfg[nome]);
      controle.setAttribute("aria-valuetext", texto(lab.cfg[nome]));
    };
    controle.addEventListener("input", () => { lab.rodar({ [nome]: Number(controle.value) }); mostrar(); });
    controle.addEventListener("change", () => controle.blur());       // solto, as setas voltam aos slides
    mostrar();
  }

  const lancador = $(".lab-lancar");
  lancador.addEventListener("mousedown", (e) => e.preventDefault());
  lancador.addEventListener("click", lancar);

  for (const g of Object.values(graficos)) {
    g.aoApontar = (k) => {
      if (animacao !== null) return;    // o ponteiro passando pelos gráficos, logo abaixo do botão, não corta a bola
      apontado = g;
      apontar(k);
    };
  }
  // pelo teclado: Tab dá o foco aos gráficos, as setas andam 1 quadro (com Shift, 10) e Esc devolve as setas aos
  // slides. Um clique não dá o foco, para as setas continuarem passando os slides.
  const area = $(".lab-graficos");
  area.addEventListener("mousedown", (e) => e.preventDefault());
  area.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { e.stopPropagation(); area.blur(); return; }
    const passo = e.shiftKey ? 10 : 1;
    const novo = { ArrowRight: (cursor ?? -1) + passo, ArrowLeft: (cursor ?? n) - passo, Home: 0, End: n - 1 }[e.key];
    if (novo === undefined) return;
    e.preventDefault();
    e.stopPropagation();
    parar();
    apontar(Math.max(0, Math.min(n - 1, novo)));
  });
  area.addEventListener("focus", () => { if (cursor === null) apontar(0); });
  area.addEventListener("blur", () => apontar(null));
}
