# AWS Data Engineer visual

Site de estudo em português e em inglês para a certificação **AWS Certified Data Engineer – Associate (DEA-C01)**. São 24 temas numerados, cada um com quatro páginas:

1. **Entender:** fluxogramas e exemplos desenhados, com pouco texto
2. **Detalhes:** a parte técnica, do essencial ao funcionamento interno, com limites, custos, erros comuns e pegadinhas
3. **Exemplos:** um caso real, com a fonte, e exercícios completos com o resultado da execução
4. **Revisar:** situações de prova, perguntas rápidas, questões no formato da prova e as fontes oficiais

São 96 páginas em sequência, e toda seção tem número (4.1, 4.2 e assim por diante). Os termos sublinhados com pontinhos levam à seção que os explica, e o glossário reúne todos.

O botão **PT | EN**, no alto do menu, troca o site inteiro de língua: textos, desenhos, questões, busca e glossário. Você continua na mesma seção, e o progresso é o mesmo nas duas. Nomes de tabelas, colunas e arquivos ficam em português nas duas, porque são os dos programas do laboratório.

A página inicial mostra os próximos passos e a página em que você parou. O plano tem 74 passos em ordem, sem dia marcado: você marca cada um quando termina. Se informar a data da prova, aparece a contagem.

Além dos temas:

| Página | O que tem |
|---|---|
| Mapa da prova | As 120 habilidades do guia oficial, cada uma ligada às seções que a explicam, e o painel **Estou pronto?** |
| Questões e simulados | 273 questões originais. Três simulados de 65 questões com cronômetro, e treino sorteado. Em português, o primeiro tem o enunciado traduzido e os outros dois ficam em inglês; na versão em inglês, tudo é em inglês |
| Laboratórios | Sete práticas em uma conta da AWS, passo a passo, mais a preparação da conta |
| Tabela de decisões | 80 sinais de enunciado e a resposta que costumam pedir |
| Serviços da prova | Os 75 serviços do escopo, para que servem e onde estudar, mais a lista do que fica de fora |
| Inglês da prova | As frases e palavras que se repetem. A prova não existe em português |
| Dia da prova | Formato, ritmo e o que fazer quando travar |

Atalhos no computador: `←` e `→` mudam de página, `/` abre a busca. Buscar por `4.6` vai direto à seção 4.6.

## Como abrir

Baixe o repositório e abra `docs/index.html` no navegador. É um arquivo só e funciona sem internet. O progresso (temas, itens do guia, laboratórios e simulados) fica salvo naquele navegador.

Na mesma pasta:

| Arquivo | O que é |
|---|---|
| `docs/index.html` | O site |
| `docs/guia-visual.pdf` | Os mesmos 24 temas em 68 páginas, para imprimir (só em português) |
| `docs/aula-fundamentos.html` | Aula interativa sobre formatos, partições e processamento (só em português) |

### Em mais de um aparelho

Aberto do arquivo, o progresso fica só naquele navegador. Publicado como página do Claude com banco de dados (capacidades `db` e `user`), o site grava temas, passos, laboratórios, simulados e a data da prova na conta de quem abre, e os aparelhos se atualizam sozinhos. Para gerar a cópia dessa página, com os links do material de apoio apontando para o GitHub:

```bash
python3 montar.py nuvem/index.html --extras dados/extras-claude.json
```

## Laboratório no seu computador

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

Os arquivos de `laboratorio/aws/` são outra coisa: programas, políticas e modelos usados nos **Laboratórios** do site, que rodam na sua conta da AWS e podem gerar custo. Siga o roteiro de cada um, com a limpeza no fim.

`rodar_tudo.py` executa todos e grava os resultados em `saidas/`, de onde o site os lê. Tempos de execução mudam a cada vez.

## Como mudar um tema

1. Edite o conteúdo:
   - desenhos e exemplos: `temas/a_guardar.py`, `temas/b_mover.py` ou `temas/c_operar.py`
   - parte técnica: `detalhes/NN-tema.html` (o essencial) e `profundo/NN-tema.md` (o restante). Quando o tema já foi todo desenhado, como o S3, o primeiro fica vazio e tudo vai no segundo. Entre chaves, no título, vão as habilidades do guia que a seção cobre
   - questões: `questoes/temas.md`, `questoes/simulado-1.md`, `questoes/simulado-2.md` e `questoes/simulado-3.md`
   - laboratórios na AWS: `roteiros/lab-N.md`
   - serviços, inglês e dia da prova: `paginas/`; tabela de decisões: `dados/decisoes.json`
   - casos reais e exercícios: `exemplos/x1_guardar.py`, `exemplos/x2_mover.py` ou `exemplos/x3_operar.py`
   - termos e definições: `glossario.py`
   - perguntas e fontes: `dados/revisao.json`
   - passos do plano: `dados/passos.json`. O primeiro campo identifica o passo no progresso salvo: não mude o de um passo que já existe
2. Gere o site de novo. O programa para se alguma das 120 habilidades ficar sem seção ou sem questão, se uma questão estiver mal formada ou se um link interno não existir:

```bash
pip install -r requirements.txt
python3 montar.py
```

### A versão em inglês

Escreva sempre em português. `montar.py` monta o site duas vezes e troca cada frase pela tradução guardada em `traducao/en.json`. Frase nova ou alterada fica em português na versão em inglês até ganhar a sua tradução, e o programa avisa:

1. Rode `python3 montar.py`. As frases sem par vão para `traducao/falta.txt`, uma por linha, na forma `número|frase`.
2. Escreva um arquivo com `número|tradução`. Use `número|=` quando o texto é igual nas duas línguas.
3. Rode `python3 lingua.py ARQUIVO` e monte o site de novo.

Para corrigir uma tradução, mude direto em `traducao/en.json`. Números, datas curtas e horários passam sozinhos para o formato inglês.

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
- Em 21/12/2026, os 24 temas, as 208 questões e a lista de habilidades foram revisados contra a versão 1.2 do guia oficial, publicada em 26/11/2026. As 120 habilidades conferem com o guia. A página **Dia da prova** lista as mudanças recentes da AWS e como a prova costuma tratá-las. Os limites e cotas de cada tema e os casos reais das páginas Exemplos foram conferidos nas fontes citadas, e a página **Serviços da prova** cobre os 75 serviços do escopo.
- Os casos reais vêm de publicações da AWS, das próprias empresas ou da imprensa técnica, com link em cada um. Os números são os que elas divulgaram.
- Os resultados na página **Exemplos** vêm da execução dos programas em `laboratorio/`. Os dados são inventados para o exercício.
- Nada foi executado em uma conta da AWS. O simulador cobre a API, não o desempenho, o preço nem todos os limites do serviço real.
- Os modelos do CloudFormation passaram no `cfn-lint`, mas não foram implantados.
- Os comandos dos laboratórios passaram pelo simulador moto, e a lógica dos programas rodou com os dados do gerador. Nada disso foi executado em uma conta real.
- O simulado 3 foi escrito em 22/12/2026. Os fatos principais das respostas foram conferidos na documentação, mas ele ainda não foi resolvido às cegas.
- As questões são originais, escritas a partir do guia oficial. Não há questões copiadas da prova. O gabarito dos simulados 1 e 2 foi resolvido de novo às cegas, mas pelo mesmo autor: se discordar de uma resposta, confira na documentação.
- Nenhum material garante a aprovação. Antes de marcar a prova, faça também as 20 questões oficiais da AWS, gratuitas no Skill Builder. O simulado oficial completo exige assinatura. A página **Passos** diz o que fazer no lugar das aulas e dos simulados de fora.

## Créditos

- Textos e desenhos feitos com o Claude.
- A aula interativa usa a estrutura da skill [aula-interativa](https://github.com/gabrielgreco1/skills/tree/main/aula-interativa), de Gabriel Greco.
- Fontes Instrument Sans e IBM Plex Mono, sob a licença OFL. As licenças estão em `app/fontes/`.

Projeto pessoal de estudo, sem vínculo com a Amazon Web Services.
