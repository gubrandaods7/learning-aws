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
Crie `analista` e `gerente-sp`, com confiança na sua conta e esta política. Nenhum recebe `s3:GetObject` na pasta dos clientes.
```json
{"Version": "2012-10-17", "Statement": [
  {"Effect": "Allow", "Action": ["athena:StartQueryExecution", "athena:GetQueryExecution", "athena:GetQueryResults", "athena:GetWorkGroup",
                                 "glue:GetTable", "glue:GetTables", "glue:GetDatabase", "glue:GetDatabases", "glue:GetPartitions",
                                 "lakeformation:GetDataAccess"], "Resource": "*"},
  {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:ListBucket", "s3:GetBucketLocation"],
   "Resource": ["arn:aws:s3:::loja-lake-SUA_CONTA", "arn:aws:s3:::loja-lake-SUA_CONTA/athena/*"]},
  {"Effect": "Allow", "Action": ["kms:Decrypt", "kms:GenerateDataKey"], "Resource": "arn:aws:kms:us-east-1:SUA_CONTA:key/SUA_CHAVE"}]}
```
## 3. Esconder uma coluna com LF-Tag {4.2.5 4.5.2}
1. Crie a etiqueta `sensivel`, com valores `nao` e `pessoal`.
2. Aplique `sensivel=nao` na tabela e `sensivel=pessoal` **só** na coluna `cpf`.
3. Conceda ao papel `analista`: `DESCRIBE` no banco e `SELECT` em recursos com `sensivel=nao`.
4. Assuma o papel e rode `SELECT * FROM loja.bronze_clientes LIMIT 5`. A coluna `cpf` não aparece.
## 4. Filtrar linhas {4.2.4 4.2.5}
Crie o filtro de dados `so-sp`, com todas as colunas e a expressão `uf = 'SP'`. Conceda `SELECT` ao `gerente-sp` com esse filtro. Assuma o papel e rode `SELECT uf, count(*) FROM loja.bronze_clientes GROUP BY uf`. Só existe uma linha.
## Quebre de propósito
Dê ao `analista` `s3:GetObject` na pasta `bronze/clientes/` e baixe o arquivo com a linha de comando. O CPF está lá, inteiro. **Esse é o furo que a prova cobra.** Retire a permissão.
## Você terminou quando
- Explica as duas permissões necessárias, a do IAM e a do Lake Formation.
- Diz por que a etiqueta vence a concessão por tabela quando há 900 tabelas.
- Achou no CloudTrail o evento `GetDataAccess` com o nome do papel.
