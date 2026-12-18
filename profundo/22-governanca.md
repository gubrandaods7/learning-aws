# SageMaker Unified Studio
## Como as peças se encaixam {4.1.7 4.5.6 2.2.6}
```desenho
fluxo({"d": (0, 0, "globo", "Domínio", "a empresa", "gov"), "u": (1, 0, "pasta", "Unidade de domínio", "Crédito", "gov"), "p": (2, 0, "user", "Projeto", "Risco PJ", "gov"), "f": (3, 0, "eng", "Ferramentas", "SQL, notebook, ETL", "proc"), "c": (2, 1, "livro", "Catálogo", "ativos publicados", "store"), "m": (3, 1, "tag", "Perfil do projeto", "o que já vem pronto", "n")}, ["d>u", "u>p", "p>f", "p>c|publica e assina", "m>f"], "O acesso a dados é dado ao projeto, não à pessoa. Quem entra no projeto herda, e quem sai perde.", gy=46)
```
| Peça | Detalhe que cai |
| Login | Pelo IAM Identity Center, SAML ou identidade do IAM |
| Contas associadas | Outras contas publicam no mesmo catálogo, depois de aceitar o convite |
| Perfil de projeto | Define quais ferramentas o projeto recebe ao nascer |
| Política de autorização | Na unidade de domínio: quem pode criar projeto, glossário e subunidade |
| Papéis no projeto | Dono administra; colaborador trabalha |
## O que melhora um ativo no catálogo {2.2.6 4.5.6}
1. **Nome de negócio** e descrição. O serviço sugere os dois com IA, e o dono revisa.
2. Termos do **glossário**, ligados a colunas.
3. **Formulário de metadados**: dono, classificação, prazo de atualização.
4. **Nota de qualidade**, vinda do Glue Data Quality.
5. **Linhagem**, capturada dos jobs.
A **fonte de dados** do projeto importa tabelas do Glue e do Redshift por agenda, e as mudanças de schema viram versões novas do ativo.
## Catálogo técnico e de negócio, lado a lado {2.2.2 2.2.6 2.2.1}
| | Glue Data Catalog | SageMaker Catalog |
| Pergunta | Como leio esta tabela? | O que existe, posso confiar, como peço? |
| Usuário | Athena, Glue, EMR, Redshift | Pessoas |
| Guarda | Schema, local, partições | Descrição, dono, glossário, qualidade, linhagem |
| Permissão | Lake Formation | Assinatura com aprovação |
| Um substitui o outro? | Não. O segundo se apoia no primeiro | Não |
# Linhagem
## Duas linhagens, dois usos {2.4.4}
| | SageMaker Catalog | SageMaker ML Lineage Tracking |
| Acompanha | Tabelas, colunas, jobs, painéis | Dados de treino, experimentos, modelos, endpoints |
| Como captura | Sozinho, do Glue e do Redshift, e por eventos **OpenLineage** | Sozinho, dos jobs do SageMaker |
| Responde | “Se eu mudar esta coluna, o que quebra?” | “Com que dados este modelo foi treinado?” |
**OpenLineage** é um padrão aberto. Com ele, Airflow, dbt e Spark de fora da AWS também aparecem no grafo.
# Regras e privacidade
## Manter o dado no país {4.5.5 4.5.3}
Soberania tem três camadas, e a questão costuma testar a que falta:
| Camada | Controle |
| **Impedir** | SCP com `aws:RequestedRegion`, política do Control Tower |
| **Detectar** | Regra do Config: bucket com replicação para fora, snapshot copiado |
| **Comprovar** | CloudTrail, relatório do Audit Manager, documentos no AWS Artifact |
Por onde o dado escapa sem ninguém perceber:
- Replicação do S3 e tabelas globais do DynamoDB.
- Cópia de snapshot do RDS, do Redshift ou do EBS para outra região.
- Cofre do AWS Backup em outra região.
- Chamada a modelo do **Bedrock** com perfil de inferência entre regiões.
- Consulta federada ou data sharing com consumidor em outra região.
## Classificar e reter {2.3.5 4.5.7}
| Classe | Exemplo | Controle mínimo |
| Pública | Catálogo de produtos | Integridade |
| Interna | Vendas por loja | Acesso por papel |
| Confidencial | Cadastro de clientes | KMS próprio, coluna restrita, auditoria |
| Restrita | Saúde, biometria | Tudo acima, conta separada, acesso com prazo |
Para cada classe, defina quanto tempo **deve** guardar e quando **deve** apagar. As duas obrigações existem, e o lifecycle com Object Lock atende a ambas.
## Modelos de governança {4.5.7}
| Modelo | Quem decide | Vantagem | Risco |
| Centralizado | Um time de dados | Padrão único | Vira fila |
| Descentralizado | Cada área | Rápido | Cada um faz de um jeito |
| **Federado** | O centro define regras, as áreas executam | Equilíbrio | Exige automação |
Um quadro de governança responde a seis perguntas: quem é o dono, o que significa, qual a qualidade, quem acessa, por quanto tempo fica e de onde veio.
| Papel | Responsabilidade |
| Dono do dado | Responde pelo negócio e aprova acesso |
| Curador (*steward*) | Cuida da definição e da qualidade |
| Custodiante | Opera a plataforma |
| Consumidor | Usa dentro da regra |
## Compartilhar: qual mecanismo {4.5.1 4.5.7 2.1.1}
| Entre quem | Mecanismo | Copia? |
| Dois Redshift | Data sharing | Não |
| Contas, sobre o lake | Lake Formation entre contas | Não |
| Áreas da empresa, com pedido e aprovação | SageMaker Catalog | Não |
| Empresas, com contrato e cobrança | Data Exchange | Depende: arquivo, API ou data share |
| Empresas que não podem mostrar os dados uma à outra | Clean Rooms | Não |
| Arquivo avulso, por algumas horas | URL pré-assinada | Sim |
# Na hora da prova
## Pegadinhas deste tema
- **DataZone** é o nome da base do SageMaker Catalog. Os dois nomes podem aparecer.
- **Publicar não dá acesso.** É preciso assinar e ser aprovado.
- **“Catálogo para Athena”** é o do Glue, mesmo que a questão fale em “catálogo de dados da empresa”.
- **SCP não alcança a conta de gerenciamento** da organização.
- **Criptografia não resolve soberania.** Dado cifrado em outra região continua fora do país.
