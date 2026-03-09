select  c.id
       ,c.id_tipo_documento
       ,td.nome tipo_doc
       ,c.nome nome_criterio
       ,c.descr
from   APEX_SEAUD_BIND.AP_TIPO_DOCUMENTO td
      ,APEX_SEAUD_BIND.AP_CRITERIO c
where  td.id = c.id_tipo_documento
and    td.id = :id_tipo_doc