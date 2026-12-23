# Antes
## Formato da prova
| Item | Valor |
| Questões | 65, das quais 50 valem nota. As outras 15 são teste, e ninguém sabe quais |
| Tempo | 130 minutos. Com o pedido de **ESL +30**, 160 |
| Nota | De 100 a 1.000. Passa com **720** |
| Tipos | Uma certa em quatro, ou duas ou mais certas em cinco ou mais |
| Idioma | Inglês, japonês, coreano ou chinês simplificado |
| Errar | Não desconta. **Nunca deixe em branco** |
| Preço | US$ 150 |
A nota é **do conjunto**: não há mínimo por domínio. Ir mal em um não reprova.
| Domínio | Peso na nota | Equivalente em 50 questões pontuadas |
| 1. Ingerir e transformar | 34% | 17 questões |
| 2. Guardar dados | 26% | 13 |
| 3. Operar e monitorar | 22% | 11 |
| 4. Segurança e governança | 18% | 9 |
A distribuição das 15 questões sem nota é desconhecida. Responda às 65. A nota é calculada em escala, então 720 pontos não equivalem diretamente a 72% de acertos.
## Preparar
1. Peça o **ESL +30** na conta de certificação **antes** de marcar a prova. Vale para quem não tem o inglês como língua nativa.
2. Confira se o nome na conta é **idêntico** ao do documento.
3. Escolha: centro de testes tem menos risco técnico. Em casa, o fiscal fala inglês.
4. Na véspera, rode o teste de sistema no mesmo computador e na mesma rede.
5. Separe documento com foto, físico e válido. Deixe a mesa vazia.
6. Releia só a tabela de decisões. Durma cedo.
## Mudanças recentes que confundem
A AWS publica as mudanças do guia pelo menos um mês antes de elas chegarem à prova, e muitas questões são mais antigas que as novidades abaixo. Quando um limite mudou, prefira a alternativa que funciona tanto com o valor antigo quanto com o novo.
| Assunto | Material antigo | Hoje, em dezembro de 2026 | Na prova |
| Tempo da Lambda | Até 15 minutos | Até 30 minutos, desde 19/11/2026 | Muitas questões usam 15. Tarefa de horas nunca é Lambda |
| Fluxo longo em código | Step Functions | Também funções duráveis da Lambda, desde 02/12/2025, com pausas de até um ano | Step Functions continua a resposta para encadear etapas, esperar e repetir |
| BI da AWS | Amazon QuickSight | Amazon Quick e, desde 09/11/2026, AWS Quick | O guia usa os dois primeiros nomes. É o mesmo serviço, com o mesmo SPICE |
| Stream com SQL e janelas | Kinesis Data Analytics | Managed Service for Apache Flink | Estado, janela e milissegundos apontam para o Flink |
| Entrega de stream | Kinesis Data Firehose, buffer mínimo de 60 s | Amazon Data Firehose, buffer a partir de 0 s | “Quase tempo real” continua sendo a pista do Firehose |
| Registro do Kinesis | Até 1 MB | Até 10 MiB | A conta de shards não muda: 1 MB/s ou 1.000 registros/s por shard |
| Mensagem do SQS | Até 256 KB | Até 1 MiB, desde agosto de 2025 | Acima do limite, guarde no S3 e envie o endereço |
| Mensagem do SNS e evento do EventBridge | Até 256 KB | EventBridge até 1 MB, desde 29/01/2026. SNS até 1 MiB, desde 18/09/2026, se você ligar `MaximumMessageSize` no tópico | O Step Functions continua em 256 KB por estado. Passar o endereço do S3 funciona em todos |
| Barramento do EventBridge | Regras com até 5 destinos. Replay só com arquivo ligado antes | Barramento novo, desde 24/09/2026: assinantes, eventos guardados de 24 horas a 1 ano e ordem opcional. O antigo virou *Classic* | Regra, arquivo e replay. Se a ordem importa, SQS FIFO ou Kinesis |
| Vários trabalhadores no mesmo stream | KCL, com um trabalhador por shard de cada vez | Também em filas do Kinesis, desde 17/11/2026, só em streams sob demanda. Cada registro é confirmado um a um | KCL continua sendo a resposta para ler shards com ordem |
| Levar o stream para o S3 | Data Streams mais Firehose | O próprio Data Streams entrega no S3 ou em tabelas Iceberg do S3 Tables, só em streams sob demanda | Firehose continua a resposta para o menor esforço, e é ele que transforma e entrega em outros destinos |
| Envio físico de dados | Snowball Edge | Fechado a clientes novos desde 7/11/2025. Existe o Data Transfer Terminal | Com rede lenta e prazo curto, o Snowball ainda é a resposta esperada |
| SQL sobre eventos de auditoria | CloudTrail Lake | Fechado a clientes novos desde 31/05/2026 | Continua no guia (4.4.3): SQL centralizado sobre eventos de várias contas |
| Motor SQL do Athena | Versão 3, baseada no Trino, paga por TB lido | Também DuckDB, em preview desde 1º/12/2026, em poucas regiões e pago por computação | Vale o Trino: ler menos dados é o que baixa a conta |
| Ler parte de um objeto com SQL | S3 Select | Sem clientes novos, assim como o S3 Object Lambda | Prefira Athena para consultar e Lambda para transformar |
| Função Python no Redshift | UDF em Python | Sem suporte desde 30/06/2026 | A alternativa é a função Lambda, chamada pelo SQL |
| Desempenho do RDS | Performance Insights | CloudWatch Database Insights | Os dois nomes levam à mesma resposta: carga por consulta |
| Classe barata de log | CloudWatch Logs Infrequent Access | Essentials | Mesma classe: ingestão mais barata, sem filtro de métrica nem assinatura |
| Lifecycle do S3 | Move objeto de qualquer tamanho | Desde set/2024, abaixo de 128 KB não muda de classe por padrão | “Nada mudou de classe” em bucket de arquivos pequenos tem essa causa |
| Standard para IA no lifecycle | Só depois de 30 dias | A partir do dia 0, desde 16/07/2026 | A cobrança mínima de 30 dias na IA continua, e é ela que decide a conta |
| Tamanho do objeto no S3 | Até 5 TB | Até 50 TB, desde dezembro de 2025 | Acima de 5 GB, o envio continua exigindo multipart |
| Leituras por prefixo no S3 | 5.500 por segundo | 11.000 por segundo, desde novembro de 2026 | A gravação segue em 3.500. O conserto do `503` é o mesmo: mais prefixos |
| Montar o S3 como pasta | Copiar para o EFS | S3 Files, desde 07/04/2026, liga um bucket a EC2, Lambda, ECS e EKS | Pasta compartilhada entre servidores continua sendo EFS |
| Tempo máximo padrão de um job do Glue | 48 horas (2.880 minutos) | 8 horas (480 minutos) a partir do Glue 5.0 | Defina o limite no job, em qualquer versão |
| `cast` de texto inválido no Spark | Devolve nulo | Dá erro no Spark 4, que é o do Glue 6.0 (versão padrão de job novo) e do EMR 8.x | Para obter nulo em qualquer versão, use `try_cast` |
| Ajustar os workers do Glue sozinho | Auto Scaling, com `--enable-auto-scaling` | No Glue 6.0 ou mais novo, a AWS recomenda `--scaling-profile balanced` para job Spark de ETL. Job novo criado sem tipo e número de workers já nasce com ele | A resposta continua sendo Auto Scaling |
| Carregar do S3 para o DynamoDB | Só em tabela nova | A importação continua só em tabela nova. A inclusão em massa, de novembro de 2026, grava em tabela existente | O caminho antigo para tabela existente é Glue, EMR ou Lambda |
| Cifrar um RDS que nasceu aberto | Snapshot, cópia com KMS e restauração | A chave também pode ser informada na restauração ou em uma réplica de leitura, desde 16/12/2026 | A sequência antiga continua correta. Ligar na instância existente continua impossível |
| Vetores no DynamoDB | Não havia | Busca vetorial nativa, desde agosto de 2026 | O guia cita HNSW no Aurora PostgreSQL e o MemoryDB |
| Tabela global do DynamoDB | Sempre com leitura eventual entre regiões | Também em modo de consistência forte (MRSC), desde 30/06/2025 | “RPO zero” ou “leitura forte em outra região” aponta para esse modo. Sem essa exigência, vale o padrão |
| Chave de um GSI | Um atributo na partição e um na ordenação | Até quatro em cada uma, desde 19/11/2025 | Material antigo cola os campos em um só, como `BR#SP`. Continua funcionando |
| Redshift lendo S3 de outra região | Não lê. Era preciso copiar antes | Nós RG e Serverless leem, desde 01/10/2026. O Spectrum em RA3 continua na mesma região | Copiar ou replicar o dado ainda aparece como resposta |
| Redshift gravando em Iceberg | Só leitura, pelo Spectrum | `INSERT` desde 17/11/2025. `UPDATE`, `DELETE` e `MERGE` desde 23/04/2026 | Manter o lake por job ainda é Glue, EMR ou Athena na maioria das questões |
| TLS no Redshift | `require_ssl` desligado por padrão | Ligado por padrão desde 10/01/2025 | Continua sendo o parâmetro que obriga a conexão cifrada |
| Dados de terceiros | AWS Data Exchange | Sem assinantes novos após 15/01/2027. Encerra em 28/02/2028 | Continua no guia: assinar dados de outra empresa |
| Busca em documentos | Amazon Kendra | Sem clientes novos desde 30/07/2026 | Continua no guia: busca pronta. RAG com citação é Bedrock |
| SSE-C | Opção comum | Desligada por padrão em bucket novo desde abril de 2026 | Para manter a chave fora da AWS, continua valendo, assim como a criptografia no cliente |
| Nós do Redshift | DC2 e RA3 | RG, com Graviton, desde maio de 2026 | “Separar armazenamento e computação” é RA3, RG ou Serverless |
| Catálogo de negócio | Amazon DataZone | SageMaker Catalog, no SageMaker Unified Studio | O guia usa SageMaker Catalog. O DataZone é a base dele |
# Durante
## Ritmo
| Tempo, com 160 minutos | Você deve estar na questão |
| 50 min | 20 |
| 100 min | 40 |
| 145 min | 60 |
| 160 min | 65, com as marcadas revistas |
Passou de 3 minutos em uma questão: responda, marque e siga. Uma questão difícil vale o mesmo que uma fácil.
## Quando travar entre duas
- Qual delas **atende ao critério** da última frase? A outra costuma funcionar, mas com mais esforço ou custo.
- Qual usa **menos peças**? Cada serviço a mais precisa de um motivo no enunciado.
- Qual **ignora** uma restrição, como “sem cópia” ou “sem mudar o código”?
- Só troque a resposta na revisão se achar um **motivo concreto**. Dúvida não é motivo.
# Depois
## Passou, ou ainda não
**Passou:** baixe o selo, atualize currículo e LinkedIn, e guarde o voucher de 50% para a próxima prova da AWS.
**Não passou:** anote no mesmo dia os assuntos de que lembra. O relatório mostra em que domínios ficou abaixo. Há uma espera de 14 dias para tentar de novo, e a taxa é cobrada outra vez.
