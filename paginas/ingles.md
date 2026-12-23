# A última frase
## O critério decide a resposta
A prova não tem versão em português. A boa notícia: o inglês dela se repete. Quase toda questão termina com um critério, e ele elimina metade das alternativas.
| Em inglês | Quer dizer | Costuma apontar para |
| with the LEAST operational overhead | Com o menor esforço de operação | Serverless e gerenciado. Elimina EC2 e código próprio |
| MOST cost-effectively | Com o menor custo | Pagar pelo uso, Spot, lifecycle, ler menos |
| with the LEAST development effort | Com o menor esforço de programação | Recurso pronto do serviço |
| with the LEAST latency, lowest latency | Com o menor atraso | Streaming, memória, enhanced fan-out |
| in near real time | Quase em tempo real | Firehose, zero-ETL, microlote |
| in real time | Em tempo real | Data Streams, Flink, Lambda |
| without changing the application code | Sem mudar o código | Proxy, endpoint, configuração |
| with minimal downtime | Com parada mínima | DMS com CDC, réplica |
| highly available, fault tolerant | Alta disponibilidade, tolera falha | Várias zonas, filas, novas tentativas |
| MOST securely, least privilege | Da forma mais segura | Papel IAM, política mínima, endpoint de VPC |
| Choose TWO | Escolha duas | As duas precisam estar certas. Não há meio ponto |
## Começos de frase
| Em inglês | O que a questão quer |
| A data engineer needs to… | O requisito vem a seguir |
| The company wants to ensure that… | Regra que não pode ser quebrada |
| …must not… | Restrição. Sublinhe |
| What is the MOST likely cause? | Diagnóstico, não solução |
| Which combination of steps will meet these requirements? | Mais de uma resposta |
| What should the data engineer do FIRST? | A primeira ação, não a melhor no geral |
| The solution must be able to handle… | Escala ou volume |
# Vocabulário
## Verbos e termos técnicos
| Em inglês | Em português |
| to ingest, ingestion | trazer dados para dentro |
| to stage, staging area | guardar provisoriamente antes da carga |
| to query | consultar |
| to load, to unload | carregar, descarregar |
| to enforce | impor, obrigar |
| to grant, to revoke | conceder, retirar permissão |
| to retain, retention | guardar por um prazo |
| to replay | processar de novo eventos passados |
| to backfill | preencher dados de períodos antigos |
| to throttle, throttling | limitar por excesso de chamadas |
| to scale out, to scale up | acrescentar máquinas, usar máquina maior |
| to provision | reservar capacidade |
| to rotate credentials | trocar senha ou chave periodicamente |
| to mask, to redact | mascarar, remover dado sensível |
| to encrypt at rest, in transit | cifrar armazenado, em trânsito |
| to deduplicate | remover repetidos |
| to troubleshoot | diagnosticar |
## Palavras que enganam
| Em inglês | Cuidado |
| eventually | No fim, com o tempo. Não é “eventualmente” |
| actual | Real. “Atual” é *current* |
| to assume a role | Assumir um papel, usar as permissões dele |
| to attach a policy | Associar uma política |
| idle | Parado, sem uso |
| stale data | Dado desatualizado |
| skewed | Distribuído de forma desigual |
| ad hoc query | Consulta avulsa, de vez em quando |
| bursty, spiky traffic | Tráfego com picos |
| petabyte-scale | Em escala de petabytes: pense em S3 e Redshift |
| on premises | No datacenter da empresa |
| legacy application | Aplicação antiga, que não se quer mudar |
| granular, fine-grained access | Acesso por linha e coluna: Lake Formation |
# Na prática
## Como ler uma questão em inglês em 2 minutos
1. Vá direto à **última frase** e ache o critério em maiúsculas.
2. Volte ao começo e marque três coisas: **origem**, **volume ou prazo**, **restrição**.
3. Leia as alternativas procurando a **diferença** entre elas. Em geral, muda uma palavra.
4. Elimine o que não atende a um requisito. Depois, aplique o critério ao que sobrou.
5. Não achou? Responda, marque para revisão e siga.
A prova usa **nomes curtos** para alguns serviços da AWS. O botão de ajuda traz a lista com os nomes completos.
Os **simulados 2 e 3** deste site são em inglês. Faça-os só depois de terminar os temas, com o tempo correndo.
