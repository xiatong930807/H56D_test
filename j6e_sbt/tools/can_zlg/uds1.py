import pytest
import threading
import sys
import os
import re
import time
# 获取当前文件的绝对路径
current_file_path = os.path.abspath(__file__)
# D:\BAKFILE\vs-dr-xiatong\桌面\yipengwu\j6e_sbt\testcases\test_process_restart.py
# 定位到项目根目录（j6e_sbt）
project_root = os.path.dirname(os.path.dirname(current_file_path))
# 将项目根目录添加到模块搜索路径
sys.path.insert(0, project_root)
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
from tools.can_zlg.zlgcan import *
from tools.can_zlg.uds import *
from interface.power_control import*

from CALkey.test import *


# 常量定义（根据ZLG官方文档调整）
ZCAN_USBCANFD_200U = 4
ZCAN_CHANNEL_CANFD = 0
ZCAN_DEVICE_TYPE = ZCAN_USBCANFD_200U

# CAN FD帧结构体（根据zlgcan.h定义）
class ZCAN_Transmit_Data(Structure):
    _fields_ = [
        ("transmit_type", c_uint),    # 传输类型
        ("frame", c_ubyte),           # 帧格式：0-标准帧，1-扩展帧
        ("remote", c_ubyte),          # 远程帧标志
        ("extern_flag", c_ubyte),     # 扩展帧标志
        ("reserved", c_ubyte),        # 保留
        ("can_id", c_uint),           # CAN ID
        ("len", c_ubyte),            # 数据长度
        ("data", c_ubyte * 64),       # 数据
        ("interval", c_ushort),      # 发送间隔(ms)
        ("timestamp", c_ushort)       # 时间戳
    ]

class ZCAN_Receive_Data(Structure):
    _fields_ = [
        ("can_id", c_uint),           # CAN ID
        ("len", c_ubyte),            # 数据长度
        ("data", c_ubyte * 64),       # 数据
        ("timestamp", c_ulonglong),  # 时间戳
        ("channel", c_ubyte),        # 接收通道
        ("reserved", c_ubyte * 3)     # 保留
    ]

# 加载ZLGCAN.dll（确保DLL在系统路径或相同目录）
try:
    zcan_dll = cdll.LoadLibrary(os.path.join(os.path.dirname(__file__), "zlgcan.dll"))

except Exception as e:
    print(f"加载ZLGCAN.dll失败: {e}")
    sys.exit(1)

zcanlib = ZCAN()

# 定义函数原型
zcan_dll.ZCAN_OpenDevice.argtypes = [c_int, c_int, c_char_p]
zcan_dll.ZCAN_OpenDevice.restype = c_void_p

zcan_dll.ZCAN_InitCAN.argtypes = [c_void_p, c_int, POINTER(ZCAN_Transmit_Data)]
zcan_dll.ZCAN_InitCAN.restype = c_int

zcan_dll.ZCAN_StartCAN.argtypes = [c_void_p, c_int]
zcan_dll.ZCAN_StartCAN.restype = c_int

zcan_dll.ZCAN_Transmit.argtypes = [c_void_p, c_int, POINTER(ZCAN_Transmit_Data), c_int]
zcan_dll.ZCAN_Transmit.restype = c_int

zcan_dll.ZCAN_Receive.argtypes = [c_void_p, c_int, POINTER(ZCAN_Receive_Data), c_int, c_int]
zcan_dll.ZCAN_Receive.restype = c_int

zcan_dll.ZCAN_CloseDevice.argtypes = [c_void_p]
zcan_dll.ZCAN_CloseDevice.restype = None

def send_diag_request(dev_handle, chn, can_id, data, timeout=1000):
    """发送诊断请求并等待响应"""
    tx_data = ZCAN_Transmit_Data()
    tx_data.can_id = can_id
    tx_data.len = len(data)
    tx_data.frame = 1  # 扩展帧
    for i in range(tx_data.len):
        tx_data.data[i] = data[i]
    
    # 发送请求
    if zcanlib.ZCAN_Transmit(dev_handle, chn, byref(tx_data), 1) <= 0:
        print(f"发送请求失败: {bytes(data).hex()}")
        return None
    
    # 等待响应
    start_time = time.time()
    while (time.time() - start_time) * 1000 < timeout:
        rx_data = ZCAN_Receive_Data()
        received = zcan_dll.ZCAN_Receive(dev_handle, chn, byref(rx_data), 1, 100)
        if received > 0 and rx_data.can_id == (can_id + 8):  # 假设响应ID+8
            return bytes(rx_data.data[:rx_data.len])
        time.sleep(0.01)
    return None

# def calculate_security_key(seed):
#     """调用安全访问DLL计算密钥"""
#     seed_len = len(seed)
#     seed_buf = (c_ubyte * seed_len)(*seed)
#     key_buf = (c_ubyte * 4)()  # 假设密钥长度为4字节
#     if security_dll.CalculateKey(seed_buf, seed_len, key_buf, 4) == 0:
#         return bytes(key_buf)
#     raise RuntimeError("密钥计算失败")

def main():
    # 打开设备
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
    # 初始化通道（复用已有的canfd_start函数）
    dev_handle = canfd_start(zcanlib, device_handle, 0)  # 假设通道0
    
    try:
        # 1. 进入扩展会话 (10 03)
        print(">>> 发送10 03进入扩展会话")
        response = send_diag_request(dev_handle, 0, 0x774, bytes.fromhex("10 03"))
        if not response or response[0] != 0x50 or response[1] != 0x03:
            print("进入扩展会话失败")
            return
        print(f"<<< 收到响应: {response.hex()}")
        
        # 2. 安全访问-请求种子 (27 01)
        print(">>> 发送27 01请求种子")
        response = send_diag_request(dev_handle, 0, 0x774, bytes.fromhex("27 01"))
        if not response or response[0] != 0x67 or response[1] != 0x01:
            print("请求种子失败")
            return
        seed = response[2:]
        print(f"<<< 收到种子: {seed.hex()}")
        
        # 3 安全访问-发送密钥 (27 02 + key)
        try: 
            key = generate_key(seed,1)
            print(f">>> 计算得到密钥: {key.hex()}")
            request_data = bytes.fromhex("27 02") + key
            response = send_diag_request(dev_handle, 0, 0x774, request_data)
            if not response or response[0] != 0x67 or response[1] != 0x02:
                print("发送密钥失败")
                return
            print(f"<<< 安全访问成功: {response.hex()}")
        except Exception as e:
            print(f"安全访问异常: {e}")
            return
        
        # 4. 发送31 01 7403请求
        print(">>> 发送31 01 7403")
        response = send_diag_request(dev_handle, 0, 0x774, bytes.fromhex("31 01 74 03"))
        if not response:
            print("未收到响应")
        else:
            print(f"<<< 收到响应: {response.hex()}")
            
    finally:
        zcan_dll.ZCAN_CloseDevice(dev_handle)

if __name__ == "__main__":
    main()
