# Como usar
## O que esta lista resolve
A prova só pergunta sobre os serviços que o guia oficial lista como **dentro do escopo**. Esta página traz essa lista inteira, na versão 1.2 do guia, com o uso que mais cai e o tema do site que explica cada serviço.

- **Alternativa com serviço de fora do escopo** quase sempre é distrator. Ex.: X-Ray, Elastic Beanstalk, Migration Hub, AppSync.
- **Os dois lados mudam.** A AWS avisa que as listas não são completas e podem mudar. Quando aparecer um nome que não está aqui, decida pelo requisito da questão, não pelo nome.
- **Serviço fechado a novos clientes continua no guia.** Ex.: CloudTrail Lake, Snowball Edge, Kendra, Data Exchange e Application Discovery Service. Para a prova, saiba o que cada um faz. A página Dia da prova lista essas mudanças.

# Dentro da prova
## Análise de dados
| Serviço | Para que serve na prova | Onde estudar |
| Amazon Athena | SQL sem servidor direto nos arquivos do S3, cobrado por dado lido | [12. Athena](#athena) |
| Amazon EMR | Spark, Hive e outros frameworks com controle de cluster, versão e custo. Roda em EC2, EKS ou Serverless | [14. EMR e Spark](#emr-spark) |
| AWS Glue | ETL em Spark sem servidor, Data Catalog, crawlers e Data Quality | [11. AWS Glue](#glue) |
| AWS Glue DataBrew | Perfil e limpeza visual de dados, sem programar | [11. AWS Glue](#glue) |
| AWS Lake Formation | Permissão por banco, tabela, coluna, linha e tag sobre o catálogo | [13. Lake Formation](#lake-formation) |
| Amazon Data Firehose | Entrega gerenciada de stream para S3, Redshift e OpenSearch, com buffer e conversão para Parquet. O guia ainda usa o nome Kinesis Data Firehose | [15. Kinesis e Firehose](#kinesis) |
| Amazon Kinesis Data Streams | Stream com shards, retenção, replay e vários consumidores | [15. Kinesis e Firehose](#kinesis) |
| Amazon Managed Service for Apache Flink | Processamento de stream com estado e janelas, em SQL, Java ou Python | [16. MSK, Flink e OpenSearch](#msk-flink) |
| Amazon MSK | Apache Kafka gerenciado, provisionado ou Serverless | [16. MSK, Flink e OpenSearch](#msk-flink) |
| Amazon OpenSearch Service | Busca em texto, análise de logs e busca vetorial | [16. MSK, Flink e OpenSearch](#msk-flink) |
| Amazon Quick | BI e painéis, antes chamado QuickSight e, desde novembro de 2026, AWS Quick. O SPICE guarda os dados em memória | [16. MSK, Flink e OpenSearch](#msk-flink) |

## Integração de aplicações
| Serviço | Para que serve na prova | Onde estudar |
| Amazon AppFlow | Trazer dados de SaaS, como Salesforce, para o S3 ou o Redshift, sem código | [9. Migração](#migracao) |
| Amazon EventBridge | Eventos e agendamentos que disparam outros serviços | [17. Orquestração](#orquestracao) |
| Amazon MWAA | Apache Airflow gerenciado, com DAGs em Python | [17. Orquestração](#orquestracao) |
| Amazon SNS | Uma mensagem entregue a vários assinantes | [17. Orquestração](#orquestracao) |
| Amazon SQS | Fila que desacopla quem produz de quem consome | [17. Orquestração](#orquestracao) |
| AWS Step Functions | Fluxo de etapas com espera, retry e tratamento de erro | [17. Orquestração](#orquestracao) |

## Custos
| Serviço | Para que serve na prova | Onde estudar |
| AWS Budgets | Alerta quando o gasto real ou previsto passa do alvo | [12. Athena](#athena) |
| AWS Cost Explorer | Investigar a fatura por serviço, conta e período | [12. Athena](#athena) |

## Computação e containers
| Serviço | Para que serve na prova | Onde estudar |
| AWS Lambda | Função curta disparada por evento, sem servidor | [10. Lambda](#lambda) |
| AWS Batch | Jobs em lote longos, em containers, com fila e escala | [10. Lambda](#lambda) |
| Amazon EC2 | Máquina virtual, quando é preciso controle total | [10. Lambda](#lambda) |
| AWS SAM | Infraestrutura como código para aplicações sem servidor | [21. APIs e IaC](#api-iac) |
| Amazon ECS | Rodar containers, em EC2 ou Fargate | [10. Lambda](#lambda) |
| Amazon EKS | Kubernetes gerenciado. Também pode rodar o EMR | [10. Lambda](#lambda) |
| Amazon ECR | Registro das imagens de container | [10. Lambda](#lambda) |

## Bancos de dados
| Serviço | Para que serve na prova | Onde estudar |
| Amazon DynamoDB | Chave e valor sem servidor, com resposta em milissegundos | [4. DynamoDB](#dynamodb) |
| Amazon RDS | Banco relacional gerenciado: MySQL, PostgreSQL, Oracle e outros | [5. RDS e Aurora](#rds) |
| Amazon Aurora | Relacional compatível com MySQL e PostgreSQL, com disco compartilhado entre réplicas | [5. RDS e Aurora](#rds) |
| Amazon Redshift | Data warehouse colunar, com processamento paralelo | [6. Redshift](#redshift-arquitetura) |
| Amazon DocumentDB | Documentos JSON, compatível com MongoDB | [5. RDS e Aurora](#rds) |
| Amazon Keyspaces | Compatível com Apache Cassandra | [5. RDS e Aurora](#rds) |
| Amazon MemoryDB for Redis | Banco em memória e durável. Hoje se chama Amazon MemoryDB e também aceita Valkey | [5. RDS e Aurora](#rds) |
| Amazon Neptune | Banco de grafos, para relações entre entidades | [5. RDS e Aurora](#rds) |

## Ferramentas de desenvolvimento
| Serviço | Para que serve na prova | Onde estudar |
| AWS CLI | Chamar a AWS pela linha de comando ou em scripts | [21. APIs e IaC](#api-iac) |
| AWS CloudFormation | Infraestrutura como código em YAML ou JSON | [21. APIs e IaC](#api-iac) |
| AWS CDK | Infraestrutura em Python ou TypeScript, convertida em CloudFormation | [21. APIs e IaC](#api-iac) |
| AWS CodePipeline | Encadeia fonte, build, teste e implantação | [21. APIs e IaC](#api-iac) |
| AWS CodeBuild | Compila e testa o código | [21. APIs e IaC](#api-iac) |
| AWS CodeDeploy | Implanta em EC2, Lambda ou ECS | [21. APIs e IaC](#api-iac) |
| Amazon Q | Assistente de IA generativa da AWS, para código e para dados | [8. Vetores e Bedrock](#vetores) |
| Amazon API Gateway | Expõe uma API na frente de Lambda e outros serviços | [21. APIs e IaC](#api-iac) |

## Machine learning
| Serviço | Para que serve na prova | Onde estudar |
| Amazon Bedrock | Modelos de fundação por API: embeddings, geração e inferência em lote | [8. Vetores e Bedrock](#vetores) |
| Amazon SageMaker AI | Treinar e hospedar modelos. O Feature Store guarda variáveis prontas: a parte online responde em milissegundos, e a offline fica no S3, em Parquet, para treino e Athena. O Unified Studio e o Catalog juntam dados e governança | [22. Governança](#governanca) |
| Amazon Kendra | Busca inteligente em documentos da empresa. Sem clientes novos desde 30/07/2026 | [8. Vetores e Bedrock](#vetores) |

## Gestão e governança
| Serviço | Para que serve na prova | Onde estudar |
| AWS CloudTrail | Quem chamou qual API, quando e de onde | [20. Monitoramento](#logs) |
| Amazon CloudWatch | Métricas, alarmes e painéis | [20. Monitoramento](#logs) |
| Amazon CloudWatch Logs | Guardar e consultar logs, com Logs Insights | [20. Monitoramento](#logs) |
| AWS Config | Histórico de configuração e regras de conformidade | [22. Governança](#governanca) |
| Amazon Managed Grafana | Painel operacional que junta métricas e logs de várias fontes | [16. MSK, Flink e OpenSearch](#msk-flink) |
| AWS Systems Manager | Operar servidores. O Parameter Store guarda configurações | [18. Segurança](#seguranca) |
| AWS Well-Architected Tool | Revisar a arquitetura contra os pilares de boas práticas | [24. Diagnóstico](#diagnostico) |
| AWS Data Exchange | Assinar e usar dados de terceiros. Será encerrado em 28/02/2028 | [22. Governança](#governanca) |

## Migração e transferência
| Serviço | Para que serve na prova | Onde estudar |
| AWS DMS | Migrar e replicar bancos, inclusive mudanças contínuas (CDC) | [9. Migração](#migracao) |
| AWS DataSync | Copiar arquivos de NFS, SMB ou HDFS para a AWS, com agenda e verificação | [9. Migração](#migracao) |
| AWS Transfer Family | SFTP, FTPS, FTP ou AS2 gravando direto no S3 ou no EFS | [9. Migração](#migracao) |
| AWS Snow Family | Levar dados em aparelho físico quando a rede não dá conta | [9. Migração](#migracao) |
| AWS Application Migration Service | Migrar servidores inteiros sem reescrever. Hoje se chama AWS Transform MGN | [9. Migração](#migracao) |
| AWS Application Discovery Service | Inventário dos servidores locais antes de migrar | [9. Migração](#migracao) |

## Rede e entrega
| Serviço | Para que serve na prova | Onde estudar |
| Amazon VPC | Rede privada: sub-redes, rotas, NAT e endpoints | [19. Rede](#rede) |
| AWS PrivateLink | Acessar um serviço por IP privado, sem passar pela internet | [19. Rede](#rede) |
| Amazon CloudFront | Cache de conteúdo perto do usuário | [19. Rede](#rede) |
| Amazon Route 53 | DNS | [19. Rede](#rede) |

## Segurança
| Serviço | Para que serve na prova | Onde estudar |
| AWS IAM | Quem pode fazer o quê: papéis e políticas | [18. Segurança](#seguranca) |
| AWS KMS | Chaves de criptografia, com uso registrado | [18. Segurança](#seguranca) |
| AWS Secrets Manager | Guardar senhas e trocá-las de tempos em tempos | [18. Segurança](#seguranca) |
| Amazon Macie | Encontrar dados pessoais e sensíveis no S3 | [18. Segurança](#seguranca) |
| AWS WAF | Filtrar requisições web maliciosas na frente de CloudFront, API Gateway ou ALB | [18. Segurança](#seguranca) |
| AWS Shield | Proteção contra ataques de negação de serviço (DDoS) | [18. Segurança](#seguranca) |

## Armazenamento
| Serviço | Para que serve na prova | Onde estudar |
| Amazon S3 | Armazenamento de objetos e base do data lake | [2. Amazon S3](#s3) |
| Amazon S3 Glacier | Classes de arquivo, com leitura em milissegundos (Instant Retrieval), minutos ou horas | [2. Amazon S3](#s3) |
| Amazon S3 Tables | Tabelas Iceberg com manutenção automática | [3. Iceberg](#iceberg) |
| Amazon EBS | Disco de uma instância EC2 | [2. Amazon S3](#s3) |
| Amazon EFS | Pasta compartilhada (NFS) entre servidores, Lambda e containers | [2. Amazon S3](#s3) |
| AWS Backup | Backup central com plano, retenção e cópia para outra região | [2. Amazon S3](#s3) |

# Fora da prova
## O que o guia exclui
Se a alternativa depende de um destes, desconfie. A AWS também exclui serviços sem relação com engenharia de dados, mesmo que não estejam aqui.

| Área | Serviços fora do escopo |
| Análise | Amazon FinSpace |
| Aplicações de negócio | Alexa for Business, Amazon Connect, AWS IQ |
| Computação | AWS App Runner, AWS Elastic Beanstalk, Amazon Lightsail, AWS Outposts, AWS Serverless Application Repository |
| Containers | Red Hat OpenShift Service on AWS (ROSA) |
| Desenvolvimento | AWS Fault Injection Simulator (FIS), AWS X-Ray |
| Web e mobile | AWS Amplify, AWS AppSync, AWS Device Farm, Amazon Location Service, Amazon Pinpoint, Amazon SES |
| IoT | FreeRTOS, AWS IoT Device Defender, AWS IoT Device Management, AWS IoT FleetWise, AWS IoT RoboRunner, AWS IoT SiteWise, AWS IoT TwinMaker |
| Machine learning | Amazon DevOps Guru |
| Gestão | AWS Activate, AWS Managed Services (AMS) |
| Mídia | AWS Elemental (Appliances, MediaConnect, MediaConvert, MediaLive, MediaPackage, MediaStore, MediaTailor), Amazon IVS |
| Migração | AWS Mainframe Modernization, AWS Migration Hub |
| Armazenamento | EC2 Image Builder |

## De onde vem esta lista
Do guia oficial da DEA-C01, versão 1.2: [serviços dentro do escopo](https://docs.aws.amazon.com/aws-certification/latest/data-engineer-associate-01/dea-01-in-scope-services.html) e [serviços fora do escopo](https://docs.aws.amazon.com/aws-certification/latest/data-engineer-associate-01/dea-01-out-of-scope-services.html). Os nomes seguem a grafia atual da AWS. O uso descrito é um resumo para a prova, não a documentação completa.
