# ^Formatos de arquivo
## A mesma venda, escrita de cinco jeitos {1.2.6 2.4.5}
```desenho
fita([("CSV", "1 , SP , 90 ↵ 2 , RJ , 40", "só os valores"), ("JSON", "+id: 1 +uf: SP +valor: 90 +id: 2 +uf: RJ +valor: 40", "repete os nomes"), ("Avro", "+nomes_e_tipos 1 SP 90 2 RJ 40", "nomes uma vez"), ("Parquet", "1 2 SP RJ 90 40 +nomes,_tipos,_mín,_máx", "resumo no fim"), ("ORC", "1 2 SP RJ 90 40 +nomes,_tipos,_mín,_máx", "igual ao Parquet")], "Duas vendas em cada formato. Em destaque, o que o arquivo conta sobre si mesmo. O CSV não conta nada: quem lê precisa adivinhar.")
```
```desenho
quadros([("arq", "n", "CSV", "Trocar planilha com outra empresa. Todo programa abre."), ("cod", "n", "JSON", "Evento de aplicativo ou resposta de API, com listas dentro."), ("onda", "move", "Avro", "Streaming. Grava rápido, linha a linha, com o schema junto."), ("graf", "proc", "Parquet", "Análise. A escolha comum para ler pouco e gastar menos."), ("graf", "proc", "ORC", "Análise também. Aparece quando a questão fala em Hive.")])
```
## Gravar uma venda ou somar todas? {1.2.6 2.4.5}
```desenho
fita([("Linha", "~1 ~SP ~90 ~2 ~RJ ~40 +3 +SP +70", "grava em 1 lugar"), ("Coluna", "~1 ~2 +3 ~SP ~RJ +SP ~90 ~40 +70", "grava em 3 lugares")], "Chegou a venda 3. A linha ganha: tudo entra junto, no fim.")
```
```desenho
fita([("Linha", "!1 !SP !90 !2 !RJ !40 !3 !SP !70", "lê 9 valores"), ("Coluna", "~1 ~2 ~3 ~SP ~RJ ~SP !90 !40 !70", "lê 3 valores")], "Agora some o valor das vendas. A coluna ganha: o resto nem é lido.")
```
Por isso os dois aparecem no mesmo pipeline: o evento **chega** em Avro ou JSON e é **convertido** para Parquet antes da análise. Mudar uma linha de um Parquet pronto também custa caro: é preciso regravar o arquivo.
## Quanto ocupa e quanto se lê {2.4.5 1.2.4}
Gravei as mesmas 600 mil vendas em cada formato e perguntei: quanto cada estado vendeu?
```desenho
barras([("JSON", 78.1, "78,1 MB", "n"), ("CSV", 31.9, "31,9 MB", "n"), ("Avro", 9.1, "9,1 MB", "move"), ("CSV em gzip", 8.0, "8,0 MB", "n"), ("Parquet inteiro", 4.4, "4,4 MB", "proc"), ("Parquet, só 2 colunas", 1.5, "1,5 MB", "proc")], "Dados lidos para responder. Avro e Parquet com Zstandard. Medido em laboratorio/01_formatos.py.")
```
O gzip deixou o CSV pequeno, mas ele continua sendo lido **inteiro**. O Parquet lê só `uf` e `valor`. No Athena, que cobra por dado lido, essa é a diferença na conta.
## Por dentro do Parquet {2.4.5}
```desenho
fita([("Grupo 1", "~id ~cliente ~uf ~valor ~data", "maior valor: 120. Pula"), ("Grupo 2", "~id ~cliente ~uf ~valor ~data", "maior valor: 430. Pula"), ("Grupo 3", "~id ~cliente !uf !valor ~data", "maior valor: 500. Lê"), ("Rodapé", "+mín._e_máx. +onde_começa_cada_coluna", "lido primeiro")], "Pergunta: SELECT uf, valor WHERE valor > 450. O leitor abre o rodapé, descarta dois grupos e busca duas colunas do terceiro.")
```
Pular pelo mínimo e máximo se chama **predicate pushdown**. Só funciona bem se o dado foi gravado **em ordem**:
```desenho
lados(("Como chegou", "bad", ft([("", "!20-500 !20-500 !20-500 !20-500", "")])), ("Ordenado por valor", "store", ft([("", "~20-140 ~140-260 ~260-380 !380-500", "")])), cap="Filtro: valor > 450. Fora de ordem, todo grupo pode ter a resposta. No teste de verdade, com 10 grupos, a ordem fez pular 8. Sem ela, nenhum.")
```
## Por que o Parquet fica tão pequeno {2.4.5}
```desenho
lados(("Sem dicionário", "n", ft([("", "SP SP RJ SP MG SP RJ", "")])), ("Com dicionário", "store", ft([("Lista", "+0=SP +1=RJ +2=MG", ""), ("Coluna", "0 0 1 0 2 0 1", "")])), cap="Em 600 mil vendas, a coluna do estado caiu de 3,6 MB para 0,2 MB antes de qualquer compressão.")
```
Valores parecidos ficam lado a lado, então repetem e encolhem. Em um CSV, o vizinho de `SP` é um número, e o truque não funciona.
## Qual compressão usar {2.4.5 1.2.4}
```desenho
fita([("CSV", "=máq._1 =máq._2 =máq._3 =máq._4", "divide: 4 trabalham"), ("Gzip", "!máq._1 ~parada ~parada ~parada", "não divide: 1 trabalha"), ("Bzip2", "=máq._1 =máq._2 =máq._3 =máq._4", "divide, mas é lento"), ("Parquet", "=máq._1 =máq._2 =máq._3 =máq._4", "divide com qualquer uma")], "Um CSV de 10 GB, quatro máquinas. As três primeiras linhas são o mesmo CSV: puro, em gzip e em bzip2. O gzip só pode ser lido do começo, por uma máquina só.")
```
| Compressão | Mesmo Parquet | Escolha quando |
| Nenhuma | 22,6 MB | Quase nunca |
| Snappy | 8,6 MB | Velocidade importa mais que tamanho. É o padrão do Spark para Parquet |
| Gzip | 5,8 MB | Arquivo morto, ou o outro lado só aceita gzip |
| Zstandard | 4,4 MB | Bom equilíbrio. É o padrão do Athena para Iceberg |
Precisa usar CSV em gzip? Entregue **vários arquivos médios**, não um gigante. Cada máquina pega um.
## O que o CSV esquece {1.2.6 3.4.1}
```desenho
grade(["Coluna", "Eu gravei", "O CSV devolveu", "O Parquet devolveu"], [["taxa", "decimal 19,90", "-número solto 19.9", "+decimal 19,90"], ["apelido", "nulo", "+nulo", "+nulo"], ["nota", "texto vazio", "-nulo", "+texto vazio"]], "O CSV perdeu o tipo exato e trocou vazio por nulo. O Parquet devolveu tudo igual.")
```
Três erros de leitura no Athena, e o conserto:
| O que aconteceu | Exemplo | Conserto |
| Vírgula dentro do texto empurra as colunas | `1,"Rua A, 10",SP` | Usar o Open CSV SerDe, que entende aspas |
| O cabeçalho virou uma linha de dado | `id,uf,valor` | `skip.header.line.count = 1` na tabela |
| JSON não abre | Um objeto espalhado em várias linhas | Um objeto por linha, sem quebra no meio |
## Quando o schema muda {2.4.1 2.2.3}
```desenho
grade(["A origem...", "CSV", "JSON", "Avro", "Parquet", "ORC"], [["criou coluna no fim", "+ok", "+ok", "+ok", "+ok", "+ok"], ["criou coluna no meio", "-quebra", "+ok", "+ok", "+ok", "-quebra"], ["apagou ou trocou a ordem", "-quebra", "+ok", "+ok", "+ok", "-quebra"], ["renomeou a coluna", "+ok", "-some", "-some", "-some", "+ok"], ["aumentou o tipo: INT para BIGINT", "+ok", "+ok", "+ok", "!depende", "!depende"]], "No Athena, com o padrão de cada formato. CSV e ORC são lidos pela posição. JSON, Avro e Parquet, pelo nome. Depende: só funciona se a tabela for particionada.")
```
A regra cabe em uma frase: quem lê pela **posição** quebra quando a ordem muda, e quem lê pelo **nome** quebra quando o nome muda. O Iceberg escapa dos dois, porque dá um número fixo a cada coluna. Quando a coluna é nova, os arquivos antigos devolvem **nulo** nela. Troca de tipo fora do comum, como texto para data, precisa ser testada antes.
Em streaming, quem barra a mudança antes de gravar é o **Glue Schema Registry**. O modo `BACKWARD` garante que o consumidor novo ainda lê os dados antigos.
## Quem converte CSV e JSON para Parquet {1.2.6 1.2.3}
```desenho
fluxo({"e": (0, 0, "onda", "Eventos", "JSON sem parar", "n"), "f": (1, 0, "fila", "Firehose", "converte e entrega", "move"), "a": (0, 1, "arq", "Arquivos", "CSV já no S3", "n"), "g": (1, 1, "eng", "Athena ou Glue", "lê e regrava", "proc"), "r": (0, 2, "db", "Redshift", "tabela pronta", "n"), "u": (1, 2, "cod", "UNLOAD", "um comando", "proc"), "p": (2, 1, "balde", "Parquet", "no S3", "store")}, ["e>f", "a>g", "r>u", "f>p", "g>p", "u>p"], "O caminho depende de onde o dado está. No S3, use Athena se basta SQL, e Glue se precisa limpar com código.")
```
```sql
CREATE TABLE vendas_parquet
WITH (format = 'PARQUET', write_compression = 'ZSTD') AS
SELECT * FROM vendas_csv;
```
## Parquet ou ORC? {2.4.5}
Na dúvida, Parquet. Os dois guardam por coluna, e a diferença entre eles é pequena.
| | Parquet | ORC |
| O pedaço interno se chama | Grupo de linhas, 128 MB | Stripe, 64 MB |
| O Athena acha a coluna | Pelo nome | Pela posição |
| Carregar no Redshift com `COPY` | Sim | Sim |
| Descarregar do Redshift com `UNLOAD` | Sim | Não |
| O Firehose converte para ele | Sim | Sim |
## Qual formato escolher {1.2.6 2.4.5}
```desenho
escolha([("Consultar muito e gastar menos no Athena", "Parquet", "proc"), ("Gravar eventos sem parar, com schema que muda", "Avro", "move"), ("Receber dado de uma API, com listas dentro", "JSON, e converta", "n"), ("Trocar arquivo com um parceiro", "CSV", "n"), ("Corrigir e apagar linhas", "Iceberg, sobre Parquet", "gov")], ("A questão diz", "Pense em"))
```
O **Iceberg não é um formato de arquivo**. É uma camada que organiza arquivos Parquet, ORC ou Avro como uma tabela: [veja como](#iceberg).
# ^Lake, warehouse e lakehouse
## Três dados chegam. O que cada um faz? {2.1.1 2.2.2}
```desenho
lados(("Data lake", "store", ft([("valor: 90", "=guarda", ""), ("valor: noventa", "=guarda", ""), ("foto.jpg", "=guarda", "")])), ("Data warehouse", "proc", ft([("valor: 90", "=guarda", ""), ("valor: noventa", "-recusa", ""), ("foto.jpg", "-recusa", "")])), ("Lakehouse", "gov", ft([("valor: 90", "=na_tabela", ""), ("valor: noventa", "-recusa", ""), ("foto.jpg", "=no_bucket", "")])), cap="A coluna valor espera um número. O lake aceita tudo e deixa o problema para quem lê. O warehouse barra na porta. O lakehouse barra na tabela e guarda o resto ao lado.")
```
| | Data lake | Data warehouse | Lakehouse |
| Na AWS | S3 com Glue e Athena | Redshift | S3 com Iceberg |
| Aceita | Qualquer arquivo | Tabelas | Tabelas e qualquer arquivo |
| Corrigir uma linha | Regravar o arquivo | `UPDATE` | `UPDATE` |
| Quem usa | Engenheiros e cientistas | Analistas e painéis | Todos, sobre a mesma cópia |
| Risco | Virar um pântano de dados | Copiar tudo para dentro | Tabela sem manutenção fica lenta |
## Alguém consulta no meio da carga {2.1.7 2.1.6}
```desenho
lados(("Data lake", "bad", ft([("Carga", "+1 +2 ~3 ~4", ""), ("Painel lê", "!1 !2", "total errado")])), ("Lakehouse", "store", ft([("Carga", "+1 +2 ~3 ~4", ""), ("Painel lê", "=versão_de_ontem", "total certo")])), cap="A carga gravou 2 de 4 arquivos. No lake, o painel soma pela metade. No Iceberg, ele vê a versão anterior até a carga terminar.")
```
Isso é a **transação**: ou a carga aparece inteira, ou não aparece. É a palavra que separa lake de lakehouse na prova, junto com `UPDATE`, `DELETE` e **viagem no tempo**.
## Guardar custa quase igual. Consultar, não {2.1.1 1.2.4}
```desenho
barras([("S3 Standard", 23.6, "US$ 24", "store"), ("Redshift", 24.6, "US$ 25", "proc"), ("S3 Glacier Instant", 4.1, "US$ 4", "store")], "Guardar 1 TB por um mês em us-east-1, só o armazenamento.")
```
| | O que você paga ao consultar | Compensa quando |
| Athena sobre o S3 | Cada TB lido | Poucas consultas por dia |
| Redshift Serverless | O tempo em que há consulta rodando | Uso forte, com pausas |
| Redshift provisionado | O cluster ligado, com ou sem uso | Painéis o dia inteiro |
O lake sai mais barato por dois motivos: o dado velho pode **descer de classe**, e ninguém paga máquina parada.
## Na vida real, eles trabalham juntos {2.1.1 1.2.3}
```desenho
fluxo({"o": (0, .5, "db", "Origens", "bancos, eventos", "n"), "b": (1, .5, "balde", "Lake", "bronze, tudo cru", "store"), "i": (2, .5, "tab", "Lakehouse", "Iceberg, limpo", "gov"), "a": (3, 0, "lupa", "Athena e Spark", "leem direto", "proc"), "r": (3, 1, "graf", "Redshift", "serve o painel", "proc")}, ["o>b", "b>i|limpa", "i>a", "i>r"], "O mesmo dado limpo serve a todos. Só o que o painel usa o dia inteiro vai para dentro do Redshift.")
```
A **arquitetura lakehouse do SageMaker** faz essa união na AWS: um catálogo só enxerga as tabelas do S3 e do Redshift, e o Lake Formation cuida da permissão nos dois.
## Data mart e data mesh {2.1.1 4.5.7}
**Data mart** é um pedaço do warehouse feito para uma área. O RH, por exemplo, recebe só as tabelas de folha.
**Data mesh** é um jeito de dividir a responsabilidade: cada área cuida dos próprios dados e os publica para as outras, com regras comuns.
Um data mesh pode ser feito com lake, warehouse ou lakehouse. Os quatro pilares estão em [Governança](#governanca-exemplos).
## Qual dos três a questão quer? {2.1.1 2.1.7}
```desenho
escolha([("Guardar imagem, log e JSON, sem saber o uso", "Data lake: S3", "store"), ("Painel com muitos JOIN e centenas de usuários", "Warehouse: Redshift", "proc"), ("Apagar um cliente do lake por causa da LGPD", "Lakehouse: Iceberg", "gov"), ("Ver a tabela como estava ontem, no S3", "Lakehouse: Iceberg", "gov"), ("Consulta eventual sobre arquivos, sem servidor", "Lake com Athena", "store")], ("A questão diz", "Pense em"))
```
# Arquitetura
## Volume, velocidade e variedade decidem o serviço {1.2.9}
O guia da prova cita os três Vs. Na questão, eles aparecem disfarçados em números e adjetivos.
| V | Como aparece no enunciado | O que muda na resposta |
| Volume | “2 TB por dia”, “cresce 30% ao ano” | Formato colunar, partição, processamento distribuído |
| Velocidade | “em até 5 segundos”, “toda madrugada” | Streaming, microlote ou lote |
| Variedade | “JSON aninhado, PDF e tabelas” | Onde guardar e quando aplicar o schema |
Sobre variedade, separe três casos. **Estruturado** tem colunas fixas, como uma tabela do RDS. **Semiestruturado** carrega a estrutura junto, como JSON e Avro. **Não estruturado** não tem campos: PDF, áudio, imagem. O S3 guarda os três. O banco relacional só fica confortável com o primeiro.
## Schema na gravação ou na leitura {2.2.2 2.4.2}
| | Schema na gravação | Schema na leitura |
| Onde | RDS, Redshift | S3 com Athena, Glue e Spectrum |
| Erro aparece | Na carga, que falha | Na consulta, que devolve nulo ou quebra |
| Vantagem | Dado sempre no formato combinado | Guarda primeiro, decide depois |
| Risco | Mudança na origem para a carga | Lake que ninguém entende |
Um **lakehouse** junta os dois: arquivo aberto no S3, com tabela Iceberg que recusa gravação fora do schema.
## ETL ou ELT {1.2.5 3.1.4}
**ETL** (Extract, Transform, Load) extrai, transforma e carrega. **ELT** (Extract, Load, Transform) carrega os dados brutos e usa o destino para transformá-los.
| Sinal na questão | Escolha |
| Dado pessoal não pode chegar ao destino | ETL: mascare no caminho, com Glue ou Lambda |
| O warehouse tem folga e a equipe só sabe SQL | ELT: `COPY` e depois SQL no Redshift |
| Vão surgir análises que ninguém previu | ELT: o dado cru continua disponível |
| Arquivo em formato que o destino não lê | ETL: converta antes |
## Bronze, prata e ouro {1.2.3 2.4.2}
```desenho
fluxo({"o": (0, 0, "db", "Origens", "bancos, APIs, eventos", "n"), "b": (1, 0, "balde", "Bronze", "igual à origem", "store"), "p": (2, 0, "balde", "Prata", "limpo e sem repetição", "store"), "u": (3, 0, "balde", "Ouro", "pronto para o negócio", "store"), "c": (4, 0, "graf", "Consumo", "painel, API, modelo", "proc")}, ["o>b", "b>p|valida", "p>u|agrega", "u>c"], "Cada camada só lê a anterior. Se a regra da prata estiver errada, ela é refeita a partir da bronze.")
```
| Camada | Regra | Formato comum | Quem lê |
| Bronze | Nunca edite. Só acrescente, com a data de chegada | O original ou Parquet | Só os pipelines |
| Prata | Tipos certos, sem duplicata, chaves conferidas | Parquet ou Iceberg | Engenheiros e cientistas |
| Ouro | Uma tabela por pergunta do negócio | Parquet, Iceberg ou Redshift | Analistas e painéis |
O motivo de guardar a bronze é o **replay**: com ela, dá para recalcular tudo sem voltar à origem, que talvez já tenha apagado o histórico.
# Modelagem
## Fato, dimensão e grão {2.4.1}
Uma tabela **fato** guarda o que aconteceu, em números: venda, clique, pagamento. A **dimensão** descreve quem, o quê, onde e quando. Antes de desenhar, defina o **grão**: o que uma linha da fato representa. “Um item de um pedido” é um grão. “Vendas” não é.
| Modelo | Como é | Ganha | Perde |
| Estrela | Fato no centro, dimensões em volta, sem subdivisão | Poucos `JOIN`, fácil de entender | Repete texto nas dimensões |
| Floco de neve | Dimensões divididas em outras: cidade, estado, país | Menos repetição | Mais `JOIN`, consulta mais lenta |
| Tabelão | Tudo em uma tabela larga | Nenhum `JOIN`. Bom em Parquet, que lê só as colunas pedidas | Mudança em uma dimensão obriga a regravar |
| Normalizado | Cada fato em um lugar só | Gravação segura no OLTP | Ruim para análise |
Na prova, “warehouse para BI” quase sempre pede **estrela**. “Aplicação que grava muitas linhas pequenas” pede normalizado.
## Quando a dimensão muda: SCD {2.4.2}
A cliente 9 mudou de São Paulo para o Rio. O que acontece com as vendas antigas dela no relatório por estado?
```desenho
lados(("Tipo 1: sobrescreve", "n", grade(["id", "uf"], [["9", "+RJ"]], "", True, True)), ("Tipo 2: cria versão", "store", grade(["id", "uf", "de", "até"], [["~9", "~SP", "~jan/24", "~jan/27"], ["+9", "+RJ", "+jan/27", "+hoje"]], "", True, True)), ("Tipo 3: coluna extra", "n", grade(["id", "uf", "uf_antes"], [["9", "+RJ", "SP"]], "", True, True)), cap="No tipo 1, as vendas antigas passam a contar para o Rio. No tipo 2, continuam em São Paulo.")
```
| Tipo | Use quando |
| 1 | Só importa o valor atual, ou é correção de erro |
| 2 | O histórico precisa ficar certo. É o mais cobrado |
| 3 | Basta comparar o atual com o anterior |
O tipo 2 exige uma **chave substituta**, um número próprio para cada versão, porque `cliente_id` deixa de ser único. A gravação se faz com `MERGE`: fecha a linha antiga e insere a nova.
# Processamento
## Como um motor distribuído trabalha {1.4.10 1.4.1}
```desenho
fluxo({"d": (0, 1, "srv", "Coordenador", "divide o trabalho", "gov"), "a": (1, 0, "eng", "Executor 1", "partições 1 e 2", "proc"), "b": (1, 1, "eng", "Executor 2", "partições 3 e 4", "proc"), "c": (1, 2, "eng", "Executor 3", "partições 5 e 6", "proc"), "r": (2, 1, "tab", "Resultado", "junta as partes", "store")}, ["d>a", "d>b", "d>c", "a>r", "b>r", "c>r"], "Vale para Spark, Athena e Redshift. Muda o nome das peças, não a ideia.")
```
- **Paralelismo tem teto.** Com 6 partições, o sétimo executor fica parado. Mais máquinas só ajudam se houver trabalho dividido para elas.
- **O mais lento manda.** A etapa termina quando a última tarefa termina. Por isso o skew dói tanto.
- **Mover dado é caro.** `JOIN`, `GROUP BY` e `ORDER BY` fazem as linhas trocarem de máquina. Filtro e conversão, não.
- **Falha é normal.** Se uma máquina cai, só as partições dela são refeitas, porque o motor sabe de onde vieram.
## Escolher o tamanho da partição {2.4.5}
Um sistema gera 1 TB por ano em Parquet. Particionar por dia, por hora ou por cliente?
```desenho
conta([("Por dia", "1.000 GB ÷ 365", "2,7 GB por pasta"), ("Por hora", "1.000 GB ÷ 8.760", "114 MB por pasta"), ("Por cliente, 200 mil clientes", "1.000 GB ÷ 200.000", "5 MB por pasta"), ("Resposta", "dia, com arquivos de 128 a 512 MB", "cerca de 10 arquivos por pasta")], "Com menos de 1 GB por partição, desconfie: você está criando arquivos pequenos.")
```
Se as consultas também filtram por cliente, não crie outra pasta. Grave **ordenado** por cliente, ou use **bucketing**, que separa as linhas por hash em um número fixo de arquivos.
| Técnica | Boa para coluna com | Exemplo |
| Partição | Poucos valores, sempre no filtro | Data, país |
| Bucketing | Muitos valores, filtro por igualdade ou `JOIN` | `cliente_id` |
| Ordenação | Faixas, filtro ocasional | Horário, valor |
## Trazer tudo ou só o que mudou {1.1.3}
| Estratégia | Como sabe o que mudou | Cuidado |
| Carga completa | Não sabe. Traz tudo | O custo cresce com o volume relido |
| Incremental por marca | Guarda o maior `atualizado_em` e pede os maiores que ele | Não vê linha **apagada** e perde registro atrasado |
| CDC | Lê o log do banco | Pega inclusão, mudança e exclusão. Exige configurar o log |
Para o registro atrasado, recue a marca: se a última carga parou às 10h, busque desde as 9h e deixe o `MERGE` descartar o repetido. A questão costuma dar a pista em “as exclusões não aparecem no lake”. Aí a resposta é CDC.
## Estruturas de dados que a prova cita {1.4.11}
| Estrutura | Ideia | Onde você já usa |
| Tabela hash | Uma conta leva direto à posição | Chave de partição do DynamoDB, `JOIN` por hash |
| Árvore B | Chaves ordenadas indicam qual ramo seguir | Índice do PostgreSQL. Serve para faixa e ordenação |
| Grafo | Nós ligados por relações | Neptune, linhagem de dados |
| DAG | Grafo dirigido sem ciclos | Airflow, plano do Spark |
| Fila | O primeiro que entra sai primeiro | SQS FIFO |
| Filtro de Bloom | Diz “com certeza não está” gastando pouca memória | Parquet e Iceberg, para pular arquivo |
| HyperLogLog | Conta distintos por aproximação | `approx_distinct` no Athena |
Para testar se um ID já apareceu, use um **conjunto** baseado em hash. Para buscar uma faixa de datas, um índice em **árvore B**. Para decidir a ordem de execução de um DAG, use **ordenação topológica**. Uma etapa só fica pronta quando todas as suas dependências terminam. Se duas etapas dependem uma da outra, há um ciclo.
## Amostrar com SQL {3.4.4}
```sql
-- Athena: cerca de 10% das linhas, sorteadas uma a uma
SELECT * FROM vendas TABLESAMPLE BERNOULLI (10);

-- Estratificada: até 100 linhas de cada situação, mesmo das raras
SELECT * FROM (
  SELECT v.*, ROW_NUMBER() OVER (PARTITION BY situacao ORDER BY random()) AS n
  FROM vendas v)
WHERE n <= 100;
```
`BERNOULLI` lê a tabela inteira e descarta linhas. `SYSTEM` sorteia blocos de arquivo: lê menos e custa menos, mas a amostra pode sair enviesada se o arquivo estiver ordenado.
# Na hora da prova
## Pegadinhas deste tema
- **“Comprimir em gzip resolve.”** Resolve o tamanho, não o paralelismo, se for CSV ou JSON.
- **“Particionar por mais colunas deixa mais rápido.”** Só até o ponto em que os arquivos ficam pequenos.
- **“Parquet para gravar evento a evento.”** Não. Colunar precisa de muitas linhas por arquivo. Para evento, Avro ou JSON, e conversão depois.
- **“Exatamente uma vez.”** Quase sempre é “pelo menos uma vez” com destino idempotente.
- **“Tempo real.”** Se a questão aceita 1 minuto, microlote é mais barato e mais simples.
