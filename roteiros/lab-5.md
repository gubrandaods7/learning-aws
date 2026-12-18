# Orquestrar com Step Functions
## O que você monta
Um fluxo que roda o job do Glue, confere o resultado no Athena, decide e avisa.
```desenho
fluxo({"p": (0, 0, "eng", "Prata", "job do Glue, com .sync", "proc"), "c": (1, 0, "lupa", "Confere", "repetidas no Athena", "proc"), "d": (2, 0, "filtro", "Decide", "zero repetidas?", "gov"), "o": (3, 0, "ok", "Pronto", "", "store"), "a": (2, 1, "sino", "Avisa", "SNS", "bad")}, ["p>c", "c>d", "d>o|sim", "d>a|não|r"], "Uma falha no job ou na consulta também cai em Avisa. No console, o mesmo desenho aparece com cada etapa pintada de verde ou vermelho.", gy=46)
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
Se quiser ver o job trabalhar de verdade, zere o bookmark antes. Senão, ele termina em segundos, sem nada novo.
## 3. Retomar sem refazer {3.1.2 1.3.2}
Tire do papel `fluxo-lab` a permissão de publicar no SNS e force uma falha. O fluxo para em **Avisa**. Devolva a permissão e use **Redrive** na execução: só essa etapa roda de novo.
## 4. Disparar sozinho {1.1.6 3.1.9}
Ligue o EventBridge no bucket, em **Properties**. Crie uma regra para `Object Created` com prefixo `bronze/vendas/` e tamanho maior que zero, tendo o fluxo como destino. Suba um arquivo e veja a execução nascer.
Pense antes de ler: e se chegarem 60 arquivos de uma vez? Sessenta execuções, e o job do Glue aceita uma por vez. É por isso que existe o `Retry` na primeira etapa. Em produção, o melhor seria disparar por um arquivo de controle, no fim da remessa.
## Quebre de propósito
Tire o `.sync` do recurso do Glue. O fluxo segue na hora, e a conferência roda antes do job terminar.
## Você terminou quando
- Desenha este fluxo de memória.
- Explica quando trocaria o Step Functions por MWAA ou por um workflow do Glue.
- A regra do EventBridge está **desativada**, se não for usar.
