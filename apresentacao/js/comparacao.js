// Slide "Bruta × filtrada": as duas trajetórias da jogada contra a anotação, com as regras do experimento (i) do
// relatório (exp_trajetoria e comparar, no experimentos.py):
//   - bruta: em cada quadro, o maior candidato do detector (o maior() do experimentos.py), sem filtro nem região de
//     busca;
//   - filtrada: a estimativa do rastreador nos quadros em que a trilha mede ou prediz (medido, nova_trilha,
//     no_escuro), como o filtrada() do experimentos.py; uma trilha perdida não tem ponto;
//   - perto da bola: até 10 px da anotação (~1 diâmetro, o R_BOLA), nos quadros anotados com a bola visível;
//   - perdido: a bruta está perto da bola e a filtrada não; recuperado: o detector não achou nada e a filtrada está
//     perto.
// Módulo sem DOM: roda no navegador e no Node (tests/test_apresentacao.py o confere contra o Python).
export const PERTO = 10;
const COM_PONTO = new Set(["medido", "nova_trilha", "no_escuro"]);

/** O candidato de maior área de um quadro ([x, y, área]), ou null; num empate, o primeiro, como o max() do Python. */
export function maior(cands) {
  let m = null;
  for (const c of cands) if (m === null || c[2] > m[2]) m = c;
  return m;
}

/** O ponto da trajetória filtrada numa saída do rastreador, ou null. */
export const filtrada = (s) => (COM_PONTO.has(s.status) ? s.est : null);

/**
 * dados: o JSON do trecho; saidas: as do rastreador, desde o quadro dados.pre. Para cada quadro i do vídeo
 * (o quadro q0 + i do MOV), devolve:
 *   anot[i]   a bola anotada [x, y], ou null (sem anotação ou com a bola invisível)
 *   bruta[i]  o maior candidato [x, y], ou null
 *   conta[i]  as contagens dos quadros anotados de 0 a i: { anotados, pertoBruta, pertoFiltrada, perdidos,
 *             recuperados }
 */
export function compararTrajetorias(dados, saidas) {
  const anotacao = new Map(dados.anot.map(([k, x, y]) => [k, [x, y]]));
  const n = dados.q1 - dados.q0 + 1, desloc = dados.q0 - dados.pre;
  const perto = (p, a) => p !== null && Math.hypot(p[0] - a[0], p[1] - a[1]) <= PERTO;
  const c = { anotados: 0, pertoBruta: 0, pertoFiltrada: 0, perdidos: 0, recuperados: 0 };
  const anot = [], bruta = [], conta = [];
  for (let i = 0; i < n; i++) {
    const m = maior(dados.cands[desloc + i]), b = m && [m[0], m[1]];
    const a = anotacao.get(dados.q0 + i) ?? null, f = filtrada(saidas[desloc + i]);
    if (a !== null) {
      const pb = perto(b, a), pf = perto(f, a);
      c.anotados += 1;
      c.pertoBruta += pb;
      c.pertoFiltrada += pf;
      c.perdidos += pb && !pf;
      c.recuperados += b === null && pf;
    }
    anot.push(a);
    bruta.push(b);
    conta.push({ ...c });
  }
  return { anot, bruta, conta };
}
