# Do documento à resposta
## Uma pergunta, passo a passo {2.4.6 1.2.10}
O cliente pergunta: **“posso devolver um produto que já abri?”**. A base busca os trechos mais parecidos e entrega só os melhores ao modelo:
```desenho
grade(["Trecho encontrado", "Origem", "Nota", "Vai para o modelo?"], [["Produto com embalagem violada pode ser trocado em 7 dias", "trocas.pdf", "+0,86", "+sim"], ["O prazo conta a partir da entrega", "trocas.pdf", "+0,79", "+sim"], ["O frete da devolução é por conta da loja", "frete.pdf", "+0,71", "+sim"], ["Horário de atendimento das lojas", "lojas.pdf", "~0,22", "~não"]], "Exemplo ilustrativo. O modelo responde com base nos trechos e cita de onde vieram.")
```
O nome disso é **RAG**: buscar primeiro, gerar depois. As **bases de conhecimento** do Bedrock cuidam de tudo: leem a origem, cortam em pedaços, geram os vetores, gravam no banco e buscam. Duas chamadas cobrem o uso:
| API | Devolve |
| `Retrieve` | Só os trechos, com a nota e a origem |
| `RetrieveAndGenerate` | A resposta pronta, com as citações |
Quando um documento muda no S3, é preciso **sincronizar** a fonte. A ingestão processa só o que é novo, mudou ou foi apagado.
## Escolher o tamanho do pedaço {2.4.6 1.2.10}
Um manual tem sete frases: 1 e 2 falam de prazo, 3 a 6 de frete, e a 7 de troca. Cada estratégia corta em um lugar:
```desenho
fita([("Tamanho fixo", "+1_2_3 +3_4_5 +5_6_7", "repete a borda"), ("Semântica", "=1_2 =3_4_5_6 =7", "corta por assunto"), ("Sem corte", "1_2_3_4_5_6_7", "um vetor só")])
```
| Estratégia | Quando |
| Tamanho fixo, com sobra | Começo de projeto, texto corrido. O padrão do Bedrock é cerca de 300 tokens |
| Semântica | Texto que mistura temas. Custa mais para processar |
| Hierárquica | Manuais e contratos longos: pedaços pequenos para achar, grandes para responder |
| Sem corte | Textos já curtos, como perguntas frequentes |
Pedaço grande demais dilui o assunto. Pequeno demais perde o contexto.
## Melhorar uma busca que erra {2.4.6 1.2.10}
| O que acontece | Conserto |
| Traz contrato vencido, ou de outro país | **Filtro por metadado**, com um arquivo `contrato.pdf.metadata.json` ao lado do original |
| Não acha o código `PRD-8841` | **Busca híbrida**, que soma a busca por palavra. Vetor é ruim com códigos |
| O trecho certo vem em 12º lugar | **Reordenação (rerank)**: um segundo modelo lê os 50 melhores e escolhe os 5 |
| Trocou o modelo de embedding e piorou | Refazer **todos** os vetores. Os de modelos diferentes não se comparam |
O filtro por metadado é também o jeito de respeitar **permissão**: o modelo não sabe quem está perguntando.
## RAG, ajuste fino ou prompt? {1.2.10}
```desenho
escolha([("Responder com documentos que mudam toda semana", "RAG", "proc"), ("Citar a fonte da resposta", "RAG", "proc"), ("Mudar o estilo ou ensinar um formato muito específico", "Ajuste fino", "move"), ("Tarefa simples, com poucas regras", "Só o prompt, com exemplos", "n")], ("A necessidade", "O caminho"))
```
“Treinar o modelo com os documentos” é a alternativa errada mais comum: é caro, demora e envelhece no dia seguinte.
# Buscar rápido
## Três formas de medir distância {2.1.8}
Um vetor simplificado, com dois números. A pergunta é `(1, 1)`. Qual documento está mais perto?
```desenho
grade(["Documento", "Vetor", "Cosseno (maior é melhor)", "Euclidiana (menor é melhor)"], [["A, mesmo assunto", "(3, 3)", "+1,00", "2,83"], ["B, outro assunto", "(1, 0)", "0,71", "+1,00"]], "O cosseno escolhe A, que aponta para o mesmo lado da pergunta. A euclidiana escolhe B, só porque está perto. Para texto, a direção é o que importa.")
```
| Medida | Operador no pgvector | Use quando |
| Cosseno | `<=>` | Texto. É a escolha comum |
| Produto interno | `<#>` | Vetores já normalizados: mais rápida e com o mesmo resultado do cosseno |
| Euclidiana (L2) | `<->` | Imagem e medidas físicas |
O índice só funciona com a medida para a qual foi criado. Criar com `vector_cosine_ops` e consultar com `<->` faz o banco ignorar o índice e varrer tudo.
## Índices vetoriais: HNSW ou IVF {2.1.8 2.1.3 2.4.5}
| | IVF (no pgvector, IVFFlat) | HNSW |
| Ideia | Agrupa vetores em listas e varre as mais próximas | Navega por vizinhos em camadas |
| Precisão e velocidade de busca | Boa | Melhor, em geral |
| Memória e tempo de criação | Menores | Maiores |
| Vetores chegam o tempo todo | Perde qualidade; convém recriar | Aceita bem |
| Precisa de dados antes de criar | Sim, para achar os centros | Não |
Com poucos milhares de linhas, **nenhum índice** é a melhor escolha: a busca exata já é rápida.
```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE trechos (id uuid PRIMARY KEY, texto text, vigente boolean, embedding vector(1024));
CREATE INDEX ON trechos USING hnsw (embedding vector_cosine_ops);

SELECT texto FROM trechos
WHERE vigente                            -- filtro comum junto com a busca
ORDER BY embedding <=> $1 LIMIT 5;
```
## Ajustar HNSW e IVF: o recall {2.1.8 2.4.5}
Os índices são **aproximados**: trocam um pouco de acerto por muita velocidade. O acerto se chama **recall**:
```desenho
fita([("Os 5 mais próximos", "+A +B +C +D +E", "a verdade"), ("O índice achou", "=A =B =C =D ~F", "4 de 5, recall de 80%")])
```
| Para acertar mais | HNSW | IVFFlat |
| Na consulta | Subir `hnsw.ef_search` | Subir `ivfflat.probes`, os grupos visitados |
| Na criação | Subir `m` (ligações por ponto, 16 por padrão) e `ef_construction` (64) | Ajustar `lists`, o número de grupos |
Todos cobram em tempo ou memória.
## Quanto espaço os vetores ocupam {2.4.5 2.1.1}
```desenho
conta([("Um vetor", "1.024 dimensões × 4 bytes", "4 KB"), ("Um milhão de trechos", "4 KB × 1.000.000", "4 GB"), ("Com o índice HNSW", "cerca de 1,5 a 2 vezes", "6 a 8 GB"), ("Com metade da precisão", "2 bytes por dimensão", "3 a 4 GB")], "Conta aproximada. Para o HNSW ser rápido, o índice precisa caber na memória.")
```
Reduzir o tamanho de cada número chama-se **quantização**. Perde um pouco de precisão e economiza muita memória.
## Onde guardar os vetores {2.1.3 2.1.1}
| Opção | Escolha quando | Latência |
| Aurora PostgreSQL com pgvector | Os vetores convivem com dados relacionais e transação | Milissegundos |
| OpenSearch, em cluster ou Serverless | Busca híbrida, muitos filtros, grande escala | Milissegundos |
| MemoryDB | A menor latência possível, tudo em memória | Poucos milissegundos |
| S3 Vectors | Volume enorme, consulta menos frequente, menor custo | De 100 ms até menos de 1 segundo |
| Neptune Analytics | Vetor junto com relações de um grafo | Milissegundos |
O guia da prova cita dois pelo nome: **HNSW no Aurora PostgreSQL** e **MemoryDB** para chave e valor muito rápido.
# Modelos no pipeline
## Usar um modelo como etapa de ETL {1.2.10 3.1.4}
Texto livre entra, colunas saem:
```python
import boto3, json
brt = boto3.client("bedrock-runtime")

def classifica(reclamacao: str) -> dict:
    r = brt.converse(
        modelId=MODELO,
        system=[{"text": "Responda só com JSON: {tema, urgencia de 1 a 5}."}],
        messages=[{"role": "user", "content": [{"text": reclamacao}]}],
        inferenceConfig={"temperature": 0, "maxTokens": 100})
    return json.loads(r["output"]["message"]["content"][0]["text"])

classifica("Cobraram duas vezes o mesmo boleto")     # {"tema": "cobrança", "urgencia": 5}
```
**Boas tarefas:** classificar texto, extrair campos de documentos, resumir, traduzir. **Não use** para o que uma regra ou expressão regular resolve: é mais caro e menos previsível.
Dá para chamar modelos sem sair do banco. No Redshift, `CREATE EXTERNAL MODEL` cria uma função que chama o Bedrock. No Aurora, a extensão de machine learning faz o mesmo. Serve para alguns milhares de linhas, não bilhões.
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
4. **Sempre:** guarde a resposta bruta, o modelo, a versão do prompt e a data. Sem isso, ninguém explica por que a classificação mudou.
5. **De tempos em tempos:** compare uma amostra com a resposta de uma pessoa.
## Serviços prontos que aparecem nas alternativas {1.2.10 3.2.2}
| Serviço | Faz | Não faz |
| Textract | Extrai texto, tabelas e formulários de PDF e imagem | Resumir ou interpretar |
| Comprehend | Sentimento, entidades e dados pessoais em texto | Responder perguntas |
| Transcribe | Áudio para texto | Analisar o conteúdo |
| Kendra | Busca pronta em documentos da empresa. Sem clientes novos desde 30/07/2026, mas continua no guia | Gerar dados estruturados |
| Amazon Q | Ajuda a escrever SQL e código e a entender a conta | Ser etapa de um ETL |
Sobre o **Amazon Q**: o Q Business não aceita clientes novos, e os plugins de IDE do Q Developer acabam em 30/04/2027. No console, o Q Developer virou o assistente da AWS.
# Na hora da prova
## Pegadinhas deste tema
- **Trocar o modelo de embedding** obriga a refazer todos os vetores.
- **Busca vetorial sempre devolve algo**, mesmo sem relação com a pergunta. Defina uma nota mínima.
- **DynamoDB e vetores:** a busca vetorial nativa chegou em agosto de 2026. Questões mais antigas tratam o DynamoDB como banco sem vetores, ligado ao OpenSearch por zero-ETL. O guia cita Aurora PostgreSQL e MemoryDB.
- **Permissão:** filtre por metadado antes de buscar.
- **A prova não cobra treinar modelo.** Cobra escolher o índice, o banco e onde o modelo entra no pipeline.
