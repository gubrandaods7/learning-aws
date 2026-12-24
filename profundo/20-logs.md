# CloudWatch
## CloudWatch {3.3.2 4.4.2}
- **Métricas** são números no tempo. **Alarmes** vigiam um limite e acionam SNS, Lambda ou Auto Scaling.
- **Logs** ficam em grupos e, por padrão, **nunca vencem**. Defina a retenção, ou a conta cresce sem parar.
- **Filtro de métrica** transforma texto de log em número: conte “ERROR” e crie um alarme.
- **Assinatura** envia logs em tempo real para Lambda, Kinesis, Firehose ou OpenSearch.
- **Logs Insights** consulta os logs com linguagem própria e cobra pelo que lê.
## Classes de log e custo {4.4.2 1.2.4 3.3.7}
| | Standard | Essentials (antes, Infrequent Access) |
| Preço para receber | Cheio | Menor |
| Guardar e consultar | Igual | Igual |
| Filtro de métrica | Sim | Não |
| Assinatura em tempo real | Sim | Não |
| Métrica embutida (EMF) | Sim | Não |
| Insights e exportação ao S3 | Sim | Sim |
| Mascarar dado sensível | Sim | Sim |
| Trocar a classe depois | Não | Não |
Memória e espaço em disco de uma instância EC2 **não** aparecem sozinhos no CloudWatch. Instale o **agente do CloudWatch**, que também envia os arquivos de log.
A regra: se algum alarme ou sistema depende daquele log, Standard. Se é só para investigar quando algo der errado, Essentials.
Outras economias: reduzir o nível de `DEBUG` para `INFO`, definir **retenção** em todo grupo e mandar o que passa de 30 dias para o S3.
## Seguir uma carga por vários serviços {3.3.2 3.3.7}
Uma carga passa por três serviços, e cada um escreve no seu log. Com o mesmo `run_id` em todos, uma busca conta a história:
```desenho
grade(["hora", "serviço", "run_id", "mensagem"], [["06:00", "Step Functions", "+carga-42", "início"], ["06:02", "Glue", "+carga-42", "1.000 linhas lidas"], ["06:09", "Glue", "+carga-42", "!3 linhas rejeitadas"], ["06:10", "Athena", "+carga-42", "tabela atualizada"]])
```
Em produção, crie o grupo de logs com retenção definida e conceda ao papel da aplicação permissão para criar fluxos e gravar eventos nesse grupo. Registre em JSON o mesmo `run_id` na orquestração, no job e no log que contém o ID da consulta. Não registre senhas nem dados pessoais.
## Consultas do Logs Insights {3.3.2 3.3.7 3.3.8 4.4.4}
```text
# Selecione os grupos da orquestração e do job
fields @timestamp, @log, run_id, etapa, query_id
| filter run_id = "carga-42"
| sort @timestamp asc

# 20 execuções mais lentas da Lambda, com a memória usada
filter @type = "REPORT"
| stats max(@duration) as ms, max(@maxMemoryUsed) / 1048576 as mb by @requestId
| sort ms desc | limit 20

# erros por job a cada 15 minutos, extraindo o nome do texto
parse @message "job=* status=*" as job, status
| filter status = "ERRO"
| stats count() as erros by job, bin(15m)
```
A cobrança é por GB lido. Escolha o menor intervalo de tempo e só os grupos necessários.
## Criar métrica a partir do código {3.3.2 3.3.7}
Há três formas de transformar o que o job sabe em um número no CloudWatch:
| Forma | Como | Quando |
| Filtro de métrica | Conta um padrão no texto do log | Você não pode mudar o código |
| `PutMetricData` | Chamada de API | Poucos pontos por minuto |
| Formato embutido (EMF) | Escreve um JSON no log, e vira métrica | Lambda e volume alto, sem chamada extra |
No **EMF** (Embedded Metric Format), a linha de log já diz qual campo é métrica:
```json
{"_aws": {"Timestamp": 1803027600000, "CloudWatchMetrics": [{
    "Namespace": "Lake", "Dimensions": [["job"]],
    "Metrics": [{"Name": "rejeitados", "Unit": "Count"}]}]},
 "job": "pedidos-prata", "run_id": "carga-42", "rejeitados": 3}
```
O `job` é dimensão, e o `run_id` fica só como campo de busca. Usá-lo como dimensão criaria uma série por execução.
## Levar o log para fora {4.4.2 3.3.1 3.3.7 4.4.5}
| Caminho | Atraso | Use para |
| Assinatura para o Firehose | Segundos a minutos | Arquivo contínuo no S3, de muitos grupos e contas |
| Assinatura para a Lambda ou Kinesis | Segundos | Reagir a cada linha |
| `CreateExportTask` | Horas | Exportação única de um período |
| Integração com S3 Tables | Minutos | Consultar logs com Athena, em tabela Iceberg |
Para reunir **várias contas**, crie um destino na conta de segurança e assine os grupos das outras. A **proteção de dados** do CloudWatch Logs procura CPF, e-mail e cartão nos eventos novos e mostra o valor mascarado em toda saída: Logs Insights, filtros de métrica e assinaturas. Só quem tem `logs:Unmask` vê o original.
## Alarmes que não atrapalham {3.3.3 3.3.2}
Um alarme de “3 de 5 períodos” ignora o soluço e pega o problema:
```desenho
fita([("Pico isolado", "~normal ~normal !alto ~normal ~normal", "não toca"), ("Problema real", "~normal !alto !alto ~normal !alto", "toca")])
```
| Recurso | Evita |
| “3 de 5 períodos” | Alarme por um pico isolado |
| Tratar dado ausente como violação | Silêncio quando o pipeline para de enviar |
| **Alarme composto** | Dez avisos para a mesma causa |
| **Detecção de anomalia** | Limite fixo em métrica que varia com a hora |
| Conta de métrica | Alarme de porcentagem: erros ÷ chamadas |
```desenho
fluxo({"m": (0, 0, "graf", "Métrica", "erros por minuto", "proc"), "a": (1, 0, "alerta", "Alarme", "3 de 5 períodos", "bad"), "s": (2, 0, "sino", "SNS", "tópico do time", "move"), "e": (3, 0, "carta", "E-mail e chat", "pessoas", "n"), "l": (3, 1, "raio", "Lambda", "corrige sozinha", "proc")}, ["m>a", "a>s", "s>e", "s>l"], "Mudança de estado de job do Glue e de consulta do Athena nem precisa de métrica: chega pronta no EventBridge.")
```
## O que vigiar em cada serviço {3.3.2 3.3.4}
| Serviço | Sinal principal |
| Glue | Estado do job no EventBridge, memória do driver e dos executores, Spark UI |
| Kinesis | `GetRecords.IteratorAgeMilliseconds`, `WriteProvisionedThroughputExceeded` |
| Lambda | `Errors`, `Throttles`, `Duration`, `ConcurrentExecutions` |
| Redshift | `CPUUtilization`, tempo na fila do WLM, `SYS_QUERY_HISTORY` |
| SQS | `ApproximateAgeOfOldestMessage`, tamanho da DLQ |
| Step Functions | `ExecutionsFailed`, `ExecutionsTimedOut` |
**Quatro perguntas** servem para qualquer pipeline:
- **Chegou?** Hora do último dado.
- **Chegou inteiro?** Linhas de hoje contra a média.
- **Está certo?** Nota de qualidade.
- **Quanto custou?** DPU-hora ou TB lidos, por execução.
Sem essas quatro, o primeiro a descobrir o problema é quem usa o painel.
# Auditoria
## CloudTrail {4.4.1 3.3.5}
| Tipo de evento | Exemplo | Ligado por padrão? |
| De gerenciamento | Criar bucket, mudar política | Sim, 90 dias no histórico de eventos |
| De dados | `GetObject` no S3, chamada de Lambda | Não. Ligue e pague por volume |
| Insights | Pico anormal de chamadas | Não |
Para guardar além de 90 dias, crie uma **trilha** que grave no S3. A **validação de integridade** gera resumos assinados para verificar se os arquivos foram alterados. Uma trilha da organização cobre todas as contas.
## Ler um evento do CloudTrail {3.3.5 4.4.1}
```desenho
grade(["Campo", "No evento", "Responde"], [["eventTime", "2027-02-17T17:03Z", "quando"], ["userIdentity", "!user/leo", "quem"], ["eventName", "!DeleteTable", "o que fez"], ["requestParameters", "!prata.clientes", "em qual recurso"], ["sourceIPAddress", "203.0.113.7", "de onde"], ["errorCode", "vazio", "deu certo; se falhasse, o motivo"]], "Leo apagou a tabela prata.clientes às 14h03 de Brasília.")
```
Papel assumido esconde a pessoa. Procure o `AssumeRole` anterior, ou exija `sourceIdentity`, que acompanha a pessoa de papel em papel.
## Montar uma trilha que serve de prova {4.4.1 3.3.1 3.3.5 4.5.4}
1. Crie uma **trilha da organização**, em todas as regiões.
2. Grave em um bucket de uma **conta separada**, que os administradores comuns não acessam.
3. Ligue a **validação de integridade** para gerar resumos assinados. Para verificar um período, execute `aws cloudtrail validate-logs` com o ARN da trilha e a data inicial.
4. Use Object Lock em modo compliance, com o prazo da norma.
5. Cifre com chave KMS própria.
6. Ligue **eventos de dados** só para os buckets e tabelas sensíveis. Eles são volumosos e pagos.
Com seletores avançados, dá para registrar só `DeleteObject`, ou só um prefixo.
## Consultar a trilha no Athena {3.3.1 3.3.5 4.4.4 4.4.3}
```sql
-- Leituras bem-sucedidas no prefixo de clientes durante sete dias em UTC
SELECT useridentity.arn AS identidade,
       sourceipaddress, count(*) AS leituras
FROM cloudtrail_logs
WHERE eventname = 'GetObject'
  AND json_extract_scalar(requestparameters, '$.key') LIKE 'prata/clientes/%'
  AND errorcode IS NULL
  AND json_extract_scalar(requestparameters, '$.bucketName') = 'loja-lake'
  AND eventtime >= '2027-02-10T00:00:00Z' AND eventtime < '2027-02-17T00:00:00Z'
GROUP BY 1, 2 ORDER BY leituras DESC;
```
A tabela criada pelo console do CloudTrail **não tem partições**. Ajuste o nome da tabela e do bucket. Para `GetObject`, os eventos de dados do bucket precisam estar habilitados no período. Filtrar `eventtime` seleciona as linhas. Para reduzir os arquivos lidos no S3, configure a projeção de partições e filtre também a coluna de partição definida no DDL.
## CloudTrail Lake {4.4.3}
**CloudTrail Lake:** repositório gerenciado e imutável, com consulta SQL e retenção de até cerca de 10 anos. Continua no guia da prova, mas **não aceita novos clientes desde 31 de maio de 2026**. Na sua conta nova, use trilha, S3 e Athena.
No **CloudTrail Lake**, a consulta usa o ID de um repositório de eventos (**event data store**). Se a organização já usa o serviço, troque o identificador abaixo pelo ID do repositório que cobre as contas e o período da auditoria.
```sql
SELECT recipientAccountId, userIdentity.arn, eventTime, eventName
FROM <ID_DO_REPOSITORIO>
WHERE eventSource = 'iam.amazonaws.com'
  AND eventName IN ('PutRolePolicy', 'AttachRolePolicy')
  AND eventTime >= '2027-02-01 00:00:00' AND eventTime < '2027-03-01 00:00:00'
ORDER BY eventTime DESC
```
A consulta mostra a conta, quem chamou a API, quando e qual operação foi solicitada. Verifique o erro do evento antes de concluir que a alteração ocorreu. O serviço fechou a novos clientes em 31/05/2026. Para uma conta nova, pratique com trilha no S3 e Athena.
## Log de auditoria de cada serviço {3.3.1 4.4.5 3.3.2}
| Serviço | O que ligar | Responde |
| S3 | Eventos de dados, ou log de acesso do servidor | Quem leu o objeto |
| Redshift | Log de auditoria, com `enable_user_activity_logging` | Quem rodou qual consulta |
| RDS | Auditoria do motor, como `pgaudit` | Quem mudou a linha |
| Athena | Histórico do workgroup e CloudTrail | Quem consultou e quanto leu |
| Lake Formation | CloudTrail, evento `GetDataAccess` | Qual identidade pediu acesso. Cruze com o SQL para investigar as colunas |
| API Gateway | Log de acesso e de execução | Quem chamou e o que voltou |
| EMR | Logs no S3, definidos **na criação** | O que aconteceu no job |
## AWS Config {4.5.4}
Grava cada mudança de configuração e avalia **regras**, como “todo bucket deve ter criptografia”. Pode corrigir sozinho com documentos do Systems Manager. Não impede a ação: ele detecta. Quem impede é o IAM ou a SCP.
## Config, CloudTrail ou CloudWatch {4.5.4 3.3.2}
| Pergunta | Serviço |
| O bucket está público **agora**? Desde quando? | Config |
| **Quem** o deixou público? | CloudTrail |
| Quantas requisições ele recebeu? | CloudWatch |
| Todos os buckets seguem a regra, em todas as contas? | Config, com agregador |
| Como era a configuração em 3 de fevereiro? | Config, linha do tempo |
Um **pacote de conformidade** junta dezenas de regras do Config para uma norma. A **correção automática** usa documentos do Systems Manager: religar a criptografia, fechar o acesso público.
## Analisar logs: qual ferramenta {3.3.8 4.4.4 4.4.5}
| Situação | Ferramenta |
| Investigar agora logs que estão no CloudWatch | Logs Insights |
| Consultas eventuais em logs antigos no S3 | Athena |
| Busca textual e painéis em tempo real | OpenSearch |
| Terabytes por dia, processamento pesado | EMR |
| Ver onde uma requisição demorou entre serviços | X-Ray |
# Na hora da prova
## Pegadinhas deste tema
- **Retenção padrão do CloudWatch Logs é infinita.** E é cobrada todo mês.
- **O histórico do CloudTrail guarda 90 dias** e só eventos de gerenciamento. `GetObject` não está lá.
- **Config não impede nada.** Detecta, e pode corrigir depois.
- **Logs do EMR** precisam de destino no S3 antes de criar o cluster.
- **X-Ray** está fora do escopo desta prova. Se aparecer, costuma ser distração.
