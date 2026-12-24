# Do sintoma à correção
## Três perguntas antes de responder {3.3.4 3.3.6}
Muitas questões contam um problema e pedem a correção. Use sempre a mesma sequência: **em que etapa** está o problema, **qual recurso** acabou (memória, vazão, conexão, permissão) e **qual critério** a questão impõe (custo, esforço, prazo).
## Glue e EMR {3.3.4 3.3.6}
| Sintoma | Causa provável | Correção |
| Glue: `OutOfMemory` no executor | Skew ou partição grande | Broadcast, sal, mais partições, worker `R` |
| Glue: `OutOfMemory` no driver | Milhões de arquivos pequenos, `collect()` | `groupFiles`, compactar, remover `collect` |
| Glue: reprocessa tudo | Bookmark desligado, sem `transformation_ctx` ou `job.commit()` | Corrigir o que faltar |
| Glue: não conecta ao JDBC | Grupo sem autorreferência, sub-rede sem rota | Ver Rede |
| Glue: lento ao ler JDBC | Lê em uma só conexão | `hashfield` e `hashpartitions` para paralelizar |
| EMR: job falha ao perder nó | Spot em nó core | Spot só em nós de tarefa |
## Athena e Redshift {3.3.4 3.3.6}
| Sintoma | Causa provável | Correção |
| Athena: zero linhas | Partição não registrada | Adicionar partição ou projeção |
| Athena: caro | CSV, sem partição, `SELECT *` | Parquet, partição, só as colunas necessárias |
| Redshift: `COPY` falha | Tipo ou formato errado | `SYS_LOAD_ERROR_DETAIL` |
| Redshift: consulta na fila | WLM saturado | Concurrency scaling, prioridade, view materializada |
| Redshift: um nó sobrecarregado | Skew na `DISTKEY` | Trocar a chave; ver `skew_rows` em `SVV_TABLE_INFO` |
| Redshift: tabela lenta após muitos `DELETE` | Linhas mortas e fora de ordem | `VACUUM` e `ANALYZE` |
## Kinesis, Lambda, DynamoDB e S3 {3.3.4 3.3.6}
| Sintoma | Causa provável | Correção |
| Kinesis: consumidor atrasado | Pouco paralelismo ou registro com erro | Shards, `ParallelizationFactor`, dividir lote no erro |
| Kinesis: erro ao gravar | Shard quente | Chave melhor, dividir shard, sob demanda |
| Lambda: estoura o tempo | Trabalho grande demais, pouca memória | Mais memória, dividir, ou mudar para Glue ou Batch |
| Lambda: esgota conexões do banco | Uma conexão por execução | RDS Proxy |
| DynamoDB: throttling | Partição quente | Redesenhar a chave ou somar um sufixo; DAX, se for leitura repetida. O modo sob demanda não muda o teto por partição |
| `AccessDenied` com política correta | KMS, Lake Formation, SCP ou política do bucket | Conferir as camadas uma a uma |
| S3: `503 SlowDown` | Muitos pedidos no mesmo prefixo | Mais prefixos, arquivos maiores, espera crescente |
## Onde olhar primeiro {3.3.4 3.3.2}
| Serviço | Primeiro lugar | O que procurar |
| Glue | Métricas do job e Spark UI | Uma tarefa muito mais longa que as outras, memória que passa de 50% e continua subindo |
| Athena | Dados lidos e tempo de planejamento | Planejamento longo: partições ou arquivos demais |
| Redshift | `SYS_QUERY_HISTORY` | Fila alta: concorrência. Execução alta: plano |
| Kinesis | `GetRecords.IteratorAgeMilliseconds` | Subindo em linha reta: o consumidor não acompanha |
| Lambda | `Throttles`, `Duration` e `Errors` | Duração encostada no limite, ou recusas por concorrência |
| Step Functions | Histórico da execução | O primeiro estado vermelho, e a entrada que ele recebeu |
# Qualidade
## Dimensões de qualidade {3.4.2 3.4.1}
| Dimensão | Pergunta | Regra no DQDL |
| Completude | Falta valor? | `IsComplete "id"`, `Completeness "email" >= 0.95` |
| Unicidade | Repete? | `IsUnique "id"` |
| Validade | Está no formato e na faixa? | `ColumnValues "uf" matches "[A-Z]{2}"` |
| Consistência | Bate com outra fonte? | `ReferentialIntegrity`, `RowCountMatch` |
| Atualidade | Chegou no prazo? | `DataFreshness "ts" <= 24 hours` |
| Volume | Veio a quantidade esperada? | `RowCount > 1000` |
## Onde colocar cada checagem {3.4.1 3.4.2 2.4.2}
```desenho
fluxo({"e": (0, 0, "arq", "Chegada", "nome, tamanho, schema", "proc"), "b": (1, 0, "balde", "Bronze", "conta de linhas", "store"), "p": (2, 0, "eng", "Prata", "nulo, faixa, repetição", "proc"), "o": (3, 0, "balde", "Ouro", "soma bate com a origem?", "store"), "q": (1, 1, "nao", "Quarentena", "com o motivo", "bad")}, ["e>b", "b>p", "p>o", "e>q|reprova|r", "p>q|linha ruim|r"], "Barrar cedo é mais barato. Um arquivo vazio descoberto no painel já custou o pipeline inteiro.")
```
A **quarentena** útil guarda a linha original, a regra violada, o arquivo e a data. Sem o motivo, vira um depósito que ninguém abre.
## O que fazer com dado ruim {3.4.1 3.4.2}
Chegaram 1.000 linhas, e 3 estão ruins:
```desenho
grade(["Decisão", "Chegam à prata", "As 3 ruins", "Use quando"], [["Parar o job", "-0", "ninguém vê", "o erro invalida tudo, como valor financeiro"], ["Quarentena", "+997", "+guardadas, com o motivo", "quase sempre"], ["Só avisar", "!1.000", "!misturadas às boas", "o dado incompleto ainda serve"]])
```
## Com que ferramenta checar e limpar {3.4.2 3.2.2}
| Ferramenta | Boa para |
| Athena ou Redshift | Checagem em SQL sobre a tabela inteira |
| DataBrew | Perfil e limpeza visual, por quem não programa |
| SageMaker Data Wrangler | Preparar dados para machine learning |
| Notebook Jupyter, no SageMaker ou no Athena | Explorar com Python ou PySpark |
| Lambda | Validar cada arquivo na chegada: nome, tamanho, colunas |
| Amazon Quick | Enxergar anomalias no gráfico |
## Investigar dois números que não batem {3.4.3 3.2.2}
Compare por dia. O desenho da diferença já aponta a causa:
```desenho
lados(("Quase todo dia, total igual", "move", grade(["dia", "origem", "destino"], [["1", "100", "!97"], ["2", "110", "!112"], ["3", "90", "!91"], ["total", "300", "+300"]], mono=True, solto=True) + texto("É fuso: a venda da meia-noite caiu no dia vizinho.")), ("Só na ponta", "gov", grade(["dia", "origem", "destino"], [["1", "100", "100"], ["2", "110", "110"], ["3", "90", "!41"], ["total", "300", "!251"]], mono=True, solto=True) + texto("É o filtro: o intervalo cortou o último dia.")))
```
1. **Mesma pergunta?** Data do pedido ou do pagamento? Com ou sem cancelado?
2. **Mesmo período e fuso?** Compare por dia. Se quase todos os dias diferem e o total do mês quase bate, é **fuso**: vendas perto da meia-noite caíram no dia vizinho. Se só o primeiro ou o último dia difere, confira os **limites do intervalo** no filtro.
3. **Mesma quantidade de linhas?** Conte dos dois lados, por dia.
4. **Mesmas chaves?** Liste o que existe de um lado só.
5. **Mesmos valores?** Compare a soma e, depois, linha a linha nas chaves comuns.
```sql
SELECT COALESCE(o.dia, d.dia) AS dia, o.n AS origem, d.n AS destino, o.total - d.total AS diferenca
FROM (SELECT dia, COUNT(*) n, SUM(valor) total FROM origem GROUP BY dia) o
FULL JOIN (SELECT dia, COUNT(*) n, SUM(valor) total FROM destino GROUP BY dia) d ON o.dia = d.dia
WHERE o.n IS DISTINCT FROM d.n OR o.total IS DISTINCT FROM d.total;
```
`IS DISTINCT FROM` compara tratando nulo como valor. Com `<>`, um dia que falta em um dos lados não apareceria.
## Amostragem: qual e quando {3.4.4}
Doze clientes, e só dois são do Acre. Quatro vão para a amostra:
```desenho
fita([("Aleatória", "~SP +SP ~SP ~SP +SP ~AC ~SP +SP ~SP +SP ~SP ~AC", "nenhum do AC"), ("Estratificada", "~SP +SP ~SP ~SP +SP !AC ~SP ~SP ~SP +SP ~SP ~AC", "AC garantido"), ("Sistemática", "~SP ~SP +SP ~SP ~SP !AC ~SP ~SP +SP ~SP ~SP !AC", "um a cada três")], "A aleatória pode pular um grupo raro. A sistemática engana quando o dado tem um ritmo igual ao dela.")
```
| Técnica | Como | Quando |
| Aleatória simples | Todos têm a mesma chance | Dado homogêneo |
| Estratificada | Sorteia dentro de cada grupo | Há grupo raro que precisa aparecer |
| Sistemática | Um a cada N | Linha de produção, log sem padrão periódico |
| Por conglomerado | Sorteia lojas e pega tudo delas | Caro visitar todo mundo |
| Reservatório | Mantém K itens de um fluxo sem fim | Streaming, tamanho desconhecido |
# Desempenho
## O método: medir, isolar, mudar uma coisa {3.3.4 1.2.7}
```desenho
fluxo({"a": (0, 0, "rel", "Quando começou?", "gráfico de duração", "proc"), "b": (1, 0, "git", "O que mudou?", "código, volume, versão", "gov"), "c": (2, 0, "lupa", "Qual etapa?", "a mais longa", "proc"), "d": (3, 0, "graf", "Qual recurso?", "CPU, memória, rede", "proc"), "e": (4, 0, "ok", "Uma mudança", "e medir de novo", "store")}, ["a>b", "b>c", "c>d", "d>e"], "Mudar três coisas de uma vez pode até resolver. Mas você não saberá qual foi, nem o que pode desfazer.")
```
| O gráfico mostra | Suspeite de |
| Duração cresce um pouco por dia | Volume cresceu, ou relê tudo: falta partição ou bookmark |
| Salto de um dia para o outro | Mudança de código, versão ou schema |
| Picos em horário fixo | Disputa com outro job |
| Lento só às vezes | Partida fria, Spot interrompido, fila compartilhada |
## Skew: reconhecer e tratar em cada serviço {3.4.5 3.3.4}
| Serviço | Como aparece | Tratamento |
| Spark, no Glue e no EMR | Uma tarefa muito mais longa | AQE, broadcast, sal, separar a chave dominante |
| Redshift | `skew_rows` alto | Outra DISTKEY, ou `EVEN` |
| Kinesis | Shard quente | Chave com mais valores |
| DynamoDB | Partição quente | Sufixo, chave composta |
| Athena | Um arquivo enorme, bucket desigual | Dividir arquivos, outra coluna de bucket |
O caso mais comum é o **nulo**: todos os registros sem cliente vão para o mesmo lugar. Filtre antes de um `INNER JOIN` por igualdade se essas linhas puderem ser descartadas. Em um `LEFT JOIN`, removê-las do lado esquerdo pode alterar o resultado.
## Escolher o conserto pelo critério da questão {3.2.5 1.2.4 3.3.4}
A mesma falha tem respostas diferentes, conforme a última frase:
| Cenário: job do Glue lento | Resposta |
| “…com o **menor custo**” | Ler menos: partição, filtro, colunas |
| “…com o **menor esforço**” | Ligar Auto Scaling, atualizar a versão |
| “…no **menor tempo**” | Workers maiores ou em maior número |
| “…**sem alterar o código**” | Tipo de worker, parâmetros do job |
Leia primeiro a última frase. Depois, elimine as alternativas que resolvem o problema e ignoram o critério.
## Provisionado ou serverless {3.2.5 1.2.4 2.1.1}
Um exemplo com hora provisionada a 1,00 e hora serverless a 1,50, em um mês de 720 horas:
```desenho
grade(["Uso no mês", "Provisionado", "Serverless", "Mais barato"], [["30%, ou 216 h", "720", "+324", "serverless"], ["67%, ou 480 h", "720", "720", "empate"], ["90%, ou 648 h", "+720", "972", "provisionado"]], "O provisionado cobra ligado, com ou sem uso. A razão muda por serviço e região; o raciocínio é o mesmo.")
```
| Sinal na questão | Tende a |
| Uso constante e previsível, o dia todo | Provisionado, com reserva de 1 ou 3 anos |
| Picos, uso esporádico, carga nova e desconhecida | Serverless ou sob demanda |
| Menor esforço operacional | Serverless |
| Precisa ajustar versão, rede ou hardware | Provisionado |
# Manter pipelines
## Quando a nova tentativa piora tudo {3.3.6 1.1.9}
Vinte pedidos falham juntos, e o serviço aguenta 6 por segundo. Quando eles voltam?
```desenho
grade(["", "1 s", "2 s", "3 s", "4 s"], [["Todos esperam igual", "-20", "~0", "-20", "~0"], ["Espera com sorteio", "+4", "+6", "+5", "+5"]], "Sem sorteio, os vinte batem no mesmo instante e caem de novo. Isso é a tempestade de tentativas.")
```
Três defesas, que funcionam juntas:
- **Espera crescente com sorteio:** os clientes param de bater todos no mesmo instante.
- **Limite de tentativas e DLQ:** depois de algumas, guarda e segue.
- **Fila no meio:** o consumidor puxa no ritmo que aguenta, em vez de ser atropelado.
## Reprocessar um período sem medo {1.1.11 1.3.2 3.3.6}
Rodar de novo o dia 10 só é seguro se o job recebe a **data como parâmetro**:
```desenho
fita([("Recebe a data", "~dia_09 +dia_10 ~dia_11 ~hoje", "reescreve só o dia 10"), ("Usa “hoje”", "~dia_09 ~dia_10 ~dia_11 -hoje", "mexe no dia errado")])
```
1. **Pare** a agenda, ou garanta que a execução normal não toque nas mesmas partições.
2. Confira se a origem ainda **tem** o dado: retenção do stream, bronze no S3.
3. Rode para **um dia** e compare com o resultado antigo.
4. Rode o resto em blocos, com limite de paralelismo.
5. Avise quem consome: os números vão mudar.
## Roteiro de plantão {3.3.6 3.1.2 3.3.3}
```desenho
linha([("0 a 5 min", "Entender", "Qual fluxo, qual etapa, qual mensagem?", "proc"), ("5 a 10 min", "Avisar", "Afeta quem? Avise já, mesmo sem a causa", "move"), ("10 a 30 min", "Agir", "Passageiro? Retome. Permanente? Isole", "gov"), ("Depois", "Aprender", "Causa escrita, alarme e teste que faltaram", "store")])
```
# Juntar tudo
## Quatro arquiteturas que respondem a metade da prova {1.2.5 2.1.1 1.3.1}
```desenho
fita([("Lote barato", "=S3 +Glue =Parquet !Athena", ""), ("BI constante", "=S3 +COPY =Redshift !Quick", ""), ("Em segundos", "=Kinesis +Lambda_ou_Flink =DynamoDB", ""), ("Banco para análise", "=Aurora +Zero-ETL =Redshift", "")], "Verde guarda, azul processa e laranja mostra.")
```
| Necessidade | Caminho |
| Lote diário, barato, pouca gente | S3, Glue ou Athena CTAS, Parquet, Athena |
| BI pesado e constante | S3, `COPY`, Redshift, Amazon Quick |
| Evento em segundos | Kinesis, Lambda ou Flink, DynamoDB, e Firehose para o S3 |
| Banco da aplicação para análise | Zero-ETL, ou DMS com CDC, S3 em Iceberg, Athena |
## Serviços que se confundem {2.1.1 3.3.8 4.1.6}
| Par | Diferença em uma linha |
| Glue e EMR | Sem servidor e com catálogo, ou controle total do cluster |
| Athena e Redshift Spectrum | Sem cluster, ou junto das tabelas do Redshift |
| Data Streams e Firehose | Guarda e relê, ou entrega e esquece |
| SNS e SQS | Avisa todos, ou um processa |
| Step Functions e EventBridge | Controla a sequência, ou dispara |
| Macie e Lake Formation | Encontra, ou restringe |
| CloudTrail e CloudWatch | Quem fez, ou como está |
| AWS Config e Well-Architected Tool | O Config registra configurações de recursos. O Well-Architected Tool orienta a revisão de riscos da arquitetura e o plano de melhoria |
| DMS e DataSync | Banco, ou arquivos |
| Secrets Manager e Parameter Store | Gira senha, ou guarda configuração |
| DataBrew e Data Wrangler | Limpeza geral, ou preparo para modelo |
# Na hora da prova
## Como eliminar alternativas
- **Cria código** para o que um serviço já faz? Elimine, se a questão pede menor esforço.
- **Copia dados** sem necessidade? Elimine, se existe leitura direta.
- **Usa EC2** sem motivo? Quase sempre errada.
- **Resolve outra coisa?** Multi-AZ não acelera, criptografia não controla acesso, DLQ não evita falha.
- **Duas parecem certas?** A diferença está no critério, ou em uma palavra como “existente”, “sem alterar”, “quase”.
