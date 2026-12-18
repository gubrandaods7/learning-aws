"""Tema 24. Nota de qualidade por regra, na linha do Glue Data Quality. Roda no DuckDB."""
import duckdb
db = duckdb.connect()
db.execute("""CREATE TABLE pedidos AS SELECT i AS pedido_id, CASE WHEN i % 50 = 0 THEN NULL ELSE i % 300 END AS cliente_id,
  CASE WHEN i % 200 = 0 THEN -5 ELSE 20 + i % 90 END AS valor, CASE WHEN i % 97 = 0 THEN 'Sp' ELSE 'SP' END AS uf, TIMESTAMP '2027-03-02 05:00' AS ts FROM range(1, 2001) t(i);
INSERT INTO pedidos SELECT * FROM pedidos WHERE pedido_id <= 3""").fetchall()
#@ regras
db.execute("CREATE VIEW contagem AS SELECT *, count(*) OVER (PARTITION BY pedido_id) AS ocorrencias FROM pedidos")
# Dados sintéticos. A referência para as últimas 24 horas é 02/03/2027 às 08h.
regras = [   # (regra como no DQDL, fração de linhas que passam, mínimo aceito)
    ('IsUnique "pedido_id"',                 "avg((ocorrencias = 1)::int)",                 1.00),
    ('Completeness "cliente_id" >= 0.95',     "count(cliente_id) / count(*)",                         0.95),
    ('ColumnValues "valor" >= 0',            "avg((valor >= 0)::int)",                               1.00),
    ('ColumnValues "uf" matches "[A-Z]{2}" with threshold >= 0.98',
                                             "avg(regexp_full_match(uf, '[A-Z]{2}')::int)",          0.98),
    ('DataFreshness "ts" <= 24 hours',       "avg((ts >= TIMESTAMP '2027-03-01 08:00')::int)",        1.00)]
#@
print("@@ regras"); ok = 0
for nome, sql, minimo in regras:
    v = float(db.sql(f"SELECT {sql} FROM contagem").fetchall()[0][0]); p = v >= minimo; ok += p
    print(f"{'passou' if p else 'FALHOU'}  {v * 100:6.2f}%  {nome}".replace(".", ",", 1))
print(f"nota: {ok} de {len(regras)} regras")
