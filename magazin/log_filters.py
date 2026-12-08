import logging


class FiltruNivelExact(logging.Filter):
    def __init__(self, nivel):
        super().__init__()
        self.nivel_numeric = getattr(logging, nivel)

    def filter(self, record):
        return record.levelno == self.nivel_numeric
