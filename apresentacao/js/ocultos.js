// Ocultar e exibir slides com a apresentação aberta. A tecla M abre a lista dos slides: desmarcar um slide o tira da
// navegação, da numeração, da barra de progresso e da visão geral, e marcar o põe de volta no mesmo lugar. A escolha
// fica salva neste navegador (no localStorage, que depende do endereço e da porta) e vale também para a janela do
// apresentador, cujos iframes rodam esta mesma página. O abrir.py --pdf imprime com um perfil limpo: o PDF de reserva
// sai sempre com todos os slides.
//
// O reveal.js conta toda <section> que estiver no .slides, então um slide oculto sai de lá e fica guardado aqui, com a
// ordem original. Cada <section> tem um id: ele é a chave da escolha salva e vai no endereço (#/mahalanobis), que assim
// não muda quando outro slide some.

const CHAVE = "filtro-de-kalman:slides-ocultos";

// as opções que o plugin de matemática do reveal.js passa ao KaTeX: um slide que estava fora da página quando as
// fórmulas foram desenhadas volta com o LaTeX cru, e as fórmulas dele são desenhadas quando ele volta
const KATEX = {
  delimiters: [
    { left: "$$", right: "$$", display: true },
    { left: "$", right: "$", display: false },
    { left: "\\(", right: "\\)", display: false },
    { left: "\\[", right: "\\]", display: true },
  ],
  ignoredTags: ["script", "noscript", "style", "textarea", "pre", "code"],
};

let secoes = [];            // todas as <section>, na ordem da apresentação
let raiz = null;            // o .slides
let ocultos = new Set();    // ids dos slides fora da apresentação

/** A escolha salva, só com ids que existem, e nunca com todos os slides ocultos. */
function lerEscolha() {
  try {
    const salvos = JSON.parse(localStorage.getItem(CHAVE) ?? "[]");
    const conj = new Set(secoes.map((s) => s.id).filter((id) => salvos.includes(id)));
    return conj.size < secoes.length ? conj : new Set();
  } catch {
    return new Set();
  }
}

function salvar() {
  try {
    localStorage.setItem(CHAVE, JSON.stringify([...ocultos]));
  } catch {
    // sem localStorage, a escolha vale só até fechar a página
  }
}

/** Antes do deck.initialize(), com os players e os painéis já montados (eles procuram os slides na página): tira os
 *  slides da escolha salva. Assim o endereço, a numeração e os iframes da janela do apresentador nascem certos. */
export function prepararOcultos(todas) {
  secoes = todas;
  raiz = todas[0].parentElement;
  ocultos = lerEscolha();
  for (const s of secoes) if (ocultos.has(s.id)) s.remove();
}

/** Troca o conjunto de slides ocultos com a apresentação rodando. Devolve true se algo mudou. */
function mudar(deck, novos) {
  if (novos.size >= secoes.length) return false;
  if (novos.size === ocultos.size && [...novos].every((id) => ocultos.has(id))) return false;
  if (deck.isOverview()) deck.toggleOverview(false);
  const fica = (s) => !novos.has(s.id);
  // Os iframes da janela do apresentador seguem a principal pelo número do slide e ficam no mesmo número: a
  // mensagem com o número novo, que pode chegar antes ou depois desta mudança, os leva sempre ao slide certo.
  const receptor = deck.isSpeakerNotes();
  const antes = deck.getIndices();
  let atual = deck.getCurrentSlide();
  if (!receptor && !fica(atual)) {
    // o slide da tela vai sair: antes, a apresentação passa ao vizinho que fica (o seguinte ou, no fim, o anterior),
    // numa troca de slide comum, que também avisa a janela do apresentador
    const i = secoes.indexOf(atual);
    const vizinhos = [...secoes.slice(i + 1), ...secoes.slice(0, i).reverse()].filter(fica);
    atual = vizinhos.find((s) => s.isConnected) ?? vizinhos[0];
    if (atual.isConnected) deck.slide(deck.getIndices(atual).h);
  }
  // tira os que saem e recoloca os que voltam, cada um antes do próximo slide que está na página
  for (const s of secoes) if (!fica(s)) s.remove();
  secoes.forEach((s, i) => {
    if (!fica(s) || s.isConnected) return;
    raiz.insertBefore(s, secoes.slice(i + 1).find((t) => t.isConnected) ?? null);
    if (!s.querySelector(".katex")) window.renderMathInElement?.(s, KATEX);
  });
  ocultos = new Set(novos);
  // o sync() relê os slides, mas mantém o índice antigo do atual; o slide() o recalcula pelo elemento e acerta as
  // classes (past, present, future) dos slides que voltaram
  deck.sync();
  const { h, v } = receptor ? antes : deck.getIndices(atual);
  deck.slide(h, v);
  return true;
}

/** Tempo previsto nas notas do slide (o <b>m:ss.</b> do começo), em segundos. */
function tempoDasNotas(s) {
  const m = /^(\d+):(\d\d)/.exec(s.querySelector("aside.notes b")?.textContent ?? "");
  return m ? 60 * Number(m[1]) + Number(m[2]) : 0;
}

const mmss = (seg) => `${Math.floor(seg / 60)}:${String(seg % 60).padStart(2, "0")}`;

/** O painel da tecla M: os slides por seção, cada um com uma caixa, o tempo das notas e o total previsto. */
function montarPainel(rotulos, aoAlternar, aoMostrarTodos) {
  const dialogo = document.createElement("dialog");
  dialogo.className = "painel-slides";
  dialogo.setAttribute("aria-labelledby", "painel-slides-titulo");
  dialogo.innerHTML = `<h2 id="painel-slides-titulo">Slides da apresentação</h2>
    <p>Desmarque um slide para tirá-lo da apresentação; marque para pô-lo de volta no lugar. A escolha fica salva neste
      navegador e vale também para a janela do apresentador.</p>
    <div class="lista"></div>
    <p class="total"></p>
    <div class="botoes"><button type="button" data-acao="todos">Mostrar todos</button><button type="button"
      data-acao="fechar">Fechar</button></div>`;
  const lista = dialogo.querySelector(".lista");
  const caixas = [];
  let grupo = null;
  secoes.forEach((s, i) => {
    if (grupo?.dataset.secao !== s.dataset.secao) {
      grupo = document.createElement("fieldset");
      grupo.dataset.secao = s.dataset.secao;
      grupo.append(Object.assign(document.createElement("legend"), { textContent: rotulos.get(s.dataset.secao) ?? "" }));
      lista.append(grupo);
    }
    const item = document.createElement("label");
    const caixa = Object.assign(document.createElement("input"), { type: "checkbox" });
    caixa.dataset.id = s.id;
    const titulo = s.querySelector("h1, h2")?.textContent.replace(/\s+/g, " ").trim() ?? s.id;
    item.append(caixa,
      Object.assign(document.createElement("span"), { className: "num", textContent: String(i + 1) }),
      Object.assign(document.createElement("span"), { className: "nome", textContent: titulo }),
      Object.assign(document.createElement("span"), { className: "tempo", textContent: mmss(tempoDasNotas(s)) }));
    grupo.append(item);
    caixas.push(caixa);
  });
  const total = dialogo.querySelector(".total");

  lista.addEventListener("change", (e) => aoAlternar(e.target.dataset.id, e.target.checked));
  dialogo.querySelector('[data-acao="todos"]').addEventListener("click", aoMostrarTodos);
  dialogo.querySelector('[data-acao="fechar"]').addEventListener("click", () => dialogo.close());
  // um clique no fundo escurecido também fecha (o clique ali chega ao próprio <dialog>, mas fora da caixa dele)
  dialogo.addEventListener("click", (e) => {
    const r = dialogo.getBoundingClientRect();
    const fora = e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    if (e.target === dialogo && fora) dialogo.close();
  });
  document.body.append(dialogo);

  /** Põe as caixas e o total de acordo com os slides ocultos agora. */
  function atualizar() {
    const visiveis = secoes.length - ocultos.size;
    for (const c of caixas) {
      c.checked = !ocultos.has(c.dataset.id);
      c.disabled = c.checked && visiveis === 1;        // o último slide visível fica
    }
    const seg = secoes.filter((s) => !ocultos.has(s.id)).reduce((soma, s) => soma + tempoDasNotas(s), 0);
    total.innerHTML = `Tempo previsto nas notas: <b>${mmss(seg)}</b>, para um limite de 10:00.`;
    total.classList.toggle("estourou", seg > 600);
  }
  return {
    atualizar,
    abrir() { atualizar(); dialogo.showModal(); },
  };
}

/**
 * Depois do deck.initialize(): a tecla M com o painel, e a escolha feita em outra janela (a do apresentador ou outra
 * aba), que chega pelo evento storage. rotulos: data-secao -> nome da seção. aoMudar() roda depois de cada mudança.
 */
export function ligarOcultos(deck, rotulos, aoMudar) {
  if (deck.isPrintView()) return;         // na impressão, cada slide já foi para dentro de uma .pdf-page
  let painel = null;
  const aplicar = (novos) => {
    if (!mudar(deck, novos)) return false;
    painel?.atualizar();
    aoMudar();
    return true;
  };
  window.addEventListener("storage", (e) => { if (e.key === CHAVE) aplicar(lerEscolha()); });
  if (deck.isSpeakerNotes()) return;      // os iframes da janela do apresentador só seguem a escolha da principal
  painel = montarPainel(rotulos, (id, visivel) => {
    const novos = new Set(ocultos);
    if (visivel) novos.delete(id);
    else novos.add(id);
    if (aplicar(novos)) salvar();
    else painel.atualizar();
  }, () => { if (aplicar(new Set())) salvar(); });
  deck.addKeyBinding({ keyCode: 77, key: "M", description: "Mostrar ou ocultar slides" }, () => painel.abrir());
}
