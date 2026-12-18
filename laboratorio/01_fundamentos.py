"""Tema 1. Do CSV ao Parquet particionado, e por que rodar duas vezes não pode duplicar."""
import duckdb, glob, os, tempfile, time
d = tempfile.mkdtemp(); os.chdir(d); db = duckdb.connect()
db.sql("""COPY (SELECT i AS pedido_id, ['SP','RJ','MG','BA'][1 + (i * 7919) % 4] AS uf,
                       round(20 + (i * 104729) % 48000 / 100, 2) AS valor, 'obs ' || md5(i::varchar) AS observacao,
                       DATE '2027-01-01' + (i % 30)::int AS dia
                FROM range(600000) t(i)) TO 'pedidos.csv' (HEADER)""")
print("@@ converter")
#@ converter
db.sql("""COPY (SELECT * FROM 'pedidos.csv') TO 'lake'
          (FORMAT parquet, PARTITION_BY (dia), OVERWRITE_OR_IGNORE)""")
#@
mb = lambda p: sum(os.path.getsize(f) for f in glob.glob(p, recursive=True)) / 1e6
um = "lake/dia=2027-01-15/*.parquet"
print(f"pedidos.csv               {mb('pedidos.csv'):6.1f} MB, 1 arquivo")
print(f"lake/ inteiro             {mb('lake/**/*.parquet'):6.1f} MB, {len(glob.glob('lake/*'))} pastas")
print(f"lake/dia=2027-01-15/      {mb(um):6.1f} MB, é só isto que a consulta de um dia abre")
print("@@ duplica")
#@ duplica
novo = "SELECT * FROM 'pedidos.csv' WHERE dia = '2027-01-15'"
total = "SELECT count(*), sum(valor)::decimal(12,2) FROM 'lake/dia=2027-01-15/*.parquet'"
print("antes               ", db.sql(total).fetchall()[0])
db.sql(f"COPY ({novo}) TO 'lake/dia=2027-01-15/extra.parquet'")        # só acrescenta
print("acrescentou de novo ", db.sql(total).fetchall()[0])
#@
os.remove("lake/dia=2027-01-15/extra.parquet")
print("@@ idempotente")
#@ idempotente
for rodada in (1, 2):                                                  # troca a pasta inteira
    for f in glob.glob("lake/dia=2027-01-15/*"): os.remove(f)
    db.sql(f"COPY ({novo}) TO 'lake/dia=2027-01-15/dados.parquet'")
    print(f"rodada {rodada}            ", db.sql(total).fetchall()[0])
#@
print("@@ pequenos")
os.mkdir("muitos"); n = 3000
t = db.sql("SELECT * FROM 'pedidos.csv'").arrow()
t = t.read_all() if hasattr(t, "read_all") else t
import pyarrow.parquet as pq
for i in range(n): pq.write_table(t.slice(i * 200, 200), f"muitos/{i:05}.parquet")
pq.write_table(t, "um.parquet")
for nome, alvo in (("1 arquivo", "um.parquet"), (f"{n} arquivos", "muitos/*.parquet")):
    ts = []
    for _ in range(5):
        a = time.perf_counter(); db.sql(f"SELECT uf, sum(valor) FROM '{alvo}' GROUP BY uf").fetchall(); ts.append(time.perf_counter() - a)
    print(f"{nome:15} {sorted(ts)[2] * 1000:7.0f} ms   {mb(alvo):6.1f} MB")
