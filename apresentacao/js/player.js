// Player dos trechos de vídeo: o <video> com uma tela (canvas) por cima, onde o rastreador em JavaScript
// desenha o que fez em cada quadro, com as formas do track.py:
//   anel azul: medição do detector     cruz vermelha: predição     elipse vermelha: região de busca
//   ponto âmbar: estimativa            linha âmbar: trilha         anel cinza: candidato descartado
// O vídeo do trecho começa no quadro q0 do MOV; os candidatos do JSON começam antes, em pre, para a trilha já
// chegar formada ao primeiro quadro do vídeo. Com um anteparo na configuração, o rastreador roda sobre os
// candidatos com o anteparo pintado (oclusao.js).
import { rodar_rastreador } from "./tracker.js";
import { esconder } from "./oclusao.js";

// padrões de cada modelo, como no track.py (o σd tem unidade diferente em cada um)
export const PADROES = { ca: { sigmaD: 6000, maxDark: 20 }, cv: { sigmaD: 800, maxDark: 30 } };
const TRILHA = 60;            // quadros de trilha, como no track.py
const ESCALA = 2;             // a tela tem o dobro da resolução do vídeo, para o desenho sair nítido no telão

// ------------------------------------------------------------------ teclado
// Nos slides com um player de controles, estas teclas são do vídeo; o reveal.js as deixa passar (main.js).
const TECLAS = {
  " ": (p) => p.alternar(), k: (p) => p.alternar(),
  j: (p) => p.avancar(-10), l: (p) => p.avancar(10),
  ",": (p) => p.avancar(-1), ".": (p) => p.avancar(1),
  h: (p) => p.irPara(p.de),
};
const todos = [];
let corrente = null;          // o slide na tela
let ativo = null;             // o player que recebe o teclado: o do slide atual, se tiver controles

/** A tecla é do player do slide atual? Não com um diálogo aberto por cima (o painel dos slides, tecla M). A janela
 *  do apresentador repassa as teclas ao iframe só com o keyCode, sem o key: essas ficam com o reveal.js. */
export function teclaDoPlayer(e) {
  return ativo !== null && !e.ctrlKey && !e.altKey && !e.metaKey && e.key?.toLowerCase() in TECLAS
    && !document.querySelector("dialog[open]");
}

document.addEventListener("keydown", (e) => {
  if (!teclaDoPlayer(e)) return;
  e.preventDefault();
  TECLAS[e.key.toLowerCase()](ativo);
});

/** Chamado a cada troca de slide: o teclado passa ao player com controles desse slide, os players com autoplay
 *  dele tocam e os dos outros slides param. (O autoplay do reveal.js não serve: ele volta o vídeo ao tempo 0.) */
export function slideAtual(slide) {
  corrente = slide;
  ativo = todos.find((p) => p.controles && slide.contains(p.raiz)) ?? null;
  for (const p of todos) {
    if (!slide.contains(p.raiz)) p.video.pause();
    else if (p.autoplay) p.tocar();
  }
}

// ------------------------------------------------------------------ trechos
const trechos = new Map();

/** Baixa os dados e o vídeo de um trecho, uma vez só. O vídeo vira um Blob na memória: assim avançar e voltar
 *  funciona com qualquer servidor, mesmo sem pedidos parciais (Range), como o do abrir.py. */
export function carregarTrecho(nome) {
  if (!trechos.has(nome)) {
    const baixar = (url, tipo) => fetch(url).then((r) => {
      if (!r.ok) throw new Error(`${url} (${r.status})`);
      return r[tipo]();
    });
    trechos.set(nome, Promise.all([baixar(`dados/${nome}.json`, "json"), baixar(`videos/${nome}.mp4`, "blob")])
      .then(([dados, video]) => ({ dados, url: URL.createObjectURL(video) })));
  }
  return trechos.get(nome);
}

// Onde começa a trilha de cada quadro, como no track.py: zera numa trilha nova e quando a bola some de vez;
// guarda as últimas TRILHA estimativas.
function inicioDasTrilhas(saidas) {
  let inicio = null;
  return saidas.map((s, j) => {
    if (s.status === "nova_trilha") inicio = null;
    if (s.est !== null) inicio ??= j;
    else if (s.status === "perdido" || s.status === "procurando") inicio = null;
    return inicio === null ? null : Math.max(inicio, j - TRILHA + 1);
  });
}

const ICONES = {
  inicio: '<svg viewBox="0 0 24 24"><path d="M6 5h2.5v14H6zM19 5v14L9 12z"/></svg>',
  tocar: '<svg viewBox="0 0 24 24"><path d="M7 4.5v15L20 12z"/></svg>',
  pausar: '<svg viewBox="0 0 24 24"><path d="M6.5 5h4v14h-4zM13.5 5h4v14h-4z"/></svg>',
};

const TRANSPORTE = `<div class="transporte">
  <button data-acao="inicio" title="Início do trecho (H)" aria-label="Início do trecho">${ICONES.inicio}</button>
  <button data-acao="-10" title="10 quadros para trás (J)">−10</button>
  <button data-acao="-1" title="1 quadro para trás (vírgula)">−1</button>
  <button data-acao="tocar" class="tocar" title="Tocar ou pausar (espaço ou K)" aria-label="Tocar">${ICONES.tocar}</button>
  <button data-acao="+1" title="1 quadro para a frente (ponto)">+1</button>
  <button data-acao="+10" title="10 quadros para a frente (L)">+10</button>
  <input type="range" class="linha-tempo" min="0" value="0" step="1" aria-label="Quadro do trecho">
  <span class="rotulo-quadro"></span>
  <div class="velocidades" role="group" aria-label="Velocidade">
    <button data-vel="0.25">0,25×</button><button data-vel="0.5">0,5×</button><button data-vel="1">1×</button>
  </div>
</div>`;

// ------------------------------------------------------------------ player
export class Player {
  /**
   * raiz: o elemento .player do slide. As opções vêm dos atributos dele:
   *   data-trecho     nome do trecho (apresentacao/dados/<nome>.json e videos/<nome>.mp4)
   *   data-controles  barra de controles e teclado
   *   data-autoplay   toca ao entrar no slide
   *   data-loop       repete; com data-de e data-ate (quadros do MOV), só esse intervalo
   *   data-velocidade velocidade inicial (padrão 1)
   *   data-poster     imagem até o vídeo carregar
   *   data-sem-faixa  sem a faixa "no escuro" embaixo do vídeo
   */
  constructor(raiz) {
    const o = raiz.dataset;
    this.raiz = raiz;
    this.trecho = o.trecho;
    this.controles = "controles" in o;
    this.autoplay = "autoplay" in o;
    this.loop = "loop" in o;
    this.comFaixa = !("semFaixa" in o);
    this.velocidade = Number(o.velocidade ?? 1);
    this.cfg = { modelo: "ca", ...PADROES.ca, sigmaM: 2, anteparo: null };   // anteparo: [x0, y0, x1, y1]
    this.i = 0;                         // quadro do vídeo na tela
    this.pronto = false;                // o vídeo do trecho atual já carregou
    // ganchos para o painel de cada slide
    this.aoCarregar = null;             // () quando chegam os dados de um trecho, antes da primeira rodada
    this.aoRodar = null;                // () a cada rodada nova do rastreador
    this.aoQuadro = null;               // (i, saída do rastreador) a cada quadro mostrado
    this.aoDesenhar = null;             // (ctx, j) antes do desenho do filtro no quadro j do rastreador
    // as marcações que o slide escondeu (mostrarMarcacoes): medicao, predicao, busca, estimativa, descartado, faixa
    this.ocultas = new Set();
    // data-ignore: quem toca e pausa é o slideAtual; sem ele, o reveal.js pausaria o vídeo do slide atual quando
    // um slide é ocultado ou exibido (ocultos.js)
    raiz.innerHTML = `<div class="quadro"><video muted playsinline preload="auto" disablepictureinpicture data-ignore
        ${o.poster ? `poster="${o.poster}"` : ""}></video><canvas></canvas><div class="faixa" hidden></div></div>`
      + (this.controles ? TRANSPORTE : "");
    this.video = raiz.querySelector("video");
    this.tela = raiz.querySelector("canvas");
    this.faixa = raiz.querySelector(".faixa");
    this.video.addEventListener("ended", () => {
      if (!this.loop) return;
      this.#posicionar(this.de);
      this.tocar();
    });
    if (this.controles) this.#montarControles();
    todos.push(this);
  }

  /** Baixa o trecho do data-trecho, roda o rastreador e mostra o primeiro quadro. */
  async iniciar() {
    await this.#carregar(this.trecho);
    if (this.autoplay && corrente?.contains(this.raiz)) this.tocar();
  }

  /** Põe outro trecho na tela, parado no início (o slide do anteparo alterna entre o V03 e o V02). */
  trocarTrecho(nome) {
    this.video.pause();
    return this.#carregar(nome);
  }

  #vez = 0;                             // a troca de trecho mais recente; uma mais nova cancela as anteriores

  async #carregar(nome) {
    const vez = ++this.#vez;
    const quadro = this.raiz.querySelector(".quadro");
    let trecho;
    try {
      trecho = await carregarTrecho(nome);
    } catch (erro) {
      quadro.querySelector(".erro")?.remove();
      quadro.insertAdjacentHTML("beforeend",
        `<p class="erro">Não consegui carregar o trecho: ${erro.message}.<br>Os vídeos não vão para o git; gere-os com
        <code>python src/apresentacao.py videos</code>.</p>`);
      throw erro;
    }
    if (vez !== this.#vez) return;
    quadro.querySelector(".erro")?.remove();
    const { dados, url } = trecho, o = this.raiz.dataset;
    this.pronto = false;
    this.trecho = nome;
    this.dados = dados;
    this.fps = dados.fps;
    this.n = dados.q1 - dados.q0 + 1;          // quadros do vídeo
    this.desloc = dados.q0 - dados.pre;        // o quadro i do vídeo é a saída desloc + i do rastreador
    this.de = o.de ? Number(o.de) - dados.q0 : 0;              // intervalo do loop, em quadros do vídeo
    this.ate = o.ate ? Number(o.ate) - dados.q0 : this.n - 1;
    this.tela.width = dados.largura * ESCALA;
    this.tela.height = dados.altura * ESCALA;
    this.ctx = this.tela.getContext("2d");
    this.ctx.setTransform(ESCALA, 0, 0, ESCALA, 0, 0);
    const css = getComputedStyle(document.documentElement);
    this.cores ??= Object.fromEntries(["medicao", "predicao", "estimativa", "descartado"]
      .map((c) => [c, css.getPropertyValue(`--${c}`).trim()]));
    this.aoCarregar?.();
    this.#calcular();
    const carregou = new Promise((ok) => this.video.addEventListener("loadeddata", ok, { once: true }));
    this.video.src = url;
    await carregou;
    if (vez !== this.#vez) return;
    this.pronto = true;
    this.video.defaultPlaybackRate = this.video.playbackRate = this.velocidade;
    if (this.controles) this.linhaTempo.max = this.n - 1;
    // um aviso de quadro pendente por vez, também depois de trocar o vídeo
    if (this.rvfc !== undefined) this.video.cancelVideoFrameCallback(this.rvfc);
    this.rvfc = this.video.requestVideoFrameCallback(this.#aCadaQuadro);
    this.pedido = this.de;
    this.#posicionar(this.de);
    this.#mostrar(this.de);
  }

  // A cada quadro que o navegador apresenta (mediaTime é o instante do quadro), o desenho do quadro certo.
  // Depois de um irPara(), o aviso de um quadro anterior pode chegar atrasado: até o quadro pedido chegar,
  // os avisos com o vídeo parado são ignorados.
  #aCadaQuadro = (_, meta) => {
    const i = this.apresentado = Math.round(meta.mediaTime * this.fps);
    if (!this.video.paused) {
      this.pedido = null;
      if (this.loop && i >= this.ate) this.#posicionar(this.de);
      this.#mostrar(i);
    } else if (this.pedido === null) this.#mostrar(i);     // o último quadro antes da pausa
    else if (i === this.pedido) this.pedido = null;        // o quadro pedido chegou (já está desenhado)
    this.rvfc = this.video.requestVideoFrameCallback(this.#aCadaQuadro);
  };

  /** Roda o rastreador de novo sobre todos os candidatos, com a configuração atual mais `mudancas`. */
  rodar(mudancas = {}) {
    Object.assign(this.cfg, mudancas);
    if (!this.dados) return;                   // ainda carregando: a primeira rodada já usa a configuração nova
    this.#calcular();
    if (this.pronto) this.#mostrar(this.i);
  }

  #calcular() {
    const { modelo, sigmaD, maxDark, sigmaM, anteparo } = this.cfg;
    const cands = anteparo ? esconder(this.dados.cands, anteparo) : this.dados.cands;
    this.saidas = rodar_rastreador(cands, [modelo, sigmaD, maxDark], 1 / this.fps, sigmaM);
    this.inicios = inicioDasTrilhas(this.saidas);
    this.aoRodar?.();
  }

  /** Saída do rastreador no quadro i do vídeo. */
  saida(i = this.i) { return this.saidas[this.desloc + i]; }

  // ---------------------------------------------------------------- controle do vídeo
  /** Para no quadro i do vídeo. */
  irPara(i) {
    if (!this.pronto) return;
    i = this.pedido = Math.max(0, Math.min(this.n - 1, i));
    this.video.pause();
    this.#posicionar(i);
    this.#mostrar(i);
  }

  avancar(d) { this.irPara(this.i + d); }

  alternar() {
    if (this.video.paused) this.tocar();
    else this.video.pause();
  }

  tocar() {
    if (!this.pronto) return;                        // ainda carregando: iniciar() toca no fim, se for o caso
    this.video.play().catch((erro) => console.warn(`o vídeo de ${this.trecho} não tocou:`, erro.message));
  }

  #posicionar(i) {
    this.video.currentTime = (i + 0.5) / this.fps;   // o meio do quadro: cai nele mesmo com o arredondamento
  }

  definirVelocidade(v) {
    this.velocidade = this.video.defaultPlaybackRate = this.video.playbackRate = v;
    this.raiz.querySelectorAll("[data-vel]").forEach((b) => b.setAttribute("aria-pressed", Number(b.dataset.vel) === v));
  }

  // ---------------------------------------------------------------- desenho
  /** Mostra ou esconde marcações do desenho (os nomes de this.ocultas) e redesenha o quadro na tela. */
  mostrarMarcacoes(nomes, visivel) {
    for (const m of nomes) {
      if (visivel) this.ocultas.delete(m);
      else this.ocultas.add(m);
    }
    if (this.pronto) this.#mostrar(this.i);
  }

  #mostrar(i) {
    this.i = i = Math.max(0, Math.min(this.n - 1, i));
    const j = this.desloc + i, s = this.saidas[j];
    this.#desenhar(j);
    if (this.comFaixa) {
      const escuro = s.status === "no_escuro", perdida = s.status === "perdido";
      this.faixa.hidden = !(escuro || perdida) || this.ocultas.has("faixa");
      this.faixa.classList.toggle("perdida", perdida);
      this.faixa.textContent = escuro ? `NO ESCURO: só a predição (${s.dark}/${this.cfg.maxDark})`
        : "TRILHA PERDIDA: recomeçando a busca";
    }
    if (this.controles) {
      this.linhaTempo.value = i;
      this.rotuloQuadro.textContent = `q${this.dados.q0 + i}`;
      this.linhaTempo.setAttribute("aria-valuetext", `quadro ${this.dados.q0 + i}`);
    }
    this.aoQuadro?.(i, s);
  }

  #desenhar(j) {
    const ctx = this.ctx, s = this.saidas[j], cor = this.cores, ver = (m) => !this.ocultas.has(m);
    const { largura, altura } = this.dados;
    ctx.clearRect(0, 0, largura, altura);
    this.aoDesenhar?.(ctx, j);
    ctx.lineCap = ctx.lineJoin = "round";
    const anel = (p, r, c, w) => {
      ctx.beginPath();
      ctx.arc(p[0], p[1], r, 0, 2 * Math.PI);
      ctx.strokeStyle = c;
      ctx.lineWidth = w;
      ctx.stroke();
    };
    if (ver("descartado")) for (const p of s.rejected) anel(p, 5, cor.descartado, 2);
    if (ver("busca") && s.gate !== null) {
      const [[cx, cy], [a, b], ang] = s.gate;
      if (Math.max(a, b) < 4 * altura) {
        ctx.beginPath();
        ctx.ellipse(cx, cy, a, b, ang * Math.PI / 180, 0, 2 * Math.PI);
        ctx.strokeStyle = cor.predicao;
        ctx.lineWidth = 2;
        ctx.stroke();
      }
    }
    const inicio = this.inicios[j];
    if (ver("estimativa") && inicio !== null && j > inicio) {
      ctx.beginPath();
      for (let k = inicio; k <= j; k++) ctx.lineTo(...this.saidas[k].est);
      ctx.strokeStyle = cor.estimativa;
      ctx.lineWidth = 2.5;
      ctx.stroke();
    }
    if (ver("medicao") && s.meas !== null) anel(s.meas, 10, cor.medicao, 2.5);
    if (ver("predicao") && s.pred !== null) {
      const [x, y] = s.pred, r = 7;
      ctx.beginPath();
      ctx.moveTo(x - r, y); ctx.lineTo(x + r, y);
      ctx.moveTo(x, y - r); ctx.lineTo(x, y + r);
      ctx.strokeStyle = cor.predicao;
      ctx.lineWidth = 2.5;
      ctx.stroke();
    }
    if (ver("estimativa") && s.est !== null) {
      for (const [r, c] of [[5.5, "#000"], [4.2, cor.estimativa]]) {
        ctx.beginPath();
        ctx.arc(s.est[0], s.est[1], r, 0, 2 * Math.PI);
        ctx.fillStyle = c;
        ctx.fill();
      }
    }
  }

  // ---------------------------------------------------------------- barra de controles
  #montarControles() {
    const barra = this.raiz.querySelector(".transporte");
    this.linhaTempo = barra.querySelector(".linha-tempo");
    this.rotuloQuadro = barra.querySelector(".rotulo-quadro");
    const tocar = barra.querySelector(".tocar");
    const estado = () => {
      const pausado = this.video.paused;
      tocar.innerHTML = pausado ? ICONES.tocar : ICONES.pausar;
      tocar.setAttribute("aria-label", pausado ? "Tocar" : "Pausar");
    };
    this.video.addEventListener("play", estado);
    this.video.addEventListener("pause", estado);
    // os botões não pegam o foco: o espaço e as setas continuam com o player e com o reveal.js
    barra.addEventListener("mousedown", (e) => { if (e.target.closest("button")) e.preventDefault(); });
    barra.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (!b) return;
      if (b.dataset.vel) this.definirVelocidade(Number(b.dataset.vel));
      else if (b.dataset.acao === "tocar") this.alternar();
      else if (b.dataset.acao === "inicio") this.irPara(this.de);
      else this.avancar(Number(b.dataset.acao));
    });
    this.linhaTempo.addEventListener("input", () => this.irPara(Number(this.linhaTempo.value)));
    this.linhaTempo.addEventListener("change", () => this.linhaTempo.blur());
    this.definirVelocidade(this.velocidade);
  }
}
