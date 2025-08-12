from interface.uds import *
from tools.can_zlg.zlgcan import *
import pytest



if __name__ == "__main__":
    diag = CANDiagnostic()
    try:
        diag.init_device()
        # diag.run_diagnostic_sequence()
    except Exception as e:
        print(f"发生错误: {str(e)}")
    finally:
        ret=zcanlib.ResetCAN(chn_handle)
        if ret==1:
            print("ResetCAN success! ")
        #Close Device
        ret=zcanlib.CloseDevice(handle)
        if ret==1:
            print("CloseDevice success! ")