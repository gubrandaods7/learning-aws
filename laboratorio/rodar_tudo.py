"""Executa todos os laboratórios e guarda a saída de cada um em saidas/. Uso: python3 rodar_tudo.py"""
import pathlib, subprocess, sys
aqui = pathlib.Path(__file__).parent; (aqui / "saidas").mkdir(exist_ok=True)
for f in sorted(aqui.glob("[0-9][0-9]_*.py")):
    r = subprocess.run([sys.executable, f.name], cwd=aqui, capture_output=True, text=True)
    if r.returncode: print("FALHOU", f.name, r.stderr.strip().splitlines()[-1:]); continue
    (aqui / "saidas" / f"{f.stem}.txt").write_text(r.stdout[r.stdout.index("@@"):], "utf-8"); print("ok    ", f.name)
