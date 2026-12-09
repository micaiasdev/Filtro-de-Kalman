// Gráficos de série no tempo (um valor por quadro), em SVG com o D3, no tema escuro dos slides. Seguem o skill de
// dataviz:
//   - linhas de 2 px; grade e eixos em traço fino e sólido;
//   - rótulos na cor do texto, nunca na da série;
//   - uma linha vertical que acompanha o ponteiro e marca o valor de cada série naquele quadro.
// Os valores null são lacunas na linha (um quadro sem medição, um filtro que ainda não começou). Os de um mesmo
// painel compartilham o eixo x, e o cursor de um vale para todos.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7.9.2/+esm";

export const numero = d3.formatLocale({ decimal: ",", thousands: ".", grouping: [3], currency: ["", ""] });

const L = 346, A = 222;                                          // viewBox: na tela, ~1 unidade = 1 px do palco
const M = { topo: 22, direita: 12, baixo: 32, esquerda: 50 };
let contador = 0;

export class GraficoTempo {
  /**
   * figura: o elemento que recebe o <svg>. n: quadros. dominio: [min, max] fixo do eixo y, ou null para ir de 0 até o
   * maior valor (no mínimo `piso`). formato: o dos números do eixo (d3-format).
   */
  constructor(figura, { n, dominio = null, piso = 1, formato = ",.0f" }) {
    Object.assign(this, { n, dominio, piso, formato: numero.format(formato) });
    this.x = d3.scaleLinear().domain([0, n - 1]).range([M.esquerda, L - M.direita]);
    this.y = d3.scaleLinear().range([A - M.baixo, M.topo]);
    this.series = [];
    const id = `revela-${++contador}`;
    const svg = this.svg = d3.select(figura).append("svg").attr("class", "grafico-tempo").attr("viewBox", `0 0 ${L} ${A}`)
      .attr("aria-hidden", "true");                               // o painel e a dica dizem os números
    this.recorte = svg.append("clipPath").attr("id", id).append("rect").attr("x", 0).attr("y", 0).attr("height", A);
    this.gFaixas = svg.append("g").attr("class", "faixas");
    this.gGrade = svg.append("g").attr("class", "grade").attr("transform", `translate(${M.esquerda},0)`);
    this.gEixoX = svg.append("g").attr("class", "eixo").attr("transform", `translate(0,${A - M.baixo})`);
    this.gEixoY = svg.append("g").attr("class", "eixo").attr("transform", `translate(${M.esquerda},0)`);
    this.gMarcas = svg.append("g").attr("class", "marcas");
    this.gRefs = svg.append("g").attr("class", "referencias");
    this.gSeries = svg.append("g").attr("clip-path", `url(#${id})`);
    this.gCursor = svg.append("g").attr("class", "cursor").attr("display", "none");
    this.gCursor.append("line").attr("y1", M.topo).attr("y2", A - M.baixo);
    // a área toda do gráfico pega o ponteiro: basta mirar no quadro, não na linha
    svg.append("rect").attr("class", "alvo").attr("x", M.esquerda).attr("y", 0)
      .attr("width", L - M.esquerda - M.direita).attr("height", A - M.baixo)
      .on("pointermove", (e) => this.aoApontar?.(this.quadro(d3.pointer(e)[0])))
      .on("pointerleave", () => this.aoApontar?.(null));
    this.aoApontar = null;                                       // (k | null): o ponteiro sobre o quadro k
    this.revelar(n - 1);
  }

  /** O quadro mais perto de uma posição x do viewBox. */
  quadro(px) { return Math.max(0, Math.min(this.n - 1, Math.round(this.x.invert(px)))); }

  /** Fração da largura do gráfico em que fica o quadro k (para pôr a dica ao lado do cursor). */
  fracao(k) { return this.x(k) / L; }

  /**
   * series: [{cor, valores}], desenhadas na ordem (a última por cima). faixas: [[de, até)] de quadros sombreados.
   * marcas: [{quadro, rotulo}] em linhas verticais. referencias: [{valor, cor}] em linhas horizontais tracejadas.
   */
  atualizar({ series, faixas = [], marcas = [], referencias = [] }) {
    this.series = series;
    const { x, y } = this;
    const valores = series.flatMap((s) => s.valores.filter((v) => v !== null)).concat(referencias.map((r) => r.valor));
    y.domain(this.dominio ?? [0, Math.max(this.piso, d3.max(valores) ?? 0)]).nice(4);
    const largura = L - M.esquerda - M.direita;
    this.gEixoX.call(d3.axisBottom(x).tickValues(d3.range(0, this.n, 30)).tickSize(5).tickPadding(6));
    this.gEixoY.call(d3.axisLeft(y).ticks(4).tickSize(0).tickPadding(8).tickFormat(this.formato))
      .call((g) => g.select(".domain").remove());
    this.gGrade.call(d3.axisLeft(y).ticks(4).tickSize(-largura).tickFormat(""))
      .call((g) => g.select(".domain").remove());
    const borda = (k) => Math.max(M.esquerda, Math.min(L - M.direita, x(k)));
    this.gFaixas.selectAll("rect").data(faixas).join("rect")
      .attr("x", ([a]) => borda(a - 0.5)).attr("width", ([a, b]) => borda(b - 0.5) - borda(a - 0.5))
      .attr("y", M.topo).attr("height", A - M.baixo - M.topo);
    const marca = this.gMarcas.selectAll("g").data(marcas).join((e) => {
      const g = e.append("g");
      g.append("line").attr("y1", M.topo).attr("y2", A - M.baixo);
      g.append("text").attr("y", M.topo - 6).attr("text-anchor", "middle");
      return g;
    });
    marca.attr("transform", (m) => `translate(${x(m.quadro)},0)`).select("text").text((m) => m.rotulo);
    this.gRefs.selectAll("line").data(referencias).join("line")
      .attr("x1", M.esquerda).attr("x2", L - M.direita)
      .attr("y1", (r) => y(r.valor)).attr("y2", (r) => y(r.valor)).attr("stroke", (r) => r.cor);
    const linha = d3.line().defined((v) => v !== null).x((_, i) => x(i)).y((v) => y(v));
    this.gSeries.selectAll("path").data(series).join("path").attr("class", "serie")
      .attr("stroke", (s) => s.cor).attr("d", (s) => linha(s.valores));
    this.gCursor.selectAll("circle").data(series).join("circle").attr("r", 4.5).attr("fill", (s) => s.cor);
    if (this.k !== undefined && this.k !== null) this.cursor(this.k);
  }

  /** Mostra as séries só até o quadro k: o gráfico se desenha junto com a bola (ou com o vídeo). */
  revelar(k) {
    this.recorte.attr("width", k >= this.n - 1 ? L : this.x(k) + 1);
  }

  /** A linha vertical e os pontos das séries no quadro k (null esconde). */
  cursor(k) {
    this.k = k;
    this.gCursor.attr("display", k === null ? "none" : null);
    if (k === null) return;
    this.gCursor.select("line").attr("x1", this.x(k)).attr("x2", this.x(k));
    this.gCursor.selectAll("circle")
      .attr("display", (s) => (s.valores[k] === null ? "none" : null))
      .attr("cx", this.x(k)).attr("cy", (s) => (s.valores[k] === null ? 0 : this.y(s.valores[k])));
  }
}
