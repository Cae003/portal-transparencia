import os, sys, logging
import configparser
from langchain_community.vectorstores import FAISS
from langchain_core.messages import HumanMessage

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from chama_llm import AnalisadorLLM

# Remove logs do FAISS, HTTPX e LangChain
logging.getLogger().setLevel(logging.ERROR)
logging.getLogger("faiss").setLevel(logging.ERROR)
logging.getLogger("httpx").setLevel(logging.ERROR)
logging.getLogger("openai").setLevel(logging.ERROR)
logging.getLogger("langchain").setLevel(logging.ERROR)


class AnalisadorBTCU(AnalisadorLLM):
    """
    Classe filha que reutiliza funcionalidades da AnalisadorLLM
    para processar os boletins do BTCU e gerar respostas via LLM.
    """

    def __init__(self, modelo_llm, api_key):
        super().__init__(modelo_llm, api_key)

    def buscar_chunks_boletim(self, caminho_indice, query, num_resultados=12, score_max=0.45):
        """
        Busca chunks ordenados pela MENOR distância (score).
        Retorna apenas os top 'num_resultados' com melhor similaridade.

        OBS IMPORTANTE:
        - Score FAISS = distância = quanto MENOR, mais relevante.
        """

        vectorstore = FAISS.load_local(
            caminho_indice,
            self.embeddings,
            allow_dangerous_deserialization=True
        )

        # Busca muitos candidatos
        resultados = vectorstore.similarity_search_with_score(query, k=200)

        # Filtrar por LIMITE SUPERIOR (DISTÂNCIA MÁXIMA)
        resultados_filtrados = [(doc, score) for doc, score in resultados if score <= score_max]

        # Ordenar pela menor distância
        resultados_ordenados = sorted(resultados_filtrados, key=lambda x: x[1])

        # Selecionar top N
        top_chunks = resultados_ordenados[:num_resultados]

        print("\nTop chunks encontrados (ordem por MENOR score):")
        for i, (doc, score) in enumerate(top_chunks, start=1):
            chunk_index = doc.metadata.get("chunk_id", "desconhecido")
            print(f"[{i}] Chunk {chunk_index} | Score: {score:.4f}")
            print(doc.page_content)
            print("\n-----------------------------------\n")

        return [doc for doc, _ in top_chunks]

    def gerar_resposta_boletim(self, prompt_btcu_path, chunks):
        """
        Monta o prompt final unindo o template principal (arquivo .txt)
        com as chunks encontradas e envia para a LLM.
        """
        with open(prompt_btcu_path, "r", encoding="utf-8") as f:
            prompt_principal = f.read()

        contexto = "\n\n".join([doc.page_content for doc in chunks])

        prompt_final = (
            f"{prompt_principal}\n\n"
            f"---\n"
            f"Trechos do boletim selecionados por similaridade:\n\n{contexto}"
        )

        mensagens = [HumanMessage(content=prompt_final)]
        resposta = self.llm.invoke(mensagens)
        return resposta.content


def carregar_config(caminho_config="portal-transparencia.properties"):
    config = configparser.ConfigParser()
    config.read(caminho_config, encoding="utf-8")
    return config["CONFIGURACAO"]


def main():
    # Caminhos base
    base_dir = os.path.dirname(__file__)
    pasta_banco = os.path.join(base_dir, "banco-vetorial-btcu")
    prompt_btcu_path = os.path.join(base_dir, "prompt_btcu.txt")
    config_path = os.path.join(base_dir, "..", "..", "portal-transparencia.properties")

    # Carrega config e inicializa analisador
    config = carregar_config(config_path)
    modelo_llm = "gpt-4o-mini"
    api_key = config.get("apikey_GPT")

    analisador = AnalisadorBTCU(modelo_llm, api_key)

    # Query usada na recuperação semântica
    query_filtragem = """
    SEAUD Secretaria de Auditoria Interna auditoria riscos controles internos
    conformidade governança integridade monitoramento supervisão CICTEC
    normativos compliance auditorias internas externas
    """

    # Lista boletins
    boletins = [
        f for f in os.listdir(pasta_banco)
        if f.startswith("Boletim_") and os.path.isdir(os.path.join(pasta_banco, f))
    ]
    boletins.sort()

    if not boletins:
        print("Nenhum boletim encontrado na pasta de bancos vetoriais.")
        return

    print(f"\nIniciando análise de {len(boletins)} boletins...\n")

    for boletim in boletins:
        caminho_indice = os.path.join(pasta_banco, boletim)
        print(f"\nProcessando {boletim}...")

        try:
            # 1) Recupera melhores chunks
            score_max = float(config.get("score_max_btcu", 0.4))

            chunks = analisador.buscar_chunks_boletim(
                caminho_indice,
                query_filtragem,
                num_resultados=12,
                score_max=score_max
            )

            # 2) Gera resposta final
            resposta = analisador.gerar_resposta_boletim(prompt_btcu_path, chunks)

            # 3) Exibe no terminal
            print("\n" + "-" * 80)
            print(f"Informações relevantes para a SEAUD extraídas do {boletim}:\n")
            print(resposta)
            print("-" * 80)

        except Exception as e:
            print(f"Erro ao processar {boletim}: {e}")


if __name__ == "__main__":
    main()