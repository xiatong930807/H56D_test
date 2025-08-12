import pytest
import threading
import sys
import os
current_file_path = os.path.abspath(__file__)
project_root = os.path.dirname(os.path.dirname(current_file_path))
sys.path.insert(0, project_root)
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
from tools.can_zlg.zlgcan import *

ip = "ADCU_B_1000_T4"
# ip = "ADCU_A_1000_4"
# ip = "ADCU_A_1000_2"


def synctime():
    SshShell(ip, ['pkill -15 -f ptp4l',
                        'pkill -15 -f phc2sys'])
    modify_datetime(ip)

def test_kasan_errors(ip: str) -> bool:
    """
    测试用例1：检查历史内核日志中的KASAN错误
    返回: True表示测试通过(无错误), False表示测试失败(检测到错误)
    """
    # 组合命令：搜索所有历史内核日志中的KASAN报告
    command = "grep -r 'kasan' /log/kernel/archive/ 2>/dev/null || true"
    
    # 执行命令并获取输出
    output = ExecCommand(ip, command, True)
    
    # 输出调试信息（实际使用时可以移除）
    print(f"KASAN检查输出:\n{output if output else '<空>'}")

    # 判断测试结果
    if output and output.strip():
        logger.error(f'❌---测试失败：检测到KASAN内存错误')
        return False
    logger.info(f'✅---测试通过：未检测到KASAN内存错误')
    return True

def test_kmemleak(ip: str) -> bool:
    """
    测试用例2：检查kmemleak内存泄漏
    返回: True表示测试通过(无泄漏), False表示测试失败(检测到泄漏)
    """
    try:
        # 步骤1: 清空之前的泄漏报告
        ExecCommand(ip, "echo clear > /sys/kernel/debug/kmemleak", True)
        
        # 步骤2: 触发内存泄漏扫描
        ExecCommand(ip, "echo scan > /sys/kernel/debug/kmemleak", True)
        
        # 等待扫描完成（根据系统负载可能需要调整）
        time.sleep(10)  # 等待扫描完成
        
        # 步骤3: 获取泄漏报告
        command = "cat /sys/kernel/debug/kmemleak"
        output = ExecCommand(ip, command, True)
        
        # 输出调试信息（实际使用时可以移除）
        print(f"kmemleak报告:\n{output if output else '<空>'}")

        # 判断测试结果
        if output and output.strip():
            # 过滤掉kmemleak自身的报告头
            if "unreferenced object" in output:
                print("测试失败：检测到内存泄漏")
                return False
        print("测试通过：未检测到内存泄漏")
        return True
        
    except Exception as e:
        print(f"kmemleak测试异常: {str(e)}")
        return False  # 出现异

@pytest.mark.parametrize("case_func, expected", [
    (test_kasan_errors, True)
    (test_kmemleak, True)
])

def test_wake_up(case_func, expected):
    print()
    assert case_func() == expected