from desenho import *
# ---------------------------------------------------------------- 1
tema("fundamentos", "Formatos e partição", "Quase toda decisão da prova sai de três perguntas: onde o dado fica, em que formato e com que urgência precisa ser processado.",
("", "", fluxo({
  "b": (0, 0, "db", "Bancos", "vendas, clientes", "n"), "a": (0, 1, "app", "Aplicações", "eventos", "n"), "q": (0, 2, "arq", "Arquivos", "planilhas, logs", "n"),
  "br": (1, 1, "balde", "Bronze", "como chegou", "store"), "pr": (2, 1, "balde", "Prata", "limpo, sem repetição", "store"), "ou": (3, 1, "balde", "Ouro", "pronto para usar", "store"),
  "bi": (4, .5, "graf", "Painéis", None, "proc"), "ml": (4, 1.5, "ia", "Modelos", None, "proc")},
  ["b>br", "a>br", "q>br", "br>pr", "pr>ou", "ou>bi", "ou>ml"], "O caminho mais comum em um data lake. Cada camada fica no S3 e melhora o dado da anterior.", [("Data lake no S3", ["br", "pr", "ou"], "store")])),
("CSV guarda por linha, Parquet guarda por coluna", "A mesma tabela de três vendas, do jeito que fica no arquivo. Para somar o valor por estado, em laranja está o que precisa ser lido. Os cinco formatos, com exemplos, estão em [Formatos de arquivo](#fundamentos-6).",
 fita([("CSV", "!1 !SP !90 !2 !RJ !40 !3 !SP !70", "lê 9 de 9"), ("Parquet", "~1 ~2 ~3 !SP !RJ !SP !90 !40 !70", "lê 6 de 9")], "No Parquet, os ids ficam juntos e o leitor pula esse trecho inteiro.")),
("O efeito em uma tabela de verdade", "Medi a mesma pergunta em 2 milhões de linhas: quanto SP movimentou em um dia. A resposta é igual nos três casos.",
 barras([("CSV", 152.6, "152,6 MB", "n"), ("Parquet, 3 colunas", 7.2, "7,2 MB", "proc"), ("Parquet, pasta do dia", .5, "0,5 MB", "proc")], "Dados lidos do disco. No Athena, isso é o que você paga.")),
("Três formas de guardar dados para análise", "Compare os três com exemplos em [Lake, warehouse e lakehouse](#fundamentos-17).", quadros([
  ("balde", "store", "Data lake", "S3 com arquivos de qualquer formato. Barato e flexível, mas sem transação: fácil virar bagunça."),
  ("db", "proc", "Data warehouse", "Redshift com tabelas modeladas. Rápido para BI, com regras na entrada. O que pesa na conta é a computação."),
  ("tab", "gov", "Lakehouse", "S3 com Iceberg. O armazenamento do lake com o controle de tabela do warehouse: atualizar, apagar, voltar no tempo.")])),
("Com que urgência?", "", escolha([("Fechamento diário, relatório de ontem", "Lote: Glue, EMR, COPY", "proc"), ("Painel atualizado em minutos", "Microlote: Firehose, Glue Streaming", "move"), ("Bloquear uma fraude agora", "Streaming: Kinesis, Flink", "bad")], ("A situação", "O modo"))),
kw="csv parquet orc avro lake warehouse lakehouse lote streaming idempotencia replay amostragem dag grafo")
# ---------------------------------------------------------------- 2
tema("s3", "Amazon S3", "O S3 guarda objetos em buckets, sem limite de volume. Quase todo serviço de dados da AWS lê e grava nele.",
("", "", fluxo({
  "a": (0, 0, "balde", "Standard", "uso diário", "store"), "b": (1, 0, "balde", "Standard-IA", "uma vez por mês", "store"), "c": (2, 0, "balde", "Glacier Flexible", "uma vez por ano", "store"), "d": (3, 0, "balde", "Deep Archive", "quase nunca", "store"), "e": (4, 0, "nao", "Apaga", "fim do prazo", "bad")},
  ["a>b|30 dias", "b>c|90 dias", "c>d|180 dias", "d>e|7 anos"], "Lifecycle: um log desce de classe conforme envelhece. Quanto mais frio, mais barato guardar e mais caro ler.")),
("Um arquivo chega e o resto acontece sozinho", "O S3 avisa o EventBridge, que entrega o aviso a quem interessa. O que falhar vai para uma fila e ninguém perde nada.",
 fluxo({"s": (0, 1, "balde", "S3", "pasta bronze", "store"), "e": (1, 1, "troca", "EventBridge", "filtra por pasta", "move"), "l": (2, 0, "raio", "Lambda", "valida o arquivo", "proc"), "f": (2, 1, "eng", "Step Functions", "inicia o ETL", "proc"), "n": (2, 2, "sino", "SNS", "avisa a equipe", "move"), "d": (3, 0, "fila", "Fila de falhas", "para ver depois", "bad")},
  ["s>e|novo arquivo", "e>l", "e>f", "e>n", "l>d|falhou|rt"])),
("Quem guarda a chave da criptografia?", "É essa pergunta que separa as opções na prova.", quadros([
  ("balde", "store", "SSE-S3", "O próprio S3 cuida de tudo. É o padrão para objetos novos."),
  ("chave", "gov", "SSE-KMS", "A chave fica no KMS, com permissão e registro de uso. Use para auditar ou compartilhar entre contas."),
  ("user", "n", "SSE-C", "Você manda a chave em cada pedido, e a AWS não a guarda. Vem desligada em bucket novo."),
  ("cad", "move", "Do lado do cliente", "Você cifra antes de enviar. A AWS nunca vê o dado aberto.")], 2)),
("Proteções que se somam", "", quadros([
  ("loop", "store", "Versionamento", "Traz de volta o que foi apagado ou sobrescrito."),
  ("cad", "gov", "Object Lock", "Impede apagar até uma data, por exigência legal."),
  ("globo", "move", "Replicação", "Copia para outra região ou para a mesma. Exige versionamento.")])),
kw="bucket lifecycle glacier kms criptografia versionamento replicacao access point evento prefixo")
# ---------------------------------------------------------------- 3
tema("iceberg", "Iceberg e S3 Tables", "Arquivos Parquet soltos não sabem quais deles formam a tabela. O Iceberg anota isso e dá ao data lake o que só um banco tinha.",
("", "", fluxo({
  "c": (0, .5, "livro", "Catálogo", "aponta para o atual", "gov"), "m": (1, .5, "arq", "Metadados", "schema e versões", "gov"),
  "s1": (2, 0, "rel", "Snapshot 1", "10h", "n"), "s2": (2, 1, "ok", "Snapshot 2", "11h, atual", "proc"),
  "d1": (3, 0, "arq", "dados-1", "parquet", "store"), "d2": (3, 1, "arq", "dados-2", "parquet", "store")},
  ["c>m", "m>s1||t", "m>s2", "s1>d1", "s2>d1", "s2>d2"], "Como uma consulta acha os arquivos. Cada gravação cria um snapshot, e trocar o ponteiro do catálogo é o que torna a mudança instantânea.")),
("Voltar no tempo", "Cada snapshot continua lá até ser limpo. Para ver a tabela como estava, é só pedir o horário.",
 linha([("10:00", "Carga da manhã", "Snapshot 1, com 1.000 pedidos", "store"), ("11:00", "Correção de preços", "Snapshot 2, com UPDATE em 40 pedidos", "store"), ("11:30", "Alguém estranha um número", "Lê o estado das 10:30 e compara", "move")])
 + codigo("sql", "SELECT * FROM lake.pedidos\nFOR TIMESTAMP AS OF TIMESTAMP '2027-01-14 10:30:00 UTC';")),
("Muitos arquivos pequenos viram poucos grandes", "Cada gravação deixa arquivos novos. Com o tempo, abrir arquivo custa mais que ler dado.",
 fita([("Antes", "~4MB ~6MB ~2MB ~5MB ~3MB ~4MB ~7MB ~2MB ~6MB ~5MB", "abre 10"), ("`OPTIMIZE`", "+44MB", "abre 1")], "`OPTIMIZE` junta os arquivos e `VACUUM` apaga snapshots vencidos. No S3 Tables, a AWS faz os dois por você.")),
("Pasta particionada não é Iceberg", "", grade(["", "Pastas estilo Hive", "Iceberg"], [["Achar os arquivos", "Lista pastas no S3", "+Lê os metadados"], ["Atualizar uma linha", "Regrava a partição", "+`UPDATE`, `DELETE`, `MERGE`"], ["Mudar a partição", "Regrava tudo", "+Vale daqui para a frente"], ["Ler durante a gravação", "Pode ver pela metade", "+Sempre vê um estado completo"]])),
kw="snapshot merge acid viagem no tempo optimize vacuum s3 tables particao oculta")
# ---------------------------------------------------------------- 4
tema("dynamodb", "DynamoDB", "Banco de chave e valor que responde em milissegundos em qualquer escala. Em troca, você precisa saber antes como vai buscar.",
("", "", fluxo({
  "p1": (0, 0, "tag", "pedido 101", None, "n"), "p2": (0, 1, "tag", "pedido 102", None, "n"), "p3": (0, 2, "tag", "pedido 103", None, "n"),
  "h": (1, 1, "hash", "Hash", "embaralha a chave", "proc"),
  "a": (2, 0, "db", "Partição A", "1.000 por segundo", "store"), "b": (2, 1, "db", "Partição B", "980 por segundo", "store"), "c": (2, 2, "db", "Partição C", "1.020 por segundo", "store")},
  ["p1>h", "p2>h", "p3>h", "h>a", "h>b", "h>c"], "A chave de partição passa por um hash, que decide onde o item mora. Chave com muitos valores espalha a carga.")),
("Quando a chave é ruim: partição quente", "Com `status` como chave, quase tudo cai em PAGO, no mesmo lugar. Cada partição aceita 1.000 gravações por segundo, e o resto é recusado.",
 barras([("Partição A (PAGO)", 2900, "2.900", "bad"), ("Partição B (ABERTO)", 100, "100", "store"), ("Partição C", 0, "0", "store")], "Gravações por segundo. A tabela tem folga, mas a partição A estoura sozinha.")),
("Buscar por chave é barato, varrer é caro", "A chave de partição agrupa e a de ordenação organiza dentro do grupo. Uma `Query` pelo cliente c-9 em janeiro toca só as linhas em laranja.",
 grade(["cliente (partição)", "criado_em (ordenação)", "valor"], [["~c-7", "~2027-01-03", "~45"], ["~c-7", "~2027-01-21", "~80"], ["~c-9", "~2026-12-30", "~60"], ["!c-9", "!2027-01-05", "!120"], ["!c-9", "!2027-01-17", "!35"], ["~c-12", "~2027-01-09", "~210"]], "Um `Scan` leria as 6 linhas e cobraria por todas, mesmo com filtro.", True)),
("A conta de capacidade", "Itens de 6 KB, com 100 leituras e 50 gravações por segundo.",
 conta([("Leitura: blocos de 4 KB", "6 ÷ 4 → 2", "2 blocos"), ("Leitura forte", "100 × 2 × 1", "200 RCU"), ("Leitura eventual custa metade", "100 × 2 × 0,5", "100 RCU"), ("Gravação: blocos de 1 KB", "50 × 6", "300 WCU")])),
("Reagir a cada mudança", "", fluxo({"t": (0, .5, "db", "Tabela", "pedidos", "store"), "s": (1, 0, "onda", "Streams", "mudanças, por 24 h", "move"), "l": (2, 0, "raio", "Lambda", "reage", "proc"), "n": (3, 0, "sino", "Aviso ao cliente", None, "move"), "e": (1, 1, "balde", "Exporta para S3", "sem pesar na tabela", "store"), "a": (2, 1, "lupa", "Athena", "analisa", "proc")}, ["t>s", "s>l", "l>n", "t>e", "e>a"])),
kw="rcu wcu gsi lsi dax ttl streams throttling particao quente query scan")
# ---------------------------------------------------------------- 5
tema("rds", "RDS, Aurora e outros bancos", "Banco transacional atende a aplicação, linha a linha. Banco analítico varre milhões. A prova quer saber se você reconhece cada caso.",
("", "", fluxo({
  "a": (0, 0, "app", "Aplicação", "lê e grava", "n"), "p": (1, 0, "db", "Principal", "zona A", "store"), "r": (2, 0, "db", "Reserva", "zona B, parada", "n"),
  "b": (0, 1, "graf", "Relatórios", "só leem", "n"), "l": (1, 1, "db", "Réplica de leitura", "com algum atraso", "store")},
  ["a>p", "p>r|síncrona|t", "p>l|assíncrona", "b>l"], "Multi-AZ mantém uma reserva para quando a zona cair. A réplica de leitura divide o trabalho. Uma não substitui a outra.", gy=56)),
("Qual banco para qual dado", "", escolha([("Escala enorme, busca por chave", "DynamoDB", "store"), ("SQL com transação, escala alta", "Aurora", "store"), ("“Compatível com MongoDB”", "DocumentDB", "store"), ("“Compatível com Cassandra”", "Keyspaces", "store"), ("Relações: fraude em rede, recomendação", "Neptune", "store"), ("Cache para acelerar outro banco", "ElastiCache", "move"), ("Memória, mas sem perder dados", "MemoryDB", "move"), ("Somar bilhões de linhas", "Redshift", "proc")], ("Sinal na questão", "Banco"))),
("Centenas de Lambdas, poucas conexões", "Cada execução abriria uma conexão e o banco travaria. O RDS Proxy mantém um conjunto pronto e reaproveita.",
 fluxo({"a": (0, 0, "raio", "Lambda", None, "proc"), "b": (0, 1, "raio", "Lambda", None, "proc"), "c": (0, 2, "raio", "Lambda", None, "proc"), "p": (1, 1, "filtro", "RDS Proxy", "reaproveita conexões", "move"), "d": (2, 1, "db", "RDS", "poucas conexões", "store")}, ["a>p", "b>p", "c>p", "p>d"])),
("Como nasce um deadlock", "", grade(["", "Transação 1", "Transação 2"], [["1", "+trava a linha A", ""], ["2", "", "+trava a linha B"], ["3", "-espera a linha B", ""], ["4", "", "-espera a linha A"]], "Uma espera a outra para sempre, e o banco cancela uma delas. Prevenção: acessar as linhas sempre na mesma ordem e manter a transação curta.")),
kw="multi-az replica aurora neptune documentdb keyspaces elasticache memorydb deadlock proxy")
# ---------------------------------------------------------------- 6
tema("redshift-arquitetura", "Redshift: arquitetura", "Um data warehouse que divide cada consulta entre vários nós. O desempenho depende de duas escolhas suas: como distribuir e como ordenar.",
("", "", fluxo({
  "c": (0, 1, "graf", "Sua consulta", "BI ou editor", "n"), "l": (1, 1, "eng", "Nó líder", "planeja e junta", "proc"),
  "a": (2, 0, "srv", "Nó 1", "parte das linhas", "proc"), "b": (2, 1, "srv", "Nó 2", "parte das linhas", "proc"), "d": (2, 2, "srv", "Nó 3", "parte das linhas", "proc"), "s": (3, 1, "balde", "Armazenamento", "gerenciado, no S3", "store")},
  ["c>l", "l>a", "l>b", "l>d", "a>s", "b>s", "d>s"], "O líder planeja, os nós trabalham ao mesmo tempo e o líder junta o resultado.", [("Computação em paralelo", ["a", "b", "d"], "proc")])),
("Distribuir: onde cada linha mora", "P é um pedido, C é um cliente. Para juntar os dois, o ideal é que já estejam no mesmo nó.", lados(
  ("EVEN: rodízio", "n", ft([("Nó 1", "+P1 +P2 =C2", ""), ("Nó 2", "+P2 +P1 =C1", "")]) + texto("O JOIN precisa mover linhas pela rede.")),
  ("KEY: pelo cliente", "proc", ft([("Nó 1", "+P1 +P1 =C1", ""), ("Nó 2", "+P2 +P2 =C2", "")]) + texto("O JOIN é local. Cuidado com um cliente gigante.")),
  ("ALL: cópia em todos", "store", ft([("Nó 1", "+P1 +P2 =C1 =C2", ""), ("Nó 2", "+P2 +P1 =C1 =C2", "")]) + texto("O JOIN é local. Só para tabela pequena e estável.")))),
("Ordenar: pular blocos inteiros", "O Redshift anota o menor e o maior valor de cada bloco. Com filtro em 15 de janeiro, em laranja estão os blocos que precisam ser lidos.",
 fita([("Sem sort key", "!02–29 !01–30 !05–27 !03–31", "lê 4"), ("Sort key na data", "~01–08 !09–16 ~17–23 ~24–31", "lê 1")], "Cada caixa é um bloco, com o primeiro e o último dia que ele contém.")),
("Qual usar", "", escolha([("JOIN entre duas tabelas enormes", "`DISTKEY` na coluna do JOIN, nas duas", "proc"), ("Dimensão pequena, em muitos JOINs", "`DISTSTYLE ALL`", "store"), ("Consultas sempre filtram por período", "Sort key na data", "move"), ("Um nó em 100%, os outros parados", "Trocar a `DISTKEY`: há skew", "bad")])),
kw="distkey sortkey diststyle zone map slice rpu serverless explain vacuum analyze")
# ---------------------------------------------------------------- 7
tema("redshift-uso", "Redshift: carga e acesso", "Há vários jeitos de levar dado até o Redshift. Metade copia para dentro, metade lê onde o dado já está.",
("", "", fluxo({
  "s": (0, 0, "balde", "S3", "COPY, em lote", "store"), "k": (0, 1, "onda", "Kinesis ou MSK", "streaming, em segundos", "move"), "z": (0, 2, "db", "Aurora, DynamoDB", "zero-ETL", "store"),
  "r": (1, 1, "db", "Redshift", "tabelas e views", "proc"),
  "p": (2, 0, "balde", "S3", "Spectrum", "store"), "f": (2, 1, "db", "RDS e Aurora", "consulta federada", "store"), "d": (2, 2, "db", "Outro Redshift", "data sharing", "proc")},
  ["s>r", "k>r", "z>r", "p>r||t", "f>r||t", "d>r||t"], "Linha cheia: o dado é copiado para dentro. Linha tracejada: o Redshift lê onde ele está.")),
("Vários arquivos carregam em paralelo", "Um único `COPY` distribui os arquivos entre as fatias (slices) dos nós.", lados(
  ("Um arquivo compactado", "bad", ft([("Fatia 1", "!vendas.gz", ""), ("Fatia 2", "~parada", ""), ("Fatia 3", "~parada", ""), ("Fatia 4", "~parada", "")])),
  ("Quatro arquivos", "store", ft([("Fatia 1", "!vendas_1.gz", ""), ("Fatia 2", "!vendas_2.gz", ""), ("Fatia 3", "!vendas_3.gz", ""), ("Fatia 4", "!vendas_4.gz", "")])))),
("Atualizar sem duplicar", "Carregue em uma tabela temporária e use `MERGE`: o que já existe é atualizado, o que é novo entra.", lados(
  ("Chegou", "move", grade(["id", "valor"], [["2", "!95"], ["3", "!40"]], mono=True, solto=True)),
  ("Já existia", "n", grade(["id", "valor"], [["1", "70"], ["2", "80"]], mono=True, solto=True)),
  ("Depois do MERGE", "store", grade(["id", "valor"], [["1", "70"], ["2", "!95"], ["3", "!40"]], mono=True, solto=True)))),
("A mesma tabela, duas visões", "O mascaramento dinâmico muda o que a pessoa vê, não o que está gravado.", lados(
  ("Financeiro", "gov", grade(["cliente", "cpf"], [["Ana", "12345678909"], ["Leo", "98765432100"]], mono=True, solto=True)),
  ("Analista", "n", grade(["cliente", "cpf"], [["Ana", "~*******8909"], ["Leo", "~*******2100"]], mono=True, solto=True)))),
kw="copy unload manifest merge spectrum federada zero-etl data sharing mascaramento rls wlm concurrency scaling data api")
# ---------------------------------------------------------------- 8
_iv = "".join(f'<circle class="gr k-{k}" cx="{x}" cy="{y}" r="{r}"/>' + "".join(f'<circle class="dt k-{k}" cx="{x + a}" cy="{y + b}" r="3.500"/>' for a, b in P) for x, y, r, k, P in [(62, 60, 40, "n", [(-12, -8), (10, -14), (4, 12), (-16, 14)]), (160, 48, 36, "n", [(-10, 4), (9, -8), (10, 14)]), (240, 92, 38, "n", [(-8, -12), (12, 2), (-4, 14)]), (72, 154, 38, "n", [(-12, 4), (8, -10), (6, 14)]), (172, 144, 44, "proc", [(-18, -8), (6, -20), (16, 14), (-8, 16)])]) + '<path class="alvo" d="m166 138 12 12m0-12-12 12"/>' + tx(172, 204, "procura só aqui", 14, "middle")
_hn = "".join(f'<path class="lg" d="M18 {y} H282"/>' + "".join(f'<circle class="dt k-n" cx="{x}" cy="{y}" r="5"/>' for x in X) for y, X in [(40, [50, 170, 262]), (100, [42, 104, 170, 222, 270]), (160, [30, 70, 110, 150, 190, 208, 236, 272])]) + '<path class="fx2" d="M50 40 H170 V100 H222 L208 160"/><circle class="dt k-move" cx="208" cy="160" r="8"/>' + tx(208, 192, "mais próximo", 14, "middle") + tx(18, 26, "poucos pontos", 13, "start", "ns") + tx(18, 182, "todos", 13, "start", "ns")
_em = '<ellipse class="gr k-proc" cx="152" cy="97" rx="148" ry="64"/>' + "".join(f'<circle class="dt k-{k}" cx="{x}" cy="{y}" r="6"/>' + tx(x + 12, y + 5, t, 14) for x, y, t, k in [(60, 66, "como cancelo meu plano?", "move"), (84, 98, "encerramento de assinatura", "proc"), (48, 128, "parar a cobrança mensal", "proc"), (262, 196, "horário da loja", "n"), (286, 226, "receita de bolo", "n")])
tema("vetores", "Vetores e Bedrock", "Um embedding transforma texto em uma lista de números. Conteúdos com sentido parecido ficam próximos, e dá para buscar por significado.",
("", "", fluxo({
  "d": (0, 0, "arq", "Documentos", "no S3", "store"), "c": (1, 0, "tab", "Pedaços", "chunking", "proc"), "e": (2, 0, "ia", "Embeddings", "texto vira vetor", "proc"), "v": (3, .5, "db", "Banco vetorial", "Aurora, OpenSearch", "store"),
  "p": (0, 1, "user", "Pergunta", "do usuário", "n"), "q": (1, 1, "ia", "Embedding", "mesmo modelo", "proc"), "m": (4, .5, "ia", "Modelo", "responde com base nos trechos", "gov")},
  ["d>c", "c>e", "e>v", "p>q", "q>v", "v>m"], "RAG com uma base de conhecimento do Bedrock. Os documentos são preparados uma vez. O caminho da pergunta roda sempre que alguém pergunta.")),
("Perto no mapa, parecido no sentido", "A pergunta não usa nenhuma palavra do documento certo, mas cai ao lado dele.", figura(svg(440, 250, _em, "Frases parecidas ficam próximas"), "Desenho ilustrativo, em duas dimensões. Um vetor de verdade tem centenas ou milhares de números.")),
("Dois jeitos de procurar rápido", "Comparar com todos os vetores seria lento. Os índices encurtam o caminho e aceitam errar um pouco.", lados(
  ("IVF: listas por região", "n", svg(300, 214, _iv, "IVF") + texto("Leve e rápido de criar. Perde qualidade quando chegam dados novos.")),
  ("HNSW: grafo em camadas", "proc", svg(300, 214, _hn, "HNSW") + texto("Melhor busca e aceita inclusões. Gasta mais memória.")))),
("Modelo como etapa do ETL", "Texto livre entra, colunas saem. Para milhões de linhas, use a inferência em lote do Bedrock.", grade(["reclamacao", "tema", "urgencia"], [["Cobraram duas vezes o mesmo boleto", "+cobrança", "+5"], ["Queria trocar o endereço de entrega", "+cadastro", "+2"], ["O app fecha quando abro o extrato", "+aplicativo", "+4"]], "Exemplo ilustrativo. Valide a resposta antes de gravar e retire dados pessoais antes de enviar.")),
kw="embedding rag hnsw ivf pgvector opensearch knowledge base chunking kendra amazon q")
