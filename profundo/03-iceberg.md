# Partição e schema
## Partição oculta: as transformações {2.1.7 2.4.5}
No Hive, você cria uma coluna `ano`, outra `mes`, e todo mundo precisa lembrar de filtrar por elas. No Iceberg, você declara uma **transformação** da coluna original, e o filtro comum já basta.
| Transformação | Agrupa por | Boa para |
| `year(ts)`, `month(ts)`, `day(ts)`, `hour(ts)` | Tempo | Eventos e vendas |
| `bucket(16, cliente_id)` | Hash em 16 partes | Coluna com muitos valores, usada em igualdade |
| `truncate(3, cep)` | Começo do valor | Códigos com prefixo |
| A própria coluna | Valor | Poucos valores, como país |
```sql
CREATE TABLE vendas (id bigint, cliente_id bigint, ts timestamp, valor decimal(12,2))
PARTITIONED BY (day(ts), bucket(16, cliente_id))
LOCATION 's3://loja-lake/prata/vendas/'
TBLPROPERTIES ('table_type' = 'ICEBERG', 'format' = 'parquet');

SELECT sum(valor) FROM vendas                    -- o filtro em ts já pula pastas
WHERE ts >= timestamp '2027-01-10 00:00' AND cliente_id = 42;
```
A regra de partição também pode mudar depois, sem regravar a tabela. É a **evolução de partição**: o dado novo segue a regra nova, e os arquivos antigos ficam como estavam. A consulta lê os dois. O SQL do Athena não tem esse comando, então rode no Spark, com as extensões do Iceberg:
```sql
ALTER TABLE catalogo.db.vendas REPLACE PARTITION FIELD month(ts) WITH day(ts);
```
## Mudar o schema sem regravar {2.4.2}
O Iceberg identifica cada coluna por um **número**, não pelo nome nem pela posição. Por isso renomear não quebra nada: o número continua o mesmo.
| Mudança | Iceberg | Parquet solto com catálogo Hive |
| Acrescentar coluna | Sim | Sim |
| Renomear coluna | Sim | A coluna antiga vira nulo |
| Remover coluna e recriar com o mesmo nome | Começa vazia | O valor antigo reaparece |
| `int` para `bigint`, `float` para `double` | Sim | Costuma dar erro de tipo |
| Texto para número | Não. Crie outra coluna | Não |
# Operar no dia a dia
## Os comandos que caem {2.1.7 3.2.3 2.3.5}
| Comando no Athena | Faz |
| `SELECT ... FOR TIMESTAMP AS OF ts` | Lê como estava naquele instante |
| `SELECT ... FOR VERSION AS OF id` | Lê um snapshot específico |
| `SELECT * FROM "vendas$history"` | Lista os snapshots. Há também `$files`, `$partitions` e `$manifests` |
| `OPTIMIZE vendas REWRITE DATA USING BIN_PACK` | Junta arquivos pequenos e aplica exclusões pendentes |
| `VACUUM vendas` | Expira snapshots antigos e remove arquivos órfãos |
| `MERGE INTO` | Insere, atualiza e apaga em um comando |
`OPTIMIZE` melhora a leitura, mas **aumenta** o espaço até o próximo `VACUUM`, porque os arquivos antigos ainda pertencem a snapshots vivos.
No Athena, `DELETE` em Iceberg usa **merge-on-read**. Ele grava as posições que a leitura deve ignorar. O snapshot atual ainda pode apontar para o Parquet com a linha excluída. Para a remoção física, confirme que os arquivos afetados foram reescritos, expire os snapshots elegíveis e remova os arquivos sem referência. Confira também as versões anteriores no S3. `VACUUM` sozinho preserva arquivos ainda em uso.
## Aplicar CDC em uma tabela Iceberg {2.4.2 1.2.3}
O DMS entrega inclusões, mudanças e exclusões com a coluna `op`. Primeiro fique com a última versão de cada chave, depois aplique tudo de uma vez.
```sql
MERGE INTO prata.clientes AS d
USING (
  SELECT * FROM (
    SELECT c.*, ROW_NUMBER() OVER (PARTITION BY id ORDER BY ts_mudanca DESC) AS n
    FROM bronze.clientes_cdc c
    WHERE dt = '2027-01-14')
  WHERE n = 1) AS o
ON d.id = o.id
WHEN MATCHED AND o.op = 'D' THEN DELETE
WHEN MATCHED THEN UPDATE SET nome = o.nome, uf = o.uf, ts_mudanca = o.ts_mudanca
WHEN NOT MATCHED AND o.op <> 'D' THEN INSERT (id, nome, uf, ts_mudanca)
  VALUES (o.id, o.nome, o.uf, o.ts_mudanca);
```
Sem o `ROW_NUMBER`, duas mudanças na mesma chave fazem o `MERGE` falhar, porque uma linha do destino encontra duas na origem.
## Quem cuida da manutenção {2.1.7 3.3.6}
| Onde a tabela mora | Compactar | Expirar snapshots | Remover órfãos |
| Bucket comum, por sua conta | `OPTIMIZE` agendado | `VACUUM` agendado | `VACUUM` |
| Bucket comum, com o Glue Data Catalog | Otimizador de compactação | Otimizador de retenção | Otimizador de órfãos |
| S3 Tables | Automático | Automático | Automático |
Os otimizadores do Glue são ligados por tabela, no catálogo, e usam um papel IAM com acesso ao bucket. É a resposta para “manter a tabela Iceberg rápida sem criar job”, quando ela está em bucket comum.
# Por dentro
## S3 Tables em detalhe {2.1.7 2.1.1}
A hierarquia é bucket de tabela, **namespace** e tabela. Você não vê as pastas nem apaga arquivos à mão.
| Manutenção | Padrão | O que dá para mudar |
| Compactação | Arquivos de 512 MB | Alvo entre 64 e 512 MB |
| Estratégia | Automática: ordena se a tabela tiver ordem definida, senão só junta | `binpack`, `sort` ou `z-order` |
| Snapshots | Guarda ao menos 1, até 120 horas | Quantidade mínima e idade máxima |
| Arquivos sem dono | Marca em 3 dias e apaga depois de 10 | Os dois prazos |
**Z-order** serve quando as consultas filtram ora por uma coluna, ora por outra. `sort` serve quando a primeira coluna quase sempre está no filtro.
Uma armadilha da documentação: se alguém criar uma **tag** ou uma **branch** na tabela, o S3 para de expirar snapshots dela, e o espaço volta a crescer.
## Iceberg, Delta Lake e Hudi {2.1.7}
| | Iceberg | Delta Lake | Hudi |
| Origem | Netflix | Databricks | Uber |
| Ponto forte | Aberto a muitos motores | Integração com Spark e Databricks | Upsert frequente e leitura incremental |
| No Athena | Lê e grava | Só lê | Só lê |
| Em S3 Tables | Sim | Não | Não |
O guia da prova cita o Iceberg pelo nome. Com “vários motores leem e gravam a mesma tabela”, fique com ele.
## Levar uma tabela antiga para Iceberg {2.1.7 2.4.3}
| Caminho | Regrava os dados? | Quando |
| `CREATE TABLE AS SELECT` no Athena | Sim | Tabela pequena ou média, e você quer mudar a partição |
| `add_files` ou `migrate` no Spark | Não, só cria os metadados | Tabela enorme, já em Parquet |
| `snapshot` no Spark | Não | Testar sem tocar na tabela original |
| Migração do S3 Tables, desde novembro de 2026 | Sim | Tabela Hive em Parquet, no catálogo do Glue. Sem cluster, e a original continua em uso |
## Streaming para Iceberg {1.1.1 1.1.2}
O **Firehose** grava direto em tabelas Iceberg, inclusive em S3 Tables, e pode fazer upsert se você indicar a chave. O **Flink** e o **Glue Streaming** também gravam. Cada gravação é um commit: com uma por minuto, são 1.440 snapshots por dia. Por isso, streaming e manutenção automática andam juntos.
# Na hora da prova
## Pegadinhas deste tema
- **“Apagar os dados de um cliente”** com `DELETE` não basta. Os snapshots antigos ainda têm as linhas até o `VACUUM`.
- **“ACID no data lake”** não pede banco de dados. Pede formato de tabela aberto.
- **Viagem no tempo não é backup.** Some quando o snapshot expira, e não protege se apagarem o bucket.
- **Mudar a partição no Iceberg** vale só para dados novos. Os antigos ficam como estavam, e a consulta lida com os dois.
- **“Menor esforço operacional”** com Iceberg aponta para S3 Tables ou para os otimizadores do Glue, não para um job de `OPTIMIZE`.
