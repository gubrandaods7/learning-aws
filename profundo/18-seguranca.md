# IAM na prática
## IAM: quem pode fazer o quê {4.1.2 4.2.6}
O **IAM** (Identity and Access Management) controla o acesso aos recursos. Um usuário IAM pode ter credenciais de longa duração. Quem assume um **papel** (role) recebe credenciais temporárias. Se uma alternativa coloca chave de acesso dentro do código, descarte.
| Política | Fica em | Responde |
| De identidade | Usuário, grupo ou papel | O que esta identidade pode fazer? |
| De recurso | Bucket, fila, chave KMS, função | Quem pode usar este recurso? |
| De confiança | Papel | Quem pode assumir este papel? |
| SCP | Conta ou unidade da organização | Qual é o limite para identidades das contas-membro? |
| Limite de permissões | Usuário ou papel | Qual é o teto desta identidade? |
Quais dessas políticas precisam dizer sim? Depende de a pessoa e o recurso estarem na mesma conta:
```desenho
grade(["Onde", "Política da pessoa", "Política do recurso", "Resultado"], [["Mesma conta", "+Allow", "nada", "+permitido"], ["Mesma conta", "nada", "+Allow", "+permitido"], ["Entre contas", "+Allow", "nada", "-negado"], ["Entre contas", "+Allow", "+Allow", "+permitido"], ["Qualquer uma", "-Deny", "+Allow", "-negado"]], "No KMS, a política da própria chave sempre participa.")
```
## A ordem em que a AWS decide {4.2.6 4.2.1}
1. Existe algum **Deny** que se aplique, em qualquer política? Acabou: negado.
2. Em conta-membro, confira o limite das **SCPs** aplicáveis.
3. A política do **recurso** permite? Na mesma conta, isso pode bastar.
4. A política da **identidade** permite?
5. Há **limite de permissões** ou política de sessão? Também precisam permitir.
6. Ninguém permitiu: negado.
Para um dado com KMS, a chave entra como mais uma porta, com a própria política.
## Ler e escrever uma política {4.2.1 4.2.6 4.1.2}
```json
{"Version": "2012-10-17", "Statement": [
  {"Sid": "LeSoVendas", "Effect": "Allow",
   "Action": ["s3:GetObject"],
   "Resource": "arn:aws:s3:::loja-lake/prata/vendas/*",
   "Condition": {"StringEquals": {"aws:PrincipalTag/area": "vendas"},
                 "Bool": {"aws:SecureTransport": "true"}}},
  {"Sid": "ListaSoEssaPasta", "Effect": "Allow",
   "Action": "s3:ListBucket", "Resource": "arn:aws:s3:::loja-lake",
   "Condition": {"StringLike": {"s3:prefix": "prata/vendas/*"}}}]}
```
Quem passa por essa política?
```desenho
grade(["Etiqueta da pessoa", "Pede o arquivo", "Conexão", "Resultado"], [["+area=vendas", "+prata/vendas/a.parquet", "+HTTPS", "+lê"], ["-area=rh", "+prata/vendas/a.parquet", "+HTTPS", "-negado"], ["+area=vendas", "-prata/folha/b.parquet", "+HTTPS", "-negado"], ["+area=vendas", "+prata/vendas/a.parquet", "-HTTP", "-negado"]], "Todas as condições precisam valer ao mesmo tempo.")
```
Cinco partes: **efeito**, **ação**, **recurso**, **condição** e, em política de recurso, o **principal**. As condições que mais caem:
| Condição | Garante |
| `aws:SecureTransport` | Só por TLS |
| `aws:SourceVpce` | Só por aquele endpoint de VPC |
| `aws:SourceIp` | Só daquele IP público. Não vale para tráfego por endpoint |
| `aws:PrincipalOrgID` | Só contas da sua organização |
| `aws:RequestedRegion` | Região do endpoint chamado. A operação pode afetar outra região |
| `aws:PrincipalTag` e `aws:ResourceTag` | Etiqueta da pessoa igual à do recurso (ABAC) |
| `aws:SourceAccount` e `aws:SourceArn` | Evita que outra conta use um serviço da AWS em seu nome |
| `s3:x-amz-server-side-encryption` | Só aceita upload com a criptografia pedida |
## Menor privilégio para um job {4.2.6 4.2.1}
Menor privilégio para o papel do job: lê uma pasta, grava em outra, usa uma chave. `ListBucket` vale no bucket; `GetObject`, nos objetos.
```json
{ "Version": "2012-10-17", "Statement": [
  { "Effect": "Allow", "Action": ["s3:GetObject"],
    "Resource": "arn:aws:s3:::meu-lake/bronze/pedidos/*" },
  { "Effect": "Allow", "Action": ["s3:ListBucket"], "Resource": "arn:aws:s3:::meu-lake",
    "Condition": { "StringLike": { "s3:prefix": "bronze/pedidos/*" } } },
  { "Effect": "Allow", "Action": ["s3:PutObject"],
    "Resource": "arn:aws:s3:::meu-lake/prata/pedidos/*" },
  { "Effect": "Allow", "Action": ["kms:Decrypt", "kms:GenerateDataKey"],
    "Resource": "arn:aws:kms:us-east-1:111122223333:key/ID-DA-CHAVE" }] }
```
## Papel para cada serviço {4.1.4 4.1.2}
Um papel tem duas metades, em duas políticas diferentes:
```desenho
lados(("Confiança", "gov", ft([("Quem assume", "+glue.amazonaws.com", "")]) + texto("Sem ela, o Glue nem veste o papel.")), ("Permissões", "proc", ft([("O que pode", "=s3:GetObject =kms:Decrypt", "")]) + texto("Sem elas, o job começa e falha ao ler.")))
```
| Quem | Papel usado | Para quê |
| Lambda | Papel de execução | Ler o S3, gravar logs, acessar segredo |
| Glue | Papel do job | Ler e gravar no lake, usar o catálogo |
| API Gateway | Papel de integração, ou permissão na função | Chamar a Lambda ou outro serviço |
| CloudFormation | Papel de serviço | Criar recursos sem dar esse poder a quem implanta |
| CLI no seu computador | Login do IAM Identity Center | Credencial temporária, sem chave fixa |
```json
{ "Version": "2012-10-17", "Statement": [{
    "Effect": "Allow", "Principal": { "Service": "glue.amazonaws.com" },
    "Action": "sts:AssumeRole" }] }
```
| Situação | Quem assume | O que autorizar |
| Função lê o S3 | `lambda.amazonaws.com` | Ler os objetos no prefixo da função |
| Integração direta do API Gateway com SQS | `apigateway.amazonaws.com` | Enviar à fila indicada |
| Implantação com papel de serviço | `cloudformation.amazonaws.com` | Criar e atualizar os recursos previstos |
| CLI com `AssumeRole` | Identidade autorizada no perfil de origem | Assumir o papel, respeitando a confiança no destino |
Quem atribui um papel a um serviço precisa de `iam:PassRole` para aquele papel. Se a criação do job falha ao indicar o papel, verifique quem está implantando. Se o job inicia e falha ao ler, verifique as permissões de execução.
## Gerenciada pela AWS, sua, ou embutida? {4.2.1 4.1.2 4.1.4}
| Política | Vantagem | Problema |
| Gerenciada pela AWS | Pronta e atualizada | Ampla demais: `AmazonS3FullAccess` abre todos os buckets |
| Gerenciada por você | Reaproveita, tem versões | Você mantém |
| Embutida | Some junto com o papel | Não reaproveita |
Para chegar ao menor privilégio sem adivinhar, o **IAM Access Analyzer** gera uma política a partir do que o papel **realmente usou** no CloudTrail. Ele também aponta recursos abertos para fora da conta e permissões nunca usadas.
## Papel, atributo ou etiqueta {4.2.5}
```desenho
grade(["Pessoa", "Dado area=vendas", "Dado area=rh", "Dado area=frota"], [["area=vendas", "+lê", "-não", "-não"], ["area=rh", "-não", "+lê", "-não"], ["!area=frota, que chegou hoje", "-não", "-não", "+lê"]], "ABAC: uma política só. Para a área nova, bastou colocar a etiqueta nos dois lados.")
```
| Modelo | Regra | Cresce bem? |
| RBAC | “Analista de vendas lê vendas” | Um papel novo para cada combinação |
| ABAC | “Quem tem `area=X` lê o que tem `area=X`” | Sim: pessoa e recurso novos já entram na regra |
| TBAC, com LF-Tags | “Quem recebeu `dominio=vendas` lê o que tem essa etiqueta” | Sim, até o nível de coluna |
“Novas equipes surgem toda semana e não queremos mudar política” é o sinal do ABAC.
Se todos entram pelo mesmo papel, a auditoria só vê o papel. Com a **propagação de identidade confiável** do IAM Identity Center, o serviço recebe a pessoa: dá para conceder por usuário ou grupo, no Lake Formation por exemplo, e o CloudTrail registra quem consultou.
## SCP e RCP: os dois tetos da organização {4.2.6 4.5.5}
A SCP não concede. Ela corta o que a política da conta tentou dar:
```desenho
fita([("A SCP deixa", "+S3 +Glue ~EC2", ""), ("A política permite", "+S3 ~Glue +EC2", ""), ("O que vale", "+S3 ~Glue ~EC2", "só o que está nas duas")])
```
| | SCP | RCP |
| Limita | O que as **identidades** das suas contas podem fazer | O que pode ser feito nos seus **recursos** |
| Alcança gente de fora da organização? | Não | Sim |
| Exemplo | Ninguém cria bucket fora de São Paulo | Ninguém de fora lê os seus buckets, mesmo que a política deles permita |
Nenhuma das duas concede acesso, e nenhuma vale na conta de gerenciamento.
## Acesso entre contas: papel ou política de recurso {4.1.4 4.3.3 4.2.6}
```desenho
fluxo({"a": (0, 0, "user", "Job na conta A", "papel do Glue", "gov"), "r": (1, 0, "cad", "Papel na conta B", "confia na conta A", "gov"), "s": (2, 0, "balde", "Bucket na conta B", "só uma pasta", "store")}, ["a>r|AssumeRole", "r>s|credencial temporária"], "A conta B decide quem entra e o que pode fazer. Nenhuma chave fixa circula.")
```
| | Assumir papel | Política no recurso |
| Serve para | Qualquer serviço | Os que aceitam: S3, KMS, SQS, Lambda, Kinesis e outros |
| Permissões originais | Ficam suspensas enquanto usa o papel | Continuam valendo: lê de B e grava em A ao mesmo tempo |
| Com terceiros | Exija um **ID externo** na confiança | |
# Criptografia
## KMS e envelope {4.3.2 4.3.3}
| Chave | Controle | Compartilha entre contas? |
| Da própria AWS (owned) | Nenhum, você não vê | Não se aplica |
| Gerenciada pela AWS (`aws/s3`) | Você vê, mas não muda a política | **Não** |
| Gerenciada pelo cliente | Política, rotação, desativação e auditoria | Sim |
**Entre regiões:** chave KMS é regional. Ao replicar o bucket, o destino recriptografa com uma chave de lá, ou use uma chave multirregião.
## KMS em volume alto {4.3.2 1.2.4}
Um job lê 1 milhão de objetos cifrados com SSE-KMS:
```desenho
barras([("Sem S3 Bucket Key", 100, "1 milhão de chamadas", "bad"), ("Com S3 Bucket Key", 1, "perto de 10 mil", "store")], "A redução chega a 99%. Uma chave intermediária por bucket atende muitos objetos.")
```
Cada chamada ao KMS custa e conta no limite da região. Para objetos antigos, confira se a opção foi aplicada a cada um.
## Em repouso, em trânsito e antes do trânsito {4.3.2 4.3.4}
| Momento | O que fazer | Exemplos |
| **Antes** de sair | Criptografia no cliente | AWS Encryption SDK, S3 Encryption Client |
| **Em trânsito** | TLS | `aws:SecureTransport`, `rds.force_ssl`, `require_ssl` no Redshift |
| **Em repouso** | KMS no serviço | S3, EBS, RDS, Redshift, Kinesis, logs |
O certificado do TLS vem do **AWS Certificate Manager (ACM)**. Ele emite e renova sozinho os certificados usados com balanceador, CloudFront e API Gateway, se a validação for por DNS.
## Dá para ligar a criptografia depois? {4.3.2}
| Serviço | Dá para ligar depois de criado? |
| S3 | Sempre ligado. Trocar a chave vale para objetos novos |
| RDS e Aurora | Não na mesma instância. Snapshot, cópia cifrada e restauração em outra |
| Redshift | Sim, com migração em segundo plano |
| DynamoDB | Sempre ligado. Pode trocar a chave |
| Kinesis Data Streams | Sim, a qualquer momento |
| EBS | Não. Snapshot e cópia cifrada |
| EFS | Não. Replique para outro, já cifrado, ou copie com DataSync |
## Política de chave entre contas {4.3.3 4.3.2}
```json
{"Sid": "ContaDeAnaliseDecifra", "Effect": "Allow",
 "Principal": {"AWS": "arn:aws:iam::444455556666:root"},
 "Action": ["kms:Decrypt", "kms:DescribeKey"], "Resource": "*"}
```
O `root` aqui não é o usuário raiz: quer dizer “a conta 4444 pode delegar”. Lá, o papel ainda precisa do próprio `Allow`. Desde novembro de 2026, a chave gerenciada por você também pode ser compartilhada pelo **AWS RAM**. A `aws/s3` e as outras chaves da AWS continuam de fora. Sobre o ciclo da chave:
- Para autorizar `kms:Decrypt` na política IAM, use o ARN da chave (`key/…`) no recurso. O alias ajuda a localizar a chave, mas o ARN do alias representa o próprio alias.
- **Rotação automática** troca o material por dentro, uma vez por ano ou no prazo que você definir. O identificador não muda, e dados antigos continuam abrindo. Chave com material **importado** só gira quando você pede. Chave **assimétrica** não gira sozinha: crie outra e troque.
- **Chave assimétrica** serve para quem está fora da AWS e não pode chamar o KMS: a pessoa cifra com a chave pública. Para dados guardados em serviços da AWS, use a simétrica.
- **Excluir** exige espera de 7 a 30 dias. Na dúvida, **desative**: é reversível.
- **Concessão** (grant) autoriza operações sobre a chave. Continua válida até ser revogada ou retirada.
- **Contexto de criptografia** é um par de texto que precisa ser repetido ao decifrar, e aparece no CloudTrail.
# Dados sensíveis
## Dados pessoais {4.5.2 4.3.1}
O **Amazon Macie** varre buckets e aponta dados sensíveis, inclusive com identificadores próprios, como um padrão de CPF. Ele **encontra e avisa**; quem restringe é o Lake Formation, e quem mascara no pipeline é o Glue.
## Encontrar, marcar, restringir {4.5.2 4.3.1 4.2.4}
```desenho
fluxo({"s": (0, 0, "balde", "Bucket", "arquivos novos", "store"), "m": (1, 0, "lupa", "Macie", "acha CPF e cartão", "gov"), "e": (2, 0, "raio", "EventBridge", "recebe o achado", "move"), "l": (3, 0, "tag", "Lambda", "marca a coluna", "proc"), "f": (4, 0, "cad", "Lake Formation", "bloqueia quem não pode", "gov")}, ["s>m", "m>e", "e>l", "l>f|LF-Tag"], "O Macie só aponta. O fluxo transforma o achado em restrição, sem esperar alguém ler o relatório.")
```
O guia da prova cita exatamente essa dupla, **Macie com Lake Formation**. Para o CPF, o Macie já tem identificador pronto. Para um número interno, como a matrícula, crie um com expressão regular.
Um achado identifica o objeto. Quando o formato permite, traz também a posição ou o campo. A automação precisa localizar a tabela e a coluna no catálogo antes de aplicar a LF-Tag. Confira se o papel perdeu acesso à coluna e se ainda consegue ler as demais. Uma concessão ampla por outra via pode manter o acesso.
## Qual técnica para qual pedido {4.3.1}
| O pedido | Técnica |
| “O atendente vê só os 4 últimos dígitos” | Mascaramento dinâmico |
| “Analistas juntam tabelas pelo cliente sem saber quem é” | Hash com sal, igual nas duas tabelas |
| “Precisamos voltar ao valor original em casos autorizados” | Tokenização ou criptografia |
| “Publicar a base para pesquisa” | Anonimização, com agrupamento de idade e região |
| “Ambiente de teste sem dado real” | Dado sintético, ou mascaramento permanente na cópia |
Hash de CPF **sem sal** não protege. Dá para testar todos os CPFs que existem:
```desenho
conta([("CPFs possíveis", "9 dígitos livres", "1 bilhão"), ("Um computador testa", "por segundo", "10 milhões"), ("Tempo para achar qualquer um", "1 bilhão ÷ 10 milhões", "100 segundos")], "Os dois últimos dígitos são calculados a partir dos nove primeiros. A velocidade é uma ordem de grandeza.")
```
# Segredos
## Segredos {4.1.3 4.2.2}
|  | Secrets Manager | Parameter Store |
| Troca automática de senha | Sim, com integração para RDS, Aurora e Redshift | Não |
| Custo | Por segredo | Gratuito no nível padrão |
| Ideal para | Credenciais de banco e de API | Configurações e valores simples, com opção de criptografia |
```python
import boto3, json
s = boto3.client("secretsmanager").get_secret_value(SecretId="prod/pedidos/db")
cred = json.loads(s["SecretString"])    # leia em cada conexão: a senha pode ter girado
```
## Cofre, parâmetro ou papel {4.1.3 4.2.2 4.1.4}
1. O serviço aceita **IAM**? Use papel. É a melhor senha, porque não existe.
2. É credencial que precisa **girar**? Secrets Manager.
3. É configuração, ou segredo sem rotação, e o custo pesa? Parameter Store, tipo `SecureString`.
O Secrets Manager também **replica** segredos para outras regiões e, desde novembro de 2026, para outra conta. A política de recurso continua sendo a forma de dar acesso a outra conta sem criar cópia. Se a Lambda de rotação falha, a causa costuma ser rede: ela precisa alcançar o banco **e** o endpoint do Secrets Manager.
## Como a senha troca sem derrubar o sistema {4.1.3}
Com **dois usuários alternados**, um sempre continua valendo:
```desenho
linha([("Antes", "O sistema usa app_a", "app_b existe, com senha antiga", "n"), ("Rotação", "Troca a senha de app_b", "app_a continua funcionando", "move"), ("Teste", "Entra com app_b", "deu certo? segue", "proc"), ("Depois", "O segredo aponta para app_b", "na próxima vez, é app_a que troca", "store")])
```
Na rotação por Lambda, a função cria a senha nova, aplica no banco, testa e só então marca como atual.
Na rotação de **usuário único**, pode haver um intervalo entre mudar a senha no banco e atualizar o segredo. Releia o segredo e tente novamente com limite. Com **usuários alternados**, a rotação atualiza um usuário por vez e o outro continua disponível. Os dois precisam de permissões equivalentes.
O rótulo `AWSPREVIOUS` identifica a versão anterior do segredo. A senha antiga pode já ter sido invalidada no banco.
## Outros nomes que aparecem {4.1.2 4.1.6}
- **IAM Identity Center:** login único para as pessoas da empresa.
- **CloudHSM:** hardware dedicado, quando a norma exige controle exclusivo da chave.
- **WAF** filtra ataques HTTP na frente de CloudFront, API Gateway ou ALB. O NLB fica de fora. **Shield** protege contra DDoS.
# Na hora da prova
## Pegadinhas deste tema
- **`Deny` explícito sempre vence**, não importa quantos `Allow` existam.
- **SCP não concede nada.** Só define o teto.
- **Chave `aws/s3` não vai para outra conta.** Precisa ser chave gerenciada por você.
- **Usuário IAM com chave de acesso no job** é sempre a alternativa errada. Use papel.
- **Grupo do IAM não é principal** em política de recurso. Papel e usuário, sim.
