from desenho import *
# ---------------------------------------------------------------- 18
tema("seguranca", "Segurança: IAM, KMS e segredos", "Três assuntos que sempre voltam: quem pode fazer o quê, quem guarda a chave e como esconder dado pessoal.",
("", "", fluxo({
  "a": (0, 0, "nao", "Há um Deny?", "em qualquer política", "gov"), "b": (1, 0, "globo", "A empresa deixa?", "SCP da conta", "gov"), "c": (2, 0, "chave", "Há um Allow?", "na pessoa ou no recurso", "gov"), "d": (3, 0, "ok", "Permitido", None, "store"),
  "x": (0, 1, "cad", "Negado", None, "bad"), "y": (1, 1, "cad", "Negado", None, "bad"), "z": (2, 1, "cad", "Negado", None, "bad")},
  ["a>b|não", "b>c|sim", "c>d|sim", "a>x|sim|r", "b>y|não|r", "c>z|não|r"], "Como o IAM decide. Uma negação explícita vence qualquer permissão, e sem um Allow a resposta é não.", gy=50)),
("Envelope: a chave que protege a chave", "O KMS não cifra o arquivo grande. Ele entrega uma chave em duas cópias: uma aberta, para usar agora, e uma cifrada, para guardar junto.",
 fluxo({"k": (0, .5, "cad", "AWS KMS", "a chave mestra não sai daqui", "gov"), "a": (1, 0, "chave", "Chave aberta", "só na memória", "bad"), "f": (2, 0, "eng", "Cifra o arquivo", "e apaga a chave", "proc"), "c": (1, 1, "cad", "Chave cifrada", "pode ser guardada", "gov"), "o": (3, .5, "balde", "Objeto no S3", "arquivo e chave, cifrados", "store")}, ["k>a", "k>c", "a>f", "f>o", "c>o"], "Para ler, o S3 manda a chave cifrada ao KMS, que devolve a aberta. Por isso quem lê precisa de `kms:Decrypt`.")),
("Ler um arquivo cifrado de outra conta", "Precisa de três permissões. Falta uma, e o erro é o mesmo `AccessDenied`.",
 fluxo({"p": (0, .5, "user", "Papel do job", "tem as duas ações no IAM", "n"), "k": (1, 0, "chave", "Política da chave", "permite a conta B", "gov"), "b": (1, 1, "balde", "Política do bucket", "permite a conta B", "store"), "o": (2, .5, "arq", "Arquivo", "SSE-KMS", "store")}, ["p>k|Decrypt", "p>b|GetObject", "k>o", "b>o"], "A chave precisa ser gerenciada por você. A `aws/s3` não pode ser compartilhada.", [("Conta B", ["p"], "n"), ("Conta A", ["k", "b", "o"], "gov")])),
("Cinco jeitos de esconder um dado pessoal", "", grade(["Técnica", "Antes", "Depois", "Dá para voltar?"], [["Mascarar", "12345678909", "+*******8909", "o original continua lá"], ["Tokenizar", "12345678909", "+tok_8f3a21", "sim, com a tabela"], ["Hash com sal", "12345678909", "+a94f…e07c", "na prática, não"], ["Anonimizar", "34 anos, Moema", "+30 a 39, zona sul", "não"], ["Criptografar", "12345678909", "+AQICAHg7…", "sim, com a chave"]], "Valores ilustrativos. O Macie acha o dado pessoal; o Lake Formation restringe; o Glue mascara no caminho.")),
("Onde guardar a senha", "", escolha([("Senha de banco que troca sozinha", "Secrets Manager", "gov"), ("Configuração e valores simples", "Parameter Store", "gov"), ("Chave de acesso dentro do código", "Nunca: use um papel IAM", "bad")])),
kw="iam role policy scp boundary kms envelope secrets manager parameter store macie mascaramento tokenizacao")
# ---------------------------------------------------------------- 19
tema("rede", "Rede", "A prova cobra pouco de rede, e quase sempre a mesma cena: um serviço precisa alcançar um banco privado sem passar pela internet.",
("", "", fluxo({
  "g": (0, 1, "eng", "Job do Glue", "grupo glue-sg", "proc"), "a": (1, 0, "rede", "Endpoint de gateway", "sem custo", "move"), "b": (1, 1, "rede", "Endpoint de interface", "por hora e por GB", "move"), "d": (1, 2, "db", "RDS", "porta 5432", "store"),
  "s": (2, 0, "balde", "S3", None, "store"), "m": (2, 1, "chave", "Secrets Manager", "a senha do banco", "gov")},
  ["g>a", "g>b", "g>d|JDBC", "a>s", "b>m"], "O job lê o banco, pega a senha e grava no S3 sem sair para a internet.", [("Sub-rede privada da sua VPC", ["g", "a", "b", "d"], "gov")])),
("O erro de conexão mais comum", "Os workers do Glue conversam entre si. Sem uma regra que aceite o próprio grupo, o job não inicia.",
 grade(["Grupo", "Porta de entrada", "Vindo de"], [["glue-sg", "todas, TCP", "+glue-sg (ele mesmo)"], ["rds-sg", "5432", "+glue-sg"]], "Duas regras resolvem quase toda questão de “Glue não conecta ao RDS”.")),
("Por que o NAT pesa na conta", "O job em sub-rede privada grava muito no S3. Pelo NAT, cada GB é cobrado. Pelo endpoint de gateway, não.",
 fluxo({"g": (0, .5, "eng", "Job do Glue", None, "proc"), "n": (1, 0, "globo", "NAT gateway", "paga por GB", "bad"), "e": (1, 1, "rede", "Endpoint de gateway", "sem cobrança extra", "store"), "s": (2, .5, "balde", "S3", None, "store")}, ["g>n||r", "g>e", "n>s||r", "e>s"])),
("Gateway ou interface?", "", grade(["", "Gateway", "Interface"], [["Serve para", "+Só S3 e DynamoDB", "A maioria dos serviços"], ["Custo", "+Sem cobrança extra", "Por hora e por GB"], ["Acesso da rede da empresa", "Não", "+Sim"], ["Como funciona", "Rota na tabela de rotas", "IP privado na sub-rede"]])),
("Duas portarias", "", quadros([("esc", "gov", "Security group", "Fica no recurso. Lembra da conversa, então a resposta volta sozinha. Só tem regra de permitir."), ("filtro", "gov", "NACL", "Fica na sub-rede. Não lembra de nada: libere ida e volta. Aceita negar, útil para bloquear um IP.")], 2)),
kw="vpc subnet security group nacl nat endpoint privatelink gateway interface jdbc")
# ---------------------------------------------------------------- 20
tema("logs", "Monitoramento e auditoria", "Três perguntas, três serviços. Reconhecer a pergunta resolve a maior parte das questões.",
("", "", fluxo({
  "e": (0, 1, "alerta", "Algo aconteceu", "na sua conta", "n"), "w": (1, 0, "graf", "CloudWatch", "está saudável?", "proc"), "t": (1, 1, "user", "CloudTrail", "quem fez isso?", "move"), "c": (1, 2, "rel", "AWS Config", "como estava antes?", "gov"),
  "a": (2, 0, "sino", "Alarme", "avisa por SNS", "proc"), "q": (2, 1, "lupa", "Trilha no S3", "consulta no Athena", "store"), "r": (2, 2, "eng", "Correção", "automática, se quiser", "gov")},
  ["e>w", "e>t", "e>c", "w>a", "t>q", "c>r"], "CloudWatch mede, CloudTrail identifica e Config lembra.")),
("Da palavra ERROR ao seu celular", "", fluxo({"l": (0, 0, "arq", "Log do job", "ERROR: timeout", "n"), "f": (1, 0, "filtro", "Filtro de métrica", "conta os ERROR", "proc"), "a": (2, 0, "graf", "Alarme", "mais de 3 em 5 min", "proc"), "s": (3, 0, "sino", "SNS", "e-mail ou SMS", "move")}, ["l>f", "f>a", "a>s"], "Por padrão, os logs nunca vencem. Defina a retenção ou a conta só cresce.")),
("Quem apagou a tabela?", "Com a trilha no S3, o Athena responde.", grade(["hora", "quem", "ação", "ip"], [["~09:12", "~role/glue-etl", "~GetTable", "~10.0.1.8"], ["!14:03", "!user/leo", "!DeleteTable", "!203.0.113.7"], ["~14:20", "~role/athena", "~GetTable", "~10.0.1.9"]], "Dados ilustrativos. A leitura de objetos do S3 não aparece por padrão: é preciso ligar os eventos de dados.", True)),
("O bucket que ficou público por três minutos", "", linha([("09:00", "Privado", "Config registra o estado", "store"), ("14:10", "Alguém abre o bucket", "CloudTrail registra quem", "bad"), ("14:12", "A regra acusa", "“Bucket não pode ser público”", "gov"), ("14:13", "Volta a privado", "Correção automática", "store")], "O Config percebe e corrige, mas não impede. Quem impede é o IAM ou a SCP.")),
("Onde procurar no log", "", escolha([("Investigar agora, log no CloudWatch", "Logs Insights", "proc"), ("Consulta eventual em log antigo, no S3", "Athena", "store"), ("Busca por texto e painel ao vivo", "OpenSearch", "store"), ("Terabytes por dia", "EMR", "proc")], ("A situação", "Ferramenta"))),
kw="cloudwatch cloudtrail config alarme metrica log insights x-ray auditoria retencao")
# ---------------------------------------------------------------- 21
tema("api-iac", "APIs, IaC e CI/CD", "Como entregar dado para outros sistemas e como colocar pipeline em produção sem clicar no console.",
("", "", fluxo({
  "g": (0, 0, "git", "Git", "seu commit", "n"), "b": (1, 0, "eng", "CodeBuild", "testa e empacota", "proc"), "h": (2, 0, "nuvem", "Homologação", "CloudFormation", "gov"), "a": (3, 0, "user", "Aprovação", "manual", "n"), "p": (4, 0, "nuvem", "Produção", "mesmo modelo", "store")},
  ["g>b", "b>h", "h>a", "a>p", "h>g|falhou: corrige e tenta de novo|ur"], "CodePipeline liga as etapas. O que sobe em produção é exatamente o que passou em homologação.")),
("Um arquivo descreve tudo", "SAM e CDK são jeitos mais curtos de escrever. No fim, os dois viram CloudFormation.",
 fluxo({"s": (0, 0, "arq", "SAM", "YAML curto, serverless", "gov"), "c": (0, 1, "cod", "CDK", "Python, TypeScript", "gov"), "f": (1, .5, "nuvem", "CloudFormation", "cria ou desfaz tudo", "gov"), "h": (2, 0, "caixa", "Homologação", "Lambda, bucket, fila", "n"), "p": (2, 1, "caixa", "Produção", "Lambda, bucket, fila", "store")}, ["s>f", "c>f", "f>h", "f>p"])),
("Consulta curta e consulta longa", "O API Gateway espera 29 segundos por padrão. Se a consulta demora mais, responda com um número de pedido.",
 fluxo({"a": (0, .5, "app", "Aplicação", None, "n"), "g": (1, .5, "filtro", "API Gateway", "autentica e limita", "move"), "x": (2, 0, "raio", "Lambda", "busca e responde", "proc"), "d": (3, 0, "db", "DynamoDB", "milissegundos", "store"), "y": (2, 1, "raio", "Lambda", "inicia e devolve o id", "proc"), "t": (3, 1, "lupa", "Athena", "minutos", "store")}, ["a>g||2", "g>x", "x>d", "g>y", "y>t"], "Na consulta longa, a aplicação volta depois com o id para buscar o resultado.")),
("Ler a API dos outros", "Três cuidados resolvem quase tudo.", quadros([("livro", "proc", "Veio em páginas", "Siga o link da próxima página até acabar."), ("loop", "move", "Erro 429", "Você pediu rápido demais. Espere 1, 2, 4 segundos, com um pouco de acaso."), ("cad", "gov", "Token de acesso", "Leia do Secrets Manager. Nunca escreva no código.")])),
("Sinais na questão", "", escolha([("Lambda, API e tabela com pouco código", "SAM", "gov"), ("Definir infraestrutura em Python", "CDK", "gov"), ("O mesmo em 12 contas", "StackSets", "gov"), ("Alguém mudou à mão. Como achar?", "Detecção de drift", "bad")])),
kw="cloudformation sam cdk codepipeline codebuild codedeploy api gateway stacksets drift teste paginacao")
# ---------------------------------------------------------------- 22
tema("governanca", "Governança e catálogo", "Que dado existe, quem é o dono, posso confiar e como peço acesso? É isso que um catálogo de negócio responde.",
("", "", fluxo({
  "v": (0, 0, "tab", "Projeto Vendas", "dono da tabela", "store"), "c": (1, 0, "livro", "SageMaker Catalog", "busca e glossário", "gov"), "m": (2, 0, "user", "Projeto Marketing", "quer usar", "n"),
  "a": (1, 1, "ok", "Dono aprova", "a assinatura", "move"), "q": (2, 1, "lupa", "Consulta", "Athena ou Redshift", "proc")},
  ["v>c|publica", "m>c|encontra", "c>a|pede acesso", "a>q|libera"], "Encontrar não é ler. O acesso só existe depois que o dono aprova.", gy=56)),
("Dois catálogos, duas perguntas", "", lados(
  ("Glue Data Catalog: o técnico", "proc", grade(["pedidos", ""], [["id", "bigint"], ["valor", "decimal(12,2)"], ["local", "s3://lake/prata/…"]], mono=True, solto=True) + texto("Quem lê é o Athena, o Glue, o EMR.")),
  ("SageMaker Catalog: o de negócio", "gov", grade(["Pedidos confirmados", ""], [["Dono", "Time de Vendas"], ["Significado", "Só pagos, sem cancelados"], ["Qualidade", "+98%"]], solto=True) + texto("Quem lê são pessoas.")))),
("Linhagem: o que quebra se eu mudar isto?", "Alguém quer renomear uma coluna na bronze. A linhagem mostra tudo o que depende dela.",
 fluxo({"b": (0, .5, "tab", "bronze.pedidos", "coluna vl_total", "bad"), "p": (1, .5, "tab", "prata.pedidos", "valor", "move"), "r": (2, 0, "tab", "ouro.receita", "soma por dia", "move"), "t": (2, 1, "tab", "ouro.ticket", "média por cliente", "move"), "d": (3, 0, "graf", "Painel da diretoria", None, "move")}, ["b>p||r", "p>r||r", "p>t||r", "r>d||r"])),
("O dado não pode sair do Brasil", "Uma SCP limita as ações dos administradores nas contas-membro. Confira também o destino das cópias.",
 fluxo({"u": (0, .5, "user", "Papel IAM", "conta-membro", "n"), "s": (1, .5, "esc", "SCP de região", "só sa-east-1", "gov"), "o": (2, 0, "ok", "São Paulo", "avaliar IAM", "store"), "x": (2, 1, "nao", "Outra região", "negado", "bad")}, ["u>s", "s>o", "s>x||r"], "Feche também as portas laterais: replicação entre regiões, cópia de snapshot e destino dos backups.")),
kw="sagemaker catalog datazone dominio projeto linhagem lineage data mesh soberania scp regiao clean rooms data exchange")
# ---------------------------------------------------------------- 23
tema("sql", "SQL que cai na prova", "Função de janela, deduplicação e pivot respondem por quase tudo. Todos os resultados abaixo são de consultas que executei.",
("", "", grade(["dia", "valor", "media_3d", "acumulado"], [["01/01", "100", "100,00", "100"], ["02/01", "!140", "120,00", "240"], ["03/01", "!120", "120,00", "360"], ["04/01", "!200", "+153,33", "560"]], "Média móvel de 3 dias. Em laranja, a janela que a última linha enxerga: (140 + 120 + 200) ÷ 3.", True)
 + codigo("sql", "AVG(valor) OVER (PARTITION BY loja ORDER BY dia\n                 ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS media_3d")),
("GROUP BY junta, OVER não", "Os dois somam por loja. Um devolve uma linha por loja. O outro mantém cada venda e põe o total ao lado.", lados(
  ("GROUP BY loja", "n", grade(["loja", "total"], [["loja_a", "+560"], ["loja_b", "+340"]], mono=True, solto=True)),
  ("SUM() OVER (PARTITION BY loja)", "proc", grade(["loja", "valor", "total"], [["loja_a", "100", "+560"], ["loja_a", "140", "+560"], ["loja_b", "80", "+340"], ["loja_b", "60", "+340"]], "", True, True)))),
("Ficar só com o registro mais recente", "`ROW_NUMBER` numera dentro de cada cliente, do mais novo para o mais velho. Depois, é só pegar o número 1.",
 grade(["cliente_id", "uf", "atualizado_em", "rn"], [["+10", "+RJ", "+05/01 09:30", "+1"], ["~10", "~SP", "~01/01 08:00", "~2"], ["+11", "+MG", "+02/01 10:00", "+1"], ["+12", "+BA", "+03/01 11:00", "+1"], ["~12", "~BA", "~03/01 11:00", "~2"]], "`DISTINCT` só resolveria o cliente 12, que tem duas linhas idênticas.", True)),
("Comparar com a linha de cima", "", grade(["dia", "valor", "LAG(valor)", "variação"], [["01/01", "100", "~NULL", "~NULL"], ["02/01", "140", "100", "+40"], ["03/01", "120", "140", "--20"], ["04/01", "200", "120", "+80"]], "", True)),
("Linhas viram colunas", "", lados(
  ("Como está", "n", grade(["dia", "loja", "valor"], [["01/01", "a", "100"], ["01/01", "b", "80"], ["02/01", "a", "140"], ["02/01", "b", "60"]], mono=True, solto=True)),
  ("Depois do pivot", "proc", grade(["dia", "loja_a", "loja_b"], [["01/01", "+100", "+80"], ["02/01", "+140", "+60"]], mono=True, solto=True)), cap="`SUM(CASE WHEN loja = 'a' THEN valor END)` funciona em qualquer motor.")),
("Empates: três funções, três respostas", "", grade(["nota", "ROW_NUMBER", "RANK", "DENSE_RANK"], [["90", "1", "1", "1"], ["80", "2", "2", "2"], ["80", "!3", "2", "2"], ["70", "4", "!4", "!3"]], "", True)),
kw="window over partition row_number rank dense_rank lag pivot rollup dedup media movel cte qualify")
# ---------------------------------------------------------------- 24
_x = '<path class="lg" d="M30 190 H330"/><path class="ln k-n" d="M30 90 H330"/><path class="ln k-proc" d="M30 190 L330 40"/><path class="lg tr" d="M230 90 V190"/><circle class="dt k-move" cx="230" cy="90" r="6"/>' + tx(222, 78, "empate: 67%", 14, "end") + tx(338, 94, "provisionado", 14) + tx(338, 44, "serverless", 14) + "".join(tx(30 + i * 75, 210, f"{i * 25}%", 12, "middle", "ns") for i in range(5)) + tx(180, 232, "parte do mês em uso", 13, "middle", "ns") + tx(30, 30, "custo", 13, "start", "ns")
tema("diagnostico", "Qualidade e diagnóstico", "Muitas questões contam um problema e pedem o conserto. Use sempre a mesma sequência.",
("", "", fluxo({
  "a": (0, 0, "alerta", "O sintoma", "o que a questão conta", "bad"), "b": (1, 0, "lupa", "Que etapa?", "ingestão, ETL, consulta", "proc"), "c": (2, 0, "filtro", "Que recurso acabou?", "memória, vazão, conexão", "gov"), "d": (3, 0, "ok", "O conserto", "dentro do critério pedido", "store"),
  "e": (0, 1, "rel", "“Job atrasa 4 horas”", "um executor não acaba", "n"), "f": (1, 1, "eng", "Transformação", "JOIN no Glue", "n"), "g": (2, 1, "srv", "Um executor", "recebeu 70% das linhas", "n"), "h": (3, 1, "troca", "Tratar o skew", "broadcast ou sal", "n")},
  ["a>b", "b>c", "c>d", "e>f", "f>g", "g>h"], "Colorido, o método. Em cinza, um exemplo.")),
("Cinco defeitos na mesma tabela", "Cada célula vermelha é um tipo de problema, e cada tipo tem uma regra no Glue Data Quality.",
 grade(["id", "email", "uf", "valor", "atualizado"], [["1", "ana@x.com", "SP", "90", "hoje"], ["-1", "leo@x.com", "RJ", "40", "hoje"], ["3", "-NULL", "MG", "70", "hoje"], ["4", "bia@x.com", "-Xx", "55", "hoje"], ["5", "eva@x.com", "BA", "--12", "hoje"], ["6", "rui@x.com", "PR", "80", "-há 9 dias"]], "Na ordem: repetido (`IsUnique`), vazio (`IsComplete`), fora do formato (`matches`), fora da faixa (`>= 0`) e atrasado (`DataFreshness`).", True)),
("Se você vê isto, suspeite disto", "", escolha([("`OutOfMemory` no driver do Glue", "Milhões de arquivos pequenos", "bad"), ("Um executor muito mais lento", "Skew: uma chave concentra tudo", "bad"), ("Athena devolve zero linhas", "Partição não registrada", "bad"), ("Consumidor do Kinesis atrasado", "Poucos shards ou lote com erro", "bad"), ("`AccessDenied` com IAM correto", "KMS, Lake Formation ou SCP", "bad"), ("S3 responde 503 SlowDown", "Muitos pedidos no mesmo prefixo", "bad")], ("Sintoma", "Causa provável"))),
("Provisionado ou serverless?", "O provisionado custa o mesmo parado ou ocupado. O serverless só cobra o uso, mas a hora é mais cara.", figura(svg(440, 240, _x, "Custo por uso do mês"), "Exemplo em que a hora serverless custa 1,5 vez a provisionada. O empate é 1 ÷ 1,5 = 67% do mês em uso.")),
kw="skew oom completude unicidade validade freshness throttling slowdown serverless provisionado custo")
