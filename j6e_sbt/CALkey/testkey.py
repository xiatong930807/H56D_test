import ctypes
import struct

security_dll = ctypes.WinDLL(r"D:\j6e_sbt\KeyGenAlgoInterfaceEx.dll")

security_dll.CalculateKey.argtypes = [ctypes.c_uint32]
security_dll.CalculateKey.restype = ctypes.c_uint32



 key = security_dll.CalculateKey(ctypes.c_uint32(seed))d