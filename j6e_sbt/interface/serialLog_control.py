# @Created at: 2025/02/10 10:44:17
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: Record Serial port log

import serial
import threading
from datetime import datetime
import time
import os
from scripts.init_logger import Logger
logger = Logger(__name__).get_log()

class MonitoringTimeoutError(Exception):
    """自定义监控超时异常"""
    pass
class SerialLogger:
    def __init__(self):
        self.ser = None
        self.logging = False
        self.log_file = None
        self.thread = None
        
        # 监控相关属性
        self.log_path = None
        self.monitoring_flag = False
        self.monitor_thread = None
        self.lock = threading.Lock()  # 添加线程锁
        self.monitor_event = threading.Event()  # 新增事件对象
        self.found_line = None  # 存储匹配到的行内容
        self.file_truncated_time = None  # 记录文件截断时间

    def open_com_record(self, port, log_path, baudrate=921600, timeout=1):
        try:
            self.log_path = log_path  # 保存日志路径
            self.ser = serial.Serial(port, baudrate=baudrate, timeout=timeout)
            logger.info(f"成功打开串口: {self.ser.name}")
            self.log_file = open(log_path, 'a', encoding='utf-8')
            self.logging = True
            self.thread = threading.Thread(target=self._record_log)
            self.thread.start()
        except serial.SerialException as e:
            logger.error(f"串口连接错误: {e}")

    def _record_log(self):
        while self.logging:
            try:
                data = self.ser.readline()
                if data:
                    try:
                        decoded_data = data.decode('utf-8').strip()  # 使用utf-8编码解码
                        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
                        log_line = f"{timestamp}: {decoded_data}\n"
                        with self.lock:  # 对写入操作加锁
                            self.log_file.write(log_line)
                            self.log_file.flush()  # 确保立即写入
                            os.fsync(self.log_file.fileno())  # 强制写入磁盘
                    except UnicodeDecodeError:
                        logger.error("无法解码接收到的数据")
            except Exception as e:
                logger.error(f"读取串口数据错误: {e}")

    def start_monitoring(self, target_string, timeout=None, initial_size=None):
        """
        启动监控（同步等待版本）
        :return: 监控结果 (True=找到目标, False=超时)
        """
        if not self.log_path:
            raise RuntimeError("请先启动日志记录")

        # 初始化监控状态
        self.monitor_event.clear()
        self.found_line = None

        """增加initial_size参数控制监控起点"""
        if initial_size is None:
            try:
                initial_size = os.path.getsize(self.log_path)
            except FileNotFoundError:
                initial_size = 0

        # 启动监控线程
        self.monitoring_flag = True
        self.monitor_thread = threading.Thread(
            target=self._monitor_log,
            args=(target_string, initial_size, timeout))
        self.monitor_thread.start()

        # 同步等待结果
        self.monitor_event.wait(timeout=timeout)
        if self.found_line is not None:
            return True
        else:
            self.stop_monitoring()
            return False

    def _monitor_log(self, target_string, initial_size, timeout):
        """监控线程的核心逻辑"""
        start_time = time.time()
        last_size = initial_size

        try:
            while self.monitoring_flag:
                # 处理超时
                if timeout and (time.time() - start_time) > timeout:
                    break

                # 检查文件更新
                current_size = os.path.getsize(self.log_path)
                if current_size < last_size:
                    self.file_truncated_time = datetime.now()
                    last_size = 0

                if current_size > last_size:
                    with open(self.log_path, 'r', encoding='utf-8') as f:  # 使用utf-8编码
                        if self.file_truncated_time:
                            f.seek(0)
                            lines = f.readlines()
                            for line in lines:
                                if datetime.strptime(line.split(': ')[0], '%Y-%m-%d %H:%M:%S.%f') > self.file_truncated_time:
                                    if target_string in line:
                                        self.found_line = line
                                        self.monitor_event.set()  # 触发事件
                                        return
                        else:
                            f.seek(last_size)
                            new_content = f.read()
                            last_size = f.tell()

                            for line in new_content.splitlines():
                                if target_string in line:
                                    self.found_line = line
                                    self.monitor_event.set()  # 触发事件
                                    return
                time.sleep(0.1)
        finally:
            self.monitoring_flag = False

    def get_found_line(self):
        """获取匹配到的日志行内容"""
        return self.found_line

    def stop_monitoring(self):
        """安全停止监控"""
        with self.lock:
            self.monitoring_flag = False
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join()
        logger.info("监控已停止")

    def close_com_record(self, port):
        if self.logging:
            self.logging = False
            self.stop_monitoring()  # 关闭时自动停止监控
            if self.thread:
                self.thread.join()
            if self.ser and self.ser.is_open and self.ser.port == port:
                self.ser.close()
                logger.info(f"串口 {port} 已关闭")
            if self.log_file:
                self.log_file.close()
                logger.info("日志文件已关闭")


if __name__ == "__main__":
    # 使用示例
    def found_callback(line):
        print(f"[!] 检测到目标行: {line.strip()}")
        # 这里可以添加更多处理逻辑，例如发送通知或设置标志位

    logger = SerialLogger()
    logger.open_com_record('COM5', 'serial.log')
    
    try:
        # 启动监控（非阻塞）
        logger.start_monitoring(
            target_string="Ssmm_CurrentMode = 3 & Soc_StatusReason = 1",
            callback=found_callback
        )
        
        # 保持主线程运行
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.close_com_record('COM5')