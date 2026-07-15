import ctypes

opus = ctypes.CDLL(r"C:\opus\opus.dll")

opus.opus_get_version_string.restype = ctypes.c_char_p

print(opus.opus_get_version_string())