# Domínio 1
@ 1.1.1 dynamodb
An online store keeps orders in Amazon DynamoDB. A fraud system must receive each change within seconds, including the values of the item before and after the change. Which solution requires the LEAST operational effort?
+ Enable DynamoDB Streams with new and old images, and process the stream with AWS Lambda | O stream traz a mudança em segundos, com o antes e o depois.
- Export the table to Amazon S3 every hour with incremental exports, and compare the files | Demora demais e ainda exige comparar arquivos.
- Enable AWS CloudTrail data events for the table | Registra quem chamou a API, não os valores do item.
- Schedule a Lambda function that scans the table every minute | Lê a tabela inteira a cada vez e não mostra o valor anterior.

@ 1.1.3 redshift-uso
A COPY command loads 40 million rows into Amazon Redshift each night. It fails when a few rows are malformed. The company wants the valid rows to load and wants to review the rejected rows later. What should the data engineer do?
+ Set the MAXERROR option and review the rejected rows in SYS_LOAD_ERROR_DETAIL | Tolera até o número de erros definido e registra cada linha recusada.
- Run the COPY command with the NOLOAD option | Só valida o arquivo, sem carregar nada.
- Set COMPUPDATE OFF and STATUPDATE OFF in the COPY command to skip the row analysis | Desliga a análise de compressão e as estatísticas, não a checagem das linhas.
- Load the file with single-row INSERT statements inside a transaction | É lento, e um erro desfaz a transação.

@ 1.1.7 1.1.10 kinesis
An AWS Lambda function reads a Kinesis data stream with evenly distributed records. Each batch waits on an external service, and the function falls behind. Records with the same partition key must stay in order. The company does not want to change the number of shards. What should a data engineer do?
+ Increase the parallelization factor of the event source mapping | Processa até 10 lotes por shard ao mesmo tempo e mantém a ordem por chave de partição.
- Register the function as an enhanced fan-out consumer | Dá mais vazão de leitura, mas o gargalo está no processamento.
- Increase the retention period of the stream to 365 days, so that no record is lost | Evita perder dados, mas a função continua atrasada.
- Set the reserved concurrency of the function to 1 | Reduz o paralelismo e aumenta o atraso.

@ 1.1.10 kinesis
Thousands of devices send 100-byte records through a fleet of producer servers to Amazon Kinesis Data Streams in provisioned mode. The stream reaches the limit of records per second while using little of its bandwidth. Which change makes the BEST use of the existing shards?
+ Use the Kinesis Producer Library with record aggregation | Junta muitos registros pequenos em um só e aproveita o 1 MB/s do shard.
- Send each record with its own PutRecord call from more producer threads | Continua sendo um registro por evento, com o mesmo limite.
- Add enhanced fan-out consumers to the stream | Melhora a leitura, e o limite atingido é o de escrita.
- Compress each 100-byte record with GZIP before sending it | Economiza bytes, que não são o gargalo.

@ 1.1.5 1.3.1 glue
Two AWS Glue jobs run in parallel every night. A third job must start only after both succeed. The team uses only AWS Glue and does not want to add another service. What should the team configure?
+ A conditional trigger that starts the third job when ALL watched jobs succeed | O gatilho condicional do Glue espera os dois resultados.
- A scheduled trigger that starts the third job one hour after the usual end of the other two | O horário não garante que os dois terminaram bem.
- An on-demand trigger for the third job | Alguém teria de iniciar à mão.
- A job bookmark that is shared by the three jobs | O bookmark controla os dados já lidos, não a ordem dos jobs.

@ 1.1.9 dynamodb
A nightly AWS Glue job writes to an Amazon DynamoDB table in provisioned mode. While the job runs, the application that uses the same table is throttled. The job can take longer to finish. Which change is the SIMPLEST?
+ Lower the dynamodb.throughput.write.percent option in the job | Limita a fatia da capacidade de escrita que o job consome.
- Add a DynamoDB Accelerator (DAX) cluster in front of the table | O DAX ajuda na leitura repetida, não na escrita em massa.
- Increase the number of workers for the job | O job gravaria mais rápido e tomaria ainda mais capacidade.
- Enable DynamoDB Streams on the table | O stream informa mudanças e não reduz o consumo.

@ 1.1.11 kinesis
A consumer application stopped on Friday night, and the failure was found on Monday. The Kinesis data stream uses the default retention period, so part of the data was lost. The company must be able to replay up to 7 days of data. What should a data engineer do?
+ Increase the stream retention period to 168 hours | O padrão é de 24 horas. Com 168, dá para reler uma semana.
- Double the number of shards in the stream | Aumenta a vazão, não o tempo de guarda.
- Enable enhanced fan-out for the consumer | Dá vazão própria ao consumidor, sem guardar por mais tempo.
- Use a partition key that has more distinct values | Distribui a carga entre os shards.

@ 1.1.12 msk-flink
Which stream processing operation is stateless?
+ Converting each temperature reading from Fahrenheit to Celsius | Cada evento é tratado sozinho, sem lembrar dos outros.
- Counting the failed logins of each user in a 5-minute window to detect attacks | Precisa guardar a contagem até a janela fechar.
- Removing duplicate events that arrive within 24 hours | Precisa lembrar os IDs que já passaram.
- Joining clicks with purchases that occur within 30 minutes | Precisa guardar um lado enquanto espera o outro.

@ 1.1.8 rede
An Amazon Data Firehose stream must load data into a provisioned Amazon Redshift cluster that is in a VPC. The delivery fails because Firehose cannot connect to the cluster. Which TWO actions are required? (Choose TWO.)
+ Make the cluster publicly accessible, with a public IP address | Para esse destino, o Firehose chega ao cluster pelo endereço público.
+ Allow inbound traffic from the Firehose IP address range of the Region in the cluster's security group | Libera só a faixa do serviço, na porta do Redshift.
- Create a gateway VPC endpoint for Amazon Redshift | Endpoint de gateway só existe para S3 e DynamoDB.
- Allow inbound traffic from 0.0.0.0/0 in the network ACL and in the security group | Abre o banco para a internet inteira.
- Move the Firehose stream to the same subnet as the cluster | O stream é gerenciado e não fica em uma sub-rede sua.

@ 1.1.4 1.3.3 api-iac
An AWS Lambda function reads all the pages of a partner API. The volume grew, and the function now reaches its timeout before the last page. Each page returns a token for the next one. Which solution is MOST reliable?
+ Use AWS Step Functions to call the function once per page and pass the token to the next iteration | Cada execução é curta, e uma falha retoma da página certa.
- Start several copies of the function at the same time, all from the first page, and keep the results of the copy that goes furthest | Todas leriam as mesmas páginas e se atrasariam igual.
- Double the function's memory so that every page is downloaded faster | O tempo é de espera da rede, e o volume continua crescendo.
- Ignore the pages that remain after the timeout and read them the next day | Os dados ficam incompletos e o atraso se acumula.

@ 1.2.2 glue
An AWS Glue job reads a table from an Amazon RDS for MySQL database through JDBC. Rows are only inserted, and the order_id column always increases. Each run must read only the rows added since the last run. What should the data engineer do?
+ Enable job bookmarks and use order_id as the bookmark key | Em JDBC, o bookmark guarda o maior valor da chave já lido.
- Read the whole table and remove the duplicates in the target with a Spark job | Funciona, mas relê tudo todos os dias.
- Set hashfield to order_id and hashpartitions to 20 | Divide a leitura em conexões paralelas, mas continua lendo tudo.
- Run a crawler on the table before each run | O crawler atualiza o schema, não separa linhas novas.

@ 1.2.3 redshift-uso
A company wants to analyze data from an Amazon Aurora MySQL database in Amazon Redshift within seconds or minutes of each change. The company does not want to build or maintain a pipeline. Which solution should it use?
+ An Aurora zero-ETL integration with Amazon Redshift | Replica as mudanças sozinha, sem pipeline para manter.
- An AWS Glue job that runs every 5 minutes and merges the changes | É um pipeline para escrever e operar.
- An hourly snapshot export to Amazon S3 followed by a COPY command | Atrasa pelo menos uma hora e exige orquestração.
- AWS DMS with a replication instance and ongoing replication | Atende ao prazo, mas há instância e tarefa para cuidar.

@ 1.2.4 emr-spark
A long-running Amazon EMR cluster serves jobs whose load changes many times a day. The team wants the cluster to resize by itself, without writing scaling rules. Which feature should the team use?
+ Amazon EMR managed scaling | Você define o mínimo e o máximo, e o EMR ajusta o tamanho.
- Automatic scaling with a custom policy for instance groups | Exige escrever e afinar as regras.
- A bootstrap action that adds nodes when the cluster starts | Só roda na criação dos nós, não acompanha a carga.
- Termination protection | Evita o desligamento acidental, não muda o tamanho.

@ 1.1.1 1.2.6 kinesis
Amazon Data Firehose delivers JSON events to Amazon S3. Each event has a customer_id field, and the objects must be stored under a prefix for each customer. Which solution requires the LEAST code?
+ Enable dynamic partitioning and extract customer_id with inline JQ parsing | O próprio Firehose lê o campo e monta o prefixo.
- Create one Firehose stream for each customer | Vira centenas de streams para manter.
- Run a nightly AWS Glue job that rewrites the objects into customer prefixes | Mais um job, e os dados só ficam prontos no dia seguinte.
- Increase the buffer interval of the stream to 900 seconds | Muda o tamanho dos arquivos, não o prefixo.

@ 1.2.7 emr-spark
A Spark job aggregates 3 TB of data and then calls collect() on the 200 GB result to write one file. The job fails with an out-of-memory error on the driver. What should the data engineer do FIRST?
+ Write the result to Amazon S3 directly from the executors with the DataFrame writer | Os executores gravam em paralelo, e nada precisa caber no driver.
- Increase the number of executors | O erro está no driver, que continua do mesmo tamanho.
- Cache the result in the memory of the executors before calling collect(), so that it is not computed twice | O resultado inteiro continua indo para o driver.
- Increase spark.sql.shuffle.partitions | Ajuda nos executores durante o shuffle, não no driver.

@ 1.2.10 vetores
A pipeline uses a foundation model in Amazon Bedrock to turn supplier emails into JSON records. About 1% of the responses miss required fields, and the load into Amazon Redshift fails. Which design handles this BEST?
+ Validate each response against a JSON schema and send invalid records to a quarantine location for retry or review | Modelo pode errar: valide antes de carregar e guarde o que falhou.
- Raise the temperature of the model so that it returns more complete answers | Temperatura maior deixa a saída menos previsível.
- Remove the constraints from the target table, load every response into Redshift as it is, and clean the wrong rows once a month | O erro chegaria aos relatórios por semanas.
- Replace the pipeline with a team that types all the emails by hand | Joga fora os 99% que funcionam.

@ 1.2.1 lambda
Tasks of an Amazon ECS service on AWS Fargate stop with exit code 137 and the reason OutOfMemoryError. The average CPU utilization of the tasks is 20%. Which change addresses the cause?
+ Increase the memory in the task definition | O container passou do limite de memória e foi encerrado.
- Increase the vCPU of the task and keep the same memory | A CPU está folgada e não é a causa.
- Add an Application Load Balancer in front of the service | Distribui requisições, não aumenta a memória de cada tarefa.
- Increase the retention of the service's log group | Só guarda os logs por mais tempo.

@ 1.2.5 glue
A Python script reads a 60 MB file from Amazon S3, applies rules with pandas, and writes the result. It runs for 40 minutes once a day and does not use Spark. The company already uses AWS Glue. Which option is the MOST cost-effective within AWS Glue?
+ A Python shell job with a fraction of a DPU | Roda Python comum e pode usar só 0,0625 DPU.
- A Spark job with 10 G.1X workers | Paga dez máquinas para um script que usa uma.
- A streaming ETL job | Fica ligado o tempo todo, para uma tarefa diária.
- A Spark job with G.2X workers and Auto Scaling enabled | Ainda paga um cluster Spark, que o script não aproveita.

@ 1.3.2 orquestracao
A worker reads messages from an Amazon SQS standard queue and inserts payments into Amazon DynamoDB. Processing takes up to 3 minutes, and the visibility timeout is 30 seconds. Some payments are recorded twice. Which TWO changes solve the problem? (Choose TWO.)
+ Set the visibility timeout to more than the maximum processing time | Hoje a mensagem reaparece enquanto ainda está sendo processada.
+ Use the payment ID as the key and write with a condition that the item does not exist | A entrega repetida continua possível, e a condição recusa a segunda gravação.
- Enable long polling on the queue | Reduz respostas vazias, não duplicatas.
- Increase the message retention period to 14 days | Guarda por mais tempo a mensagem não processada.
- Add more workers to the queue | Mais trabalhadores pegariam a mesma mensagem reaparecida.

@ 1.3.4 1.3.2 orquestracao
Some messages in an Amazon SQS queue always fail and return to the queue again and again. The other messages must continue, and the failed ones must be kept for analysis. What should a data engineer configure?
+ A dead-letter queue with a maxReceiveCount in the redrive policy | Depois de N tentativas, a mensagem sai da fila principal e fica guardada.
- A delay queue with a delay of 15 minutes | Só adia a entrega.
- A shorter retention period, so that bad messages expire quickly | As mensagens com erro se perdem, e as boas também podem expirar.
- An Amazon SNS topic that sends every message to an email address | Avisa pessoas e não tira a mensagem da fila.

@ 1.4.8 1.4.5 api-iac
A company must deploy the same data pipeline template to 12 AWS accounts and 3 Regions, and must update all of them from one place. Which AWS CloudFormation feature should the company use?
+ StackSets | Cria e atualiza a mesma pilha em várias contas e regiões.
- Change sets | Mostram o que vai mudar em uma pilha antes de aplicar.
- Nested stacks | Dividem um modelo grande em partes, dentro de uma conta e região.
- Drift detection | Aponta o que foi alterado fora do CloudFormation.

@ 1.4.4 1.4.9 lambda
A data engineer wants to release a new version of an AWS Lambda function to 10% of the invocations and return to the previous version quickly if errors increase. What should the engineer use?
+ A Lambda alias with weighted routing between two versions | O alias divide o tráfego por peso, e voltar é só mudar o peso.
- Two functions with different names, and a change in every client | Cada volta exigiria mexer nos clientes.
- Reserved concurrency set to 10% of the account limit | Limita quantas execuções há, sem escolher a versão.
- The $LATEST version, with environment variables that turn the code on | Todas as chamadas recebem o código novo, sem divisão nem versão fixa.

# Domínio 2
@ 2.1.1 s3
A training job reads millions of small objects many times from one Availability Zone. It needs consistent single-digit millisecond latency. The data can be created again if it is lost. Which storage option should a data engineer choose?
+ Amazon S3 Express One Zone | Feita para latência muito baixa em uma só zona, para dado que pode ser refeito.
- Amazon S3 Standard-IA | Mesma latência da Standard, com cobrança por leitura.
- Amazon S3 One Zone-IA | Também usa uma zona, mas é para acesso raro.
- Amazon S3 Glacier Instant Retrieval | Leitura em milissegundos, com cobrança alta por acesso frequente.

@ 2.1.2 s3
A bucket has 300 TB of objects that are larger than 1 MB. Access patterns are unknown and change often. The company wants to lower storage costs without retrieval charges and without analyzing the access. Which storage class should it use?
+ S3 Intelligent-Tiering | Move cada objeto conforme o uso, sem taxa de recuperação.
- S3 Standard-IA | Cobra por GB lido, e o acesso é imprevisível.
- S3 Glacier Flexible Retrieval | É preciso restaurar antes de ler.
- S3 One Zone-IA | Cobra pela leitura e guarda em uma só zona.

@ 2.1.3 rds
A company runs an application that uses MongoDB drivers and stores JSON documents. It wants a managed AWS database and minimal changes to the code. Which service should it choose?
+ Amazon DocumentDB | É gerenciado e compatível com a API do MongoDB.
- Amazon Neptune | É banco de grafos.
- Amazon Keyspaces | É compatível com o Apache Cassandra.
- Amazon DynamoDB | Guarda JSON, mas tem outra API: o código teria de mudar.

@ 2.1.5 3.2.3 redshift-uso
Dashboards run the same aggregation many times a day through Amazon Redshift Spectrum. The query scans 2 TB of external data in Amazon S3 each time, and the data changes once a night. Which solution reduces the data scanned with the LEAST effort?
+ Create a materialized view on the external table and refresh it after the nightly load | O resultado fica no Redshift, e o S3 só é lido na atualização.
- Create a regular view on the external table and point all the dashboards to the view instead of the table | A view comum refaz a leitura a cada consulta.
- Increase the number of nodes in the cluster | Pode acelerar, mas lê os mesmos 2 TB.
- Convert the external data from Parquet to CSV | O CSV obrigaria a ler ainda mais.

@ 2.1.6 rds
Updates on an Amazon RDS for PostgreSQL table are waiting for a long time. A data engineer needs to find which session is blocking them. Where should the engineer look?
+ In pg_stat_activity, with the pg_blocking_pids function | Mostra cada sessão, o que ela roda e quem a bloqueia.
- In STV_LOCKS and SVV_TRANSACTIONS | São visões do Redshift, não do RDS.
- In the AWS CloudTrail event history | Registra chamadas à API da AWS, não bloqueios do banco.
- In the automated backups of the instance | Servem para restaurar, não para diagnosticar.

@ 2.1.7 2.4.2 iceberg
An Apache Iceberg table of 20 TB is partitioned by month. New queries filter by day, and the company wants new data to be partitioned by day without rewriting the existing files. What should a data engineer do?
+ Change the partition spec with Spark, so that new data uses the new layout | É a evolução de partição: o que já existe fica como está.
- Create a new table that is partitioned by day, copy the 20 TB, and drop the original table | Regrava tudo, o que a empresa quer evitar.
- Rename the prefixes in Amazon S3 from month to day | O Iceberg segue os metadados. Mexer nos arquivos quebra a tabela.
- Run an AWS Glue crawler to detect the new partitions | O crawler não muda a regra de partição.

@ 2.2.4 athena
Log files arrive in Amazon S3 with paths such as logs/2026/12/21/. The Amazon Athena table is partitioned by day. After new files arrive, MSCK REPAIR TABLE does not add the partitions. What is the MOST likely cause, and what should be done?
+ The paths are not in Hive style, so add each partition with ALTER TABLE ADD PARTITION and its LOCATION | O comando só reconhece pastas do tipo `dia=2026-12-21`.
- The files are compressed with GZIP, so decompress all of them in the bucket before running the MSCK REPAIR TABLE command again | A compressão não interfere na descoberta de partições.
- The table needs a primary key, so add one and repeat the command | Tabela do Athena não tem chave primária.
- The workgroup limit was reached, so increase the data scanned limit | Esse limite cancelaria a consulta e não explica pastas ignoradas.

@ 2.2.6 governanca
A producer added a table to a project in Amazon SageMaker Catalog. Users from other projects cannot find it in the catalog search. What must the producer do?
+ Publish the asset from the project inventory to the catalog | No inventário, só o próprio projeto enxerga o ativo.
- Copy the table to a bucket in the consumer's account | Cria uma cópia e não coloca o ativo na busca.
- Make the Amazon S3 bucket of the table public | Expõe os dados e não afeta o catálogo.
- Grant administrator permissions to every user of the domain | Dá poder demais e não publica nada.

@ 2.2.2 emr-spark
A company creates a new Amazon EMR cluster every night and terminates it in the morning. The Hive table definitions disappear with the cluster. Which solution keeps the definitions with the LEAST operational overhead?
+ Use the AWS Glue Data Catalog as the metastore | Fica fora do cluster, é gerenciado e serve também ao Athena.
- Keep the metastore on the primary node and enable termination protection | O cluster teria de ficar ligado.
- Run a script that creates all the tables again every night | Mais código para manter a cada tabela nova.
- Host a MySQL metastore on an Amazon EC2 instance | Resolve, mas é um servidor para cuidar.

@ 2.3.2 s3
A hospital must keep exam images for 10 years. After the first year, the images are requested once or twice a year, and a delivery time of up to 48 hours is acceptable. Which storage class has the LOWEST storage cost for this phase?
+ S3 Glacier Deep Archive | A mais barata para guardar. A recuperação leva até 12 horas, ou 48 no modo em massa.
- S3 Glacier Flexible Retrieval | Recupera mais rápido e custa mais para guardar.
- S3 Glacier Instant Retrieval | Entrega em milissegundos, rapidez que não foi pedida.
- S3 Standard-IA | Bem mais cara do que as classes de arquivamento.

@ 2.3.4 dynamodb
A DynamoDB table uses TTL to delete sessions after 30 days. The company now needs to keep the expired sessions in Amazon S3, but not the sessions that users delete. Which TWO steps should a data engineer take? (Choose TWO.)
+ Enable DynamoDB Streams with old images on the table | A exclusão do TTL aparece no stream, com o conteúdo do item.
+ Use a Lambda function that writes to Amazon S3 only the deletions made by the DynamoDB service | No stream, a exclusão do TTL vem com a identidade `dynamodb.amazonaws.com`.
- Create an S3 Lifecycle rule for the table | O lifecycle age sobre objetos do S3, não sobre itens.
- Turn on DynamoDB Accelerator (DAX) | É cache de leitura.
- Change the billing mode of the table to on-demand | Muda a cobrança, não guarda o que expirou.

@ 2.3.6 dynamodb
A faulty release overwrote thousands of items in an Amazon DynamoDB table at 14:05. Point-in-time recovery is enabled with a 35-day window. How should a data engineer recover the data?
+ Restore the table to 14:04 as a new table, then copy or switch to the correct data | A restauração sempre cria outra tabela, no segundo escolhido.
- Restore the existing table in place to 14:04 | A restauração não volta a mesma tabela no tempo.
- Read the old values with strongly consistent reads, and write them back to the same table with a script | Leitura forte devolve o valor atual, que está errado.
- Query a global secondary index, which keeps the previous versions | O índice acompanha a tabela e não guarda versões.

@ 2.4.1 dynamodb
A DynamoDB table has 500 million orders, and about 10,000 are open at any time. An application must list only the open orders at low cost. What should a data engineer do?
+ Create a sparse global secondary index on an attribute that exists only in open orders | Só entra no índice o item que tem o atributo, então ele fica pequeno.
- Scan the table with a filter expression for open orders and a projection of only the needed attributes | O filtro age depois da leitura, e você paga pelos 500 milhões.
- Create a local secondary index on the status attribute | Exige a chave de partição na consulta e não pode ser criado depois da tabela.
- Export the table to Amazon S3 each time the list is needed | Caro e lento para uma lista de 10 mil itens.

@ 2.4.2 msk-flink
Several teams publish Avro events to Amazon MSK. A producer removed a required field, and the consumers stopped working. The company wants to block incompatible schema changes before the events are published. Which solution should it use?
+ AWS Glue Schema Registry with a compatibility mode | Recusa a versão nova do schema que quebre a regra escolhida.
- An AWS Glue crawler on the topic every hour | Só descobre depois que o estrago foi feito.
- More partitions in each topic | Aumenta o paralelismo, não valida o schema.
- Amazon Data Firehose with record format conversion | Converte para Parquet ou ORC na entrega, depois da publicação.

@ 2.4.5 redshift-arquitetura
After several large loads, queries on an Amazon Redshift table became slow. SVV_TABLE_INFO shows unsorted at 65 and stats_off at 70 for the table. Which TWO commands should a data engineer run? (Choose TWO.)
+ VACUUM | Reordena as linhas e recupera o espaço das apagadas.
+ ANALYZE | Atualiza as estatísticas que o planejador usa.
- TRUNCATE | Apaga todos os dados da tabela.
- UNLOAD | Copia dados para o S3 e não melhora a tabela.
- GRANT | Dá permissão a usuários e papéis.

@ 2.4.3 migracao
A company plans a migration from an on-premises Microsoft SQL Server database to Amazon Aurora PostgreSQL. Before starting, it wants to know how much of the schema and code can be converted automatically. What should a data engineer do?
+ Create an assessment report with DMS Schema Conversion | Mostra o que converte sozinho e o que exige trabalho manual.
- Start an AWS DMS full-load task and count the errors | Move dados e não avalia procedimentos nem funções.
- Run Amazon Macie on a backup of the database | Procura dados sensíveis no S3.
- Take a snapshot and restore it in Aurora PostgreSQL | Os motores são diferentes, então não há restauração direta.

@ 2.3.5 s3
A user requested the permanent removal of a file from a bucket that has versioning enabled. An engineer ran a simple DELETE request, but the audit found that the content can still be recovered. What should the engineer do?
+ Delete every version of the object by its version ID | O DELETE simples só cria um marcador, e as versões continuam lá.
- Run the same DELETE request again with an administrator role | Cria outro marcador de exclusão.
- Suspend versioning on the bucket | As versões que já existem não são apagadas.
- Move the bucket to another Region | As versões continuam existindo.

# Domínio 3
@ 3.1.2 orquestracao
An AWS Step Functions workflow fails with States.DataLimitExceeded when a Lambda function returns a list of 200,000 records to the next state. What should a data engineer do?
+ Write the list to Amazon S3 and pass only the object location between states | Cada estado aceita até 256 KB. O dado grande fica no S3.
- Increase the memory of the Lambda function | O limite é do Step Functions, não da função.
- Change the workflow type from Standard to Express | O limite de tamanho é o mesmo.
- Add a Retry rule for the error with exponential backoff and a maximum of six attempts | A mesma resposta falharia de novo.

@ 3.1.4 3.3.6 glue
An AWS Glue 5.0 Spark job needs a Python library from the public Python Package Index that is not included in the runtime. Which approach requires the LEAST effort?
+ Set the --additional-python-modules job parameter | O Glue instala o módulo com pip quando o job começa.
- Create a bootstrap action for the job | Bootstrap action é do EMR.
- Connect to the workers by SSH and install the library | O Glue é serverless, sem acesso às máquinas.
- Package the job as a Lambda layer | Camada é da Lambda.

@ 3.1.7 athena
Hundreds of users open a report that runs exactly the same Amazon Athena query. The data is updated once an hour. How can a data engineer lower the cost without changing the tables?
+ Enable query result reuse with a maximum age of 60 minutes | Consultas iguais aproveitam o resultado salvo e não leem os dados de novo.
- Add LIMIT 100 to the end of the query | Em uma agregação, os mesmos dados continuam sendo lidos.
- Move the query results to a bucket in another Region with a lifecycle rule | Não reduz a leitura e pode somar custo de transferência.
- Give each user a separate workgroup | Cada um pagaria pela sua própria leitura.

@ 3.1.9 1.1.11 orquestracao
A bug made a consumer ignore custom events that Amazon EventBridge delivered last week. The bug is fixed, and the events must be processed again. The event bus already had an archive enabled. What should a data engineer do?
+ Start a replay from the archive for the affected time range | Reenvia ao barramento os eventos guardados do período.
- Restore the events from the Amazon CloudWatch metrics of the rule | As métricas trazem contagens, não os eventos.
- Increase the retry policy of the target to 24 hours | Vale para entregas que falharam, e essas chegaram.
- Create a new rule with the same event pattern | A regra nova só recebe eventos futuros.

@ 3.1.5 api-iac
An Amazon API Gateway REST API returns daily sales totals. Thousands of clients send identical GET requests, and each one starts a query in the database. The totals change once a day. What is the SIMPLEST way to reduce the load on the database?
+ Enable API caching on the stage with a suitable TTL | O API Gateway responde do cache, sem chamar o banco.
- Move the database to a larger instance with more memory and vCPUs | Aguenta mais carga, mas repete o mesmo trabalho.
- Require an API key for every client | Identifica quem chama, sem evitar a consulta.
- Change the API from GET to POST requests | O POST não é guardado no cache por padrão e nada melhora.

@ 3.2.1 msk-flink
An Amazon Quick dataset in SPICE has 400 million rows, and each full refresh takes 5 hours. Only the rows from the last few days change. How should a data engineer shorten the refresh?
+ Configure an incremental refresh with a look-back window on a date column | Só as linhas dentro da janela são consultadas e trocadas.
- Change the dataset from SPICE to direct query, so that no refresh is needed at all | Não há mais atualização, mas cada visual passa a consultar a fonte.
- Create one copy of the dataset for each dashboard | Multiplica as atualizações.
- Remove the date column from the dataset | É ela que permite separar o que mudou.

@ 3.2.3 athena
Analysts complain that a view in Amazon Athena is as slow and expensive as the original query. Which statement explains this?
+ An Athena view stores no data, so its query runs each time the view is used | A view é uma consulta salva. Para guardar o resultado, use CTAS.
- The view is outdated and must be refreshed with REFRESH MATERIALIZED VIEW before each use | Esse comando é do Redshift, para views materializadas.
- The view became slow because it is stored in CSV format | Ela não tem arquivo próprio, em formato nenhum.
- Views in Athena ignore the partitions of the source table | Um filtro de partição continua valendo através da view.

@ 3.2.6 sql
A report must show each payment of a customer and, on the same row, the total that the customer has paid up to that moment. Which expression should a data engineer use?
+ SUM(amount) OVER (PARTITION BY customer_id ORDER BY paid_at ROWS UNBOUNDED PRECEDING) | Soma do primeiro pagamento até a linha atual, sem juntar linhas.
- SUM(amount) with GROUP BY customer_id | Devolve uma linha por cliente e perde cada pagamento.
- SUM(amount) OVER (PARTITION BY customer_id) | Repete o total geral em todas as linhas.
- LAG(amount) OVER (PARTITION BY customer_id ORDER BY paid_at) | Traz só o pagamento anterior.

@ 3.3.2 glue
A team needs to inspect the stages and tasks of AWS Glue Spark jobs after the jobs finish, to find the cause of slow runs. What should the team enable?
+ The Spark UI for the jobs, with the event logs in Amazon S3 | Os eventos ficam guardados, e dá para abrir a Spark UI depois.
- AWS CloudTrail data events for the bucket that the jobs read | Mostra acesso a objetos, não etapas do Spark.
- Job bookmarks | Controlam o que já foi lido.
- AWS Config rules for AWS Glue | Avaliam a configuração do recurso, não a execução.

@ 3.3.4 msk-flink
Consumers of an Amazon MSK topic are falling behind, and the lag grows every hour. The topic has 12 partitions, and the consumer group has 12 busy consumers. Brokers have spare capacity. What should a data engineer do?
+ Increase the number of partitions and add consumers to the group | No grupo, cada partição é lida por um só consumidor. Com 12 partições, o 13º fica parado.
- Add 12 more consumers to the same consumer group and keep the 12 partitions | Ficariam ociosos, porque não há partição livre.
- Increase the retention period of the topic | Evita a perda, mas o atraso segue crescendo.
- Reduce the replication factor to 1 | Põe os dados em risco e não acelera o consumidor.

@ 3.3.8 4.4.4 logs
An engineer needs to see how many error messages a Lambda function logged in each 5-minute period of the last 3 hours. The logs are in Amazon CloudWatch Logs. Which solution is the FASTEST to set up?
+ A Logs Insights query with a filter for the error and stats count(*) by bin(5m) | Consulta direto no grupo de logs, sem preparar nada.
- An export of the log group to Amazon S3, a new table in the catalog, and a query with Amazon Athena | Funciona, mas exige exportar e criar a tabela.
- An Amazon EMR cluster that reads the log group with Spark | Pesado demais para três horas de log.
- A metric filter created now for the error message | O filtro só conta o que chegar depois dele.

@ 3.4.3 migracao
After an AWS DMS migration with ongoing replication, the company must confirm that the rows in the target match the source, including the changes. Which option requires the LEAST development?
+ Enable data validation in the DMS task | O DMS compara as linhas dos dois lados e registra as diferenças.
- Compare the size of both databases in gigabytes | Motores e índices diferentes mudam o tamanho, mesmo com dados iguais.
- Write a script that reads both databases and compares each row | Resolve, mas é código para escrever e manter.
- Check that the DMS task status is Running | Mostra que a tarefa está ativa, não que os dados batem.

@ 3.4.1 3.4.2 glue
A company wants to check the quality of tables that are already in the AWS Glue Data Catalog. The team does not know which rules to write and has no ETL job for these tables. What should the team do FIRST?
+ Generate rule recommendations for the tables with AWS Glue Data Quality | Ele analisa os dados e sugere regras, sem precisar de job de ETL.
- Create an Amazon Macie job for the tables | Encontra dados sensíveis, não problemas de qualidade.
- Turn on schema change detection in a crawler | Vê mudança de coluna, não valor errado.
- Write a PySpark job that checks every column of every table for nulls and duplicates | É trabalho antes de saber o que importa.

@ 3.4.5 emr-spark
An AWS Glue 3.0 job runs a sort-merge join on two large tables. A few keys have far more rows than the others, and some tasks run for an hour. The team wants to split the large partitions with the FEWEST code changes. What should it do?
+ Enable Spark Adaptive Query Execution, or move the job to a later AWS Glue version where it is on by default | O AQE divide a partição grande durante a execução.
- Broadcast one of the tables to all executors | As duas são grandes e não caberiam na memória.
- Use coalesce(1) before the join | Junta tudo em uma partição e piora.
- Double the number of workers of the job and raise spark.sql.shuffle.partitions, so that each task has more memory available | A partição grande continua em uma tarefa só.

# Domínio 4
@ 4.1.2 4.1.4 redshift-uso
A COPY command in Amazon Redshift uses access keys that are written in the SQL script. The security team wants to remove them. What should a data engineer do?
+ Associate an IAM role with the cluster and reference it in the IAM_ROLE parameter | O Redshift assume o papel e recebe credenciais temporárias.
- Store the access keys in a Redshift table that only the administrators of the cluster can read | As chaves permanentes continuam existindo.
- Make the S3 bucket public during the load | Expõe os dados.
- Encrypt the SQL script with AWS KMS | A chave ainda está lá dentro, para quem abrir o script.

@ 4.1.5 s3
More than 200 applications share one Amazon S3 bucket, each with its own prefixes and permissions. The bucket policy is near its size limit and is hard to review. What should a data engineer use?
+ S3 Access Points, with one policy for each application | Cada aplicação tem o seu endereço e uma política curta.
- S3 access control lists for each object | É o modelo antigo, difícil de revisar em milhões de objetos.
- One bucket policy for each application on the same bucket | Um bucket tem só uma política.
- S3 Transfer Acceleration | Acelera envios e não trata permissão.

@ 4.1.3 seguranca
AWS Secrets Manager rotates the password of a database user every 30 days. For a short time during each rotation, new connections of a critical application fail. Which change reduces this risk the MOST?
+ Use the alternating users rotation strategy | Alterna entre dois usuários: o anterior continua válido enquanto o outro muda.
- Rotate the secret every 7 days | A falha aconteceria mais vezes.
- Store the password in the application code as a fallback | Expõe a senha, que ainda ficaria velha.
- Disable rotation and use a longer password | Tira a proteção em vez de corrigir a troca.

@ 4.2.3 redshift-uso
An Amazon Redshift cluster has 200 users in three job functions. The managers' permissions include everything that analysts can do. Permissions must be easy to maintain. What should a data engineer do?
+ Create database roles, grant the analyst role to the manager role, and assign roles to users | O papel pode conter outro papel. A mudança é feita em um lugar só.
- Grant the permissions directly to each of the 200 users | Cada mudança teria de ser repetida para muita gente.
- Give all users the superuser attribute | Libera tudo para todos.
- Create one shared database user for each job function and give its password to all the people in that function | Ninguém saberia quem fez o quê.

@ 4.2.4 4.5.1 lake-formation
A central account shared a table with another account through AWS Lake Formation, and the share was accepted. The administrator of the consumer account needs analysts to query it in Amazon Athena under a local database. Which TWO steps are needed in the consumer account? (Choose TWO.)
+ Create a resource link to the shared table | É um atalho no catálogo local que aponta para a tabela compartilhada.
+ Grant the analysts permissions on the shared table and on the resource link | O atalho não dá acesso sozinho: falta a permissão na tabela de origem.
- Copy the data files to a bucket in the consumer account | O compartilhamento existe para evitar a cópia.
- Run a crawler on the bucket of the central account | A definição já vem pelo catálogo compartilhado.
- Create IAM users for the analysts in the central account | O acesso é concedido na própria conta deles.

@ 4.2.6 4.2.1 seguranca
Developers must be able to create IAM roles for their pipelines, but no role that they create may have more than an approved set of permissions. What should a security engineer require?
+ A permissions boundary on every role that the developers create | Define o teto: vale só o que a política e o limite permitem juntos.
- The AdministratorAccess policy for the developers, with a monthly review | O excesso só seria visto depois.
- Multi-factor authentication for the developers | Confirma quem entra, não o que o papel pode fazer.
- A naming standard for the roles | O nome não limita permissão.

@ 4.3.2 s3
A regulation requires that objects in Amazon S3 have two independent layers of encryption at rest on the server side. Which option meets the requirement with the LEAST effort?
+ Dual-layer server-side encryption with AWS KMS keys (DSSE-KMS) | Aplica duas camadas no servidor, só com configuração.
- Server-side encryption with Amazon S3 managed keys (SSE-S3) | É uma camada só.
- SSE-KMS with an S3 Bucket Key | Reduz chamadas ao KMS, com uma camada só.
- HTTPS for every request | Protege o dado em trânsito, não em repouso.

@ 4.3.1 4.5.2 glue
Files with free-text columns can contain phone numbers and email addresses. An AWS Glue job must replace these values before it writes the data to the analytics bucket. Which solution requires the LEAST code?
+ Add the Detect Sensitive Data transform to the job and choose the redaction action | Acha os tipos escolhidos e troca o valor dentro do próprio job.
- Run an Amazon Macie sensitive data discovery job on the analytics bucket after each run of the Glue job | O Macie aponta onde há dado sensível, mas não altera o arquivo.
- Encrypt the analytics bucket with SSE-KMS | Quem tem acesso continuaria vendo os valores.
- Hide the columns with AWS Lake Formation permissions | Esconde a coluna inteira, e o dado já teria sido gravado.

@ 4.3.4 s3
A company must reject every request to an Amazon S3 bucket that does not use HTTPS. What should a data engineer do?
+ Add a bucket policy that denies requests when aws:SecureTransport is false | A negação explícita vale para todos, inclusive administradores.
- Enable default encryption on the bucket | Cifra o objeto guardado, não a conexão.
- Enable S3 Versioning on the bucket | Guarda versões dos objetos.
- Create an AWS Config rule that lists the buckets without default encryption every day | Avisa sobre a configuração e não recusa o pedido.

@ 4.4.2 4.4.5 logs
A company must copy application logs from Amazon CloudWatch Logs in 40 accounts to an Amazon S3 bucket in a security account, in near real time. Which solution requires the LEAST custom code?
+ Subscription filters that send the logs to Amazon Data Firehose, which delivers them to the bucket | A assinatura envia os eventos assim que chegam, e o Firehose grava.
- A scheduled export task in each account every night | Não é quase tempo real.
- A Lambda function in each account that reads the log groups every minute and writes the new events to the bucket | É código para manter em 40 contas.
- Metric filters that publish to a shared dashboard | Enviam números, não o texto dos logs.

@ 4.5.4 logs
A company wants to detect any Amazon S3 bucket that becomes public and correct the setting automatically. Which solution should it use?
+ An AWS Config managed rule with an automatic remediation action | A regra avalia cada mudança e chama a correção pelo Systems Manager.
- An AWS CloudTrail trail with log file validation | Registra quem mudou, sem avaliar nem corrigir.
- Amazon Inspector scans of the account | Procura vulnerabilidades em EC2, imagens e Lambda.
- An S3 Inventory report every week | Lista objetos, com dias de atraso.

@ 4.5.7 governanca
A central team defines the classification of data and the security standards. Each business domain owns its data products and decides who can use them, within those standards. Which governance model is this?
+ Federated | O centro cria as regras comuns, e as áreas decidem dentro delas.
- Centralized | O time central decidiria também cada acesso.
- Decentralized | Cada área criaria as próprias regras, sem padrão comum.
- Ungoverned self-service | Não haveria dono nem regra.
