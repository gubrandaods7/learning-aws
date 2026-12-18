# Data Streams
## Três modos de capacidade {3.2.5 2.1.1 1.1.9}
| | Provisionado | Sob demanda padrão | On-demand Advantage |
| Você define | Número de shards | Nada | Nada. Dá para aquecer antes de um pico |
| Cresce | Quando você divide shards | Sozinho, até o dobro do pico dos últimos 30 dias | Sozinho |
| Paga | Por shard-hora e por gravação | Por stream-hora e por GB | Por GB, mais barato, com compromisso mínimo na conta |
| Combina com | Tráfego estável e conhecido | Tráfego novo ou irregular | Volume alto, ou muitos streams |
No modo sob demanda, um salto de mais que o dobro do pico anterior em poucos minutos ainda pode sofrer throttling.
## De onde começar a ler {1.1.11 1.1.1}
| Iterador | Começa em | Use para |
| `LATEST` | Só o que chegar agora | Consumidor novo que não precisa do passado |
| `TRIM_HORIZON` | O registro mais antigo guardado | Reprocessar tudo |
| `AT_TIMESTAMP` | Um horário | Refazer a partir do erro das 14h |
| `AFTER_SEQUENCE_NUMBER` | Depois de um registro | Continuar de onde parou |
O **replay** só existe dentro da retenção. Com 24 horas, um erro de sexta descoberto na segunda já não tem conserto. Aumentar para 7 dias custa pouco perto disso. Para replay de meses, grave também no S3 pelo Firehose.
## Fan-in e fan-out {1.1.10}
```desenho
fluxo({"a": (0, 0, "app", "Site", "", "n"), "b": (0, 1, "app", "Aplicativo", "", "n"), "c": (0, 2, "srv", "Loja física", "", "n"), "k": (1, 1, "onda", "Data Streams", "um stream", "move"), "f": (2, 0, "onda", "Firehose", "grava no lake", "move"), "l": (2, 1, "raio", "Lambda", "alerta de fraude", "proc"), "r": (2, 2, "srv", "Redshift", "painel ao vivo", "store")}, ["a>k", "b>k", "c>k", "k>f", "k>l", "k>r"], "Fan-in é muita origem entrando em um lugar. Fan-out é um evento servindo a muitos consumidores.")
```
Até dois ou três consumidores, a leitura comum basta. A partir daí, ou se algum exige menos de 200 ms, registre os consumidores em **enhanced fan-out**: cada um ganha 2 MB/s por shard e recebe por empurrão, com cerca de 70 ms de atraso. Custa a mais por consumidor.
## Lambda lendo o Kinesis {1.1.7 1.3.2 3.3.4}
| Situação | Ajuste |
| O atraso cresce, e a função é rápida | Lote maior ou `ParallelizationFactor` |
| A função é lenta | Mais memória, ou mais shards |
| Um registro ruim trava o shard | `BisectBatchOnFunctionError`, limite de tentativas e destino de falha |
| Quero somar por minuto | Janela fixa da própria Lambda, de até 15 minutos |
| Quero ignorar parte dos eventos | Filtro no mapeamento |
A métrica que conta a história é `IteratorAge`: a idade do último registro lido. Se ela se aproxima da retenção, você está prestes a **perder dados**. Crie o alarme em metade da retenção.
# Firehose
## O que cabe no caminho {1.1.2 1.2.6 1.1.12}
```desenho
fluxo({"o": (0, 0, "onda", "Origem", "Data Streams, MSK ou API", "move"), "b": (1, 0, "caixa", "Buffer", "por tamanho ou tempo", "move"), "l": (2, 0, "raio", "Lambda", "limpa, opcional", "proc"), "c": (3, 0, "eng", "Converte", "Parquet, com o Glue", "proc"), "d": (4, 0, "balde", "Destino", "S3, Iceberg, Redshift", "store"), "e": (2, 1, "nao", "Erros", "outro prefixo no S3", "bad")}, ["o>b", "b>l", "l>c", "c>d", "l>e|falhou|r"], "Nenhum registro some em silêncio: o que falha vai para um prefixo de erro, e dá para guardar também a cópia original.", gy=46)
```
- A Lambda de transformação devolve cada registro com `Ok`, `Dropped` ou `ProcessingFailed`.
- Para o **Redshift**, o Firehose grava no S3 e roda um `COPY`. Permissões dos dois lados.
- **Particionamento dinâmico** cria pastas por um campo do registro, como `uf=SP/`. Aumenta o número de arquivos: some com um buffer maior.
- Como destino de **logs**, ele recebe direto do CloudWatch Logs, do WAF e de outros serviços.
- Quando a origem é um Data Streams, o Firehose não aceita gravação direta por API.
## Buffer: o ajuste entre atraso e arquivo pequeno {2.4.5 1.2.4}
```desenho
conta([("Chegam", "2 MB por segundo", "120 MB por minuto"), ("Buffer de 5 MB ou 300 s", "enche a cada 2,5 s", "34.560 arquivos por dia"), ("Buffer de 128 MB ou 900 s", "enche a cada 64 s", "1.350 arquivos por dia")], "O mesmo dado e 25 vezes menos arquivos. Em troca, o atraso sobe de 2,5 segundos para cerca de 1 minuto.")
```
# Confiabilidade
## Perda, repetição e ordem {1.1.9 1.3.2 1.1.12}
| Risco | Onde nasce | Defesa |
| Perda | `PutRecords` devolve sucesso parcial, e ninguém confere | Reenviar só os itens com `ErrorCode` |
| Perda | Consumidor parado por mais tempo que a retenção | Alarme de `IteratorAge`, retenção maior |
| Repetição | Produtor repete depois de um tempo esgotado | ID único no evento, destino idempotente |
| Fora de ordem | Reenvio parcial de um lote | `PutRecord` com `SequenceNumberForOrdering`, um por vez por chave |
| Fora de ordem | Chave de partição aleatória | Usar a entidade como chave |
## Segurança e rede {4.1.5 4.3.2 4.3.4}
- Criptografia no servidor com **KMS**, ligada por stream. Quem grava precisa de `kms:GenerateDataKey`, e quem lê, de `kms:Decrypt`.
- **Endpoint de VPC** de interface, para não passar pela internet.
- **Política de recurso** no stream permite que outra conta grave ou leia, sem assumir papel.
## Quando não é Kinesis {1.1.1 2.1.1}
| Pista | Serviço |
| Tarefas que um só trabalhador processa e somem | SQS |
| Avisar vários sistemas, sem guardar | SNS ou EventBridge |
| Clientes Kafka já existentes | MSK |
| Mudanças de uma tabela do DynamoDB | DynamoDB Streams |
| Vídeo | Kinesis Video Streams |
| Arquivos de log de servidores para o S3 | Agente mais Firehose, sem Data Streams |
# Na hora da prova
## Pegadinhas deste tema
- **Firehose não é fonte para consumidores.** Entrega em um destino e esquece.
- **Aumentar shards não conserta chave ruim.** Se tudo tem a mesma chave, um shard recebe tudo.
- **“Vários consumidores com vazão dedicada”** é enhanced fan-out, não mais shards.
- **Limite de 1 MB/s e 1.000 registros/s** vale o que estourar primeiro. Evento minúsculo estoura pela quantidade: junte vários com a KPL.
- **`ProvisionedThroughputExceededException` na leitura** é consumidor demais, não falta de gravação.
