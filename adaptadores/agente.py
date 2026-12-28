"""Roda no Python do Agente_IA. Lê uma pergunta por linha e responde com uma linha de JSON."""
import asyncio
import contextlib
import json
import sys

sys.path.insert(0, sys.argv[1])

from google.genai import errors
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from agente import Conversa, criar_cliente, processar_mensagem
from config import SERVIDOR_MCP, obter_chave


class Medidor:
    """Fica no lugar do cliente e soma os tokens de todas as rodadas da pergunta."""

    def __init__(self, cliente):
        self._modelos = cliente.models
        self.models = self
        self.zerar()

    def zerar(self):
        self.entrada = self.saida = 0
        self.medido = True

    async def generate_content_stream(self, **opcoes):
        pedacos = await self._modelos.generate_content_stream(**opcoes)

        async def repassar():
            uso = None
            async for pedaco in pedacos:
                uso = pedaco.usage_metadata or uso
                yield pedaco
            if uso is None:
                self.medido = False
            else:
                self.entrada += uso.prompt_token_count or 0
                self.saida += (uso.candidates_token_count or 0) + (uso.thoughts_token_count or 0)
        return repassar()


async def executar():
    saida = sys.stdout
    parametros = StdioServerParameters(command=sys.executable, args=[str(SERVIDOR_MCP)], cwd=sys.argv[1])
    # O agente escreve o andamento na tela; aqui a saída padrão é só das respostas.
    with contextlib.redirect_stdout(sys.stderr):
        async with stdio_client(parametros) as canais, ClientSession(*canais) as sessao:
            await sessao.initialize()
            ferramentas = (await sessao.list_tools()).tools
            nomes = {f.name for f in ferramentas}
            async with criar_cliente(obter_chave()).aio as cliente:
                medidor = Medidor(cliente)
                while linha := await asyncio.to_thread(sys.stdin.readline):
                    medidor.zerar()
                    try:
                        texto = await processar_mensagem(Conversa(medidor, ferramentas), sessao, nomes, json.loads(linha)["pergunta"])
                        resposta = {"texto": texto}
                        if medidor.medido:
                            resposta.update(entrada=medidor.entrada, saida=medidor.saida)
                    except errors.APIError as erro:
                        resposta = {"falha": f"Gemini: {erro.code}"}
                    print(json.dumps(resposta), file=saida, flush=True)


asyncio.run(executar())
