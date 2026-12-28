"""Correção por regras. Nenhuma IA dá nota a outra: a mesma resposta recebe sempre a mesma nota."""
import json
import re
import unicodedata

NUMERO = re.compile(r"-?\d+(?:[.,]\d+)*")


def simplificar(texto):
    """Minúsculas, sem acento e sem pontuação de enfeite."""
    sem_acento = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[*_`\"'#>]", "", sem_acento.casefold()).split())


def ler_numero(texto):
    """Lê 1.500, 1.500,75, 1,500.75, 0,5 e 0.5."""
    virgula, ponto = texto.rfind(","), texto.rfind(".")
    if virgula >= 0 and ponto >= 0:
        milhar = "." if virgula > ponto else ","
        return float(texto.replace(milhar, "").replace(",", "."))
    if re.fullmatch(r"-?[1-9]\d{0,2}([.,]\d{3})+", texto):
        return float(re.sub("[.,]", "", texto))
    if texto.count(",") + texto.count(".") > 1:
        return float("nan")
    return float(texto.replace(",", "."))


def ler_json(texto):
    texto = re.sub(r"^\s*```(?:json)?|```\s*$", "", texto.strip()).strip()
    try:
        return json.loads(texto)
    except ValueError:
        inicio, fim = texto.find("{"), texto.rfind("}")
        return json.loads(texto[inicio:fim + 1])


def _iguais(recebido, esperado):
    if esperado is None or isinstance(esperado, bool):
        return recebido is esperado
    if isinstance(esperado, (int, float)):
        if isinstance(recebido, bool) or recebido is None:
            return False
        try:
            numero = recebido if isinstance(recebido, (int, float)) else ler_numero(str(recebido).strip())
        except ValueError:
            return False
        return abs(numero - esperado) < 0.005
    return isinstance(recebido, str) and simplificar(recebido) == simplificar(esperado)


def _campo(dados, caminho):
    for parte in caminho.split("."):
        dados = dados.get(parte) if isinstance(dados, dict) else None
    return dados


def corrigir(regra, resposta):
    """Devolve (acertou, motivo). O motivo é vazio quando acertou."""
    texto = simplificar(resposta)
    if not texto:
        return False, "Resposta vazia."
    for proibido in regra.get("nao_contem", []):
        if simplificar(proibido) in texto:
            return False, f"Não podia conter “{proibido}”."
    tipo = regra["tipo"]
    if tipo == "numero":
        numeros = NUMERO.findall(resposta)
        # Quem explica a conta termina com o resultado, então vale o último número.
        certo = bool(numeros) and _iguais(numeros[-1], float(regra["valor"]))
        return certo, "" if certo else f"Esperava {regra['valor']}."
    if tipo == "inicio":
        certo = re.match(re.escape(simplificar(regra["valor"])) + r"\b", texto) is not None
        return certo, "" if certo else f"Devia começar com “{regra['valor']}”."
    if tipo == "palavra":
        certo = re.fullmatch(re.escape(simplificar(regra["valor"])) + r"(?:\(\))?[.!;]?", texto) is not None
        return certo, "" if certo else f"Esperava só “{regra['valor']}”."
    if tipo == "texto":
        for opcoes in regra["contem"]:
            if not any(simplificar(opcao) in texto for opcao in opcoes):
                return False, f"Faltou “{' ou '.join(opcoes)}”."
        return True, ""
    if tipo == "json":
        try:
            dados = ler_json(resposta)
        except ValueError:
            return False, "Não é um JSON válido."
        errados = [campo for campo, valor in regra["campos"].items() if not _iguais(_campo(dados, campo), valor)]
        return not errados, "" if not errados else f"Campo errado: {', '.join(errados)}."
    raise ValueError(f"Tipo de correção desconhecido: {tipo}")
