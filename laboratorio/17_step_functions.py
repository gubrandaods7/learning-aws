"""Tema 17. Uma máquina de estados que decide, grava e avisa, executada no moto."""
import boto3, json, time
from moto import mock_aws
mock = mock_aws(config={"stepfunctions": {"execute_state_machine": True}}); mock.start(); R = "us-east-1"
iam = boto3.client("iam", R); papel = iam.create_role(RoleName="sfn", AssumeRolePolicyDocument="{}")["Role"]["Arn"]
db = boto3.client("dynamodb", R); db.create_table(TableName="cargas", KeySchema=[dict(AttributeName="id", KeyType="HASH")], AttributeDefinitions=[dict(AttributeName="id", AttributeType="S")], BillingMode="PAY_PER_REQUEST")
sqs = boto3.client("sqs", R); fila = sqs.create_queue(QueueName="quarentena")["QueueUrl"]
#@ fluxo
fluxo = {
  "StartAt": "DadosBons",
  "States": {
    "DadosBons": {"Type": "Choice",
      "Choices": [{"Variable": "$.ruins", "NumericGreaterThan": 10, "Next": "Quarentena"}],
      "Default": "Registra"},
    "Registra": {"Type": "Task", "Resource": "arn:aws:states:::dynamodb:putItem", "TimeoutSeconds": 60,
      "Parameters": {"TableName": "cargas",
                     "Item": {"id": {"S.$": "$.carga"}, "situacao": {"S": "PUBLICADA"}}},
      "End": True},
    "Quarentena": {"Type": "Task", "Resource": "arn:aws:states:::sqs:sendMessage", "TimeoutSeconds": 60,
      "Parameters": {"QueueUrl": fila, "MessageBody.$": "$.carga"},
      "Next": "Falhou"},
    "Falhou": {"Type": "Fail", "Error": "QualidadeBaixa", "Cause": "Mais de 10 linhas ruins"}}}
#@
sf = boto3.client("stepfunctions", R); arn = sf.create_state_machine(name="carga", definition=json.dumps(fluxo), roleArn=papel)["stateMachineArn"]
print("@@ execucoes")
for ent in ({"carga": "2027-02-13", "ruins": 2}, {"carga": "2027-02-14", "ruins": 35}):
    e = sf.start_execution(stateMachineArn=arn, name=f"carga-{ent['carga']}", input=json.dumps(ent))["executionArn"]
    for _ in range(60):
        r = sf.describe_execution(executionArn=e)
        if r["status"] != "RUNNING": break
        time.sleep(.25)
    h = [x["stateEnteredEventDetails"]["name"] for x in sf.get_execution_history(executionArn=e)["events"] if "stateEnteredEventDetails" in x]
    print(ent["carga"], f"ruins={ent['ruins']:<3}", " > ".join(h), "|", r["status"], r.get("error", ""))
print("na tabela:", [i["id"]["S"] for i in db.scan(TableName="cargas")["Items"]]); print("na fila:  ", [m["Body"] for m in sqs.receive_message(QueueUrl=fila).get("Messages", [])])
