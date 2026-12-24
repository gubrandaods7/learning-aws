# Catálogo
## Data Catalog e crawlers {2.2.1 2.2.3}
O catálogo é a ficha da tabela. Os dados continuam no S3.
```desenho
lados(("No S3", "store", ft([("", "=ano=2027/mes=01/a.parquet", ""), ("", "=ano=2027/mes=01/b.parquet", ""), ("", "=ano=2027/mes=02/c.parquet", "")])), ("No Data Catalog", "gov", grade(["Campo", "Valor"], [["Tabela", "pedidos"], ["Colunas", "id, valor"], ["Partições", "ano, mes"], ["Formato", "Parquet"], ["Local", "s3://lake/pedidos/"]], "", False, True)), cap="O crawler lê amostras dos arquivos à esquerda e preenche a ficha à direita.")
```
- O **catálogo** guarda metadados: nome, colunas, tipos, formato, local no S3 e partições. É compatível com o Hive metastore. **Não guarda os dados.**
- O **crawler** lê amostras, usa **classificadores** para descobrir o formato e cria ou atualiza tabelas. Pode rodar por agenda ou por evento do S3, lendo só o que é novo.
- **Conexões** guardam endereço, rede e credencial de fontes JDBC e de outros sistemas.
## O que o crawler decide por você {2.2.3 2.2.2}
```desenho
lados(("Pastas parecidas", "store", ft([("dia=01", "+id +valor +uf", ""), ("dia=02", "+id +valor +uf", "")]) + texto("Vira **uma tabela**, com partição por dia.")), ("Pastas diferentes", "bad", ft([("dia=01", "+id +valor +uf", ""), ("dia=02", "+id !total !canal", "")]) + texto("Vira **uma tabela por pasta**.")))
```
Quando o crawler cria centenas de tabelas no lugar de uma, quase sempre a causa está no S3:
| Sintoma | Causa | Conserto |
| Uma tabela por pasta de data | Arquivos com schemas diferentes, ou formatos misturados | Separar por tipo, ou ligar “criar um schema único para cada caminho” |
| Colunas com nome genérico, como `col1` e `col2` | CSV sem cabeçalho reconhecido | Classificador próprio |
| Colunas `partition_0` | Pastas sem o nome, como `2027/01/` | Usar `ano=2027/mes=01/` |
| Demora cada vez mais | Relê tudo | Modo só pastas novas, ou por evento do S3, com SQS |
| Tipo mudou e quebrou a consulta | O crawler atualizou a tabela | Política de mudança: só registrar, sem alterar |
A ordem dos **classificadores** é: os seus primeiro, depois os prontos (Avro, Parquet, JSON, CSV e outros). O primeiro com certeza total vence.
## Sincronizar partições {2.2.4 2.2.3}
O job gravou a pasta nova, mas ninguém avisou o catálogo:
```desenho
fita([("No S3", "+dia=01 +dia=02 !dia=03", "chegou hoje"), ("No catálogo", "+dia=01 +dia=02", "a consulta não vê o dia 3")])
```
| Forma | Quando usar |
| Crawler | Schema pode mudar e não há pressa |
| O próprio job, com `enableUpdateCatalog` | O job que grava já registra a partição. É a melhor quando existe job |
| `ALTER TABLE ... ADD PARTITION` ou `BatchCreatePartition` | Você sabe exatamente qual partição chegou |
| `MSCK REPAIR TABLE` | Tabela pequena, conserto pontual. Fica lento com muitas partições |
| Projeção de partições | Padrão previsível, como data. Nem consulta o catálogo |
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
## Qual peça do Glue {1.2.1 1.2.5}
| Peça | Para quem e para quê |
| Glue Studio | Montar job visualmente. Gera código Spark editável |
| DataBrew | Analista sem código: perfil dos dados e mais de 250 transformações prontas |
| Python shell | Script pequeno, sem Spark |
| Streaming | Spark contínuo lendo Kinesis ou Kafka |
| FindMatches | Aprende a achar duplicatas sem chave em comum |
| Workflows e gatilhos | Encadear crawlers e jobs do próprio Glue |
| SageMaker Unified Studio | ETL visual e notebooks no mesmo projeto, com acesso ao catálogo |
| Detecção de dados sensíveis | Achar e mascarar dados pessoais dentro do job |
## Um job completo {1.2.5 1.2.6 1.4.1}
Lê do catálogo, remove duplicatas, grava Parquet particionado e atualiza o catálogo.
```python
import sys
from awsglue.utils import getResolvedOptions
from awsglue.context import GlueContext
from awsglue.dynamicframe import DynamicFrame
from awsglue.job import Job
from pyspark.context import SparkContext
from pyspark.sql import functions as F, Window

args = getResolvedOptions(sys.argv, ["JOB_NAME", "BUCKET"])
gc = GlueContext(SparkContext()); job = Job(gc); job.init(args["JOB_NAME"], args)

bruto = gc.create_dynamic_frame.from_catalog(
    database="bronze", table_name="pedidos",
    push_down_predicate="ano='2027'",             # lê só as partições necessárias
    transformation_ctx="bruto")                   # nome que o bookmark usa

df = (bruto.resolveChoice(specs=[("valor", "cast:double")]).toDF()
      .filter("pedido_id is not null")
      .withColumn("dia", F.to_date("criado_em")))
w = Window.partitionBy("pedido_id").orderBy(F.col("criado_em").desc())
df = df.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn")

saida = gc.getSink(connection_type="s3", path=f"s3://{args['BUCKET']}/prata/pedidos/",
                   enableUpdateCatalog=True, partitionKeys=["dia"])
saida.setCatalogInfo(catalogDatabase="prata", catalogTableName="pedidos")
saida.setFormat("glueparquet")
saida.writeFrame(DynamicFrame.fromDF(df, gc, "saida"))
job.commit()                                      # sem isto, o bookmark não avança
```
## Bookmarks {1.2.5 1.1.11}
Se o job reprocessa dados antigos, confira nesta ordem: o bookmark está ligado? Todo `create_dynamic_frame` tem `transformation_ctx`? O script chama `job.commit()`? Para reprocessar de propósito, use `reset-job-bookmark`.
## Ler menos e ler em paralelo {1.4.1 1.2.4}
| Situação | Opção |
| Só preciso de um dia de uma tabela particionada | `push_down_predicate`: filtra partições antes de ler |
| São milhões de partições no catálogo | `catalogPartitionPredicate`: filtra já no catálogo, usando o índice de partição |
| Milhares de arquivos pequenos | `groupFiles` e `groupSize`: junta vários em uma tarefa |
| Tabela grande por JDBC | `hashfield` ou `hashexpression` com `hashpartitions`: abre várias conexões |
## DynamicFrame na prática {1.2.5 1.2.6 3.4.1}
O **DynamicFrame** é a tabela própria do Glue. Aceita tipos diferentes na mesma coluna. O `resolveChoice` decide o que fazer com eles:
```desenho
grade(["Opção", "Registro 1", "Registro 2"], [["~Como chegou", "~10 (número)", "~abc (texto)"], ["cast:double", "+10.0", "-nulo"], ["make_cols", "+valor_int = 10", "+valor_string = abc"], ["make_struct", "+{int: 10}", "+{string: abc}"], ["project:string", "+10, como texto", "+abc"]], "O cast não avisa: o que não converte vira nulo. Conte os nulos depois.")
```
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
## JSON aninhado vira duas tabelas {1.2.6 3.4.1}
Um pedido traz uma lista de itens. O `Relationalize` separa a lista em outra tabela, ligada por chave:
```desenho
lados(("pedidos", "proc", grade(["pedido", "cliente", "itens"], [["1", "Ana", "!7"], ["2", "Leo", "!8"]], "", True, True)), ("pedidos_itens", "store", grade(["id", "index", "sku"], [["!7", "0", "caneta"], ["!7", "1", "caderno"], ["!8", "0", "mochila"]], "", True, True)))
```
É a resposta para “carregar JSON aninhado em banco relacional”.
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
## Streaming com Glue {1.1.1 1.1.12}
Lê Kinesis ou Kafka em **microlotes**, com janelas de 100 segundos por padrão, que você pode mudar no job, guarda a posição em um **checkpoint** no S3 e grava no lake, inclusive em Iceberg. Escolha Glue quando a equipe já escreve Spark e o atraso de segundos serve. Para janela complexa e resposta em milissegundos, Flink.
# Custo
## Capacidade e custo {1.2.4 1.4.1}
| Item | Valor |
| 1 DPU | 4 vCPUs e 16 GB de memória |
| `G.1X` e `G.2X` | 1 e 2 DPUs por worker. Servem para a maioria dos jobs |
| `G.4X`, `G.8X` e maiores | Transformações e JOINs pesados |
| `R.1X` a `R.8X` | Otimizados para memória, para erros de falta de memória |
| Execução Flex | Capacidade ociosa, mais barata. Começo e duração variam: só para jobs sem pressa |
| Auto Scaling | Adiciona e remove workers durante o job, até o máximo que você define. Existe desde o Glue 3.0 e vale também para streaming. Para job Spark de ETL no Glue 6.0 ou mais novo, a AWS recomenda o perfil `--scaling-profile balanced`, que faz o mesmo papel |
| Tempo máximo padrão | 480 minutos (8 horas) desde o Glue 5.0. Até a versão 4.0, eram 2.880 minutos (48 horas). **Defina um limite menor** para não pagar por job travado |
## Baixar a conta {1.2.4 1.4.1}
1. Leia menos: partição, `push_down_predicate`, bookmark.
2. Ligue o **Auto Scaling**. Ele solta os workers nas etapas em que não há trabalho. No Glue 6.0 ou mais novo, o perfil `--scaling-profile balanced` cuida disso nos jobs Spark de ETL. Defina também o máximo de workers: sem valor nenhum, o perfil pode chegar a 100.
3. Use **Flex** no que não tem hora para acabar. Ele exige Glue 3.0 ou mais novo e worker G.1X ou G.2X.
4. Diminua o tempo limite. O padrão é de 8 horas desde o Glue 5.0 e era de 48 horas até a versão 4.0. Um job travado cobra por todo esse tempo.
5. Troque por **Python shell** (1/16 de DPU) ou por Lambda o que não precisa de Spark.
6. Atualize a versão. As novas trazem Spark mais rápido, a 6.0 cortou o preço em 30%, e a 6.1 já usa processador Graviton por padrão.
A cobrança é por segundo, com mínimo de 1 minuto nas versões atuais.
**DPU parada também custa.** Antes de aumentar os workers, veja as métricas do job:
| O que a métrica mostra | O que fazer |
| Memória em 30% e CPU parada | Diminuir. Mais máquina só aumenta a conta |
| Memória passa de 50% e continua subindo | Worker com mais memória, não mais workers |
| Derramamento em disco | Worker com mais memória, ou filtrar antes |
# Qualidade e preparação
## Regras DQDL que valem decorar {3.4.1 3.4.2 3.4.3}
Cinco pedidos chegaram. Em vermelho, o que cada regra pega:
```desenho
grade(["pedido_id", "cliente_id", "valor", "situacao", "Regra que falha"], [["1", "10", "90", "PAGO", ""], ["2", "-vazio", "40", "ABERTO", "`IsComplete`"], ["-2", "11", "25", "PAGO", "`IsUnique`"], ["3", "12", "--5", "PAGO", "`ColumnValues ... >= 0`"], ["4", "13", "70", "-PAGOO", "`ColumnValues ... in [...]`"]])
```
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
```desenho
grade(["O que você pede", "O que fica na coluna cpf"], [["Só marcar", "!123.456.789-09, e a coluna é apontada"], ["Trocar por texto fixo", "+XXXXXXXX"], ["Gerar hash", "+9f2c1ab4e0"]], "O hash ainda permite juntar tabelas pela mesma pessoa. O texto fixo, não.")
```
O transform **Detect PII** procura CPF, e-mail, cartão e outros padrões, por coluna ou célula a célula, e pode só marcar, trocar por texto fixo ou gerar hash. A diferença para o Macie: o **Macie** varre o S3 e aponta onde está o problema, e o **Glue** trata o dado no caminho.
# Na hora da prova
## Pegadinhas deste tema
- **Biblioteca Python a mais** entra pelo parâmetro `--additional-python-modules`, que instala com `pip` no começo do job. Bootstrap action é do EMR, e camada é da Lambda.
- **Bookmark** guarda o progresso da leitura. No S3, usa a última modificação dos objetos. No JDBC, acompanha as colunas de controle. Ao zerá-lo, o Glue relê a origem e mantém a saída anterior. Use outro destino para testar ou uma escrita idempotente.
- **Crawler não transforma nem move dado.** Só escreve metadados.
- **`MSCK REPAIR TABLE` não resolve** se as pastas não seguem `chave=valor`.
- **Glue Workflow só encadeia Glue.** Com Lambda ou EMR no meio, é Step Functions.
- **“Sem escrever código”** é DataBrew ou Glue Studio. “Com a menor mudança no código Spark existente” é EMR ou Glue, conforme a operação desejada.
