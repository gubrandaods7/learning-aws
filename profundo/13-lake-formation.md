# Montar
## Do zero à primeira permissão {4.2.4 2.4.1}
1. Defina um **administrador do data lake**. Ele concede, mas não precisa ler os dados.
2. **Registre** o local do S3 com um papel IAM. É esse papel que vai ler os arquivos em nome de todos.
3. Nas configurações, tire o padrão que dá tudo a `IAMAllowedPrincipals` em bancos e tabelas novos.
4. Retire a concessão antiga das tabelas que já existem.
5. Conceda `DESCRIBE` no banco e `SELECT` na tabela, ou por LF-Tag.
6. Confira com o papel de um usuário comum, nunca com o seu.
Se os arquivos usam SSE-KMS, o papel do registro precisa de `kms:Decrypt`. É o erro que mais aparece depois de configurar tudo certo.
Antes disso, defina o **modelo do lake**: o grão da tabela, as colunas e as partições. Uma linha por venda, partição por dia e CPF restrito são três decisões distintas.
## As duas chaves da porta {4.2.4 4.1.2}
```desenho
grade(["IAM", "Lake Formation", "O que acontece"], [["+pode chamar o Athena", "+pode ler a tabela", "+lê"], ["+pode chamar o Athena", "-não concedeu", "-Insufficient Lake Formation permission(s)"], ["-não pode chamar", "+pode ler a tabela", "-Access Denied"], ["+pode chamar o Athena", "!ainda tem IAMAllowedPrincipals", "!lê tudo, sem filtro"]])
```
O acesso exige **as duas permissões**: o IAM precisa permitir chamar o serviço (inclusive `lakeformation:GetDataAccess`), e o Lake Formation precisa ter concedido o dado. Quem consulta **não precisa** de permissão direta no S3 quando o local está registrado.
**A pegadinha do começo:** por compatibilidade, o catálogo dá tudo ao grupo `IAMAllowedPrincipals`. Enquanto essa concessão existir, suas regras parecem não funcionar. Remova nas tabelas que vai governar.
## O que acontece quando alguém consulta {4.2.4 4.2.6}
1. O analista roda um `SELECT` no Athena.
2. O Athena pergunta ao Lake Formation o que aquele papel pode ver.
3. O Lake Formation responde com as colunas e as linhas permitidas, e entrega uma **credencial temporária** só para aquele local do S3.
4. O Athena lê, aplica o filtro e devolve.
Por isso o papel do analista não precisa de `s3:GetObject`. Se ele tiver, é um atalho que fura a regra: dá para ler o arquivo direto. Retire.
## Migrar sem parar quem já usa {4.2.4}
No **modo de acesso híbrido**, a mesma tabela obedece a duas regras, conforme o papel:
```desenho
fluxo({"a": (0, 0, "user", "Papel incluído", "já migrou", "gov"), "b": (0, 1, "user", "Outros papéis", "ainda não migraram", "n"), "l": (1, 0, "esc", "Lake Formation", "tabela, coluna e linha", "gov"), "i": (1, 1, "chave", "IAM e S3", "como sempre foi", "n"), "t": (2, .5, "tab", "Mesma tabela", "nada foi copiado", "store")}, ["a>l", "b>i", "l>t", "i>t"], "Inclua um papel por vez, até não sobrar ninguém no caminho antigo.")
```
## Quem obedece ao Lake Formation {4.2.4 4.5.6}
```desenho
grade(["Motor", "Tabela e coluna", "Linha e célula"], [["Athena", "+sim", "+sim"], ["Redshift Spectrum", "+sim", "+sim"], ["Glue ETL", "!coluna, só do Glue 5.0 em diante", "!só do Glue 5.0 em diante"], ["EMR com Spark", "+sim", "!sim, com o recurso ligado"], ["Amazon Quick, pelo Athena", "+sim", "+sim"], ["Leitura direta no S3 pelo SDK", "-não", "-não"]])
```
A última linha explica por que `s3:GetObject` solto na política do analista desmonta o controle. Desde junho de 2026, o Lake Formation também pode entregar credenciais temporárias para ler os arquivos de uma tabela, com base na permissão dela, mas só a quem tem acesso à tabela inteira, sem filtro de linha ou coluna.
Confira também a **saída**. Uma consulta do Athena pode gravar o resultado no S3 com as colunas que o autor podia ler. O Lake Formation não reaplica o filtro nesse arquivo. Separe workgroups e prefixos de resultados por perfil e restrinja o acesso no IAM, S3 e KMS.
Para programas que só sabem ler S3 direto, existe o **S3 Access Grants**: liga pessoas e grupos do diretório da empresa a prefixos, com credencial temporária.
Para trazer dados de um banco ou de logs, o Lake Formation tem **blueprints**: modelos prontos que montam um fluxo do Glue, com carga completa ou incremental.
# Conceder
## LF-Tags: conceder por etiqueta {4.2.5 4.2.4}
Com 500 tabelas e 40 equipes, conceder uma a uma não funciona. Você etiqueta recursos e concede a uma **expressão de etiquetas**. Tabela nova já nasce com acesso correto quando recebe a etiqueta.
Um recurso aceita **um só valor** por etiqueta. Várias etiquetas na mesma concessão funcionam como “E”: o recurso precisa ter todas.
| Modelo | Como decide | Na AWS |
| RBAC | Pelo papel da pessoa | Papéis IAM, roles do Redshift |
| TBAC | Pela etiqueta do recurso | LF-Tags |
| ABAC | Comparando atributos da pessoa e do recurso | Condições IAM com `aws:PrincipalTag`, ABAC no Lake Formation |
## Desenhar as etiquetas {4.2.5 4.5.7}
Poucas chaves, com valores que o negócio entende:
| Chave | Valores | Quem define |
| `dominio` | vendas, rh, financeiro | Dono da área |
| `sensivel` | nao, pessoal, restrito | Segurança |
| `camada` | bronze, prata, ouro | Engenharia |
A etiqueta é **herdada**: do banco para a tabela, da tabela para a coluna. Basta etiquetar a exceção. Por exemplo, a tabela inteira é `sensivel=nao`, e só a coluna `cpf` recebe `sensivel=pessoal`.
```desenho
fluxo({"b": (0, 0, "db", "Banco vendas", "dominio=vendas", "store"), "t": (1, 0, "tab", "Tabela clientes", "herda dominio=vendas", "store"), "c": (2, 0, "cad", "Coluna cpf", "sensivel=pessoal", "bad"), "o": (2, 1, "ok", "Outras colunas", "sensivel=nao", "store")}, ["b>t", "t>c", "t>o"], "Uma concessão para dominio=vendas e sensivel=nao lê a tabela, menos a coluna cpf. Vale também para as tabelas que ainda vão nascer.")
```
Quando usar cada forma:
| Forma | Melhor para |
| Recurso nomeado | Poucas tabelas, exceções |
| LF-Tag | Muitas tabelas e equipes, crescimento constante |
| Atributo da pessoa (ABAC) | Regra que segue o cadastro, como “cada um vê a própria filial” |
## Filtro de dados por dentro {4.2.5 4.3.1}
Um filtro junta **quais colunas** e **quais linhas**. Os dois juntos formam a segurança **por célula**. Este mostra só as linhas de SP e esconde o CPF:
```bash
aws lakeformation create-data-cells-filter --table-data '{
  "TableCatalogId": "111122223333", "DatabaseName": "prata", "TableName": "clientes",
  "Name": "analista_sp", "RowFilter": {"FilterExpression": "uf = '"'SP'"'"},
  "ColumnWildcard": {"ExcludedColumnNames": ["cpf"]}}'

aws lakeformation grant-permissions --permissions SELECT \
  --principal DataLakePrincipalIdentifier=arn:aws:iam::111122223333:role/analista-sp \
  --resource '{"DataCellsFilter": {"TableCatalogId": "111122223333",
     "DatabaseName": "prata", "TableName": "clientes", "Name": "analista_sp"}}'
```
A expressão de linha usa a sintaxe do `WHERE` de PartiQL, como `uf = 'SP' AND valor < 10000`. Aceita comparações simples, não uma consulta inteira. E o filtro vale para `SELECT`, não para gravação.
## Permissões que não são de leitura {4.2.4 4.2.6}
| Permissão | Libera |
| `DESCRIBE` | Ver que a tabela existe e o schema |
| `SELECT` | Consultar |
| `INSERT`, `DELETE`, `ALTER`, `DROP` | Mudar dados ou a própria tabela |
| `CREATE_TABLE` | Criar tabelas em um banco |
| `DATA_LOCATION_ACCESS` | Criar tabela apontando para um local registrado do S3 |
| Concessão repassável | Permite conceder a outros o que recebeu |
# Operar
## Erros comuns e o que olhar {3.3.4 4.2.4 4.2.6}
| Sintoma | Causa provável |
| `Insufficient Lake Formation permission(s)` | Falta concessão na tabela, no banco ou na etiqueta |
| A tabela não aparece na lista | Falta `DESCRIBE` |
| `Access Denied` do S3, com a concessão certa | Local não registrado, ou papel do registro sem KMS |
| Todo mundo vê tudo, apesar das regras | `IAMAllowedPrincipals` ainda presente |
| Job não consegue **criar** tabela | Falta `DATA_LOCATION_ACCESS` ou `CREATE_TABLE` |
| Outra conta recebeu, mas não consulta | Convite do RAM pendente, ou sem resource link |
O **CloudTrail** registra chamadas como `GetDataAccess`. Para investigar quais colunas foram consultadas, relacione o evento com a consulta do motor, o papel e o horário.
## Compartilhar entre contas, passo a passo {4.5.1 4.5.7 4.3.3}
```desenho
fluxo({"p": (0, 0, "balde", "Conta produtora", "dados e catálogo", "store"), "r": (1, 0, "carta", "AWS RAM", "convite", "gov"), "c": (2, 0, "user", "Administrador", "da conta consumidora", "gov"), "l": (3, 0, "tag", "Resource link", "atalho local", "store"), "a": (4, 0, "lupa", "Analista", "consulta no Athena", "proc")}, ["p>r|concede", "r>c|aceita", "c>l|cria", "l>a|concede"], "Nada é copiado. O dado continua no bucket da conta produtora.")
```
Dentro da mesma organização da AWS, o convite é aceito sozinho. A conta consumidora pode dividir o acesso entre os seus usuários, mas **nunca dar mais** do que recebeu. Se os dados usam KMS, a chave precisa ser gerenciada por você.
## Centralizar ou distribuir {4.5.7 2.1.1}
| Modelo | Como é | Bom para |
| Uma conta só | Dados, catálogo e consumo juntos | Empresa pequena |
| Conta central de governança | Dados nas contas das áreas, catálogo e permissões no centro | Data mesh com controle único |
| Cada área por si | Produtor concede direto ao consumidor | Poucas áreas, muita autonomia |
# Na hora da prova
## Pegadinhas deste tema
- **O Lake Formation não criptografa nem guarda dados.** Controla quem lê.
- **Conceder não basta:** sem a permissão do IAM para chamar o serviço, nada funciona.
- **“Restringir colunas com política de bucket”** é impossível. O S3 não sabe o que é coluna.
- **Criar uma cópia da tabela sem a coluna sensível** funciona, mas perde para o filtro em “menor esforço”.
- **LF-Tag não é a etiqueta comum da AWS.** Uma controla acesso a dados, a outra organiza recursos e custos.
