"""Tema 10. Duas funções: uma valida arquivo do S3, outra lê fila e devolve só o que falhou. Roda no moto."""
import boto3, csv, io, json, urllib.parse
from moto import mock_aws
mock = mock_aws(); mock.start()
s3 = boto3.client("s3", region_name="us-east-1"); s3.create_bucket(Bucket="loja-lake")
#@ valida
ESPERADO = ["pedido_id", "cliente", "valor"]
def valida(event, context):
    saida = []
    for r in event["Records"]:
        b = r["s3"]["bucket"]["name"]
        k = urllib.parse.unquote_plus(r["s3"]["object"]["key"])            # espaço vem como +
        linhas = list(csv.reader(io.StringIO(s3.get_object(Bucket=b, Key=k)["Body"].read().decode())))
        erro = "arquivo vazio" if not linhas else f"colunas {linhas[0]}" if linhas[0] != ESPERADO else None
        destino = k.replace("entrada/", "quarentena/" if erro else "bronze/")
        s3.copy_object(Bucket=b, Key=destino, CopySource={"Bucket": b, "Key": k})
        saida.append(f"{k} -> {destino}" + (f"  ({erro})" if erro else f"  ({len(linhas) - 1} linhas)"))
    return saida
#@
ev = lambda *ks: {"Records": [{"s3": {"bucket": {"name": "loja-lake"}, "object": {"key": urllib.parse.quote_plus(k, safe="/")}}} for k in ks]}
s3.put_object(Bucket="loja-lake", Key="entrada/pedidos 26-01.csv", Body="pedido_id,cliente,valor\n1,ana,90\n2,leo,40\n")
s3.put_object(Bucket="loja-lake", Key="entrada/errado.csv", Body="id;cliente;valor\n1;ana;90\n"); s3.put_object(Bucket="loja-lake", Key="entrada/vazio.csv", Body="")
print("@@ valida"); print(*valida(ev("entrada/pedidos 26-01.csv", "entrada/errado.csv", "entrada/vazio.csv"), None), sep="\n")
gravados = {}
def grava(p): gravados[p["id"]] = p["valor"]
#@ fila
def processa(event, context):
    falhas = []
    for r in event["Records"]:
        try:
            p = json.loads(r["body"])
            if p["valor"] < 0: raise ValueError("valor negativo")
            grava(p)
        except Exception as e:
            falhas.append({"itemIdentifier": r["messageId"]})       # só esta volta para a fila
    return {"batchItemFailures": falhas}
#@
msg = [("m1", '{"id": 1, "valor": 90}'), ("m2", '{"id": 2, "valor": -5}'), ("m3", "isto não é json"), ("m4", '{"id": 4, "valor": 30}')]
print("@@ fila"); print(json.dumps(processa({"Records": [{"messageId": m, "body": b} for m, b in msg]}, None))); print("gravados:", gravados)
