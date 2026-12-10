from display.screens.screen import Screen

class HomeScreen(Screen):
    title = "SWIR Illuminator"
    back_to = None

    def build(self):
        self.btns = (
            (self.button(40, 30, 195, 120, text="LED Control"), "led_ctrl"),
            (self.button(245, 30, 195, 120, text="PWM Control"), "pwm_ctrl"),
            (self.button(40, 160, 195, 120, text="Camera View"), "cam_view"),
            # (self.button(245, 160, 195, 120, text="Histogram"), "histogram"),
            (self.button(245, 160, 195, 120, text="Profiles"), "profiles"),
        )

    def draw_content(self):
        for btn, _ in self.btns:
            btn.draw()

    def poll_screen(self):
        app = self.app

        for btn, target in self.btns:
            if btn.is_pressed(app.touch_data):
                app.debounce()
                return target

        return None