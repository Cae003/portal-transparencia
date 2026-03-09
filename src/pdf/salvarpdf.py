import pandas as pd
import os, configparser
from datahelper.db import Oracle
from datahelper.query import get_query

def carregar_config(caminho_config='portal-transparencia.properties'):
    config = configparser.ConfigParser()
    config.read(caminho_config, encoding='utf-8')
    cfg = config['CONFIGURACAO']
    return cfg

def SavePDF(id_auditoria):
    #Pega as configurações do properties
    config = carregar_config()

    #Define o ambiente de trabalho "desenv"
    os.environ['APP_ENV']= config.get('ambiente', 'desenv')

    # Reescreve o PATH para seu Instant Client
    os.environ["PATH"] = config.get('drive')

    #Conecta com o banco Oracle
    oracle = Oracle("conn_oracle")

    #Usa a query para fazer o df_auditorias e pega o código do documento
    query = get_query("select_1_auditoria") 
    df_auditoria = oracle.as_df(query, num_aud=id_auditoria)

    for _, row in df_auditoria.iterrows():
        if pd.isna(row['pdf_relatorio']):
            #Caminho do PDF gerado
            BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # aponta para src/
            pdf_path = os.path.join(BASE_DIR, "..", "..", "output-relatorio", "saida.pdf")
            pdf_path = os.path.normpath(pdf_path)  # normaliza o caminho

            #Lê o PDF em binário
            with open(pdf_path, "rb") as f:
                pdf_bytes = f.read()

            #Coloca a data de execução do código
            query = get_query("update_PDF")
            #print(query)
            oracle.execute_sql(query, pdf=pdf_bytes, id_auditoria=id_auditoria)

            print(f"\nAuditoria com ID {row['id']} salva no campo PDF_RELATORIO\n")
        
        else:
            print(f"\nAuditoria com ID {row['id']} já possui um relatório no campo PDF_RELATORIO\n")

if __name__ == "__main__":
    SavePDF(121)