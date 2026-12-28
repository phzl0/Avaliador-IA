"""python -m avaliador gemini:gemini-3.5-flash-lite gemini:gemini-3.8-flash"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from .alvos import PASTA, faz_a_questao
from .prova import aplicar, carregar_casos, resumir
from .relatorio import escrever


def mostrar(nome, feita, total, linha):
    marca = "falhou: " + linha["falha"] if "falha" in linha else "certo" if linha["certo"] else "errado: " + linha["motivo"]
    print(f"{nome}  {feita}/{total}  {linha['id']}  {marca}", flush=True)


def main():
    leitor = argparse.ArgumentParser(prog="avaliador", description="Compara modelos e agentes na mesma prova.")
    leitor.add_argument("alvos", nargs="+", help="tipo:modelo. Tipos: gemini, agente, rpa, simulado")
    leitor.add_argument("--casos", type=Path, default=PASTA / "casos" / "padrao.json")
    leitor.add_argument("--materia", help="faz só as questões desta matéria")
    leitor.add_argument("--vezes", type=int, default=1, help="repete a prova, para ver se o alvo varia")
    leitor.add_argument("--minimo", type=float, help="termina com erro se alguma nota ficar abaixo (para CI)")
    leitor.add_argument("--so-contar", action="store_true", help="mostra quantas perguntas faria, sem enviar nada")
    opcoes = leitor.parse_args()
    if opcoes.vezes < 1:
        leitor.error("--vezes precisa ser pelo menos 1.")
    if len(set(opcoes.alvos)) != len(opcoes.alvos):
        leitor.error("Há um alvo repetido. Para repetir a prova, use --vezes.")
    load_dotenv(PASTA / ".env")
    casos = [c for c in carregar_casos(opcoes.casos) if not opcoes.materia or c["materia"].casefold() == opcoes.materia.casefold()]
    for alvo in opcoes.alvos:
        total = opcoes.vezes * sum(faz_a_questao(alvo, caso) for caso in casos)
        print(f"{alvo}: {total} perguntas")
        if not total:
            raise SystemExit("Nenhuma questão para este alvo.")
    if opcoes.so_contar:
        return 0
    resultados = [aplicar(alvo, casos, opcoes.vezes, mostrar) for alvo in opcoes.alvos]
    quando = datetime.now()
    destino = PASTA / "resultados" / quando.strftime("%Y-%m-%d-%H%M%S")
    destino.parent.mkdir(exist_ok=True)
    dados = {"quando": quando.isoformat(timespec="seconds"), "vezes": opcoes.vezes, "resultados": resultados}
    destino.with_suffix(".json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    destino.with_suffix(".html").write_text(escrever(dados, casos), encoding="utf-8")
    notas = [resumir(r)["nota"] for r in resultados]
    print()
    for resultado, nota in zip(resultados, notas):
        print(f"{resultado['nome']}: " + ("sem nota, tudo falhou" if nota is None else f"nota {nota:.1f}".replace(".", ",")))
    print(f"Boletim: {destino.with_suffix('.html')}")
    if None in notas or (opcoes.minimo is not None and min(notas) < opcoes.minimo):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
