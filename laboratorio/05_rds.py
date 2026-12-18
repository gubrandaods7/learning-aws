"""Tema 5. Índice e deadlock em um PostgreSQL de verdade (precisa do PostgreSQL instalado).
A conexão vem da variável PG, por exemplo: PG="host=localhost user=postgres password=..."
Tudo acontece no schema lab_aws, que é apagado e criado de novo. O resto do banco não muda."""
import os, re, threading, psycopg2
DSN = os.environ.get("PG", "host=localhost user=postgres") + " options='-c search_path=lab_aws'"
con = psycopg2.connect(DSN); con.autocommit = True; c = con.cursor()
c.execute("DROP SCHEMA IF EXISTS lab_aws CASCADE; CREATE SCHEMA lab_aws")
c.execute("""CREATE TABLE pedidos AS SELECT i AS id, (i::bigint * 7919) % 50000 AS cliente_id, round((random() * 500)::numeric, 2) AS valor FROM generate_series(1, 1000000) i;
CREATE TABLE contas (id int PRIMARY KEY, saldo numeric); INSERT INTO contas VALUES (1, 500), (2, 500); ANALYZE""")
def plano():
    c.execute("EXPLAIN (ANALYZE, BUFFERS, COSTS OFF) SELECT sum(valor) FROM pedidos WHERE cliente_id = 42")
    ls = [l.strip(" ->") for (l,) in c.fetchall()]
    print(next(l for l in ls if "on pedidos (" in l).split(" (")[0])
    h = re.search(r"hit=(\d+)(?: read=(\d+))?", next(l for l in ls if l.startswith("Buffers")))
    print("blocos lidos:", int(h[1]) + int(h[2] or 0)); print(ls[-1])
c.execute("SET max_parallel_workers_per_gather = 0")
print("@@ sem"); plano()
#@ indice
c.execute("CREATE INDEX ON pedidos (cliente_id)")
#@
print("@@ com"); plano()
#@ deadlock
def transfere(de, para, valor, barreira):
    k = psycopg2.connect(DSN); q = k.cursor()
    try:
        q.execute("UPDATE contas SET saldo = saldo - %s WHERE id = %s", (valor, de))    # trava a 1ª
        barreira.wait()                                                                 # a outra também
        q.execute("UPDATE contas SET saldo = saldo + %s WHERE id = %s", (valor, para))  # pede a do outro
        k.commit(); return f"{de} para {para}: ok"
    except psycopg2.errors.DeadlockDetected:
        k.rollback(); return f"{de} para {para}: deadlock detected, transação desfeita"
#@
def ao_mesmo_tempo(f, *args):
    r = []; b = threading.Barrier(2); ts = [threading.Thread(target=lambda a=a: r.append(f(*a, b))) for a in args]
    [t.start() for t in ts]; [t.join() for t in ts]; return sorted(r)
print("@@ deadlock"); print(*ao_mesmo_tempo(transfere, (1, 2, 50), (2, 1, 30)), sep="\n")
#@ ordem
def transfere_em_ordem(de, para, valor, barreira):
    k = psycopg2.connect(DSN); q = k.cursor(); barreira.wait()
    # trava as duas de uma vez, sempre a menor primeiro
    q.execute("SELECT id FROM contas WHERE id IN (%s, %s) ORDER BY id FOR UPDATE", (de, para))
    q.execute("UPDATE contas SET saldo = saldo - %s WHERE id = %s", (valor, de))
    q.execute("UPDATE contas SET saldo = saldo + %s WHERE id = %s", (valor, para))
    k.commit(); return f"{de} para {para}: ok"
#@
print("@@ ordem"); print(*ao_mesmo_tempo(transfere_em_ordem, (1, 2, 50), (2, 1, 30)), sep="\n")
