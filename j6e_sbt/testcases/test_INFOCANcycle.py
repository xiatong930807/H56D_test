import pytest
import cantools
import time
import sys
import os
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
from collections import defaultdict
from typing import Dict, List

# 配置参数
DBC_PATH = "D:\j6e_sbt\DBC\H56D_Matrix_INFO_V5.2.1_ADCU.dbc"
ABITRATE = 500000  # 仲裁段波特率
DBITRATE = 2000000  # 数据段波特率
TEST_DURATION = 60  # 测试持续时间（秒）



def load_adcu_messages(dbc_path:str)->Dict[int,str]:
    """加载DBC文件并获取ADCU节点发出的CANFD报文"""
    db = cantools.database.load_file(dbc_path)
    return {
        msg.frame_id: msg.name
        for msg in db.messages
        if (
            # 兼容新旧版本属性名
            (hasattr(msg, 'senders') and "ADCU" in msg.senders) or
            (hasattr(msg, 'transmitter') and "ADCU" in msg.transmitter) or
            (hasattr(msg, 'transmitters') and "ADCU" in msg.transmitters)
        )
    }
    

@pytest.fixture(scope="module")


def can_device():
    zcanlib = ZCAN()
    # 初始化设备
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
    # 初始化通道（复用已有的canfd_start函数）
    chn_handle = canfd_start(zcanlib, device_handle, 0)  # 假设通道0
    yield zcanlib, device_handle   
    # 通过yield将设备对象和句柄传递给测试函数
    # 测试执行期间保持设备运行

    # 测试结束后执行清理（无论测试是否成功）
    # 停止设备通道
    # zcanlib.ResetCAN(chn_handle)
    # zcanlib.CloseDevice(device_handle)
    #  # 关闭设备释放资源
    # logger.info("设备资源已释放")


def test_message_period(can_device):
    """CANFD报文周期检测测试"""
    zcanlib, device_handle = can_device
    adcu_messages = load_adcu_messages(DBC_PATH)
    
    # 存储时间戳数据 {can_id: List[timestamp]}
    timestamp_data = defaultdict(list)
    start_time = time.time()
    while time.time() - start_time < TEST_DURATION: 
        msgs,ret = zcanlib.ReceiveFD(device_handle, rcv_num=1000000)
        if ret > 0:
            for msg in msgs[:ret]:
                can_id = msg.frame.can_id
                if can_id in adcu_messages:
                    timestamp_data[can_id].append(time.time())
    zcanlib.CloseDevice(device_handle)
    logger.info("设备资源已释放")

    #     msgs = ZCAN_ReceiveFD_Data()
    #     for msg in msgs:
    #         can_id = msgs.frame.can_id
    #         if can_id in adcu_messages:
    #             # 检查消息的仲裁ID是否在预定义的ADCU报文列表中
    #             timestamp_data[can_id].append(time.time())
    #             # 将当前时间戳添加到对应CAN ID的记录列表中
    # zcanlib.CloseDevice(device_handle)
    # logger.info("设备资源已释放")
   
    for can_id, name in adcu_messages.items():
        timestamps = timestamp_data.get(can_id, [])
        
        # 检查是否收到足够数据
        # assert len(timestamps) >= 2, f"No messages received for {name} (0x{can_id:X})"
        
        # 计算周期（单位：毫秒）
        periods = [(timestamps[i] - timestamps[i-1]) * 1000 for i in range(1, len(timestamps))]

        # 统计指标
        avg = sum(periods) / len(periods)
        max_period = max(periods)
        min_period = min(periods)
        
        # 计算偏差
        max_deviation = abs((max_period - avg) / avg)
        min_deviation = abs((avg - min_period) / avg)
        
        logger.info(f"\n{name} (0x{can_id:X}) Results:")
        logger.info(f"Average: {avg:.2f}ms")
        logger.info(f"Max: {max_period:.2f}ms ({max_deviation*100:.1f}%)")
        logger.info(f"Min: {min_period:.2f}ms ({min_deviation*100:.1f}%)")
        
        # 断言检查
        # assert max_deviation <= 0.1, f"Max周期偏差超过10% ({max_deviation*100:.1f}%)"
        # assert min_deviation <= 0.1, f"Min周期偏差超过10% ({min_deviation*100:.1f}%)"
