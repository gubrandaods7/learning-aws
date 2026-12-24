# Carregar e descarregar
## COPY e UNLOAD {2.3.1 1.1.2 1.1.3}
```sql
COPY vendas FROM 's3://meu-lake/ouro/vendas/'
IAM_ROLE 'arn:aws:iam::111122223333:role/redshift-lake'
FORMAT AS PARQUET;

COPY clientes FROM 's3://meu-lake/bronze/clientes.manifest'
IAM_ROLE 'arn:aws:iam::111122223333:role/redshift-lake'
MANIFEST CSV GZIP IGNOREHEADER 1 MAXERROR 10;
```
- Um único `COPY` com **vários arquivos** carrega em paralelo. Vários `COPY` na mesma tabela entram em fila.
- Texto compactado rende mais em arquivos de **1 MB a 1 GB**, de tamanho parecido, em número múltiplo dos slices.
- Rodar o mesmo `COPY` duas vezes **duplica as linhas**. `INSERT` linha a linha é o erro clássico das alternativas.
- Além do S3, o `COPY` lê de DynamoDB, EMR e servidores por SSH.
Quando a carga falha, o motivo está em `SYS_LOAD_ERROR_DETAIL`: arquivo, linha, coluna e valor.
## A armadilha do Parquet no COPY {2.3.1}
No Parquet, as colunas casam por **posição**, não por nome. Se a ordem for diferente, o valor entra na coluna errada:
```desenho
grade(["", "1ª coluna", "2ª coluna", "3ª coluna"], [["No arquivo", "id", "frete", "valor"], ["Na tabela", "id", "valor", "frete"], ["O que entrou", "+id certo", "-frete no valor", "-valor no frete"]], "Os dois são números, então nada falha.")
```
O `COPY` de Parquet não aceita lista de colunas para corrigir isso. Carregue em uma tabela temporária com a mesma ordem do arquivo e passe para a definitiva com `INSERT ... SELECT`, citando os nomes.
Parquet e ORC também não aceitam `MAXERROR` nem `REGION`: um erro derruba a carga inteira, e o bucket precisa estar na região do cluster.
## Opções do COPY que resolvem questão {2.3.1 1.1.3}
| O problema | A opção |
| Carregar só uma lista fechada de arquivos | `MANIFEST`. Falha se um obrigatório faltar |
| O CSV tem cabeçalho | `IGNOREHEADER 1` |
| Algumas linhas ruins não podem parar a carga | `MAXERROR 50`, só em arquivo de texto, como CSV e JSON |
| Conferir os arquivos sem carregar | `NOLOAD` |
| Caractere inválido | `ACCEPTINVCHARS` |
| Texto maior que a coluna | `TRUNCATECOLUMNS` |
| Carga pequena e repetida está lenta | `COMPUPDATE OFF STATUPDATE OFF` |
| Mapear campos do JSON para colunas | `JSON 'auto'`, ou um arquivo de caminhos |
## Histórico no S3, recente no Redshift {2.3.1 2.3.5}
```desenho
fluxo({"p": (0, .5, "graf", "Painel", "uma consulta só", "n"), "v": (1, .5, "olho", "View", "une as duas partes", "proc"), "r": (2, 0, "db", "Redshift", "últimos 2 anos", "proc"), "s": (2, 1, "balde", "S3 em Parquet", "o resto, por Spectrum", "store")}, ["p>v", "v>r", "v>s"], "UNLOAD do antigo, DELETE na tabela e uma view por cima. Quem consulta nem percebe.")
```
```sql
UNLOAD ('SELECT *, DATE_PART(year, data_venda) AS ano, DATE_PART(month, data_venda) AS mes
         FROM fato_vendas WHERE data_venda < ''2025-01-01''')
TO 's3://loja-lake/arquivo/vendas/'
IAM_ROLE 'arn:aws:iam::111122223333:role/redshift-lake'
FORMAT AS PARQUET
PARTITION BY (ano, mes)
MAXFILESIZE 256 MB
ALLOWOVERWRITE;
```
- Por padrão, o `UNLOAD` grava **um ou mais arquivos por slice**, em paralelo. `PARALLEL OFF` grava em série, em arquivos de até 6,2 GB.
- `MANIFEST` grava a lista do que saiu, pronta para outro `COPY`. `CLEANPATH` apaga antes o que havia no destino.
- Parquet sai em metade do tempo do texto e ocupa até seis vezes menos.
## Atualizar sem duplicar {2.3.1 2.4.2}
Carregue em uma tabela temporária e aplique de uma vez, dentro de uma transação:
```sql
BEGIN;
CREATE TEMP TABLE stg (LIKE vendas);
COPY stg FROM 's3://meu-lake/novos/' IAM_ROLE default FORMAT AS PARQUET;
MERGE INTO vendas USING stg ON vendas.id = stg.id
WHEN MATCHED THEN UPDATE SET valor = stg.valor
WHEN NOT MATCHED THEN INSERT VALUES (stg.id, stg.data, stg.valor);
COMMIT;
```
## Carregar sem agendar {1.1.1 1.1.2 2.1.4}
| Recurso | Faz | Sinal na questão |
| Cópia automática (`COPY JOB`) | Carrega cada arquivo novo que chega a um prefixo do S3 | “Sem orquestrador, assim que o arquivo chega” |
| Zero-ETL | Replica Aurora, RDS, DynamoDB e outras origens | “Análise quase em tempo real do banco da aplicação” |
| Ingestão de streaming | View materializada que lê Kinesis ou MSK | “Segundos, sem passar pelo S3” |
| Consultas agendadas | Roda SQL por horário, com o EventBridge | “Atualizar uma tabela toda madrugada” |
## Ingestão de streaming {1.1.1 1.1.10}
```sql
CREATE EXTERNAL SCHEMA fluxo FROM KINESIS
IAM_ROLE 'arn:aws:iam::111122223333:role/redshift-kinesis';

CREATE MATERIALIZED VIEW cliques AUTO REFRESH YES AS
SELECT approximate_arrival_timestamp AS chegou,
       JSON_PARSE(kinesis_data) AS d
FROM fluxo."cliques-site"
WHERE CAN_JSON_PARSE(kinesis_data);      -- descarta o que não é JSON válido
```
- Use **uma view por stream**. Cada view lê o stream inteiro de novo e disputa a vazão.
- Guarde o JSON como `SUPER` e extraia os campos depois. Extrair campo a campo na view faz o mesmo JSON ser lido várias vezes.
# Consultar
## Spectrum ou consulta federada {2.1.4 2.1.5}
Os dois leem o dado onde ele está. A diferença é **onde**: Spectrum lê arquivos no **S3**, e a federada lê um banco **RDS ou Aurora** ao vivo.
```sql
-- Spectrum: tabelas do catálogo do Glue, com arquivos no S3
CREATE EXTERNAL SCHEMA lake FROM DATA CATALOG DATABASE 'ouro'
IAM_ROLE 'arn:aws:iam::111122223333:role/redshift-lake';

-- Federada: PostgreSQL ao vivo, senha no Secrets Manager
CREATE EXTERNAL SCHEMA app FROM POSTGRES DATABASE 'app' SCHEMA 'public'
URI 'app.cluster-x.us-east-1.rds.amazonaws.com' PORT 5432
IAM_ROLE 'arn:aws:iam::111122223333:role/redshift-fed'
SECRET_ARN 'arn:aws:secretsmanager:us-east-1:111122223333:secret:app-x';

SELECT c.nome, sum(v.valor)                 -- junta o S3 com o banco da aplicação
FROM lake.vendas v JOIN app.clientes c ON c.id = v.cliente_id GROUP BY 1;
```
## Quatro tipos de view {3.2.3 2.1.5}
| View | Guarda dados? | Use quando |
| Comum | Não | Esconder a complexidade |
| Sem amarração (`WITH NO SCHEMA BINDING`) | Não | A tabela pode ser recriada, ou é externa, do Spectrum |
| Materializada | Sim | A mesma agregação roda muitas vezes |
| Materializada automática | Sim | Nada a fazer: o Redshift cria e apaga sozinho, conforme o uso |
Um painel aberto 500 vezes por dia repete a mesma soma 500 vezes. Com a **materializada**, a soma é feita uma vez a cada atualização (`REFRESH` ou `AUTO REFRESH YES`) e, quando a consulta permite, só com o que mudou.
Ela também pode ler uma tabela externa do Spectrum, e aí o S3 só é lido na atualização. O otimizador usa a view **sem você citar o nome dela**, se estiver atualizada e puder responder à consulta.
## Filas e prioridades (WLM) {3.3.4 2.1.2}
```desenho
fita([("Sem ajuda", "!relatório,_40_min !relatório,_30_min +painel,_2_s", "o painel espera"), ("Com SQA", "+painel,_2_s !relatório,_40_min !relatório,_30_min", "o painel passa")], "Short query acceleration (SQA): a consulta curta passa na frente das longas.")
```
| | WLM automático | WLM manual |
| Memória e número de consultas | O Redshift decide | Você fixa por fila |
| Prioridade | Da mais baixa à mais alta, por fila | Não tem |
| Esforço | Pouco | Muito |
- **Muitos usuários ao mesmo tempo:** ligue o concurrency scaling na fila.
- **Quem entra em cada fila:** decidido por usuário, papel ou **grupo de consulta** (`SET query_group TO 'painel'`).
- **No modo manual** há até 8 filas criadas por você. Mudar de fila (hopping) vale para `SELECT` e `CTAS`. Se nenhuma outra servir, a consulta é cancelada.
## Impedir a consulta que derruba todo mundo {3.3.4 3.3.6}
“Cancelar sozinho a consulta que passa de uma hora” é **regra de monitoramento** (QMR). Ela vigia tempo, CPU, linhas lidas e dado derramado em disco. Passou do limite, a regra registra ou **cancela**. No automático pode mudar a prioridade, e no manual, a fila. O Serverless tem limites de consulta com a mesma ideia.
Um limite comum é o `JOIN` que gera mais de 1 bilhão de linhas, sinal de condição esquecida.
Para separar de vez, dê um warehouse a cada equipe, com data sharing.
## Rodar SQL sem conexão aberta: Data API {3.1.3 1.2.8 1.3.1}
Uma Lambda vive no máximo 30 minutos. Como ela dispara uma carga de 40?
```desenho
linha([("0 s", "Lambda chama", "a Data API devolve um id na hora", "proc"), ("2 s", "Lambda termina", "e para de custar", "n"), ("40 min", "Carga termina", "o SQL rodou no Redshift", "store"), ("Em seguida", "EventBridge avisa", "e o próximo passo começa", "move")])
```
```python
rs = boto3.client("redshift-data")
r = rs.execute_statement(WorkgroupName="analytics", Database="dev",
                         Sql="CALL atualiza_vendas(:dia)",
                         Parameters=[{"name": "dia", "value": "2027-01-20"}],
                         WithEvent=True)          # avisa o EventBridge quando acabar
rs.describe_statement(Id=r["Id"])["Status"]       # SUBMITTED, STARTED, FINISHED, FAILED
```
Não precisa de driver, VPC nem senha: o acesso é por IAM, com a credencial no Secrets Manager ou temporária. O resultado fica guardado por 24 horas.
## Código dentro do banco {3.1.4}
| Recurso | Serve para |
| Procedimento (`CREATE PROCEDURE`) | Vários comandos em sequência, com `IF` e laço. ETL dentro do Redshift |
| Função SQL | Cálculo simples reaproveitado |
| Função Lambda | Chamar Python, Java ou um serviço externo a partir do SQL |
| Função Python | **Encerrada em 30 de junho de 2026.** Migre para Lambda |
| Redshift ML (`CREATE MODEL`) | Treinar ou usar modelo com SQL, por meio do SageMaker ou do Bedrock |
# Compartilhar e proteger
## Data sharing, passo a passo {4.5.1 4.5.7}
```desenho
fluxo({"p": (0, .5, "db", "Produtor", "roda o ETL", "proc"), "a": (1, 0, "graf", "Consumidor BI", "lê ao vivo", "store"), "b": (1, 1, "ia", "Consumidor ciência", "lê ao vivo", "store")}, ["p>a||t", "p>b||t"], "Um dado só, sem cópia. Cada um paga a própria computação, e o relatório pesado de um não trava o painel do outro.")
```
```sql
-- No produtor
CREATE DATASHARE vendas_share;
ALTER DATASHARE vendas_share ADD SCHEMA ouro;
ALTER DATASHARE vendas_share ADD TABLE ouro.vendas_mes;
GRANT USAGE ON DATASHARE vendas_share TO NAMESPACE 'id-do-consumidor';

-- No consumidor
CREATE DATABASE vendas FROM DATASHARE vendas_share OF NAMESPACE 'id-do-produtor';
SELECT * FROM vendas.ouro.vendas_mes;
```
- **Entre contas** há dois passos a mais: o produtor **autoriza** e o consumidor **associa**. Os dois lados precisam estar criptografados.
- Funciona entre regiões, e pode ser administrado pelo Lake Formation.
- Com a permissão certa, o consumidor também **grava** nas tabelas compartilhadas.
## Quem pode o quê no banco {4.2.3 4.2.5}
```sql
CREATE ROLE analista;
GRANT USAGE ON SCHEMA ouro TO ROLE analista;
GRANT SELECT ON ALL TABLES IN SCHEMA ouro TO ROLE analista;
ALTER DEFAULT PRIVILEGES IN SCHEMA ouro GRANT SELECT ON TABLES TO ROLE analista;
GRANT SELECT (cliente_id, uf) ON prata.clientes TO ROLE analista;   -- só duas colunas
GRANT ROLE analista TO ana;
```
Dois esquecimentos que viram questão:
- Deu `SELECT` na tabela e continua negado? Falta `USAGE` no **schema**.
- A tabela criada hoje não aparece para a equipe? `ALL TABLES` só vale para as que já existiam. As futuras dependem de `ALTER DEFAULT PRIVILEGES`.
Para pessoas, prefira login pelo **IAM Identity Center** ou credencial temporária do IAM, em vez de senha fixa.
## Controle de acesso e mascaramento {4.2.5 4.3.1}
A Ana é analista e consulta a tabela de clientes. O que cada proteção muda para ela?
```desenho
grade(["Proteção", "Pergunta", "A Ana vê"], [["Permissão por coluna", "Quais colunas?", "-erro, se pedir o cpf"], ["Segurança por linha (RLS)", "Quais linhas?", "!só os clientes de SP"], ["Mascaramento dinâmico", "Quanto do valor?", "!*******8909"]], "Nada muda no dado gravado. A RLS é avaliada antes do mascaramento.")
```
```sql
CREATE MASKING POLICY cpf_parcial WITH (cpf varchar(11))
USING ('*******' || RIGHT(cpf, 4));
ATTACH MASKING POLICY cpf_parcial ON clientes(cpf) TO ROLE analista;

CREATE RLS POLICY so_sp WITH (uf char(2)) USING (uf = 'SP');
ATTACH RLS POLICY so_sp ON clientes TO ROLE analista;
ALTER TABLE clientes ROW LEVEL SECURITY ON;
```
## Bloqueios {2.1.6 3.3.4}
“A tabela travou” quase sempre é uma transação aberta e esquecida. Ache em `SVV_TRANSACTIONS` e encerre com `PG_TERMINATE_BACKEND`.
| Comando | Trava | Quem espera |
| `SELECT` | AccessShareLock | Só quem quer mudar a estrutura |
| `INSERT`, `UPDATE`, `COPY` | ShareRowExclusiveLock | Outra gravação na mesma tabela |
| `ALTER TABLE` e outros DDL | AccessExclusiveLock | Todo mundo, até quem só lê |
## Rede e auditoria {4.1.5 4.4.1 3.3.1}
- **“Todo o tráfego do COPY dentro da VPC”** é **Enhanced VPC routing**. Sem ele, o tráfego com o S3 pode sair pela rede pública da AWS.
- **Log de auditoria** tem três partes: conexões, mudanças de usuário e consultas executadas. As consultas só aparecem se `enable_user_activity_logging` estiver ligado. O destino é o S3 ou o CloudWatch Logs.
# Na hora da prova
## Pegadinhas deste tema
```desenho
escolha([("Consultar o S3 sem carregar", "Spectrum", "store"), ("Ler o RDS ao vivo", "Consulta federada", "store"), ("Lambda ou Step Functions rodando SQL", "Data API", "proc"), ("Mesma agregação em painéis", "View materializada", "proc"), ("Dividir dados com outro Redshift", "Data sharing", "gov"), ("Mostrar só o final do CPF", "Mascaramento dinâmico", "gov"), ("Consultas curtas presas atrás de longas", "SQA ou prioridade no WLM", "move")], ("A questão diz", "Pense em"))
```
- **Bucket em outra região:** o `COPY` de CSV ou JSON precisa do parâmetro `REGION`, que não existe para Parquet. O Spectrum, nos nós RA3, só lê bucket da mesma região do cluster. Nós RG e Serverless leem o lake de outra região desde outubro de 2026, com custo de transferência.
- **Iceberg não é só para ler:** o Redshift também grava em tabelas Iceberg, inclusive em S3 Tables, com `INSERT`, `UPDATE`, `DELETE` e `MERGE`. Material antigo diz que ele apenas lê o lake.
- **View materializada não é em tempo real**, a não ser na ingestão de streaming, e mesmo assim depende da atualização.
- **`UNLOAD` para compartilhar** com outro Redshift é trabalho à toa. Use data sharing.
- **Mascarar não é criptografar.** O dado gravado continua íntegro, e muda só o que cada papel vê.
