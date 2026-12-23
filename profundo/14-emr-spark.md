# Spark por dentro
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
## repartition, coalesce e partitionBy {1.4.1 1.2.7}
| Comando | Faz shuffle? | Use para |
| `repartition(96)` | Sim | Aumentar ou equilibrar partições |
| `repartition("dt")` | Sim | Juntar cada dia no mesmo lugar antes de gravar |
| `coalesce(8)` | Não | **Diminuir** o número de arquivos na saída |
| `write.partitionBy("dt")` | Não | Criar pastas no S3 |
A armadilha: 200 partições na memória e `partitionBy("dt")` com 30 dias podem gerar **6.000 arquivos**, porque cada tarefa abre um arquivo em cada dia. Faça `repartition("dt")` antes, e saem 30.
```python
(df.repartition("dt")
   .sortWithinPartitions("cliente_id")      # ajuda o mínimo e máximo do Parquet
   .write.mode("overwrite")
   .option("partitionOverwriteMode", "dynamic")   # troca só os dias presentes em df
   .partitionBy("dt").parquet("s3://loja-lake/prata/pedidos/"))
```
Sem `dynamic`, o `overwrite` apaga a tabela **inteira** e grava só o dia de hoje.
## UDF em Python custa caro {1.4.1 1.4.3}
Uma UDF comum manda cada linha do Spark para o Python e de volta. Em ordem de preferência: função pronta do Spark, expressão SQL, **UDF vetorizada** (`pandas_udf`, que envia blocos) e, por último, UDF comum. Além de lenta, a UDF esconde a lógica do otimizador, e o filtro não desce até o Parquet.
# EMR por dentro
## Nós e o que acontece quando o Spot some {2.1.1 1.2.4 3.3.6}
| Nó | Guarda HDFS? | Se cair | Spot? |
| Primário | Não | O cluster termina, salvo com 3 primários | Não, em produção |
| Core | Sim | Pode perder dados do HDFS e refazer trabalho | Com cautela |
| Tarefa | Não | As tarefas são refeitas em outro nó | Sim, é o lugar certo |
**Frota de instâncias** aceita muitos tipos e zonas, com uma meta em Spot e outra sob demanda. Com a estratégia que prioriza capacidade, o risco de interrupção cai. **Grupo de instâncias** usa um tipo por grupo.
## EMR Serverless em detalhe {3.2.5 1.2.5}
- Você cria uma **aplicação** (Spark ou Hive) e envia **jobs**. Os workers sobem e descem por job.
- Define CPU, memória e disco por worker, e um **teto** para a aplicação inteira.
- **Capacidade pré-inicializada** deixa workers prontos, para o job começar em segundos. Ela cobra mesmo parada.
- A aplicação para sozinha depois de um tempo sem uso.
| | EMR em EC2 | EMR Serverless | Glue |
| Ajuste fino do Spark | Total | Quase total | Parcial |
| HBase, Trino, Flink juntos | Sim | Não, só Spark e Hive | Não |
| Entrar na máquina por SSH | Sim | Não | Não |
| Bookmarks e crawler | Não | Não | Sim |
| Regras de qualidade em DQDL | Sim, desde outubro de 2026 | Sim, desde outubro de 2026 | Sim, a resposta clássica da prova |
| Capacidade mais barata | Spot e reserva | Flex, desde novembro de 2026 | Flex |
## Preparar o cluster {3.1.4 1.4.5 1.2.7}
| Recurso | Faz |
| **Ação de bootstrap** | Script que roda em cada nó **antes** das aplicações. Instalar biblioteca |
| **Etapa (step)** | Um trabalho: Spark, Hive, script. Até 256 pendentes ou rodando, e várias ao mesmo tempo se você permitir |
| **Configuração** | Ajustes em JSON, como `spark-defaults` |
| **Encerramento automático** | Desliga depois de um tempo ocioso |
| **S3DistCp** | Copia muito dado entre S3 e HDFS em paralelo, e junta arquivos pequenos |
| **EMR Studio** | Notebooks Jupyter ligados ao cluster ou ao Serverless |
Se o cluster não sobe, olhe o log do bootstrap no S3. Se a etapa falha, olhe `stderr` em `steps/`. Se o job falha no meio, olhe os logs dos containers YARN.
Para agregar dados do S3, escolha onde a transformação vai rodar. Um **job Glue** pode ler pelo catálogo e gravar Parquet. Uma **etapa do EMR** pode executar o script Spark com bibliotecas do cluster. Com os dados já no **Redshift**, um `INSERT ... SELECT ... GROUP BY` aproveita o próprio banco e evita uma extração.
Dois ajustes do Spark aparecem como alternativa:
- **Alocação dinâmica:** aumenta e diminui o número de executores conforme a carga. No EMR já vem ligada.
- **Execução especulativa:** repete em outro lugar a tarefa que está lenta. Ajuda com **máquina** ruim, não com chave concentrada, e vem desligada no Spark.
## Onde os dados ficam {2.1.1 2.1.2 2.3.6}
| | HDFS | S3 |
| Vive além do cluster | Não | Sim |
| Vários clusters leem juntos | Não | Sim |
| Velocidade | Maior, perto do processador | Menor, e suficiente na maioria |
| Use para | Dados intermediários de um job com muitas passadas | Entrada, saída e tudo o que importa |
As versões novas do EMR e do Glue usam o conector **S3A** no lugar do **EMRFS**. O nome EMRFS ainda aparece na prova, com a ideia de “S3 como sistema de arquivos do cluster”.

Desde maio de 2026 existe a linha **EMR 8.x**, com o Spark 4. Ela é só para Spark: HBase, Trino, Presto e Flink seguem na linha 7.x.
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
