# login.py

import os
import sqlite3

from dotenv import load_dotenv

from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, RoundedRectangle, Line
from kivy.metrics import dp
from kivy.properties import ListProperty, NumericProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.textinput import TextInput
from kivy.app import App

from utils.admin_vault import AdminVault

load_dotenv()

class RoundedInput(BoxLayout):
    """A plain TextInput wrapped in a rounded-rect background."""

    radius = ListProperty([dp(14)])
    bg_color = ListProperty([1, 1, 1, 1])
    bg_color_focused = ListProperty([1, 1, 1, 1])
    border_color = ListProperty([0.90, 0.55, 0.62, 1])
    border_color_focused = ListProperty([0.55, 0.35, 0.40, 1])

    def __init__(self, **kwargs):
        # pull out TextInput-only kwargs
        ti_kwargs = {}
        for key in ("hint_text", "multiline", "password",
                    "write_tab", "input_filter", "input_type",
                    "text", "on_text_validate"):
            if key in kwargs:
                ti_kwargs[key] = kwargs.pop(key)

        super().__init__(**kwargs)

        # Rounded background drawn on the wrapper's canvas
        with self.canvas.before:
            self._bg_color = Color(*self.bg_color)
            self._bg_rect = RoundedRectangle(
                pos=self.pos, size=self.size, radius=self.radius,
            )

        self.bind(pos=self._redraw, size=self._redraw,
                  radius=self._redraw)

        # The actual text input, plain and untouched
        self.text_input = TextInput(
            background_color=(0, 0, 0, 0),   # hide default bg
            foreground_color=(0, 0, 0, 1),
            hint_text_color=(0.55, 0.50, 0.55, 1),
            cursor_color=(0.15, 0.15, 0.15, 1),
            padding=[dp(12), dp(8), dp(12), dp(8)],
            **ti_kwargs
        )
        self.add_widget(self.text_input)

        # Forward focus changes to recolor the wrapper
        self.text_input.bind(focus=self._on_focus)

    # Convenience passthroughs so LoginScreen code doesn't change much
    @property
    def text(self):
        return self.text_input.text

    @text.setter
    def text(self, value):
        self.text_input.text = value

    def bind(self, **kwargs):
        # Allow on_text_validate forwarding
        if "on_text_validate" in kwargs:
            self.text_input.bind(
                on_text_validate=kwargs.pop("on_text_validate"))
        super().bind(**kwargs)

    def _redraw(self, *a):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bg_rect.radius = self.radius

    def _on_focus(self, instance, value):
        self._bg_color.rgba = (
            self.bg_color_focused if value else self.bg_color
        )

class RoundedButton(Button):

    bg_color = ListProperty([0.15, 0.55, 0.95, 1])
    bg_color_down = ListProperty([0.10, 0.40, 0.75, 1])
    radius = ListProperty([dp(14)])

    font_scale = NumericProperty(1.0)

    # Font safety limits
    MIN_FONT_SIZE = dp(16)
    MAX_FONT_SIZE = dp(48)
    HEIGHT_FONT_RATIO = 0.45
    WIDTH_CHAR_RATIO = 0.52

    def __init__(self, **kwargs):
        # -----------------------------------------------------
        # REMOVE KIVY DEFAULT BUTTON BACKGROUND
        # -----------------------------------------------------

        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_down", "")
        kwargs.setdefault("background_color", (0, 0, 0, 0))

        # -----------------------------------------------------
        # BUTTON LABEL
        # -----------------------------------------------------

        # Black text by default.
        kwargs.setdefault("color", (0, 0, 0, 1))

        # Comfortable internal padding.
        kwargs.setdefault("padding", [dp(12), dp(8)])

        super().__init__(**kwargs)

        # -----------------------------------------------------
        # CUSTOM BACKGROUND
        # -----------------------------------------------------

        with self.canvas.before:
            self._bg_color_instruction = Color(*self.bg_color)

            self._bg_rect = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=self.radius,
            )

        # -----------------------------------------------------
        # RESPONSIVE BINDINGS
        # -----------------------------------------------------

        self.bind(
            pos=self._update_bg,
            size=self._on_size_changed,
            radius=self._update_bg,
            bg_color=self._update_bg_color,
            state=self._on_state,
            text=self._update_font_size,
            font_scale=self._update_font_size,
        )

        # Set initial font size.
        self._update_font_size()

    # ---------------------------------------------------------
    # RESPONSIVE FONT SIZING
    # ---------------------------------------------------------

    def _on_size_changed(self, *args):
        self._update_bg()
        self._update_font_size()

    def _update_font_size(self, *args):
        if self.width <= 0 or self.height <= 0:
            return
        # -----------------------------------------------------
        # HEIGHT-BASED FONT SIZE
        # -----------------------------------------------------
        height_based = (
            self.height
            * self.HEIGHT_FONT_RATIO
            * self.font_scale
        )

        # -----------------------------------------------------
        # WIDTH-BASED SAFETY LIMIT
        # -----------------------------------------------------

        text_length = max(len(self.text.strip()), 1)
        width_based = (self.width / (text_length * self.WIDTH_CHAR_RATIO))

        # -----------------------------------------------------
        # FINAL FONT SIZE
        # -----------------------------------------------------

        self.font_size = max(
            self.MIN_FONT_SIZE,
            min(
                height_based,
                width_based,
                self.MAX_FONT_SIZE,
            ),
        )

    # ---------------------------------------------------------
    # BACKGROUND POSITION / SIZE
    # ---------------------------------------------------------

    def _update_bg(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bg_rect.radius = self.radius

    # ---------------------------------------------------------
    # BACKGROUND COLOR
    # ---------------------------------------------------------

    def _update_bg_color(self, *args):
        if self.state == "normal":
            self._bg_color_instruction.rgba = self.bg_color

    # ---------------------------------------------------------
    # PRESSED STATE
    # ---------------------------------------------------------

    def _on_state(self, instance, value):
        if value == "down":
            self._bg_color_instruction.rgba = self.bg_color_down
        else:
            self._bg_color_instruction.rgba = self.bg_color

class LoginScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = FloatLayout()

        # -----------------------------------------------------
        # BACKGROUND
        # -----------------------------------------------------

        with self.canvas.before:
            self.bg_color = Color(1, 1, 1, 1)
            self.bg_image = Rectangle(
                source="LogoBackground.jpg",
                pos=self.pos,
                size=self.size,
            )

        self.bind(size=self._update_bg, pos=self._update_bg,)

        # -----------------------------------------------------
        # LOGIN FORM
        # -----------------------------------------------------
        self.form = BoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            width=dp(360),
            padding=[dp(20), dp(20), dp(20), dp(20),],
            spacing=dp(15),
            pos_hint={"center_x": 0.5, "top": 0.92,},)

        # -----------------------------------------------------
        # CONTENT-DRIVEN HEIGHT
        # -----------------------------------------------------

        self.form.bind(minimum_height=self.form.setter("height"))

        # -----------------------------------------------------
        # TITLE
        # -----------------------------------------------------

        self.form.add_widget(
            Label(text="Login", font_size=dp(32), size_hint_y=None, height=dp(60),))

        # -----------------------------------------------------
        # USERNAME/PASSWORD
        # -----------------------------------------------------

        self.username_input = RoundedInput(
            hint_text="Username",
            multiline=False,
            size_hint_y=None,
            height=dp(50),
        )

        self.password_input = RoundedInput(
            hint_text="Password",
            multiline=False,
            password=True,
            size_hint_y=None,
            height=dp(50),
        )

        self.form.add_widget(self.username_input)
        self.form.add_widget(self.password_input)


        # -----------------------------------------------------
        # MESSAGE
        # -----------------------------------------------------

        self.message_label = Label(
            text="",
            font_size=dp(14),
            size_hint_y=None,
            height=dp(24),
            color=(1, 0, 0, 1),
        )

        self.form.add_widget(self.message_label)

        # -----------------------------------------------------
        # LOGIN BUTTON
        # -----------------------------------------------------
        login_button = RoundedButton(
            text="Login",
            color=(0, 0, 0, 1),
            font_scale=1.0,
            size_hint_y=None,
            height=dp(56),
            radius=[dp(14)],
            bg_color=[0.90, 0.55, 0.62, 1],
            bg_color_down=[0.55, 0.35, 0.40, 1])

        login_button.bind(on_press=self.handle_login)
        self.form.add_widget(login_button)

        # -----------------------------------------------------
        # SIGN-UP BUTTON
        # -----------------------------------------------------

        signup_btn = RoundedButton(
            text="Sign UP",
            color=(0, 0, 0, 1),
            font_scale=1.0,
            size_hint_y=None,
            height=dp(56),
            radius=[dp(14)],
            bg_color=[0.90, 0.55, 0.62, 1],
            bg_color_down=[0.55, 0.35, 0.40, 1],)

        signup_btn.bind(on_press=self.go_signup)
        self.form.add_widget(signup_btn)

        # -----------------------------------------------------
        # ADD FORM TO ROOT
        # -----------------------------------------------------

        root.add_widget(self.form)
        self.add_widget(root)

        # -----------------------------------------------------
        # KEYBOARD FLOW
        # -----------------------------------------------------

        self.username_input.bind(
            on_text_validate=lambda *_: setattr(
                self.password_input,
                "focus",
                True,
            )
        )
        self.password_input.bind(on_text_validate=self.handle_login)

        # -----------------------------------------------------
        # RESPONSIVE WINDOW HANDLING
        # -----------------------------------------------------
        Window.bind(size=self._apply_responsive)
        self.bind(size=self._apply_responsive)
        self._apply_responsive()

    # ---------------------------------------------------------
    # RESPONSIVE CARD WIDTH
    # ---------------------------------------------------------
    def _apply_responsive(self, *args):
        w, h = Window.size
        portrait = h >= w

        # -----------------------------------------------------
        # TARGET WIDTH
        # -----------------------------------------------------

        if portrait:
            target_width = w * 0.90
        else:
            target_width = w * 0.40

        # -----------------------------------------------------
        # SAFE CARD WIDTH
        # -----------------------------------------------------
        card_width = min(max(target_width, dp(280)),
            dp(460), max(w - dp(24), dp(1)),)

        self.form.width = card_width

    # ---------------------------------------------------------
    # BACKGROUND UPDATE
    # ---------------------------------------------------------

    def _update_bg(self, *args):
        self.bg_image.size = self.size
        self.bg_image.pos = self.pos

    # ---------------------------------------------------------
    # USER PROPAGATION
    # ---------------------------------------------------------

    def _propagate_user(self, username):

        app = App.get_running_app()

        # Single source of truth
        app.current_user = username

        sm = self.manager

        for name in sm.screen_names:

            screen = sm.get_screen(name)

            if hasattr(screen, "user_id"):
                screen.user_id = username

            if hasattr(screen, "current_username"):
                screen.current_username = username

    # ---------------------------------------------------------
    # PEPPER
    # ---------------------------------------------------------

    def load_decrypted_pepper(self):
        """Securely load and decrypt the pepper using AdminVault."""

        try:

            with open("data/encrypted_pepper.txt", "r",) as f:
                encrypted_pepper = f.read().strip()
            if not encrypted_pepper:
                raise ValueError("Encrypted pepper is empty or invalid.")

            vault = AdminVault()

            if not (
                vault.unlock_layer(
                    1,
                    os.getenv("LAYER1_PASS"),
                )
                and vault.unlock_layer(
                    2,
                    os.getenv("LAYER2_PASS"),
                )
                and vault.unlock_layer(
                    3,
                    os.getenv("PEPPER_PASS"),
                )
            ):
                raise Exception("Admin vault unlock failed.")

            return vault.decrypt_layer(3, encrypted_pepper,)

        except Exception as e:
            print(f"[Verification Error] {e}")

            return None

    # ---------------------------------------------------------
    # CREDENTIAL CHECK
    # ---------------------------------------------------------

    def check_credentials(
        self,
        username,
        password,
    ):
        from gw_screen.__init__ import (
            DEFAULT_USERS,
            get_db_path,
        )

        # -----------------------------------------------------
        # DEV BACKDOOR ACCOUNTS
        # -----------------------------------------------------

        for dev_user, dev_pass in DEFAULT_USERS:

            if (username == dev_user and password == dev_pass):

                print(f"Dev backdoor login: {username}")

                return True

        # -----------------------------------------------------
        # NORMAL USER FLOW
        # -----------------------------------------------------

        conn = sqlite3.connect(get_db_path())

        try:

            c = conn.cursor()

            c.execute(
                """
                SELECT password
                FROM users
                WHERE username = ?
                """,
                (username,),
            )

            row = c.fetchone()

        finally:
            conn.close()

        # -----------------------------------------------------
        # USER NOT FOUND
        # -----------------------------------------------------

        if not row:
            self.message_label.text = ("Username not found.")
            return False
        stored_encrypted_hash = row[0]

        # -----------------------------------------------------
        # PEPPER
        # -----------------------------------------------------

        pepper = os.getenv(
            "PEPPER_SECRET",
            "default_pepper",
        )

        # -----------------------------------------------------
        # VERIFY PASSWORD
        # -----------------------------------------------------

        from utils.security import verify_password

        return verify_password(
            password,
            stored_encrypted_hash,
            username,
            pepper,
        )

    # ---------------------------------------------------------
    # ALTERNATE LOGIN PATH
    # ---------------------------------------------------------

    def attempt_login(
        self,
        username,
        password,
    ):
        from gw_screen.__init__ import (
            DEFAULT_USERS,
            init_db,
        )

        init_db()

        # -----------------------------------------------------
        # DEV BACKDOOR ACCOUNTS
        # -----------------------------------------------------

        for dev_user, dev_pass in DEFAULT_USERS:

            if (
                username == dev_user
                and password == dev_pass
            ):

                print(f"Dev backdoor login: {username}")
                self.manager.current = "home"

                return

        # -----------------------------------------------------
        # NORMAL USER
        # -----------------------------------------------------
        if self.check_credentials(username, password):
            print(f"Welcome {username}!")
            self.manager.current = "home"

        else:
            self.message_label.text = ("Invalid username or password")
            print("Invalid login.")

    # ---------------------------------------------------------
    # LOGIN HANDLER
    # ---------------------------------------------------------

    def handle_login(self, instance):
        username = (self.username_input.text.strip())
        password = (self.password_input.text.strip())
        # -----------------------------------------------------
        # EMPTY FIELD CHECK
        # -----------------------------------------------------

        if not username or not password:
            self.message_label.text = ("Please enter both username and password.")
            return

        # -----------------------------------------------------
        # VALID CREDENTIALS
        # -----------------------------------------------------

        if self.check_credentials(username, password):

            print(f"Welcome {username}", f"you are now logged in!")
            self._propagate_user(username)

            # -------------------------------------------------
            # ACCOUNT SCREEN
            # -------------------------------------------------

            account_screen = (self.manager.get_screen("account"))
            account_screen.current_username = (username)
            account_screen.load_balance_from_username()
            self.manager.current = "home"

            # -------------------------------------------------
            # STORE USERNAME GLOBALLY
            # -------------------------------------------------

            if hasattr(self.manager, "get_screen",):
                account_screen = (self.manager.get_screen("account"))
                if account_screen:
                    account_screen.current_username = (username)
                    account_screen.load_balance_from_username()
                    print(f"Passed username '{username}' "
                        "to AccountScreen for global use "
                        "by other screen systems.")

        # -----------------------------------------------------
        # INVALID LOGIN
        # -----------------------------------------------------
        else:
            self.message_label.text = ("Invalid username or password" )
            print("Invalid login." )

    # ---------------------------------------------------------
    # SIGN-UP
    # ---------------------------------------------------------

    def go_signup(self, instance):
        self.manager.current = "signup"

