# AWS Data Engineer visual

Site de estudo em português para a certificação **AWS Certified Data Engineer – Associate (DEA-C01)**. São 24 temas, cada um em três abas:

- **Entender:** fluxogramas e exemplos desenhados, com pouco texto
- **Detalhes:** a parte técnica, com tabelas e código
- **Revisar:** situações de prova, perguntas rápidas e as fontes oficiais

A página inicial mostra o que estudar no dia e quantos dias faltam para a prova.

## Como abrir

Baixe o repositório e abra `docs/index.html` no navegador. É um arquivo só e funciona sem internet. Os temas marcados como estudados ficam salvos naquele navegador.

Na mesma pasta:

| Arquivo | O que é |
|---|---|
| `docs/index.html` | O site |
| `docs/guia-visual.pdf` | Os mesmos 24 temas em 68 páginas, para imprimir |
| `docs/aula-fundamentos.html` | Aula interativa sobre formatos, partições e processamento |

## Como mudar um tema

1. Edite o conteúdo:
   - desenhos e exemplos: `temas/a_guardar.py`, `temas/b_mover.py` ou `temas/c_operar.py`
   - parte técnica: `detalhes/NN-tema.html`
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
- As medições de CSV e Parquet e os resultados de SQL vêm de execuções reais em DuckDB e Spark local.
- O código que depende da AWS (Glue, Lambda, Step Functions, políticas IAM) é de referência e não foi executado em uma conta.
- As perguntas são originais. Não há questões copiadas da prova.

## Créditos

- Textos e desenhos feitos com o Claude.
- A aula interativa usa a estrutura da skill [aula-interativa](https://github.com/gabrielgreco1/skills/tree/main/aula-interativa), de Gabriel Greco.
- Fontes Instrument Sans e IBM Plex Mono, sob a licença OFL. As licenças estão em `app/fontes/`.

Projeto pessoal de estudo, sem vínculo com a Amazon Web Services.
