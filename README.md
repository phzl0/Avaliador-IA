# Avaliador de IA

Aplica a mesma prova de 50 questões a modelos e agentes de IA e gera um boletim com acertos, custo e tempo.

A correção usa regras fixas, como número esperado, campos de um JSON e palavras proibidas. Nenhuma IA dá nota a outra.

## Instalar

```bash
python3 -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # depois, coloque a sua chave do Gemini no .env
```

## Usar

```bash
# Testar o programa sem chave e sem gasto (respostas prontas)
python -m avaliador simulado:atento simulado:distraido

# Ver quantas perguntas seriam feitas, sem enviar nada
python -m avaliador gemini:gemini-3.5-flash-lite gemini:gemini-3.8-flash --so-contar

# Comparar dois modelos
python -m avaliador gemini:gemini-3.5-flash-lite gemini:gemini-3.8-flash
```

O boletim fica em `resultados/`, em HTML e em JSON.

| Opção | O que faz |
|---|---|
| `--materia "Contas e lógica"` | Só uma matéria |
| `--vezes 3` | Repete a prova para mostrar se o alvo varia |
| `--minimo 8` | Termina com erro se alguma nota ficar abaixo, para usar em CI |
| `--casos arquivo.json` | Usa outra prova |

## Quem pode fazer a prova

| Alvo | Questões | O que testa |
|---|---|---|
| `gemini:modelo` | 37 | O modelo direto |
| `agente:modelo` | 5 | O [Agente_IA](https://github.com/phzl0/Agente_IA) inteiro, com a busca em documentos |
| `rpa:modelo` | 8 | Como o [RPA-Automation-Lab](https://github.com/phzl0/RPA-Automation-Lab) entende comandos. Nada é executado no ERP |
| `simulado:nome` | 50 | Só o próprio programa |

Para `agente` e `rpa`, preencha no `.env` a pasta do projeto e o Python do ambiente virtual dele.

## Como ler o boletim

- **Diferença pequena:** o boletim avisa quando a diferença pode ser acaso (teste de McNemar, limite de 5%).
- **Sem resposta:** falha de rede, cota ou chave fica fora da nota e aparece à parte.
- **Custo:** soma os tokens informados pela API com a tabela `precos.json`, conferida em 28/12/2026. Atualize-a quando os preços mudarem. Modelo fora da tabela aparece como "não medido".
- **Tempo:** inclui a rede e as novas tentativas. O do `agente` inclui a busca nos documentos.

## Limites

- As 50 questões são curtas e em português. Elas pegam erros claros, mas não medem criatividade nem conversas longas.
- Uma regra fixa pode reprovar uma resposta certa escrita de um jeito inesperado. Por isso o boletim mostra cada resposta.
- Na camada gratuita do Gemini, o Google pode usar o conteúdo enviado para melhorar os produtos dele. Não coloque dados reais de clientes na prova.

## Testes

```bash
python -m unittest
```
