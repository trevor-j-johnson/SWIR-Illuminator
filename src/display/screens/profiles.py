from display.screens.screen import Screen
import asyncio

# 4 buttons per page
_BTN_POSITIONS = ((20, 40), (250, 40), (20, 180), (250, 180))

class ProfilesScreen(Screen):
    title = "Profiles"

    def build(self):
        app = self.app
        self.btns = {}

        if app.profiles is not None:
            for label, (x, y) in zip(app.profiles, _BTN_POSITIONS):
                self.btns[label] = self.button(x, y, 195, 120, text=label)

    def draw_content(self):
        for btn in self.btns.values():
            btn.draw()

    def poll_screen(self):
        app = self.app

        for label, btn in self.btns.items():
            if btn.is_pressed(app.touch_data):
                app.debounce()

                app.turn_off_leds()
                app.running_profile = label

                return "profile_running"

        return None

class ProfileRunningScreen(Screen):
    back_to = None

    def _stop(self):
        app = self.app

        if app.profile_task is not None and not app.profile_task.done():
            app.profile_task.cancel()

        app.profile_task = None
        app.running_profile = None

    def build(self):
        self.cancel_btn = self.button(180, 130, 120, 60, text="Cancel")

    def draw_content(self):
        app = self.app

        self.lcd.text(
            f"Running profile: {app.running_profile}", 160, 266,
            app.TEAL_BLUE, app.DARK_SLATE_BLUE
        )

        self.cancel_btn.draw()

    def poll_screen(self):
        app = self.app

        if app.profile_task is None and app.running_profile in app.profiles:
            app.profile_task = asyncio.create_task(
                app.profiles[app.running_profile]()
            )

        if app.profile_task is not None and app.profile_task.done():
            self._stop()
            return "profiles"

        if self.cancel_btn.is_pressed(app.touch_data):
            app.debounce()

            self._stop()
            return "profiles"

        return None