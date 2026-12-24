"""Tema 1. A mesma tabela em seis formatos: quanto ocupa, quanto se lê e o que cada um esquece."""
import duckdb, gzip, os, shutil, tempfile
import pyarrow as pa, pyarrow.orc as orc, pyarrow.parquet as pq
from pyiceberg.avro.file import AvroOutputFile
from pyiceberg.io.pyarrow import PyArrowFileIO
from pyiceberg.schema import Schema
from pyiceberg.typedef import Record
from pyiceberg.types import DoubleType, LongType, NestedField, StringType
d = tempfile.mkdtemp(); os.chdir(d); db = duckdb.connect()
db.sql("SET threads = 1"); db.sql("SELECT setseed(0.42)")                # sorteio de verdade
db.sql("""CREATE TABLE vendas AS SELECT i AS pedido_id, 1 + floor(random() * 50000)::bigint AS cliente_id,
            ['SP','SP','SP','RJ','RJ','MG','BA','PR'][1 + floor(random() * 8)::int] AS uf,
            ['app','site','loja'][1 + floor(random() * 3)::int] AS canal, ['pago','pago','pago','cancelado'][1 + floor(random() * 4)::int] AS status,
            round(20 + random() * 480, 2)::double AS valor,
            strftime(TIMESTAMP '2027-01-01' + INTERVAL (i * 4) SECOND, '%Y-%m-%d %H:%M:%S') AS criado_em
          FROM range(600000) t(i)""")
t = db.sql("SELECT * FROM vendas").arrow(); t = t.read_all() if hasattr(t, "read_all") else t
mb = lambda f: os.path.getsize(f) / 1e6
print("@@ tamanhos")
db.sql("COPY vendas TO 'v.csv' (HEADER)"); db.sql("COPY vendas TO 'v.json' (FORMAT json)")
with open("v.csv", "rb") as a, gzip.open("v.csv.gz", "wb") as b: shutil.copyfileobj(a, b)
tipo = {"pedido_id": LongType(), "cliente_id": LongType(), "valor": DoubleType()}
esquema = Schema(*[NestedField(i + 1, c, tipo.get(c, StringType()), required=True) for i, c in enumerate(t.column_names)])
with AvroOutputFile(PyArrowFileIO().new_output(os.path.join(d, "v.avro").replace("\\", "/")), esquema, "venda", metadata={"avro.codec": "zstandard"}) as a:
    for lote in t.to_batches(20000): a.write_block([Record(*l) for l in zip(*[c.to_pylist() for c in lote.columns])])
orc.write_table(t, "v.orc", compression="zstd"); pq.write_table(t, "v.parquet", compression="zstd")
def colunas(arq, quais):                                               # bytes que o leitor busca, segundo o rodapé
    m = pq.ParquetFile(arq).metadata
    return sum(c.total_compressed_size for g in range(m.num_row_groups) for c in (m.row_group(g).column(i) for i in range(m.num_columns)) if c.path_in_schema in quais) / 1e6
for nome, f in (("JSON", "v.json"), ("CSV", "v.csv"), ("Avro", "v.avro"), ("CSV em gzip", "v.csv.gz"), ("ORC", "v.orc"), ("Parquet", "v.parquet")): print(f"{nome:14}{mb(f):6.1f} MB")
print(f"\nSomar valor por uf: o Parquet busca {colunas('v.parquet', {'uf', 'valor'}):.1f} MB")
print("@@ colunas")
for c in t.column_names: print(f"{c:12}{colunas('v.parquet', {c}):6.2f} MB")
print("@@ compressao")
for c in ("none", "snappy", "zstd", "gzip"):
    pq.write_table(t, "c.parquet", compression=c); print(f"Parquet {c:8}{mb('c.parquet'):6.1f} MB")
print("@@ dicionario")
for usa in (False, True):
    pq.write_table(t.select(["uf"]), "u.parquet", compression="none", use_dictionary=usa); print(f"uf, {'com' if usa else 'sem'} dicionário {os.path.getsize('u.parquet') / 1e3:8.0f} KB")
print("@@ ordem")
#@ ordem
def pula(tabela, corte):
    pq.write_table(tabela, "o.parquet", row_group_size=60000)          # 10 grupos de linhas
    m = pq.ParquetFile("o.parquet").metadata; v = tabela.column_names.index("valor")
    faixas = [m.row_group(g).column(v).statistics for g in range(m.num_row_groups)]
    return sum(f.max <= corte for f in faixas), len(faixas)            # grupos que nem precisam ser abertos
#@
print("como chegou:        pula %d de %d grupos" % pula(t, 450)); print("ordenado por valor: pula %d de %d grupos" % pula(t.sort_by("valor"), 450))
print("@@ tipos")
#@ tipos
db.sql("CREATE TABLE lojas AS SELECT 19.90::decimal(9,2) AS taxa, NULL::varchar AS apelido, '' AS nota")
db.sql("COPY lojas TO 'l.csv' (HEADER)"); db.sql("COPY lojas TO 'l.parquet'")
for f in ("l.csv", "l.parquet"):
    r = db.sql(f"FROM '{f}'"); print(f"{f:10}", dict(zip(r.columns, map(str, r.types))), r.fetchall()[0])
#@
