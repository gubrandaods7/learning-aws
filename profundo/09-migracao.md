# Bancos de dados
## As peças de uma tarefa do DMS {1.1.1 1.1.2 2.1.4}
```desenho
fluxo({"o": (0, 0, "db", "Origem", "Oracle, com log ligado", "n"), "e": (1, 0, "tag", "Endpoint", "endereço e senha", "gov"), "i": (2, 0, "srv", "Instância", "roda as tarefas", "move"), "d": (3, 0, "tag", "Endpoint", "destino", "gov"), "s": (4, 0, "db", "Destino", "Aurora, S3, Redshift", "store")}, ["o>e", "e>i", "i>d", "d>s"], "A instância fica na VPC e precisa alcançar os dois lados. Um dos lados tem de estar na AWS.")
```
| Peça | O que decide |
| Instância de replicação | Memória e disco. O CDC guarda na memória as transações abertas e derrama para o disco. Com **Multi-AZ**, uma cópia em outra zona assume se ela cair |
| Regras de seleção | Quais schemas e tabelas entram, com filtro por coluna |
| Regras de transformação | Renomear, trocar maiúsculas, acrescentar coluna |
| Tabela de controle | Onde ele anota a posição, para retomar depois de uma parada |
Os destinos mais cobrados: RDS e Aurora, Redshift (passa pelo S3 antes), S3 em CSV ou Parquet, Kinesis, MSK, DynamoDB e OpenSearch. Mandar o CDC para o **Kinesis** permite que vários consumidores reajam à mesma mudança.
## Migração homogênea e heterogênea {2.4.3 2.1.4}
| Caso | Schema | Dados |
| PostgreSQL para Aurora PostgreSQL | Ferramenta do próprio banco, ou migração homogênea do DMS | DMS com CDC, ou réplica lógica |
| Oracle para Aurora PostgreSQL | DMS Schema Conversion, ou SCT | DMS com CDC |
| Teradata para Redshift | SCT, com agentes de extração | Agentes da SCT, via S3 |
| SQL Server para Aurora, sem reescrever a aplicação | Babelfish, que entende o dialeto do SQL Server | DMS |
O **DMS move dados e cria só o mínimo da estrutura**: tabelas e chaves primárias. Índice secundário, procedimento, gatilho e visão ficam com a conversão de schema. O relatório de avaliação mostra o que será convertido sozinho e o que exige trabalho manual.
## Uma virada sem parar a loja {1.3.2 2.3.6}
1. Converta o schema e crie no destino só as tabelas e as chaves primárias.
2. Rode a **carga completa**, com índices secundários e gatilhos desligados no destino.
3. Deixe o **CDC** aplicar o que mudou durante a carga.
4. Crie os índices e espere o atraso (`CDCLatencyTarget`) chegar perto de zero.
5. Valide contagem e conteúdo, com a validação do DMS.
6. Pare a gravação na origem por alguns minutos, espere o resto chegar e aponte a aplicação para o novo banco.
7. Se puder, mantenha a replicação no sentido contrário por alguns dias, para ter volta.
## DMS para o S3: os ajustes que importam {1.2.6 1.1.3}
| Ajuste | Efeito |
| `DataFormat=parquet` | Grava em Parquet no lugar de CSV |
| `TimestampColumnName` | Acrescenta a hora da mudança. Sem ela, não dá para ordenar |
| `DatePartitionEnabled=true` | Separa em pastas por data |
| `CdcMinFileSize` e `CdcMaxBatchInterval` | Junta mudanças antes de gravar, para evitar arquivos minúsculos |
| `IncludeOpForFullLoad` | Marca também a carga completa com `I` |
## Zero-ETL ou DMS? {2.1.5 1.2.3}
| | Zero-ETL | DMS |
| Origens | Aurora, RDS, DynamoDB, sistemas como SAP e Salesforce e, só para o Redshift, bancos próprios Oracle, SQL Server, MySQL e PostgreSQL | Dezenas de bancos, na nuvem ou fora |
| Destinos | Redshift e o lakehouse do SageMaker, que inclui S3 e S3 Tables | Muitos |
| Você opera | Nada | Tarefa, tamanho, monitoramento |
| Transforma no caminho | Só seleção de tabelas | Regras simples |
| Sinal | “Quase em tempo real, com o menor esforço” | “Banco local”, “Oracle”, “migrar” |
# Arquivos e grandes volumes
## DataSync: o que a questão cobra {1.1.2 2.1.4 4.3.4}
- Precisa de **agente** quando a origem é um servidor seu, fora da AWS. Entre serviços da AWS, não precisa.
- Copia só o que mudou, confere a integridade e preserva metadados e permissões.
- Aceita **limite de banda**, para não ocupar o link no horário comercial.
- Fala com NFS, SMB, HDFS, S3, EFS, FSx e armazenamento de outras nuvens.
- O tráfego vai cifrado por TLS e pode usar Direct Connect ou VPN, com endpoint de VPC.
Para um script ocasional, `aws s3 sync` resolve. O DataSync ganha quando há volume, agenda, verificação e relatório.
## Transfer Family por dentro {2.1.4 4.1.4 1.1.6}
O servidor SFTP é gerenciado, e cada arquivo cai direto no S3 ou no EFS. O login pode ser por chave SSH guardada no serviço, pelo Active Directory ou por um provedor próprio, com Lambda. Um **fluxo gerenciado** roda assim que o upload termina: copiar, etiquetar, decifrar PGP ou chamar uma Lambda. Os **conectores SFTP** fazem o inverso: buscam arquivos no servidor do parceiro.
Detalhe de segurança: o endpoint pode ficar dentro da VPC, com security group que aceita só os **IPs do parceiro**.
## AppFlow ou API própria {1.1.2 1.1.4}
| | AppFlow | Lambda com a API |
| Esforço | Tela, sem código | Código, limite de chamadas, paginação |
| Disparo | Agenda, evento ou sob demanda | O que você programar |
| Transforma | Mapear, mascarar, filtrar, validar | Qualquer coisa |
| Escolha se | Existe conector: Salesforce, SAP, ServiceNow, Slack | Não existe conector, ou a lógica é complexa |
## Quando enviar em disco {2.1.4 1.2.4}
```desenho
conta([("Volume", "80 TB × 8", "640.000 Gb"), ("Link útil", "500 Mbps × 70%", "0,35 Gbps"), ("Tempo", "640.000 ÷ 0,35", "1,8 milhão de s"), ("Em dias", "1.828.571 ÷ 86.400", "21 dias")], "Se o prazo é de duas semanas, a rede não dá conta. Se é de dois meses, DataSync com limite de banda resolve.")
```
A linha Snow diminuiu nos últimos anos: o Snowcone e o Snowmobile saíram de catálogo, e os aparelhos Snowball deixaram de ser oferecidos a clientes novos. A alternativa atual é levar os dados a um **AWS Data Transfer Terminal**, um local com conexão rápida, ou contratar Direct Connect. Na prova, o raciocínio da conta continua valendo.
Questões escritas antes de novembro de 2025 ainda podem trazer o **Snowball Edge** entre as alternativas. Se a conta mostra que a rede não dá conta no prazo, ele é a resposta esperada.
# Na hora da prova
## Pegadinhas deste tema
- **“Replicação contínua com transformação pesada”** não é trabalho do DMS. Ele entrega no S3 ou no Kinesis, e o Glue ou o Flink transforma.
- **DataSync não é CDC.** Ele compara arquivos, não lê log de banco.
- **SCT não move dados transacionais.** Converte schema e código.
- **“Dados de mercado, do tempo, de terceiros”** é Data Exchange, não AppFlow.
- **“Sem agente instalado”** elimina DataSync para servidor local e aponta para Transfer Family ou AppFlow.
