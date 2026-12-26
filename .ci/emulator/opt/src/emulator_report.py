# emulator only: sends the measurements out through the emulated serial port
import sys, threading, time

imports, frames, last_frame, home, sent = [], [], b"", {}, False


def at_home():
    home.update(kernel_clock=time.clock_gettime(time.CLOCK_BOOTTIME), app_cpu=time.process_time())


def _serial(text: str):
    import ctypes, mmap, os
    fd = os.open("/dev/mem", os.O_RDWR | os.O_SYNC)
    page = mmap.mmap(fd, 4096, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE, offset=0x20201000)
    register = ctypes.c_uint32.from_buffer(page, 0)
    for b in text.encode("ascii", "replace"):
        register.value = b


def _kernel_messages():
    import os
    fd, out = os.open("/dev/kmsg", os.O_RDONLY | os.O_NONBLOCK), []
    while True:
        try:
            head, _, text = os.read(fd, 8192).decode("ascii", "replace").partition(";")
        except BlockingIOError:
            return out
        except BrokenPipeError:
            continue
        out.append((int(head.split(",")[2]) / 1e6, text.split("\n")[0]))


def send(**values):
    global sent
    sent = True
    import base64, json, zlib
    stat = open("/proc/self/stat").read().rsplit(")", 1)[1].split()
    values.update(at_home=home, imports=imports, frames=frames, python_started=int(stat[19]) / 100,
                  modules=sorted(sys.modules), libraries=sorted({l.split()[-1] for l in open("/proc/self/maps") if ".so" in l}),
                  memory=open("/proc/meminfo").read().split("\n")[:3], kernel=_kernel_messages(),
                  frame=base64.b64encode(zlib.compress(bytes(last_frame))).decode(), log=open("/tmp/app.log").read())
    _serial("TIMER " + json.dumps(values) + "\nTIMER-END\n")


def _watchdog():
    time.sleep(60)
    if not sent:
        stacks = "\n".join(f"{i} {f.f_code.co_filename}:{f.f_lineno} {f.f_code.co_name}" for i, top in sys._current_frames().items()
                           for f in _chain(top))
        _serial("TIMER-STUCK\n" + stacks + "\n" + open("/tmp/app.log").read()[-6000:] + "\nFRAME " + _frame() + "\nTIMER-END\n")


def _frame():
    import base64, zlib
    return base64.b64encode(zlib.compress(bytes(last_frame))).decode()


def _chain(f):
    while f:
        yield f
        f = f.f_back


if __name__ == "__main__":   # the app has ended with an error
    _serial("TIMER-CRASH\n" + open("/tmp/app.log").read()[-6000:] + "\nTIMER-END\n")
else:
    threading.Thread(target=_watchdog, daemon=True).start()
