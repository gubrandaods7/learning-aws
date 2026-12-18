"""Tema 12. Consulta em log JSON e conta de custo. Roda no DuckDB; a sintaxe do Athena é conferida com sqlglot."""
import duckdb, json, sqlglot
db = duckdb.connect()
import tempfile, os; os.chdir(tempfile.mkdtemp())
logs = [("09:00", "/busca", 200, 120), ("09:01", "/busca", 200, 180), ("09:01", "/pagar", 500, 2900), ("09:02", "/pagar", 200, 410),
        ("09:03", "/busca", 200, 140), ("09:04", "/pagar", 500, 3100), ("09:05", "/busca", 404, 60), ("09:06", "/pagar", 200, 390)]
open("log.json", "w").write("\n".join(json.dumps({"dia": "2027-02-01", "linha": json.dumps({"h": h, "rota": r, "status": s, "ms": m})}) for h, r, s, m in logs))
#@ rotas
consulta = """
SELECT json_extract_scalar(linha, '$.rota') AS rota,
       count(*) AS pedidos,
       sum(CASE WHEN CAST(json_extract_scalar(linha, '$.status') AS integer) >= 500 THEN 1 ELSE 0 END) AS erros,
       approx_percentile(CAST(json_extract_scalar(linha, '$.ms') AS double), 0.9) AS p90_ms
FROM logs
WHERE dia = '2027-02-01'
GROUP BY 1 ORDER BY erros DESC"""
#@
sqlglot.parse_one(consulta, read="athena")
db.sql("CREATE VIEW logs AS SELECT strftime(dia::date, '%Y-%m-%d') AS dia, linha FROM 'log.json'")
print("@@ rotas"); print("rota     pedidos  erros  p90_ms")
for r in db.sql(sqlglot.transpile(consulta, read="athena", write="duckdb")[0]).fetchall(): print(f"{r[0]:9}{r[1]:7}{int(r[2]):7}{r[3]:8.0f}")
#@ custo
def custo(tb_lidos, vezes, preco=5.0): return tb_lidos * vezes * preco
painel = custo(0.4, 24 * 30)                    # lê 400 GB a cada hora
resumo = custo(0.4, 30) + custo(0.002, 24 * 30)  # resume 1 vez por dia e o painel lê o resumo
#@
print("@@ custo"); print(f"painel na tabela grande:  US$ {painel:8.2f} por mês"); print(f"painel no resumo diário:  US$ {resumo:8.2f} por mês")
