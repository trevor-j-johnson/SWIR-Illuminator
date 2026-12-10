from machine import Pin
from time import sleep_ms
import framebuf

# Command registers
_SWRESET =  const(0x01) # Software reset
_SLPIN =    const(0x10) # Sleep in
_SLPOUT =   const(0x11) # Sleep out
_INVOFF =   const(0x20) # Display inversion off
_INVON =    const(0x21) # Display inversion on
_DISPOFF =  const(0x28) # Display off
_DISPON =   const(0x29) # Display on
_CASET =    const(0x2A) # Column address set
_RASET =    const(0x2B) # Row address set
_RAMWR =    const(0x2C) # Memory write
_MADCTL =   const(0x36) # Memory data access control
_COLMOD =   const(0x3A) # Interface pixel format
_WRDISBV =  const(0x51) # Write display brightness

class ST7796:
    WIDTH =  const(480)
    HEIGHT = const(320)
    BYTES_PER_PIXEL = const(2)
    
    def __init__(
            self,
            spi_instance,
            cs_pin,
            dc_pin,
            rst_pin,
            buf_size=51200
        ):
        # Initialize class variables
        self.spi = spi_instance
        self.cs = Pin(cs_pin, mode=Pin.OUT, value=0)
        self.dc = Pin(dc_pin, mode=Pin.OUT, value=1)
        self.rst = Pin(rst_pin, mode=Pin.OUT, value=0)

        # Scratch buffer
        self.screen_buf = bytearray(buf_size)
        self.mem_view = memoryview(self.screen_buf)
        self.slice = self.mem_view

        # Display initialization sequence
        self.hw_reset()

    def init(self):
        # Software reset
        self._write_cmd(_SWRESET)
        sleep_ms(10)
        
        # Memory access control (Landscape mode)
        self._write_cmd(_MADCTL)
        self._write_data(bytearray([0x28]))
        
        # Set pixel format (16-bit/pixel - RBG565)
        self._write_cmd(_COLMOD)
        self._write_data(bytearray([0x55]))
        
        # Turn color inversion on
        self._write_cmd(_INVON)
        
        # Exit sleep
        self._write_cmd(_SLPOUT)
        sleep_ms(10)

        # Clear display before turning on
        self._clear()
        
        # Turn on display
        self._write_cmd(_DISPON)
        sleep_ms(10)

    def hw_reset(self):
        self.rst.high()
        sleep_ms(10)
        self.rst.low()
        sleep_ms(20)
        self.rst.high()
        sleep_ms(150)

    # Max area of 132000 pixels on Pi Pico
    # (This becomes a max area of 260000 pixels with the Pi Pico 2)
    def render(self, x, y, width, height, buf):
        # Get end positions
        x2 = x + width - 1
        y2 = y + height - 1

        # Send position coordinates
        self._write_cmd(_CASET)
        self._write_data(
            bytearray([
                (x >> 8) & 0xFF,    # Start x high byte
                x & 0xFF,           # Start x low byte
                (x2 >> 8) & 0xFF,   # End x high byte
                x2 & 0xFF           # End x low byte
            ])
        )
        self._write_cmd(_RASET)
        self._write_data(
            bytearray([
                (y >> 8) & 0xFF,    # Start y high byte
                y & 0xFF,           # Start y low byte
                (y2 >> 8) & 0xFF,   # End y high byte
                y2 & 0xFF           # End y low byte
            ])
        )

        # Send frame buffer
        self._write_cmd(_RAMWR)
        self._write_data(buf)

    # Sets up a slice of screen_buf
    def set_slice(self, width, height):
        mem_requested = width * height * ST7796.BYTES_PER_PIXEL

        if mem_requested > len(self.screen_buf):
            raise ValueError("Requested slice exceeds scratch buffer size")
        
        self.slice = self.mem_view[:mem_requested]
        return self.slice

    # chunk_lines needs to be factor of 320 (for now) or WEIRD things happen
    def _clear(self, chunk_lines=40):
        self.set_slice(ST7796.WIDTH, chunk_lines)
        fbuf = framebuf.FrameBuffer(
            self.slice,
            ST7796.WIDTH, chunk_lines,
            framebuf.RGB565
        )

        fbuf.fill(0x00)

        for n in range(ST7796.HEIGHT // chunk_lines):
            self.render(0, n*chunk_lines, ST7796.WIDTH, chunk_lines, fbuf)

    def _write_cmd(self, cmd):
        self.dc.low()
        self.__cs_select()
        self.spi.write(bytearray([cmd]))
        self.__cs_deselect()

    def _write_data(self, byte_array):
        self.dc.high()
        self.__cs_select()
        self.spi.write(byte_array)
        self.__cs_deselect()

    def __cs_select(self):
        self.cs.low()

        # CS needs >15ns before write operations
        self.__nop()
        self.__nop()
        self.__nop()

    def __cs_deselect(self):
        # CS needs >15ns before going high
        self.__nop()
        self.__nop()
        self.__nop()

        self.cs.high()

        # CS needs to remain high for >40ns
        self.__nop()
        self.__nop()
        self.__nop()
        self.__nop()
        self.__nop()
        self.__nop()
    
    @staticmethod
    @micropython.asm_thumb
    def __nop():
        nop()

# The following program will cycle through the colors black, red, green,
# blue, and white on the LCD display
if __name__ == "__main__":
    from machine import SPI

    lcd_driver = ST7796(
        spi_instance=SPI(
            0,
            baudrate=50_000_000,
            sck=Pin(2), mosi=Pin(3), miso=Pin(4)
        ),
        cs_pin=5, dc_pin=6, rst_pin=7
    )
    lcd_driver.init()

    # The color bytes need to be flipped since framebuf writes
    # in little-endian format
    black = 0
    red = 0x00F8
    green = 0xE007
    blue = 0x1F00
    white = 0xFFFF
    colors = (black, red, green, blue, white)

    # chunk_lines needs to perfectly divide 320
    chunk_lines = 40

    lcd_driver.set_slice(ST7796.WIDTH, chunk_lines)
    fbuf = framebuf.FrameBuffer(
        lcd_driver.slice,
        ST7796.WIDTH, chunk_lines,
        framebuf.RGB565
    )

    # The loop takes a little longer than 1 second to execute
    # (Filling the pixel buffer and rendering takes some time)
    while True:
        for color in colors:
            fbuf.fill(color)
            for n in range(ST7796.HEIGHT // chunk_lines):
                lcd_driver.render(0, n*chunk_lines, ST7796.WIDTH, chunk_lines, fbuf)

            sleep_ms(1000)