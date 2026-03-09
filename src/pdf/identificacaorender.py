from src.pdf.render import BaseRenderer

class IdentificacaoRenderer(BaseRenderer):
    def render(self, data):
        # Começa com o template carregado pela classe pai
        rendered_template = self.template  

        # Substitui cada placeholder {chave} pelo valor
        for key, value in data.items():
            rendered_template = rendered_template.replace(f"{{{key}}}", str(value))

        return rendered_template
