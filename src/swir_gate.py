import rp2
from machine import Pin, mem32

@rp2.asm_pio(set_init=rp2.PIO.OUT_LOW)
def _gate():
    pull()                  # 1st word: G (gap cycles)
    mov(isr, osr)           # store G in ISR
    pull()                  # 2nd word: P (pulse cycles), stored in OSR
    wrap_target()

    # ----- ON frames (pulse + gap) -----
    set(y, 4)               # ON frames - 1
    label("on")
    set(pins, 1)
    mov(x, osr)
    label("high")
    jmp(x_dec, "high")
    set(pins, 0)
    mov(x, isr)
    label("low")
    jmp(x_dec, "low")
    jmp(y_dec, "on")

    # ----- OFF frames (same length as ON)
    set(y, 4)               # OFF frames - 1
    label("off")
    nop()                   [1]
    mov(x, osr)
    label("off1")
    jmp(x_dec, "off1")
    mov(x, isr)
    label("off2")
    jmp(x_dec, "off2")
    jmp(y_dec, "off")
    wrap()

class SwirGate:
    SM_FREQ = 10_000_000                    # 10 MHz clock
    PIO0_CTRL_SET = 0x50200000 + 0x2000     # Atomic-set alias of PIO0 CTRL

    def __init__(self, pins, sm_ids=(0, 1, 2), fps=170):
        self.pins = pins
        self.sm_ids = sm_ids
        self.period = self.SM_FREQ // fps
        self.sms = [None] * len(pins)

    def apply_duty(self, duties):
        for i, sm in enumerate(self.sms):
            if sm:
                sm.active(0)

            Pin(self.pins[i], Pin.OUT, value=0)
            self.sms[i] = None

        mask = 0

        for i, duty in enumerate(duties):
            if duty <= 0:
                continue

            pulse = max(duty * self.period // 65535, 4)
            p = pulse - 3                   # Time high = P + 3 cycles
            g = self.period - p - 7         # One iteration = P + G + 7 cycles

            sm = rp2.StateMachine(
                self.sm_ids[i], _gate,
                freq=self.SM_FREQ, set_base=Pin(self.pins[i])
            )

            sm.put(g)
            sm.put(p)
            self.sms[i] = sm
            mask |= 1 << self.sm_ids[i]

        # Enable all state machines in a single write
        if mask:
            mem32[self.PIO0_CTRL_SET] = mask

    def off(self):
        self.apply_duty([0] * len(self.pins))