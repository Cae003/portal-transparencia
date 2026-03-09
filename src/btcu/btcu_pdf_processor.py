import os, sys, configparser, unicodedata, re, logging
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from pdf_processor import PDFProcessor

# Silenciar logs de bibliotecas externas
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("faiss").setLevel(logging.WARNING)
logging.basicConfig(level=logging.WARNING)

def sanitize_name(nome: str) -> str:
    """
    Remove acentos e caracteres inválidos do nome para Windows.
    """
    # Remove acentos
    nome = unicodedata.normalize('NFKD', nome).encode('ASCII', 'ignore').decode('ASCII')
    # Substitui espaços e caracteres inválidos por _
    nome = re.sub(r'[\\/*?:"<>| ]+', '_', nome)
    return nome

class BTCU_PDFProcessor(PDFProcessor):
    """
    Classe responsável por gerar o banco vetorial FAISS dos boletins do BTCU.
    Herda o processamento base da classe PDFProcessor.
    """

    def __init__(self, config_path: str, pasta_btcu, pasta_saida):
        self.config_path = config_path
        self.config = self.load_config()
        self.apikey_GPT = self.config.get("CONFIGURACAO", "apikey_GPT", fallback=None)
        super().__init__(self.apikey_GPT)
        self.pasta_btcu = pasta_btcu
        self.pasta_saida = pasta_saida

    def load_config(self) -> configparser.ConfigParser:
        """Carrega o arquivo .properties com as configurações."""
        config = configparser.ConfigParser()
        config.read(self.config_path, encoding="utf-8")
        return config

    def processar_pdfs(self):
        """
        Processa todos os PDFs da pasta 'btcu_PDFs' e cria bancos vetoriais individuais.
        """
        if not os.path.exists(self.pasta_btcu):
            raise FileNotFoundError(f"Pasta {self.pasta_btcu} não encontrada.")

        # Cria / limpa a pasta de saída
        self.prepara_pasta(self.pasta_saida)

        # Lista os PDFs
        pdf_files = [f for f in os.listdir(self.pasta_btcu) if f.endswith(".pdf")]

        if not pdf_files:
            print("Nenhum arquivo PDF encontrado em", self.pasta_btcu)
            return

        MAX_NOME = 120

        for pdf_name in pdf_files:
            pdf_path = os.path.join(self.pasta_btcu, pdf_name)
            print(f"\nProcessando: {pdf_name}")

            try:
                vectorstore = self.process_pdf(pdf_path)

                nome_indice = os.path.splitext(pdf_name)[0]
                nome_indice_sanitizado = sanitize_name(nome_indice)[:MAX_NOME]

                path_indice = os.path.join(self.pasta_saida, f"Boletim_{nome_indice_sanitizado}")
                os.makedirs(path_indice, exist_ok=True)

                try:
                    vectorstore.save_local(path_indice)
                except Exception as e:
                    print(f"Falha ao salvar índice (possível AVX2/FAISS): {e}")

                print(f"Banco vetorial salvo em: {path_indice}")

            except Exception as e:
                print(f"Erro ao processar {pdf_name}: {e}")


def main():
    # Pega o path da config
    config_path = os.path.join(os.path.dirname(__file__), "..", "..", "portal-transparencia.properties")

    # Monta os Path
    base_dir = os.path.dirname(__file__)
    pasta_btcu = os.path.join(base_dir, "btcu_PDFs")
    pasta_saida = os.path.join(base_dir, "banco-vetorial-btcu")

    # Inicializa o BTCU_PDFProcessor
    processor = BTCU_PDFProcessor(config_path, pasta_btcu, pasta_saida)

    # Chama função principal
    processor.processar_pdfs()


if __name__ == "__main__":
    main()