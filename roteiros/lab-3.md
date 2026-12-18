# Lambda que busca os dados
## O que você monta
Uma coleta diária e sem servidor da cotação do dólar, na API pública do Banco Central, com fila para as falhas e aviso por e-mail.
```desenho
fluxo({"s": (0, 0, "rel", "Scheduler", "todo dia, 7h30", "move"), "l": (1, 0, "raio", "Lambda", "coleta_dolar", "proc"), "b": (2, 0, "balde", "S3", "bronze/dolar/", "store"), "q": (1, 1, "fila", "SQS", "dolar-falhas", "bad"), "a": (2, 1, "alerta", "Alarme", "fila com mensagem", "bad"), "e": (3, 1, "carta", "SNS", "e-mail", "n")}, ["s>l", "l>b", "l>q|falhou|r", "q>a", "a>e"], "O horário usa o fuso de São Paulo, que a regra cron comum do EventBridge não aceita.", gy=46)
```
| Item | Valor |
| Tempo | 3 horas |
| Custo | Deve caber na faixa gratuita |
| Temas | 10, 17, 18, 21 |
## 1. A função {1.1.4 3.1.8 3.1.3}
```arquivo
laboratorio/aws/coleta_dolar.py
```
Repare em três escolhas: o dia entra por parâmetro, para poder **reprocessar**; o nome do arquivo é fixo, para ser **idempotente**; e a resposta é gravada **crua**.
## 2. Papel, fila e função {4.1.4 4.2.6 1.3.4}
```bash
# Em um terminal novo, recupere os recursos do Lab 1
export CONTA=$(aws sts get-caller-identity --query Account --output text)
export BUCKET=loja-lake-$CONTA
export CHAVE=$(aws kms describe-key --key-id alias/loja-lake --query KeyMetadata.KeyId --output text)
aws sqs create-queue --queue-name dolar-falhas --attributes MessageRetentionPeriod=1209600
aws iam create-role --role-name coleta-dolar --assume-role-policy-document file://confia-lambda.json
sed "s/BUCKET/$BUCKET/; s/CONTA/$CONTA/g; s/CHAVE/$CHAVE/" papel-lambda.json > /tmp/papel.json
aws iam put-role-policy --role-name coleta-dolar --policy-name minimo --policy-document file:///tmp/papel.json

zip -q coleta.zip coleta_dolar.py; sleep 10                        # o papel leva alguns segundos para valer
aws lambda create-function --function-name coleta-dolar --runtime python3.13 --timeout 30 --memory-size 256 \
  --handler coleta_dolar.handler --zip-file fileb://coleta.zip \
  --role arn:aws:iam::$CONTA:role/coleta-dolar --environment "Variables={BUCKET=$BUCKET}"
aws lambda put-function-event-invoke-config --function-name coleta-dolar --maximum-retry-attempts 2 \
  --destination-config "{\"OnFailure\":{\"Destination\":\"arn:aws:sqs:us-east-1:$CONTA:dolar-falhas\"}}"
aws logs put-retention-policy --log-group-name /aws/lambda/coleta-dolar --retention-in-days 14 || true
```
Se o último comando disser que o grupo não existe, rode-o de novo depois da primeira execução.
## 3. Testar e preencher o passado {1.1.11}
```bash
aws lambda invoke --function-name coleta-dolar --cli-binary-format raw-in-base64-out \
  --payload '{"dia":"2026-12-10"}' saida.json && cat saida.json
for d in 2026-12-{01..18}; do aws lambda invoke --function-name coleta-dolar \
  --cli-binary-format raw-in-base64-out --payload "{\"dia\":\"$d\"}" /dev/null --query StatusCode; done
aws s3 ls s3://$BUCKET/bronze/dolar/ --recursive
```
Só aparecem dias úteis. Nos outros, a função responde com zero linhas.
## 4. Agendar {1.1.5 3.1.9}
No console do **EventBridge Scheduler**, crie a agenda `coleta-dolar`: `cron(30 7 ? * TUE-SAT *)`, fuso **America/Sao_Paulo**, sem janela flexível, destino Lambda `coleta-dolar`, com entrada `{}`. De terça a sábado, porque cada execução busca o dia anterior.
## 5. Avisar {3.3.3 1.3.4}
```bash
TOPICO=$(aws sns create-topic --name avisos-lab --query TopicArn --output text)
aws sns subscribe --topic-arn $TOPICO --protocol email --notification-endpoint SEU_EMAIL    # confirme no e-mail
aws cloudwatch put-metric-alarm --alarm-name dolar-falhou --namespace AWS/SQS \
  --metric-name ApproximateNumberOfMessagesVisible --dimensions Name=QueueName,Value=dolar-falhas \
  --statistic Maximum --period 300 --evaluation-periods 1 --threshold 0 \
  --comparison-operator GreaterThanThreshold --alarm-actions $TOPICO
```
## Quebre de propósito
Anote o valor de `BUCKET` e troque-o na função por um bucket inexistente. Espere a atualização e repita a chamada do passo 3 com `--invocation-type Event` e um dia que retornou cotação. Sem cotação, a função termina antes de gravar. Após as tentativas, procure o erro em `responsePayload` na fila e confira o alarme.
Depois repita com a chamada síncrona. A fila **não** recebe nada. Entendeu por quê? O destino só vale para chamada assíncrona. Restaure `BUCKET` e confirme que a coleta voltou a funcionar.
## Você terminou quando
- A falha chegou sozinha ao seu e-mail.
- Explica por que o papel não precisa de `s3:*`.
- Se não for usar, **desative a agenda**.
