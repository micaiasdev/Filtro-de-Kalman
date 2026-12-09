// Slide "Filtro ao vivo no vídeo": o painel ao lado do player. Cada mudança de modelo, σd, σm ou max-dark roda o
// rastreador de novo sobre todos os candidatos do trecho e redesenha o quadro na tela. Os controles do filtro
// (ligarControles) servem também ao laboratório do slide 8.
import { PADROES } from "./player.js";

// os três níveis de σd de cada modelo no experimento (ii) (CONFIGS_II do experimentos.py)
const ATALHOS = {
  cv: { elefante: 100, intermediario: 800, peixinho: 5000 },
  ca: { elefante: 200, intermediario: 6000, peixinho: 80000 },
};
const FAIXA_SIGMA_D = { cv: [30, 30000], ca: [60, 300000] };   // o controle anda em escala logarítmica
const UNIDADE = { cv: "px/s²", ca: "px/s³" };
const ESTADO = {
  medido: "Medida", no_escuro: "No escuro", perdido: "Perdida", nova_trilha: "Trilha nova", procurando: "Procurando",
};

// 2 algarismos significativos: o controle cai em 100, 800, 6000... e não em 6013
const redondo = (v) => Number(v.toPrecision(2));
export const plural = (n, um, varios) => `${n} ${n === 1 ? um : varios}`;

/**
 * Liga os controles do filtro de um painel (modelo, σd com os atalhos, σm e max-dark) a um alvo com `cfg` e
 * `rodar(mudancas)`: o player deste slide ou o laboratório do slide 8. Os ids são `${prefixo}-sigma-d` e assim por
 * diante, e os dois slides mudam o filtro do mesmo jeito.
 */
export function ligarControles(painel, alvo, prefixo) {
  const $ = (s) => painel.querySelector(s);
  const sigmaD = $(`#${prefixo}-sigma-d`), sigmaM = $(`#${prefixo}-sigma-m`), maxDark = $(`#${prefixo}-max-dark`);

  const posicao = (v, [a, b]) => Math.log(v / a) / Math.log(b / a);
  const valor = (t, [a, b]) => redondo(a * (b / a) ** t);

  // o painel mostra a configuração do alvo
  function mostrarCfg() {
    const { modelo, sigmaD: sd, sigmaM: sm, maxDark: md } = alvo.cfg;
    painel.querySelectorAll("[data-modelo]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.modelo === modelo));
    sigmaD.value = posicao(sd, FAIXA_SIGMA_D[modelo]);
    $(`#${prefixo}-sigma-d-valor`).textContent = `${sd} ${UNIDADE[modelo]}`;
    sigmaD.setAttribute("aria-valuetext", `${sd} ${UNIDADE[modelo]}`);    // e não a posição na escala log
    painel.querySelectorAll("[data-atalho]").forEach((b) =>
      b.setAttribute("aria-pressed", ATALHOS[modelo][b.dataset.atalho] === sd));
    sigmaM.value = sm;
    $(`#${prefixo}-sigma-m-valor`).textContent = `${String(sm).replace(".", ",")} px`;
    maxDark.value = md;
    $(`#${prefixo}-max-dark-valor`).textContent = plural(md, "quadro", "quadros");
  }

  function mudar(mudancas) {
    alvo.rodar(mudancas);
    mostrarCfg();
  }

  painel.addEventListener("mousedown", (e) => { if (e.target.closest("button")) e.preventDefault(); });
  painel.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (b?.dataset.modelo) mudar({ modelo: b.dataset.modelo, ...PADROES[b.dataset.modelo] });
    else if (b?.dataset.atalho) mudar({ sigmaD: ATALHOS[alvo.cfg.modelo][b.dataset.atalho] });
  });
  sigmaD.addEventListener("input", () => mudar({ sigmaD: valor(Number(sigmaD.value), FAIXA_SIGMA_D[alvo.cfg.modelo]) }));
  sigmaM.addEventListener("input", () => mudar({ sigmaM: Number(sigmaM.value) }));
  maxDark.addEventListener("input", () => mudar({ maxDark: Number(maxDark.value) }));
  // solto o controle, as setas voltam a passar os slides
  for (const controle of [sigmaD, sigmaM, maxDark]) controle.addEventListener("change", () => controle.blur());
  mostrarCfg();
}

export function montarAoVivo(painel, player) {
  const $ = (s) => painel.querySelector(s);
  ligarControles(painel, player, "av");

  // a jogada inteira, a cada rodada: quantos quadros em cada estado e o erro contra a anotação
  const anot = new Map();
  player.aoRodar = () => {
    if (anot.size === 0) for (const [k, x, y] of player.dados.anot) anot.set(k, [x, y]);
    const conta = { medido: 0, no_escuro: 0, nova_trilha: 0, perdido: 0, procurando: 0 }, erros = [];
    for (let i = 0; i < player.n; i++) {
      const s = player.saida(i), a = anot.get(player.dados.q0 + i);
      conta[s.status] += 1;
      if (a && s.est !== null) erros.push(Math.hypot(s.est[0] - a[0], s.est[1] - a[1]));
    }
    erros.sort((p, q) => p - q);
    const mediana = erros.length ? erros[erros.length >> 1].toFixed(1).replace(".", ",") : "–";
    $("#av-resumo").innerHTML = `
      <div><b>${conta.medido}</b><span>medida</span></div>
      <div><b>${conta.no_escuro + conta.perdido}</b><span>no escuro</span></div>
      <div><b>${conta.nova_trilha}</b><span>trilhas novas</span></div>
      <div><b>${mediana} px</b><span>erro mediano</span></div>`;
  };

  // o quadro na tela
  player.aoQuadro = (i, s) => {
    const estado = $("#av-estado");
    estado.dataset.status = s.status;
    estado.textContent = s.status === "no_escuro" ? `${ESTADO.no_escuro} ${s.dark}/${player.cfg.maxDark}` : ESTADO[s.status];
    const n = player.dados.cands[player.desloc + i].length;
    const partes = [`q${player.dados.q0 + i}`, n ? plural(n, "candidato", "candidatos") : "detector sem a bola"];
    if (s.rejected.length) partes.push(plural(s.rejected.length, "descartado", "descartados"));
    if (s.gate) partes.push(`busca: raio ${s.gate[1][0].toFixed(0)} px`);
    $("#av-detalhe").textContent = partes.join(" · ");
  };
}
