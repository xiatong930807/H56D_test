# @Created at: 2025/02/07 14:58:53
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: 实车休眠唤醒测试

import pytest
import threading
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
from interface.power_control import*

ip = "ADCU_B_1000_T4"
# ip = "ADCU_A_1000_4"
# ip = "ADCU_A_1000_2"
reset_times = 100


def h56d_process_test():
# 主测试循环
    case_result = True
    logger.info(f'---------------台架反复KL15 ON/OFF唤醒测试---------------')
    for reset_time in range(reset_times):
        logger.info(f'========测试循环:({reset_time}/{reset_times})========')
        ps = None
        ps = KoradPowerSupply(port="COM9")
        ps.output_on() 
        time.sleep(20) 
        try:
            adcu_normal_time = PingIp(ip)
            if adcu_normal_time:
                logger.info(f"---------------ADCU唤醒时间: {adcu_normal_time},reset times:({reset_time}/{reset_times})")
                if not Chk_J6e_Node(ip):
                    case_result = False
                    download_app_log(ip, f'Power_reset_{reset_time}')

            else:
                case_result = False
                logger.info(f"---------------ADCU唤醒失败: 超5min未唤醒,reset times:({reset_time}/{reset_times})")
        finally:
            ps.output_off() 
            
            adcu_sleep_time = NotPingIp(ip)
            if adcu_sleep_time:
                logger.info(f"---------------ADCU休眠时间: {adcu_sleep_time},reset times:({reset_time}/{reset_times})")
            else:
                case_result = False
                logger.info(f"---------------ADCU休眠失败: 超5min未休眠,reset times:({reset_time}/{reset_times})")
    return case_result




@pytest.mark.parametrize("case_func, expected", [
    (h56d_process_test, True)
])

def test_process(case_func, expected):
    print()
    assert case_func() == expected