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
  --default-arguments "{\"--BUCKET\":\"$BUCKET\",\"--TempDir\":\"s3://$BUCKET/tmp/\",\"--job-bookmark-option\":\"job-bookmark-enable\",\"--enable-metrics\":\"true\"}"
aws glue start-job-run --job-name vendas-prata
aws glue get-job-runs --job-name vendas-prata --query 'JobRuns[0].[JobRunState,ExecutionTime,ErrorMessage]'
```
O limite de **15 minutos** é a sua proteção: o padrão é de 48 horas.
## 3. Provar o bookmark {1.1.3 1.2.4}
Rode o job **outra vez**. Ele termina bem mais rápido, e o log de saída diz “Nada novo para processar”. Suba um arquivo novo em `bronze/vendas/dt=2026-12-31/` e rode de novo: só ele é processado. Para reler tudo, use `aws glue reset-job-bookmark --job-name vendas-prata`.
## 4. Comparar no Athena {1.2.4 3.1.7 2.4.5}
Crie o workgroup `lab`, com resultado em `s3://…/athena/` e limite de **100 MB** por consulta. Depois, rode e anote os dados lidos:
```sql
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
Duas falham, e você sabe por quê: foram plantadas no Lab 2. Rode as mesmas regras em `vendas`, na prata. Agora passam.
## 6. Transformar em Iceberg {2.1.7 2.4.2}
```sql
CREATE TABLE loja.vendas_ice WITH (table_type = 'ICEBERG', is_external = false, format = 'PARQUET',
  location = 's3://loja-lake-SUA_CONTA/ouro/vendas_ice/', partitioning = ARRAY['day(ts)'])
AS SELECT * FROM loja.vendas;
UPDATE loja.vendas_ice SET situacao = 'PAGO' WHERE venda_id = 10;
SELECT snapshot_id, operation, committed_at FROM "loja"."vendas_ice$snapshots";
SELECT situacao FROM loja.vendas_ice FOR VERSION AS OF ID_DO_PRIMEIRO_SNAPSHOT WHERE venda_id = 10;
```
## Quebre de propósito
Tire `transformation_ctx` do script e rode duas vezes. O bookmark para de funcionar, e tudo é lido de novo. É uma das perguntas mais comuns sobre Glue.
## Você terminou quando
- Tem anotado quantas vezes o Parquet leu menos que o CSV.
- Sabe três formas de registrar uma partição, e qual usou aqui.
- Leu a Spark UI de uma execução e achou a etapa mais longa.
