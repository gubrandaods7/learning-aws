# Montar
## Do zero à primeira permissão {4.2.4 2.4.1}
No **modelo do lake**, defina o grão da tabela, as colunas e as partições antes das concessões. Uma linha por venda, partição por dia e CPF restrito são três decisões distintas. O Glue Data Catalog descreve a tabela. O Lake Formation controla o acesso.
1. Defina um **administrador do data lake**. Ele concede, mas não precisa ler os dados.
2. **Registre** o local do S3 com um papel IAM. É esse papel que vai ler os arquivos em nome de todos.
3. Nas configurações, tire o padrão que dá tudo a `IAMAllowedPrincipals` em bancos e tabelas novos.
4. Retire a concessão antiga das tabelas que já existem.
5. Conceda `DESCRIBE` no banco e `SELECT` na tabela, ou por LF-Tag.
6. Confira com o papel de um usuário comum, nunca com o seu.
Se os arquivos usam SSE-KMS, o papel do registro precisa de `kms:Decrypt`. É o erro que mais aparece depois de configurar tudo certo.
Se outras equipes já leem essas tabelas só com IAM e não podem parar, registre o local em **modo de acesso híbrido**. Os papéis que você incluir passam a obedecer ao Lake Formation, e os demais seguem com as permissões do IAM e do S3 até a migração terminar.
## Quem obedece ao Lake Formation {4.2.4 4.5.6}
| Motor | Tabela e coluna | Linha e célula |
| Athena | Sim | Sim |
| Redshift Spectrum | Sim | Sim |
| Glue ETL | Tabela, sim. Coluna, só do Glue 5.0 em diante | Só do Glue 5.0 em diante |
| EMR com Spark | Sim | Sim, com o recurso ligado no cluster ou no Serverless |
| Amazon Quick | Sim, pelo Athena | Sim, pelo Athena |
| Acesso direto ao S3 pelo SDK | **Não** | **Não** |
A última linha explica por que `s3:GetObject` solto na política do analista desmonta o controle. Desde junho de 2026, o Lake Formation também pode entregar credenciais temporárias para ler os arquivos de uma tabela, com base na permissão dela, mas só a quem tem acesso à tabela inteira, sem filtro de linha ou coluna.
Confira também a **saída**. Uma consulta do Athena pode gravar o resultado no S3 com as colunas que o autor podia ler. O Lake Formation não reaplica o filtro nesse arquivo. Separe workgroups e prefixos de resultados por perfil e restrinja o acesso no IAM, S3 e KMS.
Para programas que só sabem ler S3 direto, existe o **S3 Access Grants**: liga pessoas e grupos do diretório da empresa a prefixos, com credencial temporária.
Para trazer dados de um banco ou de logs, o Lake Formation tem **blueprints**: modelos prontos que montam um fluxo do Glue, com carga completa ou incremental.
# Conceder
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
Um filtro junta **quais colunas** e **quais linhas**. A expressão de linha usa a sintaxe do `WHERE` de PartiQL: `uf = 'SP' AND valor < 10000`. Colunas e linhas juntas formam a segurança **por célula**.
A expressão aceita comparações simples, não uma consulta inteira. E o filtro vale para `SELECT`, não para gravação.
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
