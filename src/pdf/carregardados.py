import pandas as pd
import os, configparser
from src.pdf.render import BaseRenderer
from datahelper.db import Oracle
from datahelper.query import get_query

class CarregaDados:
    def __init__(self, id_auditoria):
        self.id_auditoria = id_auditoria
        self.oracle = Oracle("conn_oracle")


    def get_header(self):
        return {...}


    def get_identificacao(self):
        resultado = {}

        #Carrega o dataframe da tabela auditoria
        query = get_query("select_inicio_1_auditoria")
        df_auditoria = self.oracle.as_df(query, codAuditoria = self.id_auditoria)

        for _, row in df_auditoria.iterrows():
            #Usa a query para fazer o df_documentos
            query = get_query("select_1_doc_blob") 
            df_documentos = self.oracle.as_df(query, codDoc = row['id_documento'])

            # Coloca o resultado dentro do dicionario que vai ser retornado
            resultado['nomedocumento'] = df_documentos['documento'][0]
            resultado['nomeGPT'] = row['nome_engine']
        return resultado


    def get_sumario(self):
        dadosPDF = {}

        #Pega a quantidade de Itens Avaliados
        query = get_query("conta_total_itens", tabela="tab_avaliacao")
        df_qtdAvaliacoes = self.oracle.as_df(query)
        totalAvaliacoes = df_qtdAvaliacoes['qtd_itens'][0]

        #Pega dicionário com as quantidades de cada resposta e severidades
        def get_respostas_severidade(sql, valor):
            query = get_query(sql, tabela="tab_avaliacao")
            df = self.oracle.as_df(query, valor=valor)
            return df.at[0, 'qtd_itens'] if not df.empty else 0
        dicionarioRS = {
            "totalSim": get_respostas_severidade("conta_qtd_respostas", 'SIM'),
            "totalRessalvas": get_respostas_severidade("conta_qtd_respostas", 'SIM-RESSALVAS'),
            "totalNao": get_respostas_severidade("conta_qtd_respostas", 'NAO'),
            "totalBaixo": get_respostas_severidade("conta_qtd_severidade", 'BAIXO'),
            "totalModerado": get_respostas_severidade("conta_qtd_severidade", 'MODERADO'),
            "totalAlto": get_respostas_severidade("conta_qtd_severidade", 'ALTO')
        }

        #Pega dicionario com os criterios com maior qtd de NAO e RESSALVAS
        def get_criterio(resposta):
            query = get_query("checa_resp_criterios")
            df = self.oracle.as_df(query, resposta=resposta)
            if df.empty:
                return None
            nomes_juntos = ' / '.join(df['nome_criterio'])
            return nomes_juntos
        dicionarioMaisNR = {
            "CriterioComMaisNao": get_criterio("NAO"),
            "CriterioComMaisRessalva": get_criterio("SIM-RESSALVAS")
        }

        #Junta tudo em um único dicionário
        porcentual_SIM = (dicionarioRS["totalSim"] / df_qtdAvaliacoes['qtd_itens'][0]) * 100
        dadosPDF = {
            "totalItemAvaliados": df_qtdAvaliacoes['qtd_itens'][0],
            **dicionarioRS,
            "percentual": f"{porcentual_SIM:.2f}",
            **dicionarioMaisNR
        }
        return dadosPDF


    def get_resumo(self):
        # Carrega dataframe com os dados para tabela resumo
        query = get_query("dados_detalhamento")
        df = self.oracle.as_df(query, codAuditoria=self.id_auditoria)

        # Resumo por critério
        resumo = df.groupby(["id_criterio", "nome_criterio"], sort=False).agg(
            QTD_SIM=("resposta", lambda x: (x == "SIM").sum()),
            QTD_SIM_RESSALVAS=("resposta", lambda x: (x == "SIM-RESSALVAS").sum()),
            QTD_NAO=("resposta", lambda x: (x == "NAO").sum()),
            QTD_SEVERIDADE_ALTO=("severidade", lambda x: (x == "ALTO").sum())
        ).reset_index()

        # Converte resumo em dicionário
        resultado_dict = {
            row["nome_criterio"]: {
                "TOTAL": row["QTD_SIM"] + row["QTD_SIM_RESSALVAS"] + row["QTD_NAO"],
                "SIM": row["QTD_SIM"],
                "SIM-RESSALVAS": row["QTD_SIM_RESSALVAS"],
                "NAO": row["QTD_NAO"],
                "SEVERIDADE_ALTO": row["QTD_SEVERIDADE_ALTO"],
            }
            for _, row in resumo.iterrows()
        }

        # Linha de TOTAL calculada a partir do resumo
        totais = resumo[["QTD_SIM", "QTD_SIM_RESSALVAS", "QTD_NAO", "QTD_SEVERIDADE_ALTO"]].sum()

        resultado_dict["TOTAL"] = {
            "TOTAL": totais["QTD_SIM"] + totais["QTD_SIM_RESSALVAS"] + totais["QTD_NAO"],
            "SIM": totais["QTD_SIM"],
            "SIM-RESSALVAS": totais["QTD_SIM_RESSALVAS"],
            "NAO": totais["QTD_NAO"],
            "SEVERIDADE_ALTO": totais["QTD_SEVERIDADE_ALTO"],
        }
        return resultado_dict

    def get_detalhamento(self):
        return {...}

    def get_criterios(self):
        dic_detalhamento = {}
        # Carrega dataframe com os dados do detalhamento
        query = get_query("dados_detalhamento")
        df_detalhamento = self.oracle.as_df(query, codAuditoria=self.id_auditoria)

        for _, row in df_detalhamento.iterrows():
            crit_id = row['id_criterio']
            crit_nome = row['nome_criterio']

            # Se ainda não existir no dicionário, cria
            if crit_id not in dic_detalhamento:
                dic_detalhamento[crit_id] = {
                    #"id_criterio": crit_id,
                    "nome_criterio": crit_nome,
                    "itens": []
                }

            # Adiciona o item a este critério
            dic_detalhamento[crit_id]["itens"].append({
                "id_item": row['id_item'],
                "item": row['item'],
                "resposta": row['resposta'],
                "severidade": row['severidade'],
                "observacao": row['observacao']
            })
        return dic_detalhamento

    def get_pontos_atencao(self):
        return {...}

    def get_footer(self):
        return {...}

def carregar_config(caminho_config='portal-transparencia.properties'):
    config = configparser.ConfigParser()
    config.read(caminho_config, encoding='utf-8')
    cfg = config['CONFIGURACAO']
    return cfg

def load_document_data(id_auditoria):
    #Pega as configurações do properties
    config = carregar_config()

    #Define o ambiente de trabalho "desenv"
    os.environ['APP_ENV']= config.get('ambiente', 'desenv')

    # Reescreve o PATH para seu Instant Client
    os.environ["PATH"] = config.get('drive')

    # Exemplo de retorno simulado
    loader = CarregaDados(id_auditoria)
    return {
        "0-header.tex": loader.get_header(),
        "1-identificacao.tex": loader.get_identificacao(),
        "2-sumario.tex": loader.get_sumario(),
        "3-resumo.tex": loader.get_resumo(),
        "4-detalhamento.tex": loader.get_detalhamento(),
        "5-criterios.tex": loader.get_criterios(),
        "6-pontos-atencao.tex": loader.get_pontos_atencao(),
        "99-footer.tex": loader.get_footer()
    }