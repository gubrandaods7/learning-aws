# Lake Formation
## O que você monta
Dois papéis que consultam a mesma tabela e veem coisas diferentes: um não vê o CPF, e o outro só vê clientes de São Paulo.
| Item | Valor |
| Tempo | 2 horas e meia |
| Custo | As permissões não são cobradas. Só as consultas do Athena |
| Temas | 13, 18 |
## 1. Assumir o controle {4.2.4}
1. No console do Lake Formation, aceite ser **administrador do data lake**.
2. Em **Data lake locations**, registre `s3://loja-lake-…/bronze/clientes/`, com um papel que leia o local e use a chave KMS.
3. Em `loja.bronze_clientes`, abra as permissões e **revogue** a de `IAMAllowedPrincipals`.
Consulte a tabela no Athena com o seu usuário. Como administrador, você concede acesso, mas precisa conceder **a si mesmo** para ler.
## 2. Dois papéis {4.1.2 4.2.6}
Como administrador, crie no Athena dois workgroups, `analista` e `gerente-sp`, com o motor **Athena engine version 3**. Em cada um, imponha as configurações do grupo, com SSE-KMS e saída em `s3://loja-lake-SUA_CONTA/athena/PERFIL/`. Troque `PERFIL` pelo nome do grupo. Os filtros do Lake Formation protegem a tabela. Quem lê o arquivo de resultado no S3 vê o que o autor da consulta viu.
Crie um papel por grupo, com o mesmo nome. Autorize sua identidade de laboratório a assumi-los. Em cada cópia da política, substitua `PERFIL`, `SUA_CONTA` e `SUA_CHAVE`. Use o ID da chave do Lab 1. Execute as consultas com a CLI do Athena e `--work-group` do respectivo papel.
```json
{"Version": "2012-10-17", "Statement": [
  {"Effect": "Allow", "Action": ["athena:StartQueryExecution", "athena:GetQueryExecution", "athena:GetQueryResults", "athena:GetWorkGroup"],
   "Resource": "arn:aws:athena:us-east-1:SUA_CONTA:workgroup/PERFIL"},
  {"Effect": "Allow", "Action": ["glue:GetDatabase", "glue:GetTable", "glue:GetPartitions"],
   "Resource": ["arn:aws:glue:us-east-1:SUA_CONTA:catalog", "arn:aws:glue:us-east-1:SUA_CONTA:database/loja",
                "arn:aws:glue:us-east-1:SUA_CONTA:table/loja/bronze_clientes"]},
  {"Effect": "Allow", "Action": "lakeformation:GetDataAccess", "Resource": "*"},
  {"Effect": "Allow", "Action": "s3:GetBucketLocation", "Resource": "arn:aws:s3:::loja-lake-SUA_CONTA"},
  {"Effect": "Allow", "Action": "s3:ListBucket", "Resource": "arn:aws:s3:::loja-lake-SUA_CONTA",
   "Condition": {"StringLike": {"s3:prefix": "athena/PERFIL/*"}}},
  {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:AbortMultipartUpload", "s3:ListMultipartUploadParts"],
   "Resource": "arn:aws:s3:::loja-lake-SUA_CONTA/athena/PERFIL/*"},
  {"Effect": "Allow", "Action": ["kms:Decrypt", "kms:GenerateDataKey"], "Resource": "arn:aws:kms:us-east-1:SUA_CONTA:key/SUA_CHAVE"}]}
```
## 3. Esconder uma coluna com LF-Tag {4.2.5 4.5.2}
1. Crie a etiqueta `sensivel`, com valores `nao` e `pessoal`.
2. Aplique `sensivel=nao` na tabela e `sensivel=pessoal` **só** na coluna `cpf`.
3. Conceda ao papel `analista`: `DESCRIBE` no banco e `SELECT` em recursos com `sensivel=nao`.
4. Assuma o papel e rode `SELECT * FROM loja.bronze_clientes LIMIT 5`. A coluna `cpf` não aparece.
## 4. Filtrar linhas {4.2.4 4.2.5}
Crie o filtro de dados `so-sp`, com todas as colunas e a expressão `uf = 'SP'`. Conceda ao `gerente-sp` `DESCRIBE` no banco e `SELECT` na tabela com esse filtro. Confira se nenhum dos papéis já tem um `SELECT` mais amplo. Assuma o papel e rode `SELECT uf, count(*) FROM loja.bronze_clientes GROUP BY uf`. Só existe uma linha.
## Quebre de propósito
Como `gerente-sp`, consulte `SELECT cpf FROM loja.bronze_clientes LIMIT 1`. Anote o `OutputLocation` retornado por `aws athena get-query-execution --query-execution-id ID`. Como `analista`, tente ler esse arquivo e o CSV original com `aws s3 cp URI -`. Espere `AccessDenied` nos dois casos. Se conseguir ler, confira as permissões diretas do S3 antes de continuar.
## Você terminou quando
- Explica as duas permissões necessárias, a do IAM e a do Lake Formation.
- Diz por que a etiqueta vence a concessão por tabela quando há 900 tabelas.
- Achou no CloudTrail o evento `GetDataAccess` com o nome do papel.
