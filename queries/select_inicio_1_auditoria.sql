select  a.id
       ,a.id_estrutura_prompt
       ,a.id_engine_ia
       ,a.id_documento
       ,a.data_execucao
       ,a.pdf_relatorio
       ,pr.prompt template
       ,eia.nome_modelo
       ,eia.nome_engine
from   APEX_SEAUD_BIND.AP_AUDITORIA a
      ,APEX_SEAUD_BIND.AP_ESTRUTURA_PROMPT pr
      ,APEX_SEAUD_BIND.AP_ENGINE_IA eia
where  a.id_estrutura_prompt = pr.id
and    a.id_engine_ia = eia.id
and    a.id = :codAuditoria