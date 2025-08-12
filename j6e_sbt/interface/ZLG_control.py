from interface.ssh_script import *
import hashlib
# from Crypto.Cipher import AES
from ctypes import *
from Cryptodome.Cipher import AES
from tools.can_zlg.zlgcan import*
import threading
import queue
from collections import deque

class CANDeviceController:
    def __init__(self):
        self.zcanlib = None
        self.handle = None
        self.chn_handle = None
        self.chn_handle1 = None
        self.msg_queue = queue.Queue()
        self.running = False
        self.receive_thread = None
        self.frame_cache = deque(maxlen=100)  # 缓存最近100帧

    def open_device(self, max_retries: int = 10, retry_interval: float = 5.0) -> bool:
        for attempt in range(1, max_retries + 1):
            try:
                self.zcanlib = ZCAN()             
                self.handle = self.zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
                time.sleep(0.5)
                logger.info(f"handle:{self.handle}")
                if self.handle != INVALID_DEVICE_HANDLE:
                    logger.info(f"CANFD设备打开成功 (第{attempt}次尝试)")
                    return True
                else:
                    ret = self.zcanlib.CloseDevice(self.handle)
                    logger.info(f"设备{self.handle}CLOSE状态{ret}")
                    time.sleep(2)
                logger.warning(f"CANFD设备打开失败，准备重试... (第{attempt}次尝试)")
                time.sleep(retry_interval)              
            except Exception as e:
                logger.error(f"设备打开异常: {str(e)} (第{attempt}次尝试)")
                self.close_device()
                time.sleep(retry_interval)       
        logger.error("❗❗❗CANFD设备打开失败，已达最大重试次数")
        return False

    def open_chn0(self):
        self.chn_handle = canfd_start(self.zcanlib, self.handle, 0)
        time.sleep(0.5)
        logger.info(f"chn0:{self.chn_handle}")

    def open_chn1(self):
        self.chn_handle1 = canfd_start(self.zcanlib, self.handle, 1)
        time.sleep(0.5)
        logger.info(f"chn1:{self.chn_handle1}")

    def close_device(self):
        """安全关闭设备（带错误处理）"""
        try:
            if hasattr(self, 'chn_handle') and self.chn_handle:
                if self.zcanlib:
                    ret = self.zcanlib.ResetCAN(self.chn_handle)
                    logger.info(f"chn0 Reset{'成功' if ret==1 else '失败'}")
            if hasattr(self, 'chn_handle1') and self.chn_handle1:
                if self.zcanlib:
                    ret = self.zcanlib.ResetCAN(self.chn_handle1)
                    logger.info(f"chn1 Reset{'成功' if ret==1 else '失败'}")
            if hasattr(self, 'handle') and self.handle:
                if self.zcanlib:
                    ret = self.zcanlib.CloseDevice(self.handle)
                    logger.info(f"设备资源{'已释放' if ret==1 else '未释放'}")
        except Exception as e:
            logger.error(f"设备关闭异常: {str(e)}")
        finally:
            self.chn_handle = None
            self.chn_handle1 = None
            self.handle = None
            self.zcanlib = None


    def clear_hardware_buffer(self):
        try:
            while self.zcanlib.Receive(self.chn_handle, 100)[1] > 0:
                pass
        except:
            pass

    def start(self):
        self.running = True
        self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
        self.receive_thread.start()

    def stop(self):
        self.running = False
        if self.receive_thread:
            self.receive_thread.join(timeout=1)

    def _receive_loop(self):
        last_flow_control_data = None
        while self.running:
            try:
                msgs, msg_count = self.zcanlib.Receive(self.chn_handle, 1000)
                if msg_count > 0:
                    for i in range(msg_count):
                        msg = msgs[i]
                        if hasattr(msg, 'frame'):
                            frame = msg.frame
                            data = bytes(frame.data)[:frame.can_dlc]
                            
                            # 跳过完全相同的连续流控帧
                            if (len(data) >= 4 and data[1] == 0x7F and 
                                data == last_flow_control_data):
                                continue
                                
                            self.frame_cache.append(frame)
                            
                            # 更新最后流控帧记录
                            if len(data) >= 4 and data[1] == 0x7F:
                                last_flow_control_data = data
            except Exception as e:
                logger.error(f"接收线程异常: {str(e)}")
                time.sleep(0.1)
        
    def get_recent_frames(self, timeout=0.1):
        """获取最近接收到的帧"""
        return list(self.frame_cache)
    
    def send_frame(self, can_id, data, dlc=8):
        """发送CAN帧的辅助函数"""
        can_msg = ZCAN_Transmit_Data()
        can_msg.transmit_type = 0
        can_msg.frame.eff = 0
        can_msg.frame.rtr = 0
        can_msg.frame.can_id = can_id
        can_msg.frame.can_dlc = dlc
        for i in range(len(data)):
            can_msg.frame.data[i] = data[i]
        ret = self.zcanlib.Transmit(self.chn_handle, can_msg, 1)
        logger.info(f"发送帧: ID=0x{can_id:03X} 数据=[{', '.join(f'0x{x:02X}' for x in data)}] 结果:{ret}")
        return ret
    
    def send_FDframe(self, can_id, data, data_len=8):
        """发送CAN帧的辅助函数"""
        canfd_msg = ZCAN_TransmitFD_Data()
        canfd_msg.transmit_type = 0
        canfd_msg.frame.eff = 0
        canfd_msg.frame.rtr = 0
        canfd_msg.frame.brs = 1
        canfd_msg.frame.can_id = can_id
        canfd_msg.frame.len = data_len
        for i in range(len(data)):
            canfd_msg.frame.data[i] = data[i]
        ret = self.zcanlib.TransmitFD(self.chn_handle, canfd_msg, 1)
        logger.info(f"发送帧: ID=0x{can_id:03X} 数据=[{', '.join(f'0x{x:02X}' for x in data)}] 结果:{ret}")
        return ret
    
    def send_frame_CAN1(self, can_id, data, dlc=8):
        """发送CAN帧的辅助函数"""
        can_msg = ZCAN_Transmit_Data()
        can_msg.transmit_type = 0
        can_msg.frame.eff = 0
        can_msg.frame.rtr = 0
        can_msg.frame.can_id = can_id
        can_msg.frame.can_dlc = dlc
        for i in range(len(data)):
            can_msg.frame.data[i] = data[i]
        ret = self.zcanlib.Transmit(self.chn_handle1, can_msg, 1)
        # logger.info(f"发送帧: ID=0x{can_id:03X} 数据=[{', '.join(f'0x{x:02X}' for x in data)}] 结果:{ret}")
        return ret
    
    def send_FDframe_CAN1(self, can_id, data, data_len=8):
        """发送CAN帧的辅助函数"""
        canfd_msg = ZCAN_TransmitFD_Data()
        canfd_msg.transmit_type = 0
        canfd_msg.frame.eff = 0
        canfd_msg.frame.rtr = 0
        canfd_msg.frame.brs = 1
        canfd_msg.frame.can_id = can_id
        canfd_msg.frame.len = data_len
        for i in range(len(data)):
            canfd_msg.frame.data[i] = data[i]
        ret = self.zcanlib.TransmitFD(self.chn_handle1, canfd_msg, 1)
        # logger.info(f"发送帧: ID=0x{can_id:03X} 数据=[{', '.join(f'0x{x:02X}' for x in data)}] 结果:{ret}")
        return ret
    
    def check_77c_response(self, timeout=6000):
        last_nrc78_time = 0
        processed_flow_control = None
        class FrameType:
            SINGLE = 0      # 单帧
            FIRST = 1       # 首帧
            CONSECUTIVE = 2 # 连续帧
            FLOW_CONTROL = 3 # 流控帧

        state = 'WAITING'
        full_data = []
        expected_seq = 1
        total_len = 0
        start_time = time.time()
        last_frame_time = start_time
        
        while (time.time() - start_time) < (timeout/1000):  
            frames = self.get_recent_frames()
            # logger.info(f"收到的frame: {frames}")                         
            for frame in frames:
                if frame.can_id != 0x77C:
                    continue
                last_frame_time = time.time()
                    
                data = [frame.data[j] for j in range(min(8, frame.can_dlc))]
                hex_str = ' '.join([f"{x:02X}" for x in data])
                pci = data[0] if len(data) > 0 else None
                
                # 判断帧类型 (关键修改点)
                frame_type = None
                if pci is not None:
                    pci_type = pci >> 4
                    if pci_type == 0x0:  # 单帧
                        frame_type = FrameType.SINGLE
                    elif pci_type == 0x1:  # 首帧
                        frame_type = FrameType.FIRST
                    elif pci_type == 0x2:  # 连续帧
                        frame_type = FrameType.CONSECUTIVE
                    elif pci_type == 0x3:  # 流控帧
                        frame_type = FrameType.FLOW_CONTROL
                
                # 处理否定响应 (7F)
                if len(data) >= 3 and data[1] == 0x7F and data[0] == 0x03:  # 修改点：单帧否定响应
                    if data[3] == 0x78:
                        if data == processed_flow_control:
                            continue
                        current_time = time.time()
                        if current_time - last_nrc78_time > 1.0:
                            logger.info(f"收到否定响应需等待: {hex_str}")
                            last_nrc78_time = current_time
                        processed_flow_control = data
                        start_time = time.time()
                        continue
                    else:
                        logger.error(f"收到否定响应: {hex_str}")
                        return True, data[1:]
                
                # 状态处理 (关键修改点)
                if state == 'WAITING':
                    if frame_type == FrameType.SINGLE:
                        if len(data) >= 2 and (data[0] >> 4) == 0x0 and data[1] != 0x7F:
                            # logger.info(f"收到单帧肯定响应: {hex_str}")
                            return True, data[1:]  # 去掉PCI字节
                    # if frame_type == FrameType.FLOW_CONTROL:
                    #     if len(data) >= 2 and (data[0] >> 4) == 0x3 and data[1] != 0x7F:
                            # logger.info(f"收到流控帧: {hex_str}")
                            # return True, data[:]  # 去掉PCI字节
                        # 其他单帧处理...
                    
                    elif frame_type == FrameType.FIRST:
                        total_len = ((data[0]&0x0F) << 8) + data[1]  # 修正长度计算
                        full_data = data[2:]  # 存储有效数据
                        # logger.info(f"收到首帧，总长度:{total_len} 数据:{hex_str}")
                        self.send_frame(0x774, [0x30, 0x00, 0x00] + [0xCC]*5)
                        state = 'RECEIVING'
                
                elif state == 'RECEIVING':
                    if frame_type == FrameType.CONSECUTIVE:
                        current_seq = pci & 0x0F
                        if current_seq == expected_seq:
                            # logger.info(f"收到连续帧#{current_seq}: {hex_str}")
                            full_data.extend(data[1:])
                            expected_seq = (expected_seq + 1) % 16
                            
                            if len(full_data) >= total_len:
                                full_data = full_data[:total_len]
                                # logger.info(f"多帧接收完成，实际长度:{len(full_data)}")
                                return True, full_data           
            continue
        
        time.sleep(0.01)
        
        # 超时处理
        if state == 'RECEIVING' and len(full_data) > 0:
            logger.warning(f"接收超时，已接收部分数据({len(full_data)}/{total_len}字节)")
            return True, full_data
        else:
            logger.error("接收超时，未收到有效数据")
            return False, None
        
def generate_key(seed):
    """
    根据指定算法生成密钥
    参数:
        seed: 字节数组(4字节)，例如 bytes([0x12, 0x70, 0x30, 0xEA])
    返回:
        加密后的密钥字节数组(4字节)
    """
    # 固定系数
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

