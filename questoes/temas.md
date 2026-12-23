# fundamentos
@ 1.2.9 2.1.1
Uma seguradora vai guardar 50 TB de fotos de sinistros, laudos em PDF e planilhas, e ainda não sabe que análises fará. Qual característica do dado mais pesa na escolha do armazenamento, e qual é a escolha?
+ A variedade: um data lake no S3, com o schema definido na leitura | Guarda qualquer formato e deixa a estrutura para depois.
- A velocidade: um stream do Kinesis Data Streams, com retenção longa | Não há urgência no enunciado, e o stream não é arquivo.
- O volume: um cluster do Redshift com armazenamento gerenciado | Warehouse pede tabela, e foto não é tabela.
- A variedade: um banco relacional com uma coluna binária para cada arquivo | Caro e lento para 50 TB de arquivos.

@ 1.4.11
Um orquestrador precisa representar etapas que dependem umas das outras, garantir que cada uma só rode depois das anteriores e impedir dependência circular. Qual estrutura de dados descreve isso?
+ Um grafo dirigido acíclico (DAG) | As setas representam dependências. A ausência de ciclos permite ordenar as etapas de modo que cada uma venha depois das suas dependências.
- Uma tabela hash, com o nome da etapa como chave de busca | Acha uma etapa depressa, sem dizer a ordem.
- Uma árvore B balanceada, ordenada pelo horário de início | Serve para busca e faixa, como em índices.
- Uma fila em que a primeira etapa a entrar é a primeira a sair | Só descreve uma sequência única, sem ramos.

@ 2.4.5 1.2.6
No S3, um job Spark com 50 executores precisa ler três arquivos CSV de 15 GB cada, compactados com gzip. Só três tarefas trabalham na leitura. Qual mudança melhora mais o paralelismo?
+ Gravar em Parquet com Snappy, em arquivos de 128 a 512 MB | O Parquet se divide por grupos de linhas, então vários executores leem o mesmo arquivo.
- Trocar o gzip por um nível de compressão maior, para ler menos dados | Continua sendo um CSV em gzip, que não se divide.
- Dobrar o número de executores | Os atuais já estão parados. Falta trabalho dividido, não máquina.
- Aumentar a memória de cada executor | O problema é a quantidade de tarefas, não a memória.

@ 2.4.2 2.4.1
Um varejista quer que o relatório de vendas por estado mostre cada venda no estado em que o cliente morava na data da compra, mesmo que ele tenha se mudado depois. Como a dimensão de clientes deve ser mantida?
+ Com uma nova linha por mudança, datas de validade e chave substituta | É a SCD tipo 2: a venda aponta para a versão válida naquele dia.
- Sobrescrevendo o estado a cada mudança | É a SCD tipo 1. As vendas antigas mudariam de estado.
- Com uma coluna para o estado atual e outra para o anterior, sem novas linhas | É a SCD tipo 3. Guarda só uma mudança e não diz quando ocorreu.
- Com uma cópia diária da tabela de vendas | Multiplica o armazenamento e não resolve a dimensão.

@ 1.1.3 2.4.2
Um job noturno extrai de um MySQL as linhas com `atualizado_em` maior que o da última carga. Os analistas notaram que pedidos excluídos na origem continuam no data lake. Qual solução corrige isso?
+ Usar CDC a partir do log do banco | O log registra também as exclusões, que nenhuma consulta à tabela consegue ver.
- Rodar o mesmo job a cada hora | Linha excluída não aparece na consulta, em horário nenhum.
- Recuar a marca de tempo em um dia | Resolve registro atrasado, não exclusão.
- Remover duplicatas no destino | Não há duplicata. Há linha que deveria ter sumido.

# s3
@ 2.3.2 2.3.3
Relatórios são lidos todos os dias no primeiro mês. Depois, quase nunca, mas quando alguém precisa, o arquivo tem de abrir na hora. Após 5 anos, devem ser apagados. Qual configuração tem o menor custo?
+ Lifecycle para Glacier Instant Retrieval aos 30 dias e expiração aos 5 anos | Acesso em milissegundos com preço de arquivo, e exclusão automática.
- Lifecycle para Glacier Deep Archive aos 30 dias e expiração aos 5 anos | É mais barato, mas leva horas para restaurar.
- Lifecycle para Standard-IA aos 30 dias, sem expiração | Custa mais que o Glacier Instant e não apaga.
- Intelligent-Tiering, com exclusão manual aos 5 anos | O padrão de acesso é conhecido, e a exclusão manual dá trabalho.

@ 4.3.2 1.2.4
Um job lê milhões de objetos cifrados com SSE-KMS e chave gerenciada pelo cliente. O custo do KMS ficou alto, e às vezes há throttling. A chave própria é exigência da auditoria. O que fazer?
+ Ativar S3 Bucket Key para novas gravações e aplicar a opção aos objetos existentes | O padrão do bucket vale para novos objetos. Para o acervo, use atualização de criptografia compatível ou cópia.
- Trocar para SSE-S3 | Tira a chave própria, que é obrigatória.
- Trocar para SSE-C | A chave sai do KMS, e a opção vem desligada em buckets novos.
- Pedir aumento de limite do KMS | Acaba com o throttling, mas não com o custo.

@ 2.3.5
Uma norma exige que arquivos de transações não possam ser apagados nem alterados por 7 anos, por ninguém, nem pelo administrador da conta. Qual recurso atende?
+ S3 Object Lock em modo compliance, com retenção de 7 anos | Nem o usuário raiz consegue remover antes do prazo.
- S3 Object Lock em modo governance, com retenção de 7 anos | Quem tem uma permissão especial consegue contornar.
- Versionamento com MFA Delete | Dificulta, mas quem tem o dispositivo ainda apaga.
- Política de bucket que nega `s3:DeleteObject` | Um administrador pode mudar a política.

# iceberg
@ 2.1.7 3.2.3
Uma tabela de clientes no S3, consultada pelo Athena, precisa receber atualizações e exclusões de linhas todos os dias. Hoje a equipe regrava a partição inteira. Qual solução exige menos esforço?
+ Converter a tabela para Apache Iceberg e usar `MERGE` no Athena | Dá transações e mudança por linha, sem cluster.
- Carregar a tabela no Redshift e apagar a do S3 | Muda toda a arquitetura para resolver uma tabela.
- Usar uma Lambda que reescreve os arquivos Parquet | É código próprio para algo que o formato já faz.
- Criar uma tabela no DynamoDB e consultar por federação | Serve para busca por chave, não para análise.

@ 2.1.7 3.3.6
Uma tabela Iceberg em um bucket comum recebe dados a cada minuto. As consultas no Athena ficaram lentas, e o espaço cresce mais que os dados. A tabela está no Glue Data Catalog. O que resolve com o menor esforço contínuo?
+ Ligar no catálogo os otimizadores de compactação, retenção de snapshots e órfãos | São gerenciados e rodam sozinhos.
- Criar um job do Glue que reescreve a tabela toda noite e apaga os arquivos antigos do bucket | Funciona, mas é um job a manter.
- Aumentar o intervalo de consulta dos analistas | Não trata arquivos pequenos nem snapshots.
- Trocar Parquet por ORC | O problema é a quantidade de arquivos, não o formato.

@ 2.3.5 2.1.7
Para atender a um pedido de exclusão da LGPD, um engenheiro rodou `DELETE` em uma tabela Iceberg no Athena. A auditoria ainda encontrou os dados nos arquivos do S3. Por quê?
+ O Athena registra as posições excluídas e pode continuar lendo o arquivo original | O snapshot atual pode usar arquivos de exclusão. Verifique a reescrita dos arquivos afetados e a retenção dos snapshots antigos.
- O `DELETE` não funciona em tabelas Iceberg | Funciona, com mudança por linha.
- Faltou rodar `MSCK REPAIR TABLE` | Serve para partições no estilo Hive, não para isso.
- O S3 leva até 24 horas para refletir a exclusão em todas as zonas de disponibilidade | O S3 é consistente na hora.

# dynamodb
@ 1.1.9 3.3.4
Uma tabela do DynamoDB tem 20.000 WCU provisionadas e usa 4.000. Mesmo assim, gravações falham com throttling. A chave de partição é a data do evento. Qual é a causa e o conserto?
+ Partição quente: usar uma chave com muitos valores, ou acrescentar um sufixo à data | Todos os eventos do dia vão para a mesma partição, que tem teto de 1.000 WCU.
- Capacidade baixa: dobrar as WCU | Sobra capacidade na tabela. O teto é da partição.
- Leitura demais: criar um cluster DAX na mesma VPC, para atender às consultas repetidas em memória | O DAX acelera leitura, e a falha é na gravação.
- Itens grandes: comprimir os atributos | Diminui o consumo, mas a concentração continua.

@ 2.1.5 2.1.4
Analistas precisam consultar com SQL o conteúdo completo de uma tabela do DynamoDB de 3 TB, uma vez por semana. A aplicação não pode ser afetada. Qual é a opção de menor impacto e custo?
+ Exportar para o S3 e consultar com o Athena | A exportação usa o backup contínuo e não consome a capacidade da tabela.
- Fazer `Scan` paralelo com uma Lambda | Consome a capacidade que a aplicação usa.
- Criar um GSI para os analistas | Não permite SQL analítico e dobra o custo de gravação.
- Usar consulta federada do Athena direto na tabela | Faz `Scan` de 3 TB na tabela em produção.

@ 2.3.4 1.1.1
A aplicação já rejeita sessões após 24 horas. A tabela do DynamoDB fica em uma região. Os itens vencidos podem ser removidos nos dias seguintes, sem consumir capacidade de gravação da tabela. É preciso arquivá-los no S3 ao serem removidos. O que configurar? (Escolha DUAS.)
- Criar uma regra de lifecycle no S3 | Não age sobre itens do DynamoDB.
- Agendar uma Lambda que busca e apaga itens vencidos, com `Scan` e `BatchWriteItem` | Gasta capacidade de leitura e de gravação.
+ Ativar o TTL com o vencimento em segundos desde 1970, em atributo numérico | A remoção é assíncrona e não consome capacidade de gravação na tabela de origem.
+ Usar DynamoDB Streams com imagem anterior e uma Lambda para arquivar as remoções do TTL | A imagem anterior contém os dados do item e o evento identifica a exclusão pelo serviço.
- Guardar o vencimento como texto no formato ISO | O TTL só aceita número, em segundos.

# rds
@ 1.1.9 2.1.2
Uma API com Lambda grava em um Aurora PostgreSQL. Em picos, o banco recusa conexões, embora a CPU esteja baixa. Qual solução exige menos mudança?
+ Colocar o RDS Proxy entre a Lambda e o banco | Reaproveita conexões e muda só o endereço.
- Aumentar a classe da instância, para ganhar mais conexões | Aumenta o limite, mas o padrão de conexão continua ruim.
- Migrar para o DynamoDB | Exige reescrever o modelo e a aplicação.
- Criar réplicas de leitura | As gravações continuam indo para o principal.

@ 2.1.2
Todo dia, às 9h, um relatório pesado deixa lento o RDS MySQL que atende a loja. Os dados do relatório podem ter alguns minutos de atraso. O que fazer?
+ Criar uma réplica de leitura e apontar o relatório para ela | Tira a carga do principal, com atraso pequeno.
- Ativar Multi-AZ com uma reserva | A reserva não aceita leitura.
- Aumentar o armazenamento para ganhar IOPS | Trata o sintoma e mantém a disputa.
- Rodar o relatório em uma transação serializável, para isolar as leituras | Aumenta os bloqueios e piora a lentidão.

@ 4.3.2 2.3.6
Um RDS PostgreSQL foi criado sem criptografia. Agora ela é obrigatória. Qual é o procedimento correto?
+ Criar um snapshot, copiá-lo com uma chave KMS e restaurar um novo banco | Não dá para cifrar a instância existente, então nasce outra já cifrada. Desde dezembro de 2026, a chave também pode ser informada direto na restauração, sem a cópia.
- Ligar a criptografia nas configurações da instância, durante a janela de manutenção | Uma instância existente não pode ser alterada para ligar a criptografia.
- Exportar as tabelas para um bucket do S3 com SSE-KMS | Cifra a cópia exportada. O banco em uso continua aberto.
- Ativar `rds.force_ssl` | Cifra o tráfego, não o armazenamento.

# redshift-arquitetura
@ 2.4.1 3.3.4
No Redshift, uma fato de 5 bilhões de linhas faz `JOIN` com uma dimensão de 200 milhões pela coluna `cliente_id`. O `EXPLAIN` mostra `DS_BCAST_INNER`. O que reduz a movimentação de dados?
+ Usar `cliente_id` como DISTKEY nas duas tabelas | As linhas que se juntam ficam no mesmo slice.
- Usar `DISTSTYLE ALL` na fato | Copiaria 5 bilhões de linhas em cada nó.
- Usar `DISTSTYLE EVEN` nas duas | Espalha sem critério e obriga a mover.
- Criar sort key em `cliente_id` só na dimensão, que é a tabela menor | Ajuda a filtrar, mas não evita o envio.

@ 3.2.5 2.1.1
Uma equipe pequena roda relatórios no Redshift por duas horas pela manhã. No resto do dia, nada. Ela não quer administrar cluster. Qual opção tem o melhor custo?
+ Redshift Serverless, com limite máximo de RPU | Cobra pelo uso e fica sem custo de computação parado.
- Cluster RA3 com nós reservados por 3 anos | Reserva compensa com uso constante.
- Cluster RA3 sob demanda, ligado o dia inteiro | Paga 22 horas sem uso.
- Cluster com concurrency scaling | Resolve pico de usuários, não ociosidade.

@ 2.4.5 3.3.4
Quase todas as consultas de uma tabela de eventos no Redshift filtram os últimos 7 dias, mas leem a tabela inteira. Qual mudança ajuda mais?
+ Definir a data do evento como primeira coluna da sort key | O mapa de zonas pula os blocos fora do período.
- Definir a data do evento como DISTKEY, para juntar cada dia no mesmo slice | Concentra os dias recentes em poucos slices.
- Criar uma chave primária na data | O Redshift não usa chave primária como índice.
- Aumentar o número de nós | Lê a tabela inteira mais rápido, e mais caro.

# redshift-uso
@ 2.3.1 1.1.2
Uma carga diária insere 80 milhões de linhas no Redshift com `INSERT`, uma a uma, e leva horas. Os dados já estão no S3, em um único CSV. O que acelera mais?
+ Dividir em vários arquivos compactados e usar um só `COPY` | Cada slice carrega a sua parte em paralelo.
- Rodar vários `COPY` ao mesmo tempo, um por arquivo, na mesma tabela | Carga na mesma tabela entra em fila.
- Aumentar a memória da fila de WLM | O gargalo é a inserção linha a linha.
- Usar a Data API para enviar os `INSERT` | Muda o canal, não o método.

@ 4.5.1 4.5.7
A área financeira, em outra conta AWS, precisa consultar tabelas atualizadas do Redshift de vendas, sem cópia e sem usar a computação de vendas. Qual recurso atende?
+ Data sharing do Redshift entre contas | O consumidor lê ao vivo e usa a própria computação.
- `UNLOAD` diário para um bucket compartilhado | Cria cópia e fica defasado.
- Usuário de banco para a área financeira | Usaria a computação de vendas.
- Consulta federada do Redshift | Serve para RDS e Aurora, não para outro Redshift.

@ 2.1.5 1.2.3
Uma consulta no Redshift precisa juntar a fato local com uma tabela pequena de um Aurora PostgreSQL, sempre com o valor do instante. O que usar?
+ Consulta federada | Lê o Aurora ao vivo, dentro do mesmo SQL.
- Redshift Spectrum | Lê arquivos no S3, não bancos.
- DMS com carga completa diária | Traria dados de ontem.
- View materializada sobre a fato | Não alcança o Aurora.

# vetores
@ 2.1.8 2.1.3
Uma busca semântica no Aurora PostgreSQL recebe documentos novos o tempo todo e exige baixa latência com alta precisão. Há memória de sobra. Qual índice do pgvector usar?
+ HNSW | Aceita inclusão contínua e tem a melhor relação entre precisão e velocidade.
- IVFFlat | Perde qualidade conforme chegam dados novos e pede recriação.
- Árvore B | Não serve para semelhança entre vetores.
- GIN | Serve para texto e JSON, não para distância.

@ 1.2.10 1.2.4
Uma empresa quer classificar 4 milhões de comentários com um modelo do Bedrock. O resultado pode sair no dia seguinte. Qual abordagem custa menos?
+ Inferência em lote do Bedrock, com entrada e saída no S3 | É assíncrona e tem preço menor que a chamada individual.
- Uma Lambda por comentário, com chamada sob demanda ao modelo | Paga preço cheio e esbarra no limite por minuto.
- Capacidade provisionada do Bedrock por um mês | Compensa com uso constante, não com uma carga única.
- Treinar um modelo próprio no SageMaker | Custo e prazo muito maiores para uma tarefa simples.

@ 2.4.6 1.2.10
Um assistente interno precisa responder com base em manuais que mudam toda semana e citar a fonte. Qual solução exige menos esforço?
+ Base de conhecimento do Bedrock ligada ao bucket dos manuais | Faz pedaços, vetores, busca e citação, e sincroniza as mudanças.
- Ajuste fino do modelo toda semana | Caro, demorado e não cita a fonte.
- Enviar todos os manuais em cada pergunta, dentro do próprio prompt | Encarece cada chamada e pode não caber no contexto.
- Busca por palavra no Athena | Não acha texto com o mesmo sentido e outras palavras.

# migracao
@ 2.1.4 2.4.3
Uma empresa vai migrar um Oracle local para Aurora PostgreSQL, com parada de poucos minutos. Quais passos são necessários? (Escolha DUAS.)
+ Converter o schema com o DMS Schema Conversion | Os dois bancos são diferentes, então tabelas e código precisam de conversão.
+ Usar uma tarefa do DMS com carga completa e CDC | Copia tudo e acompanha as mudanças até a virada.
- Copiar os arquivos do banco com o DataSync | Move arquivos, não converte banco.
- Restaurar um backup do Oracle no Aurora | Os formatos são incompatíveis.
- Criar uma réplica de leitura entre Oracle e Aurora | Só existe entre motores compatíveis.

@ 1.1.2 2.1.4
Um servidor de arquivos NFS local tem 40 TB. É preciso levar tudo ao S3 e, depois, copiar toda noite só o que mudou, com verificação de integridade e limite de banda. Qual serviço usar?
+ AWS DataSync | Tem agente para NFS, cópia incremental, verificação e limite de banda.
- AWS DMS | É para bancos de dados.
- AWS Transfer Family | Recebe arquivos por SFTP. Alguém teria de enviar.
- Amazon AppFlow | Integra aplicações SaaS.

@ 2.1.4 1.1.2
Cem fornecedores enviam arquivos por SFTP para um servidor próprio, que vive caindo. Eles não vão mudar a forma de envio. Os arquivos devem chegar ao S3. O que fazer com o menor esforço?
+ AWS Transfer Family com o S3 como destino | Mantém o SFTP e dispensa o servidor.
- EC2 com SFTP em duas zonas, sincronizando com o S3 | Continua sendo servidor para cuidar.
- URLs pré-assinadas para cada fornecedor | Obriga os fornecedores a mudar.
- Agente do DataSync em cada fornecedor | Exige instalação em cem empresas.

# lambda
@ 1.4.2 1.1.9
Uma função que grava em um banco antigo só pode ter 20 execuções ao mesmo tempo. Outras funções da conta não devem ser afetadas. O que configurar?
+ Concorrência reservada de 20 na função | Limita a função e separa essa fatia da conta.
- Concorrência provisionada de 20 | Deixa ambientes prontos, mas não limita a 20.
- Memória mínima, para ela rodar mais devagar | Não controla quantas rodam juntas.
- Tempo máximo de 20 segundos | Limita a duração, não a quantidade.

@ 1.3.2 3.1.8
Uma Lambda lê lotes de 100 mensagens de uma fila SQS padrão. Uma falha faz o lote inteiro voltar. Como repetir apenas as mensagens com erro mantendo o tamanho do lote?
- Capturar o erro, escrever no log e devolver sucesso, para a fila não repetir o lote inteiro | As mensagens com falha se perdem.
+ Ativar `ReportBatchItemFailures` e devolver em `batchItemFailures` os IDs das mensagens com erro | A Lambda remove as mensagens processadas com sucesso. As que falharam voltam a ficar visíveis.
- Reduzir o lote para 1 | Isola cada mensagem, mas altera o tamanho do lote e aumenta o número de chamadas.
- Aumentar o tempo de visibilidade | Adia a repetição, não evita.

@ 1.2.1 1.2.4
Um processamento de imagens médicas dura 3 horas por arquivo, roda em container, tolera interrupção e chega em lotes de centenas. Qual opção tem o menor custo com pouca operação?
+ AWS Batch com instâncias Spot e novas tentativas configuradas | A fila absorve os lotes e as tentativas permitem recuperar jobs interrompidos.
- Lambda com 10 GB de memória | O tempo máximo é de minutos, não de horas.
- Serviço do ECS no Fargate sempre ligado | Paga parado entre os lotes.
- Cluster EKS com nós sob demanda | Mais operação e mais custo para um job em lote.

# glue
@ 1.2.7 1.1.3
Um job do Glue lê uma pasta do S3 todo dia, com bookmark ligado, mas processa todos os arquivos sempre. Qual é a causa mais provável?
+ O script não define `transformation_ctx` ou não chama `job.commit()` | Sem isso, o Glue não registra a posição.
- O crawler não rodou antes do job, e o catálogo ainda aponta para as partições antigas | Atualiza o catálogo, não controla o bookmark.
- Os arquivos estão em Parquet | O bookmark funciona com Parquet.
- O job usa poucos workers | Capacidade não muda o que é lido.

@ 3.4.1 3.4.2
Um pipeline do Glue deve impedir que linhas sem CPF cheguem à camada prata, mantendo as linhas boas e guardando as ruins para análise. O que usar com menos código?
+ Normalizar vazios e espaços para nulo e separar os resultados por linha com `IsComplete` no Glue Data Quality | A regra detecta nulos. A normalização impede que texto em branco passe e o job encaminha as linhas ruins à quarentena.
- Crawler com classificador próprio | Descobre schema, não valida linha.
- Macie no bucket | Encontra dado pessoal. Aqui, o problema é a falta dele.
- Uma consulta diária no Athena que conta os nulos da camada prata e avisa a equipe por e-mail no SNS | Detecta depois, sem impedir.

@ 1.2.7 3.3.6
Um job do Glue com milhões de arquivos JSON de 5 KB falha com falta de memória no driver. Qual ajuste resolve com a menor mudança?
+ Ativar `groupFiles` e definir `groupSize` na leitura | Junta muitos arquivos em cada tarefa, e o driver acompanha menos itens.
- Acrescentar workers | O driver é um só, e mais executores não aliviam a lista.
- Trocar o job de Spark por um Python shell, que lê um arquivo por vez | Perde o paralelismo em um volume grande.
- Aumentar o tempo limite do job | Ele morre por memória, não por tempo.

# athena
@ 1.2.4 3.1.7
Uma tabela de 8 TB em CSV é consultada no Athena sempre por data e com 4 das 60 colunas. Qual mudança reduz mais o custo por consulta? (Escolha DUAS.)
+ Converter para Parquet | Lê só as 4 colunas.
+ Particionar pela data | Lê só os dias pedidos.
- Acrescentar `LIMIT 1000` às consultas | Não reduz de forma confiável o que é lido.
- Criar uma view com as 4 colunas | A view não guarda dados, e o CSV continua lido por inteiro.
- Aumentar a capacidade do workgroup | Muda a velocidade, não os dados lidos.

@ 3.3.4 1.2.4
Uma tabela do Athena tem partições por hora nos últimos 5 anos. As consultas demoram para começar, mesmo lendo poucos dados. O nome das pastas segue sempre o mesmo padrão. O que fazer?
+ Ativar a projeção de partições | O Athena calcula os caminhos, sem perguntar ao catálogo.
- Rodar `MSCK REPAIR TABLE` antes de cada consulta | Fica ainda mais lento com tantas partições.
- Rodar um crawler a cada hora | Registra partições, e a busca no catálogo continua lenta.
- Remover as partições | Cada consulta leria os 5 anos.

@ 1.2.4 4.3.2
Cada equipe deve ter um limite de dados lidos por consulta no Athena, com resultados em pastas separadas e criptografia obrigatória. Como implementar?
+ Um workgroup por equipe, com limite por consulta e configurações impostas | O workgroup controla limite, local e criptografia do resultado.
- Uma política IAM por equipe, com uma condição que limita os bytes lidos por consulta | O IAM não limita volume lido.
- Uma conta AWS por equipe | Separa, mas com muito mais esforço.
- Um alarme de custo no AWS Budgets | Avisa depois, sem impedir.

# lake-formation
@ 4.2.4 4.2.5
Analistas de cada estado só podem ver as linhas do próprio estado em uma tabela do data lake, consultada pelo Athena. Ninguém deve criar cópias. O que usar?
+ Filtros de dados do Lake Formation, por linha | A regra é aplicada na consulta, sobre a mesma tabela.
- Política de bucket por prefixo | O S3 não enxerga linhas.
- Uma view por estado, com permissão no bucket para todos | Quem lê o bucket lê tudo.
- Uma tabela por estado, gerada pelo Glue | São cópias, que o enunciado proíbe.

@ 4.2.4
Depois de configurar o Lake Formation, todos os usuários continuam vendo todas as tabelas. As concessões estão corretas. Qual é a causa mais provável?
+ A permissão para `IAMAllowedPrincipals` ainda existe nas tabelas | Ela mantém o controle antigo, só por IAM.
- O CloudTrail está desligado | Registra acessos, não concede.
- As tabelas estão em Parquet | O formato não interfere.
- Falta criptografia com KMS no bucket, e o Lake Formation exige chave própria | Também não muda quem vê as tabelas.

@ 4.2.5 4.5.7
Um data lake tem 900 tabelas, 60 equipes e tabelas novas toda semana. Qual forma de conceder acesso no Lake Formation dá menos trabalho ao longo do tempo?
+ LF-Tags nas tabelas e colunas, com concessões por etiqueta | Tabela nova com a etiqueta certa já nasce com o acesso certo.
- Concessão por recurso nomeado, para cada equipe, em cada tabela | Cresce para dezenas de milhares de concessões.
- Um papel IAM por tabela | Igualmente inviável, e sem controle de coluna.
- Um bucket por equipe | Obriga a copiar dados.

# emr-spark
@ 1.2.4 3.3.6
Um cluster EMR sempre ligado roda um job Spark de 2 horas por noite. Entrada e saída ficam no HDFS. Como reduzir o custo sem trocar o Spark? (Escolha DUAS.)
+ Guardar os dados no S3 | Permite desligar o cluster sem perder nada.
+ Criar um cluster que termina ao fim do job | Paga 2 horas em vez de 24.
- Usar Spot no nó primário e nos nós core | Uma interrupção derruba o cluster ou perde dados.
- Aumentar a replicação do HDFS | Gasta mais disco.
- Trocar a família por instâncias maiores, para o job acabar antes | Continua ligado o dia inteiro.

@ 3.4.5 1.4.1
Em um `JOIN` no Spark, uma tarefa leva 50 minutos, e as outras 199, dois minutos. Uma tabela tem 2 bilhões de linhas, e a outra, 40 mil. Qual é a melhor primeira ação?
+ Fazer broadcast da tabela pequena | Evita o shuffle, e com ele o desequilíbrio.
- Dobrar os executores | A tarefa lenta continua em um só.
- Aumentar as partições de shuffle de 200 para 2.000 | A mesma chave cai sempre na mesma partição.
- Adicionar sal às duas tabelas | Funciona, mas é mais complexo e desnecessário aqui.

@ 1.2.5 3.2.5
Uma empresa tem centenas de scripts Hive e Spark rodando em Hadoop local e quer levá-los à AWS com o mínimo de mudança no código, sem dimensionar clusters. Qual serviço usar?
+ Amazon EMR Serverless | Roda Spark e Hive e dimensiona sozinho.
- AWS Glue | Exigiria adaptar os scripts Hive.
- Amazon Athena | Não executa scripts Spark em produção dessa forma.
- EMR em EC2 com tamanho fixo | Mantém o trabalho de dimensionar.

# kinesis
@ 1.1.9 3.3.4
Um stream com 10 shards recebe 3 MB/s, bem abaixo do limite, mas alguns `PutRecords` falham com `ProvisionedThroughputExceededException`. A chave de partição é o código do país, e 80% dos eventos são do Brasil. O que fazer?
+ Usar uma chave com mais valores, como o ID do dispositivo | Espalha os eventos por todos os shards.
- Dobrar o número de shards, para que cada um receba menos dados | O Brasil continuaria em um shard só.
- Ativar enhanced fan-out | Melhora a leitura, não a gravação.
- Aumentar a retenção | Não tem relação com vazão.

@ 1.1.1 1.2.6
Eventos JSON devem chegar ao S3 em Parquet, com poucos minutos de atraso, sem gerenciar servidores nem escrever consumidor. O que usar?
+ Amazon Data Firehose com conversão de formato e schema do Glue | Recebe, junta, converte e grava.
- Kinesis Data Streams com KCL em EC2 | Exige consumidor e servidor.
- MSK com MSK Connect | Mais peças para operar.
- SQS com Lambda gravando no S3 um arquivo Parquet para cada mensagem recebida | Cria milhões de arquivos pequenos.

@ 1.1.11
Um consumidor gravou valores errados durante 3 dias. O erro foi corrigido no código, e os eventos precisam ser processados de novo. O stream tem retenção de 7 dias. Como fazer?
+ Iniciar o consumidor com `AT_TIMESTAMP`, no começo do erro | Relê a partir daquele instante, dentro da retenção.
- Iniciar com `LATEST` | Lê só o que chegar agora.
- Pedir ao Firehose que reenvie ao stream os registros dos últimos 3 dias | Ele não guarda histórico.
- Dividir os shards | Muda a vazão, não a posição de leitura.

# msk-flink
@ 1.1.1 2.1.1
Uma empresa tem dezenas de aplicações que usam clientes Apache Kafka. Ela quer ir para a AWS sem alterar o código e sem administrar brokers. O que escolher?
+ Amazon MSK | É Kafka de verdade, gerenciado.
- Kinesis Data Streams | Tem outra API e exigiria reescrever.
- Kafka em instâncias EC2 | Mantém a administração.
- Amazon SQS | É fila, sem replay nem API do Kafka.

@ 1.1.12 1.2.5
É preciso detectar clientes com mais de 5 compras em uma janela deslizante de 10 minutos, com resposta em menos de 1 segundo, aceitando eventos atrasados. Qual serviço é o mais adequado?
+ Managed Service for Apache Flink | Mantém estado, tem janelas e marca d’água.
- Firehose com Lambda de transformação | Trabalha por lote, sem estado entre eles.
- Athena com consulta a cada minuto | Alto atraso, e relê dados.
- Glue em lote, agendado | Roda de minutos em minutos, no mínimo.

@ 3.2.1 1.2.4
Um painel do Amazon Quick consulta o Athena a cada abertura. Com 300 usuários, ficou lento e caro. Os dados mudam uma vez por dia. O que fazer?
+ Importar o conjunto de dados para o SPICE, com atualização diária | Os acessos passam a ler da memória.
- Aumentar o limite do workgroup | Permite gastar mais.
- Criar uma view no Athena | Não guarda resultado.
- Dar a cada usuário o próprio painel | Multiplica as consultas.

# orquestracao
@ 1.3.1 3.1.1
Um fluxo diário chama uma Lambda, espera um job do Glue terminar, confere a qualidade e avisa em caso de falha. A equipe quer pouca operação e vê valor em um desenho do fluxo. O que usar?
+ Step Functions Standard, com `.sync` no job do Glue e `Catch` para o aviso | Serverless, visual e espera o job.
- Step Functions Express | Roda por até 5 minutos, pouco para um job do Glue.
- MWAA | Funciona, com um ambiente para manter e pagar.
- Uma Lambda que inicia o job do Glue, espera em um laço até ele terminar e manda o aviso | Paga a espera e pode estourar o tempo.

@ 1.1.6 3.1.9
Um job do Glue deve começar sempre que um arquivo maior que zero chegar à pasta `pedidos/`. Hoje uma Lambda só existe para isso. Como simplificar?
+ Eventos do S3 no EventBridge, com filtro por prefixo e tamanho, iniciando um workflow do Glue | Elimina a Lambda e filtra pelo tamanho.
- Agendar o job a cada 5 minutos | Roda sem necessidade e atrasa.
- Notificação do S3 direto para o Glue | Os destinos diretos são Lambda, SQS e SNS.
- Um crawler por evento, que chama o job | O crawler só cataloga. Iniciar o job exigiria um gatilho à parte, e o crawler não filtra por tamanho.

@ 1.3.4 1.1.10
Cada pedido novo deve ser processado por três sistemas independentes. Se um deles cair, não pode perder mensagens nem atrasar os outros. Qual arquitetura usar?
+ Um tópico SNS que publica em três filas SQS | Cada sistema tem a própria fila, que guarda enquanto ele está fora.
- Uma fila SQS lida pelos três | Cada mensagem iria para um só.
- Um tópico SNS que chama os três por HTTP | Depois das tentativas, a mensagem se perde.
- Uma Lambda que chama os três em sequência | A falha de um atrasa os demais.

# seguranca
@ 4.3.3 4.1.5
Um papel da conta B precisa ler objetos da conta A, cifrados com SSE-KMS. A política do bucket e a do papel já permitem `s3:GetObject`, mas o erro é `AccessDenied`. A chave é a `aws/s3`. O que falta?
+ Recriptografar os objetos com uma chave gerenciada pelo cliente e autorizar `kms:Decrypt` na chave e no papel | A chave `aws/s3` não pode ser compartilhada. Mudar só o padrão do bucket deixa os objetos antigos com a chave original.
- Liberar a conta B na política da chave `aws/s3` e acrescentar `kms:Decrypt` ao papel, mantendo a mesma chave nos objetos | Essa política não pode ser editada.
- Tornar o bucket público para a conta B | O bloqueio está na chave, e isso abriria o bucket.
- Copiar a chave para a conta B | Uma chave KMS não sai da conta nem da região.

@ 4.1.3 4.2.2
Uma aplicação busca a credencial atual do Aurora no Secrets Manager a cada nova conexão. A equipe precisa trocá-la a cada 30 dias mantendo um usuário válido durante a troca. Há permissão para criar um segundo usuário equivalente. O que configurar?
- Variável de ambiente cifrada na Lambda | Exige nova implantação a cada troca.
+ Rotação automática com usuários alternados | A rotação troca a senha de um usuário por vez. A aplicação deve ler tanto o nome quanto a senha atuais.
- Um arquivo cifrado no S3 | Sem rotação, e com código próprio.
- Parameter Store com `SecureString` | Guarda, mas não gira sozinho.

@ 4.5.2
É preciso descobrir quais arquivos de um bucket de 200 TB têm CPF e número de cartão. O que usar com o menor esforço?
+ Amazon Macie | Varre o S3 com identificadores prontos.
- AWS Config | Avalia configuração, não conteúdo.
- Um job do Glue com expressões regulares | Funciona, com código e custo maiores.
- CloudTrail com eventos de dados | Mostra quem leu, não o que há dentro.

# rede
@ 4.1.5 1.2.4
Jobs do Glue em sub-rede privada gravam 50 TB por mês no S3 da mesma região, e a conta do NAT gateway disparou. Qual é a solução mais barata?
+ Criar um endpoint de gateway para o S3 | Não cobra por hora nem por GB e tira o tráfego do NAT.
- Criar um endpoint de interface para o S3 | Funciona, mas cobra por hora e por GB.
- Mover os jobs para a sub-rede pública | Piora a segurança, e o Glue não recebe IP público.
- Um NAT gateway por zona | Melhora a disponibilidade e aumenta o custo.

@ 4.1.1 1.2.2
Um job do Glue não conecta a um RDS em sub-rede privada. O erro cita que um security group precisa abrir todas as portas de entrada. O que fazer?
+ Criar no grupo do Glue uma regra de entrada para todas as portas TCP, com o próprio grupo como origem | Os componentes do job conversam entre si por ela.
- Abrir todas as portas de entrada do grupo do RDS para `0.0.0.0/0`, já que o Glue não tem IP fixo conhecido | Expõe o banco e não trata a causa.
- Tornar o RDS público | Desnecessário e inseguro.
- Aumentar o número de workers | O erro é de rede.

@ 1.1.8 4.1.5
Uma API de parceiro só aceita chamadas de IPs cadastrados. A Lambda que a consome precisa sair sempre pelo mesmo endereço. Como fazer?
+ Colocar a Lambda em sub-rede privada, com saída por NAT gateway com Elastic IP | O endereço de saída fica fixo.
- Cadastrar no parceiro a faixa de IPs públicos da região, que a AWS divulga em um arquivo JSON | É enorme, muda e inclui outros clientes.
- Associar um Elastic IP direto à função | Uma função comum, chamada por evento, não aceita. Desde novembro de 2026, só as novas web functions e MicroVMs têm IP fixo sem NAT.
- Usar um endpoint de interface | Serve para serviços ligados por PrivateLink, não para a internet.

# logs
@ 4.4.3 3.3.5
A empresa já usa o CloudTrail Lake. A auditoria quer saber, com SQL, quem mudou políticas do IAM em 12 contas nos últimos 3 anos. Qual é o caminho com menos trabalho?
+ Consultar o repositório de eventos da organização no CloudTrail Lake | Reúne as contas, guarda por anos e aceita SQL.
- Baixar o histórico de eventos de cada conta e juntar os arquivos em uma planilha | O histórico só guarda 90 dias.
- Criar um alarme do CloudWatch para cada ação do IAM, em todas as contas | Vale daqui para a frente, não para o passado.
- Consultar o AWS Config de cada conta, uma por uma, pela linha do tempo | Mostra o estado dos recursos, e não é a fonte de quem chamou.

@ 4.4.5 3.3.8
Uma plataforma gera 15 TB de logs de aplicação por dia. Toda noite, é preciso juntar esses logs com outras bases e calcular indicadores, com código Spark que já existe. Qual integração usar?
+ Logs entregues no S3 e processados com Spark no Amazon EMR | É o caminho para grande volume com processamento pesado.
- CloudWatch Logs Insights, com uma consulta agendada para cada grupo de logs | Cobra por GB lido e não faz essa junção.
- OpenSearch Service, com todos os logs na camada quente e painéis prontos | Ótimo para busca, caro e limitado para junções desse porte.
- Uma Lambda que lê cada arquivo do dia e soma os indicadores em memória | Não comporta 15 TB nem o código Spark.

@ 4.4.1 3.3.5
Uma tabela do Glue Data Catalog foi apagada ontem. Como descobrir quem fez isso?
+ Procurar o evento `DeleteTable` no CloudTrail | Registra a chamada, a identidade, a hora e o IP.
- Ver as métricas e os logs do Glue no CloudWatch, no horário de ontem | Mostram desempenho, não autoria.
- Consultar o AWS Config | Mostra a mudança de configuração, não é a fonte principal de quem fez.
- Ler os logs do último crawler | Só servem se ele tiver apagado.

@ 3.3.3 3.3.7
Um job grava “ERRO” no CloudWatch Logs quando falha em parte dos registros, mas termina com sucesso. A equipe quer um e-mail quando houver mais de 10 erros em 5 minutos. O que fazer com menos código?
+ Filtro de métrica no grupo de logs, alarme e tópico SNS | Transforma o texto em número e avisa.
- Lambda agendada que lê os logs a cada 5 minutos | Código desnecessário.
- Exportar os logs para o S3 e consultar no Athena a cada 5 minutos | Atraso de horas.
- CloudTrail com evento de dados | Não registra o texto da aplicação.

@ 4.5.4 4.4.1
A equipe de segurança precisa saber quais buckets estão sem criptografia padrão própria, em todas as contas, e desde quando. Qual serviço responde?
+ AWS Config, com agregador de contas | Guarda o histórico da configuração e avalia regras.
- CloudTrail | Mostra chamadas, não o estado atual.
- Amazon Macie | Olha o conteúdo dos objetos.
- Trusted Advisor, com as verificações de segurança | Dá recomendações, sem linha do tempo por recurso.

# api-iac
@ 1.4.4
Um commit com erro já foi enviado ao ramo principal do Git e usado por outras pessoas. Como desfazer a mudança sem reescrever o histórico do time?
+ Com `git revert`, que cria um commit novo com a mudança inversa | O histórico continua igual para todos, e o erro sai.
- Com `git reset --hard` para o commit anterior, seguido de `git push --force` | Reescreve o histórico e quebra a cópia dos colegas.
- Apagando o repositório e enviando de novo a versão boa | Perde todo o histórico.
- Com `git stash` no ramo principal, para guardar a mudança | Guarda o que ainda não virou commit.

@ 1.4.3 1.4.1
Uma equipe que só conhece SQL precisa criar transformações sobre dados que já estão no Redshift, com lógica condicional e vários comandos em sequência. Qual opção aproveita o que ela sabe?
+ Procedimentos armazenados no Redshift, em PL/pgSQL | Ficam no banco, com SQL, condição e laço.
- Um job do Glue em Scala, que lê o Redshift por JDBC e grava o resultado de volta | Exige outra linguagem e move dados sem necessidade.
- Funções Python (UDF) dentro do Redshift, uma para cada etapa | Foram encerradas em junho de 2026.
- Um cluster EMR com scripts em R, disparado toda noite | Outra linguagem e mais infraestrutura.

@ 1.4.6 1.4.8
Uma equipe quer definir funções Lambda, uma API e uma tabela do DynamoDB em um modelo curto e testar a função no próprio computador antes de publicar. O que usar?
+ AWS SAM | Sintaxe curta e `sam local invoke`.
- CloudFormation puro | Define tudo, mas é mais longo e não executa localmente.
- Console da AWS com exportação | Não é repetível.
- AWS Config | Audita, não cria.

@ 1.2.8 3.1.5
Uma API deve devolver um relatório que leva 4 minutos para ser gerado no Athena. As chamadas estão falhando com tempo esgotado no API Gateway. Qual desenho resolve?
+ Responder na hora com um identificador, rodar a consulta em segundo plano e entregar uma URL pré-assinada | A espera sai da chamada HTTP.
- Aumentar o tempo da Lambda para 10 minutos e a memória para o máximo, mantendo a resposta na mesma chamada HTTP | O API Gateway desiste antes.
- Trocar para o Redshift | Não garante resposta em segundos e muda a arquitetura.
- Pedir ao cliente que tente de novo | Cada tentativa começaria do zero.

@ 1.4.5 1.4.8
Antes de aplicar uma mudança em uma pilha do CloudFormation, a equipe quer saber se a tabela do DynamoDB será recriada. O que usar?
+ Um change set | Lista o que será criado, alterado ou substituído.
- Detecção de drift | Mostra o que mudou fora do modelo.
- StackSets | Implanta em várias contas.
- `DeletionPolicy` | Protege na exclusão, sem mostrar o que vai acontecer.

# governanca
@ 2.2.6 4.5.6
Analistas de várias áreas precisam encontrar dados por termos de negócio, pedir acesso e receber aprovação do dono, com a concessão feita automaticamente. Qual serviço atende?
+ Amazon SageMaker Catalog | Tem busca de negócio, assinatura, aprovação e concessão.
- Glue Data Catalog | Guarda schema técnico, sem fluxo de pedido.
- Uma planilha de tabelas no Amazon Quick | Não concede acesso.
- AWS Config | Trata de configuração de recursos.

@ 4.5.3 4.5.5
Em contas-membro, os administradores só podem criar buckets em São Paulo. Eles também não podem configurar replicação do S3. Que controle preventivo aplicar às identidades IAM dessas contas?
- Uma SCP que restringe apenas `aws:RequestedRegion` | Uma chamada na região permitida pode configurar um destino em outra região.
- Uma regra do AWS Config | Detecta depois.
- Criptografia com chave KMS de São Paulo | O dado cifrado ainda poderia sair.
+ Uma SCP que restrinja `s3:CreateBucket` por `s3:LocationConstraint` e negue `s3:PutReplicationConfiguration` | A localização do novo bucket e a ação de configurar replicação são controles distintos. Limitar só a região da chamada deixa brechas.

@ 2.4.4 4.5.7
Uma coluna da camada bronze vai mudar de nome. Antes disso, a equipe quer saber quais tabelas e painéis dependem dela. Qual recurso ajuda?
+ A linhagem de dados do SageMaker Catalog | Mostra o caminho da coluna até o consumo.
- O histórico do crawler | Mostra mudanças de schema, não dependências.
- O S3 Inventory | Lista objetos.
- O SageMaker ML Lineage Tracking | Acompanha modelos e dados de treino.

# sql
@ 3.2.3
Uma tabela tem várias versões de cada cliente e cada uma tem um horário de atualização diferente. Qual consulta devolve só a linha mais recente por cliente no Athena?
- `ROW_NUMBER()` direto no `WHERE` | Função de janela não é permitida ali.
- `GROUP BY cliente_id` com `MAX` em cada uma das outras colunas, para trazer uma linha por cliente com os valores mais altos | Mistura valores de versões diferentes.
+ `ROW_NUMBER()` particionado por cliente, em ordem decrescente de data, em uma subconsulta filtrada por 1 | Numera as versões e fica com a primeira.
- `SELECT DISTINCT *` | Só remove linhas idênticas.

@ 3.2.3
Uma consulta com `LEFT JOIN` de clientes para pedidos deveria listar todos os clientes, mas só aparecem os que compraram. O `WHERE` tem `pedidos.situacao = 'PAGO'`. Como corrigir?
+ Mover a condição para o `ON` | O filtro no `WHERE` descarta os clientes com pedido nulo.
- Trocar por `INNER JOIN` | É o que já está acontecendo, na prática.
- Acrescentar `DISTINCT` | Não traz de volta quem foi descartado.
- Trocar por `CROSS JOIN` | Combina todos com todos.

@ 3.2.6 1.4.1
Um analista quer a média móvel de 7 dias das vendas. A tabela tem uma linha por dia, sem falhas. Qual expressão usar?
+ `AVG(valor) OVER (ORDER BY dia ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)` | Seis anteriores mais a atual são sete.
- `AVG(valor) OVER (ORDER BY dia ROWS BETWEEN 7 PRECEDING AND CURRENT ROW)` | São oito linhas.
- `AVG(valor) OVER (PARTITION BY dia)` | Média de um dia só.
- `SUM(valor) / 7 GROUP BY dia` | Divide cada dia por sete.

# diagnostico
@ 3.4.3 3.3.4
O total do mês no painel difere pouco do sistema de origem. Comparando por dia, quase todos os dias divergem, uns para mais e outros para menos, e as diferenças quase se anulam. Qual é a causa mais provável?
+ Diferença de fuso horário entre os dois sistemas | Vendas perto da meia-noite caem no dia vizinho. Dentro do mês uma diferença compensa a outra, e no total sobram só as pontas.
- Linhas duplicadas na carga | Só somariam a mais, sem dias para menos.
- Partição quente no banco | Causa lentidão, não diferença de valor.
- Compressão com perda no Parquet | Parquet não perde dados.

@ 1.1.11 3.3.6
Uma regra de cálculo estava errada em março inteiro. Qual característica do pipeline torna o reprocessamento simples e seguro? (Escolha DUAS.)
+ Cada execução recebe a data como parâmetro | Dá para rodar qualquer dia do passado.
+ Cada execução sobrescreve só a partição do seu dia | Repetir não duplica.
- Cada execução acrescenta linhas à tabela | Reprocessar dobraria março.
- O job usa a data atual do relógio | Só consegue processar hoje.
- A camada bronze é apagada depois de 7 dias | Não sobraria dado para recalcular.

@ 3.2.5 1.2.4
Uma carga nova tem tráfego desconhecido, pode ficar dias sem uso e ter picos. A equipe quer pagar pelo que usar. Qual tipo de serviço escolher?
+ Serverless ou sob demanda | Acompanha o uso e não cobra capacidade ociosa.
- Provisionado com reserva de 1 ano | Exige conhecer o uso.
- Provisionado para o maior pico esperado | Paga pelo pico o tempo todo.
- Instâncias Spot sempre ligadas | Mais baratas, mas ainda cobram paradas e podem ser interrompidas.
