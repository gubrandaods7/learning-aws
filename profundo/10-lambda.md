# Concorrência e desempenho
## Quantas cópias vão rodar {1.4.2 1.1.9}
Concorrência é quantas execuções acontecem **ao mesmo tempo**. A conta é simples: chamadas por segundo × duração.
```desenho
conta([("Chegam", "400 eventos por segundo", "400/s"), ("Cada um leva", "1,5 segundo", "× 1,5"), ("Concorrência necessária", "400 × 1,5", "600"), ("Limite padrão da conta", "1.000 na região", "cabe, e sobram 400")], "Se outra função da mesma conta usar 500, uma das duas sofrerá throttling. Reserve concorrência para a mais importante.")
```
Duas formas de baixar o número: processar em **lote** (10 eventos por chamada derrubam as chamadas para 40 por segundo) ou deixar a função mais **rápida**.
Uma função escala, no máximo, **1.000 execuções novas a cada 10 segundos**. Para um pico instantâneo maior, deixe concorrência provisionada pronta.
## Memória, CPU e custo {1.4.1 1.4.2 1.2.4}
A CPU cresce junto com a memória: com **1.769 MB**, a função tem o equivalente a 1 vCPU. Por isso, dar mais memória pode sair **mais barato**.
| Memória | Duração | GB-segundo | Custo relativo |
| 512 MB | 12 s | 6,0 | 100% |
| 1.024 MB | 5,5 s | 5,5 | 92% |
| 1.769 MB | 3 s | 5,2 | 86% |
| 3.008 MB | 2,8 s | 8,2 | 137% |
Os números são um exemplo. O formato é o que importa: até certo ponto a função acelera mais do que encarece. A ferramenta **Lambda Power Tuning** mede isso para a sua função. Se o código passa o tempo **esperando** uma API, mais memória não ajuda.
A arquitetura **arm64** (Graviton) custa menos por tempo e costuma bastar trocar a opção, se as bibliotecas tiverem versão para ARM.
## Filtrar antes de pagar {1.1.7 1.2.4 3.1.9}
Um **filtro de evento** impede a chamada quando o registro não interessa. Vale para SQS, Kinesis, DynamoDB Streams e MSK.
```json
{"Filters": [{"Pattern": "{\"data\": {\"situacao\": [\"PAGO\"], \"valor\": [{\"numeric\": [\">\", 1000]}]}}"}]}
```
É a resposta para “a função é chamada milhões de vezes e descarta 95% dos eventos”.
# Falhas
## Para onde vai o erro {1.1.7 1.3.2 1.3.4}
| Tipo de gatilho | Quem tenta de novo | Destino da falha |
| Síncrono (API Gateway, SDK) | Quem chamou | Quem chamou trata |
| Assíncrono (S3, SNS, EventBridge) | A Lambda, 2 vezes, por até 6 horas | Destino de falha ou DLQ, configurados **na função** |
| SQS | A fila, quando a visibilidade vence | DLQ configurada **na fila** |
| Kinesis, DynamoDB Streams | A Lambda, até o registro vencer | Destino de falha no mapeamento, em SQS, SNS ou S3 |
O **destino** é melhor do que a DLQ no caso assíncrono: leva junto o erro e a resposta, e existe também para sucesso.
Devolver `batchItemFailures` faz só os registros ruins voltarem. Sem isso, um erro em 1 de 10 mensagens repete as 10.
## Chamar a mesma coisa duas vezes {1.1.11 1.4.4 1.1.12}
Todo gatilho da Lambda pode repetir. Três defesas, da mais simples à mais completa:
1. **Nome determinístico:** gravar `s3://.../dia=2027-01-26/parte-0.parquet`. Repetir sobrescreve.
2. **Gravação condicional** no DynamoDB, com o ID do evento e TTL.
3. **Powertools for AWS Lambda**, uma biblioteca pronta que faz a segunda opção com um decorador, e também cuida de log estruturado e métricas.
# Configurar
## Como a função acessa o resto {4.1.4 4.1.5 4.2.6}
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
Uma **versão** é uma foto imutável. Um **alias** aponta para uma versão e pode dividir o tráfego: 90% na antiga, 10% na nova. É como se faz publicação gradual.
## EFS na Lambda, passo a passo {1.4.7}
1. Crie o sistema de arquivos e um **ponto de montagem** em cada sub-rede.
2. Crie um **access point**, que fixa usuário e pasta raiz.
3. Coloque a função na mesma VPC, com security group que alcance a **porta 2049**.
4. Dê ao papel `elasticfilesystem:ClientMount` e `ClientWrite`.
5. Monte em um caminho que comece com `/mnt/`.
| Preciso guardar | Use |
| Arquivo temporário desta execução | `/tmp`, até 10 GB |
| Arquivo compartilhado entre execuções, com leitura de pedaços | EFS |
| O mesmo, com o arquivo já em um bucket | S3 Files, desde abril de 2026. A função monta EFS ou S3 Files, não os dois |
| Objeto grande, lido inteiro | S3 |
| Estado pequeno por chave | DynamoDB |
# Containers e lote
## AWS Batch em uma olhada {1.2.1 1.2.4}
Três peças: a **definição do job** (imagem, CPU, memória), a **fila** (com prioridade) e o **ambiente de computação** (EC2, Spot ou Fargate). Um **job em matriz** roda a mesma imagem para milhares de índices, um por arquivo. O Batch repete o que o Spot interrompeu.
## Ajustar containers para dado {1.2.1 1.4.1}
| Problema | Ajuste |
| Tarefa morre por memória | Aumente o limite, ou leia em pedaços |
| CPU ociosa | Reduza a reserva. No Fargate você paga pelo reservado |
| Demora para começar | Imagem menor, na mesma região, com carregamento sob demanda |
| Fila cresce | Escale pelo número de mensagens por tarefa, não pela CPU |
| Custo alto em job tolerante a falha | Fargate Spot ou EC2 Spot |
No ECS, separe dois papéis: o **papel de execução** baixa a imagem e escreve o log, e o **papel da tarefa** é o que o seu código usa para acessar S3 e DynamoDB.
# Na hora da prova
## Pegadinhas deste tema
- **Tempo máximo:** hoje são 30 minutos, mas muita questão foi escrita com 15. Se a tarefa leva horas, o limite não muda a resposta: não é Lambda. Há duas exceções novas, pouco prováveis na prova: as **funções duráveis**, que pausam e retomam um fluxo por até um ano, e as **Managed Instances**, com até 90 minutos em chamadas assíncronas ou por fila e stream.
- **Concorrência reservada também limita.** Reservar 10 para proteger o banco faz a 11ª chamada esperar ou falhar.
- **Partida fria não se resolve com mais concorrência reservada.** É a provisionada, ou o SnapStart.
- **Recursão:** gravar no mesmo bucket e prefixo que dispara a função.
- **“Processar um arquivo de 50 GB”** na Lambda é alternativa errada. Use Glue, EMR ou Batch.
