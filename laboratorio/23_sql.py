"""Tema 23. Três perguntas de negócio: sessões, sequências e histórico. Roda no DuckDB."""
import duckdb, sqlglot
db = duckdb.connect()
db.execute("""CREATE TABLE cliques AS SELECT * FROM (VALUES
 ('ana', TIMESTAMP '2027-02-25 09:00'), ('ana', '2027-02-25 09:10'), ('ana', '2027-02-25 09:25'), ('ana', '2027-02-25 14:00'), ('ana', '2027-02-25 14:05'),
 ('leo', '2027-02-25 10:00'), ('leo', '2027-02-25 11:30')) v(usuario, ts)""").fetchall()
#@ sessao
sessao = """
WITH marcado AS (
  SELECT usuario, ts,
         CASE WHEN date_diff('minute', LAG(ts) OVER (PARTITION BY usuario ORDER BY ts), ts) <= 30
              THEN 0 ELSE 1 END AS nova          -- primeira linha ou mais de 30 min: sessão nova
  FROM cliques),
numerado AS (
  SELECT *, SUM(nova) OVER (PARTITION BY usuario ORDER BY ts ROWS UNBOUNDED PRECEDING) AS sessao FROM marcado)
SELECT usuario, sessao, COUNT(*) AS cliques, date_diff('minute', MIN(ts), MAX(ts)) AS minutos
FROM numerado GROUP BY usuario, sessao ORDER BY usuario, sessao"""
#@
print("@@ sessao"); print("usuario  sessao  cliques  minutos"); [print(f"{a:8}{int(b):7}{c:9}{d:9}") for a, b, c, d in db.sql(sessao).fetchall()]
db.execute("CREATE TABLE vendas AS SELECT * FROM (VALUES ('loja_a', DATE '2027-02-01'), ('loja_a', '2027-02-02'), ('loja_a', '2027-02-03'), ('loja_a', '2027-02-06'), ('loja_a', '2027-02-07'), ('loja_b', '2027-02-01'), ('loja_b', '2027-02-03')) v(loja, dia)").fetchall()
#@ ilhas
ilhas = """
WITH grupo AS (
  SELECT loja, dia, date_add('day', -ROW_NUMBER() OVER (PARTITION BY loja ORDER BY dia), dia) AS ancora
  FROM vendas)                                   -- dias seguidos caem na mesma âncora
SELECT loja, MIN(dia) AS de, MAX(dia) AS ate, COUNT(*) AS dias_seguidos
FROM grupo GROUP BY loja, ancora ORDER BY loja, de"""
#@
print("@@ ilhas"); print("loja    de          ate         dias_seguidos"); [print(f"{a:8}{str(b)[:10]}  {str(c)[:10]}  {n:6}") for a, b, c, n in db.sql(sqlglot.transpile(ilhas, read="athena", write="duckdb")[0]).fetchall()]
db.execute("CREATE TABLE cadastro AS SELECT * FROM (VALUES (9, 'SP', DATE '2026-03-01'), (9, 'SP', '2026-06-01'), (9, 'RJ', '2026-11-10'), (9, 'BA', '2027-02-20')) v(cliente_id, uf, visto_em)").fetchall()
#@ scd
scd = """
WITH mudou AS (
  SELECT *, LAG(uf) OVER (PARTITION BY cliente_id ORDER BY visto_em) AS antes FROM cadastro)
SELECT cliente_id, uf, visto_em AS valido_de,
       LEAD(visto_em) OVER (PARTITION BY cliente_id ORDER BY visto_em) AS valido_ate
FROM mudou WHERE antes IS NULL OR antes <> uf ORDER BY valido_de"""
#@
print("@@ scd"); print("cliente_id  uf  valido_de   valido_ate"); [print(f"{a:10}  {u}  {d}  {e or 'atual'}") for a, u, d, e in db.sql(scd).fetchall()]
for q in (sessao, ilhas, scd): sqlglot.parse_one(q, read="athena")
