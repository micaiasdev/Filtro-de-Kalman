// Cronômetro da apresentação, no canto de baixo, ao lado do número do slide. Ele começa quando a apresentação sai do
// primeiro slide e para no de encerramento (o Obrigado), com o tempo total na tela. Voltar ao primeiro slide também o
// para, sem zerar: um clique errado na aba Início não perde a contagem. Depois dos 10 minutos do enunciado, fica
// vermelho. A tecla Z o zera (recarregar a página também).

const LIMITE = 10 * 60;     // s

export function montarCronometro(deck) {
  // no PDF não há tempo, e a janela do apresentador tem o próprio cronômetro
  if (deck.isPrintView() || deck.isSpeakerNotes()) return null;
  const el = document.createElement("div");
  el.className = "cronometro";
  el.setAttribute("role", "timer");
  el.setAttribute("aria-label", "Tempo de apresentação");
  deck.getRevealElement().append(el);

  let acumulado = 0;        // ms dos trechos já contados
  let desde = null;         // performance.now() do começo do trecho em curso; null com o cronômetro parado
  const decorrido = () => acumulado + (desde === null ? 0 : performance.now() - desde);

  function mostrar() {
    const s = Math.floor(decorrido() / 1000);
    el.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
    el.classList.toggle("estourou", s >= LIMITE);
  }

  /** Conta depois do primeiro slide da apresentação; nele e no de encerramento (section.final), para. Com o
   *  Obrigado oculto, conta até o fim. */
  function atualizar() {
    const conta = deck.getIndices().h > 0 && !deck.getCurrentSlide().classList.contains("final");
    if (conta && desde === null) desde = performance.now();
    else if (!conta && desde !== null) {
      acumulado = decorrido();
      desde = null;
    }
    el.hidden = desde === null && acumulado === 0;      // só aparece depois de sair do primeiro slide
    mostrar();
  }

  deck.on("slidechanged", atualizar);
  deck.addKeyBinding({ keyCode: 90, key: "Z", description: "Zerar o cronômetro" }, () => {
    acumulado = 0;
    desde = null;
    atualizar();
  });
  setInterval(() => { if (desde !== null) mostrar(); }, 250);
  atualizar();
  return { atualizar };
}
