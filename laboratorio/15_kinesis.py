"""Tema 15. Para qual shard vai cada chave, e como reenviar só o que falhou. Roda no moto."""
import boto3, collections, hashlib, json, random
from moto import mock_aws
mock = mock_aws(); mock.start()
k = boto3.client("kinesis", region_name="us-east-1"); k.create_stream(StreamName="vendas", ShardCount=4)
def por_shard(chave):
    c = collections.Counter()
    for i in range(0, 2000, 500):
        r = k.put_records(StreamName="vendas", Records=[dict(Data=b"x", PartitionKey=chave(j)) for j in range(i, i + 500)])
        c.update(x["ShardId"][-1] for x in r["Records"])
    return [c[str(i)] for i in range(4)]
print("@@ chaves"); print(f"{'chave':14}{'shard 0':>9}{'shard 1':>9}{'shard 2':>9}{'shard 3':>9}")
for n, f in (("pais", lambda j: "BR"), ("uf", lambda j: "SP" if j % 10 < 4 else f"UF{j % 26}"), ("cliente_id", lambda j: f"c-{j % 700}")): print(f"{n:14}" + "".join(f"{x:9}" for x in por_shard(f)))
#@ calculo
def shard(chave, n=4):
    h = int(hashlib.md5(chave.encode()).hexdigest(), 16)       # número entre 0 e 2^128
    return h * n // 2**128                                     # cada shard cuida de uma faixa
#@
r = k.put_record(StreamName="vendas", Data=b"x", PartitionKey="c-9"); print("@@ calculo"); print("calculado:", shard("c-9"), "  simulador:", int(r["ShardId"][-1]))
class Falso:
    """Devolve erro de limite em parte dos registros, como um shard cheio."""
    def __init__(s): s.n = 0; s.ok = []
    def put_records(s, StreamName, Records):
        s.n += 1; out = []
        for i, x in enumerate(Records):
            falha = s.n < 3 and i % (2 * s.n) == 0; out.append({"ErrorCode": "ProvisionedThroughputExceededException"} if falha else {"ShardId": "0"})
            if not falha: s.ok.append(x["PartitionKey"])
        return {"FailedRecordCount": sum("ErrorCode" in o for o in out), "Records": out}
kin, dormiu = Falso(), []
#@ reenvia
def envia(registros, tentativas=5):
    for n in range(tentativas):
        r = kin.put_records(StreamName="vendas", Records=registros)
        print(f"tentativa {n + 1}: enviou {len(registros)}, falhou {r['FailedRecordCount']}")
        if not r["FailedRecordCount"]: return
        registros = [x for x, y in zip(registros, r["Records"]) if "ErrorCode" in y]   # só os que falharam
        espera(random.uniform(0, 0.1 * 2 ** n))                                        # espera crescente
    raise RuntimeError(f"{len(registros)} registros não entraram")
#@
espera = dormiu.append
print("@@ reenvia"); envia([dict(Data=b"x", PartitionKey=str(i)) for i in range(500)]); print("gravados sem repetir:", len(kin.ok) == len(set(kin.ok)) == 500)
