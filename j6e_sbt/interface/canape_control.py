import logging
import json
import time
import traceback
from win32com.client import *
from win32com.client.connect import *

try:
    import pythoncom
    import pycanape
except Exception as e:
    pass

logging = logging.getLogger("applog")



class CanapeControl:
    def __init__(self, task, params):
        self.task = task
        self.params = params
        self.canape = self.params["tmp"]["canape"] if "tmp" in self.params and "canape" in self.params[
            "tmp"] else Canape()
        if "tmp" in self.params:
            self.params["tmp"].update({"canape": self.canape})
        else:
            self.params.update({"tmp": {"canape": self.canape}})

    # 执行 Canape 相关指令
    def handle(self):
        task_type = "canape_type"
        # 打开软件
        if self.task.get(task_type, None) == "open":
            self.canape.open(self.task.get("project_path", None))
        # 关闭软件
        elif self.task.get(task_type, None) == "exit":
            self.canape.exit()
        # 开始播包
        elif self.task.get(task_type, None) == "start":
            self.canape.start()
        # 停止播包
        elif self.task.get(task_type, None) == "stop":
            self.canape.stop()
        # 放置数据
        elif self.task.get(task_type, None) == "key_value":
            model_name = self.task.get("model_name", None)
            model_name = "ACU" if model_name is None else model_name
            key_value = self.task.get("key_value", None)
            self.canape.set_values(model_name, key_value)


class Canape:
    def __init__(self):
        self.app = None

    # 打开Canape 工程
    def open(self, project_path):
        if self.app is not None:
            return
        pythoncom.CoInitialize()
        self.app = pycanape.CANape(project_path=project_path, modal_mode=True, clear_device_list=False)
        # 打开 canape ，需要等一会让Canape 加载完成
        msg = f"open canape: {self.app.get_dll_version()}"
        logging.info(msg)
        time.sleep(3)

    # 退出 Canape 软件
    def exit(self):
        msg = f"exit canape: {self.app.get_dll_version()}"
        self.app.exit()
        logging.info(msg)
        self.app = None
        time.sleep(1)
        pythoncom.CoUninitialize()

    # 开始播包
    def start(self):
        logging.info("start_data_acquisition")
        cnt = 0
        error = None
        while cnt < 3:
            try:
                self.app.reset_data_acquisition_channels()
                time.sleep(1)
                self.app.start_data_acquisition()
                return
            except Exception as e:
                error = e
                logging.error(f"start_data_acquisition fail!!! {traceback.format_exc()}")
                cnt = cnt + 1
        raise error

    # 停止播包
    def stop(self):
        if self.app is None:
            return
        logging.info(f"stop_data_acquisition")
        self.app.stop_data_acquisition()
        time.sleep(1)

    # 批量放置数据
    def set_values(self, model_name, key_values):
        params = json.loads(key_values)
        for key in params.keys():
            self.set_value(model_name, key, params[key])
        time.sleep(1)

    # 放置数据
    def set_value(self, model_name, key, value):
        if self.app is None:
            self.start()
        msg = f"set value , model_name:{model_name} key:{key} value:{value}"
        logging.info(msg)
        module = self.app.get_module_by_name(model_name)
        calibration = module.get_calibration_object(key)
        calibration.value = value

    # 获取数据
    def get_value(self, model_name, key):
        if self.app is None:
            raise RuntimeError("CANape is not open,unable to SetVariable")
        module = self.app.get_module_by_name(model_name)
        
        calibration = module.get_calibration_object(key)
        return calibration.value


# class Canape:
#     def __init__(self, project_path, device_name, a2l_name):
#         # start canape
#         self.app = win32com.client.Dispatch('CANape.Application')
#         print('\nCANape dispatched.')

#         # open canape project 
#         debugMode = 1
#         COMTimeout = 100000
#         clearDevList = 0
#         modalMode = 0
#         # Fifo and sample size have to be set before CANape is loaded
#         self.app.Measurement.FifoSize = 2048
#         self.app.Measurement.SampleSize = 1024
#         # Open the project given
#         self.app.Open2(project_path, debugMode, COMTimeout, clearDevList, modalMode, 1) 
#         print('CANape initialized.')
#         time.sleep(3)

#         # create device handle，and connect to ECU
#         self.dev = self.app.Devices.Add(device_name, a2l_name, "XCP", 1)
#         print('Device \'' + device_name + '\' added.')
        
#     def start(self):
#         # retry = 0
#         # retry_counter = 5
#         # # try to establish measurement within 5s timeout
#         # while not self.app.Measurement.Running and (retry < retry_counter):
#         #     self.app.Measurement.Start()
#         #     time.sleep(1)
#         #     retry += 1
#         # if (retry == retry_counter):
#         #     raise RuntimeWarning("CANape start measuremet failed, Please Check Connection!")
#         # Clear measurement list of all modules
#         for dev in self.app.Devices:
#             for task in dev.Tasks:
#                 if task.Channels.Count > 0:
#                     task.Channels.Clear()

#         # Configure measurement list for the XCP device
#         measObjects_XCPsim = ["channel1", "channel2", "channel3"]
#         # -> First select and get the DAQ event to be used
#         taskSel = self.dev.Tasks("Soc20msSigGen")
#         # -> Finally insert the signals into the measurement list
#         for signal in measObjects_XCPsim:
#             taskSel.Channels.Add(signal)
#             # Define the process to save the signal into the measurement file
#             taskSel.Channels(signal).Save2MDF = True
#         self.app.Measurement.Start()
        
#     def add_calibration_object(self, object_name):
#         # 通过已创建的device句柄添加标定变量，并创建变量对象
#         self.dev.CalibrationObjects.Add(object_name)
#         calob = self.dev.CalibrationObjects.Item(object_name)
#         print(object_name + ' added as calibration object.')
#         return calob

#     def calibration_read(self, signal_name):
#         # 通过已创建的device句柄添加标定变量，并创建变量对象
#         calbration_object = self.add_calibration_object(signal_name)

#         # 先读取一遍标定量的值以便于后面验证是否标定成功
#         calbration_object.Read()
#         myValue = calbration_object.Value
#         # print('Value of before changed: %i.' % myValue)
#         return myValue

#     def calibration_write(self, signal_name, value):
#         # 通过已创建的device句柄添加标定变量，并创建变量对象
#         calbration_object = self.add_calibration_object(signal_name)

#         # 先读取一遍标定量的值以便于后面验证是否标定成功
#         calbration_object.Read()
#         myValue = calbration_object.Value
#         print('Value of before changed: %i.' % myValue)

#         # 改变标定量的值
#         calbration_object.value = value
#         calbration_object.write()

#         # 再次读取标定量的值，确认是否修改成功
#         calbration_object.Read()
#         myValue = calbration_object.Value
#         print('Value of after changed: %i.' % myValue)
    
#     def stop(self):
#         if self.app.Measurement.Running:
#             self.app.Measurement.Stop()
#         else:
#             pass
    
#     def exit(self):
#         # close CANape simulation
#         if (self.app != None):
#             print("close cna ...")
#             # self.stop_Measurement()
#             self.app.Quit()
#             self.app = None