# Escolher
## A origem decide o serviço {1.1.2 2.1.4}
| Origem | Serviço | Observação |
| Banco de dados, com a aplicação no ar | AWS DMS | Carga completa mais CDC |
| Arquivos em servidor local (NFS, SMB) | AWS DataSync | Agente local, agendamento e verificação de integridade |
| Parceiro que envia por SFTP, FTPS ou AS2 | AWS Transfer Family | Entrega direto no S3 ou no EFS |
| Salesforce, SAP, Zendesk, Google Analytics | Amazon AppFlow | Sem código, por agenda ou evento |
| Dezenas de TB com rede lenta | Família AWS Snow | Dispositivo físico; confira a disponibilidade atual |
| Dados prontos de terceiros | AWS Data Exchange | Assinatura, entrega no S3, Redshift ou API. Não aceita assinantes novos após 15/01/2027 e encerra em 28/02/2028, mas continua no guia |
| Inventário de servidores e dependências | Application Discovery Service | Planeja a migração. Fechado para novos clientes desde 07/11/2025. Para novos projetos, avalie AWS Transform |
| Servidores inteiros | Application Migration Service | Replica máquinas para o EC2. Hoje se chama AWS Transform MGN |
## Três serviços de arquivo que se confundem {2.1.4 1.1.2}
A diferença está em onde o arquivo fica depois.
```desenho
lados(("DataSync copia", "move", ft([("Servidor", "=arquivo", ""), ("S3", "+cópia", "")]) + texto("Levar 50 TB do servidor de arquivos para o S3 toda noite.")), ("Storage Gateway substitui", "store", ft([("Servidor", "~só_cache", ""), ("S3", "+arquivo", "")]) + texto("A aplicação antiga continua gravando em uma pasta de rede.")), ("Transfer Family recebe", "gov", ft([("Parceiro", "=arquivo", ""), ("S3", "+arquivo", "")]) + texto("O fornecedor envia por SFTP, como sempre fez.")))
```
# Bancos de dados
## As peças de uma tarefa do DMS {1.1.1 1.1.2 2.1.4}
```desenho
fluxo({"o": (0, 0, "db", "Origem", "Oracle, com log ligado", "n"), "e": (1, 0, "tag", "Endpoint", "endereço e senha", "gov"), "i": (2, 0, "srv", "Instância", "roda as tarefas", "move"), "d": (3, 0, "tag", "Endpoint", "destino", "gov"), "s": (4, 0, "db", "Destino", "Aurora, S3, Redshift", "store")}, ["o>e", "e>i", "i>d", "d>s"], "A instância fica na VPC e precisa alcançar os dois lados. Um dos lados tem de estar na AWS.")
```
- **Tipos de tarefa:** só carga completa, só CDC, ou carga completa mais CDC. O último é o padrão para migrar com parada mínima.
- **CDC** lê o log do banco. Na origem, é preciso ligar o log: `binlog` em formato ROW no MySQL, replicação lógica no PostgreSQL, log suplementar no Oracle.
- **Conversão de schema:** quando os bancos são diferentes (Oracle para PostgreSQL), use o **DMS Schema Conversion** ou a ferramenta SCT. Entre bancos iguais, não precisa.
- **Validação de dados** compara origem e destino linha a linha.
- **DMS Serverless** dispensa escolher o tamanho da instância.
| Peça | O que decide |
| Instância de replicação | Memória e disco. O CDC guarda na memória as transações abertas e derrama para o disco. Com **Multi-AZ**, uma cópia em outra zona assume se ela cair |
| Regras de seleção | Quais schemas e tabelas entram, com filtro por coluna |
| Regras de transformação | Renomear, trocar maiúsculas, acrescentar coluna |
| Tabela de controle | Onde ele anota a posição, para retomar depois de uma parada |
Os destinos mais cobrados: RDS e Aurora, Redshift (passa pelo S3 antes), S3 em CSV ou Parquet, Kinesis, MSK, DynamoDB e OpenSearch. Mandar o CDC para o **Kinesis** permite que vários consumidores reajam à mesma mudança.
## O que o DMS leva, e o que ele deixa para trás {2.4.3 2.1.4}
```desenho
grade(["Na origem existe", "DMS", "Conversão de schema"], [["Tabelas e chaves primárias", "+leva", "+converte"], ["As linhas", "+leva", "-não"], ["Índices secundários", "-não", "+converte"], ["Procedimentos, gatilhos e visões", "-não", "!converte, com revisão"]], "Por isso migrar de Oracle para PostgreSQL pede os dois.")
```
| Caso | Schema | Dados |
| PostgreSQL para Aurora PostgreSQL | Ferramenta do próprio banco, ou migração homogênea do DMS | DMS com CDC, ou réplica lógica |
| Oracle para Aurora PostgreSQL | DMS Schema Conversion, ou SCT | DMS com CDC |
| Teradata para Redshift | SCT, com agentes de extração | Agentes da SCT, via S3 |
| SQL Server para Aurora, sem reescrever a aplicação | Babelfish, que entende o dialeto do SQL Server | DMS |
O relatório de avaliação da conversão mostra o que será convertido sozinho e o que exige trabalho manual.
## Uma virada sem parar a loja {1.3.2 2.3.6}
```desenho
linha([("Dia 1", "Estrutura no destino", "só tabelas e chaves primárias", "n"), ("Dias 1 a 3", "Carga completa", "a loja continua vendendo na origem", "move"), ("Dias 3 a 5", "O CDC alcança", "aplica o que mudou, e o atraso cai para perto de zero", "move"), ("Dia 5, de madrugada", "A virada", "gravação parada por alguns minutos", "bad"), ("Dias 5 a 12", "Caminho de volta", "a replicação roda no sentido contrário", "store")])
```
1. Converta o schema e crie no destino só as tabelas e as chaves primárias.
2. Rode a **carga completa**, com índices secundários e gatilhos desligados no destino.
3. Deixe o **CDC** aplicar o que mudou durante a carga.
4. Crie os índices e espere o atraso (`CDCLatencyTarget`) chegar perto de zero.
5. Valide contagem e conteúdo, com a validação do DMS.
6. Pare a gravação na origem por alguns minutos, espere o resto chegar e aponte a aplicação para o novo banco.
7. Se puder, mantenha a replicação no sentido contrário por alguns dias, para ter volta.
## O que costuma travar uma tarefa do DMS {1.3.2 3.3.6}
O CDC lê o log do banco. Se o banco apagar o log antes, não há de onde continuar:
```desenho
linha([("Sexta, 18h", "A tarefa do DMS para", "ela leu o log até aqui", "bad"), ("Sábado, 18h", "O banco apaga o log", "a retenção era de 24 horas", "bad"), ("Segunda, 9h", "Alguém religa a tarefa", "as mudanças do fim de semana sumiram", "bad"), ("Conserto", "Carga completa de novo", "e retenção maior antes de recomeçar", "store")])
```
| Problema | O que fazer |
| Tabela enorme demora dias | Carga paralela por partição ou por faixa de chave |
| Colunas com textos ou imagens grandes (LOB) | Modo LOB limitado, com o tamanho máximo real. O modo completo é bem mais lento |
| Tabela sem chave primária | Crie uma. Sem ela, `UPDATE` e `DELETE` ficam lentos ou falham |
| Atraso do CDC só cresce | Instância maior, menos tabelas por tarefa, índice no destino |
| O log da origem foi apagado | Aumente a retenção do log antes de começar |
## DMS para o S3: os ajustes que importam {1.2.6 1.1.3}
Um arquivo de mudanças, com e sem a coluna de hora. Qual é o estado atual da Ana?
```desenho
lados(("Sem TimestampColumnName", "bad", grade(["Op", "id", "uf"], [["U", "1", "!MG"], ["U", "1", "!SP"]], "", True, True) + texto("Não dá para saber qual veio por último.")), ("Com TimestampColumnName", "store", grade(["Op", "id", "uf", "ts_cdc"], [["U", "1", "~MG", "~10:02"], ["U", "1", "+SP", "+10:07"]], "", True, True) + texto("Vale a de 10:07.")))
```
| Ajuste | Efeito |
| `DataFormat=parquet` | Grava em Parquet no lugar de CSV |
| `TimestampColumnName` | Acrescenta a hora da mudança. Sem ela, não dá para ordenar |
| `DatePartitionEnabled=true` | Separa em pastas por data |
| `CdcMinFileSize` e `CdcMaxBatchInterval` | Junta mudanças antes de gravar, para evitar arquivos minúsculos |
| `IncludeOpForFullLoad` | Marca também a carga completa com `I` |
Depois, um job do Glue aplica tudo na tabela Iceberg com `MERGE`, olhando só a última mudança de cada `id`. O código rodado está na aba Exemplos.
## Zero-ETL ou DMS? {2.1.5 1.2.3}
| | Zero-ETL | DMS |
| Origens | Aurora, RDS, DynamoDB, sistemas como SAP e Salesforce e, só para o Redshift, bancos próprios Oracle, SQL Server, MySQL e PostgreSQL | Dezenas de bancos, na nuvem ou fora |
| Destinos | Redshift e o lakehouse do SageMaker, que inclui S3 e S3 Tables | Muitos |
| Você opera | Nada | Tarefa, tamanho, monitoramento |
| Transforma no caminho | Só seleção de tabelas | Regras simples |
| Sinal | “Quase em tempo real, com o menor esforço” | “Banco local”, “Oracle”, “migrar” |
# Arquivos e grandes volumes
## DataSync: o que a questão cobra {1.1.2 2.1.4 4.3.4}
```desenho
fita([("1ª noite", "!a.csv !b.csv !c.csv", "copia os três"), ("2ª noite", "~a.csv !b.csv ~c.csv !d.csv", "b mudou, e d é novo")], "Em laranja, o que viaja. O resto já está no destino.")
```
- Precisa de **agente** quando a origem é um servidor seu, fora da AWS. Entre serviços da AWS, não precisa.
- Confere a integridade e preserva metadados e permissões.
- Aceita **limite de banda**, para não ocupar o link no horário comercial.
- Fala com NFS, SMB, HDFS, S3, EFS, FSx e armazenamento de outras nuvens.
- O tráfego vai cifrado por TLS e pode usar Direct Connect ou VPN, com endpoint de VPC.
Para um script ocasional, `aws s3 sync` resolve. O DataSync ganha quando há volume, agenda, verificação e relatório.
## Transfer Family por dentro {2.1.4 4.1.4 1.1.6}
```desenho
fluxo({"p": (0, 0, "user", "Parceiro", "envia por SFTP", "n"), "t": (1, 0, "srv", "Transfer Family", "servidor gerenciado", "move"), "s": (2, 0, "balde", "S3 ou EFS", "guarda o arquivo", "store"), "w": (3, 0, "eng", "Fluxo gerenciado", "decifra PGP, etiqueta", "proc")}, ["p>t", "t>s", "s>w|chegou"], "O fluxo começa sozinho quando o upload termina.")
```
- **Login:** por chave SSH guardada no serviço, pelo Active Directory ou por um provedor próprio, com Lambda.
- **Conectores SFTP:** fazem o inverso e buscam arquivos no servidor do parceiro.
- **Segurança:** o endpoint pode ficar dentro da VPC, com security group que aceita só os **IPs do parceiro**.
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
