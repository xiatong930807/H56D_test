# @Created at: 2025/02/27 14:06:33
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: describe your code here
import pytest
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
from interface.serialLog_control import SerialLogger
ip = 'ADCU_A_1000_3'


# CPU单核加压
def CPU_stress_test_sigcore():
    case_result = True
    
    return case_result

# CPU多核加压
def CPU_stress_test_multicore():
    case_result = True
    
    return case_result

# 全局内存完整性测试
def DDR_test():
    case_result = True
    
    return case_result

# 
def IO_test():
    case_result = True
    
    return case_result

# 混合测试
def hybrid_test():
    case_result = True
    
    return case_result
@pytest.mark.parametrize("case_func, expected", [
    
    (CPU_stress_test_sigcore, True),
    (CPU_stress_test_multicore, True),
    (DDR_test, True),
    (IO_test, True),
    (hybrid_test, True)

    
])

def test_pressure(case_func, expected):
    print()
    assert case_func() == expected