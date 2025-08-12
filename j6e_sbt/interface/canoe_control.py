# import logging
# logging = logging.getLogger("applog")
import sys
sys.path.append('../')
from scripts.init_logger import Logger
logger = Logger(__name__).get_log()
import os
import time
try:
    from win32com.client import *
except Exception as e:
    pass
from common.utils import modify_path
import pythoncom
import json


class CanoeControl:
    def __init__(self, task, params):
        self.task = task
        self.params = params
        self.canoe = self.params["tmp"]["canoe"] if "tmp" in self.params and "canoe" in self.params["tmp"] else CANoe()
        if "tmp" in self.params:
            self.params["tmp"].update({"canoe": self.canoe})
        else:
            self.params.update({"tmp": {"canoe": self.canoe}})

    # 执行Canoe 相关指令
    def handle(self):
        # 打开软件
        if self.task.get("canoe_type", None) == "open":
            self.canoe.open()
        # 关闭软件
        elif self.task.get("canoe_type", None) == "exit":
            self.canoe.exit()
        # 开始播包
        elif self.task.get("canoe_type", None) == "start":
            self.canoe.start()
        # 停止播包
        elif self.task.get("canoe_type", None) == "stop":
            self.canoe.stop()
        # 加载配置文件
        elif self.task.get("canoe_type", None) == "load_cfg":
            self.canoe.open_cfg(self.task.get("file_path", None))
        # 加载ReplayFile
        elif self.task.get("canoe_type", None) == "replay_file":
            self.canoe.set_replay_file(self.task.get("file_path", None))
        # 设置系统变量
        elif self.task.get("canoe_type", None) == "sys_var":
            self.canoe.set_sys_vars(self.task.get("sys_var", None))


# Vector Canoe Class
# 帮助文档在：安装路径下 file:///C:/Program%20Files/Vector%20CANoe%2015/Help01/CANoeCANalyzerHTML5/CANoeCANalyzer.htm#Topics/COMInterface/COMObjectHierarchy.htm
# 参考文档： https://zhuanlan.zhihu.com/p/353757532
class CANoe:
    def __init__(self):
        self.application = None
        self.Measurement = None

    def open(self):
        pythoncom.CoInitialize()
        self.application = DispatchEx("CANoe.Application")
        version = self.application.Version
        msg = f'Loaded CANoe version {version.major}.{version.minor}.{version.Build}'
        # logging.info(msg)
        self.Measurement = self.application.Measurement.Running
        time.sleep(2)


    def open_cfg(self, cfgname):
        if self.application is None:
            self.open()
        self.stop_Measurement()
        # open CANoe simulation
        # check for valid file and it is *.cfg file
        if os.path.isfile(cfgname) and (os.path.splitext(cfgname)[1] == ".cfg"):
            self.application.Open(cfgname, True)
            time.sleep(1)
            logger.info(f"opening...{cfgname}")
        else:
            raise RuntimeError("Can't find CANoe cfg file")

    # 停止播包
    def stop(self):
        if (self.application is None):
            return
        self.stop_Measurement()
        time.sleep(1)

    # 开始播包
    def start(self):
        if (self.application is None):
            return
        self.start_Measurement()

    # 停止软件
    def exit(self):
        # close CANoe simulation
        if (self.application is None):
            return
        logger.info("close canoe ...")
        # self.stop_Measurement()
        # self.application.Configuration.Save()
        self.application.Quit()
        self.application = None
        pythoncom.CoUninitialize()

    def start_Measurement(self):
        retry = 0
        retry_counter = 5
        # try to establish measurement within 5s timeout
        while not self.application.Measurement.Running and (retry < retry_counter):
            self.application.Measurement.Start()
            time.sleep(0.2)
            retry += 1
        if retry == retry_counter:
            raise RuntimeWarning("CANoe start measuremet failed, Please Check Connection!")

    def stop_Measurement(self):
        if self.application.Measurement.Running:
            self.application.Measurement.Stop()
            time.sleep(1)

    # 设置 Replay 的文件。
    def set_replay_file(self, path):
        if self.application is None:
            raise RuntimeError("CANoe Application is missing,unable to open simulation")
        if "*" in path:
            path = modify_path(path, os.path.sep)
        logger.info(f"change replay file: {path}")
        count = self.application.Configuration.SimulationSetup.ReplayCollection.Count
        for i in range(1, count+1):
            self.application.Configuration.SimulationSetup.ReplayCollection.Item(i).Path = path

        try:
            self.application.Configuration.save()
        except Exception as e:
            logger.error("canoe save failed!")
        self.start_Measurement()

    # 通过json 形式， 批量设置环境变量
    def set_sys_vars(self, key_values):
        params = json.loads(key_values)
        for key in params.keys():
            self.set_system_variable(key, params[key])

    # 设置环境变量
    def set_system_variable(self, key: str, value):
        key_arr = key.split(".")
        variable = self.deep_find(self.application.System, key_arr, 0)
        if variable is None:
            raise RuntimeError(f"Can't find system variable! {key}")
        if variable.Type == 0:
            variable.Value = int(value)
        elif variable.Type == 1:
            variable.Value = float(value)
        elif variable.Type == 4:
            result = [float(item) for item in value.split(",")]
            variable.Value = result
        elif variable.Type == 5:
            result = [int(item) for item in value.split(",")]
            variable.Value = result
        elif variable.Type == 6:
            result = [int(item) for item in value.split(",")]
            variable.Value = result
        logger.info(f"set system variable: {key_arr} - {value}")
        time.sleep(1)
    # 获取环境变量
    def get_system_variable(self, ns_name, sysvar_name):

        if (self.application != None):
            systemCAN = self.application.System.Namespaces
            sys_namespace = systemCAN(ns_name)
            sys_value = sys_namespace.Variables(sysvar_name)
            return sys_value.Value
        else:
            raise RuntimeError("CANoe is not open,unable to GetVariable")


    def deep_find(self,namespace, key_arr, index):
        if index >= len(key_arr) -1:
            for i in range(1, namespace.Variables.Count + 1):
                if namespace.Variables.Item(i).Name == key_arr[index]:
                    return namespace.Variables.Item(i)
            return None
        for i in range(1,namespace.Namespaces.Count + 1):
            if namespace.Namespaces.Item(i).Name == key_arr[index]:
                return self.deep_find(namespace.Namespaces.Item(i), key_arr, index+1)
        return None
    
