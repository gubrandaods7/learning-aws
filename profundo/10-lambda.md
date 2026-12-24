# A função
## Limites que decidem questões {1.4.2 1.2.1}
| Item | Valor atual | Se não couber |
| Tempo máximo | **30 minutos** (desde 19/nov/2026). Antes eram 15 | Glue, Batch, ECS ou EMR |
| Memória | 128 MB a 10.240 MB. Mais memória dá mais CPU | Container ou Glue |
| Disco `/tmp` | 512 MB a 10.240 MB | Montar EFS |
| Resposta síncrona | 6 MB | Gravar no S3 e devolver o endereço |
| Pacote zip | 250 MB descompactado, com layers | Imagem de container de até 10 GB |
| Concorrência padrão | 1.000 por região, ajustável | Pedir aumento |
**Atenção ao limite de tempo.** A mudança de 15 para 30 minutos é recente, e questões antigas ou simulados ainda usam 15. Se a tarefa da questão leva 20 minutos, veja se a intenção é testar o limite antigo: as outras alternativas costumam indicar.
## Uma função completa {1.4.1 1.1.4 1.4.4}
Busca a taxa Selic em uma API e grava no S3. É o esqueleto do Lab 3.
```python
import json, os, urllib.request, boto3
from datetime import date
s3 = boto3.client("s3")                       # fora do handler: reaproveita entre chamadas

def handler(event, context):
    url = ("https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados/"
           "ultimos/10?formato=json")
    with urllib.request.urlopen(url, timeout=20) as r:
        dados = json.loads(r.read())
    if not dados:
        raise ValueError("serie vazia")       # o erro aciona nova tentativa e DLQ
    chave = f"bronze/selic/data={date.today():%Y-%m-%d}/selic.json"   # idempotente
    s3.put_object(Bucket=os.environ["BUCKET"], Key=chave,
                  Body="\n".join(json.dumps(d) for d in dados))
    return {"linhas": len(dados), "chave": chave}
```
Repare em três escolhas: o cliente do S3 fica fora do handler, a resposta vazia vira erro, e o nome do arquivo depende só do dia. Rodar duas vezes no mesmo dia grava o mesmo objeto.
## Partida fria {1.4.2}
```desenho
fita([("1ª chamada", "!baixa_o_código !inicia_o_runtime !abre_conexões +handler", "ambiente novo"), ("2ª chamada", "+handler", "ambiente reaproveitado")], "Em laranja, o que só acontece quando não há ambiente livre. Vai de milissegundos a alguns segundos.")
```
- Abra conexões e clientes **fora do handler**, para reaproveitar.
- Mais memória traz mais CPU e encurta a partida.
- **SnapStart** retoma de uma foto já iniciada, em Java, Python e .NET.
- **Concorrência provisionada** mantém ambientes prontos, e você paga por eles.
# Concorrência e desempenho
## Quantas cópias vão rodar {1.4.2 1.1.9}
Concorrência é quantas execuções acontecem **ao mesmo tempo**. A conta é simples: chamadas por segundo × duração.
```desenho
conta([("Chegam", "400 eventos por segundo", "400/s"), ("Cada um leva", "1,5 segundo", "× 1,5"), ("Concorrência necessária", "400 × 1,5", "600"), ("Limite padrão da conta", "1.000 na região", "cabe, e sobram 400")], "Se outra função da mesma conta usar 500, uma das duas sofrerá throttling. Reserve concorrência para a mais importante.")
```
Duas formas de baixar o número: processar em **lote** (10 eventos por chamada derrubam as chamadas para 40 por segundo) ou deixar a função mais **rápida**.
Uma função escala, no máximo, **1.000 execuções novas a cada 10 segundos**. Para um pico instantâneo maior, deixe concorrência provisionada pronta.
## Reservada ou provisionada {1.4.2}
|  | Reservada | Provisionada |
| O que faz | Separa uma fatia do limite da conta, que também vira o teto | Deixa ambientes prontos antes do pedido |
| Resolve | Uma função que consome o limite das outras, ou um banco que não aguenta | Partida fria |
| Custa a mais? | Não | Sim |
## Memória, CPU e custo {1.4.1 1.4.2 1.2.4}
A CPU cresce junto com a memória: com **1.769 MB**, a função tem o equivalente a 1 vCPU. Por isso, dar mais memória pode sair **mais barato**.
```desenho
barras([("512 MB, em 12 s", 6.0, "6,0 GB-s", "move"), ("1.024 MB, em 5,5 s", 5.5, "5,5 GB-s", "move"), ("1.769 MB, em 3 s", 5.2, "5,2 GB-s", "store"), ("3.008 MB, em 2,8 s", 8.2, "8,2 GB-s", "bad")], "Você paga memória × tempo. Aqui, 1.769 MB é a opção mais rápida entre as baratas. Os números são um exemplo.")
```
A ferramenta **Lambda Power Tuning** mede isso para a sua função. Se o código passa o tempo **esperando** uma API, mais memória não ajuda.
A arquitetura **arm64** (Graviton) custa menos por tempo e costuma bastar trocar a opção, se as bibliotecas tiverem versão para ARM.
## Filtrar antes de pagar {1.1.7 1.2.4 3.1.9}
Só interessam pedidos pagos acima de 1.000. Sem filtro, a função acorda para os cinco e descarta quatro:
```desenho
fita([("Eventos", "~ABERTO,_50 ~PAGO,_200 +PAGO,_1.500 ~CANCELADO,_90 ~ABERTO,_3.000", "uma chamada, não cinco")])
```
```json
{"Filters": [{"Pattern": "{\"data\": {\"situacao\": [\"PAGO\"], \"valor\": [{\"numeric\": [\">\", 1000]}]}}"}]}
```
O **filtro de evento** vale para SQS, Kinesis, DynamoDB Streams e MSK. É a resposta para “a função é chamada milhões de vezes e descarta 95% dos eventos”.
# Falhas
## Para onde vai o erro {1.1.7 1.3.2 1.3.4}
| Tipo de gatilho | Quem tenta de novo | Destino da falha |
| Síncrono (API Gateway, SDK) | Quem chamou | Quem chamou trata |
| Assíncrono (S3, SNS, EventBridge) | A Lambda, 2 vezes, por até 6 horas | Destino de falha ou DLQ, configurados **na função** |
| SQS | A fila, quando a visibilidade vence | DLQ configurada **na fila** |
| Kinesis, DynamoDB Streams | A Lambda, até o registro vencer | Destino de falha no mapeamento, em SQS, SNS ou S3 |
O **destino** é melhor do que a DLQ no caso assíncrono: leva junto o erro e a resposta, e existe também para sucesso.
## Um registro ruim trava o shard {1.1.7 1.3.2}
Em Kinesis e DynamoDB Streams, a ordem importa. Se um lote falha, a Lambda repete o lote e não anda. Com `BisectBatchOnFunctionError`, ela divide até isolar o culpado:
```desenho
fita([("Lote inteiro", "-1 -2 -3 -4 -5 -6 -7 -8", "falhou"), ("Metade", "-1 -2 -3 -4", "falhou"), ("Um quarto", "+1 +2", "passou"), ("Outro quarto", "-3 -4", "falhou"), ("Sozinhos", "+3 !4", "o 4 é o culpado"), ("A outra metade", "+5 +6 +7 +8", "passou")], "Depois das tentativas que você permitir, o 4 vai para o destino de falha, e o shard volta a andar.")
```
| Ajuste | Efeito |
| `BatchSize` e `MaximumBatchingWindow` | Junta mais registros por chamada: mais barato, mais atraso |
| `ParallelizationFactor` | Até 10 lotes por shard ao mesmo tempo, mantendo a ordem por chave |
| `BisectBatchOnFunctionError` | Divide o lote que falhou até isolar o registro ruim |
| `MaximumRecordAgeInSeconds` e `MaximumRetryAttempts` | Desiste do registro velho, para não travar o shard |
| `MaximumConcurrency` (SQS) | Limita quantas cópias leem a fila, para proteger o banco |
Devolver `batchItemFailures` faz só os registros ruins voltarem. Sem isso, um erro em 1 de 10 mensagens repete as 10.
## Chamar a mesma coisa duas vezes {1.1.11 1.4.4 1.1.12}
Todo gatilho da Lambda pode repetir. Três defesas, da mais simples à mais completa:
1. **Nome determinístico:** gravar `s3://.../dia=2027-01-26/parte-0.parquet`. Repetir sobrescreve.
2. **Gravação condicional** no DynamoDB, com o ID do evento e TTL.
3. **Powertools for AWS Lambda**, uma biblioteca pronta que faz a segunda opção com um decorador, e também cuida de log estruturado e métricas.
# Configurar
## Como a função acessa o resto {4.1.4 4.1.5 4.2.6}
```desenho
fluxo({"s": (0, 0, "balde", "S3", "chegou um arquivo", "store"), "l": (1, 0, "raio", "Lambda", "valida e converte", "proc"), "d": (2, 0, "balde", "S3", "grava o resultado", "store")}, ["s>l|política\nde recurso", "l>d|papel de\nexecução"], "Duas setas, duas permissões diferentes.")
```
| Direção | O que configura | Exemplo |
| A função acessa um serviço | **Papel de execução** | `s3:GetObject` no prefixo de entrada |
| Um serviço chama a função | **Política de recurso** da função | O S3 pode invocar, com a conta de origem na condição |
Confundir os dois é pegadinha certa. “O S3 não dispara a função” é política de recurso. “A função não consegue gravar no S3” é papel de execução.
Para **VPC**: a função só precisa entrar nela se for acessar algo privado, como um RDS. Lá dentro, ela perde o caminho para a internet e precisa de NAT, ou de endpoints para S3 e DynamoDB.
Variáveis de ambiente somam até **4 KB**. Senha não vai ali: busque no Secrets Manager, com cache.
## Empacotar {1.4.6 1.4.3}
| Forma | Limite | Quando |
| Zip | 250 MB descompactado, somando layers | O comum |
| Layer | Até 5 por função | Biblioteca usada por várias funções. O **AWS SDK for pandas** tem layer pronta |
| Imagem de container | 10 GB | Dependência grande, ou a equipe já usa Docker |
Uma **versão** é uma foto imutável. Um **alias** aponta para uma versão e pode dividir o tráfego. É como se faz publicação gradual:
```desenho
seg([(90, "versão 7, a que já funciona", "n"), (10, "versão 8, a nova", "proc")], "O alias “producao” manda 10% das chamadas para a versão nova.")
```
## Onde guardar arquivo {1.4.7}
| Preciso guardar | Use |
| Arquivo temporário desta execução | `/tmp`, até 10 GB |
| Arquivo compartilhado entre execuções, com leitura de pedaços | EFS |
| O mesmo, com o arquivo já em um bucket | S3 Files, desde abril de 2026. A função monta EFS ou S3 Files, não os dois |
| Objeto grande, lido inteiro | S3 |
| Estado pequeno por chave | DynamoDB |
**Para montar EFS na função:**
1. Crie o sistema de arquivos e um **ponto de montagem** em cada sub-rede.
2. Crie um **access point**, que fixa usuário e pasta raiz.
3. Coloque a função na mesma VPC, com security group que alcance a **porta 2049**.
4. Dê ao papel `elasticfilesystem:ClientMount` e `ClientWrite`.
5. Monte em um caminho que comece com `/mnt/`.
# Containers e lote
## Gerenciado, serverless ou por sua conta {4.1.6 1.2.4}
|  | EC2 com Kafka ou Spark próprio | Gerenciado: RDS, EMR, MSK | Serverless: Lambda, Glue, Athena |
| Você cuida de | Sistema, correções, backup, escala | Tamanho, versão, ajuste | Código, dados e permissões |
| Paga | Máquina ligada | Cluster ligado | Uso |
| Escolha se | Precisa de controle total | Quer o mesmo motor, com menos operação | Quer o menor esforço |
## Batch e containers {1.2.1 1.2.4}
| Opção | O que é | Escolha quando |
| AWS Batch | Fila e agendador de jobs em container, com Spot | Muitos jobs longos, independentes |
| ECS | Orquestrador próprio da AWS | Containers sem precisar de Kubernetes |
| EKS | Kubernetes gerenciado | A empresa já usa Kubernetes |
| Fargate | Roda ECS ou EKS sem servidores | Não quer gerenciar EC2 |
| ECR | Repositório de imagens | Guardar e verificar imagens |
## Mil arquivos, um job só {1.2.1 1.2.4}
```desenho
fluxo({"j": (0, 1, "caixa", "Job em matriz", "1.000 arquivos", "n"), "f": (1, 1, "fila", "Fila do Batch", "com prioridade", "move"), "a": (2, 0, "srv", "Cópia 0", "arquivo 0", "proc"), "b": (2, 1, "srv", "Cópia 1", "arquivo 1", "proc"), "c": (2, 2, "srv", "Cópia 999", "arquivo 999", "proc")}, ["j>f", "f>a", "f>b", "f>c"], "A mesma imagem roda mil vezes, cada uma com um índice. O que o Spot interromper, o Batch repete.", [("EC2, Spot ou Fargate", ["a", "b", "c"], "proc")])
```
São três peças: a **definição do job** (imagem, CPU, memória), a **fila** e o **ambiente de computação**.
## Ajustar containers para dado {1.2.1 1.4.1}
| Problema | Ajuste |
| Tarefa morre por memória | Aumente o limite, ou leia em pedaços |
| CPU ociosa | Reduza a reserva. No Fargate você paga pelo reservado |
| Demora para começar | Imagem menor, na mesma região, com carregamento sob demanda |
| Fila cresce | Escale pelo número de mensagens por tarefa, não pela CPU |
| Custo alto em job tolerante a falha | Fargate Spot ou EC2 Spot |
No ECS, separe dois papéis: o **papel de execução** baixa a imagem e escreve o log, e o **papel da tarefa** é o que o seu código usa para acessar S3 e DynamoDB.
**Otimizar container:** ajuste CPU e memória pelo uso medido no Container Insights, use imagem pequena, escale pelo tamanho da fila e use Spot para o que pode ser interrompido.
# Na hora da prova
## Pegadinhas deste tema
- **Tempo máximo:** hoje são 30 minutos, mas muita questão foi escrita com 15. Se a tarefa leva horas, o limite não muda a resposta: não é Lambda. Há duas exceções novas, pouco prováveis na prova: as **funções duráveis**, que pausam e retomam um fluxo por até um ano, e as **Managed Instances**, com até 90 minutos em chamadas assíncronas ou por fila e stream.
- **Concorrência reservada também limita.** Reservar 10 para proteger o banco faz a 11ª chamada esperar ou falhar.
- **Partida fria não se resolve com mais concorrência reservada.** É a provisionada, ou o SnapStart.
- **Recursão:** gravar no mesmo bucket e prefixo que dispara a função.
- **“Processar um arquivo de 50 GB”** na Lambda é alternativa errada. Use Glue, EMR ou Batch.
