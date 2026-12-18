# Streaming com Kinesis e Firehose
## O que você monta
Um stream com um shard, um produtor que testa o limite de escrita, uma Lambda que consome e um Firehose que grava Parquet.
| Item | Valor |
| Tempo | 3 horas, **em um dia só** |
| Custo | Cerca de US$ 0,02 por hora por shard provisionado. Centavos, se você apagar hoje |
| Temas | 15, 20 |
## 1. Stream e produtor {1.1.1 1.1.9}
```arquivo
laboratorio/aws/produtor.py
```
```bash
aws kinesis create-stream --stream-name cliques --shard-count 1
aws kinesis wait stream-exists --stream-name cliques
python3 produtor.py cliques 2000
```
## 2. Ler como um consumidor lê {1.1.11 1.1.7}
```bash
IT=$(aws kinesis get-shard-iterator --stream-name cliques --shard-id shardId-000000000000 \
     --shard-iterator-type TRIM_HORIZON --query ShardIterator --output text)
aws kinesis get-records --shard-iterator $IT --limit 3 --query 'Records[].[PartitionKey,Data]'
```
O campo `Data` vem em base64. Troque `TRIM_HORIZON` por `LATEST`: nada aparece, até você enviar mais.
Agora crie no console uma Lambda com o stream como gatilho, lote de 100, que apenas escreve quantos registros recebeu. Envie mais eventos e acompanhe os logs.
## 3. Firehose para Parquet {1.1.2 1.2.6}
No console, crie um fluxo com origem no stream `cliques` e destino no bucket, prefixo `bronze/cliques/`, erros em `erros/cliques/`. Ligue a **conversão para Parquet**, com uma tabela `loja.cliques` que você cria no Glue: `id int, cliente_id int, tela string, ts string`. Buffer de 64 MB e 60 segundos. Envie 20 mil eventos, espere 2 minutos e consulte no Athena.
## 4. Estourar o shard {1.1.9 3.3.4}
```bash
python3 produtor.py cliques 30000            # chave por cliente
python3 produtor.py cliques 30000 --quente   # todos com a mesma chave
```
Com um shard, as duas chaves disputam a mesma capacidade. Divida em dois com `aws kinesis update-shard-count --stream-name cliques --target-shard-count 2 --scaling-type UNIFORM_SCALING`, espere voltar a `ACTIVE` e repita. As chaves por cliente podem se distribuir entre os shards. A chave única continua em um só. Se o produtor enviar devagar, pode não haver limitação em nenhum teste.
No CloudWatch, `WriteProvisionedThroughputExceeded` indica limitação de escrita. Para atraso de leitura, veja `GetRecords.IteratorAgeMilliseconds` em `AWS/Kinesis`. Para saber se a **sua função** ficou para trás, veja `IteratorAge` em `AWS/Lambda`.
## Quebre de propósito
Na Lambda, decodifique `record["kinesis"]["data"]` de base64 e leia o JSON. Lance um erro se `cliente_id` for 7. Envie novos eventos. A Lambda repete o lote e atrasa o processamento daquele shard. Observe `IteratorAge`. Ative `BisectBatchOnFunctionError`, defina duas novas tentativas e configure um destino de falha com permissão de escrita. Confira o destino e veja o atraso diminuir.
## Limpeza do dia
Remova o gatilho do Kinesis e a Lambda deste lab. Aguarde a conclusão da entrega do Firehose antes de excluí-lo.
```bash
aws firehose delete-delivery-stream --delivery-stream-name NOME_DO_FLUXO
aws kinesis delete-stream --stream-name cliques
```
## Limpeza geral, quando terminar todos os labs
Desative a regra do EventBridge e a agenda da coleta. Remova os workgroups do Athena criados nos labs. Com versionamento, o bucket só pode ser apagado depois de perder **todas as versões**. No console, use **Empty** e depois **Delete**. Em seguida, apague jobs, crawler e banco do Glue, o fluxo, a Lambda, a agenda, a fila, o tópico e os papéis. Por fim, agende a exclusão da chave:
```bash
aws kms schedule-key-deletion --key-id $CHAVE --pending-window-in-days 7
```
Confira a fatura por serviço e região. O valor depende do tempo de uso e dos recursos mantidos.
## Você terminou quando
- Explica por que dobrar os shards não ajudou a chave quente.
- Sabe qual métrica avisa que o consumidor ficou para trás.
- O stream **não existe mais**.
