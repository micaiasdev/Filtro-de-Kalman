"""Confere o JavaScript da apresentação (apresentacao/js/) contra o Python.

1. Filtro e rastreador (kalman.js e tracker.js): o tracker.js roda no Node sobre os candidatos dos três trechos
   da apresentação (apresentacao/dados/*.json), e o tracker.BallTracker roda aqui sobre os mesmos candidatos, com
   o mesmo dt. O laço é o do rodar_rastreador() do experimentos.py, que reproduz o log.csv do track.py. Em todos os
   quadros, os dois têm de dar o mesmo status e os mesmos quadros no escuro, e a mesma medição, predição,
   estimativa, região de busca e candidatos descartados, até 1e-6 px.
2. Anteparo (oclusao.js): o experimento de oclusão pinta o anteparo no quadro antes do detector; o slide só tem os
   candidatos e emula a pintura. Com os 11 anteparos da Tabela 4 (CV, σd 800), o slide tem de dar os mesmos
   quadros escondidos e o mesmo desfecho da tabela (tabela_oclusao.csv, copiada nos JSON), e o erro médio e o
   máximo da predição a menos de 1 px ou 5% dela.
3. Laboratório (simulacao.js): a bola simulada com a gravidade do V02 e o filtro sozinho. Sem oclusão, o tremor que
   passa e o atraso nos voos têm de bater com a teoria de regime do relatório (ruido_regime e lag_regime do
   experimentos.py): o atraso a menos de 0,3 quadro, e o tremor a menos de 3 pontos percentuais fora dos elefantes,
   que não chegam ao regime num voo de 1 s. Com a oclusão padrão, a incerteza tem de crescer a cada quadro no escuro
   e cair na correção, e o CA, que prevê pela parábola, tem de errar menos no escuro que o CV.
4. Bruta × filtrada (comparacao.js): na jogada do V04, com o CV 800 e o CA 6000 do experimento (i), as contagens
   acumuladas do slide (quadros anotados, perto da bola, perdidos e recuperados) têm de ser, em todos os quadros, as
   das regras do exp_trajetoria (maior, filtrada e R_BOLA do experimentos.py), aplicadas aqui à saída do
   tracker.BallTracker.

Uso:  python tests/test_apresentacao.py      (precisa do Node 18 ou mais novo no PATH)
"""
import json
import math
import os
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
from detector import Detection  # noqa: E402
from kalman import KalmanFilter  # noqa: E402
from tracker import BallTracker  # noqa: E402

TRECHOS = ("v04_jogada", "v03_rolando", "v02_quiques")
# (modelo, σd, max-dark, σm): os padrões do track.py, os extremos de σd do experimento (ii), um max-dark curto
# (a trilha se perde nos quiques e é readquirida) e os σm de 1 e 4 px
CONFIGS = [("cv", 800, 30, 2.0), ("ca", 6000, 20, 2.0),
           ("cv", 100, 30, 2.0), ("cv", 5000, 30, 2.0), ("ca", 200, 20, 2.0), ("ca", 80000, 20, 2.0),
           ("ca", 6000, 5, 2.0), ("cv", 800, 30, 1.0), ("ca", 6000, 20, 4.0)]
TOL = 1e-6

# Roda o tracker.js de cada trecho em cada configuração e devolve tudo em JSON
NODE = """
const [url_js, url_dados, pedido] = process.argv.slice(1);
const { rodar_rastreador } = await import(new URL("tracker.js", url_js));
const { readFileSync } = await import("node:fs");
const { trechos, configs } = JSON.parse(pedido);
const saida = {};
for (const nome of trechos) {
  const d = JSON.parse(readFileSync(new URL(`${nome}.json`, url_dados), "utf8"));
  saida[nome] = configs.map(([model, sigma_proc, max_dark, sigma_meas]) =>
    rodar_rastreador(d.cands, [model, sigma_proc, max_dark], 1 / d.fps, sigma_meas));
}
process.stdout.write(JSON.stringify(saida));
"""

# Roda cada anteparo da Tabela 4 como o slide do anteparo: rastreador com o anteparo pintado e métricas da oclusão
NODE_ANTEPARO = """
const [url_js, url_dados, pedido] = process.argv.slice(1);
const { rodar_rastreador } = await import(new URL("tracker.js", url_js));
const { DESFECHO, esconder, medirOclusao, referencia } = await import(new URL("oclusao.js", url_js));
const { readFileSync } = await import("node:fs");
const saida = {};
for (const nome of JSON.parse(pedido)) {
  const d = JSON.parse(readFileSync(new URL(`${nome}.json`, url_dados), "utf8"));
  for (const a of d.anteparos) {
    const s = rodar_rastreador(esconder(d.cands, a.anteparo), ["cv", 800, a.max_dark], 1 / d.fps, 2.0);
    const m = medirOclusao(d, referencia(d.cands, a.anteparo), s);
    saida[a.caso] = m && { ...m, desfecho: DESFECHO[m.desfecho] };
  }
}
process.stdout.write(JSON.stringify(saida));
"""


def rodar_js(script=NODE, pedido=None):
    node = shutil.which("node")
    if node is None:
        raise RuntimeError("o teste precisa do Node (https://nodejs.org) no PATH")
    pasta = RAIZ / "apresentacao"
    pedido = json.dumps({"trechos": TRECHOS, "configs": CONFIGS} if pedido is None else pedido)
    feito = subprocess.run([node, "--input-type=module", "-e", script, (pasta / "js").as_uri() + "/",
                            (pasta / "dados").as_uri() + "/", pedido],
                           capture_output=True, text=True, encoding="utf-8", check=False)
    if feito.returncode != 0:
        raise RuntimeError(f"o Node falhou:\n{feito.stderr}")
    return json.loads(feito.stdout)


def rodar_python(d, cfg):
    model, sigma_proc, max_dark, sigma_meas = cfg
    tr = BallTracker(lambda: KalmanFilter(model, sigma_proc, sigma_meas), max_dark=max_dark)
    return [tr.step([Detection(c[0], c[1], c[2], 0, 0) for c in quadro], 1.0 / d["fps"]) for quadro in d["cands"]]


def perto(a, b):
    """Dois pontos (ou dois None) iguais até TOL."""
    if a is None or b is None:
        return a is None and b is None
    return len(a) == len(b) and all(abs(x - y) <= TOL for x, y in zip(a, b))


def comparar(py, js, rotulo):
    assert len(py) == len(js), (rotulo, len(py), len(js))
    for k, (p, j) in enumerate(zip(py, js)):
        onde = f"{rotulo}, quadro {k}"
        assert (p["status"], p["dark"]) == (j["status"], j["dark"]), (onde, p["status"], j["status"])
        for campo in ("meas", "pred", "est"):
            assert perto(p[campo], j[campo]), (onde, campo, p[campo], j[campo])
        assert len(p["rejected"]) == len(j["rejected"]), (onde, "rejected")
        assert all(perto(a, b) for a, b in zip(p["rejected"], j["rejected"])), (onde, "rejected")
        if p["gate"] is None or j["gate"] is None:
            assert p["gate"] is None and j["gate"] is None, (onde, "gate")
            continue
        (pc, pe, pa), (jc, je, ja) = p["gate"], j["gate"]
        assert perto(pc, jc) and perto(pe, je), (onde, "gate", p["gate"], j["gate"])
        if pe[0] - pe[1] > TOL:           # num círculo o ângulo é arbitrário; numa elipse vale a menos de 180°
            assert abs((pa - ja + 90) % 180 - 90) <= TOL, (onde, "ângulo", pa, ja)


def test_tracker_js_igual_ao_python():
    js = rodar_js()
    vistos = Counter()
    for nome in TRECHOS:
        with open(RAIZ / "apresentacao" / "dados" / f"{nome}.json", encoding="utf-8") as f:
            d = json.load(f)
        for cfg, saida_js in zip(CONFIGS, js[nome]):
            py = rodar_python(d, cfg)
            comparar(py, saida_js, f"{nome} {cfg}")
            vistos.update(o["status"] for o in py)
    # os quadros conferidos passam por todo o ciclo de vida da trilha
    assert set(vistos) == {"procurando", "medido", "no_escuro", "perdido", "nova_trilha"}, vistos
    return vistos


NODE_LAB = """
const [url_js, url_dados, pedido] = process.argv.slice(1);
const { simular, filtrar, medir } = await import(new URL("simulacao.js", url_js));
const { readFileSync } = await import("node:fs");
const fisica = JSON.parse(readFileSync(new URL("simulacao.json", url_dados), "utf8"));
const saida = {};
for (const [modelo, sigmaD, maxDark] of JSON.parse(pedido)) {
  const cfg = { modelo, sigmaD, sigmaM: 2, maxDark };
  const rodar = (opcoes) => {
    const sim = simular(fisica, opcoes), s = filtrar(sim, cfg);
    return { sim, s, m: medir(sim, s, filtrar(sim, cfg, sim.medicoes.map((z, k) => z && sim.verdade[k]))) };
  };
  const livre = rodar({ oclusao: 0 }), oc = rodar({ oclusao: 12 }), [a, b] = oc.sim.escondida;
  const erro = (k) => Math.hypot(oc.s[k].est[0] - oc.sim.verdade[k][0], oc.s[k].est[1] - oc.sim.verdade[k][1]);
  saida[`${modelo} ${sigmaD}`] = { ...livre.m, sigma: oc.s.slice(a - 1, b + 1).map((o) => o.sigma),
                                   erroEscuro: Math.max(...Array.from({ length: b - a }, (_, i) => erro(a + i))) };
}
process.stdout.write(JSON.stringify(saida));
"""


# As contagens do slide "Bruta × filtrada" na jogada, quadro a quadro
NODE_JOGADA = """
const [url_js, url_dados, pedido] = process.argv.slice(1);
const { rodar_rastreador } = await import(new URL("tracker.js", url_js));
const { compararTrajetorias } = await import(new URL("comparacao.js", url_js));
const { readFileSync } = await import("node:fs");
const d = JSON.parse(readFileSync(new URL("v04_jogada.json", url_dados), "utf8"));
const saida = {};
for (const [modelo, sigma, maxDark] of JSON.parse(pedido)) {
  const s = rodar_rastreador(d.cands, [modelo, sigma, maxDark], 1 / d.fps, 2);
  saida[`${modelo} ${sigma}`] = compararTrajetorias(d, s).conta;
}
process.stdout.write(JSON.stringify(saida));
"""


def test_bruta_filtrada_como_o_experimento():
    import experimentos as ex
    with open(RAIZ / "apresentacao" / "dados" / "v04_jogada.json", encoding="utf-8") as f:
        d = json.load(f)
    js = rodar_js(NODE_JOGADA, [list(c) for c in ex.CONFIGS_I])
    anot = {k: (x, y) for k, x, y in d["anot"]}
    desloc = d["q0"] - d["pre"]
    perto = lambda p, a: p is not None and math.hypot(p[0] - a[0], p[1] - a[1]) <= ex.R_BOLA  # noqa: E731
    finais = {}
    for c in ex.CONFIGS_I:
        saidas = rodar_python(d, (*c, 2.0))
        conta = dict(anotados=0, pertoBruta=0, pertoFiltrada=0, perdidos=0, recuperados=0)
        for i in range(d["q1"] - d["q0"] + 1):
            k, o = d["q0"] + i, saidas[desloc + i]
            bruta = ex.maior(d["cands"][desloc + i])
            filtrada = o["est"] if o["status"] in ("medido", "nova_trilha", "no_escuro") else None
            if k in anot:
                pb, pf = perto(bruta, anot[k]), perto(filtrada, anot[k])
                conta["anotados"] += 1
                conta["pertoBruta"] += pb
                conta["pertoFiltrada"] += pf
                conta["perdidos"] += pb and not pf
                conta["recuperados"] += bruta is None and pf
            assert js[f"{c[0]} {c[1]}"][i] == conta, (c, k, js[f"{c[0]} {c[1]}"][i], conta)
        finais[f"{c[0]} {c[1]}"] = conta
    return finais


def test_anteparo_js_reproduz_tabela4():
    js = rodar_js(NODE_ANTEPARO, ["v03_rolando", "v02_quiques"])
    pior = 0.0
    for nome in ("v03_rolando", "v02_quiques"):
        with open(RAIZ / "apresentacao" / "dados" / f"{nome}.json", encoding="utf-8") as f:
            casos = json.load(f)["anteparos"]
        for a in casos:
            m = js[a["caso"]]
            assert m is not None, (a["caso"], "o anteparo não esconde a bola")
            assert (m["escondidos"], m["h0"], m["h1"]) == (a["escondidos"], a["q0"], a["q1"]), (a["caso"], m)
            assert m["desfecho"] == a["desfecho"], (a["caso"], m["desfecho"], a["desfecho"])
            for campo_js, campo_py in (("erroMedio", "erro_medio"), ("erroMax", "erro_max")):
                folga = max(1.0, 0.05 * a[campo_py])
                assert abs(m[campo_js] - a[campo_py]) <= folga, (a["caso"], campo_py, m[campo_js], a[campo_py])
                pior = max(pior, abs(m[campo_js] - a[campo_py]) / folga)
    assert len(js) == 11, sorted(js)
    return pior


def test_lab_reproduz_a_teoria():
    import experimentos as ex
    js = rodar_js(NODE_LAB, [[m, sd, 30 if m == "cv" else 20] for m, sd in ex.CONFIGS_II])
    with open(RAIZ / "apresentacao" / "dados" / "simulacao.json", encoding="utf-8") as f:
        g = json.load(f)["gravidade"]
    elefantes = {("cv", 100), ("ca", 200)}
    for m, sd in ex.CONFIGS_II:
        r = js[f"{m} {sd}"]
        _, tremor = ex.ruido_regime(m, sd)
        tau = -ex.lag_regime(g, m, sd)[1] / (g / ex.FPS)
        assert abs(r["atraso"] - tau) <= 0.3, (m, sd, "atraso", r["atraso"], tau)
        if (m, sd) not in elefantes:
            assert abs(r["tremor"] - tremor) <= 0.03, (m, sd, "tremor", r["tremor"], tremor)
        sig = r["sigma"]                           # do quadro antes do escuro ao primeiro depois dele
        assert all(a < b for a, b in zip(sig[:-2], sig[1:-1])), (m, sd, "a incerteza cresce no escuro", sig)
        assert sig[-1] < sig[-2], (m, sd, "e cai na correção", sig)
    for m in ("cv", "ca"):
        niveis = [js[f"{mm} {sd}"] for mm, sd in ex.CONFIGS_II if mm == m]
        assert niveis[0]["tremor"] < niveis[1]["tremor"] < niveis[2]["tremor"], (m, "o peixinho treme mais")
    cv = [js[f"cv {sd}"]["atraso"] for sd in (100, 800, 5000)]
    assert cv[0] > cv[1] > cv[2], ("o elefante atrasa mais", cv)
    assert js["ca 6000"]["erroEscuro"] < js["cv 800"]["erroEscuro"], "o CA segue a parábola no escuro"
    return {k: (round(100 * v["tremor"]), round(v["atraso"], 1)) for k, v in js.items()}


if __name__ == "__main__":
    vistos = test_tracker_js_igual_ao_python()
    print(f"apresentacao: OK ({len(TRECHOS)} trechos × {len(CONFIGS)} configurações; status: {dict(vistos)})")
    pior = test_anteparo_js_reproduz_tabela4()
    print(f"anteparo: OK (11 casos da Tabela 4; maior diferença de erro = {pior:.0%} da folga)")
    lab = test_lab_reproduz_a_teoria()
    print(f"laboratório: OK (tremor %, atraso em quadros: {lab})")
    jogada = test_bruta_filtrada_como_o_experimento()
    print(f"bruta × filtrada: OK (contagens no fim da jogada: {jogada})")
