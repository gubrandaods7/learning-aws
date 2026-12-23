# IAM na prática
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
## Gerenciada pela AWS, sua, ou embutida? {4.2.1 4.1.2 4.1.4}
| Política | Vantagem | Problema |
| Gerenciada pela AWS | Pronta e atualizada | Ampla demais: `AmazonS3FullAccess` abre todos os buckets |
| Gerenciada por você | Reaproveita, tem versões | Você mantém |
| Embutida | Some junto com o papel | Não reaproveita |
Um **grupo IAM** reúne usuários. Atualizar a política do grupo muda as permissões herdadas pelos membros. Para um **papel**, configure a confiança (quem pode assumi-lo) e as permissões (o que pode fazer depois).
| Situação | Quem assume | O que autorizar |
| Função lê o S3 | `lambda.amazonaws.com` | Ler os objetos no prefixo da função |
| Integração direta do API Gateway com SQS | `apigateway.amazonaws.com` | Enviar à fila indicada |
| Implantação com papel de serviço | `cloudformation.amazonaws.com` | Criar e atualizar os recursos previstos |
| CLI com `AssumeRole` | Identidade autorizada no perfil de origem | Assumir o papel, respeitando a confiança no destino |
Quem atribui um papel a um serviço precisa de `iam:PassRole` para aquele papel. Se a criação do job falha ao indicar o papel, verifique quem está implantando. Se o job inicia e falha ao ler, verifique as permissões de execução.
Para chegar ao menor privilégio sem adivinhar, o **IAM Access Analyzer** gera uma política a partir do que o papel **realmente usou** no CloudTrail. Ele também aponta recursos abertos para fora da conta e permissões nunca usadas.
## Papel, atributo ou etiqueta {4.2.5}
| Modelo | Regra | Cresce bem? |
| RBAC | “Analista de vendas lê vendas” | Um papel novo para cada combinação |
| ABAC | “Quem tem `area=X` lê o que tem `area=X`” | Sim: pessoa e recurso novos já entram na regra |
| TBAC, com LF-Tags | “Quem recebeu `dominio=vendas` lê o que tem essa etiqueta” | Sim, até o nível de coluna |
“Novas equipes surgem toda semana e não queremos mudar política” é o sinal do ABAC.
Se todos entram pelo mesmo papel, a auditoria só vê o papel. Com a **propagação de identidade confiável** do IAM Identity Center, o serviço recebe a pessoa: dá para conceder por usuário ou grupo, no Lake Formation por exemplo, e o CloudTrail registra quem consultou.
## SCP e RCP: os dois tetos da organização {4.2.6 4.5.5}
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
## Em repouso, em trânsito e antes do trânsito {4.3.2 4.3.4}
| Momento | O que fazer | Exemplos |
| **Antes** de sair | Criptografia no cliente | AWS Encryption SDK, S3 Encryption Client |
| **Em trânsito** | TLS | `aws:SecureTransport`, `rds.force_ssl`, `require_ssl` no Redshift |
| **Em repouso** | KMS no serviço | S3, EBS, RDS, Redshift, Kinesis, logs |

O certificado do TLS vem do **AWS Certificate Manager (ACM)**. Ele emite e renova sozinho os certificados usados com balanceador, CloudFront e API Gateway, se a validação for por DNS.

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
Hash de CPF **sem sal** não protege: os 9 primeiros dígitos dão 1 bilhão de combinações, os 2 últimos são calculados a partir deles, e um computador testa todas.
# Segredos
## Cofre, parâmetro ou papel {4.1.3 4.2.2 4.1.4}
1. O serviço aceita **IAM**? Use papel. É a melhor senha, porque não existe.
2. É credencial que precisa **girar**? Secrets Manager.
3. É configuração, ou segredo sem rotação, e o custo pesa? Parameter Store, tipo `SecureString`.
O Secrets Manager também **replica** segredos para outras regiões e, desde novembro de 2026, para outra conta. A política de recurso continua sendo a forma de dar acesso a outra conta sem criar cópia. Se a Lambda de rotação falha, a causa costuma ser rede: ela precisa alcançar o banco **e** o endpoint do Secrets Manager.
Na rotação de **usuário único**, pode haver um intervalo entre mudar a senha no banco e atualizar o segredo. Releia o segredo e tente novamente com limite. Com **usuários alternados**, a rotação atualiza um usuário por vez e o outro continua disponível. Os dois precisam de permissões equivalentes.
# Na hora da prova
## Pegadinhas deste tema
- **`Deny` explícito sempre vence**, não importa quantos `Allow` existam.
- **SCP não concede nada.** Só define o teto.
- **Chave `aws/s3` não vai para outra conta.** Precisa ser chave gerenciada por você.
- **Usuário IAM com chave de acesso no job** é sempre a alternativa errada. Use papel.
- **Grupo do IAM não é principal** em política de recurso. Papel e usuário, sim.
