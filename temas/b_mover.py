from desenho import *
# ---------------------------------------------------------------- 9
tema("migracao", "Migração e transferência", "A resposta certa depende de onde o dado está hoje: em um banco, em um servidor de arquivos, com um parceiro ou em um aplicativo.",
("", "", fluxo({
  "o": (0, .5, "db", "Banco de origem", "Oracle, no local", "n"),
  "f": (1, 0, "caixa", "Carga completa", "copia o que existe", "move"), "c": (1, 1, "loop", "CDC", "segue o log de mudanças", "move"),
  "d": (2, .5, "db", "Destino", "Aurora, S3, Redshift", "store")},
  ["o>f|tabelas", "o>c|log", "f>d|primeiro", "c>d|depois"], "AWS DMS com carga completa mais CDC. A aplicação continua no ar, e a virada leva minutos.", [("Instância de replicação do DMS", ["f", "c"], "move")])),
("De onde vem, com que serviço vai", "", escolha([("Banco de dados, com a aplicação no ar", "DMS com CDC", "move"), ("Bancos diferentes: Oracle para PostgreSQL", "Schema Conversion e DMS", "move"), ("Arquivos em servidor local", "DataSync", "move"), ("Parceiro que só sabe usar SFTP", "Transfer Family", "move"), ("Salesforce, Zendesk e outros SaaS", "AppFlow", "move"), ("Dados prontos de terceiros", "Data Exchange", "gov")], ("Onde o dado está", "Serviço"))),
("O que o CDC entrega, e o que você faz com ele", "No S3, o DMS grava cada mudança com uma letra: I inclui, U altera, D apaga. Depois um `MERGE` aplica tudo na tabela final.", lados(
  ("Mudanças que chegaram", "move", grade(["Op", "id", "nome", "uf"], [["+I", "1", "Ana", "SP"], ["+I", "2", "Leo", "RJ"], ["!U", "1", "Ana", "!MG"], ["-D", "2", "~Leo", "~RJ"]], mono=True, solto=True)),
  ("Tabela final", "store", grade(["id", "nome", "uf"], [["1", "Ana", "!MG"]], mono=True, solto=True) + texto("Ana mudou de estado. Leo foi apagado.")))),
("Quando a rede não dá conta", "São 100 TB por um link de 1 Gbps, usado a 80%.", conta([("Tamanho em gigabits", "100 × 8.000", "800.000 Gb"), ("Velocidade real", "1 × 0,8", "0,8 Gbps"), ("Tempo", "800.000 ÷ 0,8", "1 milhão de segundos"), ("Em dias", "1.000.000 ÷ 86.400", "11,6 dias")], "Se o prazo é uma semana, pense em Direct Connect ou envio físico.")),
kw="dms cdc datasync transfer family sftp appflow snow schema conversion sct data exchange")
# ---------------------------------------------------------------- 10
tema("lambda", "Lambda, Batch e containers", "A Lambda roda uma função quando algo acontece. Sem servidor para cuidar, paga pelo tempo de execução. É ótima para tarefas curtas.",
("", "", fluxo({
  "s": (0, 0, "balde", "S3", "arquivo novo", "store"), "a": (0, 1, "app", "API Gateway", "um pedido", "move"), "q": (0, 2, "fila", "SQS ou Kinesis", "um lote", "move"),
  "l": (1, 1, "raio", "Lambda", "sua função", "proc"), "d": (2, .5, "db", "S3 ou DynamoDB", "resultado", "store"), "x": (2, 1.5, "alerta", "Fila de falhas", "o que deu errado", "bad")},
  ["s>l", "a>l", "q>l", "l>d", "l>x|falhou|rt"], "Três formas de acionar a mesma função. O que falha de novo e de novo vai para uma fila, e não se perde.")),
("Cabe na Lambda?", "Se a tarefa passa de um destes limites, pense em Glue, Batch, ECS ou EMR.", quadros([
  ("rel", "proc", "30 minutos", "Tempo máximo desde novembro de 2026. Antes eram 15, e muito simulado ainda usa 15."),
  ("srv", "proc", "10 GB de memória", "Mais memória também dá mais CPU."),
  ("caixa", "proc", "250 MB de pacote", "Com bibliotecas maiores, use imagem de container, de até 10 GB."),
  ("carta", "proc", "6 MB de resposta", "Passou disso, grave no S3 e devolva o endereço.")], 2)),
("Concorrência: quantas rodam ao mesmo tempo", "A conta tem 1.000 execuções por região. Reservar separa uma fatia e também limita aquela função.",
 seg([(300, "Pagamentos, reservadas", "proc"), (200, "ETL, reservadas", "move"), (500, "livres para as outras", "n")], "A 201ª execução do ETL é recusada, mesmo com espaço livre na conta.") +
 conta([("Pedidos por segundo × duração", "200 × 0,5 s", "100 ao mesmo tempo")])),
("Quando não é Lambda", "", escolha([("Job em container, de horas, que pode parar", "AWS Batch com Spot", "proc"), ("Container sem cuidar de servidor", "Fargate", "proc"), ("A empresa já usa Kubernetes", "EKS", "proc"), ("ETL de muitos GB com Spark", "Glue", "proc")])),
kw="concorrencia reservada provisionada dlq batch ecs eks fargate ecr layer efs timeout")
# ---------------------------------------------------------------- 11
tema("glue", "AWS Glue", "Serviço sem servidor para integrar dados. Aparece em quase todo o guia da prova porque são várias peças com o mesmo nome.",
("", "", fluxo({
  "b": (0, .5, "balde", "Bronze", "CSV no S3", "store"), "c": (1, 0, "lupa", "Crawler", "descobre as colunas", "proc"), "k": (2, 0, "livro", "Data Catalog", "guarda o schema", "gov"), "a": (3, 0, "graf", "Athena e outros", "consultam", "proc"),
  "j": (1, 1, "eng", "Job de ETL", "transforma, em Spark", "proc"), "q": (2, 1, "ok", "Data Quality", "confere as regras", "gov"), "p": (3, 1, "balde", "Prata", "Parquet", "store")},
  ["b>c", "c>k", "k>a", "b>j", "j>q", "q>p"], "O crawler leva ao catálogo a descrição do dado: que colunas existem e onde. O job leva o dado em si.")),
("Bookmark: o job lembra onde parou", "Três execuções, um arquivo novo por dia. Em laranja, o que cada uma lê.", lados(
  ("Sem bookmark", "bad", ft([("1ª", "!dia_1", ""), ("2ª", "!dia_1 !dia_2", ""), ("3ª", "!dia_1 !dia_2 !dia_3", "")]) + texto("Relê tudo, custa mais e pode duplicar.")),
  ("Com bookmark", "store", ft([("1ª", "!dia_1", ""), ("2ª", "~dia_1 !dia_2", ""), ("3ª", "~dia_1 ~dia_2 !dia_3", "")]) + texto("Exige `transformation_ctx` e `job.commit()`.")))),
("Dado ruim não passa", "As regras rodam dentro do job, antes de gravar. O mais comum é separar as linhas ruins e seguir com as boas.",
 fluxo({"l": (0, .5, "tab", "Lote do dia", "1.000 linhas", "n"), "r": (1, .5, "filtro", "Regras", "id único, valor ≥ 0", "gov"), "p": (2, 0, "balde", "Prata", "980 linhas", "store"), "q": (2, 1, "alerta", "Quarentena", "20 linhas", "bad"), "s": (3, 1, "sino", "Aviso", "para alguém olhar", "move")}, ["l>r", "r>p|boas", "r>q|ruins|r", "q>s"])
 + codigo("text", 'Rules = [ IsComplete "pedido_id", IsUnique "pedido_id", ColumnValues "valor" >= 0 ]')),
("Quanto custa um job", "São 10 workers `G.1X` por 15 minutos.", conta([("DPUs", "10 × 1", "10 DPU"), ("Tempo", "15 min", "0,25 h"), ("Consumo", "10 × 0,25", "2,5 DPU-hora"), ("Custo", "2,5 × US$ 0,44", "US$ 1,10")], "US$ 0,44 é preço de referência; confira a sua região. Sem pressa, a execução Flex custa menos.")),
kw="crawler catalogo bookmark dpu flex dynamicframe dqdl databrew data quality findmatches particao")
# ---------------------------------------------------------------- 12
tema("athena", "Amazon Athena", "SQL direto nos arquivos do S3, sem cluster. Você paga pelo dado lido, então quase toda questão de custo tem a mesma resposta: ler menos.",
("", "", fluxo({
  "u": (0, 1, "user", "Sua consulta", "data = 15/01", "n"), "c": (1, 0, "livro", "Catálogo", "tabelas e pastas", "gov"), "a": (1, 1, "lupa", "Athena", "motor Trino", "proc"),
  "x": (2, 0, "pasta", "data=2027-01-14", "ignorada", "n"), "y": (2, 1, "pasta", "data=2027-01-15", "lê 2 colunas", "move"), "z": (2, 2, "pasta", "data=2027-01-16", "ignorada", "n")},
  ["u>a", "a>c|onde?|2", "a>y|lê"], "O catálogo diz que só uma pasta serve. As outras nem são abertas.", [("S3: uma pasta por dia", ["x", "y", "z"], "store")], gy=50)),
("A mesma tabela, três contas", "Mil consultas por mês em uma tabela que teria 1 TB em CSV, a US$ 5 por TB.",
 barras([("CSV", 5000, "US$ 5.000", "bad"), ("Parquet", 236, "US$ 236", "proc"), ("Parquet, pasta por dia", 15, "US$ 15", "store")], "Usa as proporções que medi em uma tabela de teste. O número muda com a sua tabela; a ordem de grandeza, não tanto.")),
("Milhares de pastas: deixe o Athena calcular", "", lados(
  ("Com o catálogo", "n", ft([("Pergunta", "quais_pastas_existem?", ""), ("Espera", "~2026-01-01 ~2026-01-02 ~…", "")]) + texto("Com dezenas de milhares de partições, só a lista já demora.")),
  ("Com projeção", "store", ft([("Regra", "+de_2026-01-01_até_hoje", ""), ("Calcula", "!2027-01-15", "")]) + texto("O caminho sai da regra, sem perguntar nada. Sempre filtre pela data.")))),
("Segurar o gasto de cada equipe", "", fluxo({"a": (0, 0, "user", "Marketing", None, "n"), "b": (0, 1, "user", "Finanças", None, "n"), "g": (1, 0, "filtro", "Workgroup", "até 100 GB por consulta", "gov"), "h": (1, 1, "filtro", "Workgroup", "até 1 TB por consulta", "gov"), "t": (2, .5, "lupa", "Athena", "cancela o que passar", "proc")}, ["a>g", "b>h", "g>t", "h>t"])),
kw="trino particao projecao ctas workgroup custo view unload federada parquet")
# ---------------------------------------------------------------- 13
tema("lake-formation", "Lake Formation", "Permissões do data lake em um lugar só. Você concede SELECT em tabela, coluna ou linha, como em um banco de dados.",
("", "", fluxo({
  "u": (0, 0, "user", "Analista", "papel IAM", "n"), "a": (1, 0, "lupa", "Athena", "ou Glue, EMR, Spectrum", "proc"), "l": (2, 0, "esc", "Lake Formation", "confere a permissão", "gov"), "s": (3, 0, "balde", "S3", "dados", "store"), "c": (2, 1, "livro", "Data Catalog", "schema e etiquetas", "gov")},
  ["u>a", "a>l|posso ler?", "l>s|credencial\ntemporária", "l>c||2"], "Quem consulta não precisa de acesso direto ao S3. O Lake Formation entrega uma credencial temporária só para o que foi permitido.", gy=40)),
("O mesmo arquivo, duas visões", "O filtro tira a coluna cpf e as linhas de fora de SP. O arquivo no S3 é um só.", lados(
  ("Governança", "gov", grade(["cliente", "cpf", "uf", "valor"], [["Ana", "123…09", "SP", "90"], ["Leo", "987…00", "RJ", "40"], ["Bia", "456…55", "SP", "70"]], solto=True)),
  ("Analista de SP", "n", grade(["cliente", "cpf", "uf", "valor"], [["Ana", "#", "SP", "90"], ["#", "#", "#", "#"], ["Bia", "#", "SP", "70"]], solto=True))), ),
("Etiquetas no lugar de mil concessões", "Você etiqueta o dado e concede à etiqueta. Aqui, o papel recebeu `dominio = vendas` e `sensivel = nao`.",
 grade(["Recurso", "dominio", "sensivel", "Pode ler?"], [["Tabela pedidos", "+vendas", "+nao", "+sim"], ["Coluna clientes.cpf", "+vendas", "-sim", "-não"], ["Tabela folha", "-rh", "-sim", "-não"]], "Precisa ter todas as etiquetas. Tabela nova com a etiqueta certa já nasce com o acesso certo.")),
("São duas chaves na mesma porta", "", quadros([("chave", "gov", "1. IAM", "Permite chamar o Athena e o `lakeformation:GetDataAccess`."), ("esc", "gov", "2. Lake Formation", "Permite ver aquela tabela, coluna ou linha."), ("alerta", "bad", "A pegadinha", "O grupo `IAMAllowedPrincipals` mantém o acesso antigo. Enquanto existir, suas regras parecem não funcionar.")])),
kw="lf-tags filtro coluna linha tbac rbac abac resource link ram permissao")
# ---------------------------------------------------------------- 14
tema("emr-spark", "EMR e Spark", "Dividir um trabalho grande entre várias máquinas. O Spark faz a divisão, e o EMR entrega o cluster pronto.",
("", "", fluxo({
  "a": (0, 0, "srv", "Nó core", "executa e guarda", "store"), "b": (0, 1, "srv", "Nó core", "executa e guarda", "store"), "p": (1, .5, "eng", "Nó primário", "coordena", "proc"), "c": (2, 0, "raio", "Nó de tarefa", "só executa", "move"), "d": (2, 1, "raio", "Nó de tarefa", "só executa", "move")},
  ["p>a", "p>b", "p>c", "p>d"], "Use Spot só nos nós de tarefa. Se a AWS tomar a máquina, a tarefa roda de novo em outra e nenhum dado se perde.", [("Guardam HDFS: sob demanda", ["a", "b"], "store"), ("Sem dados: Spot", ["c", "d"], "move")])),
("Shuffle: a etapa mais cara", "Para somar por estado, todas as linhas de SP precisam ir para o mesmo executor. Isso atravessa a rede.", lados(
  ("Antes do groupBy", "n", ft([("Executor 1", "!SP +RJ !SP", ""), ("Executor 2", "+RJ !SP +RJ", "")])),
  ("Depois do shuffle", "proc", ft([("Executor 1", "!SP !SP !SP", ""), ("Executor 2", "+RJ +RJ +RJ", "")])))),
("Skew: um trabalha, os outros esperam", "Rodei com 1 milhão de linhas, 70% delas do mesmo cliente. Cada barra é uma partição. Com “sal”, a maior cai quase pela metade.", lados(
  ("Sem tratar", "bad", colunas([737240, 40552, 40261, 40162, 37408, 36695, 34027, 33655], "bad", 737240, lambda v: f"{v / 1000:.0f} mil")),
  ("Com sal na chave", "store", colunas([387183, 213475, 125398, 123093, 38240, 37882, 37847, 36882], "store", 737240, lambda v: f"{v / 1000:.0f} mil")), cap="Medido no Spark local. O resultado do JOIN foi o mesmo nos dois casos.")),
("Antes do sal, tente o broadcast", "Se uma das tabelas é pequena, copie para todos. Nenhuma linha da grande precisa viajar.",
 fluxo({"t": (0, 1, "tab", "Tabela pequena", "20 MB, copiada", "store"), "a": (1, 0, "srv", "Executor 1", "parte da grande", "proc"), "b": (1, 1, "srv", "Executor 2", "parte da grande", "proc"), "c": (1, 2, "srv", "Executor 3", "parte da grande", "proc")}, ["t>a", "t>b", "t>c"])),
kw="hdfs emrfs spot shuffle skew salting broadcast aqe driver executor hive serverless")
# ---------------------------------------------------------------- 15
tema("kinesis", "Kinesis e Firehose", "Os dois lidam com eventos em fluxo. O Data Streams guarda e deixa reler. O Firehose só entrega no destino.",
("", "", fluxo({
  "p": (0, 1, "app", "Produtores", "app, sensores", "n"), "a": (1, 0, "onda", "Shard 1", "recebe a conta A", "move"), "b": (1, 1, "onda", "Shard 2", "recebe a conta B", "move"), "c": (1, 2, "onda", "Shard 3", "recebe a conta C", "move"), "k": (2, 1, "eng", "Consumidores", "leem os 3 shards", "proc")},
  ["p>a", "p>b", "p>c", "a>k", "b>k", "c>k"], "A chave de partição escolhe o shard. A mesma conta cai sempre no mesmo, e a ordem só é garantida dentro dele.", [("Kinesis Data Streams", ["a", "b", "c"], "move")])),
("Quantos shards?", "Cada shard recebe até 1 MB ou 1.000 registros por segundo, e entrega 2 MB/s. Para 5.000 eventos por segundo, de 3 KB, com 3 consumidores comuns, vence a conta maior.",
 conta([("Pelo volume de entrada", "5.000 × 3 KB = 15 MB/s", "15 shards"), ("Pela quantidade", "5.000 ÷ 1.000", "5 shards"), ("Pela leitura", "15 × 3 ÷ 2 MB/s", "23 shards"), ("Resultado", "o maior dos três", "23 shards")])),
("Consumidores demais na mesma saída", "Cada shard entrega 2 MB/s. No modo comum, os consumidores dividem. Com enhanced fan-out, cada um tem a sua via.", lados(
  ("Modo comum", "bad", barras([("Lambda", .67, "0,67 MB/s", "move"), ("Flink", .67, "0,67 MB/s", "move"), ("Outro", .67, "0,67 MB/s", "move")], maxv=2)),
  ("Enhanced fan-out", "store", barras([("Lambda", 2, "2 MB/s", "store"), ("Flink", 2, "2 MB/s", "store"), ("Outro", 2, "2 MB/s", "store")], maxv=2)), cap="Com ele, a leitura deixa de mandar na conta acima e bastam 15 shards.")),
("Firehose: junta, converte e entrega", "", fluxo({"e": (0, 0, "onda", "Eventos", "JSON", "n"), "b": (1, 0, "rel", "Buffer", "por tamanho ou tempo", "move"), "c": (2, 0, "troca", "Converte", "para Parquet", "proc"), "s": (3, 0, "balde", "S3", "pronto para o Athena", "store")}, ["e>b", "b>c", "c>s"], "Entrega quando enche ou quando o tempo acaba, o que vier primeiro. Não guarda histórico, então não dá para reler.")),
("Qual dos quatro?", "", escolha([("Reprocessar ontem, vários consumidores", "Kinesis Data Streams", "move"), ("Só entregar no S3, sem operar nada", "Firehose", "move"), ("Fila de tarefas, cada uma para um só trabalhador", "SQS", "move"), ("A empresa já usa Kafka", "MSK", "move")])),
kw="shard fan-out replay firehose sqs msk iterator age parquet buffer streaming")
# ---------------------------------------------------------------- 16
_ev = [16, 34, 68, 78, 90, 138, 232, 242, 300]
def _n(a, b): n = sum(a <= e < b for e in _ev); return f"{n} evento" if n == 1 else f"{n} eventos"
_j = '<path class="lg" d="M8 22 H332"/>' + "".join(f'<circle class="dt k-n" cx="{8 + e}" cy="22" r="5"/>' for e in _ev) + tx(8, 60, "Fixa", 14)
for i in range(4): _j += f'<rect class="no k-proc" x="{8 + i * 81}" y="68" width="77" height="30" rx="8"/>' + tx(8 + i * 81 + 38, 88, _n(i * 81, i * 81 + 81), 13, "middle", "ns")
_j += tx(8, 126, "Deslizante", 14)
for i in range(3): _j += f'<rect class="no k-move" x="{8 + i * 81}" y="{134 + i * 34}" width="158" height="28" rx="8"/>' + tx(8 + i * 81 + 79, 153 + i * 34, _n(i * 81, i * 81 + 162), 13, "middle", "ns")
_j += tx(8, 262, "Sessão", 14)
for a, b, n in ((10, 146, "6 eventos"), (226, 256, "2"), (294, 322, "1")): _j += f'<rect class="no k-gov" x="{8 + a}" y="270" width="{b - a}" height="30" rx="8"/>' + tx(8 + (a + b) / 2, 290, n, 13, "middle", "ns")
tema("msk-flink", "MSK, Flink e OpenSearch", "Quatro serviços que caem em poucas questões, quase sempre de forma direta. O segredo é reconhecer o sinal de cada um.",
("", "", fluxo({
  "a": (0, .5, "app", "Aplicações", "geram eventos", "n"), "m": (1, .5, "onda", "MSK", "Kafka gerenciado", "move"), "f": (2, .5, "eng", "Flink", "conta por janela", "proc"), "o": (3, 0, "lupa", "OpenSearch", "busca e painéis de log", "store"), "n": (3, 1, "sino", "Alerta", "cartão suspeito", "bad")},
  ["a>m|tópicos", "m>f", "f>o", "f>n|5 compras\nem 1 min|r"], "Um caminho de streaming completo: o Kafka transporta, o Flink calcula com memória do que passou, e o resultado vai para busca ou alerta.")),
("Três janelas, três respostas", "Os mesmos nove eventos na linha do tempo. A janela escolhida muda a contagem.", figura(svg(340, 306, _j, "Janelas fixa, deslizante e de sessão"), "Fixa: blocos sem sobreposição. Deslizante: blocos que se sobrepõem. Sessão: fecha depois de um tempo sem eventos.")),
("Reconheça pelo sinal", "", escolha([("“Já usamos Kafka”, “sem reescrever”", "MSK", "move"), ("“Média dos últimos 10 minutos”", "Flink", "proc"), ("“Pesquisar texto nos logs”", "OpenSearch", "store"), ("“Painel de BI sem servidor”", "Amazon Quick, com SPICE", "proc")], ("A questão diz", "Serviço"))),
("O evento que chega atrasado", "", linha([("10:05", "A janela das 10:00 terminaria", "Mas um celular sem sinal ainda vai mandar eventos", "n"), ("10:05 a 10:07", "A marca d’água espera", "Você define a tolerância: aqui, 2 minutos", "move"), ("10:07", "Agora fecha e publica", "O que chegar depois é descartado ou tratado à parte", "proc")])),
kw="kafka janela tumbling sliding session watermark checkpoint quicksight spice ultrawarm")
# ---------------------------------------------------------------- 17
tema("orquestracao", "Orquestração e filas", "Orquestrar é decidir o que roda, em que ordem, o que fazer quando falha e quem avisar.",
("", "", fluxo({
  "b": (0, 0, "raio", "Baixar arquivo", "Lambda", "proc"), "e": (1, 0, "eng", "Transformar", "Glue", "proc"), "q": (2, 0, "filtro", "Dados bons?", "Data Quality", "gov"), "p": (3, 0, "db", "Publicar", "Redshift", "store"),
  "a": (1, 1, "sino", "Avisar a equipe", "SNS", "bad"), "z": (2, 1, "alerta", "Quarentena", "guarda o lote", "bad")},
  ["b>e", "e>q", "q>p|sim", "e>a|falhou|r", "q>z|não|r", "z>a"], "Um fluxo no Step Functions. Cada caixa é um serviço, e o caminho de erro é desenhado junto com o caminho feliz.", gy=56)),
("Tentar de novo, com calma", "O `Retry` resolve a falha passageira. Se nada funcionar, o `Catch` segue para o aviso.", linha([("0 s", "Falhou", "1ª tentativa", "bad"), ("+30 s", "Falhou", "espera 30 segundos", "bad"), ("+60 s", "Falhou", "espera dobra", "bad"), ("+120 s", "Funcionou", "segue o fluxo", "store")])),
("Um evento, três sistemas independentes", "O SNS copia a mensagem, e cada sistema tem a sua fila. Se o estoque cair, o fiscal nem percebe.",
 fluxo({"p": (0, 1, "app", "Pedido feito", None, "n"), "s": (1, 1, "troca", "SNS", "copia para todos", "move"), "a": (2, 0, "fila", "Fila fiscal", None, "move"), "b": (2, 1, "fila", "Fila estoque", None, "move"), "c": (2, 2, "fila", "Fila do lake", None, "move"), "x": (3, 0, "raio", "Emite a nota", None, "proc"), "y": (3, 1, "nao", "Fora do ar", "mensagens esperam", "bad"), "z": (3, 2, "balde", "Grava no S3", None, "store")}, ["p>s", "s>a", "s>b", "s>c", "a>x", "b>y||rt", "c>z"])),
("Por que a mensagem foi processada duas vezes?", "A fila esconde a mensagem por um tempo. Se o trabalho demora mais, ela volta a aparecer.", linha([("0 s", "Lambda pega a mensagem", "A fila esconde por 30 s", "proc"), ("30 s", "O prazo acaba", "A mensagem reaparece", "bad"), ("31 s", "Outra Lambda pega", "Agora são duas", "bad"), ("45 s", "A primeira termina", "Tarde demais. Aumente a visibilidade", "n")])),
("Qual orquestrador?", "", escolha([("Encadear serviços da AWS, sem servidor", "Step Functions", "move"), ("A equipe já tem DAGs de Airflow", "MWAA", "move"), ("Só crawlers e jobs do Glue", "Glue Workflows", "move"), ("Só um horário ou um evento", "EventBridge", "move")])),
kw="step functions mwaa airflow dag eventbridge sns sqs retry catch fifo dlq visibilidade agendamento")
