# Kafka na AWS
## Kafka em cinco palavras {1.1.1 1.1.10}
| Palavra | O que é | Equivale no Kinesis |
| Tópico | O nome do fluxo | Stream |
| Partição | Divisão que dá paralelismo e ordem | Shard |
| Offset | Posição de leitura | Número de sequência |
| Grupo de consumidores | Máquinas que dividem as partições entre si | Aplicação KCL |
| Réplica | Cópia em outro broker, para não perder dado | Feito pela AWS, sem configurar |
Um tópico com 4 partições, lido por três grupos. Cada cor é um consumidor:
```desenho
fita([("Faturamento", "+P1 +P2 =P3 =P4", "2 consumidores dividem"), ("Fraude", "+P1 +P2 +P3 +P4", "1 consumidor lê tudo"), ("Relatório", "+P1 =P2 !P3 -P4 ~parado", "são 5: um fica sem trabalho")])
```
Dentro do grupo, o trabalho é dividido. Entre grupos, cada um lê tudo.
## Amazon MSK {1.1.1 2.1.1}
Apache Kafka gerenciado. Produtores gravam em **tópicos**, divididos em **partições**. Escolha quando a empresa já usa Kafka, precisa da API do Kafka ou do seu ecossistema. O **MSK Serverless** dispensa dimensionar, e o **MSK Connect** roda conectores prontos, como o Debezium para CDC.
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
O `acks` define quem precisa ter o dado antes de o produtor seguir:
```desenho
fita([("acks=0", "~líder ~réplica ~réplica", "nem espera: perde sem saber"), ("acks=1", "+líder ~réplica ~réplica", "perde se o líder cair antes de copiar"), ("acks=all", "+líder +réplica +réplica", "mais lento, o mais seguro")])
```
- Uma partição só é lida por **um** consumidor de cada grupo. O número de partições é o teto de paralelismo.
- Aumentar partições é possível; **diminuir, não**. E aumentar muda para onde cada chave vai, o que quebra a ordem.
- Com 3 réplicas, `min.insync.replicas=2` e `acks=all`, um broker pode cair sem perda.
## Quem entra no cluster {4.1.2 4.1.5 4.3.4}
| Forma | Como |
| IAM | Autentica **e** autoriza com política. A mais simples na AWS |
| SASL/SCRAM | Usuário e senha no Secrets Manager |
| TLS mútuo | Certificado de cliente |
Com SCRAM ou TLS, a permissão por tópico vem das **ACLs** do Kafka. Entre contas, use a conectividade privada do MSK, baseada em PrivateLink.
# Flink e streaming com estado
## Managed Service for Apache Flink {1.1.12 3.2.6}
Antes se chamava Kinesis Data Analytics, nome que ainda aparece em material antigo. Processamento de stream **com estado**, com atraso muito baixo. Usa SQL, Java, Scala ou Python. Guarda o estado em **checkpoints**, o que permite retomar sem perder a contagem.
- **Fixa:** blocos que não se sobrepõem. “Total a cada 5 minutos.”
- **Deslizante:** blocos que se sobrepõem. “Média dos últimos 10 minutos, atualizada a cada 5.”
- **Sessão:** fecha após um período sem eventos. “Duração da visita ao site.”
- **Evento atrasado:** a marca d’água (watermark) define quanto esperar antes de fechar a janela.
|  | Lambda | Glue Streaming | Flink |
| Atraso | Baixo | Microlotes, segundos | Muito baixo |
| Estado entre lotes | Limitado | Sim | Sim, é o ponto forte |
| Melhor para | Transformar registro a registro | ETL de stream para o lake | Janelas, junção de streams, detecção de padrões |
## Tempo do evento ou de processamento {1.1.12 3.2.6}
Um celular sem sinal envia às 10h20 uma compra feita às 10h03. Em que janela ela conta?
```desenho
fita([("Tempo do evento", "+10h00 ~10h10 ~10h20", "resultado correto"), ("Tempo de processamento", "~10h00 ~10h10 !10h20", "rápido, mas fora do lugar")])
```
No tempo do evento, a janela das 10h00 só aceita a compra se a **marca d’água** ainda permitir.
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
## Checkpoint e savepoint {1.1.12 1.3.2}
```desenho
linha([("10:00", "Checkpoint", "o Flink grava no S3: 500 compras contadas", "store"), ("10:01", "A aplicação cai", "já tinha contado 560", "bad"), ("10:02", "Volta do checkpoint", "retoma em 500 e relê as 60 do stream", "move"), ("10:03", "Contagem certa", "560, sem perder nem repetir", "store")])
```
O checkpoint é automático. O **savepoint** é uma foto que você pede, para atualizar o código e continuar de onde parou. No serviço gerenciado, ele se chama snapshot.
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
## OpenSearch Service {2.1.1 3.3.8}
Busca textual e análise de logs, com painéis próprios. O custo cresce com o armazenamento quente, então use as camadas **UltraWarm** e **cold** para logs antigos. O **OpenSearch Serverless** dispensa gerenciar nós e tem coleções para busca, série temporal e vetores.
## OpenSearch: camadas e índices {2.1.2 3.3.8 2.3.2}
Uma política de **gestão de estado de índice** move e apaga o log sozinha:
```desenho
linha([("Dias 1 a 7", "Quente", "disco do nó: grava e busca rápido", "bad"), ("Dias 8 a 30", "UltraWarm", "S3 com cache, só leitura", "move"), ("Dias 31 a 365", "Cold", "S3, desligada; ligue quando precisar", "proc"), ("Dia 366", "Apagado", "a política remove o índice", "n")], "Quanto mais à direita, mais barato e mais lento.")
```
O **OpenSearch Ingestion** recebe, limpa e grava logs sem você manter Logstash.
```desenho
grade(["Cor do cluster", "Shard primário", "Réplica", "Quer dizer"], [["Verde", "+no lugar", "+no lugar", "tudo certo"], ["Amarelo", "+no lugar", "!sem lugar", "funciona, mas sem proteção"], ["Vermelho", "-sem lugar", "", "parte do dado está indisponível"]])
```
Dois cuidados de produção: use **3 nós mestres dedicados**, nunca um número par, para o cluster sempre conseguir eleger um líder. E vigie `JVMMemoryPressure`: acima de 92% por 30 minutos, o serviço bloqueia gravações. Uma das causas é shard demais; mire de 10 a 30 GiB por shard para busca e de 30 a 50 GiB para logs.
## Escolher onde analisar logs {3.3.8 4.4.4 3.2.1}
| Pergunta | Ferramenta |
| Buscar um erro nas últimas horas | CloudWatch Logs Insights |
| Procurar texto livre em muito log, com painel ao vivo | OpenSearch |
| SQL de vez em quando sobre meses de log no S3 | Athena |
| Processar terabytes todo dia | EMR ou Glue |
| Cruzar métricas e logs de várias fontes em um painel operacional | Amazon Managed Grafana |
## Amazon Quick {3.2.1}
BI serverless. O guia da prova ainda mistura os dois nomes. Desde novembro de 2026, o nome é AWS Quick. O **SPICE** é o motor em memória: importa os dados, acelera painéis e evita consultar o banco a cada clique. Tem segurança por linha e por coluna, e acessa dados em rede privada por conexão de VPC.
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
