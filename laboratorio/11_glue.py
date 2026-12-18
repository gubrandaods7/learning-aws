"""Tema 11. O miolo de um job: limpar, separar o que é ruim e gravar. Roda no Spark local."""
import os, tempfile, logging
from pyspark.sql import SparkSession, functions as F, Window
sp = SparkSession.builder.master("local[2]").config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", 4).getOrCreate(); sp.sparkContext.setLogLevel("ERROR")
d = tempfile.mkdtemp()
open(f"{d}/bronze.json", "w").write("\n".join([
    '{"pedido_id": 1, "cliente": "ana", "valor": "90.50", "ts": "2027-01-28T10:00:00"}',
    '{"pedido_id": 1, "cliente": "ana", "valor": "99.50", "ts": "2027-01-28T11:00:00"}',
    '{"pedido_id": 2, "cliente": "leo", "valor": 40, "ts": "2027-01-28T10:05:00"}',
    '{"pedido_id": 3, "cliente": null, "valor": "12.00", "ts": "2027-01-28T10:06:00"}',
    '{"pedido_id": 4, "cliente": "rui", "valor": "doze", "ts": "2027-01-28T10:07:00"}',
    '{"pedido_id": 5, "cliente": "bia", "valor": "-7", "ts": "2027-01-28T10:08:00"}']))
bruto = sp.read.json(f"{d}/bronze.json")
#@ limpar
def prepara(df):
    ult = Window.partitionBy("pedido_id").orderBy(F.col("ts").desc())
    return (df.withColumn("valor_num", F.expr("try_cast(valor AS decimal(12,2))"))     # texto ruim vira nulo
              .withColumn("ts", F.to_timestamp("ts")).withColumn("dia", F.to_date("ts"))
              .withColumn("n", F.row_number().over(ult)).filter("n = 1").drop("n"))
def motivo():
    return (F.when(F.col("cliente").isNull(), "sem cliente")
             .when(F.col("valor_num").isNull(), "valor não é número")
             .when(F.col("valor_num") < 0, "valor negativo"))
tudo = prepara(bruto).withColumn("motivo", motivo())
bons  = tudo.filter("motivo IS NULL").select("pedido_id", "cliente", F.col("valor_num").alias("valor"), "dia")
ruins = tudo.filter("motivo IS NOT NULL").select("pedido_id", "cliente", "valor", "motivo")
#@
print("@@ bons"); [print(r.pedido_id, r.cliente, r.valor, r.dia) for r in bons.orderBy("pedido_id").collect()]
print("@@ ruins"); [print(r.pedido_id, r.cliente, r.valor, "|", r.motivo) for r in ruins.orderBy("pedido_id").collect()]
print("@@ conta"); e, b, q, u = bruto.count(), bons.count(), ruins.count(), bruto.select("pedido_id").distinct().count()
print(f"entraram {e}, repetidos {e - u}, bons {b}, quarentena {q}: {e - u} + {b} + {q} = {e - u + b + q}")
