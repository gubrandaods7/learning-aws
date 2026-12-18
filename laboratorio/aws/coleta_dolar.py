"""Busca a cotação do dólar no Banco Central e grava o JSON cru no S3."""
import datetime as dt, json, os, urllib.error, urllib.request
import boto3
s3 = boto3.client("s3")
URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados?formato=json&dataInicial={0}&dataFinal={0}"

def handler(evento, contexto):
    dia = dt.date.fromisoformat(evento["dia"]) if evento.get("dia") else dt.date.today() - dt.timedelta(1)
    try:
        with urllib.request.urlopen(URL.format(dia.strftime("%d/%m/%Y")), timeout=20) as r: dados = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code != 404: raise                                            # 429 e 5xx: a Lambda tenta de novo
        dados = []                                                         # fim de semana e feriado não têm cotação
    if not dados: return {"dia": str(dia), "linhas": 0}
    chave = f"bronze/dolar/dt={dia}/cotacao.json"                          # nome fixo: rodar de novo sobrescreve
    s3.put_object(Bucket=os.environ["BUCKET"], Key=chave, Body="\n".join(json.dumps(x) for x in dados).encode())
    return {"dia": str(dia), "linhas": len(dados), "chave": chave}
