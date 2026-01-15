import logging


logger = None

def get_logger():
    global logger
    if logger is None:
        logger = logging.getLogger(__file__)
    return logger
