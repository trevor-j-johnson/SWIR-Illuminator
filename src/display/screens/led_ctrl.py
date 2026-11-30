from display.screens.screen import Screen

_LEDs = (
    ("red", "Red LED", 20, 40),
    ("green", "Green LED", 250, 40),
    ("blue", "Blue LED", 20, 180),
    ("yellow", "Yellow LED", 250, 180),
)

class LedCtrlScreen(Screen):
    title = "LED Control"

    def _make_btn(self, name, label, x, y):
        app = self.app
        led_color = getattr(app, name.upper())

        if getattr(app, name + "_led_on"):
            btn_color, txt_color = led_color, app.LIGHT_GRAY
        else:
            btn_color, txt_color = app.LIGHT_GRAY, led_color
        
        return self.button(x, y, 210, 120, label, btn_color, txt_color)

    def build(self):
        self.btns = {
            name: self._make_btn(name, label, x, y)
            for name, label, x, y, in _LEDs
        }

    def draw_content(self):
        for btn in self.btns.values():
            btn.draw()

    def poll_screen(self):
        app = self.app

        for name, label, x, y, in _LEDs:
            if self.btns[name].is_pressed(app.touch_data):
                app.debounce()

                attr = name + "_led_on"
                setattr(app, attr, not getattr(app, attr))

                self.btns[name] = self._make_btn(name, label, x, y)
                self.btns[name].draw()
                break

        return None