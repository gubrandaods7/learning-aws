# Modelar
## Comece pelas perguntas {2.4.1 2.1.2}
No banco relacional, você modela os dados e depois pergunta. No DynamoDB é o contrário: liste as perguntas, e a chave sai delas.
| A aplicação precisa de | Chave de partição | Chave de ordenação | Operação |
| Pedidos de um cliente, do mais novo ao mais antigo | `CLI#9` | `PED#2027-01-17#103` | `Query`, ordem invertida |
| Pedidos de janeiro desse cliente | `CLI#9` | começa com `PED#2027-01` | `Query` com `begins_with` |
| Um pedido pelo número, sem saber o cliente | `PED#103` em um GSI | | `Query` no índice |
| Pedidos abertos, de qualquer cliente | `situacao` em um GSI | data | `Query` no índice |
Na tabela, o par **chave de partição + chave de ordenação** identifica cada item. O sufixo `#103` evita que dois pedidos do mesmo cliente no mesmo dia tenham a mesma chave. Um `PutItem` sem condição sobre uma chave já existente substitui o item.
Guardar tipos diferentes na mesma tabela, com prefixos como `CLI#` e `PED#`, chama-se **tabela única**. Ela permite buscar o cliente e os pedidos dele em uma só leitura.
Um **índice esparso** é um truque barato: só entra no GSI o item que tem o atributo da chave. Se você remover `aberto_em` quando o pedido fecha, o índice contém só os abertos.
## GSI e LSI: o que a questão explora {2.1.2 2.4.5}
| | GSI | LSI |
| Chave de partição | Qualquer atributo | A mesma da tabela |
| Criar depois | Sim | Não |
| Limite por tabela | 20, e dá para pedir mais | 5 |
| Leitura forte | Não | Sim |
| Capacidade | Própria | Usa a da tabela |
| Teto | Sem limite por chave | 10 GB por valor de chave, somando tabela e índices |
**Projeção** é o que o índice carrega junto: só as chaves, alguns atributos ou tudo. Projetar tudo evita voltar à tabela, mas cada gravação custa de novo no índice.
O efeito mais cobrado: se o GSI não tem capacidade para acompanhar, a **tabela** passa a recusar gravações. O erro aparece na tabela, e a causa está no índice.
Desde novembro de 2025, a chave de um GSI pode juntar até **quatro atributos** na partição e quatro na ordenação. Antes, era preciso gravar um campo colado, como `BR#SP#Santos`. Na ordenação, a consulta filtra da esquerda para a direita: país, depois estado, depois cidade.
# Capacidade
## Sob demanda ou provisionado {3.2.5 2.1.1}
| | Sob demanda | Provisionado |
| Paga por | Requisição | Capacidade reservada por hora |
| Combina com | Tráfego novo, irregular ou com picos | Tráfego estável e previsível |
| Reduz mais o custo | Limite máximo, para evitar susto | Auto scaling e capacidade reservada de 1 ano, ou de 3 anos em algumas regiões |
| Risco | Pico maior que o dobro do anterior, em menos de 30 minutos, pode ter throttling | O auto scaling leva minutos para reagir |
De provisionado para sob demanda, a troca é permitida **até 4 vezes em 24 horas**. No sentido contrário, a qualquer momento.
Para um lançamento com hora marcada, aumente antes o **warm throughput**, que prepara as partições da tabela para o volume esperado.
A classe **Standard-IA** da tabela reduz o custo do armazenamento e encarece a leitura e a gravação. Serve quando o espaço pesa mais do que o acesso, como histórico de pedidos.
## A conta completa, com índice {1.1.9 2.1.1}
Uma tabela recebe 200 gravações por segundo, itens de 2,5 KB, e tem um GSI que projeta tudo. A aplicação faz 600 leituras eventuais por segundo.
```desenho
conta([("Gravação na tabela", "2,5 KB → 3 blocos × 200", "600 WCU"), ("Gravação no GSI", "mesmo tamanho, capacidade própria", "600 WCU no índice"), ("Leitura eventual", "2,5 KB → 1 bloco de 4 KB × 600 × 0,5", "300 RCU"), ("E uma partição?", "o teto é 1.000 WCU por partição", "cabe, se a chave distribuir bem")], "Se metade das gravações fosse para uma única chave, ela usaria 300 WCU. Ainda cabe. Com tráfego quatro vezes maior, não caberia mais.")
```
## Achar a causa do throttling {1.1.9 3.3.4}
| O que você vê | Causa | Conserto |
| Throttling com a tabela folgada | Partição quente | Melhorar a chave, sufixo, cache |
| Throttling na gravação, e o GSI no limite | Índice sem capacidade | Aumentar o GSI ou trocar a chave dele |
| Só em picos de poucos minutos | Auto scaling atrasado | Sob demanda, ou mínimo mais alto |
| Um `Scan` noturno derruba a aplicação | Leitura competindo | Exportar para o S3 |
Se quem derruba a aplicação é um job do **Glue** que grava na mesma tabela, baixe a opção `dynamodb.throughput.write.percent`. O padrão é `0.5`, metade da capacidade de escrita. O job demora mais e deixa capacidade para a aplicação.
O **CloudWatch Contributor Insights** para DynamoDB mostra quais chaves recebem mais acesso. É a resposta para “descobrir qual chave está quente”.
# Operar
## Limites das operações {3.1.3 1.1.9}
| Operação | Limite | Se passar |
| `Query` e `Scan` | 1 MB por página, antes do filtro | Continue com `LastEvaluatedKey` |
| `BatchWriteItem` | 25 itens ou 16 MB | Reenvie o que vier em `UnprocessedItems` |
| `BatchGetItem` | 100 itens ou 16 MB | Reenvie `UnprocessedKeys` |
| `TransactWriteItems` | 100 itens ou 4 MB, tudo ou nada | Divida a transação |
Um lote **não** é transação: alguns itens podem entrar e outros não. Para varrer rápido uma tabela grande, o `Scan` aceita `Segment` e `TotalSegments` e roda em paralelo, gastando a capacidade mais depressa.
O DynamoDB não bloqueia linhas como um banco relacional. Para dois processos não sobrescreverem a mesma alteração, use **bloqueio otimista**: guarde um número de versão no item e grave com `ConditionExpression` exigindo a versão que você leu. Se outro processo gravou antes, a gravação falha com `ConditionalCheckFailedException`. Releia e tente de novo.
## TTL sem surpresa {2.3.4}
- O atributo precisa ser **número**, em segundos desde 1970. Texto ou milissegundos não funcionam, e nada avisa.
- A exclusão acontece em alguns dias após o vencimento. Enquanto isso, o item **continua aparecendo** nas consultas. Filtre pelo atributo. Uma sessão com prazo rígido precisa ser recusada pela aplicação assim que vencer, mesmo que o item ainda exista.
- A exclusão entra no Streams marcada como feita pelo serviço. Uma Lambda pode filtrar só esses eventos e **arquivar no S3** o que venceu.
```desenho
fluxo({"t": (0, 0, "chave", "Item vence", "TTL apaga", "store"), "s": (1, 0, "onda", "Streams", "OLD_IMAGE", "move"), "l": (2, 0, "raio", "Lambda", "só exclusões do TTL", "proc"), "f": (3, 0, "onda", "Firehose", "junta e converte", "move"), "b": (4, 0, "balde", "S3", "histórico barato", "store")}, ["t>s", "s>l", "l>f", "f>b"], "Tabela pequena e rápida, histórico completo no S3.")
```
## Streams ou Kinesis para DynamoDB {1.1.1 1.1.10 1.1.11}
| | DynamoDB Streams | Kinesis Data Streams |
| Guarda por | 24 horas | Até 365 dias |
| Ordem por item | Sim | Não garantida: confira o horário |
| Registro no fluxo | Uma entrada por mudança | Pode haver repetição |
| Consumidores por shard | Até 2 | Muitos, com enhanced fan-out |
| Leva ao Firehose | Só com Lambda no meio | Direto |
Nos dois casos, o consumidor Lambda pode receber um registro mais de uma vez. Use uma chave de evento para evitar repetir o efeito no destino.
## Levar para análise {2.1.4 2.1.5}
| Caminho | Atraso | Pesa na tabela? | Detalhe |
| Exportar para o S3 | Minutos a horas | Não | Exige PITR ligado. Completa ou só o que mudou. Desde outubro de 2026, aceita filtro |
| Zero-ETL para o Redshift | De 15 a 30 minutos | Não | Exige PITR ligado. Cópia mantida pelo serviço |
| Glue com o conector | Job agendado | Sim | Limite o consumo da capacidade, ou leia de uma exportação |
| Athena com consulta federada | Na hora | Sim | Para consulta pontual |
**Importar do S3** faz o inverso, em CSV, DynamoDB JSON ou Ion, e sempre para uma **tabela nova**. Para gravar em uma tabela que já existe, há a inclusão em massa (*bulk put items*), lançada em novembro de 2026.
## Proteger {2.3.6 4.2.5 4.3.2}
- **PITR:** volta a qualquer segundo dos últimos 35 dias, no máximo. Restaura em uma tabela nova.
- **Tabelas globais:** réplicas em várias regiões, e todas aceitam leitura e gravação. No modo padrão, a replicação é assíncrona, em geral em cerca de um segundo, e no conflito vale a gravação mais recente. O modo de consistência forte (MRSC) usa três regiões, dá leitura forte em qualquer uma e RPO zero, com gravação mais lenta. Tabela global é a resposta para “continuar se a região cair” e “baixa latência em outro continente”. Do ponto de vista da soberania, é dado saindo da região.
- **Backup sob demanda** e **AWS Backup:** guardam por anos e copiam para outra conta ou região.
- **Criptografia:** sempre ligada. Você escolhe a chave: da AWS, do KMS gerenciada pela AWS ou sua.
- **Rede:** endpoint de VPC do tipo **gateway**, sem custo, como o do S3.
- **Acesso por item:** a condição `dynamodb:LeadingKeys` deixa cada usuário ler só os itens cuja chave é o próprio ID. É a resposta para “cada cliente vê só os seus dados”.
# Na hora da prova
## Pegadinhas deste tema
- **`FilterExpression` não economiza.** O filtro atua depois da leitura, e a cobrança é pelo que foi lido.
- **DAX não conserta gravação.** Só acelera leitura repetida, e leitura forte passa direto por ele.
- **“Consulta com agregação e vários filtros”** não é DynamoDB. Leve para Athena ou Redshift.
- **Leitura forte não existe em GSI.** Se a questão exige, a resposta é a tabela ou um LSI.
- **Item acima de 400 KB:** o conteúdo vai para o S3, e o item guarda o endereço.
