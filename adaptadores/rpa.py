"""Roda no Python do RPA-Automation-Lab. Só interpreta o comando: nada é executado no ERP."""
import json
import os
import sys

sys.path.insert(0, sys.argv[1])

from google import genai

from rpa.interpreter import interpret


class Medidor:
    def __init__(self):
        self._cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        self.models = self
        self.uso = None

    def generate_content(self, **opcoes):
        resposta = self._cliente.models.generate_content(**opcoes)
        self.uso = resposta.usage_metadata
        return resposta


for linha in sys.stdin:
    medidor = Medidor()
    try:
        resposta = {"texto": json.dumps(interpret(json.loads(linha)["pergunta"], client=medidor), ensure_ascii=False)}
        if medidor.uso:
            resposta.update(entrada=medidor.uso.prompt_token_count,
                            saida=(medidor.uso.candidates_token_count or 0) + (medidor.uso.thoughts_token_count or 0))
    except ValueError as erro:
        # O projeto recusou a resposta do modelo: isso é erro na prova, não falha de rede.
        resposta = {"texto": f"Recusado pelo projeto: {erro}"}
    except Exception as erro:
        resposta = {"falha": str(erro)[:200]}
    print(json.dumps(resposta), flush=True)
