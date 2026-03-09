select  d.cod
       , d.nome documento
       ,d.formato
       ,d.arquivo
       ,a.descr_nome tipo
       ,c.descr categoria
       ,a.dthora_ultima_atualizacao
       ,b.sigla unidade
       ,d.cod cod_anexo
	   ,d.cod_item_transparencia cod_site_portaltcu -- https://portal.tcu.gov.br/transparencia-e-prestacao-de-contas/servico/122
from   APEX_SEGEDAM_PESQ_SERVADM_P.ITEM_PORTAL_TRANSPARENCIA a
      ,TCU.UNIDADE_ORGANIZACIONAL_TCU b
      ,APEX_SEGEDAM_PESQ_SERVADM_P.CATEGORIA_ITEM_TRANSPARENCIA c
      ,APEX_SEGEDAM_PESQ_SERVADM_P.ANEXO_ITEM_TRANSPARENCIA d
where  a.cod_categoria = c.cod
and    a.cod_unidade_responsavel = b.cod
and    d.cod_item_transparencia = a.cod
and    c.se_ativa = 'S'
and    a.se_ativo = 'S'
and    d.nome like '%Gestão%'
and    d.cod = :codDoc