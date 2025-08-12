# -*- coding: utf-8 -*-
import time
import logging
from zlgcan import ZCAN, CAN_FRAME, CANFD_FRAME, DEVICE_TYPE, CHANNEL_TYPE

# 日志配置
logging.basicConfig(
    format='%(asctime)s - %(levelname)s: %(message)s',
    level=logging.INFO
)
logger = logging.getLogger("ZLG_CANFD_DIAG")

class CANFD_Diag_Tester:
    def __init__(self, channel=0):
        # 初始化CAN FD参数
        self.channel = channel
        self.arb_baud = 500000  # 仲裁段500kbps
        self.data_baud = 2000000  # 数据段2Mbps
        self.dev_handle = None
        self.ch_handle = None
        
        # 初始化设备
        self._init_device()
        
    def _init_device(self):
        """初始化CAN FD设备"""
        self.zcan = ZCAN()
        
        # 打开设备
        self.dev_handle = self.zcan.OpenDevice(
            DEVICE_TYPE.ZCAN_USBCANFD_200U,
            0,
            0
        )
        if self.dev_handle is None:
            raise ConnectionError("CAN FD设备连接失败")
            
        # 配置CAN FD通道参数
        ch_mode = CHANNEL_TYPE.CANFD
        self.ch_handle = self.zcan.InitCANFD(
            self.dev_handle,
            self.channel,
            ch_mode,
            self.arb_baud,
            self.data_baud,
            0,  # 不启用终端电阻
            0x1C000000,  # 验收码（接收所有报文）
            0xFFFFFFFF  # 屏蔽码
        )
        
        # 启动通道
        if self.zcan.StartCAN(self.ch_handle) != 1:
            self.zcan.CloseDevice(self.dev_handle)
            raise RuntimeError("CAN FD通道启动失败")
            
        logger.info(f"CAN FD通道{self.channel}初始化成功")

    def send_diag_frame(self, can_id, data, timeout=1.0):
        """
        发送诊断请求并接收响应
        :param can_id: 诊断请求ID (如0x774)
        :param data: 诊断数据 (bytes)
        :param timeout: 响应超时时间(s)
        :return: 响应数据 (bytes) 或 None
        """
        # 构造CAN FD帧
        frame = CANFD_FRAME()
        frame.arb_id = can_id
        frame.frame_type = 0  # 数据帧
        frame.is_ext_id = 1    # 扩展帧
        frame.dlc = len(data)
        frame.data = bytes(data)
        
        # 发送请求
        if self.zcan.Transmit(self.ch_handle, frame, 1) <= 0:
            logger.error(f"诊断请求发送失败: ID=0x{can_id:X}")
            return None
            
        logger.debug(f"发送诊断请求: ID=0x{can_id:08X} Data={data.hex()}")
        
        # 接收响应（预期ID为请求ID+8）
        expected_id = can_id + 8
        start_time = time.time()
        while time.time() - start_time < timeout:
            rx_num, rx_frames = self.zcan.Receive(self.ch_handle, 10)
            
            if rx_num > 0:
                for frame in rx_frames:
                    # 过滤非诊断响应
                    if frame.arb_id != expected_id:
                        continue
                        
                    # 检查正响应格式
                    if frame.data[0] != (data[0] + 0x40):
                        logger.warning(f"收到负响应: {frame.data.hex()}")
                        return None
                        
                    logger.info(f"收到诊断响应: ID=0x{frame.arb_id:08X} Data={frame.data.hex()}")
                    return frame.data
                    
            time.sleep(0.01)
            
        logger.warning(f"响应超时 ({timeout}s)")
        return None

    def security_access(self, level=1):
        """
        执行安全访问流程
        :param level: 安全等级 (默认Level 1)
        :return: 是否成功 (True/False)
        """
        # Step1: 进入扩展会话 (0x10 03)
        logger.info(">>> 进入扩展会话")
        resp = self.send_diag_frame(0x774, bytes.fromhex("10 03"))
        if not resp or resp[0:2] != bytes.fromhex("50 03"):
            logger.error("进入扩展会话失败")
            return False
            
        # Step2: 请求种子 (0x27 + level)
        logger.info(">>> 请求安全种子")
        seed_req = bytes([0x27, level])
        resp = self.send_diag_frame(0x774, seed_req)
        if not resp or resp[0:2] != bytes([0x67, level]):
            logger.error("获取种子失败")
            return False
        seed = resp[2:]
        logger.info(f"获得安全种子: {seed.hex()}")
        
        # Step3: 计算密钥 (需实现密钥算法)
        try:
            key = self._calculate_security_key(seed)
            logger.info(f"计算密钥: {key.hex()}")
        except Exception as e:
            logger.error(f"密钥计算失败: {str(e)}")
            return False
            
        # Step4: 发送密钥 (0x27 level+1 + key)
        logger.info(">>> 发送安全密钥")
        key_req = bytes([0x27, level+1]) + key
        resp = self.send_diag_frame(0x774, key_req)
        if not resp or resp[0:2] != bytes([0x67, level+1]):
            logger.error("密钥验证失败")
            return False
            
        logger.info("安全访问成功")
        return True

    def _calculate_security_key(self, seed):
        """安全密钥算法（示例实现）"""
        # TODO: 替换实际密钥算法
        # 示例简单异或算法（实际需对接DLL或实现标准算法）
        return bytes([s ^ 0xFF for s in seed])

if __name__ == "__main__":
    try:
        # 初始化测试器
        tester = CANFD_Diag_Tester(channel=0)
        
        # 执行安全访问流程
        if not tester.security_access():
            exit(1)
            
        # 发送31 01 7403请求
        logger.info(">>> 发送31017403请求")
        resp = tester.send_diag_frame(
            can_id=0x774,
            data=bytes.fromhex("31 01 74 03"),
            timeout=2.0
        )
        
        if resp:
            print(f"诊断响应: {resp.hex()}")
        else:
            print("请求未收到有效响应")
            
    except Exception as e:
        logger.error(f"程序异常: {str(e)}")
    finally:
        if hasattr(tester, 'zcan'):
            tester.zcan.CloseDevice(tester.dev_handle)
