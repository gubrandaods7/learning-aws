# CloudWatch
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
## Levar o log para fora {4.4.2 3.3.1 3.3.7 4.4.5}
| Caminho | Atraso | Use para |
| Assinatura para o Firehose | Segundos a minutos | Arquivo contínuo no S3, de muitos grupos e contas |
| Assinatura para a Lambda ou Kinesis | Segundos | Reagir a cada linha |
| `CreateExportTask` | Horas | Exportação única de um período |
| Integração com S3 Tables | Minutos | Consultar logs com Athena, em tabela Iceberg |
Para reunir **várias contas**, crie um destino na conta de segurança e assine os grupos das outras. A **proteção de dados** do CloudWatch Logs procura CPF, e-mail e cartão nos eventos novos e mostra o valor mascarado em toda saída: Logs Insights, filtros de métrica e assinaturas. Só quem tem `logs:Unmask` vê o original.
## Consultas do Logs Insights {3.3.2 3.3.7 3.3.8 4.4.4}
Em produção, crie o grupo de logs com retenção definida e conceda ao papel da aplicação permissão para criar fluxos e gravar eventos nesse grupo. Registre em JSON o mesmo `run_id` na orquestração, no job e no log que contém o ID da consulta. Não registre senhas nem dados pessoais.
Para contar registros rejeitados, publique `rejeitados` no **EMF** (Embedded Metric Format) com unidade Count e dimensão por job. O CloudWatch extrai a métrica do log. Mantenha `run_id` como campo de busca. Usá-lo como dimensão criaria uma série por execução. Teste com três rejeições e confira se a soma da métrica é 3.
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
## Alarmes que não atrapalham {3.3.3 3.3.2}
| Recurso | Evita |
| “3 de 5 períodos” | Alarme por um pico isolado |
| Tratar dado ausente como violação | Silêncio quando o pipeline para de enviar |
| **Alarme composto** | Dez avisos para a mesma causa |
| **Detecção de anomalia** | Limite fixo em métrica que varia com a hora |
| Conta de métrica | Alarme de porcentagem: erros ÷ chamadas |
```desenho
fluxo({"m": (0, 0, "graf", "Métrica", "erros por minuto", "proc"), "a": (1, 0, "alerta", "Alarme", "3 de 5 períodos", "bad"), "s": (2, 0, "sino", "SNS", "tópico do time", "move"), "e": (3, 0, "carta", "E-mail e chat", "pessoas", "n"), "l": (3, 1, "raio", "Lambda", "corrige sozinha", "proc")}, ["m>a", "a>s", "s>e", "s>l"], "Mudança de estado de job do Glue e de consulta do Athena nem precisa de métrica: chega pronta no EventBridge.")
```
# Auditoria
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
No **CloudTrail Lake**, a consulta usa o ID de um repositório de eventos (*event data store*). Se a organização já usa o serviço, troque o identificador abaixo pelo ID do repositório que cobre as contas e o período da auditoria.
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
## Config, CloudTrail ou CloudWatch {4.5.4 3.3.2}
| Pergunta | Serviço |
| O bucket está público **agora**? Desde quando? | Config |
| **Quem** o deixou público? | CloudTrail |
| Quantas requisições ele recebeu? | CloudWatch |
| Todos os buckets seguem a regra, em todas as contas? | Config, com agregador |
| Como era a configuração em 3 de fevereiro? | Config, linha do tempo |
Um **pacote de conformidade** junta dezenas de regras do Config para uma norma. A **correção automática** usa documentos do Systems Manager: religar a criptografia, fechar o acesso público.
# Na hora da prova
## Pegadinhas deste tema
- **Retenção padrão do CloudWatch Logs é infinita.** E é cobrada todo mês.
- **O histórico do CloudTrail guarda 90 dias** e só eventos de gerenciamento. `GetObject` não está lá.
- **Config não impede nada.** Detecta, e pode corrigir depois.
- **Logs do EMR** precisam de destino no S3 antes de criar o cluster.
- **X-Ray** está fora do escopo desta prova. Se aparecer, costuma ser distração.
