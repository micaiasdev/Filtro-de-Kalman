// Gráficos dos slides, em SVG com o D3, no tema escuro. Seguem o skill de dataviz:
//   - linhas de 2 px; marcadores de 8 px ou mais, com um anel da cor do fundo onde se sobrepõem às linhas;
//   - grade e eixos em traço fino e sólido;
//   - rótulos na cor do texto, nunca na da série;
//   - a dica com o valor exato ao passar o ponteiro.
// Dois tipos:
//   GraficoTempo  uma série por quadro (o laboratório, a jogada, a busca depois de k quadros no escuro), com uma
//                 linha vertical que acompanha o ponteiro e marca o valor de cada série naquele quadro. Os valores
//                 null são lacunas na linha. Os gráficos de um mesmo painel compartilham o eixo x, e o cursor de um vale
//                 para todos.
//   GraficoXY     pontos (x, y), ligados ou não por grupo (os experimentos do slide 13); a dica é a do ponto mais
//                 perto do ponteiro.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7.9.2/+esm";

export const numero = d3.formatLocale({ decimal: ",", thousands: ".", grouping: [3], currency: ["", ""] });

const M = { topo: 22, direita: 12, baixo: 32, esquerda: 50 };   // margens, em unidades do viewBox (~px do palco)
const COM_TITULOS = { esquerda: 66, baixo: 56, topo: 16, direita: 16 };   // margens com os títulos dos eixos
const FORMAS = { circulo: d3.symbolCircle, triangulo: d3.symbolTriangle, losango: d3.symbolDiamond };
let contador = 0;

// O que os dois tipos têm em comum: o <svg> (com 1 unidade do viewBox ~ 1 px do palco, se a figura tiver a largura
// do viewBox), as escalas, os eixos e a grade horizontal.
class Grafico {
  constructor(figura, { largura, altura, margens = {} }) {
    Object.assign(this, { L: largura, A: altura, m: { ...M, ...margens } });
    const { m } = this;
    this.x = d3.scaleLinear().range([m.esquerda, largura - m.direita]);
    this.y = d3.scaleLinear().range([altura - m.baixo, m.topo]);
    const svg = this.svg = d3.select(figura).append("svg").attr("class", "grafico")
      .attr("viewBox", `0 0 ${largura} ${altura}`).attr("aria-hidden", "true");   // o texto do slide e a dica dizem os números
    this.gFundo = svg.append("g").attr("class", "faixas");
    this.gGrade = svg.append("g").attr("class", "grade").attr("transform", `translate(${m.esquerda},0)`);
    this.gEixoX = svg.append("g").attr("class", "eixo").attr("transform", `translate(0,${altura - m.baixo})`);
    this.gEixoY = svg.append("g").attr("class", "eixo").attr("transform", `translate(${m.esquerda},0)`);
  }

  /** ticksX: os valores das marcas do eixo x; ticksY: quantas marcas no eixo y, ou os valores delas. */
  eixos({ ticksX, rotuloX = null, ticksY = 4, formatoY = null }) {
    const { x, y, m } = this, largura = this.L - m.esquerda - m.direita;
    const marcasY = (eixo) => (Array.isArray(ticksY) ? eixo.tickValues(ticksY) : eixo.ticks(ticksY));
    this.gEixoX.call(d3.axisBottom(x).tickValues(ticksX).tickFormat(rotuloX).tickSize(5).tickPadding(6));
    this.gEixoY.call(marcasY(d3.axisLeft(y)).tickSize(0).tickPadding(8).tickFormat(formatoY))
      .call((g) => g.select(".domain").remove());
    this.gGrade.call(marcasY(d3.axisLeft(y)).tickSize(-largura).tickFormat(""))
      .call((g) => g.select(".domain").remove());
  }

  /** O título de cada eixo: o do x embaixo, centrado, e o do y na vertical, à esquerda. */
  titulos(x, y) {
    const { m, L, A } = this;
    this.svg.append("text").attr("class", "titulo-eixo").attr("text-anchor", "middle")
      .attr("x", (m.esquerda + L - m.direita) / 2).attr("y", A - 10).text(x);
    this.svg.append("text").attr("class", "titulo-eixo").attr("text-anchor", "middle")
      .attr("transform", `translate(18,${(m.topo + A - m.baixo) / 2}) rotate(-90)`).text(y);
  }

  /** A área inteira do gráfico pega o ponteiro: basta mirar no quadro ou no ponto, não na linha. */
  alvo(aoMover, aoSair, aoClicar = null) {
    const { m } = this;
    const r = this.svg.append("rect").attr("class", "alvo").attr("x", m.esquerda).attr("y", 0)
      .attr("width", this.L - m.esquerda - m.direita).attr("height", this.A - m.baixo)
      .on("pointermove", (e) => aoMover(...d3.pointer(e)))
      .on("pointerleave", aoSair);
    if (aoClicar) r.classed("clicavel", true).on("click", (e) => aoClicar(...d3.pointer(e)));
  }
}

/**
 * Põe a dica (um elemento com position: absolute) ao lado de um ponto do gráfico, dado em unidades do viewBox: à
 * direita dele, ou à esquerda se à direita ela passar da borda do slide. A dica tem de estar visível, para ter
 * tamanho.
 */
export function posicionarDica(dica, grafico, px, py) {
  const pai = dica.offsetParent;
  if (!pai) return;
  const rp = pai.getBoundingClientRect(), rs = grafico.svg.node().getBoundingClientRect();
  const escala = rp.width / pai.offsetWidth;                // o reveal.js escala o palco inteiro
  const x = (rs.left - rp.left + (px / grafico.L) * rs.width) / escala;
  const y = (rs.top - rp.top + (py / grafico.A) * rs.height) / escala;
  const fim = ((dica.closest("section") ?? pai).getBoundingClientRect().right - rp.left) / escala;
  const folga = 18, w = dica.offsetWidth, h = dica.offsetHeight;
  dica.style.left = `${x + folga + w + 24 > fim ? x - folga - w : x + folga}px`;
  dica.style.top = `${Math.max(0, Math.min(pai.offsetHeight - h, y - h / 2))}px`;
}

/** Monta as linhas da dica e a mostra: um título e [cor, valor, rótulo]; com a cor null, a chave fica em branco. */
export function preencherDica(dica, titulo, linhas) {
  const t = document.createElement("b");
  t.textContent = titulo;
  dica.replaceChildren(t, ...linhas.map(([cor, valor, rotulo]) => {
    const li = document.createElement("div"), chave = document.createElement("i"), v = document.createElement("b");
    chave.style.setProperty("--cor", cor ?? "transparent");
    v.textContent = valor;
    li.append(chave, v, ` ${rotulo}`);
    return li;
  }));
  dica.hidden = false;
}

export class GraficoTempo extends Grafico {
  /**
   * figura: o elemento que recebe o <svg>. n: quadros. dominio: [min, max] fixo do eixo y, ou null para ir de 0 até o
   * maior valor (no mínimo `piso`). formato: o dos números do eixo y (d3-format). largura e altura: as do viewBox.
   * passoX: de quantos em quantos quadros vão as marcas do eixo x; rotuloX: o texto de cada uma. titulos: [x, y], os
   * títulos dos eixos, com as margens que eles pedem.
   */
  constructor(figura, { n, dominio = null, piso = 1, formato = ",.0f", largura = 346, altura = 222, passoX = 30,
                        rotuloX = null, titulos = null }) {
    super(figura, { largura, altura, margens: titulos ? COM_TITULOS : {} });
    if (titulos) this.titulos(...titulos);
    Object.assign(this, { n, dominio, piso, passoX, rotuloX, formato: numero.format(formato) });
    this.x.domain([0, n - 1]);
    this.series = [];
    const { svg, m } = this, id = `revela-${++contador}`;
    // as séries e as faixas só aparecem até o quadro revelado, e não passam da área do gráfico
    this.recorte = svg.append("clipPath").attr("id", id).append("rect").attr("x", 0)
      .attr("y", m.topo - 4).attr("height", altura - m.topo - m.baixo + 8);
    this.gFundo.attr("clip-path", `url(#${id})`);
    this.gMarcas = svg.append("g").attr("class", "marcas");
    this.gRefs = svg.append("g").attr("class", "referencias");
    this.gSeries = svg.append("g").attr("clip-path", `url(#${id})`);
    this.gCursor = svg.append("g").attr("class", "cursor").attr("display", "none");
    this.gCursor.append("line").attr("y1", m.topo).attr("y2", altura - m.baixo);
    this.alvo((px) => this.aoApontar?.(this.quadro(px)), () => this.aoApontar?.(null),
              (px) => this.aoClicar?.(this.quadro(px)));
    this.aoApontar = null;                                       // (k | null): o ponteiro sobre o quadro k
    this.aoClicar = null;                                        // (k): um clique no quadro k
    this.revelar(n - 1);
  }

  /** O quadro mais perto de uma posição x do viewBox. */
  quadro(px) { return Math.max(0, Math.min(this.n - 1, Math.round(this.x.invert(px)))); }

  /** Fração da largura do gráfico em que fica o quadro k (para pôr a dica ao lado do cursor). */
  fracao(k) { return this.x(k) / this.L; }

  /**
   * series: [{cor, valores, pontos, tracejada}], desenhadas na ordem (a última por cima); com pontos, um marcador em
   * cada valor, e não uma linha. faixas: [[de, até)] de quadros sombreados. marcas: [{quadro, rotulo}] em linhas
   * verticais. referencias: [{valor, cor}] em linhas horizontais tracejadas.
   */
  atualizar({ series, faixas = [], marcas = [], referencias = [] }) {
    this.series = series;
    const { x, y, m } = this;
    const valores = series.flatMap((s) => s.valores.filter((v) => v !== null)).concat(referencias.map((r) => r.valor));
    y.domain(this.dominio ?? [0, Math.max(this.piso, d3.max(valores) ?? 0)]);
    if (!this.dominio) y.nice(4);
    this.eixos({ ticksX: d3.range(0, this.n, this.passoX), rotuloX: this.rotuloX, formatoY: this.formato });
    const borda = (k) => Math.max(m.esquerda, Math.min(this.L - m.direita, x(k)));
    this.gFundo.selectAll("rect").data(faixas).join("rect")
      .attr("x", ([a]) => borda(a - 0.5)).attr("width", ([a, b]) => borda(b - 0.5) - borda(a - 0.5))
      .attr("y", m.topo).attr("height", this.A - m.baixo - m.topo);
    const marca = this.gMarcas.selectAll("g").data(marcas).join((e) => {
      const g = e.append("g");
      g.append("line").attr("y1", m.topo).attr("y2", this.A - m.baixo);
      g.append("text").attr("y", m.topo - 6).attr("text-anchor", "middle");
      return g;
    });
    marca.attr("transform", (mc) => `translate(${x(mc.quadro)},0)`).select("text").text((mc) => mc.rotulo);
    this.gRefs.selectAll("line").data(referencias).join("line")
      .attr("x1", m.esquerda).attr("x2", this.L - m.direita)
      .attr("y1", (r) => y(r.valor)).attr("y2", (r) => y(r.valor)).attr("stroke", (r) => r.cor);
    const linha = d3.line().defined((v) => v !== null).x((_, i) => x(i)).y((v) => y(v));
    this.gSeries.selectAll("g").data(series).join("g").each(function (s) {
      const g = d3.select(this);
      g.selectAll("path").data(s.pontos ? [] : [s]).join("path")
        .attr("class", s.tracejada ? "serie tracejada" : "serie").attr("stroke", s.cor).attr("d", linha(s.valores));
      g.selectAll("circle").data(s.pontos ? s.valores.flatMap((v, i) => (v === null ? [] : [[i, v]])) : []).join("circle")
        .attr("class", "ponto").attr("r", 4).attr("fill", s.cor).attr("cx", ([i]) => x(i)).attr("cy", ([, v]) => y(v));
    });
    this.gCursor.selectAll("circle").data(series).join("circle").attr("r", 4.5).attr("fill", (s) => s.cor);
    this.revelar(this.revelado);
    if (this.k !== undefined && this.k !== null) this.cursor(this.k);
  }

  /** Mostra as séries, as faixas e as marcas só até o quadro k: o gráfico se desenha junto com a bola (ou com o
   *  vídeo). */
  revelar(k) {
    this.revelado = k;
    this.recorte.attr("width", k >= this.n - 1 ? this.L : this.x(k) + 1);
    this.gMarcas.selectAll("g").attr("display", (mc) => (mc.quadro <= k ? null : "none"));
  }

  /** A linha vertical e os pontos das séries no quadro k (null esconde). Um valor fora do eixo y não tem ponto. */
  cursor(k) {
    this.k = k;
    this.gCursor.attr("display", k === null ? "none" : null);
    if (k === null) return;
    const [a, b] = this.y.domain(), fora = (v) => v === null || v < Math.min(a, b) || v > Math.max(a, b);
    this.gCursor.select("line").attr("x1", this.x(k)).attr("x2", this.x(k));
    this.gCursor.selectAll("circle")
      .attr("display", (s) => (fora(s.valores[k]) ? "none" : null))
      .attr("cx", this.x(k)).attr("cy", (s) => (fora(s.valores[k]) ? 0 : this.y(s.valores[k])));
  }
}

export class GraficoXY extends Grafico {
  /**
   * x e y: { dominio, ticks (os valores das marcas), formato (função dos rótulos), titulo }. A margem de baixo e a da
   * esquerda abrem espaço para o título de cada eixo.
   */
  constructor(figura, { largura, altura, x, y }) {
    super(figura, { largura, altura, margens: COM_TITULOS });
    const { svg } = this;
    this.x.domain(x.dominio);
    this.y.domain(y.dominio);
    this.eixos({ ticksX: x.ticks, rotuloX: x.formato, ticksY: y.ticks, formatoY: y.formato });
    this.titulos(x.titulo, y.titulo);
    this.gRefs = svg.append("g").attr("class", "referencias");
    this.gTextos = svg.append("g").attr("class", "textos");
    this.gLinhas = svg.append("g");
    this.gPontos = svg.append("g");
    this.gRotulos = svg.append("g").attr("class", "rotulos");
    this.destaque = svg.append("circle").attr("class", "destaque").attr("r", 14).attr("display", "none");
    this.pontos = [];
    this.alvo((px, py) => this.#apontar(px, py), () => this.#apontar(null));
    this.aoApontar = null;                                       // (ponto | null): o ponto mais perto do ponteiro
  }

  /**
   * grupos: [{cor, ligar, pontos: [{x, y, forma, oco, rotulo, lado}]}]: forma é circulo, triangulo ou losango; oco
   * desenha só o contorno; rotulo vai ao lado do ponto (lado: direita, esquerda, acima ou abaixo). Os pontos
   * guardam o que mais vier neles, para a dica. referencias: [{y, acima, abaixo}] em linhas horizontais tracejadas,
   * com um rótulo de cada lado da linha, na ponta direita. textos: [{x, y, texto, ancora}] soltos no gráfico, em
   * unidades dos eixos.
   */
  atualizar({ grupos, referencias = [], textos = [] }) {
    const { x, y, m } = this, forma = d3.symbol().size(130);
    this.pontos = grupos.flatMap((g) => g.pontos.map((p) => ({ ...p, grupo: g })));
    this.gRefs.selectAll("g").data(referencias).join((e) => {
      const g = e.append("g");
      g.append("line");
      g.append("text").attr("class", "acima").attr("text-anchor", "end").attr("dy", -9);
      g.append("text").attr("class", "abaixo").attr("text-anchor", "end").attr("dy", 22);
      return g;
    }).call((g) => {
      g.select("line").attr("x1", m.esquerda).attr("x2", this.L - m.direita)
        .attr("y1", (r) => y(r.y)).attr("y2", (r) => y(r.y));
      g.selectAll("text").attr("x", this.L - m.direita - 4).attr("y", (r) => y(r.y));
      g.select(".acima").text((r) => r.acima ?? "");
      g.select(".abaixo").text((r) => r.abaixo ?? "");
    });
    this.gTextos.selectAll("text").data(textos).join("text")
      .attr("x", (t) => x(t.x)).attr("y", (t) => y(t.y)).attr("text-anchor", (t) => t.ancora ?? "start").text((t) => t.texto);
    const linha = d3.line().x((p) => x(p.x)).y((p) => y(p.y));
    this.gLinhas.selectAll("path").data(grupos.filter((g) => g.ligar)).join("path").attr("class", "serie")
      .attr("stroke", (g) => g.cor).attr("d", (g) => linha(g.pontos));
    this.gPontos.selectAll("path").data(this.pontos).join("path")
      .attr("class", (p) => (p.oco ? "marcador oco" : "marcador"))
      .attr("d", (p) => forma.type(FORMAS[p.forma ?? "circulo"])())
      .attr("transform", (p) => `translate(${x(p.x)},${y(p.y)})`)
      .attr("fill", (p) => (p.oco ? null : p.grupo.cor))
      .style("stroke", (p) => (p.oco ? p.grupo.cor : null));    // no estilo: o CSS dá a borda da cor do fundo aos outros
    const desloc = { direita: [13, 5, "start"], esquerda: [-13, 5, "end"], acima: [0, -14, "middle"], abaixo: [0, 24, "middle"] };
    this.gRotulos.selectAll("text").data(this.pontos.filter((p) => p.rotulo)).join("text")
      .attr("x", (p) => x(p.x) + desloc[p.lado ?? "direita"][0]).attr("y", (p) => y(p.y) + desloc[p.lado ?? "direita"][1])
      .attr("text-anchor", (p) => desloc[p.lado ?? "direita"][2]).text((p) => p.rotulo);
    this.#apontar(null);
  }

  /** Posição do ponto no viewBox. */
  posicao(p) { return [this.x(p.x), this.y(p.y)]; }

  #apontar(px, py) {
    let melhor = null, menor = 40 ** 2;                       // só os pontos a até 40 unidades do ponteiro
    if (px !== null) {
      for (const p of this.pontos) {
        const [qx, qy] = this.posicao(p), d = (qx - px) ** 2 + (qy - py) ** 2;
        if (d < menor) [melhor, menor] = [p, d];
      }
    }
    this.destaque.attr("display", melhor ? null : "none");
    if (melhor) this.destaque.attr("cx", this.posicao(melhor)[0]).attr("cy", this.posicao(melhor)[1]);
    this.aoApontar?.(melhor);
  }
}
