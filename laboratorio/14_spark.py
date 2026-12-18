"""Tema 14. Ler o plano do Spark: dois JOINs iguais, um com shuffle e outro sem. Roda no Spark local."""
import os, re, tempfile, time
from pyspark.sql import SparkSession, functions as F
sp = (SparkSession.builder.master("local[2]").config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", 8)
      .config("spark.sql.autoBroadcastJoinThreshold", -1).config("spark.sql.adaptive.enabled", "false").getOrCreate()); sp.sparkContext.setLogLevel("ERROR")
d = tempfile.mkdtemp()
sp.range(3_000_000).selectExpr("id AS pedido_id", "id % 27 AS uf_id", "cast(id % 500 AS double) AS valor", "date_add(date'2027-01-01', cast(id % 30 AS int)) AS dia").write.partitionBy("dia").parquet(f"{d}/pedidos")
sp.range(27).selectExpr("id AS uf_id", "concat('UF', id) AS uf").write.parquet(f"{d}/ufs")
#@ dois
pedidos, ufs = sp.read.parquet(f"{d}/pedidos"), sp.read.parquet(f"{d}/ufs")
dia = pedidos.filter("dia = '2027-01-15' AND valor > 400")
comum     = dia.join(ufs, "uf_id").groupBy("uf").agg(F.sum("valor"))
broadcast = dia.join(F.broadcast(ufs), "uf_id").groupBy("uf").agg(F.sum("valor"))
#@
def plano(df):
    p = df._jdf.queryExecution().executedPlan().toString()
    return [x for x in re.findall(r"(SortMergeJoin|BroadcastHashJoin|Exchange hashpartitioning\(\w+|BroadcastExchange|Sort \[)", p)], p
print("@@ plano")
for n, df in (("comum", comum), ("broadcast", broadcast)):
    l, p = plano(df); print(f"{n:10} {'SortMergeJoin' if 'SortMergeJoin' in l else 'BroadcastHashJoin':18} shuffles: {sum('hashpartitioning' in x for x in l)}   ordenações: {sum('Sort [' in x for x in l)}")
print("mesmo resultado:", sorted(map(tuple, comum.collect())) == sorted(map(tuple, broadcast.collect())))
print("@@ filtro"); p = plano(dia)[1]
print("PartitionFilters:", re.search(r"PartitionFilters: \[(.*?)\], PushedFilters", p)[1].split(", ")[-1]); print("PushedFilters:   ", re.search(r"PushedFilters: \[(.*?)\], ReadSchema", p)[1])
#@ particoes
todos = pedidos.count()
mb = 12 * 1024                                        # dado que passa no shuffle: 12 GB
alvo = 128                                            # cada tarefa com cerca de 128 MB
print_ = f"{mb} MB / {alvo} MB = {mb // alvo} partições"
#@
print("@@ particoes"); print(print_)
