# Catálogo e acesso
## Organização no SageMaker Unified Studio {4.1.7 4.5.6 2.2.6}
| Conceito | O que é | Exemplo |
| Domínio | O espaço da empresa: usuários, projetos e catálogo | Empresa X |
| Unidade de domínio | Divisão por área, com políticas próprias | Varejo, Crédito |
| Projeto | Grupo de pessoas, ferramentas e dados com um objetivo | Previsão de demanda |
| Ativo | Um item de dados com metadados de negócio | Tabela `pedidos` |
| Produto de dados | Conjunto de ativos publicado junto | Visão 360 do cliente |
| Glossário | Definições oficiais | “Cliente ativo: comprou em 90 dias” |
```desenho
fluxo({"d": (0, 0, "globo", "Domínio", "a empresa", "gov"), "u": (1, 0, "pasta", "Unidade de domínio", "Crédito", "gov"), "p": (2, 0, "user", "Projeto", "Risco PJ", "gov"), "f": (3, 0, "eng", "Ferramentas", "SQL, notebook, ETL", "proc"), "c": (2, 1, "livro", "Catálogo", "ativos publicados", "store"), "m": (3, 1, "tag", "Perfil do projeto", "o que já vem pronto", "n")}, ["d>u", "u>p", "p>f", "p>c|publica e assina", "m>f"], "Em geral, o acesso a dados é dado ao projeto: quem entra herda, e quem sai perde.", gy=46)
```
| Peça | Detalhe que cai |
| Login | Pelo IAM Identity Center, SAML ou identidade do IAM |
| Contas associadas | Outras contas publicam no mesmo catálogo, depois de aceitar o convite |
| Perfil de projeto | Define quais ferramentas o projeto recebe ao nascer |
| Política de autorização | Na unidade de domínio: quem pode criar projeto, glossário e subunidade |
| Papéis no projeto | Dono administra; colaborador trabalha |
## Catálogo técnico e de negócio, lado a lado {2.2.2 2.2.6 2.2.1}
O **Glue Data Catalog** responde “qual é o schema desta tabela?”. O **SageMaker Catalog**, construído sobre o Amazon DataZone, responde “que dado existe sobre clientes, quem é o dono, posso confiar e como peço acesso?”.
| | Glue Data Catalog | SageMaker Catalog |
| Pergunta | Como leio esta tabela? | O que existe, posso confiar, como peço? |
| Usuário | Athena, Glue, EMR, Redshift | Pessoas |
| Guarda | Schema, local, partições | Descrição, dono, glossário, qualidade, linhagem |
| Permissão | Lake Formation | Assinatura com aprovação |
| Um substitui o outro? | Não. O segundo se apoia no primeiro | Não |
Desde 29/11/2026, o Glue Data Catalog também guarda glossário e outros dados de negócio, e registra linhagem de jobs do SageMaker AI e de versões compatíveis do EMR e do Glue. Na prova, catálogo de negócio com pedido de acesso e aprovação continua sendo o **SageMaker Catalog**.
## O que melhora um ativo no catálogo {2.2.6 4.5.6}
A mesma tabela, do jeito que veio do banco e depois de cuidada:
```desenho
lados(("Como chegou", "bad", grade(["Campo", "Valor"], [["Nome", "tb_ped_v2"], ["Coluna", "vl_tot"], ["Dono", "-vazio"], ["Qualidade", "-vazio"]], solto=True)), ("Pronta para publicar", "store", grade(["Campo", "Valor"], [["Nome", "+Pedidos confirmados"], ["Coluna", "+Valor total, em reais"], ["Dono", "+Time de Vendas"], ["Qualidade", "+98%"]], solto=True)), cap="Na busca por “pedidos”, a da esquerda nem aparece.")
```
1. **Nome de negócio** e descrição. O serviço sugere os dois com IA, e o dono revisa.
2. Termos do **glossário**, ligados a colunas.
3. **Formulário de metadados**: dono, classificação, prazo de atualização.
4. **Nota de qualidade**, vinda do Glue Data Quality.
5. **Linhagem**, capturada dos jobs.
A **fonte de dados** do projeto importa tabelas do Glue e do Redshift por agenda, e as mudanças de schema viram versões novas do ativo.
## O caminho de um pedido de acesso {4.5.6 4.2.4}
Quem encontra e quem lê, em cada momento:
```desenho
grade(["O ativo está", "Quem encontra", "Quem lê"], [["No inventário", "só o projeto dono", "só o projeto dono"], ["Publicado", "+toda a empresa", "só o projeto dono"], ["Com assinatura aprovada", "+toda a empresa", "+o dono e quem pediu"], ["Revogado", "+toda a empresa", "!o dono. Confira na origem"]], "Publicar muda quem encontra. Só a assinatura aprovada muda quem lê.")
```
1. O dono **publica** o ativo, com descrição, glossário e nota de qualidade.
2. Alguém de outro projeto **encontra** na busca e pede assinatura, dizendo o motivo.
3. O dono **aprova**, e pode limitar linhas e colunas.
4. Nos ativos gerenciados, o catálogo usa o Lake Formation para tabelas do Glue e o compartilhamento de dados para o Redshift.
5. Ao revogar a assinatura, confira se o acesso foi removido na origem. O responsável pode optar por mantê-lo.
Por baixo, o acesso vira permissão no Lake Formation ou data sharing no Redshift. Nas demais fontes, confirme a concessão com o responsável pelo sistema. Outra concessão independente pode manter o acesso depois da revogação.
Desde novembro de 2026, a assinatura também pode ser **por pessoa ou grupo** do IAM Identity Center, para tabelas do Glue e dados no S3. Na prova, conte com o acesso dado ao projeto.
# Linhagem
## Linhagem {2.4.4}
Mostra de onde veio cada coluna e por onde passou. Serve para achar a causa de um número errado e para saber o que quebra se uma coluna mudar. O **SageMaker Catalog** registra linhagem de dados; o **SageMaker ML Lineage Tracking**, a de modelos e seus dados de treino.
## Duas linhagens, dois usos {2.4.4}
| | SageMaker Catalog | SageMaker ML Lineage Tracking |
| Acompanha | Tabelas, colunas, jobs, painéis | Dados de treino, experimentos, modelos, endpoints |
| Como captura | Integrações configuradas com Glue e Redshift ou eventos **OpenLineage** | Sozinho, dos jobs do SageMaker |
| Responde | “Se eu mudar esta coluna, o que quebra?” | “Com que dados este modelo foi treinado?” |
**OpenLineage** descreve a execução, o job, as entradas e as saídas. Um job externo pode enviar o evento ao domínio com `PostLineageEvent`. Para descobrir o impacto de renomear uma coluna, siga as saídas no grafo. Para localizar a origem de um erro, siga as entradas. O detalhe por coluna depende dos metadados enviados.
# Compartilhar
## Padrões de compartilhamento {4.5.1 4.5.7}
| Padrão | Como funciona | Na AWS |
| Centralizado | Um time cuida de tudo | Um lake, uma conta |
| Data mesh | Cada área publica seus produtos, com regras comuns | Contas por área, SageMaker Catalog e Lake Formation |
| Compartilhar sem copiar | Consumidor lê a origem | Lake Formation entre contas, data sharing |
| Troca com terceiros | Assinatura comercial | AWS Data Exchange |
| Análise conjunta sem revelar dados | Regras limitam o que sai | AWS Clean Rooms |
## Compartilhar: qual mecanismo {4.5.1 4.5.7 2.1.1}
| Entre quem | Mecanismo | Copia? |
| Dois Redshift | Data sharing | Não |
| Contas, sobre o lake | Lake Formation entre contas | Não |
| Áreas da empresa, com pedido e aprovação | SageMaker Catalog | Não |
| Empresas, com contrato e cobrança | Data Exchange, em encerramento até 28/02/2028 | Depende: arquivo, API ou data share |
| Empresas que não podem mostrar os dados uma à outra | Clean Rooms | Não |
| Arquivo avulso, por algumas horas | URL pré-assinada | Sim |
No **Clean Rooms**, as duas empresas fazem a pergunta juntas, e só o total sai:
```desenho
fluxo({"l": (0, 0, "tab", "A loja", "quem comprou", "store"), "b": (0, 1, "tab", "O banco", "quem tem cartão", "store"), "c": (1, .5, "esc", "Clean Rooms", "regras de cada um", "gov"), "r": (2, .5, "graf", "Resultado", "12.430 em comum", "n")}, ["l>c", "b>c", "c>r|só o total"], "A loja não vê os clientes do banco, e o banco não vê os da loja.")
```
# Regras e privacidade
## Manter o dado no país {4.5.5 4.5.3}
Soberania tem três camadas, e a questão costuma testar a que falta:
| Camada | Controle |
| **Impedir** | SCP para limitar regiões e operações, mais controles de destino em cada serviço |
| **Detectar** | Regra do Config: bucket com replicação para fora, snapshot copiado |
| **Comprovar** | CloudTrail, pacotes de conformidade do Config, documentos no AWS Artifact. O Audit Manager não aceita clientes novos desde 2026 |
Com uma SCP que só libera `sa-east-1`, o que passa?
```desenho
grade(["Pedido", "Região da chamada", "Resultado"], [["Criar bucket", "sa-east-1", "+passa"], ["Criar bucket", "us-east-1", "-negado"], ["Criar papel no IAM", "global", "+passa, está na exceção"], ["Ligar réplica para us-east-1", "sa-east-1", "!passa, e o dado sai"]], "A SCP olha onde a chamada foi feita, não para onde o dado vai.")
```
Exemplo parcial de SCP para limitar a região das chamadas nas contas-membro. Revise as exceções necessárias e controle também o destino de réplicas e backups.
```json
{ "Version": "2012-10-17", "Statement": [{
    "Sid": "SoSaoPaulo", "Effect": "Deny",
    "NotAction": ["iam:*", "organizations:*", "route53:*", "cloudfront:*",
                  "support:*", "sts:*"],
    "Resource": "*",
    "Condition": { "StringNotEquals": { "aws:RequestedRegion": ["sa-east-1"] } } }] }
```
`aws:RequestedRegion` avalia a região da **chamada**. Uma chamada à API `PutBucketReplication` feita na região permitida ainda pode configurar uma réplica fora dela. Restrinja a permissão `s3:PutReplicationConfiguration`, revise regras existentes e valide os destinos de backups. Teste tanto uma operação local permitida quanto uma cópia para fora.
## Por onde o dado escapa {4.5.5 4.5.3}
Por onde o dado escapa sem ninguém perceber:
- Replicação do S3 e tabelas globais do DynamoDB.
- Cópia de snapshot do RDS, do Redshift ou do EBS para outra região.
- Cofre do AWS Backup em outra região.
- Chamada a modelo do **Bedrock** com perfil de inferência entre regiões.
- Consulta federada ou data sharing com consumidor em outra região.
Para fechar essas portas:
- Não ligue replicação entre regiões nem cópia de snapshot para fora. O AWS Backup permite fixar os destinos aceitos.
- Use chaves KMS da própria região, sem chave multirregião.
- Uma regra do **AWS Config** detecta o que escapar, e o **Control Tower** aplica esses controles em várias contas.
## Classificar e reter {2.3.5 4.5.7}
| Classe | Exemplo | Controle mínimo |
| Pública | Catálogo de produtos | Integridade |
| Interna | Vendas por loja | Acesso por papel |
| Confidencial | Cadastro de clientes | KMS próprio, coluna restrita, auditoria |
| Restrita | Saúde, biometria | Tudo acima, conta separada, acesso com prazo |
Para cada classe, defina quanto tempo **deve** guardar e quando **deve** apagar. Com cinco anos de guarda:
```desenho
linha([("Dia 0", "O arquivo chega", "Object Lock começa a contar", "store"), ("Até 5 anos", "Ninguém apaga", "nem o administrador, em modo compliance", "gov"), ("5 anos", "A trava termina", "o arquivo continua lá", "n"), ("Depois", "O Lifecycle apaga", "confira versões antigas e cópias", "move")])
```
## Atender a um pedido de exclusão {4.5.2 4.5.3 2.3.3}
A LGPD dá à pessoa o direito de pedir que os dados dela sejam apagados. Em um data lake, um `DELETE` não basta. Onde ela ainda aparece?
```desenho
grade(["Lugar", "Depois do DELETE", "O que resolve"], [["Tabela Iceberg, hoje", "+não aparece", ""], ["Snapshot de ontem", "-ainda aparece", "VACUUM, depois da retenção"], ["Versão antiga no S3", "-ainda aparece", "Lifecycle nas versões"], ["Backup e quarentena", "-ainda aparece", "Processo próprio, com prazo"]])
```
1. Ache onde a pessoa está. A linhagem e o catálogo mostram as cópias.
2. Em tabela Iceberg, rode `DELETE` pelo identificador.
3. Verifique se `OPTIMIZE` reescreveu os arquivos com exclusões. Remova referências vencidas e órfãos com `VACUUM`, respeitando a retenção.
4. Confira versões antigas no S3, backups e quarentena.
5. Registre o que foi feito.
Uma alternativa é cifrar os dados de cada pessoa com uma chave própria. Apagada a chave, todas as cópias ficam ilegíveis.
## Modelos de governança {4.5.7}
Quem decide o quê, em cada modelo:
```desenho
grade(["Decisão", "Centralizado", "Descentralizado", "Federado"], [["Quais são as classes de dado", "+centro", "!cada área", "+centro"], ["Quem acessa esta tabela", "+centro", "!cada área", "!cada área"]], "No federado, a regra é uma só e quem aplica é a área.")
```
| Modelo | Quem decide | Vantagem | Risco |
| Centralizado | Um time de dados | Padrão único | Vira fila |
| Descentralizado | Cada área | Rápido | Cada um faz de um jeito |
| **Federado** | O centro define regras, as áreas executam | Equilíbrio | Exige automação |
Um quadro de governança responde a seis perguntas: quem é o dono, o que significa, qual a qualidade, quem acessa, por quanto tempo fica e de onde veio.
| Papel | Responsabilidade |
| Dono do dado | Responde pelo negócio e aprova acesso |
| Curador (**steward**) | Cuida da definição e da qualidade |
| Custodiante | Opera a plataforma |
| Consumidor | Usa dentro da regra |
# Na hora da prova
## Pegadinhas deste tema
- **DataZone** é o nome da base do SageMaker Catalog. Os dois nomes podem aparecer.
- **Publicar não dá acesso.** É preciso assinar e ser aprovado.
- **“Catálogo para Athena”** é o do Glue, mesmo que a questão fale em “catálogo de dados da empresa”.
- **SCP** limita identidades nas contas-membro, inclusive o usuário raiz. Não alcança a conta de gerenciamento nem papéis vinculados a serviços.
- **Criptografia não resolve soberania.** Dado cifrado em outra região continua fora do país.
