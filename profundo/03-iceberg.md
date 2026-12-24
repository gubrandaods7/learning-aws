# Como funciona
## As camadas de metadados {2.1.7}
A consulta pede as vendas de **10 de janeiro**. Em vez de listar pastas, o motor desce por uma corrente de metadados e vai descartando o que não serve.
```desenho
fluxo({"c": (0, .5, "livro", "Catálogo", "versão atual", "gov"), "l": (1, .5, "rel", "Snapshot", "lista manifestos", "gov"), "m1": (2, 0, "nao", "Fevereiro", "manifesto, pula", "n"), "m2": (2, 1, "ok", "Janeiro", "manifesto, abre", "proc"), "a1": (3, .5, "nao", "Dia 20", "arquivo, pula", "n"), "a2": (3, 1.5, "arq", "Dia 10", "arquivo, lê", "store")}, ["c>l", "l>m1||t", "l>m2", "m2>a1||t", "m2>a2"], "Só um arquivo de dados foi aberto. O resto foi descartado lendo metadados.")
```
Cada manifesto guarda o **mínimo e o máximo** de cada coluna por arquivo. É por isso que dá para pular um arquivo sem abrir.
## Copiar ao gravar ou juntar ao ler {2.1.7 2.4.5}
Arquivo no S3 não se edita. Para corrigir a linha **c**, o Iceberg tem duas saídas:
```desenho
lados(("Copy-on-write", "proc", ft([("Antes", "a b c d", ""), ("Grava", "+a +b +c2 +d", "o arquivo todo"), ("Lê", "=a =b =c2 =d", "um arquivo")])), ("Merge-on-read", "move", ft([("Antes", "a b c d", ""), ("Grava", "-ignore_c +c2", "só a diferença"), ("Lê", "=a =b ~c =d -ignore_c =c2", "junta na hora")])), cap="Um grava devagar e lê rápido. O outro grava rápido e lê mais devagar.")
```
Pouca mudança e muita consulta pedem copy-on-write. Mudança constante, como CDC, pede merge-on-read. O **Athena** grava em merge-on-read, e o `OPTIMIZE` devolve a velocidade de leitura.
## Dois jobs na mesma tabela {2.1.7}
```desenho
linha([("10h00", "A e B começam", "os dois partem da versão 7", "n"), ("10h05", "A publica", "a tabela vai para a versão 8", "store"), ("10h06", "B é recusado", "ele ainda achava que era a 7", "bad"), ("10h06", "B tenta de novo", "confere a 8 e publica a 9", "store")])
```
Não há trava: o Iceberg aposta que não haverá conflito e só confere na hora de publicar. Se os dois mexeram **nos mesmos arquivos**, a nova tentativa também falha, com erro de commit. A saída é repetir o job ou separar os dois por partição.
# Partição e schema
## Partição oculta: as transformações {2.1.7 2.4.5}
No Hive, a partição é uma coluna a mais, e quem esquece de filtrar por ela lê a tabela inteira. No Iceberg, basta filtrar pela data.
```sql
-- Hive: precisa lembrar das colunas de partição
SELECT sum(valor) FROM vendas
WHERE ts >= timestamp '2027-01-10 00:00' AND ano = 2027 AND mes = 1 AND dia >= 10;

-- Iceberg: o filtro em ts já pula arquivos
SELECT sum(valor) FROM vendas
WHERE ts >= timestamp '2027-01-10 00:00';
```
Isso funciona porque a tabela guarda uma **transformação** da coluna original:
| Transformação | O valor | Vira a partição | Boa para |
| `day(ts)` | `2027-01-10 14:32` | `2027-01-10` | Eventos e vendas. Há também `year`, `month` e `hour` |
| `bucket(16, cliente_id)` | `42` | `14` (vai de 0 a 15) | Coluna com muitos valores, usada em igualdade |
| `truncate(3, cep)` | `01310100` | `013` | Códigos com prefixo |
| A própria coluna | `BR` | `BR` | Poucos valores, como país |
## Mudar a regra de partição {2.1.7 2.4.2}
A tabela era dividida por mês, cresceu, e agora precisa ser por dia. No Iceberg nada é regravado:
```desenho
fita([("Até 2026", "mês_11 mês_12", "regra antiga"), ("Desde 2027", "+dia_1 +dia_2 +dia_3 +dia_4", "regra nova")], "A mesma tabela, com as duas regras. Uma consulta comum lê as duas partes.")
```
É a **evolução de partição**. O SQL do Athena não tem esse comando. Rode no Spark, pelo Glue ou pelo EMR, e o Athena lê o resultado:
```sql
ALTER TABLE catalogo.db.vendas REPLACE PARTITION FIELD month(ts) WITH day(ts);
```
## Mudar o schema sem regravar {2.4.2}
Alguém renomeou a coluna `valor` para `total`. O arquivo antigo continua com o nome antigo dentro dele. O que a consulta devolve?
```desenho
grade(["", "No arquivo antigo", "Na tabela hoje", "O leitor procura", "Resultado"], [["Parquet solto", "valor = 90", "total", "o nome total", "-nulo"], ["Iceberg", "coluna 2 = 90", "coluna 2, total", "a coluna 2", "+90"]], "O Iceberg dá um número a cada coluna. O nome é só um rótulo.")
```
| Mudança | Iceberg | Parquet solto com catálogo Hive |
| Acrescentar coluna | Sim | Sim |
| Renomear coluna | Sim | A coluna antiga vira nulo |
| Remover e recriar com o mesmo nome | Começa vazia | O valor antigo reaparece |
| `int` para `bigint`, `float` para `double` | Sim | Só em tabela particionada, no Athena |
| Texto para número | Não. Crie outra coluna | Não |
# Operar no dia a dia
## O ciclo completo no Athena {2.1.7 3.2.3}
```sql
CREATE TABLE lake.pedidos (
  id bigint, cliente_id bigint, status string, valor decimal(12,2), ts timestamp)
PARTITIONED BY (day(ts), bucket(16, cliente_id))
LOCATION 's3://meu-lake/prata/pedidos/'
TBLPROPERTIES ('table_type' = 'ICEBERG');

MERGE INTO lake.pedidos p USING lake.pedidos_novos n ON p.id = n.id
WHEN MATCHED THEN UPDATE SET status = n.status, valor = n.valor
WHEN NOT MATCHED THEN INSERT VALUES (n.id, n.cliente_id, n.status, n.valor, n.ts);

SELECT * FROM lake.pedidos
FOR TIMESTAMP AS OF TIMESTAMP '2027-01-14 10:00:00 UTC';   -- viagem no tempo
```
Os outros comandos que caem:
| Comando no Athena | Faz |
| `FOR VERSION AS OF id` | Lê um snapshot específico |
| `SELECT * FROM "pedidos$history"` | Lista os snapshots. Há também `$files`, `$partitions` e `$manifests` |
| `OPTIMIZE pedidos REWRITE DATA USING BIN_PACK` | Junta arquivos pequenos e aplica exclusões pendentes |
| `VACUUM pedidos` | Expira snapshots antigos e remove arquivos órfãos |
## OPTIMIZE aumenta o espaço, VACUUM devolve {2.1.7 2.3.5}
```desenho
fita([("Antes", "4_MB 6_MB 2_MB 5_MB", "17 MB"), ("`OPTIMIZE`", "+17_MB ~4_MB ~6_MB ~2_MB ~5_MB", "34 MB"), ("`VACUUM`", "+17_MB", "17 MB")], "Depois do OPTIMIZE, os arquivos antigos ainda servem à viagem no tempo. Só saem quando os snapshots deles vencem.")
```
**Um cliente pediu para apagar os dados dele.** O `DELETE` do Athena só anota quais linhas ignorar, e elas continuam no Parquet. Para remover de verdade:
1. `DELETE` das linhas do cliente.
2. `OPTIMIZE`, para reescrever os arquivos sem elas. Confirme que os arquivos afetados entraram.
3. `VACUUM`, depois que os snapshots antigos vencerem.
4. Se o bucket tem versionamento, apague também as versões antigas no S3.
`VACUUM` sozinho não resolve, porque preserva arquivo ainda em uso.
## Aplicar CDC em uma tabela Iceberg {2.4.2 1.2.3}
O DMS entrega cada mudança com uma letra: `I` incluiu, `U` mudou, `D` apagou. O mesmo cliente pode aparecer várias vezes no lote:
```desenho
grade(["id", "op", "nome", "hora", "O que fazer"], [["~7", "~I", "~Ana", "~10h01", "~ignora"], ["~7", "~U", "~Ana Lima", "~10h05", "~ignora"], ["!7", "!U", "!Ana Souza", "!10h09", "+grava Ana Souza"], ["!8", "!D", "!Leo", "!10h07", "-apaga"]], "Só a última mudança de cada id vale. É o que o ROW_NUMBER faz no comando abaixo.")
```
```sql
MERGE INTO prata.clientes AS d
USING (
  SELECT * FROM (
    SELECT c.*, ROW_NUMBER() OVER (PARTITION BY id ORDER BY ts_mudanca DESC) AS n
    FROM bronze.clientes_cdc c
    WHERE dt = '2027-01-14')
  WHERE n = 1) AS o
ON d.id = o.id
WHEN MATCHED AND o.op = 'D' THEN DELETE
WHEN MATCHED THEN UPDATE SET nome = o.nome, uf = o.uf, ts_mudanca = o.ts_mudanca
WHEN NOT MATCHED AND o.op <> 'D' THEN INSERT (id, nome, uf, ts_mudanca)
  VALUES (o.id, o.nome, o.uf, o.ts_mudanca);
```
Sem o `ROW_NUMBER`, o `MERGE` falha: o cliente 7 da tabela encontraria três linhas na origem.
## Streaming para Iceberg {1.1.1 1.1.2}
O **Firehose** grava direto em tabelas Iceberg, inclusive em S3 Tables, e pode fazer upsert se você indicar a chave. O **Flink** e o **Glue Streaming** também gravam.
Cada gravação cria um snapshot. Com uma por minuto, são 1.440 por dia. Por isso, streaming e manutenção automática andam juntos.
# Quem mantém a tabela
## Quem cuida da manutenção {2.1.7 3.3.6}
| Onde a tabela mora | Juntar arquivos | Limpar snapshots e órfãos | Escolha quando |
| Bucket comum, por sua conta | `OPTIMIZE` agendado | `VACUUM` agendado | Precisa de controle fino |
| Bucket comum, com o Glue Data Catalog | Otimizador do Glue | Otimizadores do Glue | Já tem o bucket e não quer criar job |
| S3 Tables | Automático | Automático | Quer o menor esforço |
Os otimizadores do Glue são ligados **por tabela**, no catálogo, e usam um papel IAM com acesso ao bucket.
## S3 Tables em detalhe {2.1.7 2.1.1}
São **buckets de tabela**: dentro deles há namespaces, e dentro dos namespaces, tabelas Iceberg. Você não vê as pastas nem apaga arquivos à mão. A tabela aparece no Glue Data Catalog, e as classes são Standard ou Intelligent-Tiering.
| Manutenção | Padrão | O que dá para mudar |
| Compactação | Arquivos de 512 MB | Alvo entre 64 e 512 MB |
| Estratégia | Automática: ordena se a tabela tiver ordem definida, senão só junta | `binpack`, `sort` ou `z-order` |
| Snapshots | Guarda ao menos 1, até 120 horas | Quantidade mínima e idade máxima |
| Arquivos sem dono | Marca em 3 dias e apaga depois de 10 | Os dois prazos |
**Armadilha:** se alguém criar uma **tag** ou uma **branch** na tabela, o S3 para de expirar os snapshots dela, e o espaço volta a crescer.
## sort ou z-order? {2.4.5}
Uma tabela tem 4 arquivos, e as consultas filtram ora por cliente, ora por loja:
```desenho
grade(["A tabela está em", "Filtro por cliente", "Filtro por loja"], [["`sort` por cliente", "+abre 1 de 4", "-abre 4 de 4"], ["`z-order` por cliente e loja", "abre 2 de 4", "abre 2 de 4"]], "O sort é ótimo para uma coluna e inútil para a outra. O z-order é bom para as duas.")
```
Se a primeira coluna quase sempre está no filtro, use `sort`. Se o filtro varia, use `z-order`.
# Escolher e migrar
## Iceberg, Delta Lake e Hudi {2.1.7}
| | Iceberg | Delta Lake | Hudi |
| Origem | Netflix | Databricks | Uber |
| Ponto forte | Aberto a muitos motores | Integração com Spark e Databricks | Upsert frequente e leitura incremental |
| No Athena | Lê e grava | Só lê | Só lê |
| Em S3 Tables | Sim | Não | Não |
O guia da prova cita o Iceberg pelo nome. Com “vários motores leem e gravam a mesma tabela”, fique com ele.
## Levar uma tabela antiga para Iceberg {2.1.7 2.4.3}
A primeira pergunta é: **dá para regravar os dados?** Em uma tabela enorme, isso custa caro.
| Caminho | Regrava os dados? | Quando |
| `CREATE TABLE AS SELECT` no Athena | Sim | Tabela pequena ou média, e você quer mudar a partição |
| `add_files` ou `migrate` no Spark | Não, só cria os metadados | Tabela enorme, já em Parquet |
| `snapshot` no Spark | Não | Testar sem tocar na tabela original |
| Migração do S3 Tables, desde novembro de 2026 | Sim | Tabela Hive em Parquet, no catálogo do Glue. Sem cluster, e a original continua em uso |
# Na hora da prova
## Pegadinhas deste tema
```desenho
escolha([("ACID, UPDATE ou DELETE no data lake", "Iceberg", "gov"), ("Iceberg com o menor esforço operacional", "S3 Tables", "store"), ("Manter rápida, em bucket comum, sem criar job", "Otimizadores do Glue", "proc"), ("Ver a tabela como estava ontem", "FOR TIMESTAMP AS OF", "proc"), ("Consulta lenta com milhares de arquivos pequenos", "OPTIMIZE", "proc"), ("Espaço não para de crescer", "VACUUM", "proc")], ("A questão diz", "Pense em"))
```
- **“Apagar os dados de um cliente”** com `DELETE` não basta. Os dados seguem nos arquivos e snapshots antigos.
- **Viagem no tempo não é backup.** Some quando o snapshot expira, e não protege se apagarem o bucket.
- **Mudar a partição** vale só para dados novos. Os antigos ficam como estavam.
