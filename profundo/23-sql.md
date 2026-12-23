# Juntar
## JOIN: o que cada um devolve {3.2.3 3.1.7}
Clientes 1, 2 e 3. Pedidos dos clientes 2, 3, 3 e 9.
| Tipo | Linhas | Quem aparece |
| `INNER JOIN` | 3 | 2, 3, 3 |
| `LEFT JOIN` | 4 | 1 com nulo, 2, 3, 3 |
| `RIGHT JOIN` | 4 | 2, 3, 3 e o pedido do 9 sem cliente |
| `FULL JOIN` | 5 | Todos |
| `CROSS JOIN` | 12 | Todas as combinações |
| Anti-junção | 1 | Cliente 1, que nunca comprou |
```sql
-- Anti-junção: clientes sem pedido
SELECT c.* FROM clientes c
WHERE NOT EXISTS (SELECT 1 FROM pedidos p WHERE p.cliente_id = c.id);
```
Prefira `NOT EXISTS` a `NOT IN`: se houver **um nulo** na lista, `NOT IN` não devolve nada.
**Multiplicação de linhas** é o erro que mais engana: o cliente 3 tem dois pedidos, então somar o limite de crédito dele depois do `JOIN` conta em dobro. Agregue **antes** de juntar.
Para comparar duas listas inteiras, empilhe em vez de juntar:
| Operador | Devolve |
| `UNION ALL` | Tudo, com repetição. É o mais rápido |
| `UNION` | Tudo, sem repetição |
| `INTERSECT` | O que está nas duas |
| `EXCEPT` | O que está na primeira e falta na segunda. Bom para achar a linha que não chegou ao destino |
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
Uma passada pela tabela responde a quatro perguntas. O `100.0`, com ponto, evita **divisão inteira**: `1 / 3` dá `0` quando os dois lados são inteiros.
## ROLLUP, CUBE e GROUPING SETS {3.2.6}
| Cláusula | Para as colunas (uf, loja), gera |
| `GROUP BY ROLLUP (uf, loja)` | Loja, subtotal por UF, total geral |
| `GROUP BY CUBE (uf, loja)` | Tudo isso, e o subtotal por loja |
| `GROUP BY GROUPING SETS ((uf), (loja))` | Só os dois subtotais |
A linha de subtotal vem com nulo. `GROUPING(uf)` diz se o nulo é subtotal ou falta de dado.
## Pivot e o caminho de volta {3.2.6}
```sql
-- Despivotar: uma coluna por mês vira uma linha por mês
SELECT loja, mes, valor
FROM metas
CROSS JOIN UNNEST(ARRAY['jan', 'fev'], ARRAY[jan, fev]) AS t(mes, valor);   -- Athena

SELECT * FROM metas UNPIVOT (valor FOR mes IN (jan, fev));                  -- Redshift
```
# Janelas
## A moldura muda o resultado {3.2.6}
| Moldura | Calcula |
| `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` | Acumulado até aqui |
| `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` | Média móvel de 7 linhas |
| `ROWS BETWEEN 3 PRECEDING AND 3 FOLLOWING` | Média centrada |
| `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING` | Total do grupo, em toda linha |
`LAST_VALUE` engana: com a moldura padrão, ele devolve a **própria linha**. Use a última moldura da tabela, ou `FIRST_VALUE` com a ordem invertida.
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
Com `acumulada <= 0.8` você acha os produtos que, do maior para o menor, somam até 80% da receita.
`LAG` olha a linha **anterior** e `LEAD` olha a **seguinte**, dentro da mesma janela.
A **mediana** resiste a valores extremos, e a média não. No Redshift, `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY valor)`. No Athena, `approx_percentile(valor, 0.5)`, que é aproximado e barato. Troque por `0.95` para saber o tempo que atende 95% dos casos.
# Mudar dados
## MERGE: um comando para três casos {3.2.3 2.4.2}
| | Athena, em Iceberg | Redshift |
| `MERGE` | Sim, com várias cláusulas `WHEN` | Sim, com um `MATCHED` e um `NOT MATCHED` |
| Exigência | Uma linha de origem por linha de destino | Igual |
| Atalho | | `REMOVE DUPLICATES`, que também limpa repetidas |
| Alternativa antiga | Regravar a partição | Tabela temporária, `DELETE` e `INSERT` na mesma transação |
## Datas e fuso {3.4.3 3.2.3}
```sql
SELECT date_trunc('month', ts)                              AS mes,
       ts AT TIME ZONE 'America/Sao_Paulo'                  AS hora_local,     -- Athena
       CONVERT_TIMEZONE('UTC', 'America/Sao_Paulo', ts)     AS hora_local_rs   -- Redshift
FROM eventos;
```
Guarde em **UTC** e converta na hora de mostrar. Uma venda às 22h30 de 31 de janeiro em São Paulo já é fevereiro em UTC. Se o fechamento mensal não bate por pouco, desconfie disso primeiro.
## Nulo não é zero nem vazio {3.4.1 3.2.2}
| Expressão | Resultado |
| `NULL = NULL` | Nulo, não verdadeiro. Use `IS NULL` |
| `5 + NULL` | Nulo |
| `AVG` de 10, nulo e 20 | 15, porque o nulo fica fora da conta |
| `COALESCE(desconto, 0)` | Troca nulo por zero |
| `NULLIF(total, 0)` | Vira nulo se for zero. Evita divisão por zero |
| `''` | Texto vazio, diferente de nulo |
`CAST` para a consulta se um valor não converte. `TRY_CAST`, no Athena e no Redshift, devolve nulo e segue. Conte esses nulos: `doze` em uma coluna de valor é erro da origem.
# Na hora da prova
## Como ler uma questão com SQL
1. Veja o **destino**: qual é o grão da resposta? Uma linha por cliente ou por pedido?
2. Elimine a alternativa com **função de janela no `WHERE`** ou agregação fora do `HAVING`.
3. Procure a **palavra do motor**: `DISTKEY`, `SORTKEY` e `QUALIFY` são do Redshift. `LISTAGG` e `UNNEST` existem no Redshift e no Athena.
4. Se o assunto é custo no Athena, a resposta está na **partição e nas colunas**, não na forma da consulta.
5. “Duplicatas, ficando com a mais recente” é `ROW_NUMBER`, nunca `DISTINCT`.
