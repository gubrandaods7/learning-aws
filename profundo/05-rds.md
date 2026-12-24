# Escolher
## RDS e Aurora: onde fica o disco {2.1.1 3.2.5 4.1.6}
```desenho
lados(("RDS", "store", ft([("Principal", "+disco_1", ""), ("Réplica", "+disco_2", "recebe pela rede e pode atrasar")])), ("Aurora", "proc", ft([("Principal", "=disco_único", "6 cópias em 3 zonas"), ("Réplica", "=o_mesmo_disco", "atraso abaixo de 100 ms")])), cap="No RDS cada banco tem o seu disco. No Aurora todos leem o mesmo.")
```
| | RDS | Aurora provisionado | Aurora Serverless v2 |
| Motor | PostgreSQL, MySQL, MariaDB, Oracle, SQL Server, Db2 | PostgreSQL e MySQL | PostgreSQL e MySQL |
| Armazenamento | Você dimensiona, com crescimento automático opcional | Cresce sozinho | Cresce sozinho |
| Escala | Trocar a classe, com breve parada | Adicionar leitores | Sobe e desce sozinha, em ACUs |
| Sinal na questão | “Oracle”, “SQL Server” | Carga alta e constante | “Imprevisível”, “ambiente de teste” |
Os três aceitam até **15 réplicas de leitura**, no RDS na maioria dos motores.
**Clonar** um cluster Aurora leva minutos e quase não ocupa espaço, porque só o que mudar será copiado. É a resposta para “testar com dados de produção sem dobrar o custo”.
## Gerenciado não quer dizer sem trabalho {4.1.6}
```desenho
grade(["Quem cuida de", "Banco no EC2", "RDS e Aurora", "DynamoDB"], [["Sistema operacional", "!você", "+AWS", "+AWS"], ["Correções do motor", "!você", "+AWS, na janela que você marca", "+AWS"], ["Backup e failover", "!você", "+AWS, se você ligar", "+AWS"], ["Tamanho", "!você", "!você escolhe a classe", "+automático, sob demanda"], ["Modelagem e consulta", "!você", "!você", "!você"]])
```
Banco em EC2 só se justifica quando a questão exige **acesso ao sistema operacional** ou um recurso que o RDS não oferece.
## Os bancos especializados, no detalhe {2.1.3 2.1.2}
| Serviço | O que decide a questão |
| ElastiCache | Cache para Valkey, Redis OSS ou Memcached. Se cair, o dado volta do banco |
| MemoryDB | Mesma API do Redis, mas durável em várias zonas. Pode ser o banco principal |
| Neptune | Grafo, com Gremlin, openCypher ou SPARQL. “Amigos de amigos”, rede de fraude |
| DocumentDB | JSON com a API do MongoDB, índices e agregações |
| Keyspaces | Tabelas do Cassandra, sem servidor. Séries de dispositivos, histórico por chave |
| Aurora PostgreSQL | SQL com transação, e vetores com pgvector |
| Timestream | Séries temporais. A versão LiveAnalytics não aceita clientes novos; a atual é a para InfluxDB |
## Duas formas de usar cache {2.1.2}
O preço de um produto muda de 80 para 95. O que o cliente vê em cada estratégia?
```desenho
grade(["Momento", "No banco", "Sob demanda", "Gravação dupla"], [["Alguém lê o preço", "80", "80", "80"], ["O preço muda", "95", "-80, velho", "+95"], ["Outro lê", "95", "-80, velho", "+95"], ["O TTL vence e alguém lê", "95", "+95", "+95"]], "O que está no cache a cada passo.")
```
- **Sob demanda (lazy loading):** só guarda o que alguém pediu. Ocupa pouco, mas pode servir dado velho até o **TTL** vencer.
- **Gravação dupla (write-through):** toda gravação atualiza o cache junto. Nunca fica velho, mas guarda até o que ninguém lê.
# Não perder dados
## Quatro formas de ter cópia, quatro motivos {2.3.6 2.1.1}
```desenho
grade(["Cópia", "A zona caiu", "Banco lento", "A região caiu", "Apagaram a tabela"], [["Multi-AZ, uma reserva", "+troca sozinho", "-não, fica parada", "-não", "-não"], ["Multi-AZ em cluster", "+troca sozinho", "+sim", "-não", "-não"], ["Réplica de leitura", "!promover à mão", "+sim", "!se estiver em outra", "-não"], ["Aurora Global", "+o Aurora já cobre", "+sim", "+sim", "-não"], ["Backup", "!restaurar", "-não", "!se foi copiado", "+sim"]], "Uma tabela apagada some também nas réplicas. Só o backup traz de volta.")
```
**Como a mudança chega na cópia:** síncrona na Multi-AZ de uma reserva, semissíncrona na de cluster, que tem duas, e assíncrona nas réplicas. No Aurora Global, o atraso fica em geral abaixo de 1 segundo.
## Backup: voltar a um minuto exato {2.3.6}
```desenho
linha([("14h32", "Alguém apaga tudo", "um DELETE sem WHERE", "bad"), ("14h40", "Você restaura", "para as 14h31, em um banco novo", "move"), ("Depois", "Aponta a aplicação", "o endereço mudou", "store")])
```
O backup automático permite voltar a qualquer segundo da retenção, de até **35 dias**. Ele some junto com a instância, a menos que você peça para manter. O **snapshot manual** fica até você apagar e pode ir para outra região ou conta.
No **Aurora MySQL**, o **Backtrack** volta o próprio cluster no tempo, sem criar outro. Precisa ter sido ligado antes.
# Concorrência
## Quem está travando quem {2.1.6 3.3.4}
A aplicação parou. Esta consulta mostra quem espera e quem segura:
```sql
SELECT e.pid AS esperando, e.query AS consulta_parada,
       s.pid AS segurando, s.state, now() - s.xact_start AS aberta_ha
FROM pg_stat_activity e
JOIN LATERAL unnest(pg_blocking_pids(e.pid)) AS b(pid) ON true
JOIN pg_stat_activity s ON s.pid = b.pid;
```
```desenho
grade(["esperando", "consulta_parada", "segurando", "state", "aberta_ha"], [["812", "UPDATE ...", "!790", "!idle in transaction", "!00:47:12"], ["815", "UPDATE ...", "!790", "!idle in transaction", "!00:47:12"]], "O culpado é o 790: abriu uma transação, fez um UPDATE e está parado há 47 minutos.", True)
```
Encerre com `SELECT pg_terminate_backend(790)`. Para não repetir, ligue `idle_in_transaction_session_timeout`.
| Bloqueio | Quando ocorre | Quem espera |
| De linha | `UPDATE`, `DELETE`, `SELECT ... FOR UPDATE` | Só quem quer a mesma linha |
| De tabela | `ALTER TABLE`, `TRUNCATE` | Todo mundo, até quem só lê |
| Deadlock | Dois se esperam em círculo | O banco cancela um deles |
Para reduzir: transações curtas, mesma ordem de acesso às tabelas e nada de chamada a API externa dentro da transação. No **Redshift**, os bloqueios estão em `svv_transactions`, com `granted = false`.
## O que uma transação enxerga da outra {2.1.6}
A transação 1 lê o saldo. No meio dela, a transação 2 muda o saldo de 100 para 50 e confirma. O que a 1 vê se ler de novo?
```desenho
grade(["Nível de isolamento", "1ª leitura", "2ª leitura, depois da mudança"], [["Read committed", "100", "!50"], ["Repeatable read", "100", "+100"], ["Serializable", "100", "+100"]], "Read committed vê o que já foi confirmado. Os outros dois enxergam a foto do começo.")
```
- **Read committed** é o padrão do PostgreSQL. **Repeatable read** é o do MySQL.
- **Serializable** garante o resultado de rodar uma transação de cada vez. É o mais seguro, e mais transações são canceladas para repetir.
- Leitura comum não trava gravação em nenhum dos dois bancos, porque cada transação vê a sua versão dos dados. É o **MVCC**.
No **Redshift** os níveis são `SNAPSHOT`, o padrão, e `SERIALIZABLE`. O erro `1023` indica que duas transações entraram em conflito: repita a que foi cancelada.
## Dividir trabalho sem briga {2.1.6 1.1.9}
Três processos pegam tarefas da mesma fila. Com `SKIP LOCKED`, quem encontra uma tarefa travada pula para a próxima, em vez de esperar:
```desenho
fita([("Processo A", "+tarefa_1 ~tarefa_2 ~tarefa_3", "pega a 1"), ("Processo B", "-tarefa_1 +tarefa_2 ~tarefa_3", "pula a 1"), ("Processo C", "-tarefa_1 -tarefa_2 +tarefa_3", "pula a 1 e a 2")])
```
```sql
UPDATE cargas SET estado = 'rodando'
WHERE id = (SELECT id FROM cargas WHERE estado = 'pendente'
            ORDER BY criada_em LIMIT 1 FOR UPDATE SKIP LOCKED)
RETURNING id;
```
Duas outras regras evitam bloqueio: faça lotes de alguns milhares de linhas em vez de um `UPDATE` em tudo, e crie índice com `CREATE INDEX CONCURRENTLY`.
# Desempenho
## Índices: qual e em que ordem {2.4.5}
O índice `(cliente_id, criado_em)` guarda as linhas nesta ordem. Compare os dois filtros:
```desenho
lados(("cliente_id = 9", "store", grade(["cliente", "data"], [["~7", "~05/01"], ["~7", "~20/01"], ["+9", "+05/01"], ["+9", "+17/01"], ["~12", "~05/01"]], "", True, True)), ("criado_em = 05/01", "bad", grade(["cliente", "data"], [["~7", "!05/01"], ["~7", "~20/01"], ["~9", "!05/01"], ["~9", "~17/01"], ["~12", "!05/01"]], "", True, True)), cap="No primeiro filtro, as linhas estão juntas, e o índice vai direto nelas. No segundo, estão espalhadas, e ele pouco ajuda.")
```
Ponha primeiro a coluna de **igualdade** e depois a de **faixa**.
| Índice | Bom para |
| Árvore B | Igualdade, faixa e ordenação. É o padrão |
| GIN | JSONB, vetores de texto e listas |
| BRIN | Tabela enorme gravada em ordem, como log por data. Ocupa pouquíssimo |
| Parcial | Só parte das linhas, como `WHERE situacao = 'ABERTO'` |
Cada índice acelera leitura e atrasa gravação. Em uma carga grande, é comum remover os índices, carregar e recriar.
## Por que o banco está lento {3.3.4 3.3.2}
| Sintoma no CloudWatch | Suspeita | Ação |
| `CPUUtilization` alta | Consulta sem índice | Ver as mais pesadas no Database Insights |
| `DatabaseConnections` no limite | Aplicação abre conexão demais | RDS Proxy |
| `ReadIOPS` alto e `FreeableMemory` baixa | Dados não cabem na memória | Classe maior, ou réplica de leitura |
| `DiskQueueDepth` alto | Disco no limite | Mais IOPS em gp3 ou io2 |
| `ReplicaLag` subindo | Réplica não acompanha | Classe igual à do principal, transações menores |
O **CloudWatch Database Insights** mostra a carga por consulta e por tipo de espera. Ele tomou o lugar do Performance Insights, nome que ainda aparece em material antigo. O **Enhanced Monitoring** mostra processos do sistema, a cada segundo.
# Ligar ao pipeline
## Levar dados do RDS para análise {2.1.4 1.1.2}
| Opção | Quando |
| Consulta federada do Redshift | Ler ao vivo, em volume pequeno, sem copiar |
| Zero-ETL do Aurora para o Redshift | Cópia contínua sem manter pipeline |
| DMS com CDC para o S3 | Data lake com histórico de mudanças |
| Glue com JDBC | Extração em lote com transformação |
| Exportar snapshot para o S3 | Carga única em Parquet, sem pesar no banco |
## Extrair sem derrubar a aplicação {1.1.2 1.2.2 1.1.9}
```desenho
fluxo({"p": (0, 0, "db", "Principal", "a aplicação grava", "store"), "r": (1, 0, "db", "Réplica", "só leitura", "store"), "g": (2, 0, "eng", "Glue por JDBC", "8 conexões", "proc"), "b": (3, 0, "balde", "S3", "Parquet", "store")}, ["p>r|assíncrona|t", "r>g", "g>b"], "A extração pesa na réplica, não na aplicação.")
```
Por padrão, uma leitura JDBC usa **uma conexão** e passa a tabela inteira por ela. Para paralelizar no Glue, informe a coluna de divisão e o número de partes:
```python
pedidos = glueContext.create_dynamic_frame.from_options(
    connection_type="postgresql",
    connection_options={
        "useConnectionProperties": "true", "connectionName": "loja-replica",
        "dbtable": "public.pedidos",
        "hashfield": "id",           # coluna usada para dividir
        "hashpartitions": "8"})      # 8 leituras ao mesmo tempo
```
Escolha uma coluna bem distribuída. E não exagere: 100 partes são 100 conexões no banco.
## Criptografar um banco que nasceu aberto {4.3.2}
Não dá para ligar a criptografia na instância que já existe. É preciso criar outra, e este é o caminho mais cobrado:
```desenho
fluxo({"a": (0, 0, "db", "Banco aberto", "sem criptografia", "bad"), "s": (1, 0, "arq", "Snapshot", "ainda aberto", "n"), "c": (2, 0, "chave", "Cópia", "com chave do KMS", "gov"), "b": (3, 0, "db", "Banco novo", "criptografado", "store")}, ["a>s", "s>c|copia", "c>b|restaura"], "Depois, aponte a aplicação para o banco novo.")
```
Desde dezembro de 2026, o RDS também aceita a chave direto na restauração, na criação de uma réplica de leitura ou em uma implantação azul/verde. Cluster Aurora novo já nasce cifrado desde fevereiro de 2026.
**Enviar um snapshot cifrado a outra conta:** use chave gerenciada por você, compartilhe a chave e o snapshot, e lá copie com a chave local. Desde dezembro de 2026, o RDS também restaura direto do snapshot manual compartilhado.
## Proteger o banco {4.1.3 4.3.4}
- **Entrar sem senha:** a autenticação IAM gera um token que vale 15 minutos.
- **Girar a senha:** o Secrets Manager faz isso sozinho para RDS, Aurora, Redshift e DocumentDB.
- **Obrigar TLS:** ligue `rds.force_ssl` no grupo de parâmetros do PostgreSQL. No RDS, ele já vem ligado a partir da versão 15.
# Na hora da prova
## Pegadinhas deste tema
```desenho
escolha([("Relatórios deixam o banco lento", "Réplica de leitura", "store"), ("Não perder nenhum dado se a zona cair", "Multi-AZ ou Aurora", "store"), ("Centenas de Lambdas esgotam as conexões", "RDS Proxy", "move"), ("Carga imprevisível, em SQL", "Aurora Serverless v2", "proc"), ("Testar com dados de produção", "Clone do Aurora", "store"), ("Exige acesso ao sistema operacional", "Banco em EC2", "n"), ("Petabytes para análise", "Redshift ou S3", "proc")], ("A questão diz", "Pense em"))
```
- **Multi-AZ com uma reserva não melhora desempenho.** É só para disponibilidade.
- **Réplica de leitura não é backup.** Um `DELETE` errado chega a ela em segundos.
- **“Relatório mensal pesado”** nunca pede uma classe maior como primeira escolha. Pense em réplica, exportação de snapshot ou zero-ETL.
