# @Created at: 2025/02/27 14:06:33
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: describe your code here
import pytest
import pyautogui
import threading
from pynput import mouse
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
from interface.serialLog_control import SerialLogger
ip = 'ADCU_B_1000_T4'
ota_times = args['ota_times']
relay_com = args['relay_com']
kl15_chn = 2
LOAD_FILE = r'D:\git_project\j6e_sbt\data\J6E_SBT\database\import_sw.png'  # 导入文件
OLD_SW_FILE = r'D:\git_project\j6e_sbt\data\J6E_SBT\database\old_sw.png'  # 旧版本
NEW_SW_FILE = r'D:\git_project\j6e_sbt\data\J6E_SBT\database\new_sw.png'  # 新版本
SELECT_FILE = r'D:\git_project\j6e_sbt\data\J6E_SBT\database\select_sw_file.png'  # 打开文件
YES_IMG = r'D:\git_project\j6e_sbt\data\J6E_SBT\database\yes.png'  # 是
START_UPGRADE_IMG = r'D:\git_project\j6e_sbt\data\J6E_SBT\database\start_upgrade.png'  # 开始按钮截图
SUCCESS_IMG = r'D:\git_project\j6e_sbt\data\J6E_SBT\database\upgrade_success.png'       # 升级成功弹窗截图
CONFIRM_IMG = r'D:\git_project\j6e_sbt\data\J6E_SBT\database\confirm.png'        #点击确定按钮
UPGRADE_WAIT = 12 * 60             # 升级等待时间（秒）
CHECK_INTERVAL = 0.5 * 60               # 弹窗检测间隔（秒）


class DualPositionClicker:
    def __init__(self):
        self.stop_event = threading.Event()
        self.lock = threading.Lock()
        self.click_interval = 5  # 点击间隔(秒)
        self.positions = [(1393, 1057), (1383, 1057)]  # 两个点击位置
        self.current_pos_index = 0
        self.test_click_active = False

    def monitor_clicks(self):
        """监听鼠标点击事件以检测测试活动"""
        def on_click(x, y, button, pressed):
            if pressed and button == mouse.Button.left:
                with self.lock:
                    self.test_click_active = True
            elif not pressed and button == mouse.Button.left:
                with self.lock:
                    self.test_click_active = False

        listener = mouse.Listener(on_click=on_click)
        listener.daemon = True
        listener.start()

    def safe_dual_click(self):
        """在两个安全位置之间轮换点击"""
        original_pos = pyautogui.position()
        try:
            # 获取下一个点击位置
            with self.lock:
                if self.test_click_active:
                    return  # 如果测试正在点击则跳过
                
                target_pos = self.positions[self.current_pos_index]
                self.current_pos_index = (self.current_pos_index + 1) % len(self.positions)
            
            # 执行点击
            pyautogui.moveTo(target_pos[0], target_pos[1], duration=0.1)
            pyautogui.click()
            
        finally:
            # 确保鼠标移回原位置
            pyautogui.moveTo(original_pos.x, original_pos.y, duration=0.1)

    def run(self):
        """防息屏点击主循环"""
        self.monitor_clicks()
        
        while not self.stop_event.is_set():
            self.safe_dual_click()
            time.sleep(self.click_interval)

    def start(self):
        """启动防息屏线程"""
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def stop(self):
        """停止防息屏"""
        self.stop_event.set()
        self.thread.join(timeout=1)

def click_button(image_path, desc="按钮", retry=3):
    """智能点击按钮（带重试）"""
    for attempt in range(1, retry+1):
        try:
            pos = pyautogui.locateCenterOnScreen(
                image_path,
                confidence=0.9,
                grayscale=True,
                minSearchTime=5
            )
            if pos:
                pyautogui.click(pos)
                logger.info(f"成功点击 {desc}")
                return True
            logger.warning(f"第{attempt}次尝试未找到 {desc}")
        except Exception as e:
            logger.error(f"点击异常: {str(e)}")
        
        time.sleep(2)
    return False

def check_success_popup():
    """检测成功弹窗"""
    try:
        return pyautogui.locateOnScreen(
            SUCCESS_IMG,
            confidence=0.6,
            grayscale=True,
            minSearchTime=3
        ) is not None
    except Exception as e:
        logger.info(f"升级进行中: {str(e)}")
        return False

def check_comfirm_popup():
    """检测确定弹框"""
    try:
        return pyautogui.locateOnScreen(
            CONFIRM_IMG,
            confidence=0.9,
            grayscale=True,
            minSearchTime=3
        ) is not None  
        
    except Exception as e:
        logger.info(f"确定弹窗检测中: {str(e)}")
        return False

def vdc_flash(cycle):
    """执行单次升级流程"""
    # 导入文件
    click_button(LOAD_FILE, "导入按钮")
    
    if cycle % 2 == 0:
        # 选择左边的软件包
        logger.info("选择旧软件包")
        click_button(OLD_SW_FILE, "旧软件包按钮")
        
    else:
        logger.info("选择新软件包")
        click_button(NEW_SW_FILE, "新软件包按钮")
    # 点击打开  
    click_button(SELECT_FILE, "打开按钮")  
   
    # 点击是   
    click_button(YES_IMG, "是按钮")  

    # 触发升级
    if not click_button(START_UPGRADE_IMG, "开始升级按钮"):
        logger.error("无法启动升级流程")
        return False

    # 等待升级完成
    start_time = time.time()
    flag = False
    while time.time() - start_time < UPGRADE_WAIT:
        if check_success_popup():
            logger.info(f"检测到第{cycle}次升级成功")
            click_button(CONFIRM_IMG, "确定按钮")
            flag = True
            break
        # elif check_comfirm_popup():
        #     click_button(CONFIRM_IMG, "确定按钮")
        #     logger.error(f"升级异常，已点击确定按钮，计划下一次升级")
        time.sleep(CHECK_INTERVAL)
        pyautogui.click(x=1393, y=1057)
        
        # # 每5分钟输出等待状态
        # if (time.time() - start_time) % 300 < CHECK_INTERVAL:
        #     logger.info(f"升级已进行 {int((time.time()-start_time)/60)} 分钟")
        
    # 冷却时间
    time.sleep(5)
    return flag

# 反复刷写，从A刷到B，再刷到A
# 前提条件
# 1.把两个版本fota包放到指定目录d:软件升级包，旧的包在上，新的包在下
# 2.VDC软件打开，配置好刷写界面，选定好版本B的fota包路径
# 3.VDC软件windows+←，左侧贴靠

# 导入文件 X=283, Y=111
# 文件1 X=306, Y=243
# 文件2 X=632, Y=247
# 打开 X=661, Y=512
# 是 X=634, Y=570
# 开始刷写 X=103, Y=255
def testcase_vdc_doip_ota_A_B_A():    
    case_result = True
    init_version_info = ExecCommand(ip, 'cat /etc/version', True) 
    logger.info(f'压测开始前 version: {init_version_info}!')
    # 左边的软件包
    # a_sw_zip = r'D:\软件升级包\FOTA_B_H56D_Ver0.80.02_20250320_00_ISP_all_in_one_signed_2025-04-09.zip'
    # a_sw_str = get_sw_version_str(a_sw_zip)
    a_sw_str = '0.81.00-B release 20250411-162853'
    # 右边的软件包
    # b_sw_zip = r'D:\软件升级包\H56D-FOTA-Ver0.81.00-2025-04-11_16-12-59-B-all_in_one_signed.zip'
    # b_sw_str = get_sw_version_str(b_sw_zip)
    b_sw_str = '0.81.00-B release 20250415-132354'
    
    # -------------根据循环次数的奇偶性决定刷写的目标版本-------------#
    for ota_time in range(ota_times):
        logger.info(f'---------------OTA times:({ota_time}/{ota_times})')
        flag = True
        
        SshShell(ip, ['pkill -15 -f ptp4l',
                      'pkill -15 -f phc2sys'])
        modify_datetime(ip)
        time.sleep(10)
        # 偶数次循环，刷到A
        if ota_time % 2 == 0:
            logger.info(f"======== A-开始VDC DoIP升级 目标版本 {a_sw_str} ========")
            if vdc_flash(ota_time):
                logger.info(f'------VDC DoIP OTA Steps passed.') 
                version_info = ExecCommand(ip, 'cat /etc/version', True) 
                logger.info(f'当前版本 version: {version_info}!')
                if a_sw_str in version_info:
                    logger.info(f'------DoIP OTA to {a_sw_str} successfully.')
                else:
                    logger.error(f'------DoIP OTA Steps OK, but sw version not {a_sw_str}!!!') 
                    flag = False  
            else:
                logger.error(f'------DoIP OTA Steps failed!!!') 
                flag = False    
            
        # 奇数次循环，刷到B
        else:
            logger.info(f"======== B-开始VDC DoIP升级 目标版本 {b_sw_str} ========")
            if vdc_flash(ota_time):
                logger.info(f'------VDC DoIP OTA Steps passed.') 
                version_info = ExecCommand(ip, 'cat /etc/version', True) 
                logger.info(f'当前版本 version: {version_info}!')
                if b_sw_str in version_info:
                    logger.info(f'------DoIP OTA to {b_sw_str} successfully.')
                else:
                    logger.error(f'------DoIP OTA Steps OK, but sw version not {b_sw_str}!!!') 
                    flag = False  
            else:
                logger.error(f'------DoIP OTA Steps failed!!!') 
                flag = False

        # -------------刷写过程中如有异常则拷出日志-------------#
        if not flag:
            logger.error(f'---------------OTA({ota_time}/{ota_times}) FAILED, SCP ALL LOG!')
            case_result = False
            SshShell(ip, ['cd /ld_data/wuyipeng', 
                    f'tar -czvf log_{ota_time}.tar.gz /log/',
                    f'tar -czvf log_app_{ota_time}.tar.gz /ld_data/phigent/app/'],
                    f'cp /etc/version log_version_{ota_time}.log')
            SshScp(ip, [[f'/ld_data/wuyipeng/log_{ota_time}.tar.gz', args['test_version_data'], 'pull'],
                        [f'/ld_data/wuyipeng/log_app_{ota_time}.tar.gz', args['test_version_data'], 'pull'],
                        [f'/ld_data/wuyipeng/log_version_{ota_time}.log', args['test_version_data'], 'pull']])
            SshShell(ip, [f'rm /ld_data/wuyipeng/log_*'])

    return case_result

def OLD_DoIP_OTA_Loop_A_B_A_ver1():
    case_result = True
    relay = RelayController(relay_com)
    
    a_version_info = ExecCommand(ip, 'cat /etc/version', True) 
    logger.info(f'SW A version: {a_version_info}!')
    ota_sw_zip = r'''C:\Users\8230486\Downloads\FOTA_B_H56D_Ver0.80.02_20250320_00_ISP_all_in_one_signed_2025-04-09.zip'''
    b_version_info = get_sw_version_str(ota_sw_zip)
    
    # -------------根据循环次数的奇偶性决定刷写的目标版本-------------#
    for ota_time in range(ota_times):
        logger.info(f'---------------OTA times:({ota_time}/{ota_times})')
        flag = True
        time.sleep(60)
        # 偶数次循环，从A刷到B
        # 走VDC刷写
        if ota_time % 2 == 0:
            logger.info(f"======== 开始VDC DoIP升级 ========")
            if vdc_flash(ota_times):
                logger.info(f'------DoIP OTA Steps passed.') 
                if b_version_info in ExecCommand(ip, 'cat /etc/version', True):
                    logger.info(f'------DoIP OTA to {b_version_info} successfully.')
                else:
                    logger.error(f'------DoIP OTA Steps OK, but sw version not {b_version_info} after reboot!!!') 
                    flag = False  
            else:
                logger.error(f'------DoIP OTA Steps failed!!!') 
                flag = False  

            
        # 奇数次循环，从B刷到A
        # 走板端run_ota.sh脚本刷写
        else:
            logger.info(f"======== 开始板端 OTA升级 ========")           
            
            # 开始刷写
            if run_ota_tool(ip):
                reboot_adcu(ip)
                time.sleep(30)
                if ExecCommand(ip, 'cat /etc/version', True) == a_version_info:
                    logger.info(f'------OTA to {a_version_info} successfully.')
                else:
                    logger.error(f'------OTA Steps OK, but sw version not {a_version_info} after reboot!!!') 
                    flag = False  
            else:
                logger.error(f'------OTA Steps run failed!!!') 
                flag = False  

        # -------------刷写完统一走一次KL15下电流程-------------#
        relay.open_relay(kl15_chn)
        logger.info(f"---KL15 off---")
        # 需要检查下电流程
        adcu_sleep_time = NotPingIp(ip)
        if adcu_sleep_time and adcu_sleep_time < 300:
            logger.info(f"---Enter Sleep State, ADCU ssh offline! delay: {adcu_sleep_time} s ---")
        else:
            logger.error(f"---Can not Enter Sleep State within 300 s! delay: {adcu_sleep_time} s---")
            flag = False
        relay.close_relay(kl15_chn)
        logger.info(f"---KL15 on---")
        # 需要检查上电流程
        adcu_normal_time = PingIp(ip)
        if adcu_normal_time and adcu_normal_time < 30:
            logger.info(f"---Enter Normal State, ADCU ssh online! delay: {adcu_normal_time} s ---")
            if not Chk_ota_env(ip):
                flag = False
        else:
            logger.error(f"---Can not Enter Normal State within 30 s! delay: {adcu_normal_time} s---")
            flag = False

        # -------------刷写过程中如有异常则拷出日志-------------#
        if not flag:
            logger.error(f'---------------OTA({ota_time}/{ota_times}) FAILED, SCP ALL LOG!')
            case_result = False
            SshShell(ip, ['cd /ld_data/wuyipeng', 
                    f'tar -czvf log_{ota_time}.tar.gz /log/',
                    f'tar -czvf log_app_{ota_time}.tar.gz /ld_data/phigent/app/',
                    f'mv /ld_data/wuyipeng/ota.log /ld_data/wuyipeng/log_ota_{ota_time}.log'])
            SshScp(ip, [[f'/ld_data/wuyipeng/log_{ota_time}.tar.gz', args['test_version_data'], 'pull'],
                        [f'/ld_data/wuyipeng/log_app_{ota_time}.tar.gz', args['test_version_data'], 'pull'],
                        [f'/ld_data/wuyipeng/log_ota_{ota_time}.log', args['test_version_data'], 'pull']])
            SshShell(ip, [f'rm /ld_data/wuyipeng/log_*'])

    relay.close_serial()
    return case_result



def Run_DoIP_OTA_Loop_A_B_A():
    
    try:
        # 启动防息屏点击器
        clicker = DualPositionClicker()
        clicker.start()

        # 测试用例逻辑
        return testcase_vdc_doip_ota_A_B_A()

        
    except Exception as e:
        logger.error(f'测试出错: {e}')
        return False
    finally:
        # 测试完成后停止防息屏
        clicker.stop()
        logger.info('测试完成')



@pytest.mark.parametrize("case_func, expected", [
    
    (Run_DoIP_OTA_Loop_A_B_A, True),
    (testcase_vdc_doip_ota_A_B_A, True)

    
])

def test_ota_doip(case_func, expected):
    print()
    assert case_func() == expected