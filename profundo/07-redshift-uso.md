# Carregar e descarregar
## Opções do COPY que resolvem questão {2.3.1 1.1.2 1.1.3}
| Opção | Resolve |
| `FORMAT AS PARQUET` | Colunas casam por **posição**, não por nome |
| `MANIFEST` | Lista fechada de arquivos. Falha se um obrigatório faltar |
| `IGNOREHEADER 1` | Pula o cabeçalho do CSV |
| `MAXERROR 50` | Tolera até 50 linhas ruins e segue |
| `NOLOAD` | Só confere os arquivos, sem carregar |
| `ACCEPTINVCHARS` | Troca caractere inválido em vez de falhar |
| `TRUNCATECOLUMNS` | Corta texto maior que a coluna |
| `COMPUPDATE OFF STATUPDATE OFF` | Carga pequena e repetida fica mais rápida |
| `JSON 'auto'` ou um arquivo de caminhos | Mapeia campos do JSON para colunas |
O `COPY` lê de S3, DynamoDB, EMR e servidores por SSH. Arquivos de texto compactados rendem mais entre **1 MB e 1 GB** cada, em número múltiplo dos slices.
Quando a carga falha, o motivo está em `SYS_LOAD_ERROR_DETAIL`: arquivo, linha, coluna e valor.
## Opções do UNLOAD {2.3.1 2.3.5}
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
- Por padrão, grava **um ou mais arquivos por slice**, em paralelo. `PARALLEL OFF` gera em série, e cada arquivo tem até 6,2 GB.
- `MANIFEST` grava a lista do que saiu, pronta para outro `COPY`.
- `CLEANPATH` apaga o que havia no destino antes de gravar.
- Parquet sai em metade do tempo do texto e ocupa até seis vezes menos.
O padrão “histórico no S3, recente no Redshift” junta tudo: `UNLOAD` do antigo, `DELETE` na tabela, e uma view que une a tabela local com a do S3.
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
O dado sai do Kinesis ou do MSK e cai direto na view, **sem passar pelo S3**. Duas recomendações da documentação:
- Uma view por stream. Cada view lê o stream inteiro de novo e disputa a vazão.
- Guarde o JSON como `SUPER` e extraia os campos depois. Extrair campo a campo na view faz o mesmo JSON ser lido várias vezes.
# Consultar
## Quatro tipos de view {3.2.3 2.1.5}
| View | Guarda dados? | Use quando |
| Comum | Não | Esconder a complexidade |
| Sem amarração (`WITH NO SCHEMA BINDING`) | Não | A tabela pode ser recriada, ou é externa, do Spectrum |
| Materializada | Sim | A mesma agregação roda muitas vezes |
| Materializada automática | Sim | Nada a fazer: o Redshift cria e apaga sozinho, conforme o uso |
A materializada também pode ler uma **tabela externa** do Spectrum: o resumo fica no Redshift, e o S3 só é lido na atualização. É a saída quando um painel repete a mesma agregação sobre o lake.
A materializada se atualiza com `REFRESH` ou `AUTO REFRESH YES`. Quando a consulta permite, só o que mudou é recalculado. O otimizador também usa a view **sem você citar o nome dela**, se a consulta puder ser respondida por ela e a view estiver atualizada.
## Filas e prioridades (WLM) {3.3.4 2.1.2}
| | Automático | Manual |
| Memória e número de consultas | O Redshift decide | Você fixa por fila |
| Prioridade | Da mais baixa à mais alta, por fila | Não tem |
| Esforço | Pouco | Muito |
- **Short query acceleration** deixa as consultas curtas passarem na frente.
- **Concurrency scaling** se liga por fila.
- Quem entra em cada fila é decidido por usuário, papel ou **grupo de consulta** (`SET query_group TO 'painel'`).
- No modo manual, há até 8 filas criadas por você. Mudar de fila (*hopping*) vale para `SELECT` e `CTAS`. Se nenhuma outra fila servir, a consulta é cancelada.
- **Regras de monitoramento de consulta** (QMR) vigiam cada consulta da fila: tempo de execução, CPU, linhas lidas, dados derramados em disco. Passou do limite, a regra **registra** ou **cancela** a consulta. No WLM manual, também pode **mudar a consulta de fila**. No automático, pode mudar a prioridade. É a resposta para “cancelar sozinho a consulta que passa de uma hora”. No Serverless, o workgroup tem limites de consulta com a mesma ideia.
## Rodar SQL sem conexão aberta: Data API {3.1.3 1.2.8 1.3.1}
```python
rs = boto3.client("redshift-data")
r = rs.execute_statement(WorkgroupName="analytics", Database="dev",
                         Sql="CALL atualiza_vendas(:dia)",
                         Parameters=[{"name": "dia", "value": "2027-01-20"}],
                         WithEvent=True)          # avisa o EventBridge quando acabar
rs.describe_statement(Id=r["Id"])["Status"]       # SUBMITTED, STARTED, FINISHED, FAILED
```
A chamada volta na hora, e a consulta continua no servidor. Por isso uma Lambda de 2 segundos dispara uma carga de 40 minutos. O resultado fica guardado por 24 horas. Não precisa de driver, VPC nem senha: o acesso é por IAM, com a credencial no Secrets Manager ou temporária.
## Código dentro do banco {3.1.4}
| Recurso | Serve para |
| Procedimento (`CREATE PROCEDURE`) | Vários comandos em sequência, com `IF` e laço. ETL dentro do Redshift |
| Função SQL | Cálculo simples reaproveitado |
| Função Lambda | Chamar Python, Java ou um serviço externo a partir do SQL |
| Função Python | **Encerrada em 30 de junho de 2026.** Migre para Lambda |
| Redshift ML (`CREATE MODEL`) | Treinar ou usar modelo com SQL, por meio do SageMaker ou do Bedrock |
# Compartilhar e proteger
## Data sharing, passo a passo {4.5.1 4.5.7}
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
- O consumidor lê **ao vivo**, sem cópia, e paga a própria computação.
- Entre contas, há dois passos a mais: o produtor **autoriza** e o consumidor **associa**. Os dois lados precisam estar criptografados.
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
Dois esquecimentos que viram questão: sem `USAGE` no **schema**, o `SELECT` na tabela não adianta. E `ALL TABLES` vale só para as que existem hoje: as futuras dependem de `ALTER DEFAULT PRIVILEGES`.
Para pessoas, prefira login pelo **IAM Identity Center** ou credencial temporária do IAM, em vez de senha fixa.
## Rede e auditoria {4.1.5 4.4.1 3.3.1}
- **Enhanced VPC routing** obriga `COPY` e `UNLOAD` a passarem pela sua VPC. Sem ele, o tráfego com o S3 pode sair pela rede pública da AWS. É a resposta para “todo o tráfego do COPY dentro da VPC”.
- **Log de auditoria** tem três partes: conexões, mudanças de usuário e consultas executadas. As consultas só aparecem se `enable_user_activity_logging` estiver ligado. O destino é o S3 ou o CloudWatch Logs.
# Na hora da prova
## Pegadinhas deste tema
- **Um `COPY` com muitos arquivos** vence muitos `COPY` com um arquivo cada.
- **Spectrum lê o S3. Consulta federada lê RDS e Aurora.** Trocar os dois é a armadilha mais comum.
- **Bucket em outra região:** o `COPY` precisa do parâmetro `REGION`. O Spectrum, nos nós RA3, só lê bucket da mesma região do cluster. Nós RG e Serverless leem o lake de outra região desde outubro de 2026, com custo de transferência.
- **Iceberg não é só para ler:** o Redshift também grava em tabelas Iceberg, inclusive em S3 Tables, com `INSERT`, `UPDATE`, `DELETE` e `MERGE`. Material antigo diz que ele apenas lê o lake.
- **View materializada não é em tempo real**, a não ser na ingestão de streaming, e mesmo assim depende da atualização.
- **`UNLOAD` para compartilhar** com outro Redshift é trabalho à toa. Use data sharing.
- **Mascarar não é criptografar.** O dado gravado continua íntegro, e muda só o que cada papel vê.
