from src.pdf.render import BaseRenderer

class ResumoRender(BaseRenderer):
    def render(self, data):
        template_text = self.template.strip()

        # Separa cabeçalho da linha de critério
        split_index = template_text.find('<tr class="row">')
        header_template = template_text[:split_index]   # até antes do <tr>
        row_template = template_text[split_index:]      # inclui o <tr> de placeholders
        end_first_tr = row_template.find("</tr>") + len("</tr>")
        criterio_row_template = row_template[:end_first_tr]
        footer_template = row_template[end_first_tr:]   # fechamento </tbody></table></div>

        html_rows = ""

        # Monta todas as linhas da tabela de acordo com o resumo
        for nome_crit, valores in data.items():
            if nome_crit == "TOTAL":
                continue

            html_rows += criterio_row_template.format(
                nome_criterio=nome_crit,
                TOTAL=valores["TOTAL"],
                SIM=valores["SIM"],
                **{"SIM-RESSALVAS": valores["SIM-RESSALVAS"]},
                NAO=valores["NAO"],
                SEVERIDADE_ALTO=valores["SEVERIDADE_ALTO"],
            )

        #Acrescenta no fim a linha de TOTAL
        total = data["TOTAL"]
        html_rows += f"""
            <tr>
                <td><strong>TOTAL</strong></td>
                <td><strong>{total['TOTAL']}</strong></td>
                <td><strong>{total['SIM']}</strong></td>
                <td><strong>{total['SIM-RESSALVAS']}</strong></td>
                <td><strong>{total['NAO']}</strong></td>
                <td><strong>{total['SEVERIDADE_ALTO']}</strong></td>
            </tr>
        """

        # Junta tudo
        html_final = header_template + html_rows + footer_template
        
        return html_final