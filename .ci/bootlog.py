# finds the kernel's message buffer and the text console in a memory dump and prints both
import re, sys
m = open(sys.argv[1], "rb").read()
print("== kernel messages")
# the real log has a number after "CPU 0x"; the kernel's message templates have "%x" there
hits = [x.start() for x in re.finditer(rb"Booting Linux on physical CPU 0x[0-9a-f]+(?![%x])", m)]
hits = [p for p in hits if b"Linux version " in m[p:p + 400]]
if not hits: print("(none found: the kernel did not start)")
else:
    p = hits[0]
    for t in re.findall(rb"[\x20-\x7e\t]{4,}", m[p:p + 131072]): print(t.decode())
print("== text console")
seen = set()
for x in re.finditer(rb"(?:[\x20-\x7e][\x07\x0f\x02]){300,}", m):
    t = x.group(0)[::2].decode(); k = t.strip()
    if k and k not in seen:
        seen.add(k); print("--"); print("\n".join(l.rstrip() for l in (t[i:i + 80] for i in range(0, len(t), 80)) if l.strip()))
