select  c.id id_criterio
        ,c.nome nome_criterio
        ,a.id_prompt id_item
        ,p.prompt item
        ,a.resposta
        ,a.severidade
        ,a.observacao
from   APEX_SEAUD_BIND.AP_AVALIACAO a
      ,APEX_SEAUD_BIND.AP_PROMPT p
      ,APEX_SEAUD_BIND.AP_CRITERIO c
where  a.ID_PROMPT = p.ID
and    p.ID_CRITERIO = c.ID
and    a.ID_AUDITORIA = :codAuditoria