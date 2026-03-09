from xhtml2pdf import pisa
from datetime import datetime

with open("template-relatorio/relatorio_auditoria.html", "r", encoding="utf-8") as f:
    html = f.read()

# 1. Obtemos a data e hora atual
agora = datetime.now()
# 2. Formatamos a data e hora para um formato legível
data_hora_formatada = agora.strftime("%d/%m/%Y %H:%M:%S")

# 3. Substituímos o placeholder no template HTML
html = html.replace("{data_hora_geracao}",data_hora_formatada)

with open("template-relatorio/saida.pdf", "wb") as output:
    pisa.CreatePDF(html, dest=output)