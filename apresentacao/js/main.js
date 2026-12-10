// Entrada da apresentação: monta o topo de cada slide (marca e aba das seções), os players de vídeo e as
// demonstrações, tira os slides ocultos, inicia o reveal.js e liga o painel dos slides (M) e o cronômetro.
import Reveal from "https://cdn.jsdelivr.net/npm/reveal.js@5.2.1/dist/reveal.esm.js";
import RevealNotes from "https://cdn.jsdelivr.net/npm/reveal.js@5.2.1/plugin/notes/notes.esm.js";
import RevealMath from "https://cdn.jsdelivr.net/npm/reveal.js@5.2.1/plugin/math/math.esm.js";
import { Player, slideAtual, teclaDoPlayer } from "./player.js";
import { montarAoVivo } from "./ao-vivo.js";
import { montarAnteparo } from "./anteparo.js";
import { montarLab } from "./lab.js";
import { montarBrutaFiltrada, montarExperimentos } from "./resultados.js";
import { prepararOcultos, ligarOcultos } from "./ocultos.js";
import { montarCronometro } from "./cronometro.js";

// data-secao de cada <section> -> rótulo na aba
const SECOES = [
  ["inicio", "Início"],
  ["metodologia", "Metodologia"],
  ["demos", "Demonstrações"],
  ["resultados", "Resultados"],
  ["conclusao", "Conclusão"],
];

// trajetória pontilhada terminando na bola: a marca no canto, no lugar do logotipo do modelo
const MARCA = `<svg width="54" height="40" viewBox="0 0 54 40" aria-hidden="true">
  <path d="M4 36 Q 20 -4 44 22" fill="none" stroke="#ffa621" stroke-width="3" stroke-linecap="round" stroke-dasharray="0.1 7"/>
  <circle cx="45" cy="24" r="7" fill="#ffa621"/></svg>`;

/** irParaSecao(chave): o clique numa aba, com o data-secao dela. */
function montarTopo(slides, irParaSecao) {
  for (const s of slides) {
    const topo = document.createElement("header");
    topo.className = "topo";
    const abas = SECOES.map(([chave, rotulo]) =>
      `<li data-ir="${chave}"${chave === s.dataset.secao ? ' class="ativa"' : ""}>${rotulo}</li>`).join("");
    topo.innerHTML = `<div class="marca">${MARCA}<span>UFPI · Visão Computacional</span></div>
      <nav class="abas"><ul>${abas}</ul></nav>`;
    topo.addEventListener("click", (e) => {
      const chave = e.target.closest("li")?.dataset.ir;
      if (chave) irParaSecao(chave);
    });
    s.prepend(topo);
  }
}

const deck = new Reveal(document.querySelector(".reveal"), {
  width: 1920,
  height: 1080,
  margin: 0,
  minScale: 0.05,
  maxScale: 4,
  center: false,
  hash: true,
  controls: false,
  progress: true,
  slideNumber: "c/t",
  transition: "fade",
  transitionSpeed: "fast",
  backgroundTransition: "none",
  katex: { version: "0.16.47" },
  // no PDF de reserva (?print-pdf), um slide por página, com os painéis do slide 13 já revelados
  pdfSeparateFragments: false,
  pdfMaxPagesPerSlide: 1,
  plugins: [RevealNotes, RevealMath.KaTeX],
  // com o painel dos slides (M) aberto, as teclas são dele; nos slides com um player de controles, o espaço, J, K,
  // L, H, a vírgula e o ponto são do vídeo
  keyboardCondition: (e) => !document.querySelector("dialog[open]") && !teclaDoPlayer(e),
});

const secoes = [...document.querySelectorAll(".reveal .slides > section")];
// a aba leva ao primeiro slide da seção que está na apresentação (os ocultos ficam fora)
montarTopo(secoes, (chave) => {
  const alvo = deck.getHorizontalSlides().find((s) => s.dataset.secao === chave);
  if (alvo) deck.slide(deck.getIndices(alvo).h);
});

const players = new Map([...document.querySelectorAll(".player[data-trecho]")].map((el) => [el, new Player(el)]));
// cada demonstração: o painel e o player do slide
const demo = (id) => {
  const el = document.getElementById(id);
  return [el.querySelector(".painel"), players.get(el.querySelector(".player"))];
};
montarAoVivo(...demo("demo-ao-vivo"));
montarAnteparo(...demo("demo-anteparo"));
montarLab(document.getElementById("demo-lab")).catch((erro) => console.error(erro));
const jogada = document.getElementById("res-jogada");
const playerJogada = players.get(jogada.querySelector(".player"));
montarBrutaFiltrada(jogada, playerJogada).catch((erro) => console.error(erro));
montarExperimentos(document.getElementById("res-experimentos")).catch((erro) => console.error(erro));
for (const p of players.values()) {
  p.iniciar()
    // no PDF de reserva, a jogada dos resultados aparece inteira: o vídeo no fim, o gráfico completo e as
    // contagens finais (o isPrintView já vale aqui: o initialize, logo abaixo, o define antes de um trecho chegar)
    .then(() => { if (p === playerJogada && deck.isPrintView()) p.irPara(p.n - 1); })
    .catch((erro) => console.error(erro));
}
// os slides ocultos saem só agora, com tudo montado, e antes do initialize
prepararOcultos(secoes);

await deck.initialize();
slideAtual(deck.getCurrentSlide());
deck.on("slidechanged", (e) => slideAtual(e.currentSlide));

/** As abas das seções sem nenhum slide na apresentação ficam apagadas. */
function marcarAbas() {
  const presentes = new Set(deck.getHorizontalSlides().map((s) => s.dataset.secao));
  for (const li of document.querySelectorAll(".topo li[data-ir]")) li.classList.toggle("vazia", !presentes.has(li.dataset.ir));
}
marcarAbas();
const cronometro = montarCronometro(deck);
ligarOcultos(deck, new Map(SECOES), () => {
  slideAtual(deck.getCurrentSlide());   // a reancoragem nem sempre dispara o slidechanged
  marcarAbas();
  cronometro?.atualizar();
});

// O navegador só baixa uma fonte quando um texto visível a usa, e o KaTeX esconde o texto até ela chegar:
// sem isto, a fórmula de um slide aparece com letras faltando na primeira visita. Baixa as do KaTeX já.
for (const fonte of ["1em KaTeX_Main", "bold 1em KaTeX_Main", "italic 1em KaTeX_Math", "1em KaTeX_SansSerif",
                     "1em KaTeX_Size1", "1em KaTeX_Size2", "1em KaTeX_AMS"]) {
  document.fonts.load(fonte);
}
window.deck = deck; // para depurar pelo console
window.players = players;
