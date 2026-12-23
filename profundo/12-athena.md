# Tabelas
## Três tipos de tabela, três direitos {3.1.7 2.1.5}
| Tabela | Grava com | Apagar a tabela apaga os dados? |
| Externa, estilo Hive | `INSERT INTO`, sem `UPDATE` nem `DELETE` | Não, só o registro no catálogo |
| Iceberg | `INSERT`, `UPDATE`, `DELETE` e `MERGE` | Sim |
| Criada por CTAS | O CTAS grava, e depois `INSERT INTO` | Não. Os arquivos ficam no S3 |
```sql
-- JSON de um por linha, com pasta por dia
CREATE EXTERNAL TABLE eventos (
  id string, tela string, valor double,
  itens array<struct<sku:string, qtd:int>>)
PARTITIONED BY (dt string)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
WITH SERDEPROPERTIES ('ignore.malformed.json' = 'true')
LOCATION 's3://loja-lake/bronze/eventos/';
```
O **SerDe** é a peça que sabe ler cada formato. JSON precisa estar com um objeto **por linha**. JSON “bonito”, quebrado em várias linhas, não é lido.
## Dados aninhados {3.1.7 3.2.3 1.2.6}
```sql
SELECT e.id, i.sku, i.qtd
FROM eventos e
CROSS JOIN UNNEST(e.itens) AS t(i)
WHERE e.dt = '2027-02-01';

SELECT json_extract_scalar(corpo, '$.cliente.uf') AS uf, count(*)
FROM chamadas GROUP BY 1;             -- quando a coluna é texto com JSON dentro
```
`UNNEST` transforma uma lista em linhas. O registro com lista **vazia** some, a não ser que você use `LEFT JOIN UNNEST ... ON true`.
# Custo e desempenho
## Escrever a consulta certa {3.3.4 1.2.4 1.4.1}
| Em vez de | Escreva | Por quê |
| `SELECT *` | Só as colunas | Lê menos em Parquet |
| `WHERE date(ts) = ...` em tabela particionada por `dt` | `WHERE dt = ...` | Função na coluna impede pular partição |
| Tabela pequena à esquerda do `JOIN` | Tabela **grande à esquerda** | A da direita vai para a memória de cada nó |
| `COUNT(DISTINCT x)` | `approx_distinct(x)` | Erro perto de 2%, muito menos memória |
| `ORDER BY` no resultado inteiro | Com `LIMIT`, ou sem `ORDER BY` | O Athena ordena em vários nós ao mesmo tempo, mas ordenar tudo ainda custa tempo e memória |
| Vários `LIKE` em sequência | `regexp_like(x, 'a¦b¦c')` | Uma passada só |
`Query exhausted resources at this scale factor` quer dizer que faltou memória. As saídas: menos colunas, `JOIN` na ordem certa, agregação aproximada, dividir em duas etapas com CTAS.
Com estatísticas da tabela no Glue, o **otimizador por custo** escolhe a ordem do `JOIN` sozinho.
## Pagar por dado lido ou por capacidade {3.2.5 1.2.4}
| Necessidade | Recurso |
| Investigar por que a fatura subiu | **AWS Cost Explorer**. Compare períodos e agrupe por serviço ou conta |
| Avisar quando o gasto real ou previsto passar do alvo | **AWS Budgets**. Um alerta de orçamento pode chegar com atraso |
| Cancelar uma consulta que exceda o limite de leitura | Limite por consulta no **workgroup** do Athena. Os bytes já lidos são cobrados |

| | Sob demanda | Capacidade reservada |
| Paga | Por TB lido | Por DPU reservada, por hora |
| Fila | Compartilhada, com limite por conta | Só sua |
| Melhor quando | Uso irregular | Muitas consultas pesadas, ou painel que não pode esperar |
Desde 1º/12/2026 existe também o motor **DuckDB**, em **preview**, que você escolhe no workgroup. Ele cobra pela computação usada, não por TB lido, e não faz consulta federada. Aqui e na prova, “Athena” é a versão 3, baseada no Trino.
Uma consulta de dados (DML) tem tempo limite de **30 minutos** por padrão, e dá para pedir aumento até **240 minutos**. Cada consulta lê no máximo **1 milhão de partições**.
## Reusar o que já foi calculado {1.2.4 3.2.1}
- **Reutilização de resultado:** a mesma consulta, dentro do prazo que você definir, volta sem ler nada. Boa para painel que cem pessoas abrem de manhã.
- **CTAS agendado:** grava a tabela de resumo uma vez por dia, e o painel lê a pequena.
- **SPICE no Amazon Quick:** importa o resultado, e o painel nem chama o Athena.
- **Resultado gerenciado:** o Athena guarda a saída por 24 horas sem você criar um bucket para isso. Não funciona junto com a reutilização de resultado.
# Integrar
## Notebooks com Spark {3.2.4 3.2.2 3.2.1}
Crie um **workgroup do tipo Spark** e um notebook. A sessão começa em segundos, sem cluster, e a cobrança é por DPU-hora enquanto ela está aberta.
```python
df = spark.sql("SELECT uf, valor, situacao FROM prata.pedidos WHERE dt >= '2027-01-01'")
df.describe("valor").show()                          # média, desvio, mínimo, máximo
df.filter("valor < 0").groupBy("situacao").count().show()

import matplotlib.pyplot as plt
df.groupBy("uf").sum("valor").toPandas().plot.bar(x="uf")
%matplot plt
```
Use notebook para **explorar**: perfil, gráfico, teste de regra. Para rodar todo dia, leve o código para um job do Glue.
`describe` mostra contagem de valores não nulos, média e extremos. Compare a contagem da coluna com `df.count()`. Antes de descartar um valor alto, confira a unidade e o registro de origem. Um valor raro pode ser válido.
## Consulta federada {1.2.2 1.2.3 2.1.5}
```desenho
fluxo({"a": (0, 0, "lupa", "Athena", "um só SELECT", "proc"), "l": (1, 0, "raio", "Conector", "roda em Lambda", "proc"), "d": (2, 0, "db", "DynamoDB, RDS", "e mais de 25 fontes", "store"), "s": (1, 1, "balde", "S3", "tabelas do lake", "store")}, ["a>l", "l>d", "a>s"], "O conector empurra o filtro para a origem quando consegue e grava o excesso em um bucket de apoio.")
```
Serve para consulta pontual que junta o lake com um banco. Para rodar toda hora, copie o dado: cada consulta federada pesa na origem, e o conector em Lambda tem os limites da Lambda. Desde abril de 2026 há também **conectores gerenciados** para 12 fontes, como DynamoDB, PostgreSQL e MySQL, que o Athena cria e mantém.
Com a **passagem direta** (*query passthrough*), você manda a consulta inteira na linguagem da origem, e ela executa lá. Ajuda quando o filtro ou a agregação não desce sozinho. Só serve para leitura.
## Chamar de um programa {3.1.3 3.1.8}
```python
q = athena.start_query_execution(
    QueryString="SELECT uf, sum(valor) FROM ouro.vendas WHERE dt = ? GROUP BY uf",
    ExecutionParameters=["'2027-02-01'"],
    WorkGroup="painel",
    ResultReuseConfiguration={"ResultReuseByAgeConfiguration": {"Enabled": True, "MaxAgeInMinutes": 60}})
athena.get_query_execution(QueryExecutionId=q["QueryExecutionId"])["QueryExecution"]["Status"]["State"]
```
A chamada **não espera**. No Step Functions, use `startQueryExecution.sync`. Fora dele, escute o evento de mudança de estado no EventBridge em vez de ficar perguntando.
## Quem vê o quê {4.2.4 4.1.5 4.3.2}
| Camada | Controla |
| IAM | Quais workgroups e ações a pessoa usa |
| Glue e Lake Formation | Quais tabelas, colunas e linhas |
| S3 | Ler os dados e gravar o resultado |
| KMS | Decifrar dados e cifrar resultado |
O workgroup pode **impor** as próprias configurações de resultado e criptografia. Assim, ninguém grava a saída em uma pasta pessoal sem cifrar.
# Na hora da prova
## Pegadinhas deste tema
- **`LIMIT` não reduz o custo** de forma confiável, e `CREATE VIEW` não guarda resultado.
- **Athena não tem índice nem cluster para aumentar.** A resposta está nos arquivos.
- **Apagar linhas** exige tabela Iceberg. Na tabela comum, só regravando a partição.
- **DDL não é cobrado.** `ADD PARTITION` e `CREATE TABLE` não leem dado.
- **“Painel com centenas de usuários o dia todo”** tende a Redshift ou SPICE. “Consulta de vez em quando” é Athena.
