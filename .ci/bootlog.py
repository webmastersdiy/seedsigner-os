# finds the kernel's message buffer and the text console in a memory dump and prints both
import re, sys
m = open(sys.argv[1], "rb").read()
starts = [x.start() for x in re.finditer(rb"Booting Linux on physical CPU 0x", m)]
best = max(starts, key=lambda p: len(re.findall(rb"[\x20-\x7e]{12,}", m[p:p + 131072])), default=None)
print("== kernel messages")
if best is None: print("(none found: the kernel did not start)")
else:
    for t in re.findall(rb"[\x20-\x7e\t]{4,}", m[best:best + 131072]): print(t.decode())
print("== text console")
seen = set()
for x in re.finditer(rb"(?:[\x20-\x7e][\x07\x0f\x02]){300,}", m):
    t = x.group(0)[::2].decode(); k = t.strip()
    if k and k not in seen:
        seen.add(k); print("--"); print(re.sub(r" {3,}", "\n", t).strip())
