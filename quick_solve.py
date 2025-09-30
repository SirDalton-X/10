#!/usr/bin/env python3
# quick_solve.py
# استخدام: python3 quick_solve.py ./winter_is_coming

import sys
from itertools import product

PRINT_MIN = 4  # أقل طول للنص المقبول للطباعة
TARGET_LEN = 38  # طول الإدخال المتوقع (0x26)

def is_printable_bytes(b):
    return all(32 <= x < 127 for x in b)

def looks_like_flag(s):
    s_low = s.lower()
    return ("ctf{" in s_low) or ("flag{" in s_low) or ("{" in s_low and "}" in s_low)

def extract_blocks(path, length):
    data = open(path, "rb").read()
    blocks = []
    # نبحث عن كل نافذة طولها length داخل الباينري
    for i in range(0, len(data)-length+1):
        blk = data[i:i+length]
        # تجاهل إذا البلوك كله صفر أو كله 0xff (غير مفيد)
        if all(x==0 for x in blk): continue
        if all(x==0xff for x in blk): continue
        blocks.append((i, blk))
    return blocks

def try_single_xor(block):
    results = []
    for k in range(256):
        out = bytes([b ^ k for b in block])
        if is_printable_bytes(out):
            results.append(("xor1", k, out.decode()))
    return results

def try_add_sub(block):
    results = []
    for k in range(256):
        out_sub = bytes([(b - k) & 0xff for b in block])
        out_add = bytes([(b + k) & 0xff for b in block])
        if is_printable_bytes(out_sub):
            results.append(("sub1", k, out_sub.decode()))
        if is_printable_bytes(out_add):
            results.append(("add1", k, out_add.decode()))
    return results

def try_xor_periodic(block, max_keylen=6, keyspace=range(0,64)):
    results = []
    L = len(block)
    for keylen in range(1, max_keylen+1):
        # نجرب مفاتيح صغيرة بسرعة (keyspace محدد)
        for key in product(keyspace, repeat=keylen):
            out = bytes([block[i] ^ key[i % keylen] for i in range(L)])
            if is_printable_bytes(out) and (looks_like_flag(out.decode()) or len(out) >= PRINT_MIN):
                results.append(("xorp", key, out.decode()))
                # نحفظ أول حالات مفيدة لكل مفتاح طول
                if looks_like_flag(out.decode()):
                    return results
    return results

def try_positional_ops(block):
    results = []
    L = len(block)
    # مثال: b ^ i, b - i, b + i
    out1 = bytes([block[i] ^ (i & 0xff) for i in range(L)])
    out2 = bytes([(block[i] - i) & 0xff for i in range(L)])
    out3 = bytes([(block[i] + i) & 0xff for i in range(L)])
    if is_printable_bytes(out1):
        results.append(("xor_pos", None, out1.decode()))
    if is_printable_bytes(out2):
        results.append(("sub_pos", None, out2.decode()))
    if is_printable_bytes(out3):
        results.append(("add_pos", None, out3.decode()))
    # محاولة: b ^ (i*something) or b +/- (i % 256) with small mul
    for m in (1,2,3,5,7,11):
        out = bytes([block[i] ^ ((i*m) & 0xff) for i in range(L)])
        if is_printable_bytes(out):
            results.append((f"xor_pos_mul_{m}", None, out.decode()))
    return results

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 quick_solve.py <binary_path>")
        sys.exit(1)
    path = sys.argv[1]
    blocks = extract_blocks(path, TARGET_LEN)
    print(f"[+] Found {len(blocks)} candidate {TARGET_LEN}-byte blocks to try.")
    found = []
    for idx, blk in blocks:
        print(f"\n-- block offset 0x{idx:x}")
        # أولاً: نجرّب XOR بمفتاح واحدي
        res = try_single_xor(blk)
        for kind,k,out in res:
            if looks_like_flag(out) or len(out) >= 12:
                print(f"[!] {kind} key={k:#02x} => {out}")
                found.append((idx, kind, k, out))
        # ADD/SUB
        res2 = try_add_sub(blk)
        for kind,k,out in res2:
            if looks_like_flag(out) or len(out) >= 12:
                print(f"[!] {kind} key={k:#02x} => {out}")
                found.append((idx, kind, k, out))
        # XOR دوري (محدود)
        res3 = try_xor_periodic(blk, max_keylen=4, keyspace=range(0,32))
        for kind,key,out in res3:
            print(f"[!] {kind} key={key} => {out}")
            found.append((idx, kind, key, out))
        # تحويلات مناطقية (بناء على الموضع)
        res4 = try_positional_ops(blk)
        for kind,k,out in res4:
            if looks_like_flag(out) or len(out) >= 12:
                print(f"[!] {kind} => {out}")
                found.append((idx, kind, k, out))
    if not found:
        print("\n[-] ما طلع شيء واضح بطريقتي الأوتوماتيكية. ممكن تكون العملية خاصة (مثلاً معادلة معقدة).")
    else:
        print("\n[+] النتائج المحتملة (خلاصة):")
        for r in found:
            print(r)

if __name__ == "__main__":
    main()
