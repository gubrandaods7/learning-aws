# Step Functions a fundo
## Os estados e quando usar {1.3.1 1.3.3 3.1.1}
| Estado | Faz | Exemplo no pipeline |
| `Task` | Chama um serviço | Rodar job do Glue |
| `Choice` | Decide por uma condição | Arquivo vazio? Encerra |
| `Parallel` | Ramos diferentes ao mesmo tempo | Carregar clientes e produtos juntos |
| `Map` | A mesma coisa para cada item | Uma execução por tabela |
| `Wait` | Espera um tempo ou uma data | Tentar de novo às 6h |
| `Pass`, `Succeed`, `Fail` | Ajusta dados, encerra | Falhar com mensagem clara |
Mais de **200 serviços** são chamados direto, sem Lambda no meio. Uma Lambda que só repassa uma chamada é custo e código à toa, e a questão gosta de oferecer essa alternativa.
## Erro: repetir, desviar, retomar {1.3.2 3.1.2 1.3.4}
```json
"CarregaPedidos": {
  "Type": "Task",
  "Resource": "arn:aws:states:::glue:startJobRun.sync",
  "Parameters": {"JobName": "pedidos-prata"},
  "TimeoutSeconds": 3600,
  "Retry": [{"ErrorEquals": ["Glue.ConcurrentRunsExceededException", "States.Timeout"],
             "IntervalSeconds": 60, "MaxAttempts": 3, "BackoffRate": 2, "JitterStrategy": "FULL"}],
  "Catch": [{"ErrorEquals": ["States.ALL"], "Next": "AvisaTime"}],
  "Next": "ConfereQualidade"
}
```
- `Retry` vem antes de `Catch`. Só depois de esgotar as tentativas o fluxo desvia.
- Defina `TimeoutSeconds` para detectar uma etapa travada. Antes de repetir, confira se o serviço já gravou parte da saída.
- **Redrive** retoma uma execução Standard elegível no estado que falhou. Se um `Catch` desviou para um aviso e o fluxo terminou em `Fail`, o redrive entra em `Fail` de novo. Corrija a causa e inicie outra execução segura para o mesmo lote.
- Para erro de regra de negócio, não repita. Tentar três vezes um arquivo corrompido não o conserta.
## Map distribuído {1.3.2 1.4.10}
```desenho
fluxo({"s": (0, 1, "balde", "S3", "2 milhões de arquivos", "store"), "m": (1, 1, "loop", "Map distribuído", "lotes de 100", "gov"), "a": (2, 0, "raio", "Execução 1", "", "proc"), "b": (2, 1, "raio", "Execução 2", "", "proc"), "c": (2, 2, "raio", "até 10.000", "ao mesmo tempo", "proc"), "r": (3, 1, "balde", "S3", "resultado e falhas", "store")}, ["s>m", "m>a", "m>b", "m>c", "a>r", "b>r", "c>r"], "Cada lote vira uma execução filha. Dá para tolerar uma porcentagem de falhas e limitar quantas rodam juntas.")
```
O `Map` comum, chamado *inline*, vai até cerca de 40 ao mesmo tempo. O distribuído vai a **10 mil**. Baixe a concorrência se do outro lado houver um banco.
# Airflow (MWAA)
## Ler uma DAG {3.1.1 3.1.2 1.4.3}
```python
with DAG("vendas_diario", schedule="0 6 * * *", start_date=datetime(2027, 1, 1),
         catchup=False, max_active_runs=1,
         default_args={"retries": 3, "retry_delay": timedelta(minutes=5)}) as dag:
    espera = S3KeySensor(task_id="espera_arquivo", deferrable=True,
                         bucket_key="s3://loja-lake/entrada/{{ ds }}/pronto.txt")
    glue = GlueJobOperator(task_id="prata", job_name="vendas-prata",
                           script_args={"--dia": "{{ ds }}"})
    espera >> glue
```
| Termo | Cuidado |
| `catchup` | Com `True`, ligar uma DAG com data antiga dispara todas as execuções passadas |
| `{{ ds }}` | A data **lógica** da execução, que não muda se você rodar de novo depois. É o que permite reprocessar um dia. Com `cron` diário, no Airflow 2 ela é o dia anterior, o do dado. No Airflow 3, por padrão, é o dia em que a DAG dispara |
| Sensor | Ocupa um worker enquanto espera. Com `deferrable`, não |
| XCom | Passa valores pequenos entre tarefas. Nunca o dado |
| Conexões e variáveis | Guarde no Secrets Manager |
## Manter o ambiente {3.1.2 3.3.4 4.1.5}
O **MWAA Serverless** roda fluxos do Airflow sem um ambiente ligado o tempo todo, com permissão IAM separada por fluxo.
| Problema | Causa comum |
| DAG não aparece | Erro de importação, ou arquivo fora da pasta `dags/` do bucket |
| Tarefas presas em fila | Poucos workers: aumente o máximo, ou a classe do ambiente |
| Agendador lento | Centenas de DAGs, ou código pesado **fora** das tarefas |
| Ambiente não é criado | VPC sem saída: precisa de NAT ou endpoints, em duas sub-redes privadas |
| Biblioteca não instala | Conflito no `requirements.txt` com as versões do Airflow |
Os logs saem separados no CloudWatch: agendador, workers, processador de DAGs, servidor web e tarefas.
# Eventos e mensagens
## EventBridge por partes {1.1.5 1.1.6 3.1.9}
| Peça | Faz |
| **Barramento** | Recebe eventos da AWS, seus ou de parceiros |
| **Regra** | Filtra por conteúdo e manda para até 5 destinos |
| **Scheduler** | Agenda com fuso, janela flexível e execução única. Prefira a ele no lugar da regra com cron |
| **Pipes** | Liga uma origem (SQS, Kinesis, DynamoDB Streams, MSK) a um destino, com filtro e enriquecimento |
| **Arquivo e replay** | Guarda eventos e reenvia um período |
Em setembro de 2026, a AWS lançou um **barramento novo**: no lugar de regras, cada consumidor cria o próprio **assinante**. Ele guarda os eventos de 24 horas a 1 ano e pode entregar em ordem. O barramento de regras continua e agora se chama *Classic*. Na prova, conte com regras, arquivo e replay.
Um `cron` da AWS tem **seis** campos: `cron(30 6 ? * MON-FRI *)`. Dia do mês e dia da semana não podem ser usados juntos: um dos dois vira `?`. O Scheduler aceita `America/Sao_Paulo`, e a regra comum só UTC.
Para agendar **crawler e job do Glue**, há três formas: gatilho do próprio Glue, EventBridge Scheduler ou o orquestrador. Se existe dependência entre eles, use a terceira.
## SNS e SQS juntos {1.3.4 3.3.3 1.1.10}
```desenho
fluxo({"e": (0, 1, "balde", "Arquivo chegou", "S3", "store"), "t": (1, 1, "sino", "Tópico SNS", "um aviso", "move"), "a": (2, 0, "fila", "Fila do faturamento", "", "move"), "b": (2, 1, "fila", "Fila do estoque", "", "move"), "c": (2, 2, "carta", "E-mail", "do time", "n")}, ["e>t", "t>a", "t>b", "t>c"], "Cada sistema lê no próprio ritmo. Se o estoque cair, a fila dele guarda, e o faturamento não percebe.")
```
- **Filtro de assinatura** no SNS: cada fila só recebe o que interessa.
- **SQS FIFO:** ordem por `MessageGroupId` e sem duplicata em 5 minutos. Vazão menor, que sobe com o modo de alta vazão. Sem ele, são 300 chamadas por segundo, ou 3.000 mensagens em lotes de 10.
- **Fila de erros (DLQ):** é do mesmo tipo da origem. Fila FIFO só aceita DLQ FIFO.
- **SNS FIFO:** para distribuir a várias filas FIFO sem perder a ordem nem duplicar. Não entrega em e-mail nem em endereço HTTP.
- No SQS, uma mensagem tem até **1 MiB**. No SNS, o padrão é **256 KiB**, e o tópico pode ser configurado para até 1 MiB. Acima disso, mande o endereço no S3.
- O SNS **não guarda**: se o destino estiver fora e não houver fila, a mensagem se perde depois das tentativas.
# Projetar
## Pipeline que aguenta falha {1.3.2 1.3.3 2.3.6}
| Qualidade | Como se consegue |
| Desempenho | Ramos em paralelo, carga incremental |
| Disponibilidade | Serviços regionais, sem servidor único |
| Escala | Fila entre as partes, serverless |
| Resiliência | Nova tentativa com espera e variação, DLQ, idempotência |
| Recuperação | Reprocessar por data, dado cru guardado, redrive |
A **variação aleatória** (jitter) na espera evita que mil execuções que falharam juntas tentem de novo juntas.
# Na hora da prova
## Pegadinhas deste tema
- **Express roda até 5 minutos.** Um fluxo que espera um job do Glue precisa ser Standard.
- **Standard cobra por transição.** Um laço que verifica a cada segundo custa caro. Use `.sync`.
- **MWAA para três etapas simples** é exagero. Step Functions ou Glue Workflow.
- **EventBridge não controla dependência.** Ele começa, e quem encadeia é o orquestrador.
- **SQS não empurra para vários.** Para isso existe o SNS na frente.
