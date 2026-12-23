# APIs de dados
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
| Paginação | Como | Risco |
| Por número | `?page=7` | Registro novo empurra a lista, e você pula ou repete itens |
| Por cursor | `?after=abc123` | O mais seguro |
| Por data | `?desde=2027-02-20T00:00` | Guarde a marca e recue alguns minutos |
Regras para o coletor: salve a resposta **crua** antes de transformar, guarde o cursor depois de gravar, respeite `Retry-After` e trate 4XX e 5XX de formas diferentes. Erro **400** não se conserta tentando de novo. **429** e **503**, sim.
Se o token expirou (`401`), renove a credencial e retome do último cursor confirmado. Se faltar permissão (`403`), confira a política. Registre versão, status e latência sem gravar o token. Ao trocar o nome ou o tipo de um campo obrigatório, mantenha a versão antiga até os consumidores migrarem.
Para chamar API sem escrever código, o **EventBridge** tem destinos de API, e o **Step Functions** tem a tarefa HTTP. Os dois guardam a credencial em uma conexão.
# Infraestrutura como código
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
## SAM: os tipos que encurtam {1.4.6 1.4.8}
| Tipo | Vira |
| `AWS::Serverless::Function` | Função, papel, gatilhos e permissões |
| `AWS::Serverless::StateMachine` | Fluxo do Step Functions |
| `AWS::Serverless::SimpleTable` | Tabela do DynamoDB com uma chave |
| `AWS::Serverless::Api` | API Gateway |
| `AWS::Serverless::LayerVersion` | Layer |
O **AWS SAM** (Serverless Application Model) simplifica a definição de aplicações serverless. O modelo pode reunir função, máquina de estados e tabela na mesma pilha.
| Comando | Para quê |
| `sam validate --lint` | Verificar o modelo |
| `sam build` | Preparar código e dependências |
| `sam local invoke Valida -e evento.json` | Testar a função Valida localmente, com Docker e evento de exemplo |
| `sam deploy --guided` | Empacotar, enviar os artefatos e implantar via CloudFormation |
O teste local precisa do código indicado em `CodeUri`. Ele não comprova as permissões do papel na AWS.
# Entrega e boas práticas
## A esteira de um pipeline de dados {1.4.9 1.4.4}
```desenho
fluxo({"g": (0, 0, "git", "Git", "pull request", "n"), "b": (1, 0, "cod", "CodeBuild", "testes e pacote", "proc"), "h": (2, 0, "eng", "Homologação", "dados mascarados", "proc"), "a": (3, 0, "user", "Aprovação", "manual", "gov"), "p": (4, 0, "srv", "Produção", "troca gradual", "store")}, ["g>b", "b>h", "h>a", "a>p"], "O CodePipeline liga as etapas e para se uma delas falhar. O mesmo pacote passa por todos os ambientes.")
```
Diferenças de uma esteira de dados para uma comum:
- O teste precisa de **dado**: amostra fixa, pequena, com os casos estranhos.
- **Teste de contrato:** exija `venda_id` e `valor` numérico. Se a amostra vier sem a coluna, registre o ID da execução, a versão e a coluna ausente. Faça o teste falhar no CodeBuild para que o CodePipeline pare antes da publicação.
- Voltar o código não volta o **dado** já gravado. Tenha como reprocessar o período.
- Mudança de schema entra em duas etapas: primeiro acrescenta, depois de todos migrarem, remove.
- Contas separadas para desenvolvimento, homologação e produção.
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
