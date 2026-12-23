# Kafka na AWS
## Escolher o tipo de cluster {2.1.1 3.2.5 4.1.6}
| | MSK com brokers padrão | MSK com brokers Express | MSK Serverless |
| Você escolhe | Tamanho, quantidade e disco | Tamanho e quantidade | Nada |
| Armazenamento | Você dimensiona, com crescimento automático opcional | Cresce sozinho, sem limite prático | Sozinho |
| Manutenção | Janela que você define | Sem janela | Nenhuma |
| Vazão por broker | Base | Até 3 vezes maior | Não se aplica |
| Combina com | Controle fino de configuração | Produção com crescimento rápido | Carga irregular, equipe pequena |
O **armazenamento em camadas** do tipo padrão move os dados antigos para uma camada barata. É a resposta para “guardar 90 dias no Kafka sem aumentar os discos”.
## Conectar e replicar {1.1.2 1.2.3 2.3.6}
| Peça | Faz |
| **MSK Connect** | Roda conectores do Kafka Connect: Debezium para CDC, S3, OpenSearch |
| **MSK Replicator** | Copia tópicos entre clusters, na mesma região ou em outra |
| **Firehose com origem MSK** | Leva um tópico ao S3 ou a tabelas Iceberg sem código |
| **EventBridge Pipes** | Liga um tópico a outro serviço, com filtro |
| **Lambda** | Lê o tópico por grupo de consumidores |
| **Redshift** | Ingestão de streaming direto do tópico |
## Partições, réplicas e entrega {1.1.12 2.3.6}
- Uma partição só é lida por **um** consumidor de cada grupo. O número de partições é o teto de paralelismo.
- Aumentar partições é possível; **diminuir, não**. E aumentar muda para onde cada chave vai, o que quebra a ordem.
- Com 3 réplicas, `min.insync.replicas=2` e `acks=all`, um broker pode cair sem perda.
| `acks` | Espera | Risco |
| `0` | Nada | Perde sem saber |
| `1` | Só o líder | Perde se o líder cair antes de copiar |
| `all` | Réplicas em dia | Mais lento, o mais seguro |
## Quem entra no cluster {4.1.2 4.1.5 4.3.4}
| Forma | Como |
| IAM | Autentica **e** autoriza com política. A mais simples na AWS |
| SASL/SCRAM | Usuário e senha no Secrets Manager |
| TLS mútuo | Certificado de cliente |
Com SCRAM ou TLS, a permissão por tópico vem das **ACLs** do Kafka. Entre contas, use a conectividade privada do MSK, baseada em PrivateLink.
# Flink e streaming com estado
## Tempo do evento ou de processamento {1.1.12 3.2.6}
Um celular sem sinal envia às 10h20 uma compra feita às 10h03.
| Conceito | A compra entra na janela das | Bom para |
| Tempo do **evento** | 10h00, se a marca d’água ainda permitir | Resultado correto |
| Tempo de **processamento** | 10h20 | Rapidez, sem compromisso com a ordem |
```sql
CREATE TABLE compras (
  cliente_id BIGINT, valor DECIMAL(12,2), ts TIMESTAMP(3),
  WATERMARK FOR ts AS ts - INTERVAL '5' MINUTE       -- espera até 5 minutos pelos atrasados
) WITH ('connector' = 'kinesis', 'stream.arn' = 'arn:aws:kinesis:us-east-1:111122223333:stream/compras',
        'aws.region' = 'us-east-1', 'format' = 'json');

-- três compras ou mais em 10 minutos, recalculado a cada minuto
SELECT cliente_id, window_end, COUNT(*) AS n, SUM(valor) AS total
FROM TABLE(HOP(TABLE compras, DESCRIPTOR(ts), INTERVAL '1' MINUTE, INTERVAL '10' MINUTE))
GROUP BY cliente_id, window_start, window_end
HAVING COUNT(*) >= 3;
```
Marca d’água maior acerta mais e demora mais. Esse é o equilíbrio que a questão pede para você reconhecer.
## Operar uma aplicação Flink {2.1.2 3.3.4 1.3.2}
- A capacidade é medida em **KPU**: 1 vCPU e 4 GB. O serviço acrescenta KPUs sozinho conforme a CPU.
- `millisBehindLatest` subindo quer dizer que a aplicação não acompanha o stream.
- `numberOfFailedCheckpoints` acima de zero pede atenção: se cair agora, volta de longe.
- **Backpressure** é uma etapa lenta segurando as anteriores. Em geral é o destino que não aguenta gravar.
- O **notebook Studio** roda SQL e Python sobre o stream, para explorar antes de virar aplicação.
## Juntar stream com tabela {1.2.3}
| Junção | Exemplo |
| Stream com stream, em uma janela | Clique e compra do mesmo cliente em 30 minutos |
| Stream com tabela de consulta | Cada pedido com a categoria do produto, lida do DynamoDB ou do S3 |
Sem janela, juntar dois streams faz o estado crescer para sempre.
# Busca e painéis
## OpenSearch: camadas e índices {2.1.2 3.3.8 2.3.2}
| Camada | Onde fica | Para |
| Quente | Disco do nó | Últimos dias, gravação e busca rápida |
| UltraWarm | S3 com cache | Semanas anteriores, só leitura |
| Cold | S3, desligada | Raramente; ligue quando precisar |
Uma política de **gestão de estado de índice** move e apaga sozinha: 7 dias quente, 30 em UltraWarm, 365 em cold, e fim. O **OpenSearch Ingestion** recebe, limpa e grava logs sem você manter Logstash.
Cluster em vermelho quer dizer shard **primário** sem lugar, com dado indisponível. Amarelo é réplica sem lugar: funciona, mas sem proteção.
Dois cuidados de produção: use **3 nós mestres dedicados**, nunca um número par, para o cluster sempre conseguir eleger um líder. E vigie `JVMMemoryPressure`: acima de 92% por 30 minutos, o serviço bloqueia gravações. Uma das causas é shard demais; mire de 10 a 30 GiB por shard para busca e de 30 a 50 GiB para logs.
## Escolher onde analisar logs {3.3.8 4.4.4 3.2.1}
| Pergunta | Ferramenta |
| Buscar um erro nas últimas horas | CloudWatch Logs Insights |
| Procurar texto livre em muito log, com painel ao vivo | OpenSearch |
| SQL de vez em quando sobre meses de log no S3 | Athena |
| Processar terabytes todo dia | EMR ou Glue |
| Cruzar métricas e logs de várias fontes em um painel operacional | Amazon Managed Grafana |
## Amazon Quick na prática {3.2.1 3.2.2 4.2.5}
| Assunto | O que saber |
| SPICE ou consulta direta | SPICE é rápido e tem agenda de atualização. Direta traz o dado do instante e pesa na origem |
| Atualização incremental | Só a janela recente, em vez de tudo |
| RLS | Um conjunto de dados de regras diz quais linhas cada pessoa vê |
| CLS | Esconde colunas por grupo |
| Acesso ao S3 e ao Athena | Precisa ser liberado na administração do Quick |
| Rede privada | Conexão de VPC, para RDS e Redshift sem endereço público |
| Incorporar em site | Painel dentro da sua aplicação, com URL temporária |
Para comparar rejeições entre fontes de tamanhos diferentes, mostre em barras a **taxa** de rejeição de cada uma. Para localizar quando ela mudou, use linha por período. Um filtro do painel muda a visualização. A segurança por linha (RLS) limita o que cada usuário pode consultar.
O erro mais comum: o Athena funciona no console e falha no Quick. Falta liberar o **bucket** nas configurações dele, ou a permissão no Lake Formation.
# Na hora da prova
## Pegadinhas deste tema
- **“Compatível com Apache Kafka, sem mudar o código”** é MSK. Kinesis tem outra API.
- **“Detectar padrão em janela deslizante, com menos de 1 segundo”** é Flink.
- **OpenSearch não é data warehouse.** Busca e log, sim. `JOIN` pesado, não.
- **“Painel que abre rápido sem pesar no banco”** é SPICE.
- **Kinesis Data Analytics para SQL** foi descontinuado. Se aparecer, a resposta atual é o Managed Service for Apache Flink.
