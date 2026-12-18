"""Envia eventos ao Kinesis. Uso: python3 produtor.py STREAM QUANTOS [--quente]   (--quente usa uma chave só)"""
import datetime as dt, json, random, sys, time
import boto3
k = boto3.client("kinesis"); stream, total, quente = sys.argv[1], int(sys.argv[2]), "--quente" in sys.argv
def evento(i):
    c = random.randint(1, 500)
    d = {"id": i, "cliente_id": c, "tela": random.choice(["home", "busca", "pix", "extrato"]), "ts": dt.datetime.now(dt.UTC).isoformat()}
    return {"Data": (json.dumps(d) + "\n").encode(), "PartitionKey": "BR" if quente else str(c)}
falhas = 0
for inicio in range(0, total, 500):
    lote = [evento(i) for i in range(inicio, min(inicio + 500, total))]; espera = .2
    while lote:
        r = k.put_records(StreamName=stream, Records=lote)
        lote = [e for e, x in zip(lote, r["Records"]) if "ErrorCode" in x]  # reenvia só o que falhou
        if lote: falhas += len(lote); time.sleep(espera + random.random() * .2); espera = min(espera * 2, 5)
print(f"{total} eventos enviados, {falhas} reenvios por limite de vazão")
