# @Created at: 2025/02/07 14:58:53
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: describe your code here

import pytest
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
ip = "ADCU_A_1000"
run_hours = args['longtime_run_hours']
check_interval = 10 #秒



def Chk_process_top(process_name, command, thre_cpu, thre_mem):
    logger.info(f'---------------Run process CPU/MEM check steps: {process_name}')
    plt, p99_cpu, p99_mem = draw_dag_top_plt(command, process_name)
    return Chk_dag_cpu_and_mem(p99_cpu, p99_mem, thre_cpu, thre_mem)

def Long_time_driving():
    case_result = True
    current_function_name = inspect.currentframe().f_code.co_name
    logger.info(f'---------------Run Long time driving scene fillback steps: {current_function_name}')
    # modify_datetime(ip)
    # time.sleep(30)
    # 获取上电后的进程号
    init_dags, init_pids = Get_init_dagIDs(ip)
    last_time = ExecCommand(ip, 'date +%s', True)
    
    # 进入无限循环，每隔一段时间检查一次
    start_time = datetime.now()
    while True:
        elapsed_time = (datetime.now() - start_time).total_seconds()
        if elapsed_time > run_hours * 3600:
            logger.info("循环已超过最大测试时间，结束监控。")
            break
        time.sleep(check_interval)

        current_time = ExecCommand(ip, 'date +%s', True)
        time_check = int(current_time) > int(last_time)
        if not time_check:
            logger.error(f"时间检查失败，当前时间戳: {current_time}，上次时间戳: {last_time}")
        last_time = current_time  # 更新上一次时间为当前时间

        # 检查项目
        check_items = [
            Chk_dagID(ip, init_dags, init_pids),
            Chk_J6e_temp(ip),
            time_check
        ]
        case_result = not all(check_items)
        
    return case_result


@pytest.mark.parametrize("case_func, expected", [

    (Long_time_driving, True),
    # (Long_time_parking, True),
    # (Long_time_sentry, True),
])
def test_longtime_run_fillback(case_func, expected):
    print()
    assert case_func() == expected


# 生成测试用例参数
def generate_test_params():
    params = []
    for process in args['processes']:
        process_name = process.get('name')
        command = process.get('command')
        thre_cpu = process.get('cpu_threshold') * 6
        thre_mem = process.get('mem_threshold')
        expected = True
        params.append((process_name, command, thre_cpu, thre_mem, expected))
    return params

@pytest.mark.parametrize("process_name, command, thre_cpu, thre_mem, expected", generate_test_params())
def test_longtime_run_cpu_mem(process_name, command, thre_cpu, thre_mem, expected):
    print()
    assert Chk_process_top(process_name, command, thre_cpu, thre_mem) == expected


