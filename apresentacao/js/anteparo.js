// Slide "Anteparo arrastável": um retângulo cinza sobre o vídeo, que se arrasta e se redimensiona, esconde a bola
// do detector (oclusao.js). A cada mudança, o rastreador roda de novo sobre o trecho inteiro, e o painel mostra o
// que aconteceu atrás do anteparo, com as definições da Tabela 4 do relatório: quantos quadros a bola ficou
// escondida, o erro da estimativa contra a bola sem anteparo e o desfecho.
import { PADROES, carregarTrecho } from "./player.js";
import { DESFECHO, medirOclusao, referencia } from "./oclusao.js";

// os anteparos da Tabela 4 de cada trecho, pelo número de quadros escondidos (o v03_45_md60 é o v03_45 com
// max-dark 60: basta mexer no controle)
const CASOS = {
  v03_rolando: [["v03_10", "10"], ["v03_20", "20"], ["v03_30", "30"], ["v03_45", "45"], ["v03_parada", "79 · parada"]],
  v02_quiques: [["v02_subida_4", "4 · subida"], ["v02_apice_8", "8 · ápice"], ["v02_apice_12", "12 · ápice"],
                ["v02_apice_16", "16 · ápice"], ["v02_quique", "6 · quique"]],
};
const INICIAL = { v03_rolando: "v03_10", v02_quiques: "v02_apice_12" };
const MIN = 11;               // x1 − x0 e y1 − y0 mínimos: 12 pixels do vídeo de lado, como o menor da Tabela 4
const PASSO = 4;              // pixels por toque de seta

const px = (v) => (v === null ? "–" : `${v.toFixed(1).replace(".", ",")} px`);
const plural = (n, um, varios) => `${n} ${n === 1 ? um : varios}`;
const iguais = (a, b) => a.every((v, i) => v === b[i]);
const limitar = (v, a, b) => Math.max(a, Math.min(b, v));

/** O que a trilha fez quando a bola voltou, numa frase. */
function explicar(m, maxDark, q1) {
  const volta = `A bola volta em q${m.v0}`, pega = `q${m.v0 + m.atraso}`;
  if (m.desfecho === "mesma") return `${volta}, e a mesma trilha a mede ${m.atraso === 0 ? "no mesmo quadro" : `em ${pega}`}.`;
  if (m.desfecho === "nova") return `${volta} fora da região de busca; uma trilha nova nasce nela e assume em ${pega}.`;
  if (m.desfecho === "perdida") {
    return `Com mais de ${plural(maxDark, "quadro", "quadros")} no escuro, a trilha é apagada; a busca recomeça e acha a bola em ${pega}.`;
  }
  if (m.v0 === null) return "A bola não volta a aparecer até o fim do trecho.";
  return `${volta}, mas nenhuma trilha a mede ${m.v0 + 40 > q1 ? "até o fim do trecho" : "nos 40 quadros seguintes"}.`;
}

export function montarAnteparo(painel, player) {
  const $ = (s) => painel.querySelector(s);
  const maxDark = $("#an-max-dark");
  const retangulo = criarRetangulo(player);
  let ref = [];                                    // a bola sem anteparo em cada quadro (oclusao.referencia)

  Object.assign(player.cfg, { modelo: "cv", ...PADROES.cv });   // CV, σd 800 e max-dark 30: os da Tabela 4
  carregarTrecho("v02_quiques").catch(() => {});                 // o outro trecho já vem, para a troca ser rápida
  const caso = (id) => player.dados.anteparos.find((a) => a.caso === id);

  // trecho novo: os botões dos anteparos dele, e o primeiro
  player.aoCarregar = () => {
    painel.querySelectorAll("[data-trecho]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.trecho === player.trecho));
    $("#an-casos").innerHTML = CASOS[player.trecho].map(([id, rotulo]) => `<button data-caso="${id}">${rotulo}</button>`).join("");
    player.cfg.anteparo = [...caso(INICIAL[player.trecho]).anteparo];
  };

  // a cada rodada: o retângulo, os controles e o que aconteceu atrás dele
  player.aoRodar = () => {
    const { dados, cfg } = player;
    retangulo.mostrar(cfg.anteparo);
    ref = referencia(dados.cands, cfg.anteparo);
    const m = medirOclusao(dados, ref, player.saidas);
    painel.querySelectorAll("[data-modelo]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.modelo === cfg.modelo));
    painel.querySelectorAll("[data-caso]").forEach((b) =>
      b.setAttribute("aria-pressed", iguais(caso(b.dataset.caso).anteparo, cfg.anteparo)));
    maxDark.value = cfg.maxDark;
    $("#an-max-dark-valor").textContent = plural(cfg.maxDark, "quadro", "quadros");
    const chip = $("#an-desfecho");
    chip.dataset.desfecho = m?.desfecho ?? "nada";
    chip.textContent = m ? DESFECHO[m.desfecho] : "Bola à vista";
    $("#an-detalhe").textContent = m ? `Escondida de q${m.h0} a q${m.h1}. ${explicar(m, cfg.maxDark, dados.q1)}`
      : "O anteparo não esconde a bola em nenhum quadro: arraste-o para o caminho dela.";
    $("#an-resumo").innerHTML = `
      <div><b>${m?.escondidos ?? 0}</b><span>escondidos</span></div>
      <div><b>${m?.soPredicao ?? 0}</b><span>só predição</span></div>
      <div><b>${px(m?.erroMedio ?? null)}</b><span>erro médio</span></div>
      <div><b>${px(m?.erroMax ?? null)}</b><span>erro máximo</span></div>`;
  };

  // por baixo do desenho do filtro: a bola de verdade, tracejada, enquanto o anteparo a esconde
  player.aoDesenhar = (ctx, j) => {
    const b = ref[j];
    if (!b?.escondida) return;
    ctx.save();
    ctx.setLineDash([4, 4]);
    ctx.lineWidth = 2;
    ctx.strokeStyle = "#fff";
    ctx.beginPath();
    ctx.arc(b.x, b.y, b.dia / 2 + 2, 0, 2 * Math.PI);
    ctx.stroke();
    ctx.restore();
  };

  painel.addEventListener("mousedown", (e) => { if (e.target.closest("button")) e.preventDefault(); });
  painel.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (b?.dataset.trecho && b.dataset.trecho !== player.trecho) {
      player.trocarTrecho(b.dataset.trecho).catch((erro) => console.error(erro));
    } else if (b?.dataset.caso) {
      player.rodar({ anteparo: [...caso(b.dataset.caso).anteparo] });
      player.irPara(player.de);                    // do início do trecho, a bola ainda chega ao anteparo
    } else if (b?.dataset.modelo) {
      player.rodar({ modelo: b.dataset.modelo, sigmaD: PADROES[b.dataset.modelo].sigmaD });
    }
  });
  maxDark.addEventListener("input", () => player.rodar({ maxDark: Number(maxDark.value) }));
  maxDark.addEventListener("change", () => maxDark.blur());   // solto o controle, as setas voltam aos slides
}

/** O retângulo sobre o vídeo, entre o vídeo e o desenho do filtro: arrastar move, os cantos redimensionam. */
function criarRetangulo(player) {
  const quadro = player.raiz.querySelector(".quadro");
  const el = document.createElement("div");
  el.className = "anteparo";
  el.tabIndex = 0;
  el.dataset.preventSwipe = "";                   // o reveal.js não passa o slide num arrasto pela tela de toque
  el.setAttribute("role", "application");
  el.setAttribute("aria-roledescription", "anteparo");
  el.setAttribute("aria-label",
    "Anteparo: com o foco nele, as setas o movem, Shift e as setas mudam o tamanho, e Esc devolve as setas aos slides");
  el.innerHTML = ["nw", "ne", "sw", "se"].map((c) => `<span class="alca" data-alca="${c}"></span>`).join("");
  quadro.insertBefore(el, player.tela);

  let rect = null, agendado = null;
  function mostrar(r) {
    rect = r;
    const { largura: w, altura: h } = player.dados;
    Object.assign(el.style, {
      left: `${(100 * r[0]) / w}%`, top: `${(100 * r[1]) / h}%`,
      width: `${(100 * (r[2] - r[0] + 1)) / w}%`, height: `${(100 * (r[3] - r[1] + 1)) / h}%`,
    });
  }
  // o retângulo anda na hora; o rastreador roda no máximo uma vez por quadro da tela
  function mudar(r) {
    mostrar(r);
    agendado ??= requestAnimationFrame(() => {
      agendado = null;
      player.rodar({ anteparo: rect });
    });
  }
  const mover = (r, dx, dy) => {
    const { largura: w, altura: h } = player.dados;
    dx = limitar(dx, -r[0], w - 1 - r[2]);
    dy = limitar(dy, -r[1], h - 1 - r[3]);
    return [r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy];
  };
  const esticar = (r, canto, dx, dy) => {
    const { largura: w, altura: h } = player.dados;
    const [x0, y0, x1, y1] = r;
    return [canto.includes("w") ? limitar(x0 + dx, 0, x1 - MIN) : x0,
            canto.includes("n") ? limitar(y0 + dy, 0, y1 - MIN) : y0,
            canto.includes("e") ? limitar(x1 + dx, x0 + MIN, w - 1) : x1,
            canto.includes("s") ? limitar(y1 + dy, y0 + MIN, h - 1) : y1];
  };
  // da tela para os pixels do vídeo (o retângulo do quadro na tela já inclui a escala do palco do reveal.js)
  const noVideo = (e) => {
    const c = quadro.getBoundingClientRect();
    return [((e.clientX - c.left) / c.width) * player.dados.largura, ((e.clientY - c.top) / c.height) * player.dados.altura];
  };

  el.addEventListener("pointerdown", (e) => {
    if (e.button !== 0 || rect === null) return;
    e.preventDefault();                           // sem foco: as setas continuam passando os slides
    el.setPointerCapture(e.pointerId);
    const canto = e.target.dataset.alca, r0 = rect, p0 = noVideo(e);
    el.classList.add("arrastando");
    const arrastar = (ev) => {
      const p = noVideo(ev), dx = Math.round(p[0] - p0[0]), dy = Math.round(p[1] - p0[1]);
      mudar(canto ? esticar(r0, canto, dx, dy) : mover(r0, dx, dy));
    };
    const soltar = () => {
      el.removeEventListener("pointermove", arrastar);
      el.removeEventListener("pointerup", soltar);
      el.removeEventListener("pointercancel", soltar);
      el.classList.remove("arrastando");
    };
    el.addEventListener("pointermove", arrastar);
    el.addEventListener("pointerup", soltar);
    el.addEventListener("pointercancel", soltar);
  });

  const SETAS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
  el.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      e.stopPropagation();                        // e o reveal.js não abre a visão geral
      el.blur();
      return;
    }
    const d = SETAS[e.key];
    if (!d || rect === null) return;
    e.preventDefault();
    e.stopPropagation();                          // com o foco no anteparo, as setas são dele
    const [dx, dy] = [d[0] * PASSO, d[1] * PASSO];
    mudar(e.shiftKey ? esticar(rect, "se", dx, dy) : mover(rect, dx, dy));
  });

  return { mostrar };
}
