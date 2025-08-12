# -*- coding:utf-8 -*-
import time
import ctypes
import sys
import os
import threading
import queue
import hashlib
# 获取当前文件的绝对路径
current_file_path = os.path.abspath(__file__)
# D:\BAKFILE\vs-dr-xiatong\桌面\yipengwu\j6e_sbt\testcases\test_process_restart.py
# 定位到项目根目录（j6e_sbt）
project_root = os.path.dirname(os.path.dirname(current_file_path))
# 将项目根目录添加到模块搜索路径
sys.path.insert(0, project_root)
from ctypes import c_ubyte, byref
from tools.can_zlg.zlgcan import ZCAN,ZCAN_Transmit_Data, ZCAN_Receive_Data,_ZCAN_CHANNEL_CANFD_INIT_CONFIG, ZCAN_CHANNEL_INIT_CONFIG,ZCAN_USBCANFD_200U, ZCAN_STATUS_OK, ZCAN_TYPE_CANFD
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
from ctypes import *
from Cryptodome.Cipher import AES


# 配置参数
REQUEST_ID = 0x774       # 诊断请求ID
RESPONSE_ID = 0x77C      # 诊断应答ID
CHANNEL = 0              # CAN通道号
SEED_LENGTH = 4          # Seed长度（假设为4字节）
# KEY_ALGORITHM = lambda seed: sum(seed) & 0xFF  # Key计算算法（示例：求和取低8位）

class CANDiagnostic:
    def __init__(self):
        self._thread_lock = threading.Lock()
        # 初始化运行标志
        self.running = False
        self.recv_thread = None
        self.recv_queue = queue.Queue()  # 接收队列
        self.send_lock = threading.Lock()  # 发送锁 
        self.zcanlib = ZCAN()
        self.response_event = threading.Event()  # 新增事件对象
        self.last_response = None  # 新增最后响应存储

        # 设备句柄初始化为 None
        self.device_handle = None
        self.chn_handle = None

        # 启动接收线程     # 先尝试建立连接，再启动接收线程
        try:
            self.init_device()
            self.start_receiver()
        except Exception as e:
            logger.exception("初始化失败")
            self.shutdown()  # 初始化失败时进行清理
            raise  # 重新抛出异常

    def start_receiver(self):
        """启动接收线程"""
        with self._thread_lock:
            # 检查是否已有活动线程
            if self.recv_thread and self.recv_thread.is_alive():
                # logger.warning("接收线程已在运行")
                return False
            # 初始化运行标志
            self.running = True
            # 创建并启动线程
            self.recv_thread = threading.Thread(target=self.receive_loop,name="CAN-Receiver-Thread",daemon=True )
            self.recv_thread.start()
            logger.info("CAN接收线程已启动")
            return True


    def receive_loop(self):
        """增强版的接收线程"""
        logger.info("接收线程启动")
        receive_errors = 0
        while self.running:
            try:
                # 增加接收超时处理
                msgs, num = self.zcanlib.Receive(self.chn_handle, 10)  # 减少超时时间
                if num == 0:
                    time.sleep(0.001)
                    continue
                    
                for i in range(num):
                    try:
                        frame = msgs[i].frame
                        if frame.can_id == RESPONSE_ID and frame.can_dlc >= 2:
                            data = list(frame.data)[:frame.can_dlc]
                            self.recv_queue.put(data)
                            self.last_response = data  # 存储最后响应
                            self.response_event.set()  # 触发事件
                            logger.info(f"接收应答: {bytes(data).hex().upper()}")
                    except Exception as frame_error:
                        logger.error(f"处理帧时出错: {str(frame_error)}")
                        
                receive_errors = 0  # 成功接收后重置错误计数
            except Exception as general_error:
                receive_errors += 1
                logger.error(f"接收错误 ({receive_errors}/5): {str(general_error)}")
                if receive_errors >= 5:
                    logger.critical("连续5次接收错误，停止接收线程")
                    self.running = False
                time.sleep(0.01)
        logger.info("接收线程退出")
      
    def send_request(self, data, retries=3, retry_interval=0.1):
        """增强版发送请求，带重试机制"""
        with self.send_lock:
            for attempt in range(retries):
                # 确保接收线程运行
                if not (self.recv_thread and self.recv_thread.is_alive()):
                    self.start_receiver()
                    time.sleep(0.01)
                
                # 清空之前的响应
                self.response_event.clear()
                self.last_response = None
                
                # 构造并发送消息
                msg = ZCAN_Transmit_Data()
                msg.transmit_type = 0
                msg.frame.eff = 0
                msg.frame.rtr = 0
                msg.frame.can_id = REQUEST_ID
                msg.frame.can_dlc = 8
                msg.frame.data = (c_ubyte * 8)(*data + [0] * (8 - len(data)))
                
                ret = self.zcanlib.Transmit(self.chn_handle, msg, 1)
                if ret != 1:
                    logger.error(f"发送失败(尝试{attempt+1}/{retries})，错误码: {ret}")
                    time.sleep(retry_interval)
                    continue
                
                logger.info(f"发送请求: {bytes(data).hex().upper()}")
                return True
                
            logger.error(f"发送失败，达到最大重试次数{retries}")
            return False


    def wait_response(self, expected_prefix, timeout=2):
        """改进的等待响应方法"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            # 检查事件触发
            if self.response_event.wait(timeout=0.1):
                try:
                    data = self.last_response
                    if data and data[:len(expected_prefix)] == expected_prefix:
                        logger.info(f"收到有效应答: {bytes(data).hex().upper()}")
                        return data
                finally:
                    self.response_event.clear()
            
            # 检查队列中的历史消息
            try:
                data = self.recv_queue.get_nowait()
                if data[:len(expected_prefix)] == expected_prefix:
                    logger.info(f"从队列收到有效应答: {bytes(data).hex().upper()}")
                    return data
            except queue.Empty:
                continue
                
        logger.warning(f"应答超时，预期前缀: {bytes(expected_prefix).hex().upper()}")
        return None



    def init_device(self):
        """初始化设备和CAN通道"""

        device_handle = None
        timeout = 5  # 设置5秒超时
        event = threading.Event()
        def open_device():
            nonlocal device_handle
            try:
                device_handle = self.zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
            except Exception as e:
                logger.error(f"打开设备时发生异常: {e}")
            finally:
                event.set()
        thread = threading.Thread(target=open_device)
        thread.daemon = True  # 设置为守护线程
        thread.start()
        if not event.wait(timeout):
            logger.error("打开设备超时，可能设备未连接或驱动程序有问题")
            return None  # 或者 raise TimeoutError("打开设备超时")

        if device_handle == 0:
            logger.error("打开设备失败，返回句柄为0")
            return None
        self.device_handle = device_handle
        logger.info(f"设备句柄: {self.device_handle}")
 
        self.chn_handle = self._config_canfd_channel(CHANNEL)
        logger.info(f"通道句柄: {self.chn_handle}")
        return True

    def _config_canfd_channel(self, chn):
        
        """配置CANFD通道参数"""
        # 设置波特率（示例值，需根据硬件要求调整）
        self.zcanlib.ZCAN_SetValue(self.device_handle, f"{chn}/recv_buffer_size", b"1024")
        self.zcanlib.ZCAN_SetValue(self.device_handle, f"{chn}/canfd_abit_baud_rate", b"500000")
        self.zcanlib.ZCAN_SetValue(self.device_handle, f"{chn}/canfd_dbit_baud_rate", b"2000000")
        # 启用时间戳
        self.zcanlib.ZCAN_SetValue(self.device_handle, f"{chn}/enable_timestamp", b"1")
        
        # 初始化通道为CANFD模式，但允许发送标准CAN帧
        chn_init_cfg = ZCAN_CHANNEL_INIT_CONFIG()
        chn_init_cfg.can_type = ZCAN_TYPE_CANFD
        chn_init_cfg.config.canfd.mode = 0  # 0-正常模式，1-只听模式
        handle = self.zcanlib.InitCAN(self.device_handle, chn, chn_init_cfg)
        if handle == 0:
            raise Exception("初始化通道失败")
        
        #启动通道
        if self.zcanlib.StartCAN(handle) != ZCAN_STATUS_OK:
            raise Exception("启动CANFD通道失败")
        else:
            logger.info(f"启动通道成功")
        return handle

    def check_cali_result(self):
        req0 = [0x04, 0x31, 0x01, 0x74, 0x04]
        expected_resp0 = [0x05, 0x71, 0x01 ,0x74 ,0x04, 0x00]
        if not self.send_request(req0):
            raise Exception("开始标定发送失败")
        
        resp = self.wait_response(expected_resp0)
        if not resp:
            logger.error(f"开始切换标定模式失败，收到: {resp}，预期: {expected_resp0}")
        logger.info("开始切换标定执行成功")

        
        req1 = [0x04, 0x31, 0x03, 0x74, 0x04]
        expected_resp1 = [0x05, 0x71, 0x03 ,0x74 ,0x04, 0x04]
        if not self.send_request(req1):
            raise Exception("标定结果查询发送失败")
        # 等待初始响应
        resp1 = self.wait_response(expected_resp1)
        # 如果没有收到预期响应，开始循环重试
        retry_count = 0
        max_retries = 21  # 加上初始发送共22次


        while True:
            if resp1 is not None and len(resp1) >= 6 and resp1[:6] == expected_resp1:   
                logger.info(f"标定查询成功，结果: {resp1}")
                break
             # 达到最大重试次数时抛出详细异常
            if retry_count >= max_retries:
                resp_hex = bytes(resp1).hex().upper() if resp1 is not None else "None"
                expected_hex = bytes(expected_resp1).hex().upper()
                error_msg = (
            f"达到最大重试次数({max_retries})！最后响应: {resp_hex}, "
            f"预期前缀: {expected_hex}, 长度: {len(resp1) if resp1 else 0}"
        )
        # 记录最后一次响应信息
                logger.error(error_msg)
        # 直接退出循环
                break
            retry_count += 1
            logger.warning(f"未收到预期响应，开始第{retry_count}次重试...")
            time.sleep(1)
            if not self.send_request(req1):
                logger.error(f"第{retry_count}次重发失败")
            else:
                logger.info(f"第{retry_count}次重发成功")
            # 等待响应
            resp1 = self.wait_response(expected_resp1) 

    def run_diagnostic_sequence(self):

        try:
            # 1. 会话控制 (10 03)
            req = [0x02, 0x10, 0x03]
            expected_resp = [0x06, 0x50, 0x03]
            if not self.send_request(req):
                raise Exception("会话控制请求发送失败")
            
            resp = self.wait_response(expected_resp)
            if not resp:
                raise Exception("会话控制失败，未收到有效响应")
            logger.info("成功进入扩展会话")

            # 2. 安全访问-Seed请求 (27 01)
            req = [0x02, 0x27, 0x01]
            expected_resp = [0x06, 0x67, 0x01]
            if not self.send_request(req):
                raise Exception("Seed请求发送失败")
            
            resp = self.wait_response(expected_resp)
            if not (resp and len(resp) >= 2 + SEED_LENGTH and resp[:3] == expected_resp):
                raise Exception(f"获取Seed失败，收到: {resp}，预期: {expected_resp}")
            seed_hex = resp[3:3+SEED_LENGTH]  # 假设SEED_LENGTH=4
            seed = bytes(seed_hex)
            logger.info(f"获取Seed: {seed}")
            key = generate_key(seed)
            req = [0x06, 0x27, 0x02] + list(key)
            expected_resp = [0x02, 0x67, 0x02]
            if not self.send_request(req):
                raise Exception("Key发送失败")
            
            resp = self.wait_response(expected_resp)
            if not (resp and len(resp) >= 3 and resp[:3] == expected_resp):
                raise Exception(f"Key验证失败，收到: {resp}，预期: {expected_resp}")
            logger.info("安全访问验证成功")
        except Exception as e:
            logger.error(f"诊断流程执行失败: {str(e)}")
            return False

    def cali_req(self):
        
    # 重试机制 (包含对0x78否定响应的特殊处理)
        max_retries = 5
        retry_delay = 1.0  # 基础重试延迟
        last_nrc = None
        nrc = None 
        for attempt in range(max_retries):
            try:
            # 4. 自定义服务 (31 01 74 03)
                req = [0x04, 0x31, 0x01, 0x74, 0x03]
                expected_resp = [0x05, 0x71, 0x01]
                if not self.send_request(req):
                    logger.error("开始切换标定模式发送失败")
                    time.sleep(retry_delay)
                    continue
                
                resp = self.wait_response(expected_resp)
                if resp and len(resp) >= 3 and resp[:3] == expected_resp:
                    logger.info("开始切换标定执行成功")
                    break
                if resp and len(resp) >= 3 and resp[1] == 0x7F and resp[2] == 0x31:
                    nrc = resp[3] if len(resp) > 3 else None
                    last_nrc = nrc

                        # 特殊处理0x78 (需要等待)
                if nrc == 0x78:
                    wait_time = 2.0 + attempt  # 等待时间递增
                    logger.info(f"收到等待响应(0x78), 等待 {wait_time:.1f}秒后重试")
                    time.sleep(wait_time)
                    continue
            except Exception as e:
                logger.error(f"通信异常: {str(e)}")
                return False
        
    def shutdown(self):
        """关闭设备"""
        if not self.running:
            logger.info("设备已关闭或未初始化")
            return
        logger.info("开始关闭诊断模块...")
        self.running = False
        # 安全关闭接收线程
      

         # 清空硬件缓冲区（新增）
        if hasattr(self.zcanlib, 'ClearBuffer') and self.chn_handle:
            try:
                logger.info(f"清空硬件缓冲区...")
                self.zcanlib.ClearBuffer(self.chn_handle)
            except Exception as e:
                logger.error(f"清空硬件缓冲区异常: {str(e)}")

        if self.recv_thread and self.recv_thread.is_alive():
            logger.info("等待接收线程停止...")
            # 等待线程结束
            self.recv_thread.join(timeout=2.0)
            
            if self.recv_thread.is_alive():
                if hasattr(self.recv_thread, '_stop'):
                    self.recv_thread._stop()
                elif hasattr(self.recv_thread, '_Thread__stop'):
                    self.recv_thread._Thread__stop()
            else:
                logger.info("接收线程已安全停止")

        try:
            while not self.recv_queue.empty():
                try:
                    self.recv_queue.get_nowait()
                except:
                    break
            logger.debug("接收队列已清空")
        except:
            pass  

        # 关闭通道
        if self.chn_handle:
            try:
                ret = self.zcanlib.ResetCAN(self.chn_handle)
                if ret != 1:
                    logger.warning(f"通道{self.chn_handle} 关闭失败,错误码: {ret}") 
            except Exception as e:
                logger.error(f"通道关闭异常: {str(e)}")
            finally:
                self.chn_handle = None   
                logger.info("CAN通道资源已释放")

        if self.device_handle:
            try:
                ret = self.zcanlib.CloseDevice(self.chn_handle)
                if ret != 0:
                    logger.warning(f"设备句柄{self.device_handle} 关闭失败,错误码: {ret}")
            except Exception as e:
                logger.error(f"通道关闭异常: {str(e)}")
            finally:
                self.device_handle = None
                logger.info("设备句柄已释放")

        self.running = False
        time.sleep(0.1)  # 给系统时间处理资源释放
        logger.info("诊断模块已完全关闭")


            
        #     device_closed = False
        #     attempt = 0
        #     max_attempts = 3

        #     while attempt < max_attempts and not device_closed:
        #         attempt += 1
        #         try:
        #     # 使用带超时的关闭操作
        #             close_event = threading.Event()
        #             close_result = [None]

        #             def _close_device():
        #                 try:
        #                     close_result[0] = self.zcanlib.CloseDevice(self.device_handle)
        #                 except Exception as e:
        #                     close_result[0] = f"异常: {str(e)}"
        #                 finally:
        #                     close_event.set()
        #             threading.Thread(target=_close_device, daemon=True).start()
        #             # 关键改进：使用带超时的等待
        #             timeout = 1.0 + attempt * 0.5
        #             if close_event.wait(timeout=timeout):
        #                 if close_result[0] == 1:
        #                     logger.info(f"设备关闭成功(第{attempt}次尝试)")
        #                     device_closed = True
        #                 else:
        #                     logger.warning(f"设备关闭返回错误: {close_result[0]}")
        #             else:
        #                 logger.warning(f"设备关闭超时(第{attempt}次尝试)")
                        
        #                 # 强制关闭句柄（仅Windows）
        #                 if sys.platform == 'win32':
        #                     try:
        #                         # 64位系统适配的句柄关闭方式
        #                         logger.warning("尝试强制关闭设备句柄")
        #                         handle = ctypes.c_ulonglong(int(self.device_handle))
        #                         kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        #                         CloseHandle = kernel32.CloseHandle
        #                         CloseHandle.argtypes = [ctypes.c_void_p]
        #                         CloseHandle.restype = ctypes.c_int
        #                         handle = ctypes.c_void_p(int(self.device_handle))

        #                         if not CloseHandle(handle):
        #                             error = ctypes.get_last_error()
        #                             logger.error(f"强制关闭句柄失败，错误代码: {error}")
        #                     except Exception as e:
        #                         logger.error(f"强制关闭句柄失败: {str(e)}")
        #         except Exception as e:
        #             logger.error(f"关闭设备异常: {str(e)}")
        #      # 无论是否成功关闭，最终清理设备句柄
        #     self.device_handle = None
        #     logger.info("设备句柄已释放")
        # # 重置设备状态
        # self.running = False
        # time.sleep(0.1)  # 给系统时间处理资源释放
        # logger.info("诊断模块已完全关闭")

        #     # 可选：释放其他资源
        # if hasattr(self, 'send_thread') and self.send_thread:
        #     self.send_thread = None
        # if hasattr(self, 'error_thread') and self.error_thread:
        #     self.error_thread = None


        # 


def generate_key(seed):
    """
    根据指定算法生成密钥
    参数:
        seed: 字节数组(4字节)，例如 bytes([0x12, 0x70, 0x30, 0xEA])
    返回:
        加密后的密钥字节数组(4字节)
    """
    coef = bytes([0x64, 0x36, 0xb3, 0xb3])    
    # 1. 计算SHA256哈希
    sha256 = hashlib.sha256(coef).digest()   
    # 2. 分割密钥和初始向量
    KEY_L = sha256[:16]  # 低16字节作为AES密钥
    IV_L = sha256[16:]   # 高16字节作为初始向量   
    # 3. AES128-CFB加密
    cipher = AES.new(KEY_L, AES.MODE_CFB, iv=IV_L, segment_size=128)
    key_bytes = cipher.encrypt(seed)
    logger.info(f"原始Seed: {seed.hex()}") 
    logger.info(f"生成key: {[hex(b) for b in key_bytes]}") 
    return key_bytes

if __name__ == "__main__":
    diag = CANDiagnostic()
    try:
        diag.init_device()
        diag.run_diagnostic_sequence()
    except Exception as e:
        print(f"发生错误: {str(e)}")
    finally:
        diag.shutdown()
