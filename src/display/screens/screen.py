from display.display_ui import Button

class Screen:
    title = None
    title_y = 16
    back_to = "home"

    def __init__(self, app):
        self.app = app
        self.lcd = app.lcd
        self.back_btn = None

        if self.back_to:
            self.back_btn = self.button(5, 5, 50, 25, text="Back")

        self.build()

    # Button helper
    def button(self, x, y, w, h, color=None, text=None, text_color=None):
        app = self.app
        return Button(
            self.lcd, x, y, w, h,
            app.LIGHT_GRAY if color is None else color,
            text=text,
            text_color=app.DARK_SLATE_BLUE if text_color is None else text_color
        )

    # Functions called by engine
    def draw(self):
        app = self.app

        self.lcd.fill_screen(app.DARK_SLATE_BLUE, chunk_lines=app.CHUNK_LINES)

        if self.title:
            x = (app.lcd_driver.WIDTH - len(self.title) * 8) // 2
            self.lcd.text(
                self.title, x, self.title_y,
                app.TEAL_BLUE, app.DARK_SLATE_BLUE
            )

        if self.back_btn:
            self.back_btn.draw()

        self.draw_content()

    def update(self):
        app = self.app

        if self.back_btn and self.back_btn.is_pressed(app.touch_data):
            app.debounce()
            return self.back_to

        return self.poll_screen()

    # Function hooks
    def build(self):
        pass

    def draw_content(self):
        pass

    def poll_screen(self):
        return None

    def exit(self):
        pass