"""Aplica a prova, soma notas e diz se uma diferença pode ser acaso."""
import json
import time
from datetime import date
from math import comb
from statistics import median

from .alvos import PASTA, FalhaDoAlvo, abrir, faz_a_questao
from .correcao import corrigir


def carregar_casos(caminho):
    casos = json.loads(caminho.read_text(encoding="utf-8"))
    ids = [caso["id"] for caso in casos]
    if len(ids) != len(set(ids)):
        raise SystemExit("Há questões com o mesmo id.")
    return casos


def preco_em(modelo, dia=None, tabela=None):
    """Preço em vigor no dia. None quando o modelo não está em precos.json."""
    tabela = tabela or json.loads((PASTA / "precos.json").read_text(encoding="utf-8"))["modelos"]
    dia = (dia or date.today()).isoformat()
    valendo = [p for p in tabela.get(modelo, []) if p["desde"] <= dia]
    return max(valendo, key=lambda p: p["desde"]) if valendo else None


def custo(modelo, entrada, saida, dia=None):
    preco = preco_em(modelo, dia)
    if preco is None or entrada is None or saida is None:
        return None
    return (entrada * preco["entrada"] + saida * preco["saida"]) / 1_000_000


def aplicar(nome, casos, vezes=1, avisar=lambda *_: None):
    alvo = abrir(nome)
    respostas = []
    questoes = [(caso, vez) for vez in range(vezes) for caso in casos if faz_a_questao(nome, caso)]
    try:
        for feita, (caso, vez) in enumerate(questoes, 1):
            linha = {"id": caso["id"], "vez": vez + 1}
            inicio = time.perf_counter()
            try:
                r = alvo.responder(caso)
            except FalhaDoAlvo as falha:
                linha["falha"] = str(falha)
            else:
                certo, motivo = corrigir(caso["correcao"], r.texto)
                linha.update(texto=r.texto, certo=certo, motivo=motivo, segundos=round(time.perf_counter() - inicio, 3),
                             custo=custo(alvo.modelo, r.entrada, r.saida))
            respostas.append(linha)
            avisar(nome, feita, len(questoes), linha)
    finally:
        alvo.fechar()
    return {"nome": nome, "respostas": respostas}


def resumir(resultado):
    """Nota de 0 a 10. Questão que falhou por rede ou cota fica fora da conta."""
    feitas = [r for r in resultado["respostas"] if "falha" not in r]
    certas = sum(r["certo"] for r in feitas)
    custos = [r["custo"] for r in feitas]
    return {
        "feitas": len(feitas), "certas": certas, "falhas": len(resultado["respostas"]) - len(feitas),
        "nota": 10 * certas / len(feitas) if feitas else None,
        "tempo": median(r["segundos"] for r in feitas) if feitas else None,
        "custo_100": 100 * sum(custos) / len(custos) if custos and None not in custos else None,
    }


def chance_de_acaso(a, b):
    """Teste exato de McNemar nas questões que os dois fizeram: quão comum seria esta diferença sem haver diferença real.

    Repetições da mesma questão não são independentes, então cada questão entra uma vez, pela maioria.
    """
    def por_questao(resultado):
        votos = {}
        for r in resultado["respostas"]:
            if "falha" not in r:
                votos.setdefault(r["id"], []).append(r["certo"])
        return {q: sum(v) * 2 > len(v) for q, v in votos.items()}
    na, nb = por_questao(a), por_questao(b)
    comuns = na.keys() & nb.keys()
    if not comuns:
        return None
    so_a = sum(na[q] and not nb[q] for q in comuns)
    so_b = sum(nb[q] and not na[q] for q in comuns)
    n = so_a + so_b
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(so_a, so_b) + 1)) / 2 ** n)
