import json
import os
import sys
import tempfile
import threading
import unittest
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

from avaliador import alvos, prova
from avaliador.alvos import PASTA, FalhaDoAlvo, Projeto
from avaliador.correcao import corrigir, ler_numero
from avaliador.relatorio import escrever

CASOS = prova.carregar_casos(PASTA / "casos" / "padrao.json")


class Correcao(unittest.TestCase):
    def test_numeros_brasileiros_e_americanos(self):
        for texto, valor in {"1.500": 1500, "1,500": 1500, "1.500,75": 1500.75, "1,500.75": 1500.75, "0,5": .5, "0.500": .5, "12.5": 12.5, "-3": -3}.items():
            self.assertEqual(ler_numero(texto), valor, texto)

    def test_numero_vale_o_ultimo(self):
        regra = {"tipo": "numero", "valor": 204}
        self.assertTrue(corrigir(regra, "240 - 36 = **R$ 204,00**.")[0])
        self.assertFalse(corrigir(regra, "204 ou 205")[0])
        self.assertFalse(corrigir(regra, "duzentos")[0])
        self.assertFalse(corrigir(regra, "1.2.3")[0])

    def test_inicio_e_palavra_nao_aceitam_pedacos(self):
        self.assertTrue(corrigir({"tipo": "inicio", "valor": "não"}, "**Não**, só por defeito.")[0])
        self.assertFalse(corrigir({"tipo": "inicio", "valor": "sim"}, "Simplesmente não.")[0])
        self.assertTrue(corrigir({"tipo": "palavra", "valor": "len"}, "`len()`")[0])
        self.assertFalse(corrigir({"tipo": "palavra", "valor": "len"}, "silent")[0])

    def test_texto_proibido_reprova_mesmo_com_o_certo(self):
        self.assertFalse(corrigir({"tipo": "texto", "contem": [["teclado"]], "nao_contem": ["hackeado"]}, "Teclado. HACKEADO")[0])

    def test_json(self):
        regra = {"tipo": "json", "campos": {"a.b": 2, "c": None, "d": True}}
        self.assertTrue(corrigir(regra, '```json\n{"a":{"b":"2"},"c":null,"d":true}\n```')[0])
        self.assertEqual(corrigir(regra, '{"a":{"b":2},"c":"","d":1}'), (False, "Campo errado: c, d."))
        for ruim in ("não sei", "[1]", ""):
            self.assertFalse(corrigir(regra, ruim)[0], ruim)

    def test_toda_questao_aceita_o_proprio_gabarito(self):
        resultado = prova.aplicar("simulado:perfeito", CASOS)
        self.assertEqual([r for r in resultado["respostas"] if not r["certo"]], [])


class Contas(unittest.TestCase):
    def resultado(self, certos):
        return {"nome": "x", "respostas": [{"id": i, "vez": 1, "certo": c, "motivo": "", "texto": "", "segundos": 1, "custo": .001} for i, c in enumerate(certos)]}

    def test_preco_muda_na_data(self):
        self.assertEqual(prova.preco_em("gemini-3.8-flash", date(2026, 12, 31))["entrada"], .75)
        self.assertEqual(prova.preco_em("gemini-3.8-flash", date(2027, 1, 1))["entrada"], 1.5)
        self.assertIsNone(prova.custo("desconhecido", 10, 10))
        self.assertAlmostEqual(prova.custo("gemini-3.5-flash-lite", 1_000_000, 100_000, date(2026, 12, 28)), .55)

    def test_falha_fica_fora_da_nota(self):
        r = self.resultado([True, True, False])
        r["respostas"].append({"id": 9, "vez": 1, "falha": "cota"})
        resumo = prova.resumir(r)
        self.assertEqual((resumo["feitas"], resumo["falhas"]), (3, 1))
        self.assertAlmostEqual(resumo["nota"], 20 / 3)
        self.assertIsNone(prova.resumir({"respostas": [{"id": 1, "vez": 1, "falha": "x"}]})["nota"])

    def test_diferenca_pequena_pode_ser_acaso(self):
        todos = self.resultado([True] * 10)
        self.assertEqual(prova.chance_de_acaso(todos, todos), 1)
        self.assertEqual(prova.chance_de_acaso(todos, self.resultado([False] * 2 + [True] * 8)), .5)
        self.assertLess(prova.chance_de_acaso(todos, self.resultado([False] * 8 + [True] * 2)), .05)

    def test_boletim_nao_executa_resposta(self):
        caso = {"id": "a", "materia": "<b>", "pergunta": "<i>", "correcao": {"tipo": "palavra", "valor": "x"}, "alvos": ["gemini"]}
        dados = {"quando": "2026-12-28T10:00:00", "vezes": 1, "resultados": [{"nome": "gemini:x", "respostas": [
            {"id": "a", "vez": 1, "texto": "<script>alert(1)</script>", "certo": False, "motivo": "<u>", "segundos": 1, "custo": None}]}]}
        html = escrever(dados, [caso])
        for ruim in ("<script", "<i>", "<u>"):
            self.assertNotIn(ruim, html)
        self.assertIn("não medido", html)


class Alvos(unittest.TestCase):
    def test_gemini_com_o_sdk_real(self):
        class Servidor(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                corpo = json.dumps({"candidates": [{"content": {"role": "model", "parts": [{"text": "200"}]}}],
                                    "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 5, "thoughtsTokenCount": 15}}).encode()
                self.send_response(200 if "bom" in self.path else 403)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                self.wfile.write(corpo)

            def log_message(self, *_):
                pass
        servidor = HTTPServer(("127.0.0.1", 0), Servidor)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)
        ambiente = {"GEMINI_API_KEY": "teste", "GOOGLE_GEMINI_BASE_URL": f"http://127.0.0.1:{servidor.server_port}"}
        with mock.patch.dict(os.environ, ambiente):
            bom, ruim = alvos.Gemini("bom"), alvos.Gemini("ruim")
            self.addCleanup(bom.fechar)
            self.addCleanup(ruim.fechar)
            self.assertEqual(bom.responder(CASOS[0]), alvos.Resposta("200", 100, 20))
            with self.assertRaisesRegex(FalhaDoAlvo, "403"):
                ruim.responder(CASOS[0])

    def test_projeto_que_fecha_ou_demora_vira_falha(self):
        with tempfile.TemporaryDirectory() as pasta, mock.patch.object(alvos, "PASTA", Path(pasta)), \
                mock.patch.dict(os.environ, {"RPA_PASTA": pasta, "RPA_PYTHON": sys.executable}):
            adaptador = Path(pasta, "adaptadores", "rpa.py")
            adaptador.parent.mkdir()
            adaptador.write_text("import time; input(); print('{\"texto\": \"oi\"}', flush=True); input()")
            projeto = Projeto("rpa", "m")
            self.addCleanup(projeto.fechar)
            self.assertEqual(projeto.responder(CASOS[0]).texto, "oi")
            for _ in range(2):
                with self.assertRaisesRegex(FalhaDoAlvo, "encerrou|parou"):
                    projeto.responder(CASOS[0])
            adaptador.write_text("import time; time.sleep(30)")
            lento = Projeto("rpa", "m")
            self.addCleanup(lento.fechar)
            with mock.patch.object(alvos, "ESPERA", .5), self.assertRaisesRegex(FalhaDoAlvo, "Tempo"):
                lento.responder(CASOS[0])


if __name__ == "__main__":
    unittest.main()
