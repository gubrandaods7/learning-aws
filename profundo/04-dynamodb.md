# Modelar
## Comece pelas perguntas {2.4.1 2.1.2}
No banco relacional, você modela os dados e depois pergunta. No DynamoDB é o contrário: liste as perguntas, e a chave sai delas. A mais comum aqui é “os pedidos de janeiro do cliente 9”.
```desenho
grade(["partição", "ordenação", "o que é", "valor"], [["CLI#7", "PED#2027-01-08#102", "pedido", "80"], ["CLI#9", "PERFIL", "cadastro da Ana", ""], ["~CLI#9", "~PED#2026-12-30#099", "~pedido", "~60"], ["+CLI#9", "+PED#2027-01-05#101", "+pedido", "+120"], ["+CLI#9", "+PED#2027-01-17#103", "+pedido", "+35"], ["CLI#12", "PERFIL", "cadastro do Leo", ""]], "Uma Query com partição CLI#9 e ordenação que começa com PED#2027-01 lê só as linhas em azul.", True)
```
Guardar cliente e pedido juntos, com prefixos, chama-se **tabela única**: uma leitura traz a Ana e todos os pedidos dela.
O par de chaves identifica o item. Sem o `#103` no fim, dois pedidos no mesmo dia teriam a mesma chave, e o segundo **substituiria** o primeiro.
```python
import boto3
from boto3.dynamodb.conditions import Key
t = boto3.resource("dynamodb").Table("loja")

r = t.query(KeyConditionExpression=Key("pk").eq("CLI#9")
            & Key("sk").begins_with("PED#2027-01"),
            ScanIndexForward=False)                  # do mais novo ao mais antigo
```
## Chaves e índices: GSI ou LSI {2.1.2 2.4.5}
E se a pergunta for “cadê o pedido 103?”, sem saber o cliente? A chave não ajuda, e a saída seria varrer tudo. Um **índice** guarda os mesmos itens com outra chave.
| | GSI | LSI |
| Chave de partição | Qualquer atributo | A mesma da tabela |
| Criar depois | Sim | Não |
| Leitura forte | Não | Sim |
| Capacidade | Própria | Usa a da tabela |
| Limite por tabela | 20, e dá para pedir mais | 5 |
| Teto por chave | Nenhum | 10 GB, somando tabela e índices |
**O efeito mais cobrado:** se o GSI não tem capacidade para acompanhar, a **tabela** passa a recusar gravações. O erro aparece na tabela, e a causa está no índice.
A **projeção** é o que o índice carrega junto: só as chaves, alguns atributos ou tudo. Levar tudo evita voltar à tabela, mas cada gravação custa de novo no índice.
Desde novembro de 2025, a chave de um GSI pode juntar até **quatro atributos** na partição e quatro na ordenação. Antes, era preciso gravar um campo colado, como `BR#SP#Santos`.
## Índice esparso: só os pedidos abertos {2.1.2 2.4.5}
Só entra no GSI o item que **tem** o atributo da chave. Apague `aberto_em` quando o pedido fecha, e o índice fica só com os abertos:
```desenho
grade(["pedido", "situação", "aberto_em", "Está no índice?"], [["101", "entregue", "~sem o atributo", "~não"], ["102", "aberto", "2027-01-08", "+sim"], ["103", "entregue", "~sem o atributo", "~não"], ["104", "aberto", "2027-01-17", "+sim"]], "Milhões de pedidos na tabela, poucos no índice. A consulta fica barata.")
```
# Capacidade
## Calcular capacidade {1.1.9 2.1.1}
O DynamoDB cobra por **bloco**, e bloco pela metade conta inteiro. Um item de 6 KB:
```desenho
fita([("Ler", "+4_KB +2_KB,_o_resto_vazio", "2 blocos de 4 KB"), ("Gravar", "+1_KB +1_KB +1_KB +1_KB +1_KB +1_KB", "6 blocos de 1 KB")], "Por isso gravar costuma sair bem mais caro do que ler.")
```
| Operação | Custa por bloco |
| Leitura eventual, a padrão | 0,5 unidade |
| Leitura forte | 1 unidade |
| Leitura transacional | 2 unidades |
| Gravação | 1 unidade |
| Gravação transacional | 2 unidades |
## A conta completa, com índice {1.1.9 2.1.1}
Uma tabela recebe 200 gravações por segundo, itens de 2,5 KB, e tem um GSI que projeta tudo. A aplicação faz 600 leituras eventuais por segundo.
```desenho
conta([("Gravação na tabela", "2,5 KB → 3 blocos × 200", "600 WCU"), ("Gravação no GSI", "mesmo tamanho, capacidade própria", "600 WCU no índice"), ("Leitura eventual", "2,5 KB → 1 bloco de 4 KB × 600 × 0,5", "300 RCU")])
```
E cabe em uma partição? O teto é de 1.000 WCU. Se metade das gravações fosse para uma chave só, ela usaria 300. Cabe, mas com tráfego quatro vezes maior não caberia.
## Sob demanda ou provisionado {3.2.5 2.1.1}
| | Sob demanda | Provisionado |
| Paga por | Requisição | Capacidade reservada por hora |
| Combina com | Tráfego novo, irregular ou com picos | Tráfego estável e previsível |
| Para gastar menos | Defina um limite máximo | Auto scaling, e capacidade reservada de 1 ano, ou de 3 anos em algumas regiões |
| Risco | Pico maior que o dobro do anterior, em menos de 30 minutos, pode ter throttling | O auto scaling leva minutos para reagir |
De provisionado para sob demanda, a troca é permitida **até 4 vezes em 24 horas**. No sentido contrário, a qualquer momento.
Lançamento com hora marcada? Aumente antes o **warm throughput**, que prepara as partições para o volume esperado.
A classe **Standard-IA** da tabela barateia o armazenamento e encarece o acesso. Serve para histórico que ocupa muito e é pouco lido.
## Resolver throttling {1.1.9 3.3.4}
Quase tudo cai na chave `PAGO`, e uma partição aceita no máximo **1.000 gravações e 3.000 leituras por segundo**. A saída é espalhar com um sufixo:
```desenho
fita([("PAGO", "-2.900", "1 partição, recusa"), ("PAGO#1 a #10", "=290 =290 =290 =290 =290 =290 =290 =290 =290 =290", "10 chaves, passa")], "Gravações por segundo. O preço é ter de consultar as dez chaves e juntar na leitura.")
```
A causa nem sempre é a chave. O sintoma diz qual é:
| O que você vê | Causa | Conserto |
| Throttling com a tabela folgada | Partição quente | Melhorar a chave, ou usar sufixo |
| Só na gravação, e o GSI no limite | Índice sem capacidade | Aumentar o GSI ou trocar a chave dele |
| Só em picos de poucos minutos | Auto scaling atrasado | Sob demanda, ou mínimo mais alto |
| Muita leitura repetida do mesmo item | Item popular | **DAX**, um cache em microssegundos |
| Um `Scan` noturno derruba a aplicação | Leitura competindo | Exportar para o S3 |
| Um job do Glue grava na mesma tabela | Gravação competindo | Baixar `dynamodb.throughput.write.percent`, que é `0.5` por padrão |
Para descobrir **qual** chave está quente, use o **CloudWatch Contributor Insights**.
O DynamoDB também ajuda sozinho. A **capacidade adaptativa** dá mais vazão à partição que precisa, sem passar do teto dela, e a sobra de capacidade fica guardada por até 5 minutos. Os SDKs já tentam de novo com espera crescente.
# Operar
## Limites das operações {3.1.3 1.1.9}
| Operação | Limite | Se passar |
| Um item | 400 KB | Conteúdo no S3, endereço no item |
| `Query` e `Scan` | 1 MB por página, antes do filtro | Continue com `LastEvaluatedKey` |
| `BatchWriteItem` | 25 itens ou 16 MB | Reenvie o que vier em `UnprocessedItems` |
| `BatchGetItem` | 100 itens ou 16 MB | Reenvie `UnprocessedKeys` |
| `TransactWriteItems` | 100 itens ou 4 MB, tudo ou nada | Divida a transação |
Um lote **não** é transação: alguns itens podem entrar e outros não. Para varrer rápido uma tabela grande, o `Scan` aceita `Segment` e `TotalSegments` e roda em paralelo, gastando a capacidade mais depressa.
## Duas vendas do último item {3.1.3 2.1.6}
O DynamoDB não trava linhas. Para dois processos não passarem um por cima do outro, guarde um **número de versão** no item:
```desenho
linha([("Leitura", "A e B leem", "estoque 1, versão 5", "n"), ("A grava", "Aceito", "estoque 0, versão 6", "store"), ("B grava", "Recusado", "exigia a versão 5, mas já é a 6", "bad"), ("B relê", "Estoque 0", "avisa que acabou", "store")])
```
É o **bloqueio otimista**. A exigência vai em `ConditionExpression`, e a recusa chega como `ConditionalCheckFailedException`.
## TTL sem surpresa {2.3.4}
O TTL apaga itens vencidos sem gastar capacidade de gravação. Três cuidados:
- O atributo precisa ser **número**, em segundos desde 1970. Texto ou milissegundos não funcionam, e nada avisa.
- A exclusão pode demorar alguns dias. Até lá, o item **continua aparecendo**. Uma sessão vencida precisa ser recusada pela aplicação.
- A exclusão entra no Streams. Dá para **arquivar no S3** o que venceu:
```desenho
fluxo({"t": (0, 0, "chave", "Item vence", "TTL apaga", "store"), "s": (1, 0, "onda", "Streams", "OLD_IMAGE", "move"), "l": (2, 0, "raio", "Lambda", "só exclusões do TTL", "proc"), "f": (3, 0, "onda", "Firehose", "junta e converte", "move"), "b": (4, 0, "balde", "S3", "histórico barato", "store")}, ["t>s", "s>l", "l>f", "f>b"], "Tabela pequena e rápida, histórico completo no S3.")
```
## O que o Streams entrega {1.1.1 1.1.10 1.1.11}
O preço do item 7 mudou de 80 para 95. O que chega ao consumidor depende da visão que você escolheu:
```desenho
grade(["Visão", "O que chega", "Use para"], [["`KEYS_ONLY`", "id 7", "Só avisar que mudou"], ["`NEW_IMAGE`", "id 7, preço 95", "Manter uma cópia ou um índice de busca"], ["`OLD_IMAGE`", "id 7, preço 80", "Guardar o que foi apagado"], ["`NEW_AND_OLD_IMAGES`", "id 7, de 80 para 95", "Auditoria e comparação"]])
```
As mudanças de um mesmo item chegam em ordem e ficam guardadas por **24 horas**. Se isso é pouco, use o Kinesis:
| | DynamoDB Streams | Kinesis Data Streams |
| Guarda por | 24 horas | Até 365 dias |
| Ordem por item | Sim | Não garantida: confira o horário |
| Registro no fluxo | Uma entrada por mudança | Pode haver repetição |
| Consumidores por shard | Até 2 | Muitos, com enhanced fan-out |
| Leva ao Firehose | Só com Lambda no meio | Direto |
Nos dois casos, a Lambda pode receber um registro mais de uma vez. Use uma chave de evento para não repetir o efeito.
# Integrar e proteger
## Levar para análise {2.1.4 2.1.5}
Somar todos os pedidos dentro do DynamoDB exige um `Scan` caro. Leve o dado para fora:
| Caminho | Atraso | Pesa na tabela? | Detalhe |
| Exportar para o S3 | Minutos a horas | Não | Exige PITR ligado. Completa ou só o que mudou. Desde outubro de 2026, aceita filtro |
| Zero-ETL para o Redshift | De 15 a 30 minutos | Não | Exige PITR ligado. Cópia mantida pelo serviço |
| Glue com o conector | Job agendado | Sim | Limite o consumo, ou leia de uma exportação |
| Athena com consulta federada | Na hora | Sim | Para consulta pontual |
**Importar do S3** faz o inverso, em CSV, DynamoDB JSON ou Ion, e sempre para uma **tabela nova**. Para gravar em uma tabela que já existe, há a inclusão em massa (bulk put items), lançada em novembro de 2026.
## Mais de uma região {2.3.6}
Uma **tabela global** tem réplicas em várias regiões, e todas aceitam leitura e gravação. É a resposta para “continuar se a região cair” e “baixa latência em outro continente”.
| | Modo padrão | Consistência forte (MRSC) |
| A mudança chega às outras | Em geral em cerca de 1 segundo | Antes de a gravação ser confirmada |
| Dois mudam o mesmo item | Vale a gravação mais recente | Uma das duas é recusada |
| RPO | Segundos | Zero |
| Custo | Gravação rápida | Gravação mais lenta, em três regiões |
Se há regra de soberania, lembre que a réplica é dado saindo da região.
## Proteger {2.3.6 4.2.5 4.3.2}
- **PITR:** volta a qualquer segundo dos últimos 35 dias, no máximo. Restaura em uma tabela nova.
- **Backup sob demanda** e **AWS Backup:** guardam por anos e copiam para outra conta ou região.
- **Criptografia:** sempre ligada. Você escolhe a chave: da AWS, do KMS gerenciada pela AWS ou sua.
- **Rede:** endpoint de VPC do tipo **gateway**, sem custo, como o do S3.
- **“Cada cliente vê só os seus dados”:** a condição `dynamodb:LeadingKeys` libera só os itens cuja chave é o ID de quem pede.
# Na hora da prova
## Pegadinhas deste tema
```desenho
escolha([("Reagir a alterações na tabela", "Streams com Lambda", "move"), ("Apagar sozinho o que venceu", "TTL", "store"), ("Leitura em microssegundos", "DAX", "proc"), ("Descobrir a chave quente", "Contributor Insights", "gov"), ("Analisar sem pesar na tabela", "Exportar para o S3 ou zero-ETL", "store"), ("Outra ordenação, com leitura forte", "LSI", "store"), ("Tráfego imprevisível", "Sob demanda", "proc")], ("A questão diz", "Pense em"))
```
- **`FilterExpression` não economiza.** Se a leitura passou por 1.000 itens e o filtro devolveu 10, você paga pelos 1.000.
- **DAX não conserta gravação.** Só acelera leitura repetida, e leitura forte passa direto por ele.
- **“Consulta com agregação e vários filtros”** não é DynamoDB. Leve para Athena ou Redshift.
- **Leitura forte não existe em GSI.** Use a tabela ou um LSI.
