# Domínio 1
@ 1.1.1 1.1.10 kinesis
Uma rede de postos envia leituras de bombas a cada segundo. Quatro aplicações diferentes precisam ler todos os eventos, com atraso abaixo de 200 ms, sem disputar vazão. Os dados devem poder ser relidos por 3 dias. Qual solução atende?
+ Kinesis Data Streams com retenção de 72 horas e enhanced fan-out para cada consumidor | Cada aplicação tem vazão própria por shard, e a retenção permite reler.
- Data Firehose com quatro destinos | O Firehose entrega em um destino por fluxo e não permite releitura.
- Uma fila SQS FIFO lida pelas quatro aplicações | Cada mensagem seria consumida por uma só.
- Kinesis Data Streams com retenção de 72 horas, consumidores padrão e o dobro de shards para os quatro | Os quatro dividiriam 2 MB/s por shard, com atraso maior.

@ 1.1.2 migracao
Uma empresa precisa trazer contas e oportunidades do Salesforce para o S3 a cada hora, com mascaramento do telefone, sem escrever código. Qual serviço usar?
+ Amazon AppFlow | Tem conector pronto, agenda e mascaramento de campo.
- AWS DataSync | Copia arquivos, não objetos de SaaS.
- AWS DMS | Replica bancos de dados, não o Salesforce.
- Uma Lambda com a API do Salesforce | Funciona, mas exige código.

@ 1.1.5 orquestracao
Um crawler do Glue deve rodar de segunda a sexta às 6h no horário de São Paulo. A empresa tem centenas de agendas parecidas e quer centralizá-las. O que usar?
+ EventBridge Scheduler com o fuso America/Sao_Paulo | Agenda com fuso e chama o Glue direto.
- Uma regra comum do EventBridge, com expressão cron para as 6h | Só trabalha em UTC.
- Um cron em uma instância EC2 | Cria um servidor para manter.
- Um ambiente MWAA | Pesado e caro para só disparar crawlers.

@ 1.1.7 kinesis
Uma Lambda lê um Kinesis Data Streams. Um registro malformado faz o lote falhar, e o processamento daquele shard fica parado por horas. O que configurar para isolar o registro e seguir? (Escolha DUAS.)
+ `BisectBatchOnFunctionError` | Divide o lote até isolar o registro ruim.
+ Número máximo de tentativas com destino de falha | Desiste do registro e guarda a referência dele.
- Enhanced fan-out | Aumenta a vazão de leitura, não trata erro.
- Concorrência reservada | Limita execuções e não destrava o shard.
- Retenção de 365 dias | Dá mais tempo e mantém o bloqueio.

@ 1.1.9 dynamodb
Um processo noturno grava 50 milhões de itens em uma tabela do DynamoDB em modo provisionado e recebe throttling. Durante o dia, o tráfego é baixo e previsível. Qual ajuste equilibra custo e desempenho?
+ Auto scaling agendado, que eleva a capacidade antes da carga e reduz depois | A capacidade já está pronta no horário conhecido.
- Auto scaling padrão, por uso | Leva minutos para reagir a uma carga que começa de repente.
- Provisionar o dia todo a capacidade que a carga noturna exige, com reserva de um ano | Elimina o erro com custo alto o tempo inteiro.
- Um cluster DAX | Atende leitura, não gravação.

@ 1.1.6 orquestracao
Milhares de lojas enviam arquivos pequenos ao S3. Cada arquivo deve disparar três processos diferentes, e um deles só interessa aos arquivos acima de 10 MB. Qual é a forma mais simples?
+ Enviar os eventos do S3 ao EventBridge e criar regras, uma delas com filtro de tamanho | Vários destinos por evento, com filtro por tamanho.
- Três notificações do S3 com o mesmo prefixo | O S3 não aceita regras sobrepostas para o mesmo evento.
- Uma Lambda que chama as outras três | Código extra, e a falha de uma afeta as outras.
- Um crawler a cada hora, que encontra os arquivos novos e depois chama os três processos em ordem | Atrasa e não dispara por arquivo.

@ 1.1.11 fundamentos
Qual desenho garante que todos os dados de 2 anos possam ser recalculados se a regra de negócio mudar?
+ Guardar os dados brutos no S3, em camada que nunca é alterada | Qualquer regra nova pode ser aplicada desde o início.
- Guardar só a camada agregada, com backup diário e cópia em outra região | O detalhe necessário já se perdeu.
- Manter o stream com retenção de 24 horas | Só permite refazer um dia.
- Depender do histórico do sistema de origem | Ele pode apagar ou corrigir os dados sem avisar.

@ 1.1.3 redshift-uso
Arquivos novos chegam a um prefixo do S3 ao longo do dia e devem entrar no Redshift assim que chegarem, sem orquestrador nem Lambda. O que usar?
+ Cópia automática do Redshift (`COPY JOB`) | Vigia o prefixo e carrega cada arquivo novo uma vez.
- Consulta agendada a cada minuto com `COPY` | Precisa controlar o que já foi carregado.
- Spectrum com uma tabela externa | Lê sem carregar para o Redshift.
- Data sharing | Compartilha entre warehouses, não ingere do S3.

@ 1.2.2 glue
Um job do Glue leva 5 horas para ler uma tabela de 800 milhões de linhas de um SQL Server por JDBC. A CPU do banco está em 10%, e só um executor trabalha. O que fazer?
+ Definir `hashfield` e `hashpartitions` na leitura | Abre várias conexões, e cada uma lê uma parte.
- Aumentar o número de workers | Com uma conexão só, os outros continuam parados.
- Trocar o worker por um com mais memória, da família R | O gargalo é o paralelismo da leitura.
- Ativar o bookmark | Ajuda nas próximas cargas, não na leitura completa.

@ 1.2.3 athena
Um analista precisa juntar, uma única vez, uma tabela do S3 com outra de um RDS MySQL pequeno, usando SQL e sem mover dados. O que é mais simples?
+ Consulta federada do Athena com o conector do MySQL | Um só `SELECT` alcança as duas origens.
- Um job do Glue que copia a tabela do MySQL para o S3 antes da consulta | É um pipeline para uma pergunta única.
- Migrar o MySQL com o DMS | Desproporcional.
- Um cluster EMR com Hive | Infraestrutura demais.

@ 1.2.4 glue
Trinta jobs do Glue rodam de madrugada, sem prazo rígido e com repetição automática. Qual mudança reduz o custo com menos esforço?
+ Usar a classe de execução Flex | Usa capacidade ociosa, com preço menor e início variável.
- Migrar os jobs para o EMR com Spot | Pode ser mais barato, com muito mais esforço.
- Reduzir todos para 2 workers | Pode alongar os jobs e não economizar.
- Rodar todos ao mesmo tempo | A cobrança é por DPU-hora, e não muda.

@ 1.2.5 lambda
Um arquivo de 2 MB chega a cada poucos minutos. É preciso validar o cabeçalho, acrescentar uma coluna e gravar de volta em segundos. Qual serviço tem o melhor custo?
+ AWS Lambda | Tarefa curta, por evento, sem cluster.
- AWS Glue com Spark | Mínimo de 1 minuto cobrado e início mais lento para 2 MB.
- Amazon EMR | Muito além da necessidade.
- Amazon Redshift | Não é ferramenta para transformar arquivo avulso.

@ 1.2.6 athena
Uma equipe que só conhece SQL quer converter uma tabela CSV de 300 GB no S3 para Parquet particionado por mês, com 24 meses de dados. Qual é a forma mais simples?
+ `CREATE TABLE AS SELECT` no Athena, com formato e partição | Uma consulta converte e particiona. 24 partições cabem no limite de 100.
- Um job PySpark no EMR | Exige código e cluster.
- `UNLOAD` do Redshift | Os dados não estão no Redshift.
- Um crawler com classificador Parquet, que grava a tabela nova no catálogo | Não converte arquivos.

@ 1.2.7 emr-spark
Um job Spark falha com `OutOfMemory` nos executores durante um `groupBy`. A Spark UI mostra 200 tarefas de shuffle com cerca de 6 GB cada, todas parecidas. O que fazer primeiro?
+ Aumentar o número de partições de shuffle | Com mais partições, cada tarefa recebe menos dados.
- Fazer broadcast da tabela | Não há `JOIN` com tabela pequena.
- Adicionar sal à chave | As tarefas são parecidas, então não há skew.
- Usar `collect()` antes do `groupBy` | Levaria tudo para o driver.

@ 1.2.10 vetores
Um pipeline recebe contratos em PDF digitalizado. É preciso extrair o texto e, depois, classificar o tipo de contrato e devolver JSON. Qual combinação usar?
+ Amazon Textract para o texto e Amazon Bedrock para classificar | O primeiro lê a imagem, e o segundo interpreta.
- Amazon Comprehend para ler o PDF digitalizado e devolver as entidades | Devolve entidades, não o texto do contrato. No reconhecimento de entidades próprias, ele até aceita PDF digitalizado, mas quem extrai o texto é o Textract.
- Amazon Kendra para gerar o JSON | É busca corporativa.
- AWS Glue DataBrew | Prepara dados tabulares.

@ 1.3.1 orquestracao
Uma empresa tem 80 DAGs do Apache Airflow em servidores próprios e quer parar de administrar a infraestrutura, com o mínimo de mudança no código. O que escolher?
+ Amazon MWAA | Roda as mesmas DAGs em um Airflow gerenciado.
- AWS Step Functions | Exigiria reescrever os 80 fluxos.
- Glue Workflows | Só encadeia peças do Glue.
- EventBridge Scheduler | Agenda, sem controlar dependências.

@ 1.3.2 orquestracao
Um fluxo do Step Functions precisa processar 1 milhão de objetos do S3, com uma Lambda por lote, tolerando até 2% de falha. Qual recurso usar?
+ Estado `Map` em modo distribuído, com limite de falha tolerada | Lê a lista do S3 e cria execuções filhas em paralelo.
- Estado `Map` em modo inline | Limitado pelo tamanho da entrada e pela concorrência.
- Estado `Parallel` com um ramo para cada objeto e `Catch` em todos os ramos | Os ramos são fixos na definição.
- Um laço com `Choice` e contador | Sequencial, e estoura o histórico.

@ 1.3.4 lambda
Uma Lambda é chamada por eventos do S3. Quando falha depois das tentativas, a equipe quer guardar o evento com o motivo do erro para reprocessar. O que configurar?
+ Um destino de falha na função, apontando para uma fila SQS | Leva o evento e os detalhes do erro.
- Uma DLQ na fila de origem dos eventos do S3, com `maxReceiveCount` igual a 1 | Não há fila de origem neste caso.
- Um alarme em `Errors` | Avisa, mas não guarda o evento.
- Mais memória na função | Não trata a falha.

@ 1.4.1 emr-spark
Um script Spark aplica uma função Python comum para pôr um texto em maiúsculas em 3 bilhões de linhas, e está lento. Qual mudança tem mais efeito?
+ Trocar a função por `upper()`, do próprio Spark | Evita mandar cada linha para o Python e deixa o otimizador agir.
- Aumentar a memória do driver | O trabalho é feito nos executores.
- Usar `coalesce(1)` | Reduz o paralelismo a um.
- Guardar o DataFrame em cache antes de aplicar a função | Não muda o custo da conversão.

@ 1.4.2 lambda
Uma função chamada por API tem pico às 9h, todos os dias, e os primeiros usuários esperam 6 segundos. Depois disso, a resposta é rápida. O que fazer?
+ Concorrência provisionada, agendada para antes das 9h | Os ambientes já estão prontos quando o pico começa.
- Concorrência reservada | Separa limite, sem aquecer ambientes.
- Aumentar o tempo máximo | Não reduz a espera.
- Colocar a função em uma VPC | Não ajuda na partida.

@ 1.4.7 lambda
Várias execuções de uma Lambda precisam ler pedaços de um mesmo arquivo de referência de 30 GB, atualizado toda semana. O que usar?
+ Um sistema de arquivos EFS montado na função | É compartilhado, persiste e permite ler só um trecho.
- A pasta `/tmp` | Vai até 10 GB e não é compartilhada.
- Uma layer que leva o arquivo dentro do pacote da função | O limite é de 250 MB, somando o código.
- Variáveis de ambiente | Limitadas a 4 KB.

@ 1.4.9 api-iac
Uma equipe quer que cada mudança no código de um job do Glue passe por testes automáticos e só vá para produção depois da aprovação de uma pessoa. Quais serviços formam essa esteira?
+ CodePipeline, com CodeBuild para os testes e uma etapa de aprovação manual | O pipeline liga as etapas e espera a aprovação.
- CloudTrail e Config | Auditam, não implantam.
- Step Functions com um job de teste em produção | Testa no lugar errado.
- Glue Workflows com gatilho por horário | Orquestra dados, não versões de código.

# Domínio 2
@ 2.1.1 dynamodb
Um jogo precisa ler e gravar o perfil de 20 milhões de jogadores pela chave, com resposta de poucos milissegundos e tráfego que varia muito. Qual armazenamento escolher?
+ Amazon DynamoDB em modo sob demanda | Acesso por chave em milissegundos e escala automática.
- Amazon Redshift | Feito para análise, não para acesso por chave.
- Amazon Athena sobre S3 | Segundos por consulta.
- Amazon RDS com uma instância grande | Escala limitada e capacidade fixa.

@ 2.1.1 redshift-arquitetura
Analistas rodam o dia todo consultas com muitos `JOIN` em 40 TB de dados estruturados, para 200 painéis. Qual é a escolha mais adequada?
+ Amazon Redshift provisionado, com nós reservados | Uso constante e consultas complexas.
- Amazon Athena | Cobraria por dado lido em cada uma das milhares de consultas.
- Amazon DynamoDB | Não faz `JOIN`.
- Amazon OpenSearch Service, com a camada UltraWarm para o histórico | Feito para busca e logs.

@ 2.1.3 rds
Uma aplicação financeira usa Redis como **banco principal** e não pode perder dados se um nó falhar. A leitura precisa ser em microssegundos. Qual serviço escolher?
+ Amazon MemoryDB | É compatível com Redis e grava em log durável em várias zonas.
- Amazon ElastiCache | É cache, e pode perder gravações recentes.
- DynamoDB com DAX | Durável, mas com outra API.
- Amazon RDS | Não tem essa latência nem a API do Redis.

@ 2.1.3 rds
Um time antifraude precisa descobrir contas ligadas entre si por telefones e aparelhos em comum, em vários níveis de relação. Qual banco é o mais adequado?
+ Amazon Neptune | Banco de grafos, feito para percorrer relações.
- Amazon DocumentDB | Guarda documentos, e percorrer níveis fica caro.
- Amazon Keyspaces | Acesso por chave, sem relações.
- Amazon Redshift | Exigiria muitos `JOIN` recursivos.

@ 2.1.4 migracao
Um banco PostgreSQL local deve alimentar um data lake com todas as mudanças, inclusive exclusões, em poucos minutos. Qual arquitetura tem menos código?
+ DMS com CDC gravando em Parquet no S3, e um job que aplica as mudanças em Iceberg | O DMS lê o log, inclusive as exclusões.
- Exportação completa diária com `pg_dump` | Um dia de atraso e carga pesada.
- DataSync no diretório do banco | Copiaria arquivos internos, inutilizáveis.
- Uma Lambda que consulta a cada minuto a coluna de atualização e grava no S3 as linhas novas | Não enxerga exclusões.

@ 2.1.6 redshift-uso
No Redshift, um `ALTER TABLE` espera há uma hora, e as consultas novas também param. Como achar e resolver a causa?
+ Consultar `SVV_TRANSACTIONS`, achar a transação aberta e encerrá-la com `PG_TERMINATE_BACKEND` | Uma transação esquecida segura o bloqueio.
- Reiniciar o cluster | Resolve derrubando todo mundo.
- Rodar `VACUUM` | Não libera bloqueio.
- Ativar concurrency scaling na fila, para as consultas paradas irem a outro cluster enquanto o comando termina | O problema é bloqueio, não fila.

@ 2.1.7 iceberg
Spark, Athena e Redshift precisam trabalhar sobre a mesma tabela do S3, com transações e mudança de schema, sem que a equipe cuide de compactação. Qual solução atende?
+ Amazon S3 Tables, com Apache Iceberg | Formato aberto, com manutenção automática.
- Parquet com partições no estilo Hive | Sem transações nem atualização por linha.
- Tabelas nativas do Redshift | O Spark e o Athena não leem direto o armazenamento interno.
- Arquivos CSV com versionamento do S3 | Versiona objetos, não tabelas.

@ 2.2.3 glue
Depois de uma mudança na origem, um crawler passou a criar 365 tabelas, uma por dia, no lugar de uma tabela particionada. Qual é a causa mais provável?
+ Os arquivos dos dias têm schemas diferentes demais | O crawler só agrupa pastas com schema compatível.
- O crawler não tem permissão de leitura na chave KMS do bucket | Falharia, sem criar tabelas.
- Falta o índice de partição | Afeta velocidade, não o agrupamento.
- O bookmark está desligado | Vale para jobs, não para crawlers.

@ 2.2.4 athena
Um job grava uma partição nova por dia no S3, mas os dados só aparecem no Athena depois que alguém roda o crawler. Qual é a forma mais direta de resolver?
+ Fazer o próprio job registrar a partição no catálogo ao gravar | O dado aparece no mesmo instante, sem etapa extra.
- Rodar o crawler a cada 5 minutos | Custa mais e ainda atrasa.
- Recriar a tabela todo dia | Desnecessário.
- Aumentar o tempo limite da consulta | A partição continua desconhecida.

@ 2.3.1 redshift-uso
Dados do Redshift com mais de 2 anos são pouco usados, mas precisam continuar consultáveis junto com os atuais. Como reduzir o custo?
+ `UNLOAD` para Parquet no S3, apagar do Redshift e consultar por tabela externa em uma view | O histórico fica barato e aparece na mesma view.
- Fazer snapshot e apagar do cluster | Não daria para consultar sem restaurar.
- Aumentar a compressão | Ajuda um pouco e mantém os dados no warehouse.
- `UNLOAD` para o S3, com lifecycle imediato para Glacier Deep Archive, e restauração dos arquivos a cada consulta | Levaria horas para restaurar antes de consultar.

@ 2.3.2 s3
Um bucket tem 500 milhões de objetos de 20 KB. Uma regra de lifecycle para Standard-IA foi criada, e nada mudou de classe. Por quê?
+ Objetos com menos de 128 KB não são movidos por padrão | O custo de mover passaria da economia.
- O bucket tem versionamento | Não impede a transição.
- Standard-IA não aceita objetos cifrados com chave do KMS | Aceita.
- A regra só vale para objetos novos | Vale para os existentes também.

@ 2.3.4 s3
Um bucket com versionamento custa três vezes mais que o tamanho dos dados atuais. Os usuários sobrescrevem os mesmos arquivos todos os dias. Só as versões dos últimos 30 dias interessam. O que fazer?
+ Regra de lifecycle com `NoncurrentVersionExpiration` de 30 dias | Apaga só as versões antigas.
- Suspender o versionamento | Não apaga as versões que já existem.
- Regra de expiração de 30 dias para todos os objetos | Apagaria também os atuais.
- Mudar para One Zone-IA | Mantém as versões e reduz a proteção.

@ 2.3.6 s3
Uma empresa precisa replicar objetos novos do S3 para outra região, com SLA mensal de 99,9% em até 15 minutos e métricas de atraso. O que configurar?
+ Replicação entre regiões com S3 Replication Time Control | O compromisso mensal é de 99,9%. A AWS também divulga a referência operacional de 99,99%.
- `aws s3 sync` agendado | Sem garantia nem métrica.
- Replicação na mesma região | Não sai da região.
- AWS Backup diário com cópia para um cofre em outra região | Atraso de até um dia.

@ 2.4.1 redshift-arquitetura
Uma dimensão de 2 mil linhas, que quase não muda, participa de todos os `JOIN` no Redshift. Qual estilo de distribuição usar?
+ `ALL` | Uma cópia em cada nó evita mover dados, com custo mínimo.
- `EVEN` | Obriga a enviar linhas em cada `JOIN`.
- `KEY` pela cidade | Não é a coluna do `JOIN` e teria skew.
- Tabela temporária recriada a cada consulta | Trabalho repetido sem ganho.

@ 2.4.2 iceberg
Uma fonte passou a enviar duas colunas novas e a renomear uma. A tabela é Iceberg e tem 5 TB. O que é necessário para que ela acompanhe a mudança sem perder os valores já gravados?
+ Alterar o schema da tabela, sem regravar os dados | O Iceberg rastreia colunas por identificador.
- Regravar toda a tabela | Só seria preciso sem um formato com evolução de schema.
- Criar outra tabela e unir com `UNION` | Complexidade desnecessária.
- Rodar um crawler para recriar a tabela | Arrisca perder metadados e não traz ganho.

@ 2.4.3 migracao
Na avaliação de uma migração de Oracle para Aurora PostgreSQL, o relatório aponta 40 procedimentos que não podem ser convertidos sozinhos. O que isso significa?
+ Eles precisam ser reescritos à mão, e o restante é convertido pela ferramenta | O relatório separa o automático do manual.
- A migração é impossível | Procedimentos podem ser reescritos.
- O DMS vai convertê-los durante o CDC | O CDC copia dados, não código.
- Basta escolher uma instância maior do DMS e ativar a validação de dados nesses procedimentos | Não muda a conversão de código.

@ 2.4.5 athena
Uma tabela é sempre filtrada por data e por `cliente_id`, que tem 3 milhões de valores. Qual organização no S3 é a melhor?
+ Partição por data e bucketing por `cliente_id` | Poucas pastas por data e arquivos separados por hash do cliente.
- Partição por data e, dentro dela, por `cliente_id` | Milhões de pastas com arquivos minúsculos.
- Partição só por `cliente_id` | O mesmo problema, sem o filtro de data.
- Um arquivo único por ano | Cada consulta leria o ano inteiro.

# Domínio 3
@ 3.1.1 orquestracao
Um fluxo do Step Functions falhou na sexta de oito etapas, por uma permissão que já foi corrigida. As cinco primeiras levaram 3 horas. Como continuar sem repeti-las?
+ Usar o redrive da execução | Retoma a partir da etapa que falhou.
- Iniciar uma execução nova | Repetiria as 3 horas.
- Editar a definição e apagar as cinco primeiras etapas | Arriscado, e muda o fluxo de todos.
- Aumentar o `MaxAttempts` da etapa | Vale só para as próximas execuções.

@ 3.1.2 orquestracao
Em um ambiente MWAA, uma DAG nova não aparece na tela. O arquivo está na pasta certa do bucket. Onde olhar primeiro?
+ Nos logs do processador de DAGs, no CloudWatch | Um erro de importação impede a DAG de aparecer.
- Nos logs dos workers, que executam as tarefas da DAG | A DAG nem chegou a ser executada.
- No CloudTrail | Registra chamadas da AWS, não erros de Python.
- Nas métricas do S3 | O arquivo já está lá.

@ 3.1.3 athena
Uma aplicação em Python chama `start_query_execution` do Athena e lê o resultado na linha seguinte, mas recebe erro. Por quê?
+ A chamada é assíncrona, e a consulta ainda não terminou | É preciso verificar o estado antes de ler.
- O Athena não aceita chamadas pelo SDK | Aceita.
- Falta abrir uma conexão JDBC | O SDK não usa JDBC.
- O resultado só sai em Parquet | O padrão é CSV, e o formato não causa esse erro.

@ 3.1.6 glue
Analistas sem conhecimento de programação precisam limpar planilhas no S3, ver a distribuição dos valores e repetir os mesmos passos todo mês. O que usar?
+ AWS Glue DataBrew, com uma receita e um job agendado | Visual, com perfil dos dados e passos reaproveitáveis.
- Notebook Jupyter no SageMaker, agendado para rodar todo mês | Exige programação.
- Amazon EMR Studio | Também exige código.
- AWS Glue com script PySpark | O mesmo problema.

@ 3.2.1 msk-flink
Um painel do Amazon Quick deve mostrar a cada gerente só as lojas da sua região, com um único painel para todos. O que configurar?
+ Segurança por linha, com um conjunto de regras por usuário ou grupo | Cada pessoa vê as próprias linhas no mesmo painel.
- Um painel por região | Multiplica a manutenção.
- Um filtro no painel, em que cada gerente escolhe a própria região ao abrir | Ele poderia escolher outra região.
- Segurança por coluna | Esconde colunas, não linhas.

@ 3.2.4 3.2.2 athena
Antes de publicar uma tabela, um cientista quer explorar nulos, valores extremos e gráficos com PySpark, sem criar cluster. O que usar?
+ Notebook do Athena com Apache Spark | Sessão sem servidor, com gráficos.
- Editor de SQL do Athena | Não roda PySpark.
- EMR em EC2 | Exige cluster.
- Uma Lambda com pandas | Limitada e sem interação.

@ 3.2.3 redshift-uso
A mesma agregação de vendas por mês roda centenas de vezes por hora no Redshift, sobre uma tabela que recebe cargas a cada 15 minutos. Qual recurso reduz mais o trabalho?
+ View materializada com atualização automática | Guarda o resultado e recalcula só o que mudou, quando possível.
- View comum | Refaz a agregação a cada chamada.
- Cache de resultado, sem mudar nada | Deixa de valer a cada carga.
- Mais nós no cluster | Repete o mesmo trabalho, mais caro.

@ 3.2.5 diagnostico
Um serviço serverless cobra US$ 3 por hora de uso. O equivalente provisionado custa US$ 2 por hora ligada e precisa ficar ligado 24 horas por dia. Há 10 horas diárias de uso. Considerando só computação, qual custa menos?
- Provisionado: US$ 20 por dia, contra US$ 30 | Conta só as horas de uso, mas ele fica ligado o dia todo.
- Não dá para saber sem o volume de dados | O enunciado dá preço por hora, o que basta.
- Custam o mesmo | Empatariam com 16 horas de uso por dia.
+ Serverless: US$ 30 por dia, contra US$ 48 | 10 × 3 = 30. O provisionado cobra as 24 horas, 24 × 2 = 48.

@ 3.3.2 logs
Um pipeline às vezes para sem registrar erro: simplesmente não chegam dados. Qual alarme detecta isso?
+ Um alarme na contagem de registros, que trata dados ausentes como violação | Dispara quando a métrica some ou fica abaixo do mínimo.
- Um alarme na métrica de erros, que dispara com qualquer valor acima de zero em 5 minutos | Sem execução, não há erro.
- Um alarme de custo | Reage dias depois.
- Um filtro que procura “ERROR” | Não há mensagem para achar.

@ 3.3.4 redshift-arquitetura
Usuários do Redshift reclamam de lentidão às 10h. `SYS_QUERY_HISTORY` mostra consultas com 40 segundos na fila e 3 de execução. Qual é a primeira medida?
+ Ativar concurrency scaling na fila | O tempo está na espera, não na execução.
- Mudar a DISTKEY das tabelas mais consultadas | Reduz a execução, que já é rápida.
- Rodar `VACUUM` às 10h | Aumenta a disputa no pior horário.
- Criar mais sort keys | Também atua na execução.

@ 3.3.6 glue
Um job do Glue em VPC falha na gravação com “Could not find S3 endpoint or NAT gateway for subnetId”. O que resolve com menor custo?
+ Criar um endpoint gateway do S3 e associá-lo à tabela de rotas da sub-rede | Dá o caminho ao S3, sem cobrança adicional.
- Criar um NAT gateway | Resolve, com custo por hora e por GB.
- Tirar a criptografia do bucket | O erro é de rota.
- Trocar o papel do job | O erro não é de permissão.

@ 3.3.8 logs
Uma empresa guarda 18 meses de logs no S3 em JSON e precisa consultá-los com SQL algumas vezes por mês. Qual opção é a mais barata?
+ Athena, com os logs em Parquet e partição por data | Paga só pelo que cada consulta lê.
- OpenSearch Service com todos os 18 meses na camada quente | Cluster ligado o mês inteiro.
- CloudWatch Logs Insights | Exigiria manter 18 meses no CloudWatch.
- Um cluster EMR permanente | Custo fixo para uso raro.

@ 3.4.1 glue
Um arquivo veio com 2 mil linhas. A média dos últimos dias é de 900 mil. O pipeline carregou assim mesmo. Qual regra do Glue Data Quality teria barrado?
+ Uma regra dinâmica em `RowCount`, comparada com a média das últimas execuções | Detecta queda anormal de volume.
- `IsComplete` e `IsUnique` na chave primária, com parada do job em qualquer falha das duas regras | As 2 mil linhas podem estar completas.
- `IsUnique` na chave | Também podem ser únicas.
- `ColumnValues` na data | Os valores podem ser válidos.

@ 3.4.4 fundamentos
Um modelo precisa de uma amostra de 1% de transações, e só 0,02% delas são fraude. A amostra deve conter fraudes em proporção fiel. Qual técnica usar?
+ Amostragem estratificada pela marcação de fraude | Garante que o grupo raro apareça na proporção certa.
- Aleatória simples | Pode trazer poucas fraudes, ou nenhuma.
- As primeiras linhas da tabela | Enviesada pela ordem.
- Sistemática, uma a cada 100 | Não garante o grupo raro.

# Domínio 4
@ 4.1.1 rede
Uma aplicação em um grupo `sg-app` não conecta ao Redshift, que está em `sg-dw`, na mesma VPC. O erro é de tempo esgotado. Qual regra criar?
+ Entrada em `sg-dw`, porta 5439, com origem `sg-app` | Libera só a aplicação, na porta do Redshift.
- Entrada em `sg-app`, porta 5439, com origem `sg-dw` | O sentido está invertido.
- Entrada em `sg-dw`, todas as portas, com origem `0.0.0.0/0` | Funciona e abre demais.
- Saída em `sg-dw`, porta 5439 | O grupo tem estado, e a resposta já passa.

@ 4.1.2 4.1.4 seguranca
Um script em uma instância EC2 usa chaves de acesso gravadas em um arquivo. A auditoria pediu a remoção. Qual é a forma correta?
+ Associar à instância um papel IAM com as permissões necessárias | Entrega credenciais temporárias, trocadas sozinhas.
- Guardar as chaves em variáveis de ambiente, fora do código do script | Continuam fixas e expostas.
- Guardar as chaves em um bucket cifrado | Precisaria de credencial para ler.
- Trocar as chaves todo mês, à mão | Reduz o risco e mantém o problema.

@ 4.1.7 governanca
No SageMaker Unified Studio, uma área quer que só alguns gestores possam criar projetos dentro dela. Onde definir isso?
+ Em uma política de autorização da unidade de domínio | Ela controla quem cria projetos naquela área.
- Na política do bucket do S3 que guarda os dados da área | Controla objetos.
- No Glue Data Catalog | Guarda metadados técnicos.
- Em um grupo de parâmetros do Redshift | Configura o banco.

@ 4.2.1 seguranca
Um analista precisa ler só a pasta `ouro/` de um bucket. Alguém sugeriu a política `AmazonS3ReadOnlyAccess`. Qual é a melhor opção?
+ Uma política própria, com `s3:GetObject` em `ouro/*` e `s3:ListBucket` limitado a esse prefixo | Dá o mínimo necessário.
- A política `AmazonS3ReadOnlyAccess` | Abre a leitura de todos os buckets.
- A política `AmazonS3FullAccess` com uma SCP | Amplia e depois tenta cortar para a conta toda.
- Uma política própria com `s3:*` em `ouro/*`, e uma condição que só aceita conexões cifradas por TLS | Permite apagar e gravar.

@ 4.2.3 redshift-uso
No Redshift, um papel recebeu `SELECT` em todas as tabelas do schema `ouro`. Tabelas criadas depois dão erro de permissão. O que faltou?
+ `ALTER DEFAULT PRIVILEGES` para o schema | Define a permissão das tabelas futuras.
- `GRANT USAGE` no schema | Sem isso, nem as tabelas antigas funcionariam.
- Reiniciar a sessão | Não concede nada.
- Tornar o papel superusuário | Excessivo.

@ 4.2.5 seguranca
Uma empresa tem 100 projetos e cria outros toda semana. Cada pessoa só deve acessar recursos do próprio projeto, sem mudar políticas a cada projeto novo. Qual modelo usar?
+ ABAC, comparando a etiqueta da pessoa com a do recurso | Uma política serve a todos os projetos.
- RBAC, com um papel por projeto | Cria papéis toda semana.
- Um usuário IAM compartilhado por projeto | Perde a identificação da pessoa.
- Uma lista de ARNs em uma política só | Muda a cada recurso.

@ 4.3.1 redshift-uso
Atendentes devem ver só os quatro últimos dígitos do cartão em uma tabela do Redshift. Auditores veem o número completo. Não pode haver cópia da tabela. O que usar?
+ Mascaramento dinâmico de dados, com política por papel | A mesma coluna aparece diferente para cada papel.
- Duas tabelas, uma mascarada | Cria uma cópia.
- Criptografia da coluna com KMS | Os atendentes não veriam dígito nenhum.
- Segurança por linha, com uma política ligada ao papel dos atendentes | Esconde linhas inteiras.

@ 4.3.3 seguranca
Um snapshot do RDS cifrado com uma chave própria precisa ser restaurado em outra conta. Quais passos são necessários? (Escolha DUAS.)
+ Permitir que a outra conta use a chave, na política da chave | Sem isso, ela não decifra o snapshot.
+ Compartilhar o snapshot com a outra conta | Ela copia com a própria chave e restaura. Desde dezembro de 2026, também pode restaurar direto, sem a cópia.
- Tornar o snapshot público | Snapshot cifrado não pode ser público, e seria inseguro.
- Enviar o material da chave por e-mail | A chave KMS não é exportada.
- Trocar para a chave `aws/rds` antes de compartilhar | Essa chave não pode ser compartilhada.

@ 4.4.1 logs
A auditoria exige registro de toda leitura de objetos em um bucket específico. A trilha atual não mostra essas leituras. O que fazer?
+ Ativar eventos de dados do S3 na trilha, só para esse bucket | `GetObject` é evento de dados, desligado por padrão.
- Consultar o histórico de eventos | Só tem eventos de gerenciamento.
- Ativar métricas de requisição do S3 no CloudWatch, com filtro pelo prefixo | Contam, sem identificar quem leu.
- Ativar o S3 Inventory | Lista objetos, não acessos.

@ 4.4.2 logs
Logs de 300 funções Lambda são raramente lidos, só em investigações, e não têm alarmes. O custo de ingestão no CloudWatch é alto. Qual mudança reduz o custo com pouco esforço?
+ Enviar a novos grupos de log na classe Essentials (antes, Infrequent Access), com retenção definida | Preço de ingestão menor, e ainda permite consultas.
- Desligar os logs | Impede a investigação.
- Reduzir a retenção de todos os grupos atuais para 7 dias e exportar cada grupo para o S3 uma vez por semana | Corta o armazenamento, não a ingestão.
- Ativar filtros de métrica em todos | Não reduz custo, e nem existe nessa classe.

@ 4.5.1 governanca
Duas empresas querem medir quantos clientes têm em comum, sem que uma veja a lista da outra. Qual serviço atende?
+ AWS Clean Rooms | Permite análise conjunta com regras que limitam a saída.
- Data sharing do Redshift | Mostraria as linhas.
- AWS Data Exchange | Entrega os dados ao assinante.
- URL pré-assinada do S3 | Entrega o arquivo inteiro.

@ 4.5.2 lake-formation
O Macie encontrou dados pessoais em colunas identificáveis de arquivos do S3. No Lake Formation, os analistas só podem ler colunas classificadas como públicas e não têm acesso direto ao S3. Como restringir automaticamente as colunas identificadas?
+ Acionar uma função pelo EventBridge para localizar as colunas no catálogo e mudar sua LF-Tag | A permissão existente depende da classificação pública. Confirme o mapeamento do achado para a coluna e teste o acesso.
- O CloudTrail identifica os dados pessoais | Registra chamadas, não conteúdo.
- O Lake Formation varre o conteúdo dos arquivos novos, reconhece dados pessoais e retira as concessões | Controla acesso, não procura dados pessoais.
- O Macie bloqueia o acesso sozinho | Ele só aponta.
