import pandas as pd
import os, json, configparser
from datetime import datetime
from datahelper.db import Oracle
from datahelper.query import get_query
from langchain_community.vectorstores import FAISS
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.messages import HumanMessage

def carregar_config(caminho_config='portal-transparencia.properties'):
    config = configparser.ConfigParser()
    config.read(caminho_config, encoding='utf-8')
    cfg = config['CONFIGURACAO']
    return cfg

class AnalisadorLLM:
    def __init__(self, modelo_llm, api_key):
        """
        Inicializa o analisador que combina busca vetorial com LLM
        :param caminho_indice: Caminho para o índice FAISS
        """
        # Defina sua chave da API OpenAI aqui
        self.openai_api_key = api_key
        self.embeddings = OpenAIEmbeddings(openai_api_key=self.openai_api_key)
        self.llm = ChatOpenAI(
            model= modelo_llm,
            temperature=0,
            openai_api_key=self.openai_api_key
        )

    def buscar_chunks(self, query, ID_Doc, num_resultados=10):
        """
        Realiza a busca por similaridade no índice
        :param query: Texto para busca
        :param num_resultados: Número de chunks a retornar
        :return: Lista dos chunks mais similares
        """
        #Define dinamicamente qual o path do vectorstore
        path_vectorstore = f"banco-vetorial/indice_{ID_Doc}"

        if not os.path.exists(path_vectorstore):
            raise FileNotFoundError(f"Índice não encontrado em: {path_vectorstore}")

        vectorstore = FAISS.load_local(path_vectorstore, self.embeddings, allow_dangerous_deserialization=True)
        return vectorstore.similarity_search(query, k=num_resultados)

    def processar_prompt(self, prompt, chunks, template):
        """
        Processa o prompt junto com os chunks usando o LLM
        :param prompt: Prompt para o LLM
        :param chunks: Lista de chunks relevantes
        :return: Resposta do LLM
        """
        # Prepara o contexto com os chunks encontrados
        contexto = "\n\n".join([doc.page_content for doc in chunks])

        # Monta a mensagem para o LLM
        mensagem = template.format(pergunta=prompt, melhores_chunks=contexto)

        # Chama o LLM
        mensagens = [HumanMessage(content=mensagem)]
        resposta = self.llm.invoke(mensagens)
        
        return resposta.content
    
    def bulk_insert(self, oracle, lista_insert, tabela):
        if lista_insert:
            # Transforma lista de respostas em dataframe para fazer bulk_insert
            df_respostas = pd.DataFrame(lista_insert)
            # Insere os dados na tabela
            #print("Começa o insert")
            oracle.bulk_insert(df_respostas, dest_table_conf_name= tabela) 
            print(f"\nTodas os dados foram inseridos com sucesso na {tabela}!")
        else:
            print("\nNenhum dado foi gerado para inserir.")

def main():
    #Pega as configurações do properties
    config = carregar_config()

    #Define o ambiente de trabalho "desenv"
    os.environ['APP_ENV']= config.get('ambiente', 'desenv')

    # Reescreve o PATH para seu Instant Client
    os.environ["PATH"] = config.get('drive')

    #Conecta com o banco Oracle
    oracle = Oracle("conn_oracle")

    try:
        #Carrega o dataframe da tabela auditoria
        query = get_query("select_inicio_auditoria")
        df_auditoria = oracle.as_df(query)

        for _, row in df_auditoria.iterrows():
            resp_avaliacao = []
            if pd.isna(row['data_execucao']):
                #Inicialização da Classe AnalisadorLLM passando o modelo da LLM usado na auditoria e a api_key dinamicamente
                analisador = AnalisadorLLM(row['nome_engine'], config.get('apikey_GPT')) 

                #Pega o tipo do documento
                query = get_query("select_idTipoDoc")
                df_idTipoDoc = oracle.as_df(query, codDoc = row['id_documento'])

                #Verifica se possui mais de um tipo de documento associado
                if len(df_idTipoDoc) != 1:
                    print(f"\nERRO: O documento de ID {row['id_documento']} possui mais de um tipo associado, o que não é permitido, por tanto foi pulado!.")
                    continue

                #Coloca a data de execução do código
                query = get_query("update_data_exe")
                #print(query)
                oracle.execute_sql(query, data_atual=datetime.now(), id_auditoria=row['id'])

                query = get_query("select_criteriosAsTipoDoc")
                df_criterios = oracle.as_df(query, id_tipo_doc=int(df_idTipoDoc['id'][0]))
                #print(query)
                CRITERIOS = df_criterios["id"].dropna().tolist()
                CRITERIOS.sort()

                for criterio in CRITERIOS:
                    query = get_query("select_promptAsCriterio", tabela="tab_prompts")
                    #print(query)
                    df_prompts = oracle.as_df(query, num_criterio=criterio)
                    PROMPTS = df_prompts["prompt"].dropna().tolist()
                    PROMPTS_ID = df_prompts["id"].dropna().tolist()

                    print(f"\nCritério {criterio}:")
                    print("-" * 80)

                    for i, prompt in enumerate(PROMPTS, 1):
                        
                        # Busca os chunks relevantes usando o prompt como query
                        chunks = analisador.buscar_chunks(prompt, row['id_documento'])
                        
                        # Processa o mesmo prompt com os chunks encontrados
                        resposta = analisador.processar_prompt(prompt, chunks, row['template'])
                    
                        # Remove a marcação de bloco de código ```json e ```
                        resposta_limpa = resposta.strip().strip('```json').strip('```').strip()
                        
                        # Transforma a respota de string em JSON para ser acessado
                        resposta_json = json.loads(resposta_limpa)

                        #Salva a resposta gerada em uma lista para tb_avaliação
                        resp_avaliacao.append({
                            "ID_AUDITORIA": row['id'],
                            "ID_PROMPT": PROMPTS_ID[i-1],
                            "RESPOSTA": resposta_json["resposta"],
                            "OBSERVACAO": resposta_json["observacao"],
                            "SEVERIDADE": resposta_json["nivel_severidade"]
                        })

                        # Exibe apenas a resposta do LLM
                        print(f"\n[{i}] Resposta do LLM:")
                        print("-" * 80)
                        print(resposta)
                        #print(f"Só a resposta: {resposta_json['observacao']}")
                        print("-" * 80)

                    print("-" * 80)

                #Realiza o bulk_insert da tabela avaliação
                analisador.bulk_insert(oracle, resp_avaliacao, "tab_avaliacao")
            else:
                print(f"\nAuditoria com ID {row['id']} já foi executada em {row['data_execucao']}")
        
    except Exception as e:
        print(f"\nErro: {str(e)}")

if __name__ == "__main__":
    main() 