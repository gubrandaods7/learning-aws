# Glue com PySpark e Athena
## O que você monta
O coração do projeto: crawler, job PySpark com bookmark, regras de qualidade e a comparação de custo entre CSV e Parquet. É o lab mais importante.
| Item | Valor |
| Tempo | 3 horas, e vale voltar outro dia |
| Custo | Cada execução com 2 workers por 3 minutos custa cerca de US$ 0,05. O Athena cobra no mínimo 10 MB por consulta |
| Temas | 1, 11, 12, 24 |
## 1. Catálogo e crawler {2.2.3 2.2.2}
Crie um papel para o Glue no console, com a política `AWSGlueServiceRole`, leitura e gravação no seu bucket e uso da chave `alias/loja-lake`. Chame de `glue-lab`.
```bash
aws glue create-database --database-input Name=loja      # se o Lab 2 já criou, responde AlreadyExists: siga
aws glue create-crawler --name bronze --role glue-lab --database-name loja --table-prefix bronze_ \
  --targets "{\"S3Targets\":[{\"Path\":\"s3://$BUCKET/bronze/vendas/\"},{\"Path\":\"s3://$BUCKET/bronze/clientes/\"}]}"
aws glue start-crawler --name bronze
aws glue get-crawler --name bronze --query Crawler.State        # repita até voltar a READY
aws glue get-partitions --database-name loja --table-name bronze_vendas --query 'length(Partitions)'    # 60
```
## 2. O job {1.2.6 1.2.3 1.4.1 2.2.4}
```arquivo
laboratorio/aws/vendas_prata.py
```
```bash
aws s3 cp vendas_prata.py s3://$BUCKET/scripts/
aws glue create-job --name vendas-prata --role glue-lab --glue-version 5.1 \
  --number-of-workers 2 --worker-type G.1X --timeout 15 \
  --command "Name=glueetl,PythonVersion=3,ScriptLocation=s3://$BUCKET/scripts/vendas_prata.py" \
  --default-arguments "{\"--BUCKET\":\"$BUCKET\",\"--TempDir\":\"s3://$BUCKET/tmp/\",\"--job-bookmark-option\":\"job-bookmark-enable\",\"--enable-metrics\":\"true\",\"--enable-spark-ui\":\"true\",\"--spark-event-logs-path\":\"s3://$BUCKET/spark-ui/\"}"
aws glue start-job-run --job-name vendas-prata
aws glue get-job-runs --job-name vendas-prata --query 'JobRuns[0].[JobRunState,ExecutionTime,ErrorMessage]'
```
O limite de **15 minutos** é a sua proteção: o padrão é de 8 horas (48 até o Glue 4.0).
## 3. Provar o bookmark {1.1.3 1.2.4}
Espere o primeiro `SUCCEEDED`. Com os 60 arquivos do Lab 2, o job lê 300.003 linhas, descarta uma sem valor e remove três repetições. Rode **outra vez**, sem alterar os arquivos. Procure “Nada novo para processar” no log.
O **bookmark** guarda o progresso da leitura. No S3, o Glue usa a última modificação do objeto. O `transformation_ctx` identifica a origem e `job.commit()` salva o progresso. Zerar o bookmark mantém os arquivos da prata. Como o `ROW_NUMBER` só compara linhas do lote atual, regravar tudo duplicaria vendas.
## 4. Comparar no Athena {1.2.4 3.1.7 2.4.5}
Crie o workgroup `lab`, com o motor **Athena engine version 3** (não o DuckDB, em preview, que cobra de outro jeito), resultado em `s3://…/athena/` e limite de **100 MB** por consulta. Depois, rode e anote os dados lidos:
```sql
SELECT count(*), count(DISTINCT venda_id) FROM loja.vendas;           -- 299999 nos dois
SELECT sum(valor) FROM loja.bronze_vendas;                             -- CSV inteiro
SELECT sum(valor) FROM loja.vendas;                                    -- Parquet, uma coluna
SELECT sum(valor) FROM loja.vendas WHERE dt = '2026-12-25';            -- Parquet, uma coluna, um dia
SELECT * FROM loja.vendas WHERE dt = '2026-12-25' LIMIT 10;            -- o LIMIT ajudou?
```
## 5. Qualidade {3.4.1 3.4.2}
Na tabela `bronze_vendas`, aba **Data quality**, crie as regras e rode:
```text
Rules = [
  IsComplete "valor",
  IsUnique "venda_id",
  ColumnValues "situacao" in ["PAGO", "ABERTO", "CANCELADO"],
  RowCount > 100000
]
```
Na bronze, `IsUnique` encontra as repetições. `IsComplete` falha se o campo vazio de `valor` foi lido como nulo. Se o crawler inferiu texto, uma string vazia conta como preenchida. Nesse caso, teste também `ColumnValues "valor" != EMPTY`. Na prata, confira se `valor` é decimal e repita as quatro regras.
## 6. Transformar em Iceberg {2.1.7 2.4.2}
```sql
CREATE TABLE loja.vendas_ice WITH (table_type = 'ICEBERG', is_external = false, format = 'PARQUET',
  location = 's3://loja-lake-SUA_CONTA/ouro/vendas_ice/', partitioning = ARRAY['day(ts)'])
AS SELECT * FROM loja.vendas;
SELECT situacao FROM loja.vendas_ice WHERE venda_id = 10;
UPDATE loja.vendas_ice SET situacao = 'CANCELADO' WHERE venda_id = 10;
SELECT situacao FROM loja.vendas_ice WHERE venda_id = 10;
SELECT snapshot_id, operation, committed_at FROM "loja"."vendas_ice$snapshots" ORDER BY committed_at;
SELECT situacao FROM loja.vendas_ice FOR VERSION AS OF ID_DO_PRIMEIRO_SNAPSHOT WHERE venda_id = 10;
```
## Quebre de propósito
Desative o bookmark por **uma execução**, em modo de leitura. `--SOMENTE_LEITURA` é um argumento do nosso script. Ele pula a gravação.
```bash
aws glue start-job-run --job-name vendas-prata --arguments '{"--job-bookmark-option":"job-bookmark-disable","--SOMENTE_LEITURA":"true"}'
```
Confira as 300.003 linhas no log. Repita a contagem na prata. Devem continuar as mesmas 299.999 vendas.
## Você terminou quando
- Tem anotado quantas vezes o Parquet leu menos que o CSV.
- Sabe três formas de registrar uma partição, e qual usou aqui.
- Leu a Spark UI de uma execução e achou a etapa mais longa.
