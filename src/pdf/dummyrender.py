from src.pdf.render import BaseRenderer

class DummyRenderer(BaseRenderer):
    def render(self, data):
        return self.template