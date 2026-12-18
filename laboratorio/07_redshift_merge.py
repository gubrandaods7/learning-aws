"""Tema 7. Área de preparo e MERGE: rodar a carga duas vezes dá o mesmo resultado. Roda no DuckDB."""
import duckdb
db = duckdb.connect()
db.sql("CREATE TABLE vendas (id int, dia date, valor int)")
db.sql("INSERT INTO vendas VALUES (1, '2027-01-19', 70), (2, '2027-01-19', 80)")
#@ merge
carga = """
CREATE OR REPLACE TEMP TABLE stg AS                     -- no Redshift, esta parte é um COPY
  SELECT * FROM (VALUES (2, DATE '2027-01-19', 95),
                        (3, DATE '2027-01-20', 40),
                        (3, DATE '2027-01-20', 40)) v(id, dia, valor);
MERGE INTO vendas USING (SELECT DISTINCT * FROM stg) s ON vendas.id = s.id
  WHEN MATCHED THEN UPDATE SET valor = s.valor
  WHEN NOT MATCHED THEN INSERT VALUES (s.id, s.dia, s.valor);"""
#@
def mostra(n): print(f"{n:16}", *[f"{a}={c}" for a, b, c in db.sql("SELECT * FROM vendas ORDER BY id").fetchall()], sep="   ")
print("@@ merge"); mostra("antes")
for i in (1, 2): db.execute(carga).fetchall(); mostra(f"depois da carga {i}")
