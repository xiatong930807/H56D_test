import serial
import time

class KoradPowerSupply:
    def __init__(self, port, baudrate=9600, timeout=1):
        """
        初始化电源连接
        :param port: 串口路径 (Windows: COMx, Linux: /dev/ttyUSBx)
        :param baudrate: 波特率 (默认9600)
        :param timeout: 超时时间 (秒)
        """
        self.ser = serial.Serial(
            port=port,
            baudrate=baudrate,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=timeout
        )
        time.sleep(0.1)  # 等待串口初始化

    def set_voltage(self, voltage):
        """
        设置输出电压 (V)
        :param voltage: 电压值 (0-30V)
        """
        if not 0 <= voltage <= 30:
            raise ValueError("电压必须在0-30V之间")
        
        # 发送电压设置命令 (VSET1: 通道1电压设置)
        command = f"VSET1:{voltage:.2f}\n".encode()
        self.ser.write(command)
        time.sleep(0.1)

    def output_on(self):
        """ 开启电源输出 """
        self.ser.write(b"OUT1\n")
        time.sleep(0.1)

    def output_off(self):
        """ 关闭电源输出 """
        self.ser.write(b"OUT0\n")
        time.sleep(0.1)

    def read_voltage(self):
        """ 读取当前输出电压 """
        self.ser.write(b"VOUT1?\n")
        time.sleep(0.1)
        response = self.ser.readline().decode().strip()
        return float(response)

    def close(self):
        """ 关闭串口连接 """
        self.ser.close()

# 使用示例
if __name__ == "__main__":
    # 替换为你的实际串口
    # ps = KoradPowerSupply(port="/dev/ttyUSB0")  # Linux示例
    ps = KoradPowerSupply(port="COM9")  # Windows示例

    try:
        ps.set_voltage(12.00)  # 设置12V
        
        for reset_time in range(1000):
            ps.output_on()        # 开启输出
            time.sleep(30)         # 保持输出2秒
            ps.output_off()
            time.sleep(40) 

    finally:
               # 确保关闭输出
        ps.close()