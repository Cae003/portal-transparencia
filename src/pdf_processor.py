import pandas as pd
import os, stat, re, shutil, configparser
from datahelper.db import Oracle
from datahelper.query import get_query
from langchain_community.document_loaders import PyPDFLoader
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    # fallback para versões antigas do LangChain
    from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS

def sanitize_filename(nome):
    """
    Transforma os simbulos inválidos em _ para salvar
    """
    return re.sub(r'[\\/*?:"<>|]', '_', nome)

def carregar_config(caminho_config='portal-transparencia.properties'):
    config = configparser.ConfigParser()
    config.read(caminho_config, encoding='utf-8')
    cfg = config['CONFIGURACAO']
    return cfg

class PDFProcessor:
    def __init__(self, api_key):
        """
        Inicializa o processador de PDF
        """
        self.openai_api_key = api_key
        self.embeddings = OpenAIEmbeddings(openai_api_key=self.openai_api_key)

    def process_pdf(self, pdf_path):
        """
        Processa o PDF: carrega, divide em chunks e gera embeddings
        :return: Vector store FAISS
        """

        if not self.openai_api_key:
            raise ValueError("Por favor, configure a variável self.openai_api_key")
        
        # Carrega o PDF
        documents = PyPDFLoader(pdf_path).load()
        
        # Configura o text splitter
        text_splitter = RecursiveCharacterTextSplitter(
            separators=["\n\n", "\n", ".", " "],
            chunk_size=1000,
            chunk_overlap=100
        )
        
        # Divide o texto em chunks
        chunks = text_splitter.split_documents(documents)

        # Adiciona metadado de posição global
        for i, chunk in enumerate(chunks):
            chunk.metadata["chunk_id"] = i  # posição global dentro do PDF
        
        # Cria o banco vetorial FAISS
        vectorstore = FAISS.from_documents(chunks, self.embeddings)
        
        return vectorstore
    
    def save_index(self, vectorstore, ID_Doc):
        """
        Salva o índice FAISS localmente
        :param vectorstore: Vector store FAISS
        :param path: Caminho para salvar o índice
        """
        path = f"banco-vetorial/indice_{ID_Doc}"
        # Cria o diretório se não existir
        os.makedirs(os.path.dirname(path), exist_ok=True)
        vectorstore.save_local(path)
    
    def pega_PDF(self, df):
        blob_data = df['arquivo'][0]
        nome = df['documento'][0]

        # Verifica se o BLOB é PDF válido e salva
        if isinstance(blob_data, bytes) and blob_data[:4] == b'%PDF':
            safe_nome = sanitize_filename(nome)
            filename = os.path.join("arquivo_pdf", f"{safe_nome}.pdf")
            with open(filename, "wb") as f:
                f.write(blob_data)
            print(f"\n{filename} salvo com sucesso.")
        else:
            print(f"Conteúdo não é PDF ou inválido.")
    
    def monta_PDF_path(self, df):
        #Ele pega o dataframe e monta o path da pasta que ele foi salvo
        nome = df['documento'][0]
        safe_nome = sanitize_filename(nome)
        path_doc = f"./arquivo_pdf/{safe_nome}.pdf"
        return path_doc
    
    def prepara_pasta(self, pasta):
        """
        Limpa a pasta se já existir, tratando arquivos somente leitura,
        e recria a pasta limpa.
        """
        def remove_readonly(func, path, excinfo):
            """Callback para remover arquivos somente leitura."""
            os.chmod(path, stat.S_IWRITE)
            func(path)

        if os.path.exists(pasta):
            shutil.rmtree(pasta, onerror=remove_readonly)
        
        os.makedirs(pasta, exist_ok=True)

def main():
    #Pega as configurações do properties
    config = carregar_config()

    # Inicializa o PDFProcessor
    processor = PDFProcessor(config.get('apikey_GPT'))

    #Define o ambiente de trabalho "desenv"
    os.environ['APP_ENV']= config.get('ambiente', 'desenv')

    # Reescreve o PATH para seu Instant Client
    os.environ["PATH"] = config.get('drive')

    #Conecta com o banco Oracle
    oracle = Oracle("conn_oracle") 

    try:
        #Limpa ou cria a pasta de "arquivo_pdf"
        processor.prepara_pasta("arquivo_pdf")

        #Limpa ou cria a pasta de "banco-vetorial"
        processor.prepara_pasta("banco-vetorial")

        #Usa a query para fazer o df_auditorias e pega o código do documento
        query = get_query("query_selectALL", tabela = "tab_auditoria") 
        df_auditorias = oracle.as_df(query)

        for _, row in df_auditorias.iterrows():
            if pd.isna(row['data_execucao']):
                #Usa a query para fazer o df_documentos
                query = get_query("select_1_doc_blob") 
                df_documentos = oracle.as_df(query, codDoc = row['id_documento'])

                # Faz o pdf_path
                pdf_path = processor.monta_PDF_path(df_documentos)
                
                #Pega os documentos no banco e salva na pasta "arquivos"
                processor.pega_PDF(df_documentos)

                # Processa o PDF
                vectorstore = processor.process_pdf(pdf_path)
                
                # Salva o índice
                processor.save_index(vectorstore, row['id_documento'])

                print(f"\nArquivo e vectorstore da auditoria de ID {row['id']} salvas com sucesso!")

            else:
                print(f"\nAuditoria com ID {row['id']} já foi executada em {row['data_execucao']}")

    except Exception as e:
        print(f"\nErro: {str(e)}")

if __name__ == "__main__":
    main()