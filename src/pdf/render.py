class BaseRenderer:
    def __init__(self, template_path):
        with open(template_path, 'r', encoding='utf-8') as f:
            self.template = f.read()

    def render(self, data):
        raise NotImplementedError("Subclasse deve implementar o método render.")
