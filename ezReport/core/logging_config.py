"""统一的日志配置模块。

用法:
    from ezReport.core.logging_config import get_logger
    logger = get_logger(__name__)
    logger.info("message")
    logger.error("error", exc_info=True)
"""

import logging
import sys

_loggers = {}


def get_logger(name: str) -> logging.Logger:
    """获取或创建模块级 logger。

    首次调用时配置 root logger 输出到 stderr，格式包含时间戳和模块名。
    """
    global _loggers
    if name not in _loggers:
        logger = logging.getLogger(name)
        if not logger.handlers:
            handler = logging.StreamHandler(sys.stderr)
            handler.setFormatter(logging.Formatter(
                "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                datefmt="%H:%M:%S",
            ))
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        _loggers[name] = logger
    return _loggers[name]
