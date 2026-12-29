"""不启动引擎，读出 .uasset 的包版本和名字表（骨骼名、贴图名都在名字表里）。

用法：python -E -P uasset_names.py 文件.uasset [更多文件...]
"""
import re
import struct
import sys


def names(data):
    """名字表里每一条是：int32 长度（含结尾的 0）、文字、4 字节哈希。找最长的一串连续条目。"""
    best = []
    for start in range(0, min(len(data) - 8, 4096)):
        pos, found = start, []
        while pos + 4 <= len(data):
            size = struct.unpack_from("<i", data, pos)[0]
            if not 2 <= size <= 256 or pos + 8 + size > len(data):
                break
            raw = data[pos + 4:pos + 4 + size]
            if raw[-1] != 0 or not re.fullmatch(rb"[\x20-\x7e]+", raw[:-1]):
                break
            found.append(raw[:-1].decode("ascii"))
            pos += 4 + size + 4
        if len(found) > len(best):
            best = found
    return best


def main():
    for path in sys.argv[1:]:
        with open(path, "rb") as f:
            data = f.read()
        tag, legacy, ue3, ue4, ue5 = struct.unpack_from("<Iiiii", data, 0)
        if tag != 0x9E2A83C1:
            print(path, "不是 uasset")
            continue
        print(path)
        print(f"  包格式 {legacy}，UE4 版本号 {ue4}，UE5 版本号 {ue5 if legacy <= -8 else '无（UE4 存的）'}")
        found = names(data)
        print(f"  名字 {len(found)} 个：{found}")


if __name__ == "__main__":
    main()
