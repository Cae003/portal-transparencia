from src.btcu.webscrapping_btcu import main as webscrapping_btcu_main
from src.btcu.btcu_pdf_processor import main as btcu_pdf_processor_main
from src.btcu.avaliador_btcu import main as avaliador_btcu_main

def main():
    print("\n=== Iniciando WebScrapping dos Boletins ===\n")
    webscrapping_btcu_main()  # Pega os PDFs dos Boletins da semana atual direto do site do TCU
    
    print("\n=== Transformando PDF's em Bancos Vetoriais ===\n")
    btcu_pdf_processor_main()      # Transforma cada um dos Boletins em um banco vetorial
    
    print("\n=== Enviando Prompt Completo para LLM ===\n")
    avaliador_btcu_main()        # Passa por cada 1 dos banco vetorias pegando as melhores chunks e mandando para LLM junto com o prompt principal

if __name__ == "__main__":
    main()