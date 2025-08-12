
from scapy.all import rdpcap
from datetime import datetime
from hmiproxy_pb2 import ObjDisplayDecisionOutputInfo
from hmiproxy_pb2 import LaneDisplayDecisionOutputInfo
from hmiproxy_pb2 import PerceptRoadUserInfo

# from google.protobuf import CodedInputStream

# 定义目标 Service ID 和 Method ID
TARGET_SERVICE_ID = 0x3006
TARGET_METHOD_ID = 0x8001
# 定义目标目的 MAC 地址
TARGET_DST_MAC = "02:df:53:00:00:02"
# 要根据结构体layout去提取payload里面的时间戳数据

def parse_pcap(pcap_file):
    try:
        # 读取 PCAP 文件
        packets = rdpcap(pcap_file)
        for packet in packets:
            # 获取数据包的时间戳
            timestamp = float(packet.time)
            try:
                # 将 Unix 时间戳转换为 datetime 对象
                dt = datetime.fromtimestamp(timestamp)
                readable_time = dt.strftime('%Y-%m-%d %H:%M:%S.%f')
            except ValueError:
                print(f"无法解析时间戳: {timestamp}")
                continue

            # 检查是否为以太网帧且目的 MAC 地址匹配
            if 'Ether' in packet and packet['Ether'].dst == TARGET_DST_MAC:
                # 检查是否为 IP 数据包
                if 'IP' in packet:
                    # 检查是否包含原始数据层
                    if 'Raw' in packet:
                        raw_data = packet['Raw'].load
                        # 检查数据长度是否足够解析 SOME/IP 头部
                        if len(raw_data) >= 16:
                            # 提取 SOME/IP 头部信息
                            service_id = (raw_data[0] << 8) | raw_data[1]
                            method_id = (raw_data[2] << 8) | raw_data[3]
                            # 检查 Service ID 和 Method ID 是否匹配
                            if service_id == TARGET_SERVICE_ID and method_id == TARGET_METHOD_ID:
                                # 提取 Payload 数据
                                payload = raw_data[16:].hex()
                                print(f"Found matching packet at timestamp: {readable_time}")
                                print(f"Service ID: 0x{service_id:04x}, Method ID: 0x{method_id:04x}")
                                print(f"Payload: {payload}")
    except Exception as e:
        print(f"Error parsing PCAP file: {e}")


if __name__ == "__main__":
    pcap_file = r"C:\Users\8230486\Downloads\城区LCC巡航变道202503141615eth1.10.pcap"  # 替换为实际的 PCAP 文件路径
    parse_pcap(pcap_file)
    # payload_hex = "08c9adc0be06"
    # # 完整的 payload 十六进制字符串
    # payload_hex = "00000009089c81e4a6d8321200"

    # # 假设 "00000009" 是头部信息，去除头部信息
    # protobuf_payload_hex = payload_hex[8:]  # 8 是 "00000009" 的长度

    # try:
    #     # 将十六进制字符串转换为字节流
    #     payload_bin = bytes.fromhex(protobuf_payload_hex)
    #     # 创建一个 ObjDisplayDecisionOutputInfo 消息对象
    #     hmi_data = ObjDisplayDecisionOutputInfo()
    #     # 解析字节流到消息对象
    #     hmi_data.ParseFromString(payload_bin)
    #     # 提取时间戳
    #     timestamp = hmi_data.observe_timestamp_ms
    #     print(f"服务5017，接口8002解析成功，观测时间戳（毫秒）: {timestamp}")
    #     num = hmi_data.odd_fun_tracking_obj_num
    #     print(f"服务5017，接口8002解析成功，目标数量: {num}")
    # except ValueError as e:
    #     print(f"十六进制字符串转换失败: {e}")

    # 一种基于pytest框架的高效someip自动化测试方法
    # 传统方法：触发功能——> wireshark板外抓包, 抓取板端功能日志——> 手动线下解析数据包——> 手动检查字段、计算延时
    # 本方法：  触发功能——> 自动抓包，自动抓取日志——> 根据proto自动解析数据包、解析功能日志——> 自动检查字段、计算延时
    payload_hex = '0000000b08eca0d0021a0452020801'
    # 假设 "00000009" 是头部信息，去除头部信息
    protobuf_payload_hex = payload_hex[8:]  # 8 是 "00000009" 的长度

    try:
        # 将十六进制字符串转换为字节流
        payload_bin = bytes.fromhex(protobuf_payload_hex)
        
        hmi_data = LaneDisplayDecisionOutputInfo()
        # 解析字节流到消息对象
        hmi_data.ParseFromString(payload_bin)
        # 提取时间戳
        timestamp = hmi_data.observe_timestamp_ms
        print(f"服务5017，接口8001解析成功，观测时间戳（毫秒）: {timestamp}")
    except ValueError as e:
        print(f"十六进制字符串转换失败: {e}")

    
    # payload_hex = '0000038208e4a1d002124308a10110011801223a120a0dea830340158c73b63f18f2abf4ffffffffffff0120deffffffffffffffff012d6804e73e35f735de3e3df9fcd23f40c70148c70150c701224108d4061001223a120a0dbe38b7c115ec2949c118fcaefaffffffffffff0120f8ffffffffffffffff012d77899140359b69e53f3d8bd7ce3f40c70148c70150c701223c08cb0110012233120a0d50c55b42153ccde4c018a7a90420f2ffffffffffffffff012d308c934035487de33f3d3872c03f40c70148c70150c7013001223808b005100e2231120a0db9e2aac11535644b4118e8bdfaffffffffffff0120052d89ae284135c3b524403dc587514040c70148c70150c701224008471001223a120a0d384d9640150e621d4118caaefaffffffffffff0120bcffffffffffffffff012db5f8934035190ae63f3d388cd63f40c70148c70150c701224108f3011001223a120a0d493a17411566b60841189baefaffffffffffff0120b4ffffffffffffffff012d88129440355c01e43f3d047bc73f40c70148c70150c701223b089e0710012232120a0dbabc1f4215d0a8e54018c2c0faffffffffffff0120d3022d496f9340352e58e33f3d6ffbc23f40c70148c70150c7013001223a08e3061001222f120a0d1df8ec4115a6f3e24018ec97faffffffffffff012d39cc9440359b29e63f3d8823c73f40c70148c70150c70128013001223a08d3051001222f120a0d42ff31421558ed564018a6f6ffffffffffffff012d5d079540357dedee3f3df257d83f40c70148c70150c70128013001223a08b60410012231120a0dc9188941158acae04018be91faffffffffffff0120492dd9ab934035183de53f3deb70c93f40c70148c70150c7013001224308cd061001223a120a0ddfe152411517580141188db1faffffffffffff0120a8fcffffffffffffff012d026296403523a0e73f3df005d43f40c70148c70150c701300122410884071001223a120a0deffeb5c1159c8d9bc118b0bcfaffffffffffff0120f9ffffffffffffffff012dba79934035757be23f3dd60cbf3f40c70148c70150c701224208741001223a120a0dafa6e8421508d901bd18a6f3ffffffffffffff012084fdffffffffffffff012d4ae69940359513ec3f3d9940d33f40c70148c70150c701300122390885042232120a0d9899be4215d10735c018d40320dde3ffffffffffffff012dc3c7484035d1e8913f3dbd55d93f40c70148c70150c7013001'
    # # 假设 "00000009" 是头部信息，去除头部信息
    # protobuf_payload_hex = payload_hex[8:]  # 8 是 "00000009" 的长度

    # try:
    #     # 将十六进制字符串转换为字节流
    #     payload_bin = bytes.fromhex(protobuf_payload_hex)
        
    #     hmi_data = PerceptRoadUserInfo()
    #     # 解析字节流到消息对象
    #     hmi_data.ParseFromString(payload_bin)
    #     # 提取时间戳
    #     timestamp = hmi_data.observe_timestamp_ms
    #     print(f"服务5016，接口8003解析成功，观测时间戳（毫秒）: {timestamp}")
    # except ValueError as e:
    #     print(f"十六进制字符串转换失败: {e}")
    

    # 一种实车自动化上下电压力测试方法
    # 传统方法，手动锁车、等待休眠、解锁车辆、登录到域控制器，检查日志
    # 本方法，车内放一台笔记本和CAN设备，自动唤醒车辆、自动检查域控制器日志，反复执行