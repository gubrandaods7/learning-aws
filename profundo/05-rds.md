# Escolher e configurar
## RDS, Aurora provisionado ou Aurora Serverless {2.1.1 3.2.5 4.1.6}
| | RDS | Aurora provisionado | Aurora Serverless v2 |
| Motor | PostgreSQL, MySQL, MariaDB, Oracle, SQL Server, Db2 | PostgreSQL e MySQL | PostgreSQL e MySQL |
| Armazenamento | Disco EBS que você dimensiona, com crescimento automático opcional | Cresce sozinho, 6 cópias em 3 zonas | Igual ao Aurora |
| Réplicas de leitura | Até 15 na maioria dos motores, por replicação | Até 15, no mesmo armazenamento | Até 15 |
| Escala | Trocar a classe, com breve parada | Adicionar leitores | Capacidade sobe e desce sozinha, em ACUs |
| Sinal na questão | “Oracle”, “SQL Server” | Carga alta e constante | “Imprevisível”, “ambiente de teste” |
No Aurora, a réplica lê o **mesmo disco** do principal, então o atraso costuma ficar abaixo de 100 ms. No RDS, a réplica tem disco próprio e pode atrasar bem mais.
**Clonar** um cluster Aurora leva minutos e quase não ocupa espaço, porque só o que mudar será copiado. É a resposta para “testar com dados de produção sem dobrar o custo”.
## Gerenciado não quer dizer sem trabalho {4.1.6}
| Tarefa | Banco no EC2 | RDS e Aurora | DynamoDB |
| Sistema operacional | Você | AWS | AWS |
| Correções do motor | Você | AWS, na janela que você escolher | AWS |
| Backup e failover | Você | AWS, se você ligar | AWS |
| Dimensionar | Você | Você escolhe a classe | Automático, sob demanda |
| Modelagem, índice e consulta | Você | Você | Você |
| Acesso ao sistema | Total | Nenhum | Nenhum |
Instalar banco em EC2 só se justifica quando a questão exige **acesso ao sistema operacional** ou um recurso que o RDS não oferece.
## Os bancos especializados, no detalhe {2.1.3 2.1.2}
| Serviço | O que decide a questão |
| ElastiCache | Cache para Valkey, Redis OSS ou Memcached. Se cair, o dado volta do banco |
| MemoryDB | Mesma API do Redis, mas com log durável em várias zonas. Lê em microssegundos, grava em poucos milissegundos, e pode ser o banco principal |
| Neptune | Consulta em Gremlin, openCypher ou SPARQL. “Amigos de amigos”, rede de fraude |
| DocumentDB | JSON com a API do MongoDB, índices e agregações |
| Keyspaces | Tabelas do Cassandra, sem servidor. Séries de dispositivos, histórico por chave |
| Timestream | Séries temporais. A versão LiveAnalytics não aceita clientes novos; a atual é a para InfluxDB |
Duas formas de usar cache, que aparecem como alternativas:
- **Sob demanda (lazy loading):** a aplicação procura no cache e, se não achar, lê o banco e guarda. Só ocupa memória com o que é usado, mas pode servir dado velho.
- **Gravação dupla (write-through):** toda gravação atualiza o cache junto. Nunca fica velho, mas guarda até o que ninguém lê.
O **TTL** no cache limita por quanto tempo um dado velho sobrevive.
# Concorrência
## Quem está travando quem {2.1.6 3.3.4}
```sql
-- PostgreSQL: quem espera, quem segura e há quanto tempo
SELECT e.pid AS esperando, e.query AS consulta_parada,
       s.pid AS segurando, s.state, now() - s.xact_start AS aberta_ha
FROM pg_stat_activity e
JOIN LATERAL unnest(pg_blocking_pids(e.pid)) AS b(pid) ON true
JOIN pg_stat_activity s ON s.pid = b.pid;
-- para encerrar a sessão que segura: SELECT pg_terminate_backend(pid);
```
Procure `idle in transaction`: alguém abriu transação, fez um `UPDATE` e foi almoçar. O limite `idle_in_transaction_session_timeout` encerra esse caso sozinho.
| Bloqueio | Quando ocorre | Efeito |
| De linha | `UPDATE`, `DELETE`, `SELECT ... FOR UPDATE` | Só quem quer a mesma linha espera |
| De tabela | `ALTER TABLE`, `TRUNCATE` | Todo mundo espera, até quem só lê |
| Deadlock | Dois se esperam em círculo | O banco detecta o ciclo e cancela um deles |
Leitura comum não trava gravação no PostgreSQL nem no MySQL, porque cada transação enxerga a sua versão dos dados (**MVCC**).
O **nível de isolamento** diz o que uma transação enxerga das outras:
| Nível | Comportamento |
| Read committed | Padrão do PostgreSQL. Cada comando vê o que já foi confirmado antes dele |
| Repeatable read | A transação inteira vê a mesma foto dos dados. Padrão do MySQL |
| Serializable | O resultado é o de rodar uma de cada vez. Mais seguro, com mais transações canceladas para repetir |
No **Redshift** são dois: `SNAPSHOT`, o padrão, e `SERIALIZABLE`, mais rígido. O erro `1023` indica que duas transações entraram em conflito: repita a que foi cancelada.
## Dividir trabalho sem briga {2.1.6 1.1.9}
```sql
-- Vários processos pegam tarefas da mesma tabela sem esperar uns pelos outros
UPDATE cargas SET estado = 'rodando'
WHERE id = (SELECT id FROM cargas WHERE estado = 'pendente'
            ORDER BY criada_em LIMIT 1 FOR UPDATE SKIP LOCKED)
RETURNING id;
```
Outras regras que evitam bloqueio: faça lotes de alguns milhares de linhas em vez de um `UPDATE` em tudo, crie índice com `CREATE INDEX CONCURRENTLY` e mantenha a chamada à API externa **fora** da transação.
# Desempenho
## Índices: qual e em que ordem {2.4.5}
| Índice | Bom para |
| Árvore B | Igualdade, faixa e ordenação. É o padrão |
| GIN | JSONB, vetores de texto e listas |
| BRIN | Tabela enorme gravada em ordem, como log por data. Ocupa pouquíssimo |
| Parcial | Só parte das linhas, como `WHERE situacao = 'ABERTO'` |
Em um índice composto `(cliente_id, criado_em)`, a ordem importa. Ele ajuda quem filtra por `cliente_id`, com ou sem data. Não ajuda quem filtra **só** por data. Ponha primeiro a coluna de igualdade e depois a de faixa.
Cada índice acelera leitura e atrasa gravação. Em uma carga grande, é comum remover os índices, carregar e recriar.
## Por que o banco está lento {3.3.4 3.3.2}
| Sintoma no CloudWatch | Suspeita | Ação |
| `CPUUtilization` alta | Consulta sem índice | Ver as consultas mais pesadas no Database Insights |
| `DatabaseConnections` no limite | Aplicação abrindo conexão demais | RDS Proxy |
| `ReadIOPS` alto e `FreeableMemory` baixa | Dados não cabem na memória | Classe maior, ou réplica de leitura |
| `DiskQueueDepth` alto | Disco no limite | Mais IOPS em gp3 ou io2 |
| `ReplicaLag` subindo | Réplica não acompanha | Classe igual à do principal, transações menores |
O **CloudWatch Database Insights** mostra a carga por consulta e por tipo de espera. Ele tomou o lugar do painel Performance Insights, nome que ainda aparece em material antigo. O **Enhanced Monitoring** mostra processos do sistema, a cada segundo.
# Ligar ao pipeline
## Extrair sem derrubar a aplicação {1.1.2 1.2.2 1.1.9}
```desenho
fluxo({"p": (0, 0, "db", "Principal", "a aplicação grava", "store"), "r": (1, 0, "db", "Réplica", "só leitura", "store"), "g": (2, 0, "eng", "Glue por JDBC", "8 conexões em paralelo", "proc"), "b": (3, 0, "balde", "S3", "Parquet", "store")}, ["p>r|assíncrona|t", "r>g", "g>b"], "A extração pesa na réplica, não na aplicação.")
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
## Proteger o banco {4.1.3 4.3.2 4.3.4}
- **Criptografar um banco que nasceu aberto:** não dá para ligar na instância que já existe. É preciso criar outra. O caminho clássico, e o mais cobrado, é tirar um snapshot, copiá-lo com uma chave KMS e restaurar. Desde dezembro de 2026, o RDS também aceita a chave direto na restauração, na criação de uma réplica de leitura ou em uma implantação azul/verde. Cluster Aurora novo já nasce cifrado desde fevereiro de 2026.
- **Enviar um snapshot cifrado a outra conta:** use chave gerenciada por você, compartilhe a chave e o snapshot, e lá copie com a chave local. Desde dezembro de 2026, o RDS também restaura direto do snapshot manual compartilhado.
- **Entrar sem senha:** a autenticação IAM gera um token que vale 15 minutos.
- **Girar a senha:** o Secrets Manager faz isso sozinho para RDS, Aurora, Redshift e DocumentDB.
- **Obrigar TLS:** ligue `rds.force_ssl` no grupo de parâmetros do PostgreSQL. No RDS, ele já vem ligado a partir da versão 15.
- **Testar com dados de produção:** o **clone do Aurora** fica pronto rápido e só ocupa espaço novo conforme os dados mudam.
- **Voltar minutos no tempo:** o **Backtrack**, só no Aurora MySQL, volta o próprio cluster, sem restaurar backup. Precisa ter sido ligado antes.
# Na hora da prova
## Pegadinhas deste tema
- **Multi-AZ não melhora desempenho** na forma de uma reserva. É para disponibilidade.
- **Réplica de leitura não é backup.** Um `DELETE` errado chega a ela em segundos.
- **“Sem perder nenhum dado se a zona cair”** pede replicação síncrona: Multi-AZ ou Aurora.
- **“Relatório mensal pesado”** no banco da aplicação: réplica, exportação de snapshot ou zero-ETL. Nunca uma classe maior como primeira escolha.
- **RDS não é destino de petabytes.** Para análise em escala, Redshift ou S3.
