# @Created at: 2025/04/29 18:27:05
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: 电压异常测试 https://hav4xarv6k.feishu.cn/docx/S8mednZPfor8PTxpFkYc6VdKnKb

import pytest

from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
from interface.power_control import KoradPowerSupply


@pytest.mark.parametrize("case_func, expected", [
    (PowerReset_test_kl15_2tb, True),
    (PowerReset_test_kl30_2tb, True),
    (PowerReset_test_kl15, True),
    (test, True)
    
])

def test_power_reset(case_func, expected):
    print()
    assert case_func() == expected
