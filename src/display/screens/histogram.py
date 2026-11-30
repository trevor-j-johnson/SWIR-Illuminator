from display.screens.screen import Screen

class HistogramScreen(Screen):
    title = "Histogram"

    def draw_content(self):
        app = self.app

        if app.histogram_callback is None:
            # chunk_lines needs to be a factor of 260
            self.lcd.fill_area(20, 40, 440, 260, app.MAGENTA, chunk_lines=52)

    def poll_screen(self):
        app = self.app

        if app.histogram_callback is not None:
            kwargs = app.histogram_kwargs or {}
            app.histogram_callback(**kwargs)
        
        return None