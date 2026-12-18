"""Tema 19. Quanto custa o caminho até o S3, e o modelo de rede conferido com cfn-lint."""
import subprocess, pathlib
#@ conta
GB = 20_000                                    # o job move 20 TB por mês com o S3
HORAS, NAT_HORA, NAT_GB = 730, 0.045, 0.045    # preços de referência em us-east-1
pelo_nat = HORAS * NAT_HORA + GB * NAT_GB
gateway  = 0.0                                 # endpoint de gateway não cobra hora nem GB
interface = HORAS * 0.01 * 2 + GB * 0.01       # em 2 zonas, como referência
#@
print("@@ conta")
for n, v in (("pelo NAT gateway", pelo_nat), ("endpoint de interface", interface), ("endpoint de gateway", gateway)): print(f"{n:24} US$ {v:8.2f} por mês")
print("@@ lint")
r = subprocess.run(["cfn-lint", str(pathlib.Path(__file__).parent / "modelos/rede.yaml")], capture_output=True, text=True); print("cfn-lint:", "nenhum erro" if r.returncode == 0 else r.stdout)
