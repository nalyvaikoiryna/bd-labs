ALPH = " абвгґдеєжзиіїйклмнопрстуфхцчшщьюяabcdefghijklmnopqrstuvwxyz-'"
POS = {ch: i for i, ch in enumerate(ALPH)}
BASE = len(ALPH)
RADIX = BASE + 1  # 0 for padding

def norm(s: str) -> str:
    s = " ".join(s.strip().lower().split())
    return "".join(ch for ch in s if ch in POS)

def encode_name(name: str, max_len: int = 30) -> int:

    s = norm(name)[:max_len]
    code = 0
    for i in range(max_len):
        digit = POS[s[i]] + 1 if i < len(s) else 0  # 0 = padding
        code = code * RADIX + digit
    return code