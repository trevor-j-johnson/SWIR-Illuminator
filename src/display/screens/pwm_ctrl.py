from display.screens.screen import Screen

_CHANNELS = (
    ("red", "Red Duty %", 20, 40, "RED", 85, 136),
    ("green", "Green Duty %", 250, 40, "GREEN", 315, 136),
    ("blue", "Blue Duty %", 20, 180, "TEAL_BLUE", 85, 276),
    ("yellow", "Yellow Duty %", 250, 180, "YELLOW", 315, 276),
)

class PwmCtrlScreen(Screen):
    title = "LED Brightness"

    def _draw_duty(self, name, x, y):
        app = self.app
        duty = getattr(app, name + "_duty_percent")
        
        self.lcd.text(
            f"Duty %: {duty:>3}%", x, y,
            app.TEAL_BLUE, app.DARK_SLATE_BLUE
        )

    def build(self):
        app = self.app

        self.btns = [
            self.button(
                x, y, 210, 80,
                None, label, getattr(app, text_color)
            )
            for _, label, x, y, text_color, _, _ in _CHANNELS
        ]

    def draw_content(self):
        for btn in self.btns:
            btn.draw()
        
        for name, _, _, _, _, x, y in _CHANNELS:
            self._draw_duty(name, x, y)

    def poll_screen(self):
        app = self.app

        for btn, (name, _, _, _, _, x, y) in zip(self.btns, _CHANNELS):
            if btn.is_pressed(app.touch_data):
                app.debounce()

                callback = getattr(app, name + "_pwm_callback")
                if callback is not None:
                    kwargs = dict(getattr(app, name + "_pwm_kwargs") or {}) # TODO: Make sure this works
                    kwargs["current_duty"] = getattr(app, name + "_duty_percent")
                    setattr(app, name + "_duty_percent", callback(**kwargs))

                self._draw_duty(name, x, y)
                break
            
        return None