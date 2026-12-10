from machine import Pin, SPI, I2C
from drivers.st7796 import ST7796
from drivers.gt911 import GT911
from display.display_ui import Display
from time import sleep_ms
import asyncio
import gc

from display.screens.home import HomeScreen
from display.screens.led_ctrl import ColorLedCtrlScreen, SwirLedCtrlScreen
from display.screens.pwm_ctrl import PwmCtrlScreen
from display.screens.cam_view import CamViewScreen
from display.screens.histogram import HistogramScreen
from display.screens.profiles import ProfilesScreen, ProfileRunningScreen

# TODO: Major - fix heap fragmentation issues

# Breakout board uses:
# 	Display:
# 		sck_pin = 2
# 		tx_pin = 3
#	 	rx_pin = 4    Not used
# 		cs_pin = 5    Active-low
# 		dc_pin = 6    cmd = low, data = high
# 		rst_pin = 7   Active-low
#	Touch Screen:
#		sda_pin = 8
#		scl_pin = 9
#		rst_pin = 10
#		irq_pin = 11

_SCREENS = {
    "home": HomeScreen,
    "led_ctrl": SwirLedCtrlScreen,
    "pwm_ctrl": PwmCtrlScreen,
    "cam_view": CamViewScreen,
    "histogram": HistogramScreen,
    "profiles": ProfilesScreen,
    "profile_running": ProfileRunningScreen
}

class DisplayEngine:
    def __init__(
            self,
            leds_off_callback=None,
            red_led_pwm_callback=None,
            red_led_pwm_kwargs=None,
            green_led_pwm_callback=None,
            green_led_pwm_kwargs=None,
            blue_led_pwm_callback=None,
            blue_led_pwm_kwargs=None,
            yellow_led_pwm_callback=None,
            yellow_led_pwm_kwargs=None,
            cam_view_callback=None,
            cam_view_kwargs=None,
            histogram_callback=None,
            histogram_kwargs=None,
            profiles=None
        ):
        # Set up graphics display using ST7796
        self.lcd_driver = ST7796(
            spi_instance=SPI(
                0,
                baudrate=50_000_000,
                sck=Pin(2), mosi=Pin(3), miso=Pin(4)
            ),
            cs_pin=5, dc_pin=6, rst_pin=7
        )
        self.lcd_driver.init()
        self.lcd = Display(self.lcd_driver)

        # Set up touch screen using GT911
        self.touch = GT911(
            i2c_instance=I2C(
                0,
                scl=Pin(9), sda=Pin(8),
                freq=100_000
            ),
            reset_pin=Pin(10),
            irq_pin=Pin(11),
            touch_callback=self._on_touch
        )
        self.touch.init()
        
        # Stores touchscreen data
        self.touch_data = self.touch.read_points()
        self.touch_triggered = False

        # UI colors
        self.DARK_SLATE_BLUE = self.lcd.hex565(0x1A1F2C)
        self.TEAL_BLUE = self.lcd.hex565(0x00BAD8)
        self.LIGHT_GRAY = self.lcd.hex565(0xEEEEEC)
        self.MID_GRAY = self.lcd.hex565(0x6A737D)
        self.MAGENTA = self.lcd.color565(255, 0, 255)

        # LED colors
        self.RED = self.lcd.color565(255, 0, 0)
        self.GREEN = self.lcd.color565(0, 200, 0)
        self.BLUE = self.lcd.color565(0, 0, 255)
        self.YELLOW = self.lcd.color565(225, 225, 0)
        
        # Chunk lines - Needs to be a factor of 320
        self.CHUNK_LINES = 40
        
        # Flush the touchscreen buffer
        self.debounce()

        # SWIR parameters
        self.SWIR_DUTY = 4456
        
        # Set up the LED states
        self.led_on = False         # TODO: Find a use for this
        self.swir1200_led_on = False
        self.swir1450_led_on = False
        self.swir1650_led_on = False
        self.red_led_on = False
        self.green_led_on = False
        self.blue_led_on = False
        self.yellow_led_on = False

        # TODO: Make these percents
        # Store SWIR duty_u16 values
        self.swir1200_duty = self.SWIR_DUTY
        self.swir1450_duty = self.SWIR_DUTY
        self.swir1650_duty = self.SWIR_DUTY

        # Store LED duty cycle percentages
        self.red_duty_percent = 100
        self.green_duty_percent = 100
        self.blue_duty_percent = 100
        self.yellow_duty_percent = 100

        # Assign callback functions
        self.leds_off_callback = leds_off_callback
        self.red_pwm_callback = red_led_pwm_callback
        self.green_pwm_callback = green_led_pwm_callback
        self.blue_pwm_callback = blue_led_pwm_callback
        self.yellow_pwm_callback = yellow_led_pwm_callback
        self.cam_view_callback = cam_view_callback
        self.histogram_callback = histogram_callback

        # Assign keyword argument dictionaries
        self.red_pwm_kwargs = red_led_pwm_kwargs
        self.green_pwm_kwargs = green_led_pwm_kwargs
        self.blue_pwm_kwargs = blue_led_pwm_kwargs
        self.yellow_pwm_kwargs = yellow_led_pwm_kwargs
        self.cam_view_kwargs = cam_view_kwargs
        self.histogram_kwargs = histogram_kwargs

        # Profiles
        self.profiles = profiles
        self.running_profile = None
        self.profile_task = None

        # Set the initial state
        self.screen = HomeScreen(self)
        self.screen.draw()

    def goto_screen(self, name):
        if self.screen is not None:
            self.screen.exit()

        self.screen = None
        gc.collect()

        self.screen = _SCREENS[name](self)
        self.screen.draw()
    
    def _on_touch(self, pin):
        self.touch_triggered = True

    def update_screen(self):
        if self.touch_triggered:
            self.touch_data = self.touch.read_points()
            self.touch_triggered = False

        if self.screen is None:
            return

        next_screen = self.screen.update()
        if next_screen is not None:
            self.goto_screen(next_screen)

    async def run(self):
        while True:
            self.update_screen()
            await asyncio.sleep_ms(0)
    
    # Waits for finger to be lifted from the screen
    def debounce(self, time_ms=20):
        while True:
            num_points, _ = self.touch.read_points()
            
            if num_points > 0:
                sleep_ms(time_ms)
            else:
                # Double check the touch
                sleep_ms(time_ms)
                num_points, _ = self.touch.read_points()
                if num_points == 0:
                    break

    def turn_off_leds(self):
        self.led_on = False
        self.red_led_on = False
        self.green_led_on = False
        self.blue_led_on = False
        self.yellow_led_on = False

        if self.leds_off_callback is not None:
            self.leds_off_callback()

# The following is the bare minimum required to run the display
if __name__ == "__main__":
    display = DisplayEngine()

    asyncio.run(display.run())