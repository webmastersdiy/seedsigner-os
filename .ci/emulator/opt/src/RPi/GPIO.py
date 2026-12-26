# emulator only: no button is ever pressed
BOARD, OUT, IN, LOW, HIGH, PUD_UP = 10, 0, 1, 0, 1, 22
RPI_INFO = {"P1_REVISION": 3}


def setmode(*args, **kwargs): pass
def setwarnings(*args, **kwargs): pass
def setup(*args, **kwargs): pass
def output(*args, **kwargs): pass
def input(*args, **kwargs): return HIGH
