from machine import Pin, I2C
from micropython import const
from time import sleep_ms

# NOTE: Supports 1 point and gestures or 2 points
# NOTE: Up to 100 Hz
# NOTE: SCL range: 10 - 400 kHz (datasheet p. 6)
# NOTE: Interrupt on falling edge

# TODO: Figure out the I2C address
# Address
# _DEFAULT_ADDRESS = const()

# ===== Registers =====
# Touch points
_TD_STATUS = const(0x02)
_P1_XH = const(0x03)
_P1_XL = const(0x04)
_P1_YH = const(0x05)
_P1_YL = const(0x06)
_P1_WEIGHT = const(0x07)
_P1_MISC = const(0x08)
_P2_XH = const(0x09)
_P2_XL = const(0x0A)
_P2_YH = const(0x0B)
_P2_YL = const(0x0C)
_P2_WEIGHT = const(0x0D)
_P2_MISC = const(0x0E)
_TH_GROUP = const(0x80)             # Need to set?
_TH_DIFF = const(0x85)              # Need to set?

# Operating modes
_CTRL = const(0x86)                 # Default switch to monitor mode w/o activity
_TIMEENTERMONITOR = const(0x87)     # Default 10 ms? s? idk
_PERIODACTIVE = const(0x88)         # Need to set
_PERIODMONITOR = const(0x89)        # Default 40 Hz
_PWR_MODE = const(0xA5)

# Gestures
_GEST_ID = const(0x01)
_RADIAN_VALUE = const(0x91)         # Default 10 (there's no way it's 10 radians)
_OFFSET_LEFT_RIGHT = const(0x92)    # Default 25 mm?
_OFFSET_UP_DOWN = const(0x93)       # Default 25 mm?
_DISTANCE_LEFT_RIGHT = const(0x94)  # Default 25 mm?
_DISTANCE_UP_DOWN = const(0x95)     # Default 25 mm?
_DISTANCE_ZOOM = const(0x96)        # Default 50 mm?

# Interrupt mode
_G_MODE = const(0xA4)               # Default trigger mode

# Manufacturer stuff
_DEV_MODE = const(0x00)
_LIB_VER_H = const(0xA1)
_LIB_VER_L = const(0xA2)
_CIPHER = const(0xA3)
_FIRMID = const(0xA6)
_FOCALTECH_ID = const(0xA8)
_RELEASE_CODE_ID = const(0xAF)
_STATE = const(0xBC)

class FT6336:
    def __init__(
            self,
            i2c_instance,
            reset_pin,
            irq_pin,
            address=_DEFAULT_ADDRESS,
            touch_callback=None,
            trigger=Pin.IRQ_FALLING
        ):
        self.i2c = i2c_instance
        self.reset_pin = reset_pin
        self.irq_pin = irq_pin
        self.address = address
        self.touch_callback = touch_callback
        self.trigger = trigger

    def init(self):
        self.reset_pin.low()

        # Wait at least 1 ms before pulling rst high
        sleep_ms(2)
        self.reset_pin.high()

        self.reset()

        # TODO: Add register stuff below

    def reset(self):
        # Disable interrupts
        self.irq_pin.irq(handler=None)

        self.reset_pin.low()
        # Rst needs to be low at least 5 ms
        sleep_ms(6)
        self.reset_pin.high()

        # IRQ takes 300 ms before it starts triggering
        sleep_ms(301)

        # Enable interrupts
        if self.touch_callback is not None:
            self.irq_pin.irq(
                handler=self.touch_callback,
                trigger=self.trigger
            )

    def _read_reg(self, reg, size=1, buf=None):
        if buf is not None:
            self.i2c.readfrom_mem_into(
                self.address, reg, buf, addrsize=16
            )
        else:
            return self.i2c.readfrom_mem(
                self.address, reg, size, addrsize=16
            )
    
    def _write_reg(self, reg, data, size=1):
        buf = (bytes([data & 0xFF]) if size == 1
                else bytes([data & 0xFF, data >> 8]))
        self.i2c.writeto_mem(
            self.address, reg, buf, addrsize=16
        )