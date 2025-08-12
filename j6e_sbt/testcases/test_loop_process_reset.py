# @Created at: 2025/02/27 14:06:33
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: describe your code here
import pytest
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
ip = "ADCU_A_1000"
test_launch_times = args['test_ps_launch_times']
em_max_pull_times = args['em_max_pull_up_times']
ps_list = [process['command'] for process in args['processes']]

def Em_daemon_pull_up_times():
    case_result = True
    current_function_name = inspect.currentframe().f_code.co_name
    logger.info(f'---------------Run Process restart steps: {current_function_name}')
    # 排除不是由em-daemon拉起的进程
    exclude_ps = {'/bin/mcu_proxy', '/bin/em-daemon', '/bin/sm-daemon'}
    valid_ps_list = [ps for ps in ps_list if ps not in exclude_ps]
    for ps in valid_ps_list:
        SshShell(ip, [f'pkill -f -9 {ps}'])
        kill_time = time.time() 
    pass

def Cyclic_maunally_restart_all_process():
    case_result = True
    current_function_name = inspect.currentframe().f_code.co_name
    logger.info(f'---------------Run Process restart steps: {current_function_name}')

    ps_list = [process['command'] for process in args['processes'] if 'em-daemon' not in process['command']]
    sh_list = [process['launch_sh'] for process in args['processes'] if 'em-daemon' not in process['command']]
    
    # kill em进程
    kill_ps(ip, 'em-daemon')

    for launch_time in range(test_launch_times):
        logger.info(f'---------------Process launch time:({launch_time}/{test_launch_times})')

        # 杀死所有进程
        for ps in ps_list:
            if kill_ps(ip, ps):
                logger.info(f"{ps} 进程成功kill。")   
            else:
                logger.error(f"{ps} 进程无法kill。")  
        time.sleep(5)

        # 拉起所有进程
        for launch_sh in sh_list:
            SshShell(ip, [f'nohup bash {launch_sh} > /dev/null 2>&1 &'])
            time.sleep(1)
        time.sleep(3)
        # 检查初始id
        init_dags, init_pids = Get_init_dagIDs(ip)
        if init_pids:
            time.sleep(60)
            # id是否变化
            if not Chk_dagID(ip, init_dags, init_pids):
                case_result = False      
        else:
            logger.error(f"存在进程未成功拉起!!!")
            case_result = False
            
    return case_result


# @pytest.mark.parametrize("case_func, expected", [
    
#     (Em_daemon_pull_up_times, True),
#     (Cyclic_maunally_restart_all_process, True)

# ])

# def test_launch_ps(case_func, expected):
#     print()
#     assert case_func() == expected