# Montar
## Uma VPC típica de dados {4.1.1 4.1.5 1.1.8}
```desenho
fluxo({"i": (0, 0, "globo", "Internet", "", "n"), "n": (1, 0, "nuvem", "NAT", "sub-rede pública", "move"), "g": (2, 0, "eng", "Glue e Lambda", "sub-rede privada", "proc"), "d": (3, 0, "db", "RDS e Redshift", "sub-rede isolada", "store"), "s": (2, 1, "balde", "S3", "endpoint gateway", "store"), "k": (3, 1, "cad", "Secrets Manager, KMS", "endpoint de interface", "gov")}, ["g>n|só o necessário", "n>i", "g>d|porta 5432", "g>s|sem custo", "g>k"], "Três camadas de sub-rede. Só a pública tem rota para a internet, e o banco não tem rota para fora.", gy=46)
```
| Sub-rede | Rota padrão | Quem mora ali |
| Pública | Internet gateway | NAT, balanceador |
| Privada | NAT | Glue, Lambda, EMR, MWAA |
| Isolada | Nenhuma | Bancos |
Cada job do Glue e cada worker do EMR ocupa **IPs** da sub-rede. Uma sub-rede `/28` tem 16 endereços, e a AWS reserva 5. Um job de 20 workers não cabe. Use `/24` ou maior, em duas zonas.
## Escrever as regras certas {4.1.1}
| De | Para | Porta | Onde se escreve |
| Glue | Ele mesmo | Todas as TCP | Entrada do grupo do Glue, origem: o próprio grupo |
| Glue | PostgreSQL | 5432 | Entrada do grupo do banco, origem: grupo do Glue |
| Lambda | Redshift | 5439 | Entrada do grupo do Redshift |
| Aplicação | MSK com IAM | 9098 | Entrada do grupo do MSK |
| Função | EFS | 2049 | Entrada do grupo do EFS |
| Cliente autorizado | Endpoint de interface HTTPS | 443 | Entrada no grupo do endpoint, com origem no grupo do cliente |
Outras portas para reconhecer: MySQL 3306, SQL Server 1433, Oracle 1521, SFTP 22.
O **Route 53** resolve nomes por DNS, inclusive em zonas privadas. No domínio raiz, como `loja.com`, não cabe `CNAME`: use um registro **alias**. O **CloudFront** distribui conteúdo HTTP e HTTPS com cache próximo ao usuário. Com um bucket privado atrás dele, use **OAC**: só o CloudFront lê o S3. Para entregar arquivos de parceiros por SFTP, use Transfer Family.
Citar **outro grupo** no lugar de um IP é a forma correta dentro da VPC: os IPs mudam, e o grupo continua valendo.
# Ligar redes
## Conectar duas VPCs, ou a empresa {4.1.5 1.2.2}
| Opção | Use quando | Limite |
| VPC peering | Duas VPCs | Não é transitivo: A com B e B com C não liga A a C |
| Transit Gateway | Muitas VPCs e redes locais | Cobra por ligação e por GB |
| PrivateLink | Expor **um serviço**, não a rede toda | Mão única, do consumidor para o serviço |
| VPN | Ligação rápida de criar, pela internet, cifrada | Banda e latência variam |
| Direct Connect | Link dedicado, estável, volume alto | Semanas para instalar. Não é cifrado por si só |
“Outra conta precisa consultar nosso serviço, e as faixas de IP se sobrepõem” é **PrivateLink**. Peering não aceita faixas repetidas.
## PrivateLink nos serviços de dados {4.1.5 4.1.2}
- **Redshift:** endpoint gerenciado pelo Redshift, para acesso de outra VPC ou conta.
- **MSK:** conectividade privada para várias VPCs.
- **Glue:** conexão do tipo `NETWORK`, para jobs alcançarem Kafka ou API privada.
- **API Gateway:** API privada, que só responde dentro da VPC.
- **S3:** endpoint de interface, para quem vem da rede da empresa pelo Direct Connect.
## Política no endpoint {4.1.5 4.2.6 4.5.3}
```json
{"Statement": [{"Sid": "SoBucketsDaEmpresa", "Effect": "Allow", "Principal": "*",
  "Action": ["s3:GetObject", "s3:PutObject", "s3:ListBucket"],
  "Resource": ["arn:aws:s3:::loja-lake", "arn:aws:s3:::loja-lake/*"]}]}
```
A política do **endpoint** limita quais operações passam por ele. Neste exemplo, só passam as três ações indicadas no bucket especificado. Confira se ECR e Glue também precisam acessar buckets da AWS. Outro caminho de rede fica fora desse controle.
Na mão contrária, a política do bucket aceita só o endpoint: `Deny` quando `aws:SourceVpce` for diferente do seu. Cuidado para não se trancar do lado de fora, porque o console também será negado.
Um **S3 Access Point** dá um endereço e uma política próprios para cada aplicação. Para permitir a leitura de `ouro/` por um papel através do ponto `relatorios`, a política do ponto pode incluir esta declaração. O bucket também precisa autorizar ou delegar o acesso.
```json
{"Effect": "Allow",
 "Principal": {"AWS": "arn:aws:iam::111122223333:role/analista"},
 "Action": "s3:GetObject",
 "Resource": "arn:aws:s3:us-east-1:111122223333:accesspoint/relatorios/object/ouro/*"}
```
Teste o mesmo objeto pelo ponto e pelo endereço direto do bucket. A política do ponto só vale ao passar por ele.
# Diagnosticar
## O erro diz onde está o problema {4.1.1 3.3.4}
| Erro | Camada | Olhe |
| Tempo esgotado (*timeout*) | Rede | Security group, NACL, rota |
| Conexão recusada | O pacote chegou, ninguém escuta | Porta, serviço parado |
| Nome não encontrado | DNS | `enableDnsSupport`, DNS privado do endpoint |
| `Access Denied`, 403 | Permissão | IAM, política do endpoint, do bucket, KMS |
| Senha inválida | Banco | Segredo, usuário |
O **Reachability Analyzer** testa o caminho entre dois pontos e mostra qual regra bloqueou, sem enviar pacote. Os **VPC Flow Logs** mostram o que aconteceu de verdade, e podem ser gravados em Parquet no S3 para consulta no Athena.
## Baixar o custo de rede {1.2.4 3.3.4}
1. Endpoint **gateway** para S3 e DynamoDB. Não há motivo para não ter.
2. Processar na **mesma região** do dado.
3. Manter job e banco na **mesma zona** quando o volume é alto e a disponibilidade permite: tráfego entre zonas é cobrado.
4. Comprimir e converter **antes** de enviar para fora.
5. Trocar NAT por endpoint de interface quando o destino é um serviço da AWS com muito volume.
# Na hora da prova
## Pegadinhas deste tema
- **Security group não nega.** Para bloquear um IP, use NACL.
- **NACL sem estado:** liberou a entrada na 5432 e esqueceu a saída nas portas altas, a conexão não fecha.
- **Endpoint gateway não atende a rede da empresa.** Para isso, é o de interface.
- **Colocar o banco em sub-rede pública** para o Glue alcançar é sempre errado.
- **Lambda fora de VPC** acessa S3 e DynamoDB sem problema. Não a coloque na VPC sem necessidade.
