# Avaliador

> Aplica a mesma prova de 50 questões a modelos de linguagem e agentes e gera um boletim com acertos, custo e tempo.

**Status:** beta para uso local, pelo terminal · **Linguagem principal:** Python

## O que faz

Envia as mesmas perguntas a cada alvo escolhido, corrige as respostas com regras fixas e monta um boletim para comparar os resultados lado a lado. Serve para escolher um modelo ou para notar quando uma mudança piorou as respostas.

## Principais recursos

- Prova de 50 questões em português, separadas por matéria.
- Correção por regras: número esperado, campos de um JSON e palavras proibidas. Nenhum modelo dá nota a outro.
- Boletim em HTML e em JSON, com cada resposta, o custo e o tempo.
- Aviso quando a diferença entre dois alvos pode ser acaso.
- Modo simulado, sem chave e sem gasto.
- Nota mínima configurável, para usar em integração contínua.

| Alvo | Questões | O que testa |
|---|---|---|
| `gemini:modelo` | 37 | O modelo direto |
| `agente:modelo` | 5 | O [Agente_IA](https://github.com/phzl0/Agente_IA) inteiro, com a busca em documentos |
| `rpa:modelo` | 8 | Como o [RPA-Automation-Lab](https://github.com/phzl0/RPA-Automation-Lab) entende comandos. Nada é executado no ERP |
| `simulado:nome` | 50 | Só o próprio programa |

## Como foi desenvolvido

O programa é uma linha de comando em Python dividida em quatro passos independentes:

1. **Prova:** as questões e as regras de correção ficam em um arquivo JSON, fora do código.
2. **Alvos:** cada tipo de alvo recebe a pergunta e devolve resposta, tokens e tempo. Os outros projetos rodam pelo Python do ambiente virtual deles, por meio dos arquivos de `adaptadores/`.
3. **Correção:** funções fixas comparam a resposta com o esperado, então a mesma resposta sempre recebe a mesma nota.
4. **Boletim:** o resultado vira HTML e JSON. A comparação entre alvos usa o teste de McNemar, com limite de 5%.

O custo soma os tokens informados pela API com a tabela `precos.json`.

## Tecnologias

| Camada | Ferramentas |
|---|---|
| Linguagens | Python, HTML e CSS |
| Provedor avaliado | API Gemini (`google-genai`) |
| Configuração | python-dotenv e JSON |
| Testes | unittest e GitHub Actions |

## Estrutura

| Caminho | Responsabilidade |
|---|---|
| `avaliador/prova.py` | Aplicação das questões |
| `avaliador/alvos.py`, `adaptadores/` | Conexão com cada alvo |
| `avaliador/correcao.py` | Regras de correção |
| `avaliador/relatorio.py`, `avaliador/boletim.css` | Boletim |
| `casos/padrao.json` | As 50 questões |
| `precos.json` | Preços por modelo, conferidos em 28/12/2026 |

## Como executar

```bash
git clone https://github.com/phzl0/Avaliador-IA.git
cd Avaliador-IA
python3 -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # depois, coloque a sua chave do Gemini no .env
```

```bash
# Testar o programa sem chave e sem gasto (respostas prontas)
python -m avaliador simulado:atento simulado:distraido

# Ver quantas perguntas seriam feitas, sem enviar nada
python -m avaliador gemini:gemini-3.5-flash-lite gemini:gemini-3.8-flash --so-contar

# Comparar dois modelos
python -m avaliador gemini:gemini-3.5-flash-lite gemini:gemini-3.8-flash
```

O boletim fica em `resultados/`. Para `agente` e `rpa`, preencha no `.env` a pasta do projeto e o Python do ambiente virtual dele.

| Opção | O que faz |
|---|---|
| `--materia "Contas e lógica"` | Só uma matéria |
| `--vezes 3` | Repete a prova para mostrar se o alvo varia |
| `--minimo 8` | Termina com erro se alguma nota ficar abaixo |
| `--casos arquivo.json` | Usa outra prova |

## Como ler o boletim

- **Diferença pequena:** o boletim avisa quando ela pode ser acaso.
- **Sem resposta:** falha de rede, cota ou chave fica fora da nota e aparece à parte.
- **Custo:** modelo fora da tabela aparece como "não medido". Atualize `precos.json` quando os preços mudarem.
- **Tempo:** inclui a rede e as novas tentativas. O do `agente` inclui a busca nos documentos.

## Testes

```bash
python -m unittest
```

## Limites

- As 50 questões são curtas e em português. Elas pegam erros claros, mas não medem criatividade nem conversas longas.
- Uma regra fixa pode reprovar uma resposta certa escrita de um jeito inesperado. Por isso o boletim mostra cada resposta.
- Na camada gratuita do Gemini, o Google pode usar o conteúdo enviado para melhorar os produtos dele. Não coloque dados reais de clientes na prova.

## Autor

[phzl0](https://github.com/phzl0)
