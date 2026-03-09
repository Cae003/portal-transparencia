import os
from xhtml2pdf import pisa
from datetime import datetime
from src.pdf.dummyrender import DummyRenderer
from src.pdf.carregardados import load_document_data
from src.pdf.identificacaorender import IdentificacaoRenderer
from src.pdf.sumariorenderer import SumarioRenderer
from src.pdf.resumorender import ResumoRender
from src.pdf.criteriosrender import CriteriosRender
from src.pdf.salvarpdf import SavePDF


# importe os outros renderers conforme necessário

TEMPLATE_DIR = "template-relatorio\\"
RELATORIO_DIR = "output-relatorio\\"

RENDERERS = {
    "0-header.tex": DummyRenderer,
    "1-identificacao.tex": IdentificacaoRenderer,
    "2-sumario.tex": SumarioRenderer,
    "3-resumo.tex": ResumoRender,
    "4-detalhamento.tex": DummyRenderer,
    "5-criterios.tex": CriteriosRender,
    "6-pontos-atencao.tex": DummyRenderer,
    "99-footer.tex": DummyRenderer,
    
    # etc.DummyRenderer
}


def gerar_pdf(id_auditoria):
    data = load_document_data(id_auditoria)
    tex_code = build_document(data)

    #print(tex_code)

    # 1. Obtemos a data e hora atual
    agora = datetime.now()
    # 2. Formatamos a data e hora para um formato legível
    data_hora_formatada = agora.strftime("%d/%m/%Y %H:%M:%S")

    # 3. Substituímos o placeholder no template HTML
    tex_code = tex_code.replace("{data_hora_geracao}",data_hora_formatada)

    with open(RELATORIO_DIR + "saida.pdf", "wb") as output:
        pisa.CreatePDF(tex_code, dest=output)

    SavePDF(id_auditoria)


def build_document(data_dict):
    sections = []

    for filename in sorted(os.listdir(TEMPLATE_DIR)):
        section_key = filename
        template_path = os.path.join(TEMPLATE_DIR, filename)

        RendererClass = RENDERERS.get(section_key)
        if not RendererClass:
            print(f"Sem renderer para {section_key}, pulando.")
            continue

        renderer = RendererClass(template_path)
        rendered = renderer.render(data_dict.get(section_key, {}))
        sections.append(rendered)

    return '\n'.join(sections)

if __name__ == "__main__":
    gerar_pdf(id_auditoria=121)