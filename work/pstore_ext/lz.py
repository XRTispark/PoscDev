"""LZString 解压器（含自定义字母表），用于还原 pstore 混淆字符串。"""

ALPHA = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+/="


def _decompress(length, reset_value, get_next_value):
    dictionary = {}
    enlarge_in = 4
    dict_size = 4
    num_bits = 3
    result = []

    data_val = get_next_value(0)
    data_position = reset_value
    data_index = 1

    def read_bits(n):
        nonlocal data_val, data_position, data_index
        bits = 0
        power = 1
        maxpower = 1 << n
        while power != maxpower:
            resb = data_val & data_position
            data_position >>= 1
            if data_position == 0:
                data_position = reset_value
                data_val = get_next_value(data_index)
                data_index += 1
            if resb > 0:
                bits |= power
            power <<= 1
        return bits

    nxt = read_bits(2)
    if nxt == 0:
        c = chr(read_bits(8))
    elif nxt == 1:
        c = chr(read_bits(16))
    else:
        return ""

    dictionary[3] = c
    w = c
    result.append(c)

    while True:
        if data_index > length:
            return ""
        c = read_bits(num_bits)
        if c == 0:
            dictionary[dict_size] = chr(read_bits(8))
            dict_size += 1
            c = dict_size - 1
        elif c == 1:
            dictionary[dict_size] = chr(read_bits(16))
            dict_size += 1
            c = dict_size - 1
        elif c == 2:
            return "".join(result)

        if c in dictionary:
            entry = dictionary[c]
        elif c == dict_size:
            entry = w + w[0]
        else:
            return None
        result.append(entry)

        dictionary[dict_size] = w + entry[0]
        dict_size += 1
        w = entry

        enlarge_in -= 1
        if enlarge_in == 0:
            enlarge_in = 1 << num_bits
            num_bits += 1
        if num_bits == 32:
            num_bits = 31


def decompress_from_base64(data, alphabet=ALPHA):
    if not data:
        return ""
    reversed_alpha = {c: i for i, c in enumerate(alphabet)}

    def get_next_value(index):
        if index >= len(data):
            return 0
        ch = data[index]
        return reversed_alpha.get(ch, 0)

    return _decompress(len(data), 32, get_next_value)
