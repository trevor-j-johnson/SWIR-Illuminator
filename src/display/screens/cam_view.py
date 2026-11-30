from display.screens.screen import Screen

class CamViewScreen(Screen):
    title = "Camera View"

    def draw_content(self):
        app = self.app

        if app.cam_view_callback is None:
            # Chunk lines needs to be a factor of 260
            self.lcd.fill_area(20, 40, 440, 260, app.MAGENTA, chunk_lines=52)

    def poll_screen(self):
        app = self.app

        if app.cam_view_callback is not None:
            kwargs = app.cam_view_kwargs or {}
            payload = app.cam_view_callback(**kwargs)

            for key in payload:
                payload[key]["color"] = self.lcd.color565(*payload[key]["color"])
                self.lcd.fill_area(**payload[key])

        return None