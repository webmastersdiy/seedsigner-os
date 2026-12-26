# emulator only: stands in for the screen connection and notes when pictures arrive
import importlib, time
import emulator_report as report

_import_module = importlib.import_module


def _timed_import(name, package=None):
    start, cpu = time.clock_gettime(time.CLOCK_BOOTTIME), time.thread_time()
    try:
        return _import_module(name, package)
    finally:
        report.imports.append((name, start, time.clock_gettime(time.CLOCK_BOOTTIME), time.thread_time() - cpu))


importlib.import_module = _timed_import


class SpiDev:
    def __init__(self, *args):
        self.max_speed_hz = 0

    def writebytes(self, values):
        pass

    def writebytes2(self, values):
        report.frames.append(time.clock_gettime(time.CLOCK_BOOTTIME))
        report.last_frame = values
        time.sleep(len(values) * 8 / 40000000)   # the real screen takes its data at 40 MHz
