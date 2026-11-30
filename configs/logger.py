import logging

LEVEL = logging.INFO
FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def setup_logging():
    logging.basicConfig(level=LEVEL, format=FORMAT)


def get_logger(name):
    return logging.getLogger(name)
