# @Created at: 2025/02/08 14:02:48
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: describe your code here

import logging
import os
from datetime import datetime

from conftest import args


class Logger:
    """ 单例模式 """
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(Logger, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, logger=None, level=logging.INFO, module=args['test_module']):
        if self._initialized:
            return

        self.logger = logging.getLogger(logger)
        self.logger.propagate = False
        self.logger.setLevel(level)

        ts = datetime.now().strftime("%Y_%m_%d-%H_%M_%S")
        LOG_FILE = os.path.join('log', module, f'{ts}.log')
        if os.path.exists(os.path.dirname(LOG_FILE)):
            open(LOG_FILE, 'w').close() # 文件存在则清空
        else:
            os.makedirs(os.path.dirname(LOG_FILE))

        fh = logging.FileHandler(LOG_FILE, 'a', encoding='utf-8')
        fh.setLevel(level)
        sh = logging.StreamHandler()
        sh.setLevel(level)
        formatter = logging.Formatter("%(asctime)s - %(levelname)s: %(message)s")
        fh.setFormatter(formatter)
        sh.setFormatter(formatter)
        self.logger.handlers.clear()
        self.logger.addHandler(fh)
        self.logger.addHandler(sh)

        self._initialized = True

    def get_log(self):
        return self.logger

