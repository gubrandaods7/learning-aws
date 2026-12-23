# Escolher a capacidade
## Provisionado ou Serverless {3.2.5 2.1.1}
| | Provisionado | Serverless |
| Você escolhe | Tipo e número de nós | Capacidade base em RPUs (Redshift Processing Units) e um teto |
| Paga | Por hora de nó, usando ou não | Por segundo de uso, com mínimo de 60 segundos |
| Economiza com | Nós reservados de 1 ou 3 anos, e pausar o cluster | Ficar parado sem custo de computação |
| Combina com | Uso constante, dia inteiro | Uso irregular, testes, equipes novas |
| Controle | WLM com prioridade por fila, resize, versão | Limites de uso e filas com regras de monitoramento, sem prioridade |
| Organização | Cluster | **Namespace** guarda os dados; **workgroup** é a computação |
Compare as horas **ligadas** com as horas **de uso**. A US$ 2/h, um cluster sempre ligado custa US$ 48/dia de computação. A US$ 3/h, 10 horas de uso serverless custam US$ 30. Se o cluster puder ser pausado nas outras 14 horas, cai para US$ 20. São preços de exemplo. Considere também armazenamento, cobrança mínima e tempo de retomada.
Para não levar susto no Serverless, defina o **máximo de RPUs** e um limite de RPU-hora por dia, semana ou mês, com ação de avisar ou bloquear.
## Tipos de nó {2.1.1 2.1.2}
| Nó | Característica |
| **RG** | Geração atual, com processador Graviton. Consulta o data lake no próprio cluster |
| **RA3** | Armazenamento separado da computação. Usa o Spectrum para ler o S3 |
| DC2 | Geração antiga, com disco no nó. Só aparece em material velho |
Em RG e RA3, o dado quente fica no SSD do nó e o resto vai para o S3 sozinho. “Os dados crescem, mas a computação sobra” é o sinal para eles: antes, aumentar o espaço obrigava a comprar processador.
## Mudar de tamanho {2.1.2 3.1.4}
| Recurso | Para | Como é |
| **Elastic resize** | Mudar o número de nós, o tipo ou os dois | Cerca de 10 minutos, em média. A preferida |
| **Classic resize** | Mudar o tipo quando o elastic não permite | Reinicia o cluster e move os dados em segundo plano, o que pode levar horas. Leitura e gravação continuam, mais lentas. Material antigo diz que ele fica só em leitura |
| **Concurrency scaling** | Pico de usuários ao mesmo tempo | Clusters extras entram e saem sozinhos. Acumula créditos gratuitos por dia de uso |
| **Pausar e retomar** | Cluster de desenvolvimento à noite | Só o armazenamento é cobrado |
O concurrency scaling também atende gravação, como `COPY`, `INSERT`, `UPDATE` e `DELETE`, em nós RG e RA3. Ele **não** atende tabela com sort key intercalada, tabela temporária nem gravação em tabela com `DISTSTYLE ALL`.
# Desenhar tabelas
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
## A DISTKEY é boa? Três testes {2.4.1 3.4.5}
1. **Muitos valores distintos?** `uf` tem 27. Em um cluster de 64 slices, sobrariam slices vazios.
2. **Distribuição parecida?** Se 40% das vendas têm `cliente_id` nulo, um slice guarda 40% da tabela.
3. **É a coluna do maior `JOIN`?** Se não for, as linhas vão viajar do mesmo jeito.
```sql
SELECT "table", diststyle, skew_rows, unsorted, stats_off, tbl_rows
FROM svv_table_info ORDER BY size DESC;
```
`skew_rows` é a razão entre o slice mais cheio e o mais vazio. Perto de 1 é ótimo. Acima de 4, reveja a chave. `stats_off` alto pede `ANALYZE`.
Data na DISTKEY é um erro comum: todas as vendas de hoje caem em um slice, e a consulta de hoje usa um só.
## JSON dentro do Redshift: o tipo SUPER {2.4.2 1.2.6}
```sql
CREATE TABLE eventos (id bigint, dados SUPER);
INSERT INTO eventos VALUES (1, JSON_PARSE('{"tela":"pix","itens":[{"sku":"A1","qtd":2}]}'));

SELECT e.dados.tela, i.sku, i.qtd
FROM eventos e, e.dados.itens i;         -- uma linha por item da lista
```
Use `SUPER` quando o JSON muda de formato com frequência. Se os campos são sempre os mesmos, transforme em colunas: ocupa menos e consulta mais rápido.
# Diagnosticar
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
- **“Adicionar nós”** raramente é a primeira resposta para uma consulta lenta. Antes vêm chave, ordem e estatística.
- **`DISTSTYLE ALL` em tabela fato** multiplica o espaço pelo número de nós. Alternativa errada clássica.
- **`DISTSTYLE ALL` em dimensão pequena** é a resposta comum da prova, se a tabela muda pouco. Na prática, a AWS diz que o ganho em tabela pequena é modesto, porque redistribuí-la custa pouco, e o `AUTO` já começa com `ALL` nela.
- **Sort key intercalada** parece elegante e quase nunca é a certa.
- **Redshift não é OLTP.** “Muitos `UPDATE` de uma linha por segundo” aponta para Aurora ou DynamoDB.
- **“Separar custo de armazenamento e computação”** é RG, RA3 ou Serverless.
