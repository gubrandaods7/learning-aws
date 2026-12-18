"""Tema 2. Versões, recuperação e lifecycle. Roda no moto, um simulador da AWS."""
import boto3, json
from moto import mock_aws
mock = mock_aws(); mock.start()
s3 = boto3.client("s3", region_name="us-east-1"); B = "loja-lake"
#@ criar
s3.create_bucket(Bucket=B)
s3.put_public_access_block(Bucket=B, PublicAccessBlockConfiguration=dict(
    BlockPublicAcls=True, IgnorePublicAcls=True, BlockPublicPolicy=True, RestrictPublicBuckets=True))
s3.put_bucket_versioning(Bucket=B, VersioningConfiguration={"Status": "Enabled"})
#@
#@ acidente
chave = "ouro/precos.csv"
s3.put_object(Bucket=B, Key=chave, Body=b"produto,preco\ncafe,32.90\n")
s3.put_object(Bucket=B, Key=chave, Body=b"produto,preco\ncafe,3.29\n")     # alguém errou a vírgula
s3.delete_object(Bucket=B, Key=chave)                                      # e depois apagou
#@
def mostra():
    r = s3.list_object_versions(Bucket=B, Prefix=chave)
    v = [(x["LastModified"], "marca de exclusão", x["IsLatest"], x["VersionId"]) for x in r.get("DeleteMarkers", [])]
    v += [(x["LastModified"], s3.get_object(Bucket=B, Key=chave, VersionId=x["VersionId"])["Body"].read().decode().split()[1], x["IsLatest"], x["VersionId"]) for x in r["Versions"]]
    for _, o, atual, _ in sorted(v, key=lambda a: (a[2], a[0]), reverse=True): print(f"{'atual  ' if atual else 'antiga '} {o}")
print("@@ versoes"); mostra()
#@ recuperar
r = s3.list_object_versions(Bucket=B, Prefix=chave)
for m in r["DeleteMarkers"]:                                   # 1. tira a marca: o objeto reaparece
    s3.delete_object(Bucket=B, Key=chave, VersionId=m["VersionId"])
boa = r["Versions"][-1]      # 2. a lista vem da mais nova para a mais antiga; copia a certa por cima
s3.copy_object(Bucket=B, Key=chave, CopySource={"Bucket": B, "Key": chave, "VersionId": boa["VersionId"]})
#@
print("@@ depois"); mostra()
