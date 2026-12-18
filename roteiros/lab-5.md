# Orquestrar com Step Functions
## O que você monta
Um fluxo que roda o job do Glue, confere o resultado no Athena, decide e avisa.
```desenho
fluxo({"p": (0, 0, "eng", "Prata", "job do Glue, com .sync", "proc"), "c": (1, 0, "lupa", "Confere", "dados no Athena", "proc"), "d": (2, 0, "filtro", "Decide", "passou no teste?", "gov"), "o": (3, 0, "ok", "Pronto", "", "store"), "a": (2, 1, "sino", "Avisa", "SNS", "bad")}, ["p>c", "c>d", "d>o|sim", "d>a|não|r"], "Uma falha no job ou na consulta também cai em Avisa. No console, o mesmo desenho aparece com cada etapa pintada de verde ou vermelho.", gy=46)
```
| Item | Valor |
| Tempo | 3 horas |
| Custo | O do job do Glue, perto de US$ 0,05 por execução |
| Temas | 17 |
## 1. A definição {1.3.1 1.3.3 3.1.1}
```arquivo
laboratorio/aws/fluxo.asl.json
```
## 2. Criar e rodar {1.3.2 4.1.4}
Crie no console do IAM o papel `fluxo-lab`, com confiança em `states.amazonaws.com` e permissão para: iniciar e acompanhar o job do Glue, rodar consultas no workgroup `lab`, ler o catálogo, ler e gravar no bucket, usar a chave e publicar no tópico. O próprio editor do Step Functions gera boa parte dessa política se você deixar que ele crie o papel.
```bash
TOPICO=arn:aws:sns:us-east-1:$CONTA:avisos-lab
sed "s|TOPICO|$TOPICO|" fluxo.asl.json > /tmp/fluxo.json
aws stepfunctions create-state-machine --name carga-loja --type STANDARD \
  --role-arn arn:aws:iam::$CONTA:role/fluxo-lab --definition file:///tmp/fluxo.json
FLUXO=arn:aws:states:us-east-1:$CONTA:stateMachine:carga-loja
aws stepfunctions start-execution --state-machine-arn $FLUXO --name teste-1
aws stepfunctions describe-execution --execution-arn arn:aws:states:us-east-1:$CONTA:execution:carga-loja:teste-1 --query status
```
Mantenha o bookmark do Lab 4. Mesmo sem arquivos novos, o Athena verifica a prata. A consulta devolve `0` se há pelo menos 299.999 linhas, com IDs únicos e sem nulos em `venda_id` e `valor`. Só contar repetições aprovaria até uma tabela vazia. O mínimo vale para os dados deste laboratório.
## 3. Retomar sem refazer {3.1.2 1.3.2}
No editor do fluxo de teste, troque a consulta por `SELECT 1 AS falha` e salve. Retire `sns:Publish` do papel `fluxo-lab` e inicie outra execução. Ela para em **Avisa**. Devolva a permissão e use **Redrive**. O fluxo retoma em **Avisa**, envia o alerta e segue para **Falhou**, como previsto. Confira no histórico que o Glue e o Athena rodaram uma vez. Restaure a consulta original e inicie uma nova execução para chegar a **Pronto**.
## 4. Disparar sozinho {1.1.6 3.1.9}
Ligue o EventBridge no bucket, em **Properties**. Crie uma regra para `Object Created` com prefixo `bronze/vendas/` e tamanho maior que zero, tendo o fluxo como destino. Envie um CSV no mesmo formato do Lab 2, com um `venda_id` novo e um valor válido. Confira a execução.
Pense antes de ler: e se chegarem 60 arquivos de uma vez? Sessenta execuções, e o job do Glue aceita uma por vez. O `Retry` tenta de novo após 60 e 120 segundos. Se o job ainda estiver ocupado, o fluxo segue para o alerta. Em produção, o melhor seria disparar por um arquivo de controle, no fim da remessa.
## Quebre de propósito
Tire o `.sync` do recurso do Glue. O fluxo segue na hora, e a conferência roda antes do job terminar.
## Você terminou quando
- Desenha este fluxo de memória.
- Explica quando trocaria o Step Functions por MWAA ou por um workflow do Glue.
- A regra do EventBridge está **desativada**, se não for usar.
