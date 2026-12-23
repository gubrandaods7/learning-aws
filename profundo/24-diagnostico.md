# Qualidade
## Onde colocar cada checagem {3.4.1 3.4.2 2.4.2}
```desenho
fluxo({"e": (0, 0, "arq", "Chegada", "nome, tamanho, schema", "proc"), "b": (1, 0, "balde", "Bronze", "conta de linhas", "store"), "p": (2, 0, "eng", "Prata", "nulo, faixa, repetição", "proc"), "o": (3, 0, "balde", "Ouro", "soma bate com a origem?", "store"), "q": (1, 1, "nao", "Quarentena", "com o motivo", "bad")}, ["e>b", "b>p", "p>o", "e>q|reprova|r", "p>q|linha ruim|r"], "Barrar cedo é mais barato. Um arquivo vazio descoberto no painel já custou o pipeline inteiro.")
```
A **quarentena** útil guarda a linha original, a regra violada, o arquivo e a data. Sem o motivo, vira um depósito que ninguém abre.
## Investigar dois números que não batem {3.4.3 3.2.2}
1. **Mesma pergunta?** Data do pedido ou do pagamento? Com ou sem cancelado?
2. **Mesmo período e fuso?** Compare por dia. Se quase todos os dias diferem e o total do mês quase bate, é **fuso**: vendas perto da meia-noite caíram no dia vizinho. Se só o primeiro ou o último dia difere, confira os **limites do intervalo** no filtro.
3. **Mesma quantidade de linhas?** Conte dos dois lados, por dia.
4. **Mesmas chaves?** Liste o que existe de um lado só.
5. **Mesmos valores?** Compare a soma e, depois, linha a linha nas chaves comuns.
```sql
SELECT COALESCE(o.dia, d.dia) AS dia, o.n AS origem, d.n AS destino, o.total - d.total AS diferenca
FROM (SELECT dia, COUNT(*) n, SUM(valor) total FROM origem GROUP BY dia) o
FULL JOIN (SELECT dia, COUNT(*) n, SUM(valor) total FROM destino GROUP BY dia) d ON o.dia = d.dia
WHERE o.n IS DISTINCT FROM d.n OR o.total IS DISTINCT FROM d.total;
```
`IS DISTINCT FROM` compara tratando nulo como valor. Com `<>`, um dia que falta em um dos lados não apareceria.
## Skew: reconhecer e tratar em cada serviço {3.4.5 3.3.4}
| Serviço | Como aparece | Tratamento |
| Spark, no Glue e no EMR | Uma tarefa muito mais longa | AQE, broadcast, sal, separar a chave dominante |
| Redshift | `skew_rows` alto | Outra DISTKEY, ou `EVEN` |
| Kinesis | Shard quente | Chave com mais valores |
| DynamoDB | Partição quente | Sufixo, chave composta |
| Athena | Um arquivo enorme, bucket desigual | Dividir arquivos, outra coluna de bucket |
O caso mais comum é o **nulo**: todos os registros sem cliente vão para o mesmo lugar. Filtre antes de um `INNER JOIN` por igualdade se essas linhas puderem ser descartadas. Em um `LEFT JOIN`, removê-las do lado esquerdo pode alterar o resultado.
## Amostragem: qual e quando {3.4.4}
| Técnica | Como | Quando |
| Aleatória simples | Todos têm a mesma chance | Dado homogêneo |
| Estratificada | Sorteia dentro de cada grupo | Há grupo raro que precisa aparecer |
| Sistemática | Um a cada N | Linha de produção, log sem padrão periódico |
| Por conglomerado | Sorteia lojas e pega tudo delas | Caro visitar todo mundo |
| Reservatório | Mantém K itens de um fluxo sem fim | Streaming, tamanho desconhecido |
# Desempenho
## O método: medir, isolar, mudar uma coisa {3.3.4 1.2.7}
```desenho
fluxo({"a": (0, 0, "rel", "Quando começou?", "gráfico de duração", "proc"), "b": (1, 0, "git", "O que mudou?", "código, volume, versão", "gov"), "c": (2, 0, "lupa", "Qual etapa?", "a mais longa", "proc"), "d": (3, 0, "graf", "Qual recurso?", "CPU, memória, rede", "proc"), "e": (4, 0, "ok", "Uma mudança", "e medir de novo", "store")}, ["a>b", "b>c", "c>d", "d>e"], "Mudar três coisas de uma vez pode até resolver. Mas você não saberá qual foi, nem o que pode desfazer.")
```
| O gráfico mostra | Suspeite de |
| Duração cresce um pouco por dia | Volume cresceu, ou relê tudo: falta partição ou bookmark |
| Salto de um dia para o outro | Mudança de código, versão ou schema |
| Picos em horário fixo | Disputa com outro job |
| Lento só às vezes | Partida fria, Spot interrompido, fila compartilhada |
## Escolher o conserto pelo critério da questão {3.2.5 1.2.4 3.3.4}
A mesma falha tem respostas diferentes, conforme a última frase:
| Cenário: job do Glue lento | Resposta |
| “…com o **menor custo**” | Ler menos: partição, filtro, colunas |
| “…com o **menor esforço**” | Ligar Auto Scaling, atualizar a versão |
| “…no **menor tempo**” | Workers maiores ou em maior número |
| “…**sem alterar o código**” | Tipo de worker, parâmetros do job |
Leia primeiro a última frase. Depois, elimine as alternativas que resolvem o problema e ignoram o critério.
# Manter pipelines
## Reprocessar um período sem medo {1.1.11 1.3.2 3.3.6}
1. **Pare** a agenda, ou garanta que a execução normal não toque nas mesmas partições.
2. Confira se a origem ainda **tem** o dado: retenção do stream, bronze no S3.
3. Rode para **um dia** e compare com o resultado antigo.
4. Rode o resto em blocos, com limite de paralelismo.
5. Avise quem consome: os números vão mudar.
O que permite tudo isso é ter cada job recebendo a **data como parâmetro** e sobrescrevendo só a partição dela. Um job que usa “hoje” por dentro não se reprocessa.
## Roteiro de plantão {3.3.6 3.1.2 3.3.3}
| Minuto | Faça |
| 0 a 5 | Qual fluxo, qual etapa, qual mensagem? |
| 5 a 10 | Afeta quem? Avise já, mesmo sem a causa |
| 10 a 30 | Passageiro ou permanente? Se passageiro, retome. Se não, isole |
| Depois | Causa escrita, alarme que faltou, teste que teria pego |
# Juntar tudo
## Quatro arquiteturas que respondem a metade da prova {1.2.5 2.1.1 1.3.1}
| Necessidade | Caminho |
| Lote diário, barato, pouca gente | S3, Glue ou Athena CTAS, Parquet, Athena |
| BI pesado e constante | S3, `COPY`, Redshift, Amazon Quick |
| Evento em segundos | Kinesis, Lambda ou Flink, DynamoDB, e Firehose para o S3 |
| Banco da aplicação para análise | Zero-ETL, ou DMS com CDC, S3 em Iceberg, Athena |
## Serviços que se confundem {2.1.1 3.3.8 4.1.6}
| Par | Diferença em uma linha |
| Glue e EMR | Sem servidor e com catálogo, ou controle total do cluster |
| Athena e Redshift Spectrum | Sem cluster, ou junto das tabelas do Redshift |
| Data Streams e Firehose | Guarda e relê, ou entrega e esquece |
| SNS e SQS | Avisa todos, ou um processa |
| Step Functions e EventBridge | Controla a sequência, ou dispara |
| Macie e Lake Formation | Encontra, ou restringe |
| CloudTrail e CloudWatch | Quem fez, ou como está |
| AWS Config e Well-Architected Tool | O Config registra configurações de recursos. O Well-Architected Tool orienta a revisão de riscos da arquitetura e o plano de melhoria |
| DMS e DataSync | Banco, ou arquivos |
| Secrets Manager e Parameter Store | Gira senha, ou guarda configuração |
| DataBrew e Data Wrangler | Limpeza geral, ou preparo para modelo |
# Na hora da prova
## Como eliminar alternativas
- **Cria código** para o que um serviço já faz? Elimine, se a questão pede menor esforço.
- **Copia dados** sem necessidade? Elimine, se existe leitura direta.
- **Usa EC2** sem motivo? Quase sempre errada.
- **Resolve outra coisa?** Multi-AZ não acelera, criptografia não controla acesso, DLQ não evita falha.
- **Duas parecem certas?** A diferença está no critério, ou em uma palavra como “existente”, “sem alterar”, “quase”.
