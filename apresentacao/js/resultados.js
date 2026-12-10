// Slides de resultados.
//   11. Bruta × filtrada: a jogada do V04 no player e, ao lado, a altura da bola quadro a quadro (anotação,
//       trajetória bruta e filtrada), que se desenha junto com o vídeo, para a frente e para trás; um clique no
//       gráfico leva o vídeo àquele quadro. Embaixo do vídeo, as contagens do experimento (i) até o quadro na tela
//       (comparacao.js); ao lado do gráfico, a Tabela 2 do relatório.
//   12. O que os experimentos mostram: três painéis com os números do relatório (resultados.json), revelados um a
//       um: σd (tremor × atraso, Tabela 3), as oclusões da Tabela 4 e a região de busca depois de k quadros no
//       escuro (erro_k.csv).
import { GraficoTempo, GraficoXY, numero, posicionarDica, preencherDica } from "./graficos.js";
import { compararTrajetorias, filtrada } from "./comparacao.js";
import { PADROES } from "./player.js";
import { plural } from "./ao-vivo.js";

const f0 = numero.format(",.0f"), f1 = numero.format(",.1f"), curto = numero.format(",.1~f");
const pct = (a, b) => (b ? `${Math.round((100 * a) / b)}%` : "–");
const ESTADO = {
  medido: "medindo", nova_trilha: "trilha nova", no_escuro: "no escuro", perdido: "trilha perdida",
  procurando: "sem trilha",
};

let resultados = null;
const carregarResultados = () => (resultados ??= fetch("dados/resultados.json").then((r) => {
  if (!r.ok) throw new Error(`dados/resultados.json (${r.status})`);
  return r.json();
}));

function cores() {
  const css = getComputedStyle(document.documentElement);
  return Object.fromEntries(["medicao", "estimativa", "predicao", "branco"].map((c) => [c, css.getPropertyValue(`--${c}`).trim()]));
}

// Uma tabela do relatório em HTML: o cabeçalho e as linhas, com o texto de cada célula como está lá.
function tabelaHtml(t, atributos = () => "") {
  const celula = (tag, c) => `<${tag}>${c.texto ?? c}</${tag}>`;
  return `<thead>${t.cabecalho.map((l) => `<tr>${l.map((c) => celula("th", c)).join("")}</tr>`).join("")}</thead>
    <tbody>${t.linhas.map((l, i) => `<tr${atributos(l, i)}>${l.map((c) => celula("td", c)).join("")}</tr>`).join("")}</tbody>`;
}

// ------------------------------------------------------------------ slide 12: bruta × filtrada
export function montarBrutaFiltrada(raiz, player) {
  const $ = (s) => raiz.querySelector(s);
  const cor = cores(), figura = $(".bf-grafico"), dica = figura.querySelector(".dica"), modelo = $(".bf-modelo");
  let grafico = null, comp = null, alturas = null;
  const altura = (p) => (p === null ? null : player.dados.altura - p[1]);    // px acima da base do quadro

  // os ganchos do player (player.js): o gráfico nasce com os dados do trecho e se refaz a cada rodada do rastreador
  player.aoCarregar = () => {
    if (grafico) return;
    const { fps } = player.dados;
    grafico = new GraficoTempo(figura, {
      n: player.n, dominio: [200, 540], largura: 774, altura: 380, passoX: 30,
      rotuloX: (k) => `${curto(k / fps)} s`, titulos: ["tempo na jogada", "altura da bola (px)"],
    });
    grafico.aoApontar = (k) => apontar(k !== null && k <= player.i ? k : null);
    grafico.aoClicar = (k) => player.irPara(k);
  };

  player.aoRodar = () => {
    comp = compararTrajetorias(player.dados, player.saidas);
    const saidas = Array.from({ length: player.n }, (_, i) => player.saida(i));
    alturas = { anot: comp.anot.map(altura), bruta: comp.bruta.map(altura), filtrada: saidas.map((s) => altura(filtrada(s))) };
    const faixas = [];                                  // os quadros em que a trilha não mede: só a predição
    saidas.forEach((s, i) => {
      if (s.status !== "no_escuro" && s.status !== "perdido") return;
      if (faixas.length && faixas.at(-1)[1] === i) faixas.at(-1)[1] = i + 1;
      else faixas.push([i, i + 1]);
    });
    const { q0, q1, eventos } = player.dados;
    grafico.atualizar({
      series: [{ cor: cor.medicao, valores: alturas.bruta }, { cor: cor.estimativa, valores: alturas.filtrada },
               { cor: cor.branco, valores: alturas.anot, pontos: true }],
      faixas,
      marcas: eventos.filter(([k]) => k >= q0 && k <= q1).map(([k, tipo]) => ({ quadro: k - q0, rotulo: tipo })),
    });
    modelo.querySelectorAll("[data-modelo]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.modelo === player.cfg.modelo));
    $(".tabela-2")?.querySelectorAll("tr[data-modelo]").forEach((tr) =>
      tr.classList.toggle("ativa", tr.dataset.modelo === player.cfg.modelo));
  };

  // o quadro na tela: o gráfico revelado até ele, o cursor nele e as contagens até ali
  player.aoQuadro = (i) => {
    grafico.revelar(i);
    apontar(null);
    const c = comp.conta[i];
    $(".bf-ate").textContent = `Nos ${plural(c.anotados, "quadro anotado", "quadros anotados")} até q${player.dados.q0 + i}`;
    $(".bf-conta").innerHTML = `
      <div><b>${pct(c.pertoBruta, c.anotados)}</b><span>bruta perto da bola</span></div>
      <div><b>${pct(c.pertoFiltrada, c.anotados)}</b><span>filtrada perto da bola</span></div>
      <div><b>${c.perdidos}</b><span>perdidos pela filtrada</span></div>
      <div><b>${c.recuperados}</b><span>recuperados pela filtrada</span></div>`;
  };

  // o ponteiro no gráfico (até o quadro já revelado): o cursor e a dica naquele quadro; fora dele, o cursor volta ao
  // quadro do vídeo
  function apontar(k) {
    grafico.cursor(k ?? player.i);
    if (k === null) {
      dica.hidden = true;
      return;
    }
    const s = player.saida(k), a = comp.anot[k];
    const ate = (p) => (p !== null && a !== null ? `, a ${f1(Math.hypot(p[0] - a[0], p[1] - a[1]))} px` : "");
    const px = (v) => (v === null ? "–" : `${f0(v)} px`);
    preencherDica(dica, `q${player.dados.q0 + k} · ${curto(k / player.fps)} s · ${ESTADO[s.status]}`, [
      [cor.branco, px(alturas.anot[k]), "anotação"],
      [cor.medicao, px(alturas.bruta[k]), `bruta${ate(comp.bruta[k])}`],
      [cor.estimativa, px(alturas.filtrada[k]), `filtrada${ate(filtrada(s))}`],
    ]);
    posicionarDica(dica, grafico, grafico.x(k), grafico.A / 2);
  }

  modelo.addEventListener("mousedown", (e) => { if (e.target.closest("button")) e.preventDefault(); });
  modelo.addEventListener("click", (e) => {
    const b = e.target.closest("[data-modelo]");
    if (b) player.rodar({ modelo: b.dataset.modelo, ...PADROES[b.dataset.modelo] });
  });

  // a legenda embaixo do vídeo tira e põe cada marcação dele (player.mostrarMarcacoes); o último botão, todas: tira
  // se estão todas no vídeo e, senão, põe as que faltam
  const marcacoes = $(".marcacoes"), todas = marcacoes.querySelector(".todas");
  const itens = [...marcacoes.querySelectorAll("[data-marcacao]")], nomes = itens.map((b) => b.dataset.marcacao);
  const legenda = () => {
    for (const b of itens) b.setAttribute("aria-pressed", !player.ocultas.has(b.dataset.marcacao));
    todas.textContent = player.ocultas.size ? "Pôr todas" : "Tirar todas";
  };
  marcacoes.addEventListener("mousedown", (e) => { if (e.target.closest("button")) e.preventDefault(); });
  marcacoes.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b === todas) player.mostrarMarcacoes(nomes, player.ocultas.size > 0);
    else player.mostrarMarcacoes([b.dataset.marcacao], player.ocultas.has(b.dataset.marcacao));
    legenda();
  });
  legenda();

  // a Tabela 2 do relatório, com a linha do modelo escolhido em destaque
  return carregarResultados().then((r) => {
    const t = r.tabelas["2"];
    $(".tabela-2").innerHTML = tabelaHtml(t, (l) => {
      const m = /\b(CV|CA)\b/.exec(l[0].texto)?.[1].toLowerCase();
      return m ? ` data-modelo="${m}"${m === player.cfg.modelo ? ' class="ativa"' : ""}` : "";
    });
  });
}

// ------------------------------------------------------------------ slide 13: os experimentos
export async function montarExperimentos(raiz) {
  const r = await carregarResultados(), cor = cores();
  const porModelo = { cv: cor.medicao, ca: cor.estimativa };      // as mesmas cores nos três painéis
  painelSigma(raiz.querySelector('[data-exp="sigma"]'), r.tabelas["3"], porModelo);
  painelOclusoes(raiz.querySelector('[data-exp="oclusoes"]'), r.tabelas["4"], porModelo);
  painelEscuro(raiz.querySelector('[data-exp="escuro"]'), r.erro_k, porModelo);
}

// a dica de um ponto de um GraficoXY, ao lado dele
function dicaDoPonto(el, grafico, conteudo) {
  const dica = el.querySelector(".dica");
  grafico.aoApontar = (p) => {
    if (p === null) {
      dica.hidden = true;
      return;
    }
    preencherDica(dica, ...conteudo(p));
    posicionarDica(dica, grafico, ...grafico.posicao(p));
  };
}

// 1. σd: o tremor que passa (V03) e o atraso nos voos (V02) dos três níveis de cada modelo (Tabela 3)
function painelSigma(el, t3, cor) {
  const g = new GraficoXY(el.querySelector(".exp-grafico"), {
    largura: 533, altura: 380,
    x: { dominio: [0, 60], ticks: [0, 10, 20, 30, 40, 50, 60], formato: (v) => `${v}%`, titulo: "tremor que passa (V03)" },
    y: { dominio: [-1, 5], ticks: [-1, 0, 1, 2, 3, 4, 5], formato: f0, titulo: "atraso nos voos (quadros)" },
  });
  const grupos = { cv: { cor: cor.cv, ligar: true, pontos: [] }, ca: { cor: cor.ca, ligar: true, pontos: [] } };
  for (const l of t3.linhas) {
    const m = l[0].texto.startsWith("CV") ? "cv" : "ca", nota = l[2].texto.includes("*");
    grupos[m].pontos.push({
      x: l[1].numeros[0], y: l[2].numeros[0], oco: nota, rotulo: `${l[0].numeros[0]}${nota ? "*" : ""}`,
      lado: m === "cv" ? "acima" : "abaixo", linha: l, nome: l[0].texto,
    });
  }
  g.atualizar({ grupos: [grupos.cv, grupos.ca] });
  dicaDoPonto(el, g, (p) => [p.nome, [
    [p.grupo.cor, p.linha[1].texto, "do tremor passa (V03)"],
    [null, p.linha[2].texto, "quadros de atraso nos voos"],
    [null, p.linha[3].texto, "da bola medida no V04"],
    [null, p.linha[5].texto, "de raio da busca, após 10 quadros no escuro"],
  ]]);
}

// 2. As oclusões da Tabela 4: a distância da predição até a bola quando ela reaparece, dividida pelo raio da região de
// busca. Abaixo de 1, a bola volta dentro da busca e a mesma trilha a reencontra.
function painelOclusoes(el, t4, cor) {
  const g = new GraficoXY(el.querySelector(".exp-grafico"), {
    largura: 533, altura: 380,
    x: { dominio: [0, 48], ticks: [0, 10, 20, 30, 40], formato: f0, titulo: "quadros escondidos" },
    y: { dominio: [0, 4.2], ticks: [0, 1, 2, 3, 4], formato: f0, titulo: "distância ÷ raio da busca" },
  });
  const DESFECHO = { mesma: "mesma trilha", nova: "trilha nova" };
  const grupos = [{ cor: cor.cv, nome: "CV 800", pontos: [] }, { cor: cor.ca, nome: "CA 6000", pontos: [] }];
  let caso = "";
  for (const l of t4.linhas) {
    if (l[0].texto) caso = l[0].texto;
    const forma = caso.startsWith("Rolando") ? "circulo" : caso.startsWith("Quique") ? "losango" : "triangulo";
    const q = l[1].numeros[0];
    [[l[4], l[5]], [l[6], l[7]]].forEach(([dr, desfecho], i) => {
      if (dr.numeros.length !== 2) return;                        // "—": o caso não foi rodado com o CA
      const [d, raio] = dr.numeros;
      grupos[i].pontos.push({ x: q, y: d / raio, forma, caso, q, d, raio, desfecho: DESFECHO[desfecho.texto] ?? desfecho.texto });
    });
  }
  g.atualizar({ grupos, referencias: [{ y: 1, acima: "↑ trilha nova", abaixo: "↓ mesma trilha" }] });
  dicaDoPonto(el, g, (p) => [`${p.grupo.nome} · ${p.caso}, ${p.q} quadros`, [
    [p.grupo.cor, `${curto(p.d)} px`, "da predição até a bola, ao reaparecer"],   // a precisão da Tabela 4
    [null, `${curto(p.raio)} px`, "de raio da região de busca"],
    [null, p.desfecho, p.q === 45 ? "(com max-dark 60)" : ""],
  ]]);
}

// 3. Depois de k quadros no escuro, a porcentagem das vezes em que a bola ainda está dentro da região de busca, em
// três cenas. Só os k com pelo menos 10 pares (no voo, poucos voos duram mais de 20 quadros).
function painelEscuro(el, erroK, cor) {
  const n = 31, MINIMO = 10;
  const g = new GraficoTempo(el.querySelector(".exp-grafico"), {
    n, dominio: [0, 100], largura: 533, altura: 380, passoX: 5, rotuloX: f0,
    titulos: ["quadros no escuro (k)", "bola dentro da busca (%)"],
  });
  const MODELOS = [["CV 800", cor.cv], ["CA 6000", cor.ca]];
  const botoes = el.querySelector(".botoes"), dica = el.querySelector(".dica");
  let cena = "voo", linhas = null;
  function desenhar() {
    linhas = MODELOS.map(([m]) => {
      const v = Array(n).fill(null);
      for (const r of erroK[cena][m]) if (r.pares >= MINIMO) v[r.k] = r;
      return v;
    });
    g.atualizar({ series: MODELOS.map(([, c], i) => ({ cor: c, valores: linhas[i].map((r) => r && r.dentro_pct) })) });
    botoes.querySelectorAll("[data-cena]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.cena === cena));
  }
  g.aoApontar = (k) => {
    g.cursor(k);
    if (k === null || linhas.every((v) => v[k] === null)) {
      dica.hidden = true;
      return;
    }
    preencherDica(dica, `${plural(k, "quadro", "quadros")} no escuro`, MODELOS.map(([m, c], i) => {
      const r = linhas[i][k];
      return [c, r ? `${f0(r.dentro_pct)}%` : "–", r ? `${m}: erro ${f0(r.mediana)} px, raio ${f0(r.raio)} px` : m];
    }));
    posicionarDica(dica, g, g.x(k), g.A / 2);
  };
  botoes.addEventListener("mousedown", (e) => { if (e.target.closest("button")) e.preventDefault(); });
  botoes.addEventListener("click", (e) => {
    const b = e.target.closest("[data-cena]");
    if (!b) return;
    cena = b.dataset.cena;
    desenhar();
  });
  desenhar();
}

