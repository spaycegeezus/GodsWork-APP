# ledger_viewer.py

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.properties import ListProperty, StringProperty
from kivy.graphics import Rectangle, Color
from kivy.metrics import dp
import json
import os
import csv
import datetime

from utils.data_handler import DataHandler, LEDGER_PATH, PROFILES_DIR
from utils.lux_ui import (
    RoundedButton, RoundedTextInput, LuxCard, vertical_gradient,
    GOLD, EMERALD, SAPPHIRE, AMETHYST, ROSE,
    TEXT, TEXT_DIM, INK_TOP, INK_BOTTOM,
)

TASKS_PATH = "data/anonymous.json"


class LedgerViewerScreen(Screen):
    transactions = ListProperty([])
    current_user = StringProperty("")  # Track current user for color coding

    # ------------------------------------------------------------------
    #  Layout
    # ------------------------------------------------------------------
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.data_handler = DataHandler()
        self.anonymize = False
        self.search_term = ""

        self.filters = { 'task': True, 'admin': True, 'service': True, 'p2p': True,}
        self.filter_toggles = {}

        # ---------- gradient backdrop ----------
        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg_rect = Rectangle(
                texture=vertical_gradient(INK_TOP, INK_BOTTOM)
            )
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        # ---------- root: ONE scrollview, ONE layout, ONE grid ----------
        root = BoxLayout(orientation='vertical')

        self.scroll = ScrollView(do_scroll_x=False, bar_width=dp(4))
        root.add_widget(self.scroll)

        self.layout = BoxLayout(
            orientation='vertical',
            padding=dp(16), spacing=dp(12),
            size_hint_y=None,
        )
        self.layout.bind(minimum_height=self.layout.setter('height'))
        self.scroll.add_widget(self.layout)

        # ---------- title ----------
        self.layout.add_widget(Label(
            text='[b]T R A N S P A R E N T   L E D G E R[/b]',
            markup=True,
            font_size=dp(20),
            color=GOLD,
            size_hint=(1, None), height=dp(40),
        ))

        # ---------- toolbar ----------
        tool_bar = BoxLayout(
            orientation='horizontal',
            size_hint=(1, None), height=dp(48), spacing=dp(8),
        )

        # ---------- filter row ----------
        filter_row = BoxLayout(
            orientation='horizontal',
            size_hint=(1, None), height=dp(46), spacing=dp(10),
        )

        for key, label, color in [
            ('task', 'Tasks', AMETHYST),
            ('admin', 'Admin', GOLD),
            ('service', 'Service', SAPPHIRE),
            ('p2p', 'Peer-to-Peer', EMERALD),
        ]:
            btn = RoundedButton(
                text=f'Hide {label}',
                bg_color=color,
                size_hint=(1, 1),
                text_color=TEXT,
            )
            btn.bind(on_press=lambda inst, k=key: self.toggle_filter(k))
            self.filter_toggles[key] = btn
            filter_row.add_widget(btn)

        self.layout.add_widget(filter_row)

        self.search_input = RoundedTextInput(
            hint_text='Search transactions...',
            multiline=False,
            size_hint=(0.46, 1),
        )
        search_btn = RoundedButton(
            text='Search', bg_color=GOLD,
            size_hint=(0.18, 1),
        )
        search_btn.bind(on_press=self.search_transactions)

        all_btn = RoundedButton(
            text='Show All', bg_color=ROSE,
            size_hint=(0.18, 1),
        )
        all_btn.bind(
            on_press=lambda *_: self.set_all_filters(
                not all(self.filters.values())
            )
        )
        tool_bar.add_widget(all_btn)

        export_btn = RoundedButton(
            text='Export CSV', bg_color=SAPPHIRE,
            size_hint=(0.18, 1),
        )
        export_btn.bind(on_press=self.export_to_csv)

        tool_bar.add_widget(self.search_input)
        tool_bar.add_widget(search_btn)
        tool_bar.add_widget(export_btn)
        self.layout.add_widget(tool_bar)

        # ---------- action row ----------
        action_row = BoxLayout(
            orientation='horizontal',
            size_hint=(1, None), height=dp(46), spacing=dp(10),
        )
        self.refresh_button = RoundedButton(
            text='Refresh', bg_color=EMERALD,
            size_hint=(0.5, 1),
        )
        self.refresh_button.bind(on_press=self.load_combined_data)

        home_btn = RoundedButton(
            text='Back to Home', bg_color=ROSE,
            size_hint=(0.5, 1),
        )
        home_btn.bind(on_press=self.go_home)

        action_row.add_widget(self.refresh_button)
        action_row.add_widget(home_btn)
        self.layout.add_widget(action_row)

        # ---------- ledger grid (grows with content, outer scroll handles it) ----------
        self.grid = GridLayout(cols=1, spacing=dp(8), size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter('height'))
        self.layout.add_widget(self.grid)

        self.add_widget(root)

    # ------------------------------------------------------------------
    #  Backdrop helper
    # ------------------------------------------------------------------
    def _sync_bg(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

    # ==================================================================
    #  EVERYTHING BELOW IS UNCHANGED FROM YOUR ORIGINAL FILE
    # ==================================================================

    def on_pre_enter(self, *args):
        """Load data when screen is about to be shown"""
        self.load_combined_data()

    def set_current_user(self, username):
        """Set the current user for transaction coloring"""
        self.current_user = username
        self.load_combined_data()

    def set_anonymize(self, anon_state):
        self.anonymize = anon_state
        self.load_combined_data()

    def update_ledger(self, new_transactions):
        self.transactions = new_transactions
        self.display_combined_data(new_transactions)

    def color_for_entry(self, entry, entry_type="transaction"):
        """Decide color based on entry type and content"""
        if entry_type == "task":
            joules = entry.get("joules", entry.get("value", 0))
            try:
                joules = float(joules) if isinstance(joules, str) else joules
            except (ValueError, TypeError):
                joules = 0

            if joules > 1000:
                return "[color=FFD700]"
            elif joules > 100:
                return "[color=32CD32]"
            else:
                return "[color=87CEEB]"
        else:
            amount = entry.get("amount", 0)
            try:
                amount = float(amount) if isinstance(amount, str) else amount
            except (ValueError, TypeError):
                amount = 0

            flagged = entry.get("flagged", False)

            if flagged or amount > 10000:
                return "[color=FFD700]"
            elif entry.get("to") == self.current_user:
                return "[color=32CD32]"
            elif entry.get("type") == "admin_edit":
                return "[color=8000FF]"
            else:
                return "[color=FF4500]"

    def categorize_entry(self, entry):
        """
        Return exactly one of: 'admin', 'service', 'task', 'p2p'.

        Priority: admin > service > task > p2p. We do this so each entry
        lands in one bucket, which keeps the toggles predictable.
        """
        entry_type = entry.get("type", "transaction")
        meta = entry.get("metadata", {}) or {}
        user_id = str(entry.get("user_id", "")).lower()

        # --- Admin ---
        if entry_type == "admin_edit":
            return "admin"
        if entry.get("admin") or user_id == "admin":
            return "admin"
        if str(meta.get("action", "")).lower().startswith("admin"):
            return "admin"

        # --- Service ---
        if entry.get("is_service") or entry.get("service"):
            return "service"
        if entry.get("category") == "service":
            return "service"
        if meta.get("category") == "service" or meta.get("service"):
            return "service"

        # --- Task ---
        if entry_type == "task":
            return "task"

        # --- Everything else is peer-to-peer ---
        return "p2p"

    def should_show_entry(self, entry):
        """Apply the current filter toggles to one entry."""
        category = self.categorize_entry(entry)
        return self.filters.get(category, True)

    def toggle_filter(self, key):
        """Flip one filter bucket and refresh the display."""
        self.filters[key] = not self.filters[key]

        btn = self.filter_toggles[key]
        # Preserve the human label ("Tasks", "Peer-to-Peer", ...)
        label = btn.text.replace('Hide ', '').replace('Show ', '')
        btn.text = f'{"Hide" if self.filters[key] else "Show"} {label}'

        self.load_combined_data()

    def format_task_entry(self, task):
        """Format a task for display - matches account.py task structure"""
        user_id = task.get('user_id', 'anonymous')
        description = task.get('description', task.get('task_name', 'No description'))
        joules = task.get('joules', task.get('value', 0))
        category = task.get('category', 'uncategorized')
        timestamp = task.get('timestamp', '')
        weight = task.get('weight', 0)

        if self.anonymize:
            user_id = str(hash(user_id)) % 1000000

        color_tag = self.color_for_entry(task, "task")

        return (
            f"{color_tag}[TASK] {user_id} | {category} | {joules} J[/color]\n"
            f"Description: {description} | Weight: {weight} kg\n"
            f"Time: {timestamp}"
        )

    def format_transaction_entry(self, transaction):
        from_user = str(hash(transaction['from'])) % 1000000 if self.anonymize else transaction['from']
        to_user = str(hash(transaction['to'])) % 1000000 if self.anonymize else transaction['to']
        timestamp = transaction.get("timestamp", "")
        tx_hash = transaction.get("hash", "")[:12]
        color_tag = self.color_for_entry(transaction, "transaction")

        if transaction.get("type") == "admin_edit":
            meta = transaction.get("metadata", {}) or {}
            action = meta.get("action", "edit")
            details = json.dumps(meta.get("details", {}))
            if len(details) > 80:
                details = details[:77] + "..."
            return (
                f"{color_tag}[ADMIN] {from_user} → {to_user} | {action}[/color]\n"
                f"Details: {details}\n"
                f"Hash: {tx_hash}... | Time: {timestamp}"
            )

        amount = transaction.get("amount", 0)
        return (
            f"{color_tag}[TX] {from_user} → {to_user} | {amount} J[/color]\n"
            f"Hash: {tx_hash}... | Time: {timestamp}"
        )

    def display_combined_data(self, entries):
        """Display both transactions and tasks"""
        self.grid.clear_widgets()

        if not entries:
            self.grid.add_widget(Label(
                text='No entries yet.',
                font_size=dp(16),
                color=TEXT_DIM,
                size_hint_y=None, height=dp(60),
            ))
            return

        for entry in entries:
            if not self.should_show_entry(entry):
                continue

            entry_type = entry.get("type", "transaction")
            if entry_type == "task":
                formatted_text = self.format_task_entry(entry)
                box_height = dp(96)
            else:
                formatted_text = self.format_transaction_entry(entry)
                box_height = dp(74)


            # Frosted card per entry
            card = LuxCard(padding=dp(12), spacing=dp(4))
            label = Label(
                text=formatted_text,
                size_hint_y=None,
                height=box_height,
                halign='left',
                valign='middle',
                markup=True,
                color=TEXT,
                text_size=(None, None),
            )
            # Wrap text to the label's rendered width
            label.bind(
                width=lambda inst, val: setattr(
                    inst, 'text_size', (val - dp(8), None)
                )
            )

            card.add_widget(label)
            self.grid.add_widget(card)

    def search_transactions(self, instance):
        query = self.search_input.text.strip().lower()
        filtered = [
            entry for entry in self.transactions
            if query in json.dumps(entry).lower()
        ]
        self.display_combined_data(filtered)

    def export_to_csv(self, instance):
        filename = f'ledger_export_{datetime.datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        with open(filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(
                ['Type', 'From/User', 'To/Category', 'Amount/Joules',
                 'Description', 'Weight', 'Timestamp', 'Hash'])
            for entry in self.transactions:
                entry_type = entry.get("type", "transaction")
                if entry_type == "task":
                    writer.writerow([
                        'TASK',
                        entry.get('user_id', ''),
                        entry.get('category', ''),
                        entry.get('joules', entry.get('value', 0)),
                        entry.get('description', entry.get('task_name', '')),
                        entry.get('weight', 0),
                        entry.get('timestamp', ''),
                        ''
                    ])
                else:
                    writer.writerow([
                        'TRANSACTION',
                        entry.get('from', ''),
                        entry.get('to', ''),
                        entry.get('amount', 0),
                        '',
                        '',
                        entry.get('timestamp', ''),
                        entry.get('hash', '')[:12]
                    ])
        print(f"Ledger exported to {filename}")

    def load_tasks(self):
        """Load tasks from anonymous file and all user profile files."""
        all_tasks = []

        try:
            anonymous_tasks = self.data_handler.load_tasks(user_id=None)
            for task in anonymous_tasks:
                task['type'] = 'task'
                task['user_id'] = 'anonymous'
            all_tasks.extend(anonymous_tasks)
        except Exception as e:
            print(f"Error loading anonymous tasks: {e}")

        profiles_dir = os.path.join(PROFILES_DIR)
        if os.path.exists(profiles_dir):
            for filename in os.listdir(profiles_dir):
                if filename.endswith(".json"):
                    user_id = filename[:-5]
                    try:
                        profile = self.data_handler.load_user_profile(user_id)
                        tasks = profile.get("tasks", [])
                        for task in tasks:
                            task['type'] = 'task'
                            task['user_id'] = user_id
                        all_tasks.extend(tasks)
                    except Exception as e:
                        print(f"Error loading tasks for {user_id}: {e}")

        return all_tasks

    def load_transactions(self):
        if not os.path.exists(LEDGER_PATH):
            print(f"Ledger file not found at {LEDGER_PATH}")
            return []

        try:
            with open(LEDGER_PATH, "r") as f:
                ledger = json.load(f)

            for transaction in ledger:
                transaction.setdefault('type', 'transaction')
                transaction.setdefault('from', 'unknown')
                transaction.setdefault('to', 'unknown')
                transaction.setdefault('amount', 0)
                transaction.setdefault('timestamp', '')
                transaction.setdefault('hash', '')

            print(f"Loaded {len(ledger)} transactions from {LEDGER_PATH}")
            return ledger
        except Exception as e:
            print(f"Error reading ledger: {e}")
            return []

    def set_all_filters(self, visible):
        for key in self.filters:
            self.filters[key] = visible
            btn = self.filter_toggles[key]
            label = btn.text.replace('Hide ', '').replace('Show ', '')
            btn.text = f'{"Hide" if visible else "Show"} {label}'
        self.load_combined_data()

    def load_combined_data(self, *args):
        """Load both transactions and tasks, then combine and sort them"""
        transactions = self.load_transactions()
        tasks = self.load_tasks()

        all_entries = transactions + tasks
        all_entries.sort(key=lambda x: x.get('timestamp', ''), reverse=True)

        if self.search_term:
            all_entries = [
                entry for entry in all_entries
                if self.search_term in json.dumps(entry).lower()
            ]

        self.transactions = all_entries
        self.display_combined_data(all_entries)

    def go_home(self, instance):
        self.manager.current = 'home'