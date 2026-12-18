"""Tema 20. Investigar eventos do CloudTrail com SQL. Dados ilustrativos, no formato real; roda no DuckDB."""
import duckdb, json, os, tempfile
os.chdir(tempfile.mkdtemp())
def ev(h, fonte, nome, tipo, quem, ip, erro=None): return {"eventTime": f"2027-02-17T{h}Z", "eventSource": fonte, "eventName": nome, "sourceIPAddress": ip, "errorCode": erro, "userIdentity": {"type": tipo, "arn": quem}}
A = "arn:aws:sts::111122223333:assumed-role/"; glue, leo, x = A + "glue-etl/job", "arn:aws:iam::111122223333:user/leo", A + "painel/app"
evs = [ev("06:00:11", "glue.amazonaws.com", "GetTable", "AssumedRole", glue, "10.0.1.8"), ev("14:01:02", "signin.amazonaws.com", "ConsoleLogin", "IAMUser", leo, "203.0.113.7"),
       ev("14:02:40", "glue.amazonaws.com", "GetTables", "IAMUser", leo, "203.0.113.7"), ev("14:03:15", "glue.amazonaws.com", "DeleteTable", "IAMUser", leo, "203.0.113.7")]
evs += [ev(f"14:{m:02}:00", "athena.amazonaws.com", "GetTable", "AssumedRole", x, "10.0.1.9", "EntityNotFoundException") for m in range(5, 17)]
json.dump({"Records": evs}, open("trilha.json", "w"))
db = duckdb.connect(); db.execute("SET TimeZone = 'UTC'").fetchall(); db.sql("CREATE VIEW trilha AS SELECT unnest(Records, recursive := false) AS r FROM 'trilha.json'")
#@ quem
quem = """
SELECT strftime(r.eventTime::timestamp, '%H:%M') AS hora, r.eventName AS acao,
       split_part(r.userIdentity.arn, '/', -1) AS quem, r.sourceIPAddress AS ip
FROM trilha
WHERE r.userIdentity.arn = (SELECT any_value(r.userIdentity.arn) FROM trilha WHERE r.eventName = 'DeleteTable')
ORDER BY 1"""
#@
print("@@ quem"); [print(*l, sep="   ") for l in db.sql(quem).fetchall()]
#@ erros
erros = """
SELECT split_part(r.userIdentity.arn, '/', -2) AS papel, r.errorCode AS erro, count(*) AS vezes,
       strftime(min(r.eventTime::timestamp), '%H:%M') AS primeira
FROM trilha WHERE r.errorCode IS NOT NULL GROUP BY 1, 2 ORDER BY 3 DESC"""
#@
print("@@ erros"); [print(*l, sep="   ") for l in db.sql(erros).fetchall()]
