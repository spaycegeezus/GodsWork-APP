# custom_task_popup.py

from kivy.uix.popup import Popup
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.metrics import dp

from utils.lux_ui import (
    RoundedButton,
    RoundedTextInput,
    LuxCard,
    GOLD, EMERALD, ROSE,
    TEXT,
)


# Neutral slate for the Cancel button — muted against the dark theme
# so it doesn't compete with the emerald Submit.
SLATE = [0.32, 0.34, 0.42, 1]


# ---------------------------------------------------------------------------
#  Shared styling helpers
# ---------------------------------------------------------------------------
def _style_popup(popup, title, size_hint=(0.9, 0.8)):
    popup.title = title
    popup.size_hint = size_hint
    popup.auto_dismiss = False
    popup.background_color = (0.09, 0.08, 0.15, 0.98)   # dark ink
    popup.separator_color = GOLD                         # gold divider
    popup.separator_height = dp(2)
    popup.title_color = TEXT
    popup.title_size = dp(18)


def _field(hint, text='', input_filter=None):
    kwargs = dict(
        hint_text=hint,
        text=text,
        multiline=False,
        size_hint=(1, None),
        height=dp(46),
    )
    if input_filter:
        kwargs['input_filter'] = input_filter
    return RoundedTextInput(**kwargs)


def _button_row(on_submit, on_cancel):
    row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
    submit = RoundedButton(text='Submit', bg_color=EMERALD, size_hint=(0.5, 1))
    cancel = RoundedButton(
        text='Cancel', bg_color=SLATE, size_hint=(0.5, 1),
        text_color=TEXT,
    )
    submit.bind(on_press=on_submit)
    cancel.bind(on_press=on_cancel)
    row.add_widget(submit)
    row.add_widget(cancel)
    return row


def _dark_error(message, accent=ROSE):
    Popup(
        title='Input Error',
        content=Label(text=message, color=TEXT),
        size_hint=(0.8, 0.3),
        auto_dismiss=True,
        background_color=(0.16, 0.07, 0.10, 0.98),
        separator_color=accent,
        title_color=TEXT,
        title_size=dp(16),
    ).open()


# ---------------------------------------------------------------------------
#  Custom Task Popup  (self-reported task from the Account screen)
# ---------------------------------------------------------------------------
class CustomTaskPopup(Popup):
    def __init__(self, on_submit, **kwargs):
        super().__init__(**kwargs)
        _style_popup(self, "Create Custom Task", size_hint=(0.9, 0.8))
        self.on_submit = on_submit

        content = BoxLayout(orientation='vertical',
                            padding=dp(12), spacing=dp(8))
        card = LuxCard()

        card.add_widget(Label(
            text='[b]New Task Details[/b]', markup=True,
            color=TEXT, font_size=dp(15),
            size_hint_y=None, height=dp(24),
        ))

        self.category_input    = _field('Task Category')
        self.description_input = _field('Task Description')
        self.value_input       = _field('Value (JOULES)',  input_filter='int')
        self.weight_input      = _field('Enter Weight (kg)', input_filter='float')
        self.time_input        = _field('Enter Time (min)', input_filter='int')

        for f in (self.category_input, self.description_input,
                  self.value_input, self.weight_input, self.time_input):
            card.add_widget(f)

        card.add_widget(_button_row(self.submit, self.dismiss))
        content.add_widget(card)
        self.add_widget(content)

    def submit(self, instance):
        category = self.category_input.text.strip()
        description = self.description_input.text.strip()
        value_text = self.value_input.text.strip()
        weight_text = self.weight_input.text.strip()
        time_text = self.time_input.text.strip()

        if not category or not description or not value_text:
            self.show_error("All fields must be filled.")
            return

        try:
            value = int(value_text)
            weight = float(weight_text)
            time = int(time_text)
        except ValueError:
            self.show_error(
                "Invalid number input. Please enter valid values "
                "for weight, time, and value."
            )
            return

        self.on_submit(category, description, value, weight, time)
        self.dismiss()

    def show_error(self, message):
        _dark_error(message)


# ---------------------------------------------------------------------------
#  Task Form Popup  (admin / caregiver filing on behalf of a user)
# ---------------------------------------------------------------------------
class TaskFormPopup(Popup):
    """
    Form-based popup for creating or editing a task entry on a user's profile.
    Used by the Admin 'Add Task' / 'Edit Task' buttons so admins (caregivers,
    support workers, etc.) can file a completed task on behalf of a person
    with a disability or impairment using the same friendly form the user
    themselves would use.
    """

    def __init__(self, on_submit, initial_data=None, **kwargs):
        title = kwargs.pop("title", "Task")
        super().__init__(**kwargs)
        _style_popup(self, title, size_hint=(0.9, 0.82))
        self.on_submit = on_submit
        self.initial_data = initial_data or {}

        content = BoxLayout(orientation='vertical',
                            padding=dp(12), spacing=dp(8))
        card = LuxCard()

        card.add_widget(Label(
            text='[b]Task Details[/b]', markup=True,
            color=TEXT, font_size=dp(15),
            size_hint_y=None, height=dp(24),
        ))

        self.category_input = _field(
            'Task Category',
            str(self.initial_data.get('category', '') or ''),
        )
        self.description_input = _field(
            'Task Description',
            str(self.initial_data.get('description', '') or ''),
        )
        self.value_input = _field(
            'Value (JOULES)',
            str(self.initial_data.get('joules', '') or ''),
            input_filter='int',
        )
        self.weight_input = _field(
            'Weight (kg)',
            str(self.initial_data.get('weight', '') or ''),
            input_filter='float',
        )
        self.time_input = _field(
            'Time (min)',
            str(self.initial_data.get('time_or_units', '') or ''),
            input_filter='int',
        )

        for f in (self.category_input, self.description_input,
                  self.value_input, self.weight_input, self.time_input):
            card.add_widget(f)

        card.add_widget(_button_row(self.submit, self.dismiss))
        content.add_widget(card)
        self.add_widget(content)

    def submit(self, instance):
        category = self.category_input.text.strip()
        description = self.description_input.text.strip()
        value_text = self.value_input.text.strip()
        weight_text = self.weight_input.text.strip()
        time_text = self.time_input.text.strip()

        if not category or not description or not value_text:
            self.show_error("Category, description, and value are required.")
            return

        try:
            value = int(value_text)
            weight = float(weight_text) if weight_text else 0.0
            time = int(time_text) if time_text else 0
        except ValueError:
            self.show_error("Weight, time, and value must be valid numbers.")
            return

        self.on_submit({
            'category': category,
            'description': description,
            'joules': value,
            'weight': weight,
            'time_or_units': time,
        })
        self.dismiss()

    def show_error(self, message):
        _dark_error(message)