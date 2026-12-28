"""Boletim em um único HTML, sem internet e sem JavaScript."""
from datetime import datetime
from html import escape as e
from pathlib import Path

from .prova import chance_de_acaso, resumir

ESTILO = (Path(__file__).parent / "boletim.css").read_text(encoding="utf-8")


def decimal(valor, casas=1):
    return f"{valor:.{casas}f}".replace(".", ",")


def dinheiro(valor):
    if valor is None:
        return "não medido"
    return "US$ " + decimal(valor, 4 if valor < 0.1 else 2)


def comparar(resultados):
    """Uma frase por par, sem cantar vitória quando a diferença pode ser acaso."""
    frases = []
    for i, a in enumerate(resultados):
        for b in resultados[i + 1:]:
            chance = chance_de_acaso(a, b)
            if chance is None:
                continue
            nomes = f"<b>{e(a['nome'])}</b> e <b>{e(b['nome'])}</b>"
            if chance == 1:
                frases.append(f"{nomes} empataram nas questões que os dois fizeram.")
            elif chance >= 0.05:
                frases.append(f"{nomes}: a diferença é pequena e pode ser acaso. Faça mais questões antes de escolher.")
            else:
                frases.append(f"{nomes}: a diferença é grande demais para ser só acaso.")
    return frases


def nota_escrita(resumo):
    if resumo["nota"] is None:
        return '<strong class="nota sem">sem nota</strong>'
    return f'<strong class="nota">{decimal(resumo["nota"])}</strong>'


def cartao(resultado):
    r = resumir(resultado)
    falhas = f'<p class="falha">{r["falhas"]} sem resposta (rede, cota ou chave). Ficaram fora da nota.</p>' if r["falhas"] else ""
    tempo = "não medido" if r["tempo"] is None else f'{decimal(r["tempo"], 2)} s'
    return f"""<section class="aluno"><div><h2>{e(resultado['nome'])}</h2><p>Acertou {r['certas']} de {r['feitas']}</p></div>{nota_escrita(r)}
<dl><div><dt>Custo de 100 perguntas</dt><dd>{dinheiro(r['custo_100'])}</dd></div><div><dt>Tempo do meio</dt><dd>{tempo}</dd></div></dl>{falhas}</section>"""


def tabela_de_materias(resultados, casos):
    materias = list(dict.fromkeys(caso["materia"] for caso in casos))
    materia_de = {caso["id"]: caso["materia"] for caso in casos}
    linhas = []
    for materia in materias:
        celulas = []
        for resultado in resultados:
            feitas = [r for r in resultado["respostas"] if "falha" not in r and materia_de[r["id"]] == materia]
            certas = sum(r["certo"] for r in feitas)
            classe = "" if not feitas or certas == len(feitas) else ' class="vermelha"'
            celulas.append(f"<td{classe}>{f'{certas} de {len(feitas)}' if feitas else 'não fez'}</td>")
        linhas.append(f"<tr><th scope=row>{e(materia)}</th>{''.join(celulas)}</tr>")
    nomes = "".join(f"<th scope=col>{e(r['nome'])}</th>" for r in resultados)
    return f"<div class=rolar tabindex=0 role=region aria-label='Acertos por matéria'><table><thead><tr><th scope=col>Matéria</th>{nomes}</tr></thead><tbody>{''.join(linhas)}</tbody></table></div>"


def questao(caso, resultados):
    respostas = [(resultado["nome"], r) for resultado in resultados for r in resultado["respostas"] if r["id"] == caso["id"]]
    if not respostas:
        return ""
    erros = sum("falha" in r or not r["certo"] for _, r in respostas)
    itens = []
    for nome, r in respostas:
        vez = f", vez {r['vez']}" if r["vez"] > 1 else ""
        if "falha" in r:
            itens.append(f"<li><b>{e(nome)}{vez}</b> <span class=falha>Sem resposta: {e(r['falha'])}</span></li>")
            continue
        marca = "<span class=certo>✓ certo</span>" if r["certo"] else f"<span class=errado>✗ {e(r['motivo'])}</span>"
        itens.append(f"<li><b>{e(nome)}{vez}</b> {marca}<blockquote>{e(r['texto']) or 'Resposta vazia'}</blockquote></li>")
    contexto = f"<details><summary>Texto entregue junto</summary><pre>{e(caso['contexto'])}</pre></details>" if "contexto" in caso else ""
    situacao = f"<span class=errado>{erros} de {len(respostas)} erraram</span>" if erros else "<span class=certo>todos acertaram</span>"
    return f"""<details class="questao"{' open' if erros else ''}><summary><span>{e(caso['pergunta'])}</span> {situacao}</summary>
<div>{contexto}<ul>{''.join(itens)}</ul></div></details>"""


def escrever(dados, casos):
    resultados = sorted(dados["resultados"], key=lambda r: -(resumir(r)["nota"] or 0))
    simulado = any(r["nome"].startswith("simulado:") for r in resultados)
    aviso = '<p class="aviso">Há respostas simuladas neste boletim. Elas servem para testar o programa e não medem nenhuma IA.</p>' if simulado else ""
    quando = datetime.fromisoformat(dados["quando"]).strftime("%d/%m/%Y às %H:%M")
    frases = "".join(f"<p>{frase}</p>" for frase in comparar(resultados))
    provas_diferentes = len({frozenset(r["id"] for r in resultado["respostas"]) for resultado in resultados}) > 1
    if provas_diferentes:
        frases += "<p>Os alvos não fizeram exatamente as mesmas questões. Compare por matéria, e não pela nota geral.</p>"
    return f"""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Boletim das IAs</title><style>{ESTILO}</style>
<main><header><h1>Boletim das IAs</h1><p>Prova de {quando}, {dados['vezes']} {'vez' if dados['vezes'] == 1 else 'vezes'}. Correção por regras fixas.</p></header>{aviso}
<div class="alunos">{''.join(cartao(r) for r in resultados)}</div>
<div class="parecer">{frases}</div>
<h2>Acertos por matéria</h2>{tabela_de_materias(resultados, casos)}
<h2>Prova corrigida</h2>{''.join(questao(caso, resultados) for caso in casos)}
</main></html>"""
