'''
Author: yipeng.wu
Date: 2024-01-26 17:54:12
LastEditors: Do not edit
LastEditTime: 2024-03-29 14:22:56
Description: 
FilePath: \AEB_interface_test_realcar\interface\socket_control.py
'''
import socket
import logging
logging = logging.getLogger("applog")
from common.utils import transStr2Bytes, transBytes2Str


# 对电源进行控制
class SocketControl:
    def __init__(self, task, params):
        self.task = task
        self.params = params

    def handle(self):
        ADDR = (self.task["ip"], int(self.task["port"]))
        msg = f"switch control address : {ADDR}"
        logging.info(msg)
        sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
        sock.settimeout(2)
        try:
            sock.connect(ADDR)
        except Exception as e:
            logging.error(f"Error connecting to ADDR: {e}")
            return  False# 或者可以根据实际情况选择如何处理连接异常

        for item in self.task["message"].split("\n"):
            if item.strip() == '':
                continue
            msg = "socket send: {}".format(item)
            logging.info(msg)
            #print(msg)
            sock.send(transStr2Bytes(item))
            outData = sock.recv(1024)
            msg = "socket receive: {}".format(transBytes2Str(outData))
            #print(msg)
            logging.info(msg)
        sock.close()
        return True
