"""Tema 3. Snapshots, correção e viagem no tempo, com PyIceberg e um catálogo local."""
import tempfile, datetime as dt, pyarrow as pa, warnings; warnings.filterwarnings("ignore")
from pyiceberg.catalog.sql import SqlCatalog
d = tempfile.mkdtemp()
cat = SqlCatalog("local", uri=f"sqlite:///{d}/cat.db", warehouse=f"file://{d}"); cat.create_namespace("lake")
esq = pa.schema([("id", pa.int64()), ("cliente", pa.string()), ("valor", pa.float64())])
lote = lambda *l: pa.Table.from_pylist([dict(zip(("id", "cliente", "valor"), x)) for x in l], schema=esq)
#@ gravar
t = cat.create_table("lake.pedidos", schema=esq)
t.append(lote((1, "ana", 120.0), (2, "leo", 80.0)))        # carga da manhã
t.append(lote((3, "bia", 45.0)))                           # carga da tarde
t.upsert(lote((2, "leo", 95.0), (4, "rui", 60.0)), join_cols=["id"])   # corrige o 2, inclui o 4
#@
print("@@ linhas")
for r in sorted(t.scan().to_arrow().to_pylist(), key=lambda r: r["id"]): print(r["id"], r["cliente"], r["valor"])
print("@@ snapshots")
for i, s in enumerate(t.snapshots(), 1): print(f"{i}  {s.summary.operation.value:10} linhas na tabela: {s.summary['total-records']:>2}   arquivos: {s.summary['total-data-files']}")
#@ voltar
primeiro = t.snapshots()[0].snapshot_id
antes = t.scan(snapshot_id=primeiro).to_arrow()            # lê a tabela como ela era
#@
print("@@ voltou")
for r in antes.to_pylist(): print(r["id"], r["cliente"], r["valor"])
#@ coluna
from pyiceberg.types import StringType
antes = {f.file.file_path for f in t.scan().plan_files()}
with t.update_schema() as u: u.add_column("cupom", StringType())
depois = {f.file.file_path for f in t.scan().plan_files()}
#@
print("@@ coluna")
print("colunas:", [c.name for c in t.schema().fields]); print("arquivos regravados:", len(depois - antes))
