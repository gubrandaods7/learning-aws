"""Job do Glue: CSV da bronze para Parquet particionado na prata. Parâmetros: --BUCKET e --TempDir."""
import sys
from awsglue.context import GlueContext
from awsglue.dynamicframe import DynamicFrame
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from pyspark.sql import functions as F, Window

args = getResolvedOptions(sys.argv, ["JOB_NAME", "BUCKET"])
glue = GlueContext(SparkContext.getOrCreate()); job = Job(glue); job.init(args["JOB_NAME"], args)

bruto = glue.create_dynamic_frame.from_options(
    "s3", {"paths": [f"s3://{args['BUCKET']}/bronze/vendas/"], "recurse": True}, "csv", {"withHeader": True},
    transformation_ctx="bruto")                                             # sem isto, o bookmark não funciona
if "--SOMENTE_LEITURA" in sys.argv:
    print("Linhas lidas sem gravar:", bruto.count())
elif bruto.count() == 0:
    print("Nada novo para processar")
else:
    ultima = Window.partitionBy("venda_id").orderBy(F.col("ts").desc())
    prata = (bruto.toDF()
        .withColumn("venda_id", F.col("venda_id").cast("long"))
        .withColumn("valor", F.expr("try_cast(valor AS decimal(12,2))"))
        .withColumn("ts", F.to_timestamp("ts")).withColumn("dt", F.to_date("ts").cast("string"))
        .where("valor IS NOT NULL")
        .withColumn("n", F.row_number().over(ultima)).where("n = 1").drop("n")
        .repartition("dt"))                                                     # um arquivo por dia

    destino = glue.getSink(connection_type="s3", path=f"s3://{args['BUCKET']}/prata/vendas/",
                           enableUpdateCatalog=True, updateBehavior="UPDATE_IN_DATABASE", partitionKeys=["dt"])
    destino.setCatalogInfo(catalogDatabase="loja", catalogTableName="vendas"); destino.setFormat("glueparquet")
    destino.writeFrame(DynamicFrame.fromDF(prata, glue, "prata"))

job.commit()                                                                # grava a posição do bookmark
