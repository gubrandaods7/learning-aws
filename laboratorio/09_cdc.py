"""Tema 9. Aplicar as mudanças que o DMS grava (I, U, D) e conferir origem e destino. Roda no DuckDB."""
import duckdb
db = duckdb.connect()
#@ dados
dados = """
CREATE TABLE destino AS SELECT * FROM (VALUES (1, 'Ana', 'SP'), (2, 'Leo', 'RJ')) v(id, nome, uf);
CREATE TABLE mudancas AS SELECT * FROM (VALUES          -- chegaram fora de ordem, como acontece na prática
  ('U', 1, 'Ana', 'BA', 5), ('U', 1, 'Ana', 'MG', 3), ('D', 2, 'Leo', 'RJ', 4),
  ('I', 3, 'Bia', 'PR', 1), ('I', 4, 'Rui', 'CE', 2), ('D', 4, 'Rui', 'CE', 6)) v(op, id, nome, uf, seq);"""
#@
db.execute(dados).fetchall()
#@ aplica
aplica = """
MERGE INTO destino d USING (
    SELECT * FROM mudancas QUALIFY row_number() OVER (PARTITION BY id ORDER BY seq DESC) = 1) m ON d.id = m.id
  WHEN MATCHED AND m.op = 'D' THEN DELETE
  WHEN MATCHED THEN UPDATE SET nome = m.nome, uf = m.uf
  WHEN NOT MATCHED AND m.op <> 'D' THEN INSERT VALUES (m.id, m.nome, m.uf)"""
#@
print("@@ cdc"); print("antes  ", db.sql("FROM destino ORDER BY id").fetchall())
db.execute(aplica).fetchall(); print("depois ", db.sql("FROM destino ORDER BY id").fetchall())
db.execute("CREATE TABLE origem AS SELECT * FROM (VALUES (1, 'Ana', 'BA'), (3, 'Bia', 'SC')) v(id, nome, uf)").fetchall()
#@ confere
confere = """
SELECT coalesce(o.id, d.id) AS id, o.uf AS origem, d.uf AS destino
FROM origem o FULL JOIN destino d USING (id)
WHERE o.id IS NULL OR d.id IS NULL OR (o.nome, o.uf) IS DISTINCT FROM (d.nome, d.uf)"""
#@
print("@@ confere"); print("linhas iguais:", db.sql("SELECT count(*) FROM origem").fetchall()[0][0] == db.sql("SELECT count(*) FROM destino").fetchall()[0][0]); print("diferenças:  ", db.sql(confere).fetchall())
