# this is service.py

from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from utils.data_handler import DataHandler
from utils.ui_components import ServiceItem
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.graphics import Rectangle, Color
from kivy.metrics import dp
from datetime import datetime

from gw_screen.service_task_receipt import PaymentWindow
from utils.lux_ui import (
    RoundedButton, RoundedTextInput, RoundedToggleButton, LuxCard,
    vertical_gradient,
    GOLD, EMERALD, SAPPHIRE, ROSE,
    TEXT, TEXT_DIM, INK_TOP, INK_BOTTOM,
)


class ServiceScreen(Screen):
    def __init__(self, **kwargs):
        self.user_id = kwargs.pop('user_id', 'default_user')
        super().__init__(**kwargs)
        self.data_handler = DataHandler()
        self.search_term = ""
        self.current_global_view = True

        # ---------- gradient backdrop ----------
        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg_rect = Rectangle(
                texture=vertical_gradient(INK_TOP, INK_BOTTOM)
            )
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        self.main_layout = BoxLayout(
            orientation='vertical',
            spacing=dp(12), padding=dp(16),
        )
        self.build_ui()
        self.add_widget(self.main_layout)

        self.load_services(global_view=True)

    def _sync_bg(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

    def on_pre_enter(self, *args):
        from kivy.app import App
        app = App.get_running_app()
        if getattr(app, 'current_user', None):
            self.user_id = app.current_user
        self.load_services(global_view=self.current_global_view)

    # =========================================================
    #  STYLED UI
    # =========================================================
    def build_ui(self):
        # ----- title -----
        self.main_layout.add_widget(Label(
            text='[b]S E R V I C E   D I R E C T O R Y[/b]',
            markup=True,
            font_size=dp(18),
            color=GOLD,
            size_hint_y=None, height=dp(34),
        ))

        # ----- search bar -----
        self.search_input = RoundedTextInput(
            hint_text='Search services (category, description, provider)...',
            multiline=False,
            size_hint_y=None, height=dp(46),
        )
        self.search_input.bind(text=self._on_search_change)
        self.main_layout.add_widget(self.search_input)

        # ----- button row -----
        button_layout = BoxLayout(
            orientation='horizontal',
            size_hint_y=None, height=dp(50), spacing=dp(10),
        )

        add_button = RoundedButton(
            text='Add Service',
            bg_color=EMERALD,
            size_hint=(0.34, 1),
        )
        add_button.bind(on_press=self.open_add_service_popup)

        home_button = RoundedButton(
            text='Home',
            bg_color=ROSE,
            size_hint=(0.28, 1),
        )
        home_button.bind(on_press=self.go_home)

        self.view_toggle_button = RoundedToggleButton(
            text='MY SERVICES',
            group='service_view',
            bg_color=SAPPHIRE,
            bg_color_active=GOLD,
            text_color=TEXT,
            size_hint=(0.38, 1),
        )
        self.view_toggle_button.bind(on_press=self.toggle_view)

        button_layout.add_widget(add_button)
        button_layout.add_widget(home_button)
        button_layout.add_widget(self.view_toggle_button)
        self.main_layout.add_widget(button_layout)

        view_hint = Label(
            text='Tap to switch between your services and the global service directory.',
            size_hint_y=None, height=dp(22),
            font_size=dp(12), color=TEXT_DIM,
        )
        self.main_layout.add_widget(view_hint)

        # ----- scrollable service list -----
        self.service_container = BoxLayout(
            orientation='vertical',
            spacing=dp(8),
            size_hint_y=None,
        )
        self.service_container.bind(
            minimum_height=self.service_container.setter('height')
        )

        scroll_view = ScrollView(size_hint=(1, 1), bar_width=dp(4))
        scroll_view.add_widget(self.service_container)
        self.main_layout.add_widget(scroll_view)

    # =========================================================
    #  UNCHANGED LOGIC  (everything below is identical to your file)
    # =========================================================
    def toggle_view(self, instance):
        self.load_services(global_view=not self.current_global_view)

    def load_services(self, global_view=True):
        self.current_global_view = global_view

        if hasattr(self, 'view_toggle_button'):
            if global_view:
                self.view_toggle_button.text = 'GLOBAL SERVICES'
                self.view_toggle_button.state = 'down'
            else:
                self.view_toggle_button.text = 'MY SERVICES'
                self.view_toggle_button.state = 'normal'

        self.service_container.clear_widgets()
        if global_view:
            services = self.data_handler.load_all_services()
        else:
            services = self.data_handler.load_services(user_id=self.user_id)

        if self.search_term:
            needle = self.search_term.lower()
            services = [
                s for s in services
                if needle in str(s.get('category', '')).lower()
                   or needle in str(s.get('description', '')).lower()
                   or needle in str(s.get('provider_id', '')).lower()
            ]

        if not services:
            msg = "No matching services." if self.search_term else "No services available."
            self.service_container.add_widget(Label(
                text=msg, size_hint_y=None, height=dp(40),
                color=TEXT_DIM,
            ))
            return

        for service in services:
            item = ServiceItem(
                service_data=service,
                on_delete=self.delete_service,
                on_edit=self.pay_for_service,
            )
            self.service_container.add_widget(item)

    # ----- STYLED POPUPS -----
    def open_add_service_popup(self, instance):
        content = BoxLayout(orientation='vertical',
                            padding=dp(12), spacing=dp(8))
        card = LuxCard()

        card.add_widget(Label(
            text='[b]Add a Service[/b]', markup=True,
            color=TEXT, font_size=dp(16),
            size_hint_y=None, height=dp(26),
        ))

        category_input = RoundedTextInput(
            hint_text='Service Category',
            multiline=False, size_hint=(1, None), height=dp(46),
        )
        description_input = RoundedTextInput(
            hint_text='Service Description',
            multiline=False, size_hint=(1, None), height=dp(46),
        )
        value_input = RoundedTextInput(
            hint_text='JOULE Value',
            input_filter='int',
            multiline=False, size_hint=(1, None), height=dp(46),
        )

        card.add_widget(category_input)
        card.add_widget(description_input)
        card.add_widget(value_input)

        btn_row = BoxLayout(size_hint=(1, None), height=dp(48), spacing=dp(10))
        save_button = RoundedButton(text='Save', bg_color=EMERALD, size_hint=(0.5, 1))
        cancel_button = RoundedButton(
            text='Cancel', bg_color=[0.32, 0.34, 0.42, 1],
            text_color=TEXT, size_hint=(0.5, 1),
        )
        btn_row.add_widget(save_button)
        btn_row.add_widget(cancel_button)
        card.add_widget(btn_row)

        content.add_widget(card)

        popup = Popup(
            title='Add a Service', content=content,
            size_hint=(0.85, 0.7),
            background_color=(0.09, 0.08, 0.15, 0.98),
            separator_color=GOLD,
            title_color=TEXT,
            title_size=dp(18),
        )

        def save_service(_):
            service = {
                'timestamp': datetime.utcnow().isoformat(),
                'category': category_input.text.strip(),
                'description': description_input.text.strip(),
                'value': value_input.text.strip() or '0',
                'provider_id': self.user_id,
            }
            handler = DataHandler()
            handler.save_service(service, self.user_id)
            self.load_services(global_view=self.current_global_view)
            popup.dismiss()

        save_button.bind(on_press=save_service)
        cancel_button.bind(on_press=lambda _: popup.dismiss())
        popup.open()

    def _on_search_change(self, instance, value):
        self.search_term = value.strip()
        self.load_services(global_view=self.current_global_view)

    def _persist_edit_for_provider(self, updated):
        provider = updated.get('provider_id', self.user_id)
        services = self.data_handler.load_services(provider)
        for i, s in enumerate(services):
            if s == updated or (
                s.get('timestamp') == updated.get('timestamp')
                and s.get('provider_id') == provider
            ):
                services[i] = updated
                break
        self.data_handler.overwrite_services(services, provider)
        self.load_services(global_view=self.current_global_view)

    def edit_service(self, service_widget):
        content = BoxLayout(orientation='vertical',
                            padding=dp(12), spacing=dp(8))
        card = LuxCard()

        card.add_widget(Label(
            text='[b]Add a Service[/b]', markup=True,
            color=TEXT, font_size=dp(16),
            size_hint_y=None, height=dp(26),
        ))

        category_input = RoundedTextInput(
            hint_text='Category',
            multiline=False, size_hint=(1, None), height=dp(46),
        )
        description_input = RoundedTextInput(
            hint_text='Description',
            multiline=False, size_hint=(1, None), height=dp(46),
        )
        value_input = RoundedTextInput(
            hint_text='Service Value (JOULES)',
            input_filter='int',
            multiline=False, size_hint=(1, None), height=dp(46),
        )

        card.add_widget(category_input)
        card.add_widget(description_input)
        card.add_widget(value_input)

        btn_row = BoxLayout(size_hint=(1, None), height=dp(48), spacing=dp(10))
        save_button = RoundedButton(text='Save', bg_color=SAPPHIRE, size_hint=(0.5, 1))
        cancel_button = RoundedButton(
            text='Cancel', bg_color=ROSE, size_hint=(0.5, 1),
        )
        btn_row.add_widget(save_button)
        btn_row.add_widget(cancel_button)
        card.add_widget(btn_row)

        content.add_widget(card)

        popup = Popup(
            title='Add a Service', content=content,
            size_hint=(0.85, 0.7),
            background_color=(0.09, 0.08, 0.15, 0.98),
            separator_color=GOLD,
            title_color=TEXT,
            title_size=dp(18),
        )

        def save_service(_):
            service = {
                'timestamp': datetime.utcnow().isoformat(),
                'category': category_input.text.strip(),
                'description': description_input.text.strip(),
                'value': value_input.text.strip() or '0',
                'provider_id': self.user_id,
            }
            handler = DataHandler()
            handler.save_service(service, self.user_id)
            self.load_services(global_view=self.current_global_view)
            popup.dismiss()

        save_button.bind(on_press=save_service)
        cancel_button.bind(on_press=lambda _: popup.dismiss())
        popup.open()

    def _remove_service_listing(self, service_data):
        """Remove a listing from its provider's profile after successful payment."""
        provider = service_data.get('provider_id')
        if not provider:
            return

        services = self.data_handler.load_services(provider)
        ts = service_data.get('timestamp')

        updated = [
            s for s in services
            if not (s.get('timestamp') == ts and s.get('provider_id') == provider)
        ]

        if len(updated) != len(services):
            self.data_handler.overwrite_services(updated, provider)
            print(f"Removed listing from {provider}: {service_data.get('category')}")
        else:
            print(f"Listing already gone (double-pay guard): {service_data.get('category')}")

    def delete_service(self, service_widget):
        target = service_widget.service_data
        ts = target.get('timestamp')
        target_provider = target.get('provider_id') or self.user_id

        def matches(s, provider):
            return (
                    s.get('timestamp') == ts
                    and (s.get('provider_id') or provider) == provider
            )

        services = self.data_handler.load_services(target_provider)
        updated = [s for s in services if not matches(s, target_provider)]

        if len(updated) != len(services):
            self.data_handler.overwrite_services(updated, target_provider)
            print(f"Deleted from provider file: {target_provider}")
        else:
            all_services = self.data_handler.load_all_services()
            found_provider = None
            for s in all_services:
                if s.get('timestamp') == ts:
                    found_provider = s.get('provider_id') or target_provider
                    break

            if found_provider and found_provider != target_provider:
                services = self.data_handler.load_services(found_provider)
                updated = [s for s in services if not matches(s, found_provider)]
                if len(updated) != len(services):
                    self.data_handler.overwrite_services(updated, found_provider)
                    print(f"Deleted from fallback provider: {found_provider}")
                else:
                    print("Fallback found provider but no match in its file")
            else:
                print("Could not find service in any provider file")

        self.load_services(global_view=self.current_global_view)

    def pay_for_service(self, service_widget):
        service_data = service_widget.service_data
        recipient_id = service_data.get('provider_id', 'anonymous')

        def refresh_after_payment():
            self._remove_service_listing(service_data)
            self.load_services(global_view=self.current_global_view)
            if 'account' in self.manager.screen_names:
                account_screen = self.manager.get_screen('account')
                account_screen.load_balance_from_username()

        popup = PaymentWindow(
            user_id=self.user_id,
            recipient_id=recipient_id,
            service_data=service_data,
            on_transaction_complete=refresh_after_payment
        )
        popup.open()

    def goto_service_directory(self, instance):
        self.manager.current = 'service'

    def go_home(self, instance):
        self.manager.current = 'home'