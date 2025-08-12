import pytest
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
from interface.serialLog_control import SerialLogger
ip = "ADCU_A_1000_4"
relay_com = 'COMX'
reset_times = 1000

def PowerReset_sync():
    case_result = True
    current_function_name = inspect.currentframe().f_code.co_name
    logger.info(f'---------------Run power reset time sync steps: {current_function_name}')
    relay = RelayController(relay_com)
    for reset_time in range(reset_times):
        logger.info(f'---------------power reset times:({reset_time}/{reset_times})')
        
        relay.open_relay(1)
        # 计算进程全部下线时间？
        logger.info("---Power off---")
        time.sleep(5)

        relay.close_relay(1)
        logger.info("---Power on---")
        if PingIp(ip):
            logger.info("---Enter Normal State, ADCU ssh online!---")
            # check项
            SshShell(ip, ['bash /app/phigent/psd-release/pgbag/launch/launch_pgbag_echo.sh front_radar_topic > /map/front_radar_topic.log'])
            info = ExecCommand(ip, f"tac front_radar_topic.log | grep 'sync_timestamp_ms' | head -n 1'", True) 
            # 正则化匹配时间戳，判断时间戳是否异常
            # SshShell(ip, ['cd /ld_data/wuyipeng', 
            #       f'tar -czvf log_{ota_time}.tar.gz /log/',
            #       f'mv /ld_data/wuyipeng/ota.log /ld_data/wuyipeng/log_ota_{ota_time}.log'])
        else:
            logger.error("---Can not Enter Normal State, ADCU ssh offline!---")
            
            case_result = False

    relay.close_serial()
    return case_result
    

@pytest.mark.parametrize("case_func, expected", [
    
    (PowerReset_sync, True)
    
])

def test_time_sync(case_func, expected):
    print()
    assert case_func() == expected