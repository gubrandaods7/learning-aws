# Catálogo
## O que o crawler decide por você {2.2.3 2.2.2}
O crawler agrupa pastas com schema parecido em **uma tabela** e transforma as subpastas em **partições**. Quando ele cria centenas de tabelas no lugar de uma, quase sempre a causa está no S3:
| Sintoma | Causa | Conserto |
| Uma tabela por pasta de data | Arquivos com schemas diferentes, ou formatos misturados | Separar por tipo, ou ligar “criar um schema único para cada caminho” |
| Colunas com nome genérico, como `col1` e `col2` | CSV sem cabeçalho reconhecido | Classificador próprio |
| Colunas `partition_0` | Pastas sem o nome, como `2027/01/` | Usar `ano=2027/mes=01/` |
| Demora cada vez mais | Relê tudo | Modo só pastas novas, ou por evento do S3, com SQS |
| Tipo mudou e quebrou a consulta | O crawler atualizou a tabela | Política de mudança: só registrar, sem alterar |
A ordem dos **classificadores** é: os seus primeiro, depois os prontos (Avro, Parquet, JSON, CSV e outros). O primeiro com certeza total vence.
## Outros recursos do catálogo {2.2.1 2.2.2 2.2.4}
- **Índice de partição:** acelera a busca quando a tabela tem centenas de milhares de partições.
- **Estatísticas de coluna:** ajudam o Athena e o Redshift a escolher a ordem do `JOIN`.
- **Otimizadores de Iceberg:** compactação, retenção de snapshots e limpeza de órfãos.
- **Visão multidialeto:** uma definição, usada por Athena, Redshift e Spark, com permissão própria.
- **Federação:** o catálogo enxerga tabelas de outros catálogos, como S3 Tables e Redshift, sem copiar.
- **Criptografia:** metadados e senhas de conexão com chave do KMS. O que o **job** grava é outra opção: a **configuração de segurança** cifra a saída no S3, os logs e o marcador (bookmark).
O **Hive metastore** de um cluster EMR pode ser trocado pelo Data Catalog. Assim, o catálogo sobrevive ao desligamento do cluster e todos os motores enxergam as mesmas tabelas.
Se a tabela aparece, mas a consulta volta vazia, confira o caminho `Location`, os arquivos e as partições registradas. Com projeção de partições, compare o padrão projetado com as pastas reais. Se aparecer `AccessDenied`, confira as permissões no catálogo, no Lake Formation, no S3 e na chave KMS.
## Conexões {2.2.5 1.2.2 1.2.3}
| Origem | Como |
| RDS, Redshift, bancos JDBC | Conexão com VPC, sub-rede, security group e segredo |
| Kafka, MongoDB, OpenSearch, Snowflake, BigQuery | Conectores nativos |
| Salesforce, SAP, ServiceNow e outros SaaS | Conexão por OAuth, ou zero-ETL |
| O que não tem conector | Conector próprio ou do Marketplace |
| ODBC | Não é do Glue. Serve para a ferramenta de BI ler Athena e Redshift |
Para criar uma **conexão JDBC**, informe a URL do banco, a referência ao segredo, a sub-rede e o security group. Teste com o papel do Glue. Use a conexão no crawler para descobrir as tabelas ou no job para ler e gravar. Um teste de conexão bem-sucedido ainda exige que o usuário do banco tenha acesso à tabela escolhida.
# Jobs
## DynamicFrame na prática {1.2.5 1.2.6 3.4.1}
```python
from awsglue.transforms import ApplyMapping, ResolveChoice, Relationalize

bruto = glueContext.create_dynamic_frame.from_catalog(
    database="bronze", table_name="pedidos",
    push_down_predicate="dt = '2027-01-31'",          # lê só esta partição
    transformation_ctx="bruto")                       # nome que o bookmark usa

# valor veio como texto em alguns arquivos e número em outros
limpo = ResolveChoice.apply(bruto, specs=[("valor", "cast:double")])

# escolhe, renomeia e converte em um passo só
certo = ApplyMapping.apply(limpo, mappings=[
    ("id", "long", "pedido_id", "long"),
    ("valor", "double", "valor", "decimal(12,2)")])
```
| `resolveChoice` | Faz |
| `cast:tipo` | Tenta converter todos os valores para um tipo. Depois, confira quantos ficaram nulos |
| `make_cols` | Cria uma coluna para cada tipo: `valor_int`, `valor_string` |
| `make_struct` | Guarda os dois em uma estrutura |
| `project:tipo` | Fica só com um dos tipos |
`Relationalize` achata JSON aninhado: uma lista dentro do registro vira **outra tabela**, ligada por chave. É a resposta para “carregar JSON aninhado em banco relacional”.
## O job falhou: ler a mensagem {1.2.7 3.3.6 3.3.4}
| Mensagem ou sinal | Causa | Conserto |
| `Container killed by YARN for exceeding memory limits` | Partição grande demais no executor | Worker com mais memória (R ou G maior), mais partições |
| `OutOfMemory` no **driver** | Milhões de arquivos para listar, ou `collect()` | `groupFiles`, filtrar antes, `useS3ListImplementation` |
| `No space left on device` | Shuffle não cabe no disco | Filtrar antes, worker maior, ou guardar o shuffle no S3 |
| `Could not find S3 endpoint or NAT gateway` | Job em VPC sem caminho para o S3 | Endpoint gateway do S3 na tabela de rotas |
| `At least one security group must open all ingress ports` | Security group sem regra para si mesmo | Regra de entrada que aponta para o próprio grupo |
| Uma tarefa dura 10 vezes mais | Skew | Broadcast, sal, ou separar a chave dominante |
| `ConcurrentRunsExceededException` | O job já está rodando | Aumentar o máximo simultâneo, ou enfileirar |
**Job insights** e a **Spark UI** mostram em qual linha e etapa o erro nasceu. Os logs ficam no CloudWatch, em `/aws-glue/jobs/`.
## Baixar a conta {1.2.4 1.4.1}
1. Leia menos: partição, `push_down_predicate`, bookmark.
2. Ligue o **Auto Scaling**. Ele solta os workers nas etapas em que não há trabalho. No Glue 6.0 ou mais novo, o perfil `--scaling-profile balanced` cuida disso nos jobs Spark de ETL. Defina também o máximo de workers: sem valor nenhum, o perfil pode chegar a 100.
3. Use **Flex** no que não tem hora para acabar. Ele exige Glue 3.0 ou mais novo e worker G.1X ou G.2X.
4. Diminua o tempo limite. O padrão é de 8 horas desde o Glue 5.0 e era de 48 horas até a versão 4.0. Um job travado cobra por todo esse tempo.
5. Troque por **Python shell** (1/16 de DPU) ou por Lambda o que não precisa de Spark.
6. Atualize a versão. As novas trazem Spark mais rápido, a 6.0 cortou o preço em 30%, e a 6.1 já usa processador Graviton por padrão.
A cobrança é por segundo, com mínimo de 1 minuto nas versões atuais.
# Qualidade e preparação
## Regras DQDL que valem decorar {3.4.1 3.4.2 3.4.3}
| Regra | Confere |
| `IsComplete "cliente_id"` | Nenhum nulo |
| `Completeness "email" >= 0.95` | No máximo 5% de nulos |
| `IsUnique "pedido_id"` | Sem repetição |
| `ColumnValues "situacao" in ["PAGO", "ABERTO"]` | Só valores da lista |
| `RowCount > 10000` | A carga não veio vazia |
| `ReferentialIntegrity "cliente_id" "clientes.id" = 1.0` | Todo pedido tem cliente |
| `DataFreshness "ts" <= 24 hours` | O dado é recente |
| `RowCount > avg(last(7)) * 0.5` | Regra dinâmica: compara com as últimas execuções. Só funciona dentro do job, não no catálogo |

| Onde roda | Quando usar |
| No catálogo | Conferir uma tabela pronta, por agenda |
| Dentro do job | Barrar antes de gravar, separando as linhas ruins |
**Completude** mede valores não nulos. Com 95 preenchidos em 100, `>= 0.95` passa e `> 0.95` falha. Em CSV, uma coluna de texto pode conter `''` ou espaços e passar em `IsComplete`. Se o campo for obrigatório, remova espaços nas pontas e converta vazios em nulo antes da regra.
Não sabe por onde começar? No catálogo, peça a **recomendação de regras**: o Glue analisa a tabela e sugere um conjunto, sem job nem código. Revise antes de usar, porque ele descreve o dado como está, inclusive com os erros.
A regra mede. O job decide o que fazer com o resultado. Separe linhas inválidas em quarentena e bloqueie a publicação se o lote inteiro falhar no limite de qualidade.
A **detecção de anomalias** aprende o comportamento normal e avisa quando um número foge dele, sem você escrever o limite. O resultado sai para o EventBridge, que pode parar o fluxo e avisar pelo SNS.
## DataBrew, Glue Studio e Unified Studio {3.1.6 3.2.1 3.2.2 3.4.2}
| | DataBrew | Glue Studio | SageMaker Unified Studio |
| Para quem | Analista, sem código | Engenheiro | Equipe inteira, em projetos |
| Entrega | **Receita** de passos, reaplicável | Job Spark | Notebooks, SQL, ETL visual e modelos no mesmo lugar |
| Destaque | Perfil dos dados, com nulos, distintos e distribuição | Código editável | Catálogo, permissão e linhagem juntos |
No DataBrew, guarde quatro nomes: **projeto** (tela interativa, sobre uma amostra), **receita** (os passos), **job de perfil** (estatísticas) e **conjunto de regras** (qualidade). O **SageMaker Data Wrangler** faz algo parecido, voltado a preparar dados para modelos.
No **DataBrew**, abra o perfil da amostra e veja a distribuição. Se `SP` e `sp ` aparecem em barras separadas, salve na receita os passos de remover espaços e converter para maiúsculas. Execute a receita no conjunto completo e confira contagens, nulos e valores distintos. No **Unified Studio**, a mesma conferência pode ser feita com SQL ou notebook no projeto.
## Dados pessoais dentro do job {4.3.1 4.5.2}
O transform **Detect PII** procura CPF, e-mail, cartão e outros padrões, por coluna ou célula a célula, e pode só marcar, trocar por texto fixo ou gerar hash. A diferença para o Macie: o **Macie** varre o S3 e aponta onde está o problema, e o **Glue** trata o dado no caminho.
## Streaming com Glue {1.1.1 1.1.12}
Lê Kinesis ou Kafka em **microlotes**, com janelas de 100 segundos por padrão, que você pode mudar no job, guarda a posição em um **checkpoint** no S3 e grava no lake, inclusive em Iceberg. Escolha Glue quando a equipe já escreve Spark e o atraso de segundos serve. Para janela complexa e resposta em milissegundos, Flink.
# Na hora da prova
## Pegadinhas deste tema
- **Biblioteca Python a mais** entra pelo parâmetro `--additional-python-modules`, que instala com `pip` no começo do job. Bootstrap action é do EMR, e camada é da Lambda.
- **Bookmark** guarda o progresso da leitura. No S3, usa a última modificação dos objetos. No JDBC, acompanha as colunas de controle. Ao zerá-lo, o Glue relê a origem e mantém a saída anterior. Use outro destino para testar ou uma escrita idempotente.
- **Crawler não transforma nem move dado.** Só escreve metadados.
- **`MSCK REPAIR TABLE` não resolve** se as pastas não seguem `chave=valor`.
- **Glue Workflow só encadeia Glue.** Com Lambda ou EMR no meio, é Step Functions.
- **“Sem escrever código”** é DataBrew ou Glue Studio. “Com a menor mudança no código Spark existente” é EMR ou Glue, conforme a operação desejada.
