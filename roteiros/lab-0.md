# Conta segura, sem susto na fatura
## O que você monta
Uma conta AWS com login protegido, alerta de gasto e a linha de comando pronta. Faça uma vez, antes do Lab 1. Leva cerca de 1 hora.
| Item | Valor |
| Custo | Nenhum |
| Precisa de | Cartão, celular com aplicativo de autenticação |
| Região dos labs | `us-east-1`, entre as mais baratas e completas |
## Proteger a conta {4.1.2 4.1.4}
1. Crie a conta e entre como usuário raiz.
2. Em **Security credentials**, ligue o **MFA** no usuário raiz. Depois disso, não o use mais no dia a dia.
3. Abra o **IAM Identity Center**, ative e crie um usuário para você, com MFA.
4. Crie um conjunto de permissões `AdministratorAccess` e atribua esse usuário à conta. Para estudo serve. Numa empresa, seria menos.
5. Saia e entre de novo pelo endereço do Identity Center.
## Alerta de gasto {1.2.4}
Em **Billing and Cost Management**, crie um orçamento mensal de **US$ 10**, com aviso por e-mail em 50%, 80% e 100%. Criado assim, o orçamento **avisa, não bloqueia**. Existem ações de orçamento, que aplicam uma política IAM ou SCP, mas este lab não usa. Quem evita a conta é a limpeza no fim de cada lab.
## Linha de comando {3.1.3 1.4.3}
```bash
aws configure sso          # cole o endereço do Identity Center; região us-east-1; dê o nome "lab" ao perfil
aws sso login --profile lab
export AWS_PROFILE=lab AWS_REGION=us-east-1 AWS_PAGER=""
aws sts get-caller-identity   # deve mostrar o número da conta e o seu usuário
```
No Windows, use o WSL. Se preferir não instalar nada, o **CloudShell**, no console, já vem com tudo.
Baixe o repositório e gere os dados da loja inventada, usados do Lab 2 em diante:
```bash
git clone https://github.com/gubrandaods7/learning-aws.git
cd learning-aws/laboratorio/aws
python3 gerar_dados.py        # 300 mil vendas, 20 mil clientes, 300 lojas
pip install boto3             # usado no Lab 7
```
## Conferir
- `aws sts get-caller-identity` responde com a sua conta.
- O orçamento aparece na lista, com três avisos.
- A pasta `dados/vendas` tem 60 arquivos.
