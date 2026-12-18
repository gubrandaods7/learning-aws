# Redshift Serverless
## O que você monta
Um warehouse sem servidor, com carga pelo `COPY`, tabela bem desenhada, view materializada, leitura do S3 pelo Spectrum, exportação em Parquet e mascaramento.
| Item | Valor |
| Tempo | 3 horas |
| Custo | Conta nova costuma ter crédito de teste do Redshift Serverless. Sem ele, cerca de US$ 1,50 por hora de consulta com 4 RPUs. Parado, não cobra computação |
| Temas | 6, 7 |
## 1. Papel e workgroup {4.1.4 3.2.5}
No console do Redshift, crie o workgroup `lab` com **4 RPUs**, namespace `lab`, usuário administrador com senha no **Secrets Manager** e um papel IAM novo, com acesso ao bucket `loja-lake-…`. Em **Limits**, defina um máximo de **2 RPU-horas por dia**, com ação de desligar as consultas.
Defina o papel como padrão do namespace para usar `IAM_ROLE default`. Autorize `kms:Decrypt` e `kms:GenerateDataKey` no ARN da chave associada a `alias/loja-lake`. A política da chave também precisa permitir o uso pelo papel ou delegar ao IAM.
Abra o **Query Editor v2** e conecte no workgroup.
## 2. Desenhar e carregar {2.3.1 2.4.1 2.4.5}
```sql
CREATE TABLE lojas (loja_id int, cidade varchar(60), uf char(2)) DISTSTYLE ALL;
CREATE TABLE clientes (cliente_id int DISTKEY, nome varchar(80), cpf varchar(14), uf char(2));
CREATE TABLE vendas (venda_id bigint, cliente_id int DISTKEY, loja_id int, ts timestamp SORTKEY,
                     valor decimal(12,2), situacao varchar(12));

COPY vendas   FROM 's3://loja-lake-SUA_CONTA/bronze/vendas/'   IAM_ROLE default CSV IGNOREHEADER 1;
COPY clientes FROM 's3://loja-lake-SUA_CONTA/bronze/clientes/' IAM_ROLE default CSV IGNOREHEADER 1;
COPY lojas    FROM 's3://loja-lake-SUA_CONTA/bronze/lojas/'    IAM_ROLE default CSV IGNOREHEADER 1;
SELECT count(*) AS linhas, count(DISTINCT venda_id) AS vendas, count(*) - count(valor) AS sem_valor FROM vendas;
```
Devem aparecer **300.003** linhas, **300.000** vendas e **1** sem valor. As 3 repetidas e o vazio foram plantados. Remova as repetidas com `ROW_NUMBER`, como no tema 23.
## 3. Ver o plano {3.3.4}
```sql
EXPLAIN SELECT c.uf, sum(v.valor) FROM vendas v JOIN clientes c USING (cliente_id)
WHERE v.ts >= '2026-12-25' GROUP BY c.uf;
```
Procure `DS_DIST_NONE`. Agora crie uma cópia com `DISTKEY` errada (`CREATE TABLE vendas_ruim DISTKEY(loja_id) AS SELECT * FROM vendas`) e repita. O rótulo muda, e linhas passam a viajar. Compare também `skew_rows` em `SVV_TABLE_INFO`.
## 4. View materializada, Spectrum e UNLOAD {2.1.5 3.2.3 2.3.1}
```sql
CREATE MATERIALIZED VIEW vendas_dia AUTO REFRESH YES AS
SELECT trunc(ts) AS dia, loja_id, count(*) AS n, sum(valor) AS total FROM vendas GROUP BY 1, 2;

UNLOAD ('SELECT *, trunc(ts) AS dt FROM vendas') TO 's3://loja-lake-SUA_CONTA/ouro/vendas_rs/'
IAM_ROLE default FORMAT AS PARQUET PARTITION BY (dt);

CREATE EXTERNAL SCHEMA lake FROM DATA CATALOG DATABASE 'loja' IAM_ROLE default
CREATE EXTERNAL DATABASE IF NOT EXISTS;
CREATE EXTERNAL TABLE lake.vendas_rs (venda_id bigint, cliente_id int, loja_id int, ts timestamp,
  valor decimal(12,2), situacao varchar(12)) PARTITIONED BY (dt date)
STORED AS PARQUET LOCATION 's3://loja-lake-SUA_CONTA/ouro/vendas_rs/';
ALTER TABLE lake.vendas_rs ADD PARTITION (dt='2026-12-25')
LOCATION 's3://loja-lake-SUA_CONTA/ouro/vendas_rs/dt=2026-12-25/';
SELECT count(*) FROM lake.vendas_rs WHERE dt = '2026-12-25';      -- lido do S3, sem carregar
```
## 5. Mascarar o CPF {4.3.1 4.2.3}
```sql
CREATE ROLE atendente; CREATE USER bia PASSWORD DISABLE; GRANT ROLE atendente TO bia;
GRANT USAGE ON SCHEMA public TO ROLE atendente; GRANT SELECT ON clientes TO ROLE atendente;
CREATE MASKING POLICY cpf_parcial WITH (cpf varchar(14)) USING (('*******' || right(cpf, 4))::varchar(14));
ATTACH MASKING POLICY cpf_parcial ON clientes (cpf) TO ROLE atendente;
SET SESSION AUTHORIZATION bia; SELECT cpf FROM clientes LIMIT 3;  -- mascarado
RESET SESSION AUTHORIZATION;   SELECT cpf FROM clientes LIMIT 3;  -- inteiro
```
## Quebre de propósito
Em um prefixo separado de `bronze/vendas/`, suba um CSV com letra na coluna `valor`. Aponte o `COPY` só para esse arquivo e leia o motivo em `SYS_LOAD_ERROR_DETAIL`. Depois, abra duas abas: em uma, `BEGIN; UPDATE vendas SET valor = valor;` sem terminar. Na outra, tente um `ALTER TABLE`. Ache o culpado em `SVV_TRANSACTIONS`.
## Limpeza
Apague o workgroup **e** o namespace, sem snapshot final. Apague também o segredo criado pelo console.
## Você terminou quando
- Lê o rótulo de distribuição do `EXPLAIN` e diz o que ele significa.
- Explica a diferença entre Spectrum, consulta federada e data sharing.
