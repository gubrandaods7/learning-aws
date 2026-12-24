# Spark por dentro
## Como o Spark trabalha {1.4.10 1.4.1}
```desenho
fita([("Só anota", "~read ~filter ~join ~groupBy", "transformações"), ("Executa tudo", "+write", "ação")], "Nada roda até a ação. Assim, o Spark vê o plano inteiro antes e pode reordenar.")
```
- O **driver** planeja; os **executores** processam **partições** de dados.
- Transformação **estreita** (`filter`, `select`) não troca dados entre nós. Transformação **larga** (`groupBy`, `join`) exige **shuffle**, a etapa mais cara.
- As transformações são preguiçosas: nada roda até uma **ação**, como `write` ou `count`.
## Do código ao trabalho: job, etapa, tarefa {1.4.10 3.3.6}
```desenho
fluxo({"a": (0, 0, "cod", "Ação", "write, count", "proc"), "j": (1, 0, "git", "Job", "um por ação", "proc"), "s": (2, 0, "caixa", "Etapas", "cortadas no shuffle", "proc"), "t": (3, 0, "eng", "Tarefas", "uma por partição", "proc"), "n": (4, 0, "srv", "Núcleos", "uma tarefa por vez cada", "store")}, ["a>j", "j>s", "s>t", "t>n"], "Com 200 partições e 40 núcleos, a etapa roda em 5 ondas. Uma tarefa lenta na última onda segura todas.")
```
Na **Spark UI**, leia nesta ordem:
1. **Jobs:** qual demorou?
2. **Stages:** em qual etapa dele? Compare a mediana com o máximo das tarefas. Máximo muito maior é skew.
3. **Shuffle read e write:** quanto dado viajou?
4. **Spill:** se for maior que zero, faltou memória por partição.
5. **SQL:** o plano mostra `BroadcastHashJoin`, que é rápido, ou `SortMergeJoin`, que faz shuffle.
## Os três tipos de JOIN {1.4.1 2.4.5}
| Plano | Como funciona | Quando aparece |
| Broadcast hash | Copia a tabela pequena para todos | Uma tabela até 10 MB (`autoBroadcastJoinThreshold`), ou com `broadcast()` |
| Sort merge | Embaralha e ordena as duas | Duas tabelas grandes. É o padrão |
| Produto cartesiano | Todos com todos | Faltou a condição do `JOIN` |
Dar broadcast em uma tabela de vários GB pode derrubar o job por falta de memória: a tabela inteira passa pelo driver e precisa caber em cada executor.
## Quantas partições no shuffle {1.4.1 1.2.7}
O padrão do Spark é 200, não importa o tamanho. Mire em cerca de 128 MB por tarefa.
```desenho
conta([("Dado que passa pelo shuffle", "12 GB", "12.288 MB"), ("Tamanho por tarefa", "alvo", "128 MB"), ("Partições", "12.288 ÷ 128", "96")], "Com 2 TB, as mesmas 200 partições dariam 10 GB por tarefa, e o executor morreria sem memória.")
```
## O que o AQE resolve sozinho {1.4.1 3.4.5}
A execução adaptativa vem ligada desde o Spark 3.2. Ela olha o tamanho real das partições depois de cada shuffle:
```desenho
fita([("Antes", "~5_MB ~8_MB ~6_MB =120_MB !900_MB", ""), ("Depois", "+juntou_as_3 =120_MB +pedaço +pedaço +pedaço +…", "")], "Junta as pequenas e divide a que tem skew.")
```
Ela também troca o `JOIN` para broadcast se uma das tabelas ficou pequena depois do filtro. O que ela não faz é adivinhar antes do primeiro shuffle. Filtro cedo e broadcast explícito continuam valendo.
## Skew: tratar no código {3.4.5 1.4.1}
Ordem de tentativa: broadcast, depois AQE, depois sal.
```python
from pyspark.sql import functions as F
N = 8
fato_s = fato.withColumn("sal", (F.rand() * N).cast("int"))        # espalha a chave quente
dim_s  = dim.crossJoin(spark.range(N).select(F.col("id").cast("int").alias("sal")))
r = fato_s.join(dim_s, ["cliente", "sal"])

r = fato.join(F.broadcast(dim), "cliente")        # dimensão pequena: evita o shuffle
spark.conf.set("spark.sql.adaptive.enabled", "true")   # AQE trata parte do skew
```
## repartition, coalesce e partitionBy {1.4.1 1.2.7}
| Comando | Faz shuffle? | Use para |
| `repartition(96)` | Sim | Aumentar ou equilibrar partições |
| `repartition("dt")` | Sim | Juntar cada dia no mesmo lugar antes de gravar |
| `coalesce(8)` | Não | **Diminuir** o número de arquivos na saída |
| `write.partitionBy("dt")` | Não | Criar pastas no S3 |
A armadilha do `partitionBy("dt")` com 200 partições na memória e 30 dias:
```desenho
lados(("Sem repartition", "bad", ft([("Tarefa 1", "!dia_1 !dia_2 !… !dia_30", ""), ("Tarefa 2", "!dia_1 !dia_2 !… !dia_30", "")]) + texto("200 tarefas × 30 dias = **6.000 arquivos**.")), ("repartition(\"dt\") antes", "store", ft([("Tarefa 1", "+dia_1", ""), ("Tarefa 2", "+dia_2", "")]) + texto("Cada dia em uma tarefa só: **30 arquivos**.")))
```
```python
(df.repartition("dt")
   .sortWithinPartitions("cliente_id")      # ajuda o mínimo e máximo do Parquet
   .write.mode("overwrite")
   .option("partitionOverwriteMode", "dynamic")   # troca só os dias presentes em df
   .partitionBy("dt").parquet("s3://loja-lake/prata/pedidos/"))
```
**Regravar um dia só.** A tabela tem três dias, e o job de hoje traz o dia 3 corrigido:
```desenho
fita([("Antes", "=dia_1 =dia_2 =dia_3", ""), ("overwrite comum", "-apagado -apagado +dia_3", "apaga a tabela inteira"), ("overwrite dynamic", "=dia_1 =dia_2 +dia_3", "troca só o que veio")])
```
## UDF em Python custa caro {1.4.1 1.4.3}
```desenho
lados(("UDF comum", "bad", ft([("Vai e volta", "!linha !linha !linha !…", "")])), ("pandas_udf", "move", ft([("Vai e volta", "+bloco_de_10.000_linhas", "")])), ("Função do Spark", "store", ft([("Vai e volta", "=nenhuma_vez", "")])), cap="A UDF em Python tira o dado do Spark, manda para o Python e traz de volta.")
```
Prefira nesta ordem: função pronta do Spark, expressão SQL, UDF vetorizada (`pandas_udf`) e, por último, UDF comum. Além de lenta, a UDF esconde a lógica do otimizador, e o filtro não desce até o Parquet.
## Otimizar um job {1.4.1 3.3.4 1.2.7}
| Sintoma na Spark UI | Causa | Ação |
| Uma tarefa leva muito mais tempo | Skew | Broadcast, AQE ou sal |
| Muito “spill” em disco | Pouca memória por partição | Mais partições ou worker com mais memória |
| Milhares de tarefas de milissegundos | Arquivos ou partições pequenos demais | Compactar, `coalesce` |
| Executor perdido, `OutOfMemory` | Partição grande ou `collect()` no driver | Reparticionar, evitar `collect` |
| Lê a tabela inteira | Filtro não chega ao arquivo | Parquet, partição e filtro antes do `join` |
Use `cache()` só quando o mesmo DataFrame é usado duas vezes ou mais. Fora disso, ele ocupa a memória que o shuffle precisaria.
# EMR por dentro
## Qual forma de rodar {3.2.5 1.2.5 2.1.1}
| Forma de rodar | Escolha quando |
| EMR em EC2 | Precisa de controle total, vários frameworks ou cluster sempre ligado |
| EMR Serverless | Quer Spark ou Hive sem dimensionar cluster |
| EMR no EKS | A empresa já padronizou em Kubernetes |
| Glue | Quer ETL serverless com catálogo, bookmarks e qualidade prontos |

| | EMR em EC2 | EMR Serverless | Glue |
| Ajuste fino do Spark | Total | Quase total | Parcial |
| HBase, Trino, Flink juntos | Sim | Não, só Spark e Hive | Não |
| Entrar na máquina por SSH | Sim | Não | Não |
| Bookmarks e crawler | Não | Não | Sim |
| Regras de qualidade em DQDL | Sim, desde outubro de 2026 | Sim, desde outubro de 2026 | Sim, a resposta clássica da prova |
| Capacidade mais barata | Spot e reserva | Flex, desde novembro de 2026 | Flex |
## EMR Serverless em detalhe {3.2.5 1.2.5}
- Você cria uma **aplicação** (Spark ou Hive) e envia **jobs**. Os workers sobem e descem por job.
- Define CPU, memória e disco por worker, e um **teto** para a aplicação inteira.
- **Capacidade pré-inicializada** deixa workers prontos, para o job começar em segundos. Ela cobra mesmo parada.
- A aplicação para sozinha depois de um tempo sem uso.
## Escolher os nós {2.1.1 1.2.4 3.3.6}
| Nó | Guarda HDFS? | Se cair | Spot? |
| Primário | Não | O cluster termina, salvo com 3 primários | Não, em produção |
| Core | Sim | Pode perder dados do HDFS e refazer trabalho | Com cautela |
| Tarefa | Não | As tarefas são refeitas em outro nó | Sim, é o lugar certo |
**Frota de instâncias** aceita muitos tipos e zonas, com uma meta em Spot e outra sob demanda. Com a estratégia que prioriza capacidade, o risco de interrupção cai. **Grupo de instâncias** usa um tipo por grupo.
Família da máquina: **memória** para `JOIN` grande e cache, **computação** para transformação simples, **geral** para o resto. **Managed scaling** ajusta os nós entre um mínimo e um máximo.
## Preparar o cluster {3.1.4 1.4.5 1.2.7}
```desenho
linha([("1", "Máquinas sobem", "a rede e os papéis precisam estar certos", "n"), ("2", "Bootstrap", "seu script roda em cada nó", "move"), ("3", "Aplicações", "Spark, Hive e as outras são instaladas", "proc"), ("4", "Etapas", "os trabalhos rodam", "proc"), ("5", "Desliga", "no fim, ou depois de um tempo ocioso", "store")])
```
| Recurso | Faz |
| **Ação de bootstrap** | Script que roda em cada nó **antes** das aplicações. Instalar biblioteca |
| **Etapa (step)** | Um trabalho: Spark, Hive, script. Até 256 pendentes ou rodando, e várias ao mesmo tempo se você permitir |
| **Configuração** | Ajustes em JSON, como `spark-defaults` |
| **Encerramento automático** | Desliga depois de um tempo ocioso |
| **S3DistCp** | Copia muito dado entre S3 e HDFS em paralelo, e junta arquivos pequenos |
| **EMR Studio** | Notebooks Jupyter ligados ao cluster ou ao Serverless |
Se o cluster não sobe, olhe o log do bootstrap no S3. Se a etapa falha, olhe `stderr` em `steps/`. Se o job falha no meio, olhe os logs dos containers YARN.
Dois ajustes do Spark aparecem como alternativa:
- **Alocação dinâmica:** aumenta e diminui o número de executores conforme a carga. No EMR já vem ligada.
- **Execução especulativa:** repete em outro lugar a tarefa que está lenta. Ajuda com **máquina** ruim, não com chave concentrada, e vem desligada no Spark.
## Onde os dados ficam {2.1.1 2.1.2 2.3.6}
| | HDFS | S3 |
| Vive além do cluster | Não | Sim |
| Vários clusters leem juntos | Não | Sim |
| Rapidez | Maior, perto do processador | Menor, e suficiente na maioria |
| Use para | Dados intermediários de um job com muitas passadas | Entrada, saída e tudo o que importa |
**Cluster transitório** é o que liga, executa as etapas e desliga. Ele só funciona com tudo no S3, e com os metadados do Hive no Glue Data Catalog.
As versões novas do EMR e do Glue usam o conector **S3A** no lugar do **EMRFS**. O nome EMRFS ainda aparece na prova, com a ideia de “S3 como sistema de arquivos do cluster”.
Desde maio de 2026 existe a linha **EMR 8.x**, com o Spark 4. Ela é só para Spark: HBase, Trino, Presto e Flink seguem na linha 7.x.
## Onde agregar dados do S3 {3.1.4 1.2.5}
Para agregar dados do S3, escolha onde a transformação vai rodar. Um **job Glue** pode ler pelo catálogo e gravar Parquet. Uma **etapa do EMR** pode executar o script Spark com bibliotecas do cluster. Com os dados já no **Redshift**, um `INSERT ... SELECT ... GROUP BY` aproveita o próprio banco e evita uma extração.
## Segurança no EMR {4.3.2 4.3.4 4.1.2 4.4.5}
- **Configuração de segurança:** um objeto reaproveitável que liga criptografia no S3, no disco local e em trânsito.
- **Papéis:** o do serviço, o das instâncias e, com **papel por etapa**, um para cada trabalho.
- **Kerberos:** autentica usuários e serviços do cluster entre si, por tíquetes. É ligado na configuração de segurança.
- **Rede:** sub-rede privada, com endpoints para S3 e DynamoDB. O EMR bloqueia por padrão cluster com porta aberta ao mundo.
- **Logs:** mande para o S3 ao criar o cluster. Depois que ele termina, o que não foi para o S3 se perdeu.
- **Volume grande de log** de aplicações: guarde no S3 e processe com Spark no EMR. É o que o guia chama de “grandes volumes de dados de log”.
# Custo
## Um cluster diário, três preços {1.2.4 3.2.5}
Um job roda 2 horas por dia em 10 nós. O que muda a conta é quanto tempo a máquina fica ligada.
```desenho
barras([("Cluster sempre ligado", 7300, "7.300 nó-hora", "bad"), ("Cluster que sobe e desce", 608, "608 nó-hora", "proc"), ("O mesmo, com 7 nós em Spot", 310, "equivale a cerca de 310", "proc")], "Por mês, contando Spot a 30% do preço cheio. A proporção vale mais que o número.")
```
Outras economias: processador **Graviton**, managed scaling, e guardar tudo no S3 para poder desligar.
# Na hora da prova
## Pegadinhas deste tema
- **“Migrar jobs Spark e Hive locais com o mínimo de mudança”** é EMR. “Sem gerenciar cluster” é EMR Serverless ou Glue.
- **Spot em nó core** economiza e arrisca dados. A alternativa certa coloca Spot em nó de tarefa.
- **Aumentar workers não resolve skew.** A tarefa gorda continua em um só executor.
- **`collect()`** traz tudo para o driver. Em dado grande, é a causa da falta de memória.
- **HBase, Presto ou Trino** na questão apontam para EMR.
