# AWS Data Engineer visual

Site de estudo em português para a certificação **AWS Certified Data Engineer – Associate (DEA-C01)**. São 24 temas numerados, cada um com quatro páginas:

1. **Entender:** fluxogramas e exemplos desenhados, com pouco texto
2. **Detalhes:** a parte técnica, com tabelas e código
3. **Exemplos:** um caso real, com a fonte, e exercícios completos com o resultado da execução
4. **Revisar:** situações de prova, perguntas rápidas e as fontes oficiais

São 96 páginas em sequência, e toda seção tem número (4.1, 4.2 e assim por diante). Os termos sublinhados com pontinhos levam à seção que os explica, e o glossário reúne todos.

A página inicial mostra o que estudar no dia, quantos dias faltam para a prova e a página em que você parou.

Atalhos no computador: `←` e `→` mudam de página, `/` abre a busca. Buscar por `4.6` vai direto à seção 4.6.

## Como abrir

Baixe o repositório e abra `docs/index.html` no navegador. É um arquivo só e funciona sem internet. Os temas marcados como estudados e a página atual ficam salvos naquele navegador.

Na mesma pasta:

| Arquivo | O que é |
|---|---|
| `docs/index.html` | O site |
| `docs/guia-visual.pdf` | Os mesmos 24 temas em 68 páginas, para imprimir |
| `docs/aula-fundamentos.html` | Aula interativa sobre formatos, partições e processamento |

## Laboratório

A pasta `laboratorio/` tem um programa por tema, com o número do tema no nome. Rodam no seu computador, sem conta na AWS e sem custo: os serviços da AWS são simulados pelo [moto](https://github.com/getmoto/moto), e o resto usa DuckDB, Spark, Iceberg e PostgreSQL locais.

```bash
cd laboratorio
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 04_dynamodb.py
```

Testado no Linux com Python 3.13. No Windows, use o WSL, que segue os mesmos comandos.

Três programas pedem algo a mais:

| Programa | Precisa de |
|---|---|
| `05_rds.py` | PostgreSQL. Informe a conexão na variável `PG`, como `PG="host=localhost user=postgres"`. Ele só mexe no schema `lab_aws` |
| `11_glue.py` e `14_spark.py` | Java 17 ou mais novo |

`rodar_tudo.py` executa todos e grava os resultados em `saidas/`, de onde o site os lê. Tempos de execução mudam a cada vez.

## Como mudar um tema

1. Edite o conteúdo:
   - desenhos e exemplos: `temas/a_guardar.py`, `temas/b_mover.py` ou `temas/c_operar.py`
   - parte técnica: `detalhes/NN-tema.html`
   - casos reais e exercícios: `exemplos/x1_guardar.py`, `exemplos/x2_mover.py` ou `exemplos/x3_operar.py`
   - termos e definições: `glossario.py`
   - perguntas e fontes: `dados/revisao.json`
   - datas: `dados/cronograma.json`
2. Gere o site de novo:

```bash
pip install -r requirements.txt
python3 montar.py
```

Um fluxograma é uma lista de caixas e setas. O mesmo desenho sai deitado no computador e em pé no celular:

```python
fluxo({
    "s": (0, 0, "balde", "S3", "pasta bronze", "store"),   # coluna, linha, ícone, título, subtítulo, cor
    "g": (1, 0, "eng", "Glue", "limpa os dados", "proc"),
    "a": (2, 0, "lupa", "Athena", "consulta", "proc")},
    ["s>g|novo arquivo", "g>a"],
    "Legenda do desenho.")
```

As cores têm sempre o mesmo significado: azul processa, verde guarda, laranja movimenta, roxo governa, vermelho é problema e cinza é neutro.

## O que foi conferido

- O conteúdo foi escrito a partir da documentação da AWS, consultada em dezembro de 2026. Limites, preços e nomes mudam: antes da prova, confira pelos links em **Revisar**.
- Os casos reais vêm de publicações da AWS, das próprias empresas ou da imprensa técnica, com link em cada um. Os números são os que elas divulgaram.
- Os resultados na página **Exemplos** vêm da execução dos programas em `laboratorio/`. Os dados são inventados para o exercício.
- Nada foi executado em uma conta da AWS. O simulador cobre a API, não o desempenho, o preço nem todos os limites do serviço real.
- Os modelos do CloudFormation passaram no `cfn-lint`, mas não foram implantados.
- As perguntas são originais. Não há questões copiadas da prova.

## Créditos

- Textos e desenhos feitos com o Claude.
- A aula interativa usa a estrutura da skill [aula-interativa](https://github.com/gabrielgreco1/skills/tree/main/aula-interativa), de Gabriel Greco.
- Fontes Instrument Sans e IBM Plex Mono, sob a licença OFL. As licenças estão em `app/fontes/`.

Projeto pessoal de estudo, sem vínculo com a Amazon Web Services.
