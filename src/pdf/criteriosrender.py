from src.pdf.render import BaseRenderer

class CriteriosRender(BaseRenderer):
    def render(self, data):
        template_text = self.template.strip()

        # Localiza a quebra entre cabeçalho e item
        split_index = template_text.find('<div class="item">')
        criterio_template = template_text[:split_index]  # antes da div item
        item_template = template_text[split_index:]      # da div item em diante

        html_final = ""

        for id_crit, crit_data in data.items():
            # Monta o cabeçalho
            cabecalho = criterio_template.format(
                id_criterio=id_crit,
                nome_criterio=crit_data["nome_criterio"]
            )

            # Monta os itens
            itens_html = ""
            for item in crit_data["itens"]:
                itens_html += item_template.format(
                    id_item=f"{item['id_item']:02d}",
                    item=item["item"],
                    resposta=item["resposta"],
                    severidade=item["severidade"],
                    observacao=item["observacao"]
                )

            html_final += cabecalho + itens_html

        return html_final