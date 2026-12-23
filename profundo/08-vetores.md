# Do documento à resposta
## Uma base de conhecimento por dentro {2.4.6 1.2.10}
```desenho
fluxo({"d": (0, 0, "arq", "Documentos", "S3 e outras fontes", "store"), "c": (1, 0, "caixa", "Pedaços", "300 tokens, com sobra", "proc"), "e": (2, 0, "ia", "Embedding", "texto vira números", "proc"), "v": (3, 0, "db", "Índice", "HNSW", "store"), "p": (1, 1, "user", "Pergunta", "do usuário", "n"), "q": (2, 1, "ia", "Embedding", "o mesmo modelo", "proc"), "m": (4, .5, "ia", "Modelo", "responde com as fontes", "proc")}, ["d>c", "c>e", "e>v", "p>q", "q>v", "v>m|5 melhores"], "Em cima, a preparação, que roda quando um documento muda. Embaixo, a pergunta, que roda a cada uso. As duas usam o mesmo modelo de embedding.")
```
O nome disso é **RAG**: buscar primeiro, gerar depois. O modelo responde com base nos trechos encontrados, e não só no que aprendeu no treino. Na base de conhecimento do Bedrock, duas chamadas cobrem o uso:
| API | Devolve |
| `Retrieve` | Só os trechos, com a nota de semelhança e a origem |
| `RetrieveAndGenerate` | A resposta pronta, com as citações |
Quando um documento muda no S3, é preciso **sincronizar** a fonte. O trabalho de ingestão processa só o que é novo, mudou ou foi apagado.
Para buscar só em parte dos documentos, como os de um ano ou de uma área, use **metadados**: um arquivo `contrato.pdf.metadata.json` ao lado do original, e um filtro na consulta.
## RAG, ajuste fino ou prompt? {1.2.10}
| Necessidade | Caminho |
| Responder com documentos que mudam toda semana | RAG |
| Mudar o estilo ou ensinar um formato muito específico | Ajuste fino |
| Tarefa simples, com poucas regras | Só o prompt, com exemplos |
| Citar a fonte da resposta | RAG |
“Treinar o modelo com os documentos” é a alternativa errada mais comum: é caro, demora e envelhece no dia seguinte.
# Medir semelhança
## Três formas de medir distância {2.1.8}
| Medida | Compara | Operador no pgvector | Use quando |
| Cosseno | Só a direção | `<=>` | Texto. É a escolha comum |
| Produto interno | Direção e tamanho | `<#>` | Vetores já normalizados: mais rápida e com o mesmo resultado do cosseno |
| Euclidiana (L2) | Posição no espaço | `<->` | Imagem e medidas físicas |
O índice só funciona com a medida para a qual foi criado. Criar com `vector_cosine_ops` e consultar com `<->` faz o banco ignorar o índice e varrer tudo.
## Ajustar HNSW e IVF {2.1.8 2.1.3 2.4.5}
```sql
-- HNSW: m = ligações por ponto; ef_construction = capricho ao construir
CREATE INDEX ON trechos USING hnsw (embedding vector_cosine_ops)
  WITH (m = 16, ef_construction = 64);
SET hnsw.ef_search = 100;                -- maior: acha melhor, demora mais

-- IVFFlat: lists = grupos; probes = quantos grupos visitar
CREATE INDEX ON trechos USING ivfflat (embedding vector_cosine_ops) WITH (lists = 1000);
SET ivfflat.probes = 30;

SELECT id, texto FROM trechos
WHERE vigente                            -- filtro comum junto com a busca
ORDER BY embedding <=> $1 LIMIT 5;
```
Os dois índices são **aproximados**: podem deixar passar um vizinho verdadeiro. O quanto acertam se chama **recall**. Sem índice, a busca é exata e lenta, o que é aceitável até algumas dezenas de milhares de vetores.
| A questão diz | Escolha |
| Menor latência e maior precisão, memória disponível | HNSW |
| Criação rápida e pouca memória, dados estáveis | IVF |
| Vetores chegam o tempo todo | HNSW |
| Poucos milhares de linhas | Nenhum índice |
## Quanto espaço os vetores ocupam {2.4.5 2.1.1}
```desenho
conta([("Um vetor", "1.024 dimensões × 4 bytes", "4 KB"), ("Um milhão de trechos", "4 KB × 1.000.000", "4 GB"), ("Com o índice HNSW", "cerca de 1,5 a 2 vezes", "6 a 8 GB"), ("Com metade da precisão", "2 bytes por dimensão", "metade disso")], "Conta aproximada. Para o HNSW ser rápido, o índice precisa caber na memória.")
```
Reduzir o tamanho de cada número chama-se **quantização**. Perde um pouco de precisão e economiza muita memória.
# Escolher o banco
## Onde guardar os vetores {2.1.3 2.1.1}
| Opção | Escolha quando | Latência |
| Aurora PostgreSQL com pgvector | Os vetores convivem com dados relacionais e transação | Milissegundos |
| OpenSearch, em cluster ou Serverless | Busca híbrida, muitos filtros, grande escala | Milissegundos |
| MemoryDB | A menor latência possível, tudo em memória | Poucos milissegundos |
| S3 Vectors | Volume enorme, consulta menos frequente, menor custo | De 100 ms até menos de 1 segundo |
| Neptune Analytics | Vetor junto com relações de um grafo | Milissegundos |
O guia da prova cita dois pelo nome: **HNSW no Aurora PostgreSQL** e **MemoryDB** para chave e valor muito rápido.
# Modelos no pipeline
## Lote ou uma chamada por registro {1.2.10 1.2.4}
| | Sob demanda | Inferência em lote |
| Entrada | Uma chamada por texto | Arquivo JSONL no S3 |
| Prazo | Segundos | Horas. O job tem prazo de 24 a 168 horas, e o padrão é 24 |
| Preço | Cheio | Cerca da metade, nos modelos que aceitam |
| Risco | Limite de chamadas por minuto | Não serve para resposta imediata |
```python
bedrock.create_model_invocation_job(
    jobName="classifica-chamados-2027-01-24", roleArn=papel, modelId=modelo,
    inputDataConfig={"s3InputDataConfig": {"s3Uri": "s3://loja-lake/prata/chamados.jsonl"}},
    outputDataConfig={"s3OutputDataConfig": {"s3Uri": "s3://loja-lake/prata/classificados/"}})
```
No Glue, chamar o modelo linha a linha esgota o limite depressa. Agrupe registros, controle o paralelismo e guarde em cache o que já foi classificado.
## Não deixar o modelo estragar a tabela {1.2.10 3.4.1 4.3.1}
1. **Antes:** retire ou mascare dado pessoal. O **Bedrock Guardrails** detecta e bloqueia, e o Glue também identifica.
2. **Durante:** peça JSON com campos e valores fixos, e use temperatura baixa.
3. **Depois:** valide o JSON, confira se a categoria existe e separe o que falhou para revisão.
4. **Sempre:** guarde modelo, versão do prompt e data em cada linha. Sem isso, ninguém explica por que a classificação mudou.
5. **De tempos em tempos:** compare uma amostra com a resposta de uma pessoa.
## SQL que chama modelo {1.2.10 3.1.4}
Dá para usar modelos sem sair do banco. No Redshift, `CREATE EXTERNAL MODEL` cria uma função que chama o Bedrock. No Aurora, a extensão de machine learning faz o mesmo. Serve para enriquecer alguns milhares de linhas, não bilhões.
## Serviços prontos que aparecem nas alternativas {1.2.10 3.2.2}
| Serviço | Faz | Não faz |
| Textract | Extrai texto, tabelas e formulários de PDF e imagem | Resumir ou interpretar |
| Comprehend | Sentimento, entidades e dados pessoais em texto | Responder perguntas |
| Transcribe | Áudio para texto | Analisar o conteúdo |
| Kendra | Busca pronta em documentos da empresa. Sem clientes novos desde 30/07/2026 | Gerar dados estruturados |
| Amazon Q | Ajuda a escrever SQL, código e a entender a conta. O Q Business não aceita clientes novos, e os plugins de IDE do Q Developer acabam em 30/04/2027. No console, o Q Developer virou o assistente da AWS | Ser etapa de um ETL |
# Na hora da prova
## Pegadinhas deste tema
- **Trocar o modelo de embedding** obriga a refazer todos os vetores.
- **Busca vetorial sempre devolve algo**, mesmo sem relação com a pergunta. Defina uma nota mínima.
- **DynamoDB e vetores:** a busca vetorial nativa chegou em agosto de 2026. Questões mais antigas tratam o DynamoDB como banco sem vetores, ligado ao OpenSearch por zero-ETL. O guia cita Aurora PostgreSQL e MemoryDB.
- **Permissão:** o modelo não sabe quem pergunta. Filtre por metadado antes de buscar.
- **A prova não cobra treinar modelo.** Cobra escolher o índice, o banco e onde o modelo entra no pipeline.
