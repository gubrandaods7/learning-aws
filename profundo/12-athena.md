# Ler menos
## Quanto custa uma consulta {1.2.4 3.3.4}
O preço de referência é US$ 5 por TB lido em várias regiões; confira a sua. A conta arredonda para o megabyte acima, com mínimo de 10 MB por consulta, e DDL não é cobrado.
| Como os dados estão | Lido por consulta | Custo por consulta | 1.000 consultas por mês |
| CSV | 1 TB | US$ 5,00 | US$ 5.000,00 |
| Parquet, só as colunas usadas | 47 GB | US$ 0,24 | US$ 235,56 |
| Parquet, colunas e partição do dia | 3,0 GB | US$ 0,015 | US$ 14,81 |
A proporção muda conforme a largura da tabela e a compressão. A ordem de grandeza é o que importa.
## Como ele decide o que ler {2.4.5 1.4.1}
```sql
SELECT uf, valor FROM vendas WHERE dia = '2027-02-02' AND valor = 150;
```
```desenho
fita([("1. Pastas", "~dia_1 +dia_2 ~dia_3", "a partição escolhe a pasta"), ("2. Colunas", "~id +uf +valor ~cpf ~obs", "o Parquet lê só as citadas"), ("3. Grupos de linhas", "~0_a_99 +100_a_199 ~200_a_299", "o mínimo e o máximo eliminam os outros")], "Três peneiras, nesta ordem. A última só ajuda se os dados estiverem ordenados por aquela coluna.")
```
É por isso que `SELECT *` sai caro: ele desliga a segunda peneira.
## Partição ou bucket {2.4.5 2.4.2}
```desenho
lados(("Partição por dia", "move", ft([("dia=01", "=todos_os_clientes", ""), ("dia=02", "=todos_os_clientes", "")]) + texto("`WHERE dia = 2` abre uma pasta.")), ("Bucket por cliente", "store", ft([("Arquivo 0", "=cliente_4 =cliente_8", ""), ("Arquivo 1", "+cliente_1 +cliente_5", ""), ("Arquivo 2", "=cliente_2 =cliente_6", "")]) + texto("`WHERE cliente = 5` abre um arquivo.")))
```
|  | Partição | Bucketing |
| Divide por | Valor da coluna, em pastas | Hash da coluna, em um número fixo de arquivos |
| Boa para | Poucos valores: data, região | Muitos valores: cliente, produto |
| Se errar | Milhões de pastas minúsculas | Arquivos desiguais |
As duas se combinam: partição por dia e bucket por cliente.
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
## Reusar o que já foi calculado {1.2.4 3.2.1}
Cem pessoas abrem o mesmo painel de manhã:
```desenho
barras([("Sem reuso", 100, "lê 100 vezes", "bad"), ("Com reuso de resultado", 1, "lê 1 vez", "store")])
```
- **Reutilização de resultado:** a mesma consulta, dentro do prazo que você definir, volta sem ler nada. Boa para painel que cem pessoas abrem de manhã.
- **CTAS agendado:** grava a tabela de resumo uma vez por dia, e o painel lê a pequena.
- **SPICE no Amazon Quick:** importa o resultado, e o painel nem chama o Athena.
- **Resultado gerenciado:** o Athena guarda a saída por 24 horas sem você criar um bucket para isso. Não funciona junto com a reutilização de resultado.
## Pagar por dado lido ou por capacidade {3.2.5 1.2.4}
| | Sob demanda | Capacidade reservada |
| Paga | Por TB lido | Por DPU reservada, por hora |
| Fila | Compartilhada, com limite por conta | Só sua |
| Melhor quando | Uso irregular | Muitas consultas pesadas, ou painel que não pode esperar |
Desde 1º/12/2026 existe também o motor **DuckDB**, em **preview**, que você escolhe no workgroup. Ele cobra pela computação usada, não por TB lido, e não faz consulta federada. Aqui e na prova, “Athena” é a versão 3, baseada no Trino.
**Vigiar o gasto** é outra coisa:
| Necessidade | Recurso |
| Investigar por que a fatura subiu | **AWS Cost Explorer**. Compare períodos e agrupe por serviço ou conta |
| Avisar quando o gasto real ou previsto passar do alvo | **AWS Budgets**. Um alerta de orçamento pode chegar com atraso |
| Cancelar uma consulta que exceda o limite de leitura | Limite por consulta no **workgroup** do Athena. Os bytes já lidos são cobrados |
Uma consulta de dados (DML) tem tempo limite de **30 minutos** por padrão, e dá para pedir aumento até **240 minutos**. Cada consulta lê no máximo **1 milhão de partições**.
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
## CTAS: converter e particionar com SQL {3.1.7 1.2.6}
Cada CTAS ou `INSERT` grava no máximo 100 partições de uma vez. Para mais, repita em blocos.
```sql
CREATE TABLE ouro.vendas
WITH (format = 'PARQUET', write_compression = 'SNAPPY',
      external_location = 's3://meu-lake/ouro/vendas/',
      partitioned_by = ARRAY['dia'])
AS SELECT pedido_id, uf, valor, dia FROM bronze.vendas_csv;   -- partição por último

INSERT INTO ouro.vendas
SELECT pedido_id, uf, valor, dia FROM bronze.vendas_csv WHERE dia = '2027-02-01';
```
## Projeção de partições {2.2.4 2.4.5}
Com milhares de partições, só perguntar ao catálogo quais existem já demora. Na projeção, o Athena **calcula** os caminhos a partir de uma regra.
```sql
CREATE EXTERNAL TABLE logs (ip string, rota string, status int)
PARTITIONED BY (dia string)
STORED AS PARQUET LOCATION 's3://meu-lake/logs/'
TBLPROPERTIES (
  'projection.enabled' = 'true',
  'projection.dia.type' = 'date',
  'projection.dia.range' = '2026-01-01,NOW',
  'projection.dia.format' = 'yyyy-MM-dd',
  'storage.location.template' = 's3://meu-lake/logs/dia=${dia}/');
```
**Cuidado:** sempre filtre pela coluna projetada. Sem filtro, o Athena tenta todos os valores possíveis, e cada um vira uma listagem no S3.
## Dados aninhados {3.1.7 3.2.3 1.2.6}
`UNNEST` transforma uma lista em linhas:
```desenho
lados(("Na tabela", "n", grade(["id", "itens"], [["1", "[caneta, caderno]"], ["2", "-[ ]"]], "", True, True)), ("Depois do UNNEST", "proc", grade(["id", "sku"], [["1", "caneta"], ["1", "caderno"]], "", True, True) + texto("O pedido 2 sumiu: a lista dele era vazia.")))
```
Para manter o pedido sem itens, use `LEFT JOIN UNNEST ... ON true`.
```sql
SELECT e.id, i.sku, i.qtd
FROM eventos e
CROSS JOIN UNNEST(e.itens) AS t(i)
WHERE e.dt = '2027-02-01';

SELECT json_extract_scalar(corpo, '$.cliente.uf') AS uf, count(*)
FROM chamadas GROUP BY 1;             -- quando a coluna é texto com JSON dentro
```
# Integrar
## Consulta federada {1.2.2 1.2.3 2.1.5}
```desenho
fluxo({"a": (0, 0, "lupa", "Athena", "um só SELECT", "proc"), "l": (1, 0, "raio", "Conector", "roda em Lambda", "proc"), "d": (2, 0, "db", "DynamoDB, RDS", "e mais de 25 fontes", "store"), "s": (1, 1, "balde", "S3", "tabelas do lake", "store")}, ["a>l", "l>d", "a>s"], "O conector empurra o filtro para a origem quando consegue e grava o excesso em um bucket de apoio.")
```
Serve para consulta pontual que junta o lake com um banco. Para rodar toda hora, copie o dado: cada consulta federada pesa na origem, e o conector em Lambda tem os limites da Lambda. Desde abril de 2026 há também **conectores gerenciados** para 12 fontes, como DynamoDB, PostgreSQL e MySQL, que o Athena cria e mantém.
Com a **passagem direta** (query passthrough), você manda a consulta inteira na linguagem da origem, e ela executa lá. Ajuda quando o filtro ou a agregação não desce sozinho. Só serve para leitura.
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
## Chamar de um programa {3.1.3 3.1.8}
```python
q = athena.start_query_execution(
    QueryString="SELECT uf, sum(valor) FROM ouro.vendas WHERE dt = ? GROUP BY uf",
    ExecutionParameters=["'2027-02-01'"],
    WorkGroup="painel",
    ResultReuseConfiguration={"ResultReuseByAgeConfiguration": {"Enabled": True, "MaxAgeInMinutes": 60}})
athena.get_query_execution(QueryExecutionId=q["QueryExecutionId"])["QueryExecution"]["Status"]["State"]
```
```desenho
linha([("0 s", "Seu código pede", "e recebe só um id", "proc"), ("0 a 40 s", "O Athena trabalha", "o código não espera", "n"), ("40 s", "Resultado no S3", "o EventBridge avisa que acabou", "store")])
```
No Step Functions, use `startQueryExecution.sync`. Fora dele, escute o evento de mudança de estado em vez de ficar perguntando.
# Operar
## Workgroups {4.2.4 3.2.5}
- Separam equipes: cada uma com seu histórico, local de resultado, criptografia e permissões.
- **Limite por consulta** cancela a que ler mais que o permitido. **Limite do grupo** dispara alarme pelo CloudWatch.
- **Reutilização de resultado** devolve a resposta anterior sem ler de novo, se os dados aceitam algum atraso.
- **Capacidade provisionada** reserva DPUs para cargas que não podem esperar.
O workgroup pode **impor** as próprias configurações de resultado e criptografia. Assim, ninguém grava a saída em uma pasta pessoal sem cifrar.
## Quem vê o quê {4.2.4 4.1.5 4.3.2}
Uma consulta passa por quatro portas. Se uma fechar, vem `Access Denied`:
| Camada | Controla |
| IAM | Quais workgroups e ações a pessoa usa |
| Glue e Lake Formation | Quais tabelas, colunas e linhas |
| S3 | Ler os dados e gravar o resultado |
| KMS | Decifrar dados e cifrar resultado |
## Diagnóstico rápido {3.3.4 3.3.6}
| Sintoma | Causa provável | Correção |
| Retorna zero linhas | Partição não registrada | Adicionar a partição ou usar projeção |
| `HIVE_BAD_DATA` | Tipo da tabela diferente do arquivo | Corrigir o schema ou reconverter |
| `Access Denied` | Falta permissão em uma das camadas | Conferir IAM, bucket, KMS, Lake Formation e local do resultado |
| `SlowDown` | Muitos arquivos pequenos no mesmo prefixo | Compactar e repartir prefixos |
| Lento com poucas linhas | Milhares de arquivos pequenos | Compactar para 128 MB ou mais |
## Outras capacidades {3.1.7 3.2.4}
| Recurso | Uso |
| Views | Guardam a consulta, não o resultado. `CREATE VIEW` não economiza leitura |
| `EXPLAIN ANALYZE` | Mostra dados lidos em cada etapa |
| `UNLOAD` | Grava o resultado em Parquet, ORC, Avro ou JSON |
| Consultas preparadas | Recebem parâmetros de fora. Montar SQL colando texto abre a porta para injeção |
Cada resultado vira um arquivo no S3. Ponha uma regra de lifecycle nessa pasta.
# Na hora da prova
## Pegadinhas deste tema
- **`LIMIT` não reduz o custo** de forma confiável, e `CREATE VIEW` não guarda resultado.
- **Athena não tem índice nem cluster para aumentar.** A resposta está nos arquivos.
- **Apagar linhas** exige tabela Iceberg. Na tabela comum, só regravando a partição.
- **DDL não é cobrado.** `ADD PARTITION` e `CREATE TABLE` não leem dado.
- **“Painel com centenas de usuários o dia todo”** tende a Redshift ou SPICE. “Consulta de vez em quando” é Athena.
