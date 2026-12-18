"""Tema 4. Uma tabela para a loja: chaves, índice e gravação que não repete. Roda no moto."""
import boto3, hashlib, collections
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from moto import mock_aws
mock = mock_aws(); mock.start()
db = boto3.resource("dynamodb", region_name="us-east-1")
#@ tabela
t = db.create_table(
    TableName="loja", BillingMode="PAY_PER_REQUEST",
    AttributeDefinitions=[dict(AttributeName=a, AttributeType="S") for a in ("pk", "sk", "situacao", "dia")],
    KeySchema=[dict(AttributeName="pk", KeyType="HASH"), dict(AttributeName="sk", KeyType="RANGE")],
    GlobalSecondaryIndexes=[dict(
        IndexName="por_situacao", Projection={"ProjectionType": "ALL"},
        KeySchema=[dict(AttributeName="situacao", KeyType="HASH"), dict(AttributeName="dia", KeyType="RANGE")])])
#@
#@ itens
t.put_item(Item={"pk": "CLI#9", "sk": "PERFIL", "nome": "Ana", "uf": "SP"})
for n, dia, sit, v in [(101, "2026-12-30", "ENTREGUE", 60), (102, "2027-01-05", "ENTREGUE", 120), (103, "2027-01-17", "ABERTO", 35)]:
    t.put_item(Item={"pk": "CLI#9", "sk": f"PED#{dia}#{n}", "dia": dia, "situacao": sit, "valor": v})
t.put_item(Item={"pk": "CLI#7", "sk": "PED#2027-01-16#104", "dia": "2027-01-16", "situacao": "ABERTO", "valor": 80})
#@
#@ perguntas
de = lambda **k: [(i["pk"], i["sk"]) for i in t.query(**k)["Items"]]
# 1. perfil e pedidos do cliente 9
tudo = de(KeyConditionExpression=Key("pk").eq("CLI#9"))
# 2. só os pedidos de janeiro
jan = de(KeyConditionExpression=Key("pk").eq("CLI#9") & Key("sk").begins_with("PED#2027-01"))
# 3. tudo o que está em aberto, de qualquer cliente
aber = de(IndexName="por_situacao", KeyConditionExpression=Key("situacao").eq("ABERTO"))
#@
print("@@ perguntas")
for n, r in (("cliente 9 inteiro", tudo), ("pedidos de janeiro", jan), ("abertos, pelo GSI", aber)): print(f"{n:19}", *[f"{a} {b}" if n.startswith("ab") else b for a, b in r], sep="  ")
#@ condicional
def grava(pedido):
    try:
        t.put_item(Item=pedido, ConditionExpression="attribute_not_exists(pk)")
        return "gravou"
    except ClientError as e:
        if e.response["Error"]["Code"] != "ConditionalCheckFailedException": raise
        return "já existia, ignorou"
#@
print("@@ condicional")
p = {"pk": "CLI#7", "sk": "PED#2027-01-18#105", "dia": "2027-01-18", "situacao": "ABERTO", "valor": 50}
print("1ª entrega do evento:", grava(p)); print("2ª entrega do evento:", grava(p))
print("@@ quente")
parte = lambda k, n=4: int(hashlib.md5(k.encode()).hexdigest(), 16) % n
def conta(chaves): c = collections.Counter(parte(k) for k in chaves); return [c[i] for i in range(4)]
N = 20000
print("chave = situacao          ", conta(["PAGO" if i % 20 else "ABERTO" for i in range(N)]))
print("chave = situacao#0 a #9   ", conta([("PAGO" if i % 20 else "ABERTO") + f"#{i % 10}" for i in range(N)]))
print("chave = cliente           ", conta([f"CLI#{i % 5000}" for i in range(N)]))
