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
A regra: se algum alarme ou sistema depende daquele log, Standard. Se é só para investigar quando algo der errado, Essentials.
Outras economias: reduzir o nível de `DEBUG` para `INFO`, definir **retenção** em todo grupo e mandar o que passa de 30 dias para o S3.
## Levar o log para fora {4.4.2 3.3.1 3.3.7 4.4.5}
| Caminho | Atraso | Use para |
| Assinatura para o Firehose | Segundos a minutos | Arquivo contínuo no S3, de muitos grupos e contas |
| Assinatura para a Lambda ou Kinesis | Segundos | Reagir a cada linha |
| `CreateExportTask` | Horas | Exportação única de um período |
| Integração com S3 Tables | Minutos | Consultar logs com Athena, em tabela Iceberg |
Para reunir **várias contas**, crie um destino na conta de segurança e assine os grupos das outras. A **proteção de dados** do CloudWatch Logs mascara CPF, e-mail e cartão já na chegada. Só quem tem `logs:Unmask` vê o original.
## Consultas do Logs Insights {3.3.8 4.4.4}
```text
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
3. Ligue a **validação de integridade**, que assina os arquivos.
4. Use Object Lock em modo compliance, com o prazo da norma.
5. Cifre com chave KMS própria.
6. Ligue **eventos de dados** só para os buckets e tabelas sensíveis. Eles são volumosos e pagos.
Com seletores avançados, dá para registrar só `DeleteObject`, ou só um prefixo.
## Consultar a trilha no Athena {3.3.5 4.4.4 4.4.3}
```sql
-- Quem leu a pasta de clientes na última semana, e quantas vezes
SELECT useridentity.sessioncontext.sessionissuer.username AS papel,
       sourceipaddress, count(*) AS leituras
FROM cloudtrail_logs
WHERE eventname = 'GetObject'
  AND json_extract_scalar(requestparameters, '$.key') LIKE 'prata/clientes/%'
  AND timestamp BETWEEN '2027/02/10' AND '2027/02/17'        -- partição projetada
GROUP BY 1, 2 ORDER BY leituras DESC;
```
O console do CloudTrail cria essa tabela com projeção de partições. Sem partição, cada consulta lê todo o histórico.
O **CloudTrail Lake** faz o mesmo com SQL próprio, sem S3 nem Athena, e reúne eventos de fora da AWS. Na prova, “consulta centralizada de auditoria com o menor esforço” ainda aponta para ele, mesmo fechado a clientes novos.
## Log de auditoria de cada serviço {3.3.1 4.4.5 3.3.2}
| Serviço | O que ligar | Responde |
| S3 | Eventos de dados, ou log de acesso do servidor | Quem leu o objeto |
| Redshift | Log de auditoria, com `enable_user_activity_logging` | Quem rodou qual consulta |
| RDS | Auditoria do motor, como `pgaudit` | Quem mudou a linha |
| Athena | Histórico do workgroup e CloudTrail | Quem consultou e quanto leu |
| Lake Formation | CloudTrail, evento `GetDataAccess` | Quem recebeu acesso a qual coluna |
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
