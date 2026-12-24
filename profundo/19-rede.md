# Montar
## Peças {4.1.1 4.1.5}
| Peça | Função |
| Sub-rede pública ou privada | A pública tem rota para o internet gateway; a privada, não |
| Security group | Firewall do recurso. **Com estado:** a resposta volta sozinha. Só tem regras de permissão, e pode citar outro grupo |
| NACL | Firewall da sub-rede. **Sem estado:** precisa liberar ida e volta. Aceita negação, útil para bloquear um IP |
| NAT gateway | Deixa a sub-rede privada sair para a internet. Cobra por hora e por GB |
| Endpoint de VPC | Acesso privado a serviços da AWS |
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
Citar **outro grupo** no lugar de um IP é a forma correta dentro da VPC: os IPs mudam, e o grupo continua valendo.
## Com estado e sem estado {4.1.1}
O Glue abre uma conexão com o banco na porta 5432. A resposta volta por uma porta alta, sorteada:
```desenho
lados(("Security group", "store", ft([("Ida", "+5432_liberada", ""), ("Volta", "+automática", "")]) + texto("Lembra que a conversa começou.")), ("NACL, só com a ida", "bad", ft([("Ida", "+5432_liberada", ""), ("Volta", "-bloqueada", "")]) + texto("Falta liberar a volta, nas portas 1024 a 65535.")))
```
## Nomes e entrega {4.1.5}
O **Route 53** resolve nomes por DNS, inclusive em zonas privadas. No domínio raiz, como `loja.com`, não cabe `CNAME`: use um registro **alias**. O **CloudFront** distribui conteúdo HTTP e HTTPS com cache próximo ao usuário. Com um bucket privado atrás dele, use **OAC**: só o CloudFront lê o S3. Para entregar arquivos de parceiros por SFTP, use Transfer Family.
# Endpoints
## Dois tipos de endpoint {4.1.5 1.2.4}
|  | Gateway | Interface (PrivateLink) |
| Serviços | Só S3 e DynamoDB | A maioria dos serviços, inclusive S3 e DynamoDB |
| Como funciona | Rota na tabela de rotas | Interface de rede com IP privado na sub-rede |
| Custo | Sem cobrança adicional | Por hora e por GB |
| Acesso de rede local ou de outra região | Não | Sim |
| Controle | Política do endpoint | Política do endpoint e security group |
**Economia frequente em prova:** job em sub-rede privada que grava muito no S3 passando pelo NAT. Troque por um endpoint de gateway e a cobrança de dados do NAT some.
## Por que o nome do serviço muda de endereço {4.1.5}
O código chama sempre `secretsmanager.us-east-1.amazonaws.com`. Quem decide o caminho é o DNS:
```desenho
lados(("DNS privado desligado", "bad", ft([("Aponta para", "!IP_público", ""), ("Caminho", "!NAT_e_internet", "")])), ("DNS privado ligado", "store", ft([("Aponta para", "+10.0.1.25", ""), ("Caminho", "+endpoint_na_sua_sub-rede", "")])), cap="Com o DNS privado do endpoint de interface, o código não muda.")
```
Se a chamada continua saindo pela internet, confira se o DNS está ligado na VPC e se o security group do endpoint aceita a porta 443 vinda do seu recurso.
## Política no endpoint {4.1.5 4.2.6 4.5.3}
São duas travas, uma em cada ponta:
```desenho
fluxo({"j": (0, 0, "eng", "Job do Glue", "sub-rede privada", "proc"), "e": (1, 0, "rede", "Endpoint", "só buckets da empresa", "gov"), "b": (2, 0, "balde", "Bucket", "só aceita este endpoint", "store")}, ["j>e", "e>b"], "A do endpoint evita que o dado saia para um bucket de fora. A do bucket evita que alguém leia por outro caminho.")
```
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
## Lambda e Redshift dentro da rede {4.1.5 3.3.4}
- **Lambda em VPC** perde a saída para a internet. Para alcançar a internet, precisa de NAT; para a AWS, de endpoints.
- **Enhanced VPC Routing** no Redshift faz `COPY` e `UNLOAD` passarem pela sua VPC. É a resposta para “todo tráfego com o S3 precisa ser privado e controlado”.
- **VPC Flow Logs** registram quem falou com quem e se foi aceito. `REJECT` na porta do banco quer dizer security group ou NACL.
## PrivateLink nos serviços de dados {4.1.5 4.1.2}
- **Redshift:** endpoint gerenciado pelo Redshift, para acesso de outra VPC ou conta.
- **MSK:** conectividade privada para várias VPCs.
- **Glue:** conexão do tipo `NETWORK`, para jobs alcançarem Kafka ou API privada.
- **API Gateway:** API privada, que só responde dentro da VPC.
- **S3:** endpoint de interface, para quem vem da rede da empresa pelo Direct Connect.
# Ligar redes
## Conectar duas VPCs, ou a empresa {4.1.5 1.2.2}
```desenho
fluxo({"a": (0, 0, "rede", "VPC A", "", "n"), "b": (1, 0, "rede", "VPC B", "", "n"), "c": (2, 0, "rede", "VPC C", "", "n")}, ["a>b|peering|2", "b>c|peering|2"], "O peering não é transitivo: A fala com B, B fala com C, mas A não alcança C.")
```
| Opção | Use quando | Limite |
| VPC peering | Duas VPCs | Não é transitivo: A com B e B com C não liga A a C |
| Transit Gateway | Muitas VPCs e redes locais | Cobra por ligação e por GB |
| PrivateLink | Expor **um serviço**, não a rede toda | Mão única, do consumidor para o serviço |
| VPN | Ligação rápida de criar, pela internet, cifrada | Banda e latência variam |
| Direct Connect | Link dedicado, estável, volume alto | Semanas para instalar. Não é cifrado por si só |
“Outra conta precisa consultar nosso serviço, e as faixas de IP se sobrepõem” é **PrivateLink**. Peering não aceita faixas repetidas.
## Liberar por IP {1.1.8 4.1.1}
Quando um parceiro exige IP fixo, saia por um **NAT gateway com Elastic IP** e informe esse endereço. No sentido contrário, libere o IP do parceiro no security group. Para buckets, a condição `aws:SourceIp` vale para acesso pela internet; para tráfego por endpoint, use `aws:SourceVpce`.
# Diagnosticar
## O erro diz onde está o problema {4.1.1 3.3.4}
| Erro | Camada | Olhe |
| Tempo esgotado (**timeout**) | Rede | Security group, NACL, rota |
| Conexão recusada | O pacote chegou, ninguém escuta | Porta, serviço parado |
| Nome não encontrado | DNS | `enableDnsSupport`, DNS privado do endpoint |
| `Access Denied`, 403 | Permissão | IAM, política do endpoint, do bucket, KMS |
| Senha inválida | Banco | Segredo, usuário |
O **Reachability Analyzer** testa o caminho entre dois pontos e mostra qual regra bloqueou, sem enviar pacote. Os **VPC Flow Logs** mostram o que aconteceu de verdade, e podem ser gravados em Parquet no S3 para consulta no Athena.
Um trecho de Flow Logs. Quem foi barrado, e em que porta?
```desenho
grade(["origem", "destino", "porta", "ação"], [["10.0.1.8", "10.0.2.5", "5432", "+ACCEPT"], ["!10.0.3.9", "10.0.2.5", "!5432", "-REJECT"], ["10.0.1.8", "10.0.1.25", "443", "+ACCEPT"]], "O 10.0.3.9 não está no grupo que o banco aceita. A permissão do IAM não tem nada com isso.", True)
```
## Glue não conecta ao banco: ordem de verificação {4.1.1 1.2.2 3.3.6}
1. A conexão do Glue aponta para uma sub-rede com IPs livres e rota até o banco?
2. O grupo do Glue tem uma regra de entrada que libera **todas as portas TCP vindas dele mesmo**? Os componentes do Glue conversam entre si por ela.
3. O grupo do banco aceita a porta vinda do grupo do Glue?
4. Há endpoint para S3, e para o Secrets Manager se a senha estiver lá?
5. A credencial está correta?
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
