select a.ID
from   APEX_SEAUD_BIND.AP_TIPO_DOCUMENTO a
      ,APEX_SEGEDAM_PESQ_SERVADM_P.ANEXO_ITEM_TRANSPARENCIA b
where  b.cod = :codDoc
and    b.nome like '%'||a.nome||'%'