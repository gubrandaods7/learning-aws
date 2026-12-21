# Antes
## Formato da prova
| Item | Valor |
| Questões | 65, das quais 50 valem nota. As outras 15 são teste, e ninguém sabe quais |
| Tempo | 130 minutos. Com o pedido de **ESL +30**, 160 |
| Nota | De 100 a 1.000. Passa com **720** |
| Tipos | Uma certa em quatro, ou duas ou mais certas em cinco ou mais |
| Idioma | Inglês, japonês, coreano ou chinês simplificado |
| Errar | Não desconta. **Nunca deixe em branco** |
| Preço | US$ 150 |
A nota é **do conjunto**: não há mínimo por domínio. Ir mal em um não reprova.
| Domínio | Peso na nota | Equivalente em 50 questões pontuadas |
| 1. Ingerir e transformar | 34% | 17 questões |
| 2. Guardar dados | 26% | 13 |
| 3. Operar e monitorar | 22% | 11 |
| 4. Segurança e governança | 18% | 9 |
A distribuição das 15 questões sem nota é desconhecida. Responda às 65. A nota é calculada em escala, então 720 pontos não equivalem diretamente a 72% de acertos.
## Preparar
1. Peça o **ESL +30** na conta de certificação **antes** de marcar a prova. Vale para quem não tem o inglês como língua nativa.
2. Confira se o nome na conta é **idêntico** ao do documento.
3. Escolha: centro de testes tem menos risco técnico. Em casa, o fiscal fala inglês.
4. Na véspera, rode o teste de sistema no mesmo computador e na mesma rede.
5. Separe documento com foto, físico e válido. Deixe a mesa vazia.
6. Releia só a tabela de decisões. Durma cedo.
## Mudanças recentes que confundem
A AWS publica as mudanças do guia pelo menos um mês antes de elas chegarem à prova, e muitas questões são mais antigas que as novidades abaixo. Quando um limite mudou, prefira a alternativa que funciona tanto com o valor antigo quanto com o novo.
| Assunto | Material antigo | Hoje, em dezembro de 2026 | Na prova |
| Tempo da Lambda | Até 15 minutos | Até 30 minutos, desde 19/11/2026 | Muitas questões usam 15. Tarefa de horas nunca é Lambda |
| BI da AWS | Amazon QuickSight | Amazon Quick | O guia usa os dois nomes. É o mesmo serviço, com o mesmo SPICE |
| Stream com SQL e janelas | Kinesis Data Analytics | Managed Service for Apache Flink | Estado, janela e milissegundos apontam para o Flink |
| Entrega de stream | Kinesis Data Firehose, buffer mínimo de 60 s | Amazon Data Firehose, buffer a partir de 0 s | “Quase tempo real” continua sendo a pista do Firehose |
| Registro do Kinesis | Até 1 MB | Até 10 MiB | A conta de shards não muda: 1 MB/s ou 1.000 registros/s por shard |
| Mensagem do SQS | Até 256 KB | Até 1 MiB, desde agosto de 2025 | Acima do limite, guarde no S3 e envie o endereço |
| Envio físico de dados | Snowball Edge | Fechado a clientes novos desde 7/11/2025. Existe o Data Transfer Terminal | Com rede lenta e prazo curto, o Snowball ainda é a resposta esperada |
| SQL sobre eventos de auditoria | CloudTrail Lake | Fechado a clientes novos desde 31/05/2026 | Continua no guia (4.4.3): SQL centralizado sobre eventos de várias contas |
| Ler parte de um objeto com SQL | S3 Select | Sem clientes novos, assim como o S3 Object Lambda | Prefira Athena para consultar e Lambda para transformar |
| Função Python no Redshift | UDF em Python | Sem suporte desde 30/06/2026 | A alternativa é a função Lambda, chamada pelo SQL |
| Desempenho do RDS | Performance Insights | CloudWatch Database Insights | Os dois nomes levam à mesma resposta: carga por consulta |
| Classe barata de log | CloudWatch Logs Infrequent Access | Essentials | Mesma classe: ingestão mais barata, sem filtro de métrica nem assinatura |
| Lifecycle do S3 | Move objeto de qualquer tamanho | Desde set/2024, abaixo de 128 KB não muda de classe por padrão | “Nada mudou de classe” em bucket de arquivos pequenos tem essa causa |
| SSE-C | Opção comum | Desligada por padrão em bucket novo desde abril de 2026 | Para manter a chave fora da AWS, continua valendo, assim como a criptografia no cliente |
| Nós do Redshift | DC2 e RA3 | RG, com Graviton, desde maio de 2026 | “Separar armazenamento e computação” é RA3, RG ou Serverless |
| Catálogo de negócio | Amazon DataZone | SageMaker Catalog, no SageMaker Unified Studio | O guia usa SageMaker Catalog. O DataZone é a base dele |
# Durante
## Ritmo
| Tempo, com 160 minutos | Você deve estar na questão |
| 50 min | 20 |
| 100 min | 40 |
| 145 min | 60 |
| 160 min | 65, com as marcadas revistas |
Passou de 3 minutos em uma questão: responda, marque e siga. Uma questão difícil vale o mesmo que uma fácil.
## Quando travar entre duas
- Qual delas **atende ao critério** da última frase? A outra costuma funcionar, mas com mais esforço ou custo.
- Qual usa **menos peças**? Cada serviço a mais precisa de um motivo no enunciado.
- Qual **ignora** uma restrição, como “sem cópia” ou “sem mudar o código”?
- Só troque a resposta na revisão se achar um **motivo concreto**. Dúvida não é motivo.
# Depois
## Passou, ou ainda não
**Passou:** baixe o selo, atualize currículo e LinkedIn, e guarde o voucher de 50% para a próxima prova da AWS.
**Não passou:** anote no mesmo dia os assuntos de que lembra. O relatório mostra em que domínios ficou abaixo. Há uma espera de 14 dias para tentar de novo, e a taxa é cobrada outra vez.
