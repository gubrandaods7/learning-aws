# Arquitetura
## Volume, velocidade e variedade decidem o serviço {1.2.9}
O guia da prova cita os três Vs. Na questão, eles aparecem disfarçados em números e adjetivos.
| V | Como aparece no enunciado | O que muda na resposta |
| Volume | “2 TB por dia”, “cresce 30% ao ano” | Formato colunar, partição, processamento distribuído |
| Velocidade | “em até 5 segundos”, “toda madrugada” | Streaming, microlote ou lote |
| Variedade | “JSON aninhado, PDF e tabelas” | Onde guardar e quando aplicar o schema |
Sobre variedade, separe três casos. **Estruturado** tem colunas fixas, como uma tabela do RDS. **Semiestruturado** carrega a estrutura junto, como JSON e Avro. **Não estruturado** não tem campos: PDF, áudio, imagem. O S3 guarda os três. O banco relacional só fica confortável com o primeiro.
## Schema na gravação ou na leitura {2.2.2 2.4.2}
| | Schema na gravação | Schema na leitura |
| Onde | RDS, Redshift | S3 com Athena, Glue e Spectrum |
| Erro aparece | Na carga, que falha | Na consulta, que devolve nulo ou quebra |
| Vantagem | Dado sempre no formato combinado | Guarda primeiro, decide depois |
| Risco | Mudança na origem para a carga | Lake que ninguém entende |
Um **lakehouse** junta os dois: arquivo aberto no S3, com tabela Iceberg que recusa gravação fora do schema.
## ETL ou ELT {1.2.5 3.1.4}
**ETL** (Extract, Transform, Load) extrai, transforma e carrega. **ELT** (Extract, Load, Transform) carrega os dados brutos e usa o destino para transformá-los.
| Sinal na questão | Escolha |
| Dado pessoal não pode chegar ao destino | ETL: mascare no caminho, com Glue ou Lambda |
| O warehouse tem folga e a equipe só sabe SQL | ELT: `COPY` e depois SQL no Redshift |
| Vão surgir análises que ninguém previu | ELT: o dado cru continua disponível |
| Arquivo em formato que o destino não lê | ETL: converta antes |
## Bronze, prata e ouro {1.2.3 2.4.2}
```desenho
fluxo({"o": (0, 0, "db", "Origens", "bancos, APIs, eventos", "n"), "b": (1, 0, "balde", "Bronze", "igual à origem", "store"), "p": (2, 0, "balde", "Prata", "limpo e sem repetição", "store"), "u": (3, 0, "balde", "Ouro", "pronto para o negócio", "store"), "c": (4, 0, "graf", "Consumo", "painel, API, modelo", "proc")}, ["o>b", "b>p|valida", "p>u|agrega", "u>c"], "Cada camada só lê a anterior. Se a regra da prata estiver errada, ela é refeita a partir da bronze.")
```
| Camada | Regra | Formato comum | Quem lê |
| Bronze | Nunca edite. Só acrescente, com a data de chegada | O original ou Parquet | Só os pipelines |
| Prata | Tipos certos, sem duplicata, chaves conferidas | Parquet ou Iceberg | Engenheiros e cientistas |
| Ouro | Uma tabela por pergunta do negócio | Parquet, Iceberg ou Redshift | Analistas e painéis |
O motivo de guardar a bronze é o **replay**: com ela, dá para recalcular tudo sem voltar à origem, que talvez já tenha apagado o histórico.
# Modelagem
## Fato, dimensão e grão {2.4.1}
Uma tabela **fato** guarda o que aconteceu, em números: venda, clique, pagamento. A **dimensão** descreve quem, o quê, onde e quando. Antes de desenhar, defina o **grão**: o que uma linha da fato representa. “Um item de um pedido” é um grão. “Vendas” não é.
| Modelo | Como é | Ganha | Perde |
| Estrela | Fato no centro, dimensões em volta, sem subdivisão | Poucos `JOIN`, fácil de entender | Repete texto nas dimensões |
| Floco de neve | Dimensões divididas em outras: cidade, estado, país | Menos repetição | Mais `JOIN`, consulta mais lenta |
| Tabelão | Tudo em uma tabela larga | Nenhum `JOIN`. Bom em Parquet, que lê só as colunas pedidas | Mudança em uma dimensão obriga a regravar |
| Normalizado | Cada fato em um lugar só | Gravação segura no OLTP | Ruim para análise |
Na prova, “warehouse para BI” quase sempre pede **estrela**. “Aplicação que grava muitas linhas pequenas” pede normalizado.
## Quando a dimensão muda: SCD {2.4.2}
A cliente 9 mudou de São Paulo para o Rio. O que acontece com as vendas antigas dela no relatório por estado?
```desenho
lados(("Tipo 1: sobrescreve", "n", grade(["id", "uf"], [["9", "+RJ"]], "", True, True)), ("Tipo 2: cria versão", "store", grade(["id", "uf", "de", "até"], [["~9", "~SP", "~jan/24", "~jan/27"], ["+9", "+RJ", "+jan/27", "+hoje"]], "", True, True)), ("Tipo 3: coluna extra", "n", grade(["id", "uf", "uf_antes"], [["9", "+RJ", "SP"]], "", True, True)), cap="No tipo 1, as vendas antigas passam a contar para o Rio. No tipo 2, continuam em São Paulo.")
```
| Tipo | Use quando |
| 1 | Só importa o valor atual, ou é correção de erro |
| 2 | O histórico precisa ficar certo. É o mais cobrado |
| 3 | Basta comparar o atual com o anterior |
O tipo 2 exige uma **chave substituta**, um número próprio para cada versão, porque `cliente_id` deixa de ser único. A gravação se faz com `MERGE`: fecha a linha antiga e insere a nova.
# Processamento
## Como um motor distribuído trabalha {1.4.10 1.4.1}
```desenho
fluxo({"d": (0, 1, "srv", "Coordenador", "divide o trabalho", "gov"), "a": (1, 0, "eng", "Executor 1", "partições 1 e 2", "proc"), "b": (1, 1, "eng", "Executor 2", "partições 3 e 4", "proc"), "c": (1, 2, "eng", "Executor 3", "partições 5 e 6", "proc"), "r": (2, 1, "tab", "Resultado", "junta as partes", "store")}, ["d>a", "d>b", "d>c", "a>r", "b>r", "c>r"], "Vale para Spark, Athena e Redshift. Muda o nome das peças, não a ideia.")
```
- **Paralelismo tem teto.** Com 6 partições, o sétimo executor fica parado. Mais máquinas só ajudam se houver trabalho dividido para elas.
- **O mais lento manda.** A etapa termina quando a última tarefa termina. Por isso o skew dói tanto.
- **Mover dado é caro.** `JOIN`, `GROUP BY` e `ORDER BY` fazem as linhas trocarem de máquina. Filtro e conversão, não.
- **Falha é normal.** Se uma máquina cai, só as partições dela são refeitas, porque o motor sabe de onde vieram.
## Escolher o tamanho da partição {2.4.5}
Um sistema gera 1 TB por ano em Parquet. Particionar por dia, por hora ou por cliente?
```desenho
conta([("Por dia", "1.000 GB ÷ 365", "2,7 GB por pasta"), ("Por hora", "1.000 GB ÷ 8.760", "114 MB por pasta"), ("Por cliente, 200 mil clientes", "1.000 GB ÷ 200.000", "5 MB por pasta"), ("Resposta", "dia, com arquivos de 128 a 512 MB", "cerca de 10 arquivos por pasta")], "Com menos de 1 GB por partição, desconfie: você está criando arquivos pequenos.")
```
Se as consultas também filtram por cliente, não crie outra pasta. Grave **ordenado** por cliente, ou use **bucketing**, que separa as linhas por hash em um número fixo de arquivos.
| Técnica | Boa para coluna com | Exemplo |
| Partição | Poucos valores, sempre no filtro | Data, país |
| Bucketing | Muitos valores, filtro por igualdade ou `JOIN` | `cliente_id` |
| Ordenação | Faixas, filtro ocasional | Horário, valor |
## Trazer tudo ou só o que mudou {1.1.3}
| Estratégia | Como sabe o que mudou | Cuidado |
| Carga completa | Não sabe. Traz tudo | O custo cresce com o volume relido |
| Incremental por marca | Guarda o maior `atualizado_em` e pede os maiores que ele | Não vê linha **apagada** e perde registro atrasado |
| CDC | Lê o log do banco | Pega inclusão, mudança e exclusão. Exige configurar o log |
Para o registro atrasado, recue a marca: se a última carga parou às 10h, busque desde as 9h e deixe o `MERGE` descartar o repetido. A questão costuma dar a pista em “as exclusões não aparecem no lake”. Aí a resposta é CDC.
## Estruturas de dados que a prova cita {1.4.11}
| Estrutura | Ideia | Onde você já usa |
| Tabela hash | Uma conta leva direto à posição | Chave de partição do DynamoDB, `JOIN` por hash |
| Árvore B | Chaves ordenadas indicam qual ramo seguir | Índice do PostgreSQL. Serve para faixa e ordenação |
| Grafo | Nós ligados por relações | Neptune, linhagem de dados |
| DAG | Grafo dirigido sem ciclos | Airflow, plano do Spark |
| Fila | O primeiro que entra sai primeiro | SQS FIFO |
| Filtro de Bloom | Diz “com certeza não está” gastando pouca memória | Parquet e Iceberg, para pular arquivo |
| HyperLogLog | Conta distintos por aproximação | `approx_distinct` no Athena |
Para testar se um ID já apareceu, use um **conjunto** baseado em hash. Para buscar uma faixa de datas, um índice em **árvore B**. Para decidir a ordem de execução de um DAG, use **ordenação topológica**. Uma etapa só fica pronta quando todas as suas dependências terminam. Se duas etapas dependem uma da outra, há um ciclo.
## Amostrar com SQL {3.4.4}
```sql
-- Athena: cerca de 10% das linhas, sorteadas uma a uma
SELECT * FROM vendas TABLESAMPLE BERNOULLI (10);

-- Estratificada: até 100 linhas de cada situação, mesmo das raras
SELECT * FROM (
  SELECT v.*, ROW_NUMBER() OVER (PARTITION BY situacao ORDER BY random()) AS n
  FROM vendas v)
WHERE n <= 100;
```
`BERNOULLI` lê a tabela inteira e descarta linhas. `SYSTEM` sorteia blocos de arquivo: lê menos e custa menos, mas a amostra pode sair enviesada se o arquivo estiver ordenado.
# Na hora da prova
## Pegadinhas deste tema
- **“Comprimir em gzip resolve.”** Resolve o tamanho, não o paralelismo, se for CSV ou JSON.
- **“Particionar por mais colunas deixa mais rápido.”** Só até o ponto em que os arquivos ficam pequenos.
- **“Parquet para gravar evento a evento.”** Não. Colunar precisa de muitas linhas por arquivo. Para evento, Avro ou JSON, e conversão depois.
- **“Exatamente uma vez.”** Quase sempre é “pelo menos uma vez” com destino idempotente.
- **“Tempo real.”** Se a questão aceita 1 minuto, microlote é mais barato e mais simples.
