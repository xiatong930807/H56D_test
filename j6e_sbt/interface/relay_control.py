# @Created at: 2025/02/10 10:44:17
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: USB-Serial relay control 

import serial
import time
class RelayController:
    def __init__(self, port, baudrate=9600):
        """
        初始化串口连接
        :param port: 串口号，默认为COM3
        :param baudrate: 波特率，默认为9600
        """
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self._connect_serial()

    def _connect_serial(self):
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=1)
            # print(f"成功连接到串口: {self.port}")
        except serial.SerialException as e:
            print(f"无法连接到串口: {e}")
            self.ser = None

    def open_relay(self, num):
        """
        打开继电器
        """
        if self.ser is None or not self.ser.is_open:
            self._connect_serial()
            if self.ser is None or not self.ser.is_open:
                print("无法打开串口，无法发送打开命令")
                return
        command = bytes.fromhex(f'A0 0{num} 01 A{num+1}')
        
        try:
            self.ser.write(command)
            # print("继电器已打开")
        except serial.SerialException as e:
            print(f"发送打开命令时出错: {e}")

    def close_relay(self,num):
        """
        关闭继电器
        """
        if self.ser is None or not self.ser.is_open:
            self._connect_serial()
            if self.ser is None or not self.ser.is_open:
                print("无法打开串口，无法发送关闭命令")
                return
        command = bytes.fromhex(f'A0 0{num} 00 A{num}')
        try:
            self.ser.write(command)
            # print("继电器已关闭")
        except serial.SerialException as e:
            print(f"发送关闭命令时出错: {e}")

    def close_serial(self):
        """
        关闭串口连接
        """
        if self.ser is not None and self.ser.is_open:
            try:
                self.ser.close()
                # print("串口连接已关闭")
            except serial.SerialException as e:
                print(f"关闭串口时出错: {e}")
            # 增加延迟，让系统有时间释放资源
            time.sleep(1)

# 使用示例
if __name__ == "__main__":
    port = 'COM3'
    relay = RelayController(port)
    
    # 打开继电器
    relay.open_relay()

    # 模拟一些操作
    import time
    time.sleep(3)

    # # 关闭继电器
    relay.close_relay()

    # 关闭串口连接
    relay.close_serial()