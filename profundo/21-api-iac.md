# APIs de dados
## APIs de dados {1.2.8 3.1.5 4.1.4}
- **Limite de tempo:** na REST API, o máximo padrão é 29 segundos. O prazo varia conforme o tipo de API. Se a consulta demora mais, responda com um id e deixe o cliente buscar depois.
- **Autenticação:** IAM, Cognito, JWT ou um autorizador em Lambda. **Chave de API não é autenticação:** ela identifica o cliente para cotas, nos planos de uso.
- **Redshift Data API** executa SQL por HTTP, sem conexão aberta. É a forma de chamar o Redshift a partir da Lambda.
- **Manutenção:** publique versões por estágio, como `v1` e `v2`, acompanhe `4XXError`, `5XXError` e `Latency`, e ative cache para leituras repetidas.
## Expor dados para outros sistemas {1.2.8 3.1.5 1.1.4}
```desenho
fluxo({"c": (0, 0, "app", "Cliente", "app ou parceiro", "n"), "g": (1, 0, "nuvem", "API Gateway", "autentica e limita", "move"), "l": (2, 0, "raio", "Lambda", "valida e consulta", "proc"), "d": (3, 0, "chave", "DynamoDB", "resposta em ms", "store"), "a": (3, 1, "lupa", "Athena", "consulta pesada", "proc"), "s": (4, 1, "balde", "S3", "URL temporária", "store")}, ["c>g", "g>l", "l>d|por chave", "l>a|relatório", "a>s"], "Consulta por chave volta na hora. Relatório grande devolve um número de protocolo e, depois, um endereço temporário no S3.")
```
| Precisa de | Caminho |
| Poucos milissegundos, por chave | API Gateway, Lambda e DynamoDB |
| SQL sobre o warehouse | API Gateway, Lambda e Redshift Data API |
| Arquivo grande | URL pré-assinada do S3 |
| Vender ou assinar dados entre empresas | Data Exchange |
| Equipe interna com SQL | Nem crie API: dê acesso pelo Athena |
A AWS pode ligar o API Gateway **direto** ao DynamoDB, ao Step Functions, ao SQS ou ao Kinesis, sem Lambda, quando não há lógica no meio. É a porta de entrada comum para receber eventos de fora: API Gateway, Kinesis, Firehose e S3.
## REST ou HTTP API {1.2.8 4.1.4}
| | HTTP API | REST API |
| Preço | Menor | Maior |
| Cache, plano de uso, chave de API, validação | Não | Sim |
| API privada, só na VPC | Não | Sim |
| Autenticação | JWT, IAM, Lambda | IAM, Cognito, Lambda e, desde novembro de 2026, JWT |
As cotas de requisições variam por região. Ao exceder a taxa, o cliente pode receber **429**. Um **plano de uso** da REST API permite definir cotas por chave, aplicadas em melhor esforço. Para autenticar, use o mecanismo de autorização da API.
## Consumir uma API sem perder página {1.1.4 1.1.9 3.1.5}
Paginar por número falha quando a lista muda no meio da leitura:
```desenho
fita([("Você lê a página 1", "+A +B +C ~D ~E ~F", "três por página"), ("Chega um registro", "!Z ~A ~B ~C ~D ~E ~F", "tudo desce uma posição"), ("Você lê a página 2", "~Z ~A ~B -C +D +E ~F", "o C veio de novo")])
```
| Paginação | Como | Risco |
| Por número | `?page=7` | Registro novo empurra a lista, e você pula ou repete itens |
| Por cursor | `?after=abc123` | O mais seguro |
| Por data | `?desde=2027-02-20T00:00` | Guarde a marca e recue alguns minutos |
Consumir API de terceiros: paginação, limite de taxa (429) e nova tentativa com espera crescente. O token vem do Secrets Manager.
```python
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

def paginas(url, token):
    s = requests.Session()
    s.mount("https://", HTTPAdapter(max_retries=Retry(
        total=5, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])))
    s.headers["Authorization"] = f"Bearer {token}"
    while url:
        r = s.get(url, timeout=30)
        r.raise_for_status()
        corpo = r.json()
        yield corpo["itens"]
        url = corpo.get("proxima")            # None na última página
```
Salve a resposta **crua** antes de transformar, e guarde o cursor só depois de gravar.
## O que fazer com cada erro {1.1.9 1.1.4}
```desenho
escolha([("400, pedido errado", "Corrigir. Repetir não adianta", "bad"), ("401, token venceu", "Renovar e seguir do último cursor", "gov"), ("403, sem permissão", "Conferir a política", "gov"), ("429, rápido demais", "Esperar o Retry-After", "move"), ("500 ou 503, falha do outro lado", "Repetir com espera crescente", "move")], ("A API respondeu", "O que fazer"))
```
Registre versão, status e latência sem gravar o token.
Os SDKs repetem chamadas com **espera exponencial e variação aleatória** quando há limite de taxa. Para listas grandes, use **paginadores**; para esperar um recurso ficar pronto, **waiters**.
Para chamar API sem escrever código, o **EventBridge** tem destinos de API, e o **Step Functions** tem a tarefa HTTP. Os dois guardam a credencial em uma conexão.
# Infraestrutura como código
## Infraestrutura como código {1.4.5 1.4.8}
Criar recursos clicando no console não se repete nem se audita. Com **infraestrutura como código** (IaC), o ambiente vira um arquivo versionado no Git.
| Ferramenta | Como se escreve | Quando |
| CloudFormation | YAML ou JSON declarativo | Base de tudo na AWS |
| CDK | Python, TypeScript, Java e outras | Prefere programar. Gera CloudFormation |
| SAM | YAML curto, voltado a serverless | Lambda, API, Step Functions, DynamoDB. Testa localmente |
- **Change set** mostra o que vai mudar antes de aplicar.
- **Drift** aponta o que alguém alterou à mão, fora do modelo.
- **StackSets** implanta em várias contas e regiões.
- Se algo falha no meio, o CloudFormation **desfaz** tudo.
## Um modelo CloudFormation por partes {1.4.5 1.4.8}
| Seção | Serve para |
| `Parameters` | Valores que mudam por ambiente |
| `Mappings` | Tabela fixa, como tamanho por ambiente |
| `Conditions` | Criar só em produção |
| `Resources` | O que será criado. A única obrigatória |
| `Outputs` | Valores para outras pilhas, com `Export` |

| Função | Faz |
| `!Ref` | Valor de um parâmetro, ou o ID de um recurso |
| `!GetAtt` | Um atributo, como o ARN |
| `!Sub` | Texto com variáveis |
| `!ImportValue` | Lê o que outra pilha exportou |
**Recursos de dados** que você deve reconhecer pelo nome: `AWS::Glue::Job`, `AWS::Glue::Crawler`, `AWS::S3::Bucket`, `AWS::Kinesis::Stream`, `AWS::StepFunctions::StateMachine`, `AWS::LakeFormation::PrincipalPermissions`.
## Não apague os dados junto {1.4.5 2.3.6}
Antes de aplicar, o change set mostra o que vai mudar. Qual linha preocupa?
```desenho
grade(["Recurso", "Ação", "Replacement"], [["Função Valida", "Modify", "+False"], ["Fila de falhas", "Add", ""], ["Tabela Pedidos", "Modify", "-True: apaga e cria outra"]], "Mudar a chave de uma tabela do DynamoDB faz isso.")
```
Por padrão, tirar um recurso do modelo apaga o recurso. Para bancos e buckets, declare o contrário:
```yaml
Pedidos:
  Type: AWS::DynamoDB::Table
  DeletionPolicy: Retain            # sai da stack, mas continua na conta
  UpdateReplacePolicy: Retain       # vale também quando a mudança exige recriar
```
## SAM: os tipos que encurtam {1.4.6 1.4.8}
Modelo SAM do Lab 3. Comandos: `sam build`, `sam local invoke`, `sam deploy --guided`.
```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Parameters:
  Ambiente: { Type: String, AllowedValues: [homolog, prod] }
Resources:
  BaixaSelic:
    Type: AWS::Serverless::Function
    Properties:
      Runtime: python3.13
      Handler: app.handler
      CodeUri: src/
      Timeout: 60
      Environment: { Variables: { BUCKET: !Ref Lake } }
      Tags: { ambiente: !Ref Ambiente }
      Policies:
        - S3WritePolicy: { BucketName: !Ref Lake }
      Events:
        Diario:
          Type: ScheduleV2
          Properties:
            ScheduleExpression: cron(0 6 * * ? *)
            ScheduleExpressionTimezone: America/Sao_Paulo
      DeadLetterQueue: { Type: SQS, TargetArn: !GetAtt Falhas.Arn }
  Falhas: { Type: AWS::SQS::Queue }
  Lake:
    Type: AWS::S3::Bucket
    DeletionPolicy: Retain                 # apagar a stack não apaga os dados
```
| Tipo | Vira |
| `AWS::Serverless::Function` | Função, papel, gatilhos e permissões |
| `AWS::Serverless::StateMachine` | Fluxo do Step Functions |
| `AWS::Serverless::SimpleTable` | Tabela do DynamoDB com uma chave |
| `AWS::Serverless::Api` | API Gateway |
| `AWS::Serverless::LayerVersion` | Layer |

| Comando | Para quê |
| `sam validate --lint` | Verificar o modelo |
| `sam build` | Preparar código e dependências |
| `sam local invoke Valida -e evento.json` | Testar a função Valida localmente, com Docker e evento de exemplo |
| `sam deploy --guided` | Empacotar, enviar os artefatos e implantar via CloudFormation |
O teste local precisa do código indicado em `CodeUri`. Ele não comprova as permissões do papel na AWS.
## O mesmo pipeline em CDK {1.4.8 1.4.3 1.4.5}
```python
class LakeStack(Stack):
    def __init__(self, scope, id, *, ambiente, **kw):
        super().__init__(scope, id, **kw)
        bucket = s3.Bucket(self, "Entrada", versioned=True,
            encryption=s3.BucketEncryption.KMS, bucket_key_enabled=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL, enforce_ssl=True,
            removal_policy=RemovalPolicy.RETAIN)
        valida = _lambda.Function(self, "Valida", runtime=_lambda.Runtime.PYTHON_3_13,
            handler="app.valida", code=_lambda.Code.from_asset("src"),
            environment={"AMBIENTE": ambiente}, timeout=Duration.minutes(1))
        bucket.grant_read(valida)                      # escreve a política mínima por você
        bucket.add_event_notification(s3.EventType.OBJECT_CREATED,
                                      s3n.LambdaDestination(valida))
```
`cdk synth` gera o CloudFormation, `cdk diff` mostra o que muda, `cdk deploy` aplica. Antes do primeiro uso em uma conta, rode `cdk bootstrap`.
Para repetir o ambiente, use o mesmo código com parâmetros distintos para homologação e produção. Confira o destino com `cdk diff`. No CloudFormation, examine no **change set** se algum recurso será substituído. Se a atualização falhar, confira os eventos e o estado do rollback antes de tentar de novo.
| | CloudFormation | CDK | SAM |
| Laço e reuso | Difícil | Natural | Difícil |
| Testar a função no computador | Não | Com SAM | `sam local invoke` |
| Curva | Média | Precisa programar | Menor, para serverless |
# Entrega e boas práticas
## A esteira de um pipeline de dados {1.4.9 1.4.4}
```desenho
fluxo({"g": (0, 0, "git", "Git", "pull request", "n"), "b": (1, 0, "cod", "CodeBuild", "testes e pacote", "proc"), "h": (2, 0, "eng", "Homologação", "dados mascarados", "proc"), "a": (3, 0, "user", "Aprovação", "manual", "gov"), "p": (4, 0, "srv", "Produção", "troca gradual", "store")}, ["g>b", "b>h", "h>a", "a>p"], "O CodePipeline liga as etapas e para se uma delas falhar. O mesmo pacote passa por todos os ambientes.")
```
| Serviço | Papel |
| CodeBuild | Compila, testa e gera o pacote |
| CodeDeploy | Implanta, com troca gradual de versão na Lambda |
| CodePipeline | Liga as etapas |
| CodeArtifact | Repositório de bibliotecas |
Diferenças de uma esteira de dados para uma comum:
- O teste precisa de **dado**: amostra fixa, pequena, com os casos estranhos.
- **Teste de contrato:** exija `venda_id` e `valor` numérico. Se a amostra vier sem a coluna, registre o ID da execução, a versão e a coluna ausente. Faça o teste falhar no CodeBuild para que o CodePipeline pare antes da publicação.
- Voltar o código não volta o **dado** já gravado. Tenha como reprocessar o período.
- Mudança de schema entra em duas etapas: primeiro acrescenta, depois de todos migrarem, remove.
- Contas separadas para desenvolvimento, homologação e produção.
## Trocar a versão com segurança {1.4.9 1.4.4}
Na Lambda, o CodeDeploy move o tráfego para a versão nova. Quanto dela recebe chamadas a cada minuto?
```desenho
grade(["Minuto", "Canário", "Linear", "Tudo de uma vez"], [["0", "!10%", "!10%", "+100%"], ["1", "!10%", "!20%", "+100%"], ["5", "+100%", "!60%", "+100%"], ["9", "+100%", "+100%", "+100%"]], "Aqui, canário de 5 minutos e linear de 10% por minuto.")
```
| Estratégia | Como move | Quando |
| Canário | 10% agora, o resto depois de alguns minutos | Ver se quebra com pouca gente |
| Linear | 10% a cada N minutos | Volume alto, erro que demora a aparecer |
| Tudo de uma vez | 100% na hora | Homologação |
Ligue um alarme do CloudWatch à troca. Se ele disparar, o CodeDeploy volta sozinho para a versão anterior.
## Mudar um campo sem quebrar ninguém {2.4.2 3.1.5 1.4.4}
```desenho
linha([("Passo 1", "Acrescenta", "valor_total passa a existir ao lado de vl_total", "move"), ("Passo 2", "Todos migram", "cada consumidor troca quando puder", "proc"), ("Passo 3", "Remove", "vl_total sai quando ninguém mais lê", "store")])
```
Vale para coluna de tabela e para campo de API.
## Testar pipeline de dados {1.4.4}
- **Unidade:** a função de transformação com uma tabela pequena em memória. Separe a lógica da leitura e da gravação para conseguir testar.
- **Integração:** roda em homologação com uma amostra.
- **Dados:** regras do Glue Data Quality em produção, a cada execução.
```python
def deduplica(df):
    w = Window.partitionBy("id").orderBy(F.col("ts").desc())
    return df.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn")

def test_fica_so_o_mais_recente(spark):
    df = spark.createDataFrame([(1, "velho", 1), (1, "novo", 2), (2, "unico", 1)],
                               ["id", "nome", "ts"])
    assert {(r.id, r.nome) for r in deduplica(df).collect()} == {(1, "novo"), (2, "unico")}
```
## Git no dia a dia {1.4.4}
| Comando | Faz |
| `git switch -c carga-clientes` | Cria um ramo e muda para ele |
| `git add -p` e `git commit` | Escolhe e grava a mudança |
| `git push -u origin carga-clientes` | Envia o ramo |
| `git pull --rebase` | Traz o que mudou e põe o seu por cima |
| `git revert <commit>` | Desfaz com um novo commit. Seguro em ramo compartilhado |
| `git reset --hard` | Apaga mudanças locais. Perigoso |
## Código mais rápido, em qualquer linguagem {1.4.1 1.4.3 1.4.11}
| Troque | Por | Por quê |
| Laço que consulta o banco a cada item | Uma consulta com todos | Menos idas e voltas |
| Procurar em lista | Conjunto ou dicionário | De varredura para acesso direto |
| Ler o arquivo inteiro | Ler em pedaços | Memória constante |
| Chamadas de rede em sequência | Em paralelo, com limite | O tempo é de espera, não de CPU |
| Recriar cliente a cada chamada | Reaproveitar | Evita abrir conexão |
A prova **não** cobra sintaxe de linguagem. Cobra saber que Python e Scala são do Spark, que SQL resolve transformação no banco e que Bash e PowerShell servem para automação com a CLI.
# Na hora da prova
## Pegadinhas deste tema
- **“Repetir o ambiente em outra região”** é CloudFormation, CDK ou StackSets, não captura de tela do console.
- **Chave de API não autentica.** Identifica, para cota.
- Em REST APIs, o máximo padrão da integração é **29 segundos**. APIs regionais e privadas podem solicitar aumento. Relatório demorado precisa ser assíncrono.
- **Drift detecta, não corrige.**
- **“Desenvolver e testar serverless localmente”** é SAM.
