# Data Streams
## Números por shard, no modo provisionado {1.1.9 2.1.1}
|  | Limite |
| Gravação | 1 MB/s **ou** 1.000 registros/s, o que estourar primeiro |
| Leitura padrão | 2 MB/s e 5 chamadas por segundo, **divididos** entre os consumidores |
| Enhanced fan-out | 2 MB/s por shard **para cada** consumidor. Até 20 registrados, ou 50 no modo On-demand Advantage |
| Retenção | 24 horas por padrão, até 365 dias |
| Tamanho do registro | Até 10 MiB, com registros acima de 1 MiB só de vez em quando. Material antigo cita 1 MB |
Os dois limites de gravação valem juntos. Mil eventos de 200 bytes por segundo, em um shard:
```desenho
barras([("Volume: 0,2 de 1 MB", 20, "20%", "store"), ("Quantidade: 1.000 de 1.000", 100, "100%, cheio", "bad")], "O shard está quase vazio em bytes e já recusa gravação. Juntar vários eventos em um registro resolve.")
```
## Três modos de capacidade {3.2.5 2.1.1 1.1.9}
| | Provisionado | Sob demanda padrão | On-demand Advantage |
| Você define | Número de shards | Nada | Nada. Dá para aquecer antes de um pico |
| Cresce | Quando você divide shards | Sozinho, até o dobro do pico dos últimos 30 dias | Sozinho |
| Paga | Por shard-hora e por gravação | Por stream-hora e por GB | Por GB, mais barato, com compromisso mínimo na conta |
| Combina com | Tráfego estável e conhecido | Tráfego novo ou irregular | Volume alto, ou muitos streams |
No modo sob demanda, um salto de mais que o dobro do pico anterior em poucos minutos ainda pode sofrer throttling.
## Dividir e juntar shards {1.1.9 2.1.2}
```desenho
fita([("Antes", "!chaves_de_0_a_99", "1 shard, 1 MB/s"), ("Depois de dividir", "+0_a_49 +50_a_99", "2 shards, 2 MB/s")], "Cada shard cuida de uma faixa. Dividir dobra a vazão daquela faixa, e juntar economiza.")
```
O shard antigo continua legível até os dados vencerem, e a ordem se mantém se o consumidor terminar o pai antes de começar os filhos. No modo sob demanda, o Kinesis faz isso sozinho.
## Chave de partição {1.1.9 3.4.5}
A mesma chave sempre cai no mesmo shard. `cliente_id` mantém a ordem por cliente. Uma chave com poucos valores cria **shard quente**, com erro mesmo quando o stream está folgado.
| Sintoma | Significa | Ação |
| `ProvisionedThroughputExceeded` na gravação | Shard cheio ou quente | Melhorar a chave, dividir shards, usar sob demanda, tentar de novo com espera |
| `IteratorAge` da Lambda subindo | Consumidor atrasado | Mais shards, mais `ParallelizationFactor` na Lambda, código mais rápido |
| Consumidores disputam leitura | Limite de 2 MB/s dividido | Enhanced fan-out |
| Registros duplicados | Nova tentativa do produtor ou do consumidor | Tornar o consumidor idempotente |
## De onde começar a ler {1.1.11 1.1.1}
```desenho
fita([("TRIM_HORIZON", "+10h +11h +12h +13h +14h +depois", "tudo o que está guardado"), ("AT_TIMESTAMP, 12h", "~10h ~11h +12h +13h +14h +depois", "refaz a partir do erro"), ("LATEST", "~10h ~11h ~12h ~13h ~14h +depois", "só o que chegar agora")], "Há também o AFTER_SEQUENCE_NUMBER, que continua de onde o consumidor parou.")
```
O **replay** só existe dentro da retenção. Com 24 horas, um erro de sexta descoberto na segunda já não tem conserto. Aumentar para 7 dias custa pouco perto disso.
Para replay de meses, grave também no S3 pelo Firehose. Um stream sob demanda também pode entregar direto no S3, no formato original, ou em tabelas Iceberg do S3 Tables, sem Firehose e com atraso de 5 a 15 minutos. Para **converter para Parquet no S3 comum, transformar com Lambda ou entregar no Redshift**, a resposta continua sendo o Firehose.
## Fan-in e fan-out {1.1.10}
```desenho
fluxo({"a": (0, 0, "app", "Site", "", "n"), "b": (0, 1, "app", "Aplicativo", "", "n"), "c": (0, 2, "srv", "Loja física", "", "n"), "k": (1, 1, "onda", "Data Streams", "um stream", "move"), "f": (2, 0, "onda", "Firehose", "grava no lake", "move"), "l": (2, 1, "raio", "Lambda", "alerta de fraude", "proc"), "r": (2, 2, "srv", "Redshift", "painel ao vivo", "store")}, ["a>k", "b>k", "c>k", "k>f", "k>l", "k>r"], "Fan-in é muita origem entrando em um lugar. Fan-out é um evento servindo a muitos consumidores.")
```
**Fan-in:** some as taxas de todos os produtores. Três fontes com 400 registros/s de 500 bytes cada totalizam 1.200 registros/s e 600.000 bytes/s, sem agregação. No modo provisionado, o limite de 1.000 registros/s exige pelo menos dois shards, mesmo abaixo de 1 MiB/s. Distribua as chaves entre eles.
**Fan-out:** na leitura compartilhada, some o volume lido por todos os consumidores em cada shard. Dois leitores de 1,5 MiB/s cada já superam os 2 MiB/s compartilhados. O **enhanced fan-out** oferece até 2 MiB/s por shard para cada consumidor registrado, com entrega por envio direto.
## Quem grava e quem lê {1.1.1 1.4.3}
| Peça | Faz | Detalhe |
| SDK (`PutRecords`) | Até 500 registros por chamada | Você cuida da falha parcial |
| KPL | Biblioteca que junta, agrupa e repete sozinha | O consumidor precisa desagrupar; a KCL já faz |
| Kinesis Agent | Programa que lê arquivos de log do servidor | Sem escrever código |
| KCL | Biblioteca de consumo, divide os shards entre as máquinas | Guarda a posição de leitura em uma tabela do DynamoDB |
| Lambda | Consumo sem servidor | Um lote por shard por vez, ou mais com `ParallelizationFactor` |
Se o consumidor com KCL está lento e o stream está folgado, olhe a tabela do DynamoDB: ela pode estar sem capacidade.
## Lambda lendo o Kinesis {1.1.7 1.3.2 3.3.4}
| Situação | Ajuste |
| O atraso cresce, e a função é rápida | Lote maior ou `ParallelizationFactor` |
| A função é lenta | Mais memória, ou mais shards |
| Um registro ruim trava o shard | `BisectBatchOnFunctionError`, limite de tentativas e destino de falha |
| Quero somar por minuto | Janela fixa da própria Lambda, de até 15 minutos |
| Quero ignorar parte dos eventos | Filtro no mapeamento |
**O atraso.** `IteratorAge` é a idade do último registro lido. O consumidor parou, e o stream guarda 24 horas:
```desenho
barras([("1 h depois", 1, "1 h", "store"), ("8 h depois", 8, "8 h", "move"), ("16 h depois", 16, "16 h", "move"), ("24 h depois", 24, "24 h: começa a perder", "bad")], "Quando a idade alcança a retenção, o registro vence antes de ser lido. O alarme precisa tocar muito antes.")
```
No CloudWatch, procure `IteratorAge` em `AWS/Lambda` e `GetRecords.IteratorAgeMilliseconds` em `AWS/Kinesis` para leituras por GetRecords. As duas medem atraso em milissegundos, em pontos diferentes do consumo.
**O erro no meio do lote.** Com `ReportBatchItemFailures`, a função informa o que falhou:
```desenho
fita([("Lote", "+10 -11 +12 +13", "o 11 falhou"), ("SQS padrão repete", "~10 !11 ~12 ~13", "só o 11"), ("Kinesis repete", "~10 !11 !12 !13", "do 11 em diante")], "No Kinesis, o 12 e o 13 passam duas vezes. Grave de forma idempotente.")
```
# Firehose
## Amazon Data Firehose {1.1.1 1.1.2 1.2.6}
- Destinos: S3, Redshift, OpenSearch, Splunk, Snowflake (até 15/12/2027), tabelas Iceberg e endereços HTTP.
- **Entrega por tamanho ou tempo**, o que vier primeiro. No S3: 1 a 128 MB e 0 a 900 segundos. O padrão é 5 MB ou 300 segundos.
- **Converte JSON em Parquet ou ORC** usando o schema do Glue. Com isso, o mínimo do buffer sobe para 64 MB.
- **Transforma** com Lambda e separa em pastas por **particionamento dinâmico**.
- Não guarda histórico: **sem replay**.
**Atualização:** muito material diz que o mínimo do Firehose é 60 segundos. Hoje é possível configurar 0, com entrega em poucos segundos. Na prova, “quase em tempo real” continua sendo a pista do Firehose.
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
O Kinesis garante que o registro chega **pelo menos uma vez**. A repetição nasce assim:
```desenho
linha([("0 s", "O produtor grava", "o Kinesis guardou o pedido 7", "store"), ("1 s", "A resposta se perde", "a rede falhou na volta", "bad"), ("3 s", "O produtor repete", "o pedido 7 está lá duas vezes", "bad"), ("Depois", "O destino resolve", "MERGE pela chave única", "store")])
```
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
- **Firehose para o Redshift em VPC:** o cluster precisa ter endereço público, e o security group deve liberar só a faixa de IPs do Firehose naquela região.
## Quando não é Kinesis {1.1.1 2.1.1}
| Pista | Serviço |
| Tarefas que um só trabalhador processa e somem | SQS |
| Avisar vários sistemas, sem guardar | SNS ou EventBridge |
| Clientes Kafka já existentes | MSK |
| Mudanças de uma tabela do DynamoDB | DynamoDB Streams |
| Vídeo | Kinesis Video Streams |
| Arquivos de log de servidores para o S3 | Agente mais Firehose, sem Data Streams |

|  | Data Streams | Firehose | SQS | MSK |
| Papel | Registro de eventos | Entrega | Fila de trabalho | Kafka gerenciado |
| Relê dados | Sim, até 365 dias | Não | Não, some após processar | Sim, retenção configurável |
| Vários consumidores | Sim | Não | Cada mensagem vai a um | Sim |
| Ordem | Por shard | Não | Só na fila FIFO | Por partição |
| Operação | Shards ou sob demanda | Nenhuma | Nenhuma | Maior |
# Na hora da prova
## Pegadinhas deste tema
- **Firehose não é fonte para consumidores.** Entrega em um destino e esquece.
- **Aumentar shards não conserta chave ruim.** Se tudo tem a mesma chave, um shard recebe tudo. Quando a ordem não importa, um stream sob demanda pode distribuir os registros sozinho, sem você informar a chave.
- **“Vários consumidores com vazão dedicada”** é enhanced fan-out, não mais shards.
- **Limite de 1 MB/s e 1.000 registros/s** vale o que estourar primeiro. Evento minúsculo estoura pela quantidade: junte vários com a KPL. Em troca, a KPL segura o registro por um instante (`RecordMaxBufferedTime`). Quem não tolera esse atraso usa o SDK direto.
- **Iterador expirado** (`ExpiredIteratorException`): passaram 5 minutos sem chamar `GetRecords`. Se acontece com a KCL, a tabela dela no DynamoDB pode estar sem capacidade de gravação.
- Na leitura compartilhada, confira bytes por segundo e chamadas de `GetRecords` por shard. Um único leitor também pode exceder o limite.
