# Juntar
## JOIN: o que cada um devolve {3.2.3 3.1.7}
Clientes 1, 2 e 3. Pedidos dos clientes 2, 3, 3 e 9. Quais linhas saem de cada tipo?
```desenho
grade(["cliente", "pedido do", "INNER", "LEFT", "RIGHT", "FULL"], [["1", "~NULL", "~não", "+sim", "~não", "+sim"], ["2", "2", "+sim", "+sim", "+sim", "+sim"], ["3", "3", "+sim", "+sim", "+sim", "+sim"], ["3", "3", "+sim", "+sim", "+sim", "+sim"], ["~NULL", "9", "~não", "~não", "+sim", "+sim"], ["", "Linhas no total", "3", "4", "4", "5"]], "O CROSS JOIN ignora a chave e combina tudo: 3 × 4 = 12 linhas.")
```
O contrário também cai: quem **nunca** comprou, a anti-junção.
```sql
-- Anti-junção: clientes sem pedido
SELECT c.* FROM clientes c
WHERE NOT EXISTS (SELECT 1 FROM pedidos p WHERE p.cliente_id = c.id);
```
Prefira `NOT EXISTS` a `NOT IN`: se houver **um nulo** na lista, `NOT IN` não devolve nada.
## Quando o JOIN conta em dobro {3.2.3 3.4.3}
O cliente 3 tem limite de 500 e dois pedidos:
```desenho
lados(("Junta e soma", "bad", grade(["cliente", "limite", "pedido"], [["3", "!500", "p2"], ["3", "!500", "p3"], ["soma", "-1.000", ""]], mono=True, solto=True)), ("Agrega e depois junta", "store", grade(["cliente", "limite", "pedidos"], [["3", "+500", "2"], ["soma", "+500", ""]], mono=True, solto=True)))
```
A consulta não dá erro, e o número parece possível. Agregue **antes** de juntar.
## Empilhar e comparar listas {3.2.3 3.4.3}
A primeira lista tem 1, 2, 2, 3. A segunda tem 3, 4:
```desenho
fita([("UNION ALL", "+1 +2 +2 +3 !3 !4", "tudo; o mais rápido"), ("UNION", "+1 +2 +3 !4", "sem repetição"), ("INTERSECT", "+3", "nas duas"), ("EXCEPT", "+1 +2", "só na primeira")], "EXCEPT acha a linha que não chegou ao destino.")
```
## CTE, subconsulta e view {3.2.3}
| | Vive | Guarda dado? | Use para |
| CTE (`WITH`) | Uma consulta | Não | Dar nome a etapas |
| View | Até apagar | Não | Reaproveitar e esconder |
| Tabela temporária | A sessão (Redshift) | Sim | Resultado usado várias vezes |
| View materializada | Até apagar | Sim | Agregação repetida |
| CTAS | Até apagar | Sim | Converter e congelar |
```sql
-- CTE recursiva: todos abaixo de um gerente, com o nível
WITH RECURSIVE equipe (id, nome, nivel) AS (
  SELECT id, nome, 1 FROM pessoas WHERE id = 7
  UNION ALL
  SELECT p.id, p.nome, e.nivel + 1
  FROM pessoas p JOIN equipe e ON p.gerente_id = e.id
  WHERE e.nivel < 10)                         -- freio contra laço infinito
SELECT * FROM equipe;
```
```desenho
grade(["id", "nome", "nivel"], [["7", "Ana", "+1"], ["12", "Leo", "+2"], ["15", "Bia", "+2"], ["31", "Rui, da equipe do Leo", "+3"]], "Cada volta da CTE desce um nível, até não achar mais ninguém.", True)
```
## A ordem em que o banco executa {3.2.3}
Você escreve em uma ordem, e o banco roda em outra:
```desenho
fita([("Você escreve", "!SELECT ~FROM ~WHERE ~GROUP_BY ~HAVING ~ORDER_BY", ""), ("O banco roda", "~FROM ~WHERE ~GROUP_BY ~HAVING !SELECT ~ORDER_BY", "")])
```
Isso explica metade dos erros:
| Passo | Cláusula | Consequência |
| 1 | `FROM` e `JOIN` | Filtro no `ON` e no `WHERE` não são a mesma coisa em `LEFT JOIN` |
| 2 | `WHERE` | Não conhece apelidos nem agregações |
| 3 | `GROUP BY` | Depois daqui, só colunas do grupo e agregações |
| 4 | `HAVING` | Filtra grupos |
| 5 | Funções de janela | Por isso não cabem no `WHERE` |
| 6 | `QUALIFY` | Filtra janelas, onde existe |
| 7 | `DISTINCT`, `ORDER BY`, `LIMIT` | Aqui o apelido já vale |
# Agregar
## Agregação condicional {3.2.6 3.4.1}
```sql
SELECT loja_id,
       COUNT(*)                                             AS pedidos,
       SUM(CASE WHEN situacao = 'PAGO' THEN valor END)       AS pago,
       COUNT(CASE WHEN situacao = 'CANCELADO' THEN 1 END)    AS cancelados,
       100.0 * COUNT(CASE WHEN situacao = 'CANCELADO' THEN 1 END) / COUNT(*) AS pct
FROM pedidos
GROUP BY loja_id
HAVING COUNT(*) >= 30;                       -- só lojas com volume
```
```desenho
grade(["loja_id", "pedidos", "pago", "cancelados", "pct"], [["1", "40", "3.200", "4", "10,0"], ["2", "50", "4.750", "1", "2,0"], ["~3", "~12", "~900", "~3", "~25,0"]], "A loja 3 tem 25% de cancelados, mas só 12 pedidos. O HAVING a deixou de fora.", True)
```
Uma passada pela tabela responde a quatro perguntas. O `100.0`, com ponto, evita **divisão inteira**: `1 / 3` dá `0` quando os dois lados são inteiros.
## ROLLUP, CUBE e GROUPING SETS {3.2.6}
Todos agrupam por `(uf, canal)`. Muda quais subtotais vêm juntos:
```desenho
grade(["uf", "canal", "total", "ROLLUP", "CUBE", "GROUPING SETS"], [["SP", "site", "100", "+sim", "+sim", "~não"], ["SP", "loja", "80", "+sim", "+sim", "~não"], ["RJ", "site", "60", "+sim", "+sim", "~não"], ["SP", "~NULL", "180", "+sim", "+sim", "+sim"], ["RJ", "~NULL", "60", "+sim", "+sim", "+sim"], ["~NULL", "site", "160", "~não", "+sim", "+sim"], ["~NULL", "loja", "80", "~não", "+sim", "+sim"], ["~NULL", "~NULL", "240", "+sim", "+sim", "~não"]], "A última coluna é GROUPING SETS ((uf), (canal)): só os dois subtotais.")
```
A linha de subtotal vem com nulo. `GROUPING(uf)` diz se o nulo é subtotal ou falta de dado.
```sql
SELECT COALESCE(loja, 'TODAS') AS loja, COUNT(*) AS dias, SUM(valor) AS total
FROM vendas GROUP BY ROLLUP (loja) ORDER BY loja;
```
```text
loja    dias  total
TODAS      8    900
loja_a     4    560
loja_b     4    340
```
## Pivot e o caminho de volta {3.2.6}
Linhas viram colunas. Funciona em qualquer motor. O Redshift também tem `PIVOT`.
```sql
SELECT dia,
       SUM(CASE WHEN loja = 'loja_a' THEN valor END) AS loja_a,
       SUM(CASE WHEN loja = 'loja_b' THEN valor END) AS loja_b,
       SUM(valor) AS total
FROM vendas GROUP BY dia ORDER BY dia;
```
```text
dia         loja_a  loja_b  total
2027-01-01     100      80    180
2027-01-02     140      60    200
2027-01-03     120      90    210
2027-01-04     200     110    310
```
O caminho de volta tira o mês do nome da coluna e o põe em uma linha:
```desenho
lados(("metas", "n", grade(["loja", "jan", "fev"], [["a", "+100", "!120"], ["b", "+80", "!90"]], mono=True, solto=True)), ("Despivotada", "proc", grade(["loja", "mes", "valor"], [["a", "jan", "+100"], ["a", "fev", "!120"], ["b", "jan", "+80"], ["b", "fev", "!90"]], mono=True, solto=True)))
```
```sql
-- Despivotar: uma coluna por mês vira uma linha por mês
SELECT loja, mes, valor
FROM metas
CROSS JOIN UNNEST(ARRAY['jan', 'fev'], ARRAY[jan, fev]) AS t(mes, valor);   -- Athena

SELECT * FROM metas UNPIVOT (valor FOR mes IN (jan, fev));                  -- Redshift
```
# Janelas
## Função de janela {3.2.6}
`GROUP BY` junta linhas. `OVER` calcula olhando para um grupo de linhas, **sem juntar**. `PARTITION BY` define o grupo, `ORDER BY` a ordem, e `ROWS BETWEEN` quantas linhas entram.
Média móvel de 3 dias e total acumulado.
```sql
SELECT loja, dia, valor,
       AVG(valor) OVER (PARTITION BY loja ORDER BY dia
                        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS media_3d,
       SUM(valor) OVER (PARTITION BY loja ORDER BY dia
                        ROWS UNBOUNDED PRECEDING)                 AS acumulado
FROM vendas ORDER BY loja, dia;
```
```text
loja    dia         valor  media_3d  acumulado
loja_a  2027-01-01    100    100,00        100
loja_a  2027-01-02    140    120,00        240
loja_a  2027-01-03    120    120,00        360
loja_a  2027-01-04    200    153,33        560     (140 + 120 + 200) / 3
loja_b  2027-01-01     80     80,00         80     recomeça na outra loja
```
**No Redshift, escreva sempre a moldura.** Agregação com `ORDER BY` dentro do `OVER` dá erro sem o `ROWS`. O Athena aceita sem, mas usa outra regra quando há datas repetidas.
## A moldura muda o resultado {3.2.6}
Vendas de cinco dias. Quais entram na conta do quarto?
```desenho
fita([("Acumulado", "+100 +140 +120 !200 ~160", "560"), ("Média de 3", "~100 +140 +120 !200 ~160", "153,33"), ("Média centrada", "~100 ~140 +120 !200 +160", "160"), ("Total do grupo", "+100 +140 +120 !200 +160", "720")], "Em laranja, a linha atual. Em azul, as outras que a moldura alcança.")
```
| Para ter | Escreva `ROWS BETWEEN` |
| Acumulado | `UNBOUNDED PRECEDING AND CURRENT ROW` |
| Média móvel de 3 linhas | `2 PRECEDING AND CURRENT ROW` |
| Média centrada de 3 linhas | `1 PRECEDING AND 1 FOLLOWING` |
| Total do grupo em toda linha | `UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING` |
`LAST_VALUE` engana: com a moldura padrão, ele devolve a **própria linha**. Use a última moldura da tabela, ou `FIRST_VALUE` com a ordem invertida.
## Linhas não são dias {3.2.6 3.4.3}
A loja fechou no dia 3. A “média de 3 dias” do dia 5 pega três **linhas**:
```desenho
fita([("Calendário", "~01 +02 -fechada +04 !05", "quatro dias na conta")])
```
Se houver buracos, complete o calendário antes ou use `RANGE` com intervalo, onde houver suporte.
## Comparar com a linha anterior e classificar {3.2.6}
```sql
SELECT loja, dia, valor,
       valor - LAG(valor) OVER (PARTITION BY loja ORDER BY dia) AS variacao,
       RANK() OVER (PARTITION BY loja ORDER BY valor DESC)      AS posicao
FROM vendas ORDER BY loja, dia;
```
```text
loja    dia         valor  variacao  posicao
loja_a  2027-01-01    100      NULL        4
loja_a  2027-01-02    140        40        2
loja_a  2027-01-03    120       -20        3
loja_a  2027-01-04    200        80        1
```
| Função | Valores 90, 80, 80, 70 | Use para |
| `ROW_NUMBER()` | 1, 2, 3, 4 | Deduplicar, pegar um por grupo |
| `RANK()` | 1, 2, 2, 4 | Classificação com salto após empate |
| `DENSE_RANK()` | 1, 2, 2, 3 | “Os 3 maiores valores distintos” |
## Deduplicar {3.2.6 3.4.1}
Fica só o registro mais recente de cada cliente. Cinco linhas viraram três.
```sql
WITH ordenado AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY cliente_id
                               ORDER BY atualizado_em DESC) AS rn
  FROM clientes)
SELECT cliente_id, email, uf, atualizado_em FROM ordenado WHERE rn = 1;
```
```text
cliente_id  email       uf  atualizado_em
        10  ana@x.com   RJ  2027-01-05 09:30     a linha de SP, mais antiga, saiu
        11  leo@x.com   MG  2027-01-02 10:00
        12  bia@x.com   BA  2027-01-03 11:00     a cópia idêntica saiu
```
`SELECT DISTINCT` resolveria só a cliente 12. A cliente 10 tem duas linhas **diferentes**, e o `DISTINCT` manteria as duas.
## Percentual, faixas e diferença {3.2.6 3.4.3}
```sql
SELECT produto, valor,
       valor / SUM(valor) OVER ()                         AS fatia,
       SUM(valor) OVER (ORDER BY valor DESC
                        ROWS UNBOUNDED PRECEDING)
         / SUM(valor) OVER ()                             AS acumulada,   -- curva ABC
       NTILE(4) OVER (ORDER BY valor DESC)                AS quartil
FROM vendas_produto;
```
```desenho
grade(["produto", "valor", "fatia", "acumulada", "quartil"], [["+café", "+50", "+0,50", "+0,50", "1"], ["+pão", "+30", "+0,30", "+0,80", "2"], ["leite", "15", "0,15", "0,95", "3"], ["mel", "5", "0,05", "1,00", "4"]], "Dois dos quatro produtos somam 80% da receita.", True)
```
Com `acumulada <= 0.8` você acha os produtos que, do maior para o menor, somam até 80% da receita.
`LAG` olha a linha **anterior** e `LEAD` olha a **seguinte**, dentro da mesma janela.
## Média ou mediana {3.4.3 3.2.6}
Cinco respostas de uma API: 10, 12, 13, 14 e 201 ms. Quanto ela demora, em geral?
```desenho
conta([("A média", "(10 + 12 + 13 + 14 + 201) ÷ 5", "50 ms"), ("A mediana", "a do meio, em ordem", "13 ms")], "Nenhuma chamada demorou perto de 50 ms. Um valor extremo puxou a média.")
```
A **mediana** resiste a valores extremos, e a média não. No Redshift, `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY valor)`. No Athena, `approx_percentile(valor, 0.5)`, que é aproximado e barato. Troque por `0.95` para saber o tempo que atende 95% dos casos.
# Mudar dados
## MERGE: um comando para três casos {3.2.3 2.4.2}
```desenho
lados(("Destino", "n", grade(["id", "valor"], [["1", "90"], ["2", "40"], ["5", "30"]], mono=True, solto=True)), ("Chegou", "move", grade(["id", "valor", "op"], [["!2", "!55", "!mudou"], ["+3", "+70", "+novo"], ["-5", "-30", "-saiu"]], mono=True, solto=True)), ("Depois", "store", grade(["id", "valor"], [["1", "90"], ["!2", "!55"], ["+3", "+70"]], mono=True, solto=True)))
```
| | Athena, em Iceberg | Redshift |
| `MERGE` | Sim, com várias cláusulas `WHEN` | Sim, com um `MATCHED` e um `NOT MATCHED` |
| Exigência | Uma linha de origem por linha de destino | Igual |
| Atalho | | `REMOVE DUPLICATES`, que também limpa repetidas |
| Alternativa antiga | Regravar a partição | Tabela temporária, `DELETE` e `INSERT` na mesma transação |
## Datas e fuso {3.4.3 3.2.3}
A mesma venda, em dois meses diferentes:
```desenho
fita([("Em São Paulo", "+31/01_às_22:30", "janeiro"), ("Em UTC", "!01/02_às_01:30", "fevereiro")])
```
Guarde em **UTC** e converta na hora de mostrar. Se o fechamento mensal não bate por pouco, desconfie disso primeiro.
```sql
SELECT date_trunc('month', ts)                              AS mes,
       ts AT TIME ZONE 'America/Sao_Paulo'                  AS hora_local,     -- Athena
       CONVERT_TIMEZONE('UTC', 'America/Sao_Paulo', ts)     AS hora_local_rs   -- Redshift
FROM eventos;
```
## Nulo não é zero nem vazio {3.4.1 3.2.2}
| Expressão | Resultado |
| `NULL = NULL` | Nulo, não verdadeiro. Use `IS NULL` |
| `5 + NULL` | Nulo |
| `AVG` de 10, nulo e 20 | 15, porque o nulo fica fora da conta |
| `COALESCE(desconto, 0)` | Troca nulo por zero |
| `NULLIF(total, 0)` | Vira nulo se for zero. Evita divisão por zero |
| `''` | Texto vazio, diferente de nulo |
`CAST` para a consulta se um valor não converte. `TRY_CAST`, no Athena e no Redshift, devolve nulo e segue. Conte esses nulos: `doze` em uma coluna de valor é erro da origem.
# Conferir
## Checar qualidade com uma consulta {3.4.1 3.4.2}
`COUNT(coluna)` ignora nulos; `COUNT(*)` conta tudo. A diferença é a quantidade de nulos.
```sql
SELECT COUNT(*)                                          AS linhas,
       COUNT(*) - COUNT(cliente_id)                      AS sem_cliente,
       COUNT(*) - COUNT(DISTINCT pedido_id)              AS ids_repetidos,
       SUM(CASE WHEN valor < 0 THEN 1 ELSE 0 END)        AS valores_negativos,
       MAX(criado_em)                                    AS mais_recente
FROM prata.pedidos;
```
## Armadilhas {3.2.3}
- Filtro sobre função de janela não entra no `WHERE` da mesma consulta. Use uma CTE, ou `QUALIFY`, que existe no Redshift e não no motor padrão do Athena.
- `WHERE coluna <> 'X'` descarta também os nulos.
- `LEFT JOIN` com filtro da tabela da direita no `WHERE` vira `INNER JOIN`. Coloque o filtro no `ON`.
- `UNION` remove duplicatas e custa mais. Se não há repetição, use `UNION ALL`.
## Athena e Redshift não falam igual {3.2.3}
| Quero | Athena | Redshift |
| Somar dias | `date_add('day', 7, d)` | `dateadd(day, 7, d)` |
| Diferença | `date_diff('day', a, b)` | `datediff(day, a, b)` |
| Filtrar janela | Subconsulta | `QUALIFY` |
| Juntar textos do grupo | `listagg(x, ',') WITHIN GROUP (ORDER BY x)` ou `array_join(array_agg(x), ',')` | `LISTAGG(x, ',') WITHIN GROUP (ORDER BY x)` |
| Abrir uma lista | `CROSS JOIN UNNEST(itens) AS t(i)` | `FROM pedidos p, p.itens i`, ou `UNNEST(p.itens)` no `FROM` |
| Campo de JSON | `json_extract_scalar(j, '$.a')` | Coluna `SUPER`: `j.a` |
| Contagem aproximada | `approx_distinct(x)` | `APPROXIMATE COUNT(DISTINCT x)` |
Na prova, a sintaxe denuncia o serviço. `DISTKEY`, `SORTKEY` ou `QUALIFY` é Redshift; `WITH (format = 'PARQUET')` ou `approx_distinct` é Athena. `LISTAGG` e `UNNEST` existem nos dois e não decidem nada.
# Na hora da prova
## Como ler uma questão com SQL
1. Veja o **destino**: qual é o grão da resposta? Uma linha por cliente ou por pedido?
2. Elimine a alternativa com **função de janela no `WHERE`** ou agregação fora do `HAVING`.
3. Procure a **palavra do motor**: `DISTKEY`, `SORTKEY` e `QUALIFY` são do Redshift. `LISTAGG` e `UNNEST` existem no Redshift e no Athena.
4. Se o assunto é custo no Athena, a resposta está na **partição e nas colunas**, não na forma da consulta.
5. “Duplicatas, ficando com a mais recente” é `ROW_NUMBER`, nunca `DISTINCT`.
