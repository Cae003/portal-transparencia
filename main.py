from src.pdf_processor import main as pdf_processor_main
from src.chama_llm import main as chama_llm_main
from src.pdf.gerapdf import gerar_pdf

def main():
    print("\n=== Iniciando processamento do PDF ===\n")
    pdf_processor_main()  # Pega os PDFs só das auditorias que não tiverem data de execução e cria o vectorstore deles
    
    print("\n=== Chamando a LLM ===\n")
    chama_llm_main()      # Preenche a tabela Avaliação com as avaliações das auditorias que não tiverem data de execução e preenche o campo data de execução com a data atual
    
    print("\n=== Gerando PDF final ===\n")
    gerar_pdf(121)        # Usa as avaliações salvas para gerar o PDF e salvar no campo BLOB de acordo com o id_aduitoria passado

if __name__ == "__main__":
    main()