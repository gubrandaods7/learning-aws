# Data lake no S3
## O que você monta
Um bucket com as camadas bronze, prata e ouro, cifrado, versionado, com ciclo de vida e sem acesso fora de TLS. Os outros labs usam este bucket.
```desenho
fluxo({"v": (0, 0, "arq", "dados/", "no seu computador", "n"), "b": (1, 0, "balde", "bronze/", "cru, por dia", "store"), "p": (2, 0, "balde", "prata/", "Lab 4", "store"), "o": (3, 0, "balde", "ouro/", "Lab 4", "store"), "k": (1, 1, "cad", "KMS", "chave sua", "gov")}, ["v>b|TLS", "b>p", "p>o", "k>b"], "Hoje você cria o bucket e enche a bronze.")
```
| Item | Valor |
| Tempo | 3 horas, com a leitura |
| Custo | Cerca de US$ 1 por mês pela chave KMS. O armazenamento de 15 MB é desprezível |
| Temas | 2, 18 |
## 1. Criar e fechar o bucket {4.1.5 4.3.2 2.3.4}
```bash
export CONTA=$(aws sts get-caller-identity --query Account --output text)
export BUCKET=loja-lake-$CONTA
aws s3api create-bucket --bucket $BUCKET
aws s3api put-public-access-block --bucket $BUCKET --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-versioning --bucket $BUCKET --versioning-configuration Status=Enabled

export CHAVE=$(aws kms create-key --description loja-lake --query KeyMetadata.KeyId --output text)
aws kms create-alias --alias-name alias/loja-lake --target-key-id $CHAVE
aws kms enable-key-rotation --key-id $CHAVE
aws s3api put-bucket-encryption --bucket $BUCKET --server-side-encryption-configuration \
  '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"aws:kms","KMSMasterKeyID":"'$CHAVE'"},"BucketKeyEnabled":true}]}'
```
`BucketKeyEnabled` é o ajuste que corta chamadas ao KMS. Anote: é resposta de prova.
## 2. Ciclo de vida e TLS {2.3.2 2.3.3 4.3.4 4.2.1}
```arquivo
laboratorio/aws/lifecycle.json
```
```bash
aws s3api put-bucket-lifecycle-configuration --bucket $BUCKET --lifecycle-configuration file://lifecycle.json
sed "s/BUCKET/$BUCKET/g" politica-tls.json > /tmp/politica.json
aws s3api put-bucket-policy --bucket $BUCKET --policy file:///tmp/politica.json
```
## 3. Encher a bronze {2.4.5 1.1.2}
```bash
for f in dados/vendas/*.csv; do d=$(basename $f .csv)
  aws s3 cp $f s3://$BUCKET/bronze/vendas/dt=$d/vendas.csv --only-show-errors; done
aws s3 cp dados/clientes.csv s3://$BUCKET/bronze/clientes/
aws s3 cp dados/lojas.csv s3://$BUCKET/bronze/lojas/
aws s3 ls s3://$BUCKET/bronze/ --recursive --summarize | tail -2     # 62 objetos
```
## Quebre de propósito
1. Acesse sem TLS: `aws s3 ls s3://$BUCKET --endpoint-url http://s3.us-east-1.amazonaws.com`. O erro esperado é `AccessDenied`.
2. Apague um arquivo com `aws s3 rm`, liste as versões com `aws s3api list-object-versions --bucket $BUCKET --prefix bronze/lojas/` e recupere, apagando a **marca de exclusão** pelo `VersionId`.
3. Veja a cifra de um objeto com `aws s3api head-object --bucket $BUCKET --key bronze/lojas/lojas.csv`. Deve aparecer `aws:kms`, com `BucketKeyEnabled` verdadeiro.
## Você terminou quando
- Explica sem olhar por que o arquivo apagado voltou.
- Sabe dizer em que dia cada classe entra, e quando o dado some.
- **Não apague o bucket.** A limpeza geral está no fim do Lab 7.
