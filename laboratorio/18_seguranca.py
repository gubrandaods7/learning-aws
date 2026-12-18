"""Tema 18. Menor privilégio testado e criptografia de envelope. Roda no moto."""
import boto3, json, os
from moto import mock_aws
from moto.core import set_initial_no_auth_action_count
from botocore.exceptions import ClientError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
mock = mock_aws(); mock.start(); R = "us-east-1"
s3 = boto3.client("s3", R); iam = boto3.client("iam", R); sts = boto3.client("sts", R)
s3.create_bucket(Bucket="loja-lake")
for k in ("bronze/pedidos/a.json", "prata/pedidos/b.parquet", "bronze/folha/c.json"): s3.put_object(Bucket="loja-lake", Key=k, Body=b"x")
#@ politica
politica = {"Version": "2012-10-17", "Statement": [
    {"Effect": "Allow", "Action": "s3:GetObject", "Resource": "arn:aws:s3:::loja-lake/bronze/pedidos/*"},
    {"Effect": "Allow", "Action": "s3:PutObject", "Resource": "arn:aws:s3:::loja-lake/prata/pedidos/*"}]}
#@
iam.create_role(RoleName="job", AssumeRolePolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"Service": "glue.amazonaws.com"}, "Action": "sts:AssumeRole"}]}))
iam.put_role_policy(RoleName="job", PolicyName="p", PolicyDocument=json.dumps(politica))
c = sts.assume_role(RoleArn="arn:aws:iam::123456789012:role/job", RoleSessionName="teste")["Credentials"]
job = boto3.client("s3", R, aws_access_key_id=c["AccessKeyId"], aws_secret_access_key=c["SecretAccessKey"], aws_session_token=c["SessionToken"])
print("@@ acesso")
import moto.core.responses as mr
testes = [("ler bronze/pedidos", lambda: job.get_object(Bucket="loja-lake", Key="bronze/pedidos/a.json")), ("gravar prata/pedidos", lambda: job.put_object(Bucket="loja-lake", Key="prata/pedidos/n", Body=b"y")),
          ("ler bronze/folha", lambda: job.get_object(Bucket="loja-lake", Key="bronze/folha/c.json")), ("apagar bronze/pedidos", lambda: job.delete_object(Bucket="loja-lake", Key="bronze/pedidos/a.json"))]
mr.ActionAuthenticatorMixin.request_count = 0
@set_initial_no_auth_action_count(0)
def roda():
    for n, f in testes:
        try: f(); print(f"{n:24} permitido")
        except ClientError as e: print(f"{n:24} {e.response['Error']['Code']}")
roda()
kms = boto3.client("kms", R); chave = kms.create_key()["KeyMetadata"]["KeyId"]
#@ envelope
d = kms.generate_data_key(KeyId=chave, KeySpec="AES_256")      # devolve a chave aberta e a cifrada
nonce = os.urandom(12)
cifrado = AESGCM(d["Plaintext"]).encrypt(nonce, b"cpf 123.456.789-09", None)
guardado = {"dado": cifrado, "nonce": nonce, "chave": d["CiphertextBlob"]}   # a aberta é descartada
aberta = kms.decrypt(CiphertextBlob=guardado["chave"])["Plaintext"]          # na leitura, pede ao KMS
texto = AESGCM(aberta).decrypt(guardado["nonce"], guardado["dado"], None)
#@
print("@@ envelope"); print("guardado:", guardado["dado"][:12].hex(), "..."); print("lido:    ", texto.decode())
