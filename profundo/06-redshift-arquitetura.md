# Desenhar tabelas
## Nó, slice e bloco {2.1.2 2.4.5}
O cluster se divide em **nós**, cada nó em **slices**, e cada slice guarda a sua parte em **blocos de 1 MB**, um conjunto por coluna. Todos os slices trabalham ao mesmo tempo, e a consulta só termina quando o **mais lento** termina.
Para cada bloco, o Redshift guarda na memória o menor e o maior valor. É o **mapa de zonas**, e é ele que faz a sort key funcionar.
## Estilos de distribuição {2.4.1 2.4.5}
| Estilo | Use em | Evite quando |
| `AUTO`, o padrão | Na dúvida. Começa como ALL em tabela pequena e muda conforme cresce | Você já conhece bem o padrão de JOIN |
| `KEY` | Tabela fato grande e a maior dimensão, na coluna do JOIN | A coluna tem poucos valores ou um valor dominante |
| `ALL` | Dimensão que muda pouco | Tabela grande ou muito atualizada: multiplica espaço e carga |
| `EVEN` | Tabela sem JOIN, ou sem escolha clara | Há JOIN frequente com outra tabela grande |
## A DISTKEY é boa? Três testes {2.4.1 3.4.5}
A distribuição é pelo `cliente_id`, mas em 40% das vendas ele está nulo. Todos os nulos caem no mesmo slice:
```desenho
barras([("Slice 1, com os nulos", 55, "55%", "bad"), ("Slice 2", 15, "15%", "proc"), ("Slice 3", 15, "15%", "proc"), ("Slice 4", 15, "15%", "proc")], "Parte das linhas em cada slice. Os outros três terminam e ficam esperando o primeiro. Isso é skew.")
```
1. **Muitos valores distintos?** `uf` tem 27. Em um cluster de 64 slices, sobrariam slices vazios.
2. **Nenhum valor domina?** Nulo e “consumidor final” são os culpados de sempre.
3. **É a coluna do maior `JOIN`?** Se não for, as linhas vão viajar do mesmo jeito.
**Data na DISTKEY** é um erro comum: as vendas de hoje caem em um slice só, e a consulta de hoje usa um só.
```sql
SELECT "table", diststyle, skew_rows, unsorted, stats_off, tbl_rows
FROM svv_table_info ORDER BY size DESC;
```
`skew_rows` é a razão entre o slice mais cheio e o mais vazio. Perto de 1 é ótimo. Acima de 4, reveja a chave.
## Sort key: a ordem das colunas importa {2.4.5}
Com `SORTKEY (data, uf)`, a tabela fica como uma lista telefônica: primeiro por data e, dentro de cada data, por estado.
```desenho
grade(["A consulta filtra por", "Pula blocos?"], [["data", "+Sim"], ["data e uf", "+Sim, ainda mais"], ["só uf", "-Não. Há SP espalhado em todas as datas"]])
```
Essa é a chave **composta**, a padrão. A **intercalada** dá peso igual às colunas, até 8, mas exige manutenção cara e é rara hoje.
## Um esquema estrela, com as escolhas explicadas {2.4.1 2.4.5}
```sql
CREATE TABLE fato_vendas (
  venda_id     bigint        ENCODE az64,
  cliente_id   bigint        ENCODE az64  DISTKEY,   -- JOIN com a maior dimensão
  loja_id      int           ENCODE az64,
  data_venda   date          ENCODE raw   SORTKEY,   -- quase todo filtro usa a data
  valor        decimal(12,2) ENCODE az64);

CREATE TABLE dim_cliente (
  cliente_id   bigint        ENCODE az64  DISTKEY,   -- mesma chave: JOIN sem viagem
  nome         varchar(120)  ENCODE zstd,
  uf           char(2)       ENCODE bytedict);

CREATE TABLE dim_loja (
  loja_id      int, cidade varchar(80)) DISTSTYLE ALL;   -- 300 linhas, cópia em cada nó
```
- **Uma tabela só tem uma DISTKEY.** A fato se alinha com **uma** dimensão. As outras, se pequenas, viram `ALL`.
- **A primeira coluna da sort key fica sem compressão** (`raw`), para o Redshift pular blocos com precisão.
- **Chave primária não é conferida.** Duplicata entra, e o otimizador acredita em você.
## JSON dentro do Redshift: o tipo SUPER {2.4.2 1.2.6}
```sql
CREATE TABLE eventos (id bigint, dados SUPER);
INSERT INTO eventos VALUES (1, JSON_PARSE(
  '{"tela":"pix", "itens":[{"sku":"A1","qtd":2}, {"sku":"B7","qtd":1}]}'));

SELECT e.dados.tela, i.sku, i.qtd
FROM eventos e, e.dados.itens i;
```
Um evento com dois itens vira duas linhas:
```desenho
grade(["tela", "sku", "qtd"], [["pix", "+A1", "+2"], ["pix", "+B7", "+1"]], "", True)
```
Use `SUPER` quando o JSON muda de formato com frequência. Se os campos são sempre os mesmos, transforme em colunas: ocupa menos e consulta mais rápido.
# Deixar rápido
## Ler o EXPLAIN: quantas linhas viajam {3.3.4 2.4.5}
O `JOIN` é entre 1 bilhão de pedidos e 10 milhões de clientes, em 4 nós. O rótulo no plano conta quanto dado passa pela rede:
```desenho
grade(["No plano", "O que viaja", "Linhas na rede"], [["`DS_DIST_NONE`", "nada, já estão juntas", "+0"], ["`DS_DIST_ALL_NONE`", "nada, há cópia em cada nó", "+0"], ["`DS_DIST_INNER`", "os clientes, uma vez", "!10 milhões"], ["`DS_BCAST_INNER`", "os clientes, para cada nó", "-40 milhões"], ["`DS_DIST_BOTH`", "as duas tabelas", "-1 bilhão"]], "Números aproximados, só para comparar.")
```
`DS_DIST_OUTER` é igual ao `INNER`, só que viaja a outra tabela. Os dois últimos da lista pedem a mesma coisa: rever a `DISTKEY`, para as duas tabelas ficarem alinhadas pela coluna do `JOIN`.
## A consulta está lenta: por onde começar {3.3.4 3.3.6}
| Pista | O que é | Conserto |
| `DS_BCAST_INNER` ou `DS_DIST_BOTH` no `EXPLAIN` | Linhas viajando | DISTKEY igual nas duas tabelas, ou `ALL` na menor |
| `Nested Loop` no plano | `JOIN` sem condição | Corrigir a consulta |
| Passo marcado como gravado em disco | Faltou memória | Menos colunas, mais memória na fila, estatística atualizada |
| Leu 2 bilhões de linhas para devolver 10 | Sort key não ajuda | Ordenar pela coluna do filtro, rodar `VACUUM` |
| Espera longa antes de começar | Fila cheia | No provisionado: concurrency scaling, prioridade, short query acceleration |
| Primeira execução lenta, as outras rápidas | Compilação da consulta | Normal. Não é problema de modelagem |
Onde olhar:
| Visão do sistema | Responde |
| `SYS_QUERY_HISTORY` | O que rodou, quanto esperou, quanto demorou |
| `SYS_QUERY_DETAIL` | Em qual passo o tempo foi gasto |
| `SYS_LOAD_ERROR_DETAIL` | Por que o `COPY` rejeitou a linha |
| `SVV_TABLE_INFO` | Skew, desordem, tamanho |
| `STL_ALERT_EVENT_LOG` | Alertas do otimizador, com sugestão. Só no provisionado |
As visões `SYS_` funcionam no provisionado e no Serverless. As `STL_` são do provisionado.
O **Redshift Advisor** olha o uso do cluster e sugere mudanças, em ordem de impacto. O **Query Editor v2** é o editor SQL no navegador, sem instalar nada.
## Manutenção: o que ele já faz sozinho {3.3.6 2.4.5}
- **`VACUUM`** reordena as linhas e recupera o espaço das apagadas. **`ANALYZE`** atualiza as estatísticas. Os dois rodam em segundo plano, quando há folga, mas vale executar depois de uma carga grande. `stats_off` alto pede `ANALYZE`.
- **Otimização automática de tabela:** com `DISTSTYLE AUTO` e `SORTKEY AUTO`, ele observa as consultas e muda as chaves.
- **Compressão:** `ENCODE AUTO` escolhe por coluna. O padrão é AZ64 para números e datas e LZO para texto. Zstandard comprime bem textos longos e variados.
- **Cache de resultado:** a mesma consulta, sem mudança nos dados, volta na hora e não usa o cluster.
Na prova, “menor esforço” costuma apontar para o automático. “A equipe conhece bem o padrão de JOIN” aponta para a chave manual.
# Capacidade
## Provisionado ou Serverless {3.2.5 2.1.1}
A equipe consulta 10 horas por dia. O cluster custa US$ 2 por hora, e o Serverless, US$ 3 por hora de uso:
```desenho
barras([("Cluster ligado 24 horas", 48, "US$ 48", "bad"), ("Serverless, 10 horas de uso", 30, "US$ 30", "store"), ("Cluster pausado à noite", 20, "US$ 20", "store")], "Computação por dia, com preços de exemplo. Some o armazenamento e o tempo de retomada.")
```
| | Provisionado | Serverless |
| Você escolhe | Tipo e número de nós | Capacidade base em RPUs (Redshift Processing Units) e um teto |
| Paga | Por hora de nó, usando ou não | Por segundo de uso, com mínimo de 60 segundos |
| Economiza com | Nós reservados de 1 ou 3 anos, e pausar | Ficar parado sem custo de computação |
| Combina com | Uso constante, dia inteiro | Uso irregular, testes, equipes novas |
| Controle | WLM com prioridade por fila, resize, versão | Limites de uso e regras de monitoramento, sem prioridade |
| Organização | Cluster | **Namespace** guarda os dados; **workgroup** é a computação |
Para não levar susto no Serverless, defina o **máximo de RPUs** e um limite de RPU-hora por dia, semana ou mês, com ação de avisar ou bloquear.
## Tipos de nó {2.1.1 2.1.2}
| Nó | Característica |
| **RG** | Geração atual, com processador Graviton. Consulta o data lake no próprio cluster |
| **RA3** | Armazenamento separado da computação. Usa o Spectrum para ler o S3 |
| DC2 | Geração antiga, com disco no nó. Só aparece em material velho |
Em RG e RA3, o dado quente fica no SSD do nó e o resto vai para o S3 sozinho. É o **Redshift Managed Storage** (RMS). “Os dados crescem, mas a computação sobra” é o sinal para eles: antes, aumentar o espaço obrigava a comprar processador.
## Mudar de tamanho {2.1.2 3.1.4}
| Recurso | Para | Como é |
| **Elastic resize** | Mudar o número de nós, o tipo ou os dois | Cerca de 10 minutos, em média. A preferida |
| **Classic resize** | Mudar o tipo quando o elastic não permite | Pode levar horas. Leitura e gravação continuam, mais lentas. Material antigo diz que ele fica só em leitura |
| **Concurrency scaling** | Pico de usuários ao mesmo tempo | Clusters extras entram e saem sozinhos. Acumula créditos gratuitos por dia de uso |
| **Pausar e retomar** | Cluster de desenvolvimento à noite | Só o armazenamento é cobrado |
O concurrency scaling também atende gravação, como `COPY`, `INSERT`, `UPDATE` e `DELETE`, em nós RG e RA3. Ele **não** atende tabela com sort key intercalada, tabela temporária nem gravação em tabela com `DISTSTYLE ALL`.
## Backup e desastre {2.3.6}
| Recurso | Detalhe |
| Snapshot automático | Retenção de 1 a 35 dias. Some com o cluster |
| Snapshot manual | Fica até você apagar |
| Cópia para outra região | Configurável, com chave KMS própria no destino |
| Multi-AZ | Duas zonas ativas ao mesmo tempo, em um só endereço |
| Ponto de recuperação no Serverless | A cada 30 minutos ou a cada 5 GB alterados por nó, o que vier primeiro. Guardado por 24 horas |
É possível restaurar **uma tabela só** a partir de um snapshot, sem mexer no resto.
# Na hora da prova
## Pegadinhas deste tema
```desenho
escolha([("Um nó em 100%, os outros parados", "Trocar a DISTKEY", "bad"), ("DS_BCAST_INNER no plano", "Alinhar a DISTKEY nas duas tabelas", "proc"), ("Dimensão pequena, em muitos JOINs", "DISTSTYLE ALL", "store"), ("Pico de usuários ao mesmo tempo", "Concurrency scaling", "move"), ("Separar custo de armazenamento e computação", "RG, RA3 ou Serverless", "store"), ("Uso irregular, sem administrar cluster", "Serverless", "proc")], ("A questão diz", "Pense em"))
```
- **“Adicionar nós”** raramente é a primeira resposta para uma consulta lenta. Antes vêm chave, ordem e estatística.
- **`DISTSTYLE ALL` em tabela fato** multiplica o espaço pelo número de nós. Alternativa errada clássica.
- **`DISTSTYLE ALL` na prática:** a AWS diz que o ganho em tabela pequena é modesto, porque redistribuí-la custa pouco, e o `AUTO` já começa com `ALL` nela. Na prova, continua sendo a resposta comum.
- **Sort key intercalada** parece elegante e quase nunca é a certa.
- **Redshift não é OLTP.** “Muitos `UPDATE` de uma linha por segundo” aponta para Aurora ou DynamoDB.
