# Domínio 1
@ 1.1.1 redshift-uso
A company collects clickstream data in Amazon Kinesis Data Streams. Analysts need to query the data in Amazon Redshift within seconds of arrival. The company does not want to stage the data in Amazon S3. Which solution will meet these requirements with the LEAST operational overhead?
+ Create an external schema for the stream and a materialized view with auto refresh in Amazon Redshift | É a ingestão de streaming: o dado vai do Kinesis direto para a view.
- Use Amazon Data Firehose with the stream as its source and Amazon Redshift as its destination, with a buffer interval of 0 seconds | O Firehose grava antes no S3 e roda um COPY.
- Write an AWS Lambda function that inserts each record by using the Redshift Data API | INSERT por registro é lento e exige código.
- Use an AWS Glue streaming job that writes to Amazon Redshift through JDBC | Mais um job para operar, com passagem pelo S3.

@ 1.1.2 migracao
A company must migrate 60 TB of files from an on-premises NAS to Amazon S3 over an existing AWS Direct Connect connection. Transfers must run only at night, must be encrypted in transit, and must verify data integrity. Which service should the company use?
+ AWS DataSync | Agenda, limite de banda, TLS e verificação de integridade.
- AWS Database Migration Service (AWS DMS) | É para bancos de dados.
- Amazon AppFlow | É para aplicações SaaS.
- Amazon S3 Transfer Acceleration | Acelera envio pela internet, sem agenda nem verificação do conjunto.

@ 1.1.3 migracao
A data engineer uses AWS DMS to write ongoing changes from a MySQL database to Amazon S3. Downstream queries are slow because the task creates thousands of very small files each hour. Which change will MOST directly address the problem?
+ Increase the CdcMinFileSize and CdcMaxBatchInterval settings on the S3 target endpoint | Junta mais mudanças antes de gravar cada arquivo.
- Increase the size of the DMS replication instance and enable parallel apply for the change data capture | Processa mais rápido, com os mesmos arquivos pequenos.
- Enable Multi-AZ on the replication instance | Melhora a disponibilidade.
- Switch the task to full load only | Perderia as mudanças contínuas.

@ 1.1.4 api-iac
A Lambda function calls a third-party REST API every hour. The API returns HTTP 429 during busy periods, and the function fails. Which change is the MOST appropriate?
+ Implement retries with exponential backoff and honor the Retry-After header | 429 é limite de taxa: espere o tempo indicado e tente de novo.
- Increase the function memory | Não muda o limite do parceiro.
- Invoke several copies of the function in parallel | Aumenta as chamadas e piora o bloqueio.
- Treat HTTP 429 as success and continue with the next page of results so that the run completes | Os dados daquele período se perdem.

@ 1.1.6 orquestracao
A company receives files in Amazon S3 from many partners. Each new object must start an AWS Step Functions workflow. Which solution requires the LEAST custom code?
+ Enable Amazon EventBridge notifications on the bucket and create a rule that targets the state machine | O EventBridge inicia o Step Functions direto, sem código.
- Configure an S3 event notification that targets the state machine | A notificação direta só aceita Lambda, SQS e SNS.
- Use an S3 event notification to invoke a Lambda function that starts the state machine | Funciona, mas exige uma função.
- Schedule the state machine to run every minute, list the objects in the bucket, and process those that have not been seen before | Código de listagem e execuções vazias.

@ 1.1.8 rede
A company hosts an SFTP endpoint with AWS Transfer Family. Only three partner IP addresses may connect. The endpoint must deliver files to Amazon S3. What should a data engineer do?
+ Use a VPC-hosted endpoint with Elastic IP addresses and a security group that allows only the partner addresses | O security group filtra por IP na porta 22.
- Add an aws:SourceIp condition to the S3 bucket policy | Quem grava no bucket é o Transfer Family, não o parceiro.
- Use a publicly accessible endpoint, require SSH keys instead of passwords, and log every connection to Amazon CloudWatch for review | Aceita conexão de qualquer IP.
- Place Amazon CloudFront in front of the endpoint | O CloudFront não atende SFTP.

@ 1.1.9 kinesis
A producer sends 4,000 records per second of 200 bytes each to a Kinesis data stream that has 2 shards. Partition keys are evenly distributed. The producer receives ProvisionedThroughputExceededException errors. Which actions would resolve the issue? (Choose TWO.)
+ Increase the number of shards to at least 4 | 4.000 registros por segundo pedem 4 shards, a 1.000 cada.
+ Use the Kinesis Producer Library to aggregate records | Junta vários eventos em um registro e reduz a contagem.
- Enable enhanced fan-out for every registered consumer | Melhora só a leitura.
- Increase the retention period | Não muda a vazão.
- Use a constant partition key | Mandaria tudo para um shard.

@ 1.1.11 kinesis
A company uses Amazon Data Firehose to deliver events to Amazon OpenSearch Service. Auditors want the company to be able to replay all raw events from the past year. Which change meets this requirement MOST cost-effectively?
+ Configure the Firehose stream to back up all source records to Amazon S3 | Guarda os eventos crus a baixo custo, prontos para reprocessar.
- Increase the Firehose buffer interval to the maximum | O buffer é de minutos, não de um ano.
- Keep one year of indexed data in the OpenSearch hot tier with two replicas of each index | Muito caro, e não é o dado cru.
- Create a snapshot of the OpenSearch domain every day | Guarda o índice, não os eventos originais.

@ 1.1.12 msk-flink
A streaming application must compute a running total per customer and must not lose its totals if a node fails. Which capability of Apache Flink provides this?
+ Checkpointing of application state | Grava o estado de tempos em tempos e retoma dali.
- Watermarks | Tratam eventos atrasados, não falha de nó.
- Parallelism | Divide o trabalho.
- Tumbling windows that group events by processing time | Agrupam por tempo, sem guardar contra falha.

@ 1.2.1 lambda
An Amazon ECS service on AWS Fargate reads messages from an Amazon SQS queue. During peaks, messages wait for hours, but CPU utilization stays at 15%. Which scaling approach is the MOST effective?
+ Scale on the number of queue messages per running task | Reflete o trabalho que espera, não a CPU.
- Scale on average CPU utilization with a lower target, such as 10% | A CPU fica baixa, porque as tarefas esperam rede.
- Increase the memory of each task | Não aumenta a quantidade de trabalho simultâneo.
- Add an Application Load Balancer | O serviço lê de uma fila, não recebe HTTP.

@ 1.2.3 glue
A company stores nested JSON order documents in Amazon S3. Each order contains an array of items. The data must be loaded into relational tables in Amazon Aurora. Which AWS Glue transform is designed for this task?
+ Relationalize | Achata o JSON e cria uma tabela separada para cada lista.
- ResolveChoice | Trata tipos ambíguos em uma coluna.
- DropNullFields | Remove colunas nulas.
- FindMatches | Acha registros duplicados.

@ 1.2.4 emr-spark
A company runs a nightly Spark job on Amazon EMR for 3 hours. All data is in Amazon S3. The job can tolerate interruptions of some workers. Which configuration is the MOST cost-effective?
+ A transient cluster with On-Demand primary and core nodes and Spot task nodes | Paga só 3 horas e usa Spot onde a perda não afeta dados.
- A long-running cluster with Reserved Instances | Paga 24 horas por 3 de uso.
- A transient cluster with Spot Instances for the primary, core, and task nodes across several instance types | Se o nó primário cair, o job inteiro se perde.
- A long-running cluster with managed scaling | Continua com um mínimo ligado o dia todo.

@ 1.2.5 glue
A data engineer must join two datasets of 4 TB each in Amazon S3 every night and write the result as Parquet. The team has PySpark skills and does not want to manage infrastructure. Which service should be used?
+ AWS Glue | Spark sem servidor, para grande volume.
- AWS Lambda | Memória e tempo insuficientes para 8 TB.
- Amazon Kinesis Data Streams | É transporte de eventos.
- Amazon EMR on EC2 | Funciona, com cluster para administrar.

@ 1.2.7 emr-spark
A Spark job writes daily partitions to Amazon S3 with partitionBy("dt"). The output for 30 days contains 6,000 small files. Which change reduces the number of files with the LEAST impact on the rest of the job?
+ Repartition the DataFrame by dt before writing | Cada dia fica em uma tarefa, e cada tarefa grava um arquivo.
- Increase spark.sql.shuffle.partitions from 200 to 2,000 before writing | Aumenta os arquivos.
- Call cache() before writing | Não muda quantos arquivos saem.
- Write the output in CSV format | Muda o formato, não a quantidade.

@ 1.2.8 api-iac
A company wants partners to retrieve the status of an order by order ID with single-digit millisecond database latency. Each partner must have its own request quota. Which solution meets these requirements?
+ An Amazon API Gateway REST API with usage plans, AWS Lambda, and Amazon DynamoDB | Plano de uso dá cota por parceiro, e o DynamoDB responde em milissegundos.
- An Amazon API Gateway HTTP API, AWS Lambda, and Amazon Athena with result reuse enabled for repeated queries | Athena leva segundos, e a HTTP API não tem plano de uso.
- Amazon Redshift with a database user for each partner | Expõe o warehouse e não serve para busca por chave.
- Presigned Amazon S3 URLs for each order | Não dá cota nem consulta por ID.

@ 1.2.10 vetores
A company uses a foundation model in Amazon Bedrock to extract fields from support tickets in an ETL pipeline. Tickets may contain credit card numbers, which must not reach the model. Which action should the company take?
+ Detect and mask sensitive data before the model is invoked | O dado precisa ser tratado antes da chamada.
- Encrypt the prompts and the model output with an AWS KMS customer managed key | O número já teria chegado ao modelo.
- Lower the model temperature | Muda a variação da resposta.
- Store the prompts in Amazon S3 Glacier | Guardaria o dado sensível.

@ 1.3.1 orquestracao
A team has an ETL process that consists only of two AWS Glue crawlers and four AWS Glue jobs with dependencies. The team wants the simplest way to run them in order. What should the team use?
+ AWS Glue workflows | Encadeia crawlers e jobs do Glue, sem outro serviço.
- Amazon Managed Workflows for Apache Airflow (Amazon MWAA) | Um ambiente inteiro para seis passos.
- Amazon EventBridge schedules with estimated start times | Horário estimado quebra quando um job atrasa.
- AWS Batch job queues | Para jobs em container.

@ 1.3.2 orquestracao
A Step Functions workflow starts an AWS Glue job. The workflow finishes in a few seconds and reports success, but the job fails 20 minutes later. What is the cause?
+ The task does not use the .sync integration pattern | Sem ele, o fluxo só inicia o job e segue.
- The workflow is of type Standard | É o tipo certo para esperar.
- The Glue job has too few workers and exceeds its timeout value | Não explica o sucesso imediato.
- The state machine lacks a Parallel state | Não tem relação com esperar.

@ 1.3.3 orquestracao
A serverless workflow must pause until a manager approves a data release, which can take up to three days. Which Step Functions design should be used?
+ A Standard workflow with the .waitForTaskToken pattern | Pausa até alguém devolver o token, por até um ano.
- An Express workflow with a Wait state | Express vai até 5 minutos.
- A Standard workflow that polls a DynamoDB table every second for the approval | Cobra por transição em cada laço.
- A Lambda function that sleeps until approval | O tempo máximo da função é de minutos.

@ 1.4.2 lambda
A Lambda function processes CSV files and is CPU-bound. At 512 MB of memory, it runs for 60 seconds. Which change could reduce duration without necessarily increasing cost?
+ Increase the memory allocation | A CPU cresce junto, e a execução mais curta compensa o preço.
- Increase the timeout | Permite rodar mais tempo, sem acelerar.
- Increase reserved concurrency | Muda quantas rodam juntas.
- Increase ephemeral storage | Dá mais disco, e o limite é CPU.

@ 1.4.6 api-iac
A data engineer needs to package and deploy a pipeline that includes Lambda functions, a Step Functions state machine, and a DynamoDB table as a single repeatable unit. Which option is BEST suited?
+ AWS Serverless Application Model (AWS SAM) | Feito para empacotar e implantar soluções serverless.
- AWS CloudShell scripts stored in a shared bucket | Passos manuais, difíceis de repetir.
- AWS CodeCommit | Guarda código, não implanta.
- AWS Config | Audita configuração.

@ 1.4.10 emr-spark
Which statement BEST describes why adding executors might not reduce the runtime of a Spark stage?
+ One partition holds most of the data, and a partition is processed by a single task | A etapa espera a tarefa mais lenta.
- Executors cannot read objects from Amazon S3 in parallel, so every read goes through the driver first | Podem.
- The driver processes all of the data | O driver coordena, e os executores processam.
- Spark limits each job to 200 executors | 200 é o padrão de partições de shuffle, não de executores.

# Domínio 2
@ 2.1.1 s3
A company stores sensor data that is written once and read by many analytics engines. The data volume grows by 10 TB per month. Which storage choice is the MOST cost-effective and flexible?
+ Amazon S3 with Apache Parquet files | Barato, cresce sozinho, e todos os motores leem.
- Amazon EBS volumes attached to an EC2 instance | Preso a uma instância, e mais caro.
- Amazon RDS for PostgreSQL | Não escala bem nesse ritmo para análise.
- HDFS on a permanent Amazon EMR cluster | Obriga a manter o cluster ligado.

@ 2.1.2 dynamodb
An application must query orders by customer ID and date range with strongly consistent reads. It must also query orders by product ID, where eventual consistency is acceptable. Which DynamoDB design should be used?
+ Customer ID as the partition key, an ISO timestamp followed by a unique order ID as the sort key, and a global secondary index on product ID | O sufixo impede colisões. A tabela permite leitura forte por cliente e intervalo. O GSI permite leitura eventual por produto.
- Order ID as the partition key and a Scan for both queries | Lê a tabela inteira.
- Product ID as the partition key, order date as the sort key, and a global secondary index on customer ID with strongly consistent reads | O GSI não aceita leitura forte.
- Two separate tables that the application keeps in sync | Código extra e risco de divergência.

@ 2.1.5 redshift-uso
Analysts query recent data in Amazon Redshift and 5 years of history in Amazon S3 in the same SQL statement. The history must not be loaded into Redshift managed storage. Which feature should be used?
+ Amazon Redshift Spectrum with an external schema | Lê o S3 e junta com as tabelas locais.
- Federated queries through an external schema for Amazon S3 | Para RDS e Aurora.
- The COPY command | Carregaria o histórico.
- Amazon Redshift data sharing | Compartilha entre warehouses.

@ 2.1.6 rds
An ETL job updates 30 million rows in a single transaction on an Aurora PostgreSQL table. Other sessions are blocked for minutes. Which change reduces blocking?
+ Update the rows in small batches, with a commit after each batch | Cada bloqueio dura pouco e alcança poucas linhas.
- Run the same transaction with the serializable isolation level | Aumenta os conflitos.
- Add a read replica | As gravações continuam no mesmo lugar.
- Increase the number of connections | Mais sessões para bloquear.

@ 2.1.7 iceberg
A data engineer accidentally overwrote part of an Apache Iceberg table an hour ago. The engineer needs to see the data as it was before the change by using Amazon Athena. What should the engineer do?
+ Query the table with FOR TIMESTAMP AS OF and a time before the change | O snapshot anterior ainda existe.
- Restore the S3 bucket from AWS Backup to a new location and point the table at it | Demorado e desnecessário.
- Run MSCK REPAIR TABLE | Registra partições no estilo Hive.
- Run VACUUM on the table | Apagaria justamente os snapshots antigos.

@ 2.1.8 vetores
Which statement correctly compares vector index types?
+ HNSW usually provides better query performance and recall than IVF, but uses more memory and takes longer to build | É o equilíbrio entre os dois índices.
- IVF does not require any existing data, but HNSW must be trained first | É o contrário.
- HNSW always returns exact results because it compares the query with every vector, while IVF returns only approximate results from a sample | Os dois são aproximados.
- IVF organizes vectors in a multilayer graph | Essa é a estrutura do HNSW.

@ 2.2.1 2.2.2 glue
A company wants Amazon Athena, Amazon EMR, and Amazon Redshift Spectrum to use the same table definitions for data in Amazon S3. Which solution has the LEAST operational overhead?
+ Use the AWS Glue Data Catalog as the shared metastore | É sem servidor, e os três já se integram.
- Run an Apache Hive metastore on an Amazon RDS database | Mais um banco para manter.
- Define the tables separately in each service | Três definições que divergem.
- Store the schema in a file in Amazon S3 | Os motores não usam isso como catálogo.

@ 2.2.3 glue
A crawler reads a bucket with 2 million objects every day and takes 4 hours. Only a few hundred objects are new each day. How can the data engineer reduce the crawler runtime?
+ Configure the crawler to use Amazon S3 event notifications to crawl only changed folders | Lê só o que mudou, a partir dos eventos.
- Run two crawlers on the same path at different times and merge the resulting tables in the Data Catalog | Duplica o trabalho.
- Convert the crawler to a Glue job | Reescreve o que a opção pronta resolve.
- Enable job bookmarks on the crawler | O bookmark é de jobs.

@ 2.2.5 glue
An AWS Glue job must read from an Amazon RDS database in a private subnet. Which resource stores the JDBC URL, the subnet, the security group, and the reference to the secret?
+ An AWS Glue connection | Reúne endereço, rede e credencial.
- A Glue crawler classifier | Reconhece formatos de arquivo.
- A Glue trigger | Inicia jobs.
- A Glue development endpoint | Ambiente antigo para testar scripts.

@ 2.3.1 redshift-uso
A COPY command loads a single 200 GB gzip-compressed CSV file into an Amazon Redshift cluster with 16 slices. The load is slow. Which change will improve performance the MOST?
+ Split the file into multiple compressed files of similar size, in a multiple of the number of slices | Cada slice carrega a sua parte.
- Run the COPY command on a larger leader node | Quem carrega são os nós de computação.
- Use INSERT INTO ... SELECT from an external table after loading the file into Amazon RDS | Um caminho mais longo e mais lento.
- Add the MAXERROR option | Tolera erros, sem acelerar.

@ 2.3.3 s3
Log files must be deleted 90 days after creation. Incomplete multipart uploads must also be removed. Which solution requires the LEAST effort?
+ An S3 Lifecycle configuration with an expiration action and an action to abort incomplete multipart uploads | As duas ações são nativas do lifecycle.
- A scheduled Lambda function that lists and deletes objects | Código e custo de listagem.
- An S3 bucket policy that denies reads after 90 days | Nega a leitura, sem apagar.
- S3 Object Lock with a retention period of 90 days | Impede apagar antes, e não apaga depois.

@ 2.3.4 dynamodb
A DynamoDB table uses TTL. A report still shows items whose expiration time passed several hours ago. What is the BEST way to fix the report?
+ Add a filter that excludes items whose TTL attribute is in the past | A exclusão pode levar dias, e o item aparece até lá.
- Disable and enable TTL again | Não acelera a exclusão.
- Increase the table's write capacity | O TTL não usa a sua capacidade.
- Use strongly consistent reads | O item ainda existe de fato.

@ 2.3.5 2.1.7 governanca
A company uses Athena to delete a customer’s rows from an Apache Iceberg table in a versioned S3 bucket. The current snapshot still uses position delete files. No retention requirement prevents removal. Which steps physically remove the affected data from this table and its object versions? (Choose TWO.)
- Move the bucket to S3 Glacier Deep Archive | Os dados continuariam lá.
+ Remove the noncurrent S3 versions that contain the deleted data once they are no longer referenced | Mesmo após remover os arquivos da tabela, versões anteriores podem continuar no S3. Preserve as demais versões.
+ Rewrite affected data files to apply the deletes, expire eligible old snapshots, and remove unreferenced files | A exclusão do Athena pode preservar os bytes no arquivo original. Confirme que os arquivos afetados foram reescritos antes da limpeza.
- Change the default bucket encryption to SSE-KMS with a customer managed key | Vale para objetos novos, e não apaga nada.
- Rebuild the Glue Data Catalog | O catálogo não guarda os dados.

@ 2.3.6 rds
A production Aurora database must survive the loss of an entire AWS Region with minimal data loss and provide low-latency reads in the second Region. Which feature should be used?
+ Amazon Aurora Global Database | Replica para outra região, em geral com menos de 1 segundo de atraso.
- Multi-AZ deployment | Protege contra a queda de uma zona, na mesma região.
- Daily snapshots copied to another Region | Perda de até um dia, sem leitura local.
- Amazon RDS Proxy | Gerencia conexões.

@ 2.4.1 redshift-arquitetura
A fact table in Amazon Redshift uses a distribution key on order_date. Queries for the current day are slow, and one slice is much busier than the others. What should the data engineer change?
+ Use a high-cardinality column that is frequently joined, such as customer_id, as the distribution key | Espalha as linhas e favorece o JOIN.
- Change the sort key to customer_id and keep the distribution key | O dia atual continuaria em um slice.
- Set the distribution style to ALL | Copia a fato em todos os nós.
- Add more nodes to the cluster | O dia de hoje ainda cairia em um slice só.

@ 2.4.4 governanca
A machine learning team must show auditors which dataset and training job produced a deployed model. Which AWS capability is designed for this?
+ Amazon SageMaker ML Lineage Tracking | Liga dados, job de treino, modelo e endpoint.
- AWS Glue job bookmarks | Guardam a posição de leitura.
- Amazon S3 server access logs for the training bucket | Mostram acessos a objetos.
- AWS Cost Explorer | Mostra custos.

@ 2.4.6 vetores
A company is building a question-answering application over internal documents with Amazon Bedrock Knowledge Bases. What happens during data ingestion?
+ Documents are split into chunks, converted into embeddings, and stored in a vector index | São as etapas da vetorização.
- The foundation model is fine-tuned with the documents, and a new private version of the model is deployed | Nada é treinado.
- Documents are converted to Parquet and partitioned | Isso é preparo de data lake.
- Documents are translated into SQL tables | Não é esse o processo.

# Domínio 3
@ 3.1.2 orquestracao
In an Amazon MWAA environment, tasks remain queued during the morning peak. The environment has reached its configured worker limit, all workers are at 100% CPU, and the DAG allows more parallel tasks. Which change should be made?
- Disable remote logging for the workers and the scheduler | Não libera capacidade de execução.
+ Increase the maximum number of workers | Mais workers para executar as tarefas enfileiradas.
- Increase the number of DAG files | Aumenta a carga.
- Set catchup to True | Criaria mais execuções.

@ 3.1.4 emr-spark
A library must be installed on every node of an Amazon EMR cluster before any application starts. What should the data engineer use?
+ A bootstrap action | Roda em cada nó, antes das aplicações.
- An EMR step | Roda depois que o cluster está pronto.
- A security configuration | Define criptografia e autenticação.
- A managed scaling policy | Ajusta a quantidade de nós.

@ 3.1.5 redshift-uso
A Lambda function must start a stored procedure in Amazon Redshift that runs for 45 minutes. The function must not keep a connection open. Which approach should be used?
+ Call the Amazon Redshift Data API and react to the completion event in Amazon EventBridge | A chamada volta na hora, e o evento avisa o fim.
- Open a JDBC connection and wait for the result | A função ficaria presa além do tempo máximo.
- Use UNLOAD to run the procedure | O UNLOAD exporta dados.
- Store the procedure in Amazon S3 and invoke it with an event | O S3 não executa procedimentos.

@ 3.1.7 athena
A query in Amazon Athena fails with the message "Query exhausted resources at this scale factor". The query joins a small table on the left side with a very large table on the right side. What should be tried FIRST?
+ Place the larger table on the left side of the join and the smaller on the right | O Athena monta em memória a tabela da direita.
- Add an ORDER BY clause on the join column so that the rows of both tables arrive already sorted | Consome mais memória.
- Convert the Parquet tables to CSV | Aumenta o dado lido.
- Create a view for the join | A view roda a mesma consulta.

@ 3.1.8 lambda
Every file uploaded to a bucket must have its header validated within seconds. Invalid files must be moved to a quarantine prefix. Files are smaller than 5 MB. Which solution is the MOST cost-effective?
+ An AWS Lambda function invoked by S3 event notifications for the input prefix | Paga por execução curta, só quando chega arquivo.
- An AWS Glue streaming job that reads the bucket continuously and writes invalid files to the prefix | Ligado o tempo todo.
- An Amazon EMR cluster that polls the bucket | Cluster para uma tarefa pequena.
- An Amazon Athena query scheduled every hour | Atrasa e não move arquivos.

@ 3.2.3 athena
A team wants to store the result of a complex Athena query as a partitioned Parquet table, so that later queries scan less data. Which statement should be used?
+ CREATE TABLE AS SELECT (CTAS) | Grava o resultado no formato e nas partições pedidas.
- CREATE VIEW | Não guarda dados.
- EXPLAIN ANALYZE | Mostra o plano e o custo.
- ALTER TABLE ADD PARTITION with a Parquet SerDe | Só registra partições.

@ 3.2.6 sql
A report needs one row per store and one column per quarter with the total sales. Which SQL technique produces this layout in any engine?
+ SUM with a CASE expression for each quarter, grouped by store | É o pivot com agregação condicional.
- A window function partitioned by store and ordered by the sale date | Mantém uma linha por venda.
- UNION ALL of four queries | Empilha linhas, não colunas.
- A recursive common table expression | Serve para hierarquias.

@ 3.3.1 logs
A company must keep AWS CloudTrail logs for 7 years and must prove that the files were not modified. Which combination of actions meets these requirements? (Choose TWO.)
+ Deliver the trail to Amazon S3, enable log file integrity validation, and validate the files for the audit period | O CloudTrail gera resumos assinados. Verifique os arquivos contra esses resumos.
+ Configure a seven-year default retention period in S3 Object Lock compliance mode on the destination bucket | As novas versões ficam protegidas durante o período de retenção.
- Use the CloudTrail event history in the console and download it as a CSV file at the end of every quarter | Guarda só 90 dias.
- Send the logs to Amazon SQS | A fila guarda no máximo 14 dias.
- Enable Amazon S3 Transfer Acceleration | Acelera envio.

@ 3.3.3 orquestracao
A data team must receive an email when an AWS Glue job fails. Which solution requires the LEAST development effort?
+ An Amazon EventBridge rule for Glue job state changes that publishes to an Amazon SNS topic | O Glue já publica o evento de falha.
- A Lambda function that polls the job status every minute | Código e chamadas desnecessárias.
- A custom function inside every Glue script that catches exceptions and sends an email through an SMTP server | Repete código, e não roda se o job cair antes.
- An Amazon Athena query over the job logs | Não envia aviso sozinha.

@ 3.3.4 kinesis
The IteratorAge metric in the AWS/Lambda namespace increases steadily for a function consuming a Kinesis stream. The function has no errors and takes 2 seconds per batch of 100 records. What does this indicate, and what should be tried?
- The producer is being throttled on a hot shard; change the partition key to a column with more distinct values | Isso apareceria na gravação.
- The records are corrupt; enable a dead-letter queue | Não há erros.
- The stream is empty; reduce the number of shards | Um stream vazio não faz a idade subir assim.
+ The consumer is falling behind. Test a larger batch size or a higher parallelization factor | A idade crescente sinaliza atraso. Meça a duração, a concorrência disponível e a distribuição das chaves ao ajustar o consumo.

@ 3.3.6 glue
After a schema change in the source, an AWS Glue job fails because a column contains both integers and strings. Which approach handles the problem inside the job?
+ Use the ResolveChoice transform to cast the column to one type | Foi feito para colunas com tipos misturados.
- Increase the number of DPUs and enable auto scaling so that the conversion has more memory | Não é falta de capacidade.
- Delete the job bookmark | Faz reprocessar, com o mesmo erro.
- Convert the output to CSV | O problema está na entrada.

@ 3.3.7 logs
A Lambda function writes structured JSON logs. The team wants a custom metric for the number of rejected records, without extra API calls from the code. What should be used?
+ CloudWatch embedded metric format in the log output | O CloudWatch cria a métrica a partir do próprio log.
- The PutMetricData API, called once for each rejected record | Uma chamada por registro.
- AWS CloudTrail data events | Registram chamadas da AWS.
- An S3 Inventory report | Lista objetos.

@ 3.4.2 glue
An AWS Glue data quality rule must allow up to 5% null values in the email column and fail above that threshold. Which Data Quality Definition Language (DQDL) rule should be used?
- Completeness "email" > 0.95 | Reprova também o caso permitido de exatamente 95% de preenchimento.
+ Completeness "email" >= 0.95 | Com 95 preenchidos em 100, exatamente 5% são nulos e a regra deve passar.
- IsComplete "email" | Falha com qualquer nulo.
- ColumnLength "email" > 5 | Verifica tamanho do texto.

@ 3.4.5 diagnostico
In a Spark join, 45% of the rows have a null join key, and one task runs for an hour. Rows with a null key are not needed in the result. What is the SIMPLEST fix?
+ Filter out the rows with null keys before the join | Elimina a causa do desequilíbrio.
- Add a random salt to the join key and replicate the other table | Mais complexo, para linhas que serão descartadas.
- Increase the executor memory | A tarefa única continua enorme.
- Use a cross join | Combina tudo com tudo.

# Domínio 4
@ 4.1.2 4.1.4 seguranca
A data engineer can create AWS Glue jobs but receives an access denied error when assigning an IAM role to a job. Which permission is missing from the engineer's policy?
+ iam:PassRole for the role | É o que permite entregar um papel a um serviço.
- iam:CreateUser | Cria usuários.
- sts:AssumeRole for the Glue service | Quem assume é o Glue, pela política de confiança.
- glue:GetJob | Lê a definição do job.

@ 4.1.3 seguranca
After automatic rotation was enabled in AWS Secrets Manager for a database in a private subnet, the rotation function times out. What is the MOST likely cause?
+ The function's subnet has no network path to the Secrets Manager endpoint or to the database | A função precisa alcançar os dois.
- The secret is larger than 1 KB | O limite é bem maior.
- The database storage is encrypted with an AWS KMS key that the rotation function is not allowed to use | Não interfere na conexão.
- Rotation works only once per year | O prazo é configurável.

@ 4.1.5 rede
Objects in an S3 bucket must be accessible only from a specific VPC endpoint. Which configuration enforces this?
+ A bucket policy that denies requests when aws:SourceVpce does not match the endpoint ID | Nega tudo o que não vier daquele endpoint.
- A security group attached to the bucket | Buckets não têm security group.
- A network ACL that references the bucket | NACL trabalha com IPs.
- A bucket policy with an aws:SourceIp condition that allows only the private IP address range of the VPC | Por endpoint, essa condição não vale para IP privado.

@ 4.1.6 rds
Which task remains the customer's responsibility when a company moves a self-managed PostgreSQL database on Amazon EC2 to Amazon Aurora?
+ Designing indexes and tuning queries | O modelo e as consultas são sempre seus.
- Patching the operating system | Passa a ser da AWS.
- Replicating storage across Availability Zones | O Aurora faz.
- Replacing failed disks | A AWS faz.

@ 4.2.2 seguranca
An application stores 200 non-secret configuration values and a few encrypted strings that never need rotation. Which service is the MOST cost-effective?
+ AWS Systems Manager Parameter Store | O nível padrão não tem custo, e aceita texto cifrado.
- AWS Secrets Manager with rotation turned off | Cobra por segredo e vale pela rotação.
- AWS CloudHSM | Hardware dedicado, muito caro para isso.
- Amazon RDS | Um banco para guardar configuração.

@ 4.2.4 lake-formation
Users query a data lake with Amazon Athena. A security review finds that some users can download the raw Parquet files directly from Amazon S3, which bypasses column-level permissions in AWS Lake Formation. What should be done?
+ Remove direct S3 read permissions from the users' IAM roles | Com o local registrado, o Lake Formation entrega o acesso.
- Enable S3 Versioning | Guarda versões, sem limitar leitura.
- Encrypt the files with SSE-S3 and enable S3 Versioning on the registered location | Quem tem permissão de ler continua lendo.
- Move the files to another prefix | A permissão direta continuaria.

@ 4.2.6 seguranca
An IAM role was created with broad permissions for a pipeline that has been running for 90 days. The company wants a least-privilege policy based on actual usage. Which approach requires the LEAST effort?
+ Use IAM Access Analyzer to generate a policy from AWS CloudTrail activity | Gera a política a partir do que foi usado de verdade.
- Remove permissions one at a time until the pipeline fails | Quebra a produção.
- Attach the AdministratorAccess policy and monitor the role | O contrário do objetivo.
- Ask each developer to list the required actions | Demorado e incompleto.

@ 4.3.2 s3
A company must control who can decrypt the objects in an S3 bucket, rotate the key every year, and log each use of the key. Which encryption option meets these requirements?
+ SSE-KMS with a customer managed key | Política própria, rotação e registro no CloudTrail.
- SSE-S3 | Sem política de chave nem registro de uso.
- SSE-KMS with the AWS managed key aws/s3 | A política dessa chave não pode ser mudada.
- TLS for all requests | Protege o trânsito, não o armazenamento.

@ 4.3.4 redshift-uso
All client connections to an Amazon Redshift cluster must be encrypted. What should the data engineer do?
+ Set the require_ssl parameter to true in the cluster's parameter group | O cluster passa a recusar conexão sem TLS.
- Enable encryption at rest with an AWS KMS customer managed key on the cluster | Protege os dados gravados.
- Enable enhanced VPC routing | Controla o caminho do COPY e do UNLOAD.
- Turn on audit logging | Registra conexões, sem exigir criptografia.

@ 4.4.4 logs
Security analysts need to run free-text searches over application logs with results in near real time and to build live dashboards. Which service is BEST suited?
+ Amazon OpenSearch Service | Busca textual e painéis ao vivo.
- Amazon Athena with partition projection | SQL sobre o S3, sem índice de texto.
- AWS Config | Histórico de configuração.
- Amazon S3 Glacier | Arquivamento.

@ 4.5.1 redshift-uso
A company wants to give another AWS account live, read-only access to a schema in Amazon Redshift without copying the data. Both clusters are encrypted. After the datashare is created, what is required before the consumer can query it?
+ The producer authorizes the datashare, and the consumer associates it and creates a database from it | Entre contas, há autorização de um lado e associação do outro.
- The producer unloads the schema to a shared S3 bucket | Cria cópia.
- The consumer creates a federated query to the producer | Só para RDS e Aurora.
- The producer shares an encrypted snapshot, and the consumer restores it as a new cluster and refreshes it every night | Também é cópia.

@ 4.5.5 4.5.3 governanca
An organization must prevent IAM users and roles in member accounts from copying regulated backups to other Regions. Which control is preventive?
+ Apply service control policies that deny applicable cross-Region copy operations and restrict permitted backup destinations | Restrinja ações e destinos por serviço. Revise também planos existentes, papéis vinculados a serviços e a conta de gerenciamento, que exigem controles próprios.
- An AWS Config rule, deployed with an aggregator, that detects backup copies and replicas in other Regions and sends an alert | Detecta depois.
- Amazon Macie with a scheduled job | Procura dado sensível.
- AWS KMS encryption with automatic key rotation | Não controla a região.
