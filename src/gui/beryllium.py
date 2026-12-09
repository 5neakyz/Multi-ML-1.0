import tkinter as tk
from tkinter import ttk
from tkinter import filedialog as fd
import customtkinter as ctk

import serial.tools.list_ports
import time
import os
import sys
import webbrowser
import threading
import logging
import concurrent.futures
import csv
import re
from datetime import datetime

#my classes
from device import Device
from stager import Stager

from utils.pb_data import Pb_data

from gui.help_menu import HelpMenu
from gui.footer import Footer
from gui.option_selection import OptionSelection
from gui.connect_bar import ConnectBar
from gui.port_selection import PortSelection
from gui.display_devices import (
    FixedDeviceDisplay,
    TabbedDeviceDisplay,
    get_personality_server_ips,
)
from log_handler import get_application_directory
#247F4C

logger = logging.getLogger(__name__)

class Beryllium(ctk.CTk):
    def __init__(self):
        super().__init__()
# configure window
        self.title("Multi-Stager-Alpha-v3.0.0")
        self.geometry(f"{800}x{600}")

        #self.bind('<KeyPress>', self.onKeyPress)
        self.bind('<Double-1>',self.copy_on_double_click)

#style
        self.option_add("*tearOff", False) # This is always a good idea
        icon_path = self.resource_path("../assests/mlunitblack.ico")
        self.iconbitmap(icon_path)
        ctk.set_appearance_mode("Dark")  # Modes: "System" (standard), "Dark", "Light"
        ctk.set_default_color_theme(self.resource_path("../themes/lavender.json"))
        #ctk.set_default_color_theme(self.resource_path("../themes/beryllium.json"))
        #ctk.set_default_color_theme(self.resource_path("../themes/marathon.json"))
        #self.configure(fg_color="gray17")
        self.protocol("WM_DELETE_WINDOW",self.close_window)
        ctk.set_widget_scaling(1)

##vars
        self.selected_comports = [] # user selection
        self.selected_comports_str = ctk.StringVar(value=self.selected_comports) # string list
        self.devices = []
        self.tracker_csv_path = os.path.join(
            get_application_directory(),
            "tracker_log.csv",
        )
        self.tracker_csv_lock = threading.Lock()
        self.tracker_pushed_files = set()
        self.tracker_capture_enabled = False
        self._ensure_tracker_csv()
        self.stager_log_path = os.path.join(
            get_application_directory(),
            "multi-stager-logger.log",
        )
        self.stager_log_running = True

        self.display_handler = None

        self.help_doc = "../assests/doc.html"

        self.progress_bar_object = Pb_data()
        
#frames / gui setup
# Footer Info Bar
        self.footer_bar = Footer(self)
        self.footer_bar.pack(fill="x",side="bottom")

# Persistent connection and staging controls
        self.connect_bar = ConnectBar(self, controller=self)

# Main application tabs
        self.main_tabs = ctk.CTkTabview(
            self,
            anchor="nw",
            border_width=0,
            corner_radius=0,
            fg_color="transparent",
        )
        self.main_tabs.pack(expand=True, fill="both")
        self.display_tab = self.main_tabs.add("Device Display")
        self.connection_tab = self.main_tabs.add("Connection & Options")
        self.settings_tab = self.main_tabs.add("Settings")
        self.stager_logs_tab = self.main_tabs.add("Stager Logs")
        self.tracker_logs_tab = self.main_tabs.add("Tracker Logs")

        self.port_selection = PortSelection(self.connection_tab, controller=self)
        self.port_selection.pack(fill="x", padx=1, pady=1)
        self.option_selection = OptionSelection(
            self.connection_tab,
            controller=self,
            height=100,
        )
        self.option_selection.pack(expand=True, fill="both")

        self._setup_display_tab()
        self._setup_settings_tab()
        self._setup_log_tabs()
        self.mainloop()

    def _setup_display_tab(self):
        self.display_tab.grid_rowconfigure(0, weight=1)
        self.display_tab.grid_columnconfigure(0, weight=1)

        self.display_view_mode = "split"
        self.display_view_container = ctk.CTkFrame(
            self.display_tab,
            fg_color="transparent",
        )
        self.display_view_container.grid(
            row=0,
            column=0,
            padx=5,
            pady=5,
            sticky="nsew",
        )
        self._create_device_display()

        control_bar = ctk.CTkFrame(self.display_tab, fg_color="transparent")
        control_bar.grid(row=1, column=0, padx=5, pady=(0, 5), sticky="ew")
        control_bar.grid_columnconfigure(1, weight=1)

        self.display_mode_toggle = ctk.CTkSegmentedButton(
            control_bar,
            values=["Split Screen", "Device Tabs"],
            width=170,
            command=self.set_device_display_mode,
        )
        self.display_mode_toggle.set("Split Screen")
        self.display_mode_toggle.grid(row=0, column=0, padx=(0, 5), sticky="w")

        keyboard_bar = ctk.CTkFrame(control_bar)
        keyboard_bar.grid(row=0, column=1, padx=5, sticky="ew")
        keyboard_bar.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(keyboard_bar, text="Keyboard").grid(
            row=0,
            column=0,
            padx=(5, 4),
            pady=5,
        )
        self.keyboard_feedback = ctk.StringVar(
            value="Click here to capture key releases"
        )
        self.keyboard_entry = ctk.CTkEntry(
            keyboard_bar,
            state="readonly",
            textvariable=self.keyboard_feedback,
        )
        self.keyboard_entry.grid(
            row=0,
            column=1,
            padx=5,
            pady=5,
            sticky="ew",
        )
        self.keyboard_entry.bind("<KeyRelease>", self.send_keyboard_key)

        command_frame = ctk.CTkFrame(control_bar, fg_color="transparent")
        command_frame.grid(row=0, column=2, padx=(5, 0), sticky="e")

        screen_commands = [
            ("Main", ["esc"]),
            ("Config", ["esc", "3"]),
            ("Status", ["esc", "4"]),
            ("Prod TS", ["esc", "f"]),
            ("Sys Info", ["esc", "g"]),
        ]
        for column, (text, commands) in enumerate(screen_commands):
            self._inline_command_button(command_frame, text, commands, column)

    def _create_device_display(self):
        display_class = (
            FixedDeviceDisplay
            if self.display_view_mode == "split"
            else TabbedDeviceDisplay
        )
        self.display_devices = display_class(
            self.display_view_container,
            controller=self,
        )
        self.display_devices.pack(fill="both", expand=True)
        self.display_devices.populate_display_frame()

    def set_device_display_mode(self,selection):
        mode = "split" if selection == "Split Screen" else "tabs"
        if mode == self.display_view_mode:
            return
        if self.display_handler:
            self.display_handler.interrupt()
        self.display_devices.destroy()
        self.display_view_mode = mode
        self._create_device_display()

    def _inline_command_button(self, parent, text, commands, column):
        button = ctk.CTkButton(
            parent,
            text=text,
            width=62,
            command=lambda: threading.Thread(
                daemon=True,
                target=self.send_commands,
                args=(commands,),
            ).start(),
        )
        button.grid(row=0, column=column, padx=2, pady=5)

    def _command_button(self, parent, text, commands):
        button = ctk.CTkButton(
            parent,
            text=text,
            anchor="w",
            command=lambda: threading.Thread(
                daemon=True,
                target=self.send_commands,
                args=(commands,),
            ).start(),
        )
        button.pack(fill="x", padx=5, pady=3)

    def _setup_settings_tab(self):
        theme_frame = ctk.CTkFrame(self.settings_tab)
        theme_frame.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(theme_frame, text="Appearance").pack(side="left", padx=10, pady=10)
        ctk.CTkSegmentedButton(
            theme_frame,
            values=["Light", "Dark", "System"],
            command=ctk.set_appearance_mode,
        ).pack(side="left", padx=10, pady=10)

        maintenance_frame = ctk.CTkFrame(self.settings_tab)
        maintenance_frame.pack(fill="x", padx=10, pady=(0, 10))
        maintenance_label = ctk.CTkLabel(
            maintenance_frame,
            text="Device Maintenance",
        )
        maintenance_label.grid(
            row=0,
            column=0,
            columnspan=2,
            padx=10,
            pady=(10, 5),
            sticky="w",
        )

        maintenance_commands = [
            ("Erase Config", ["esc", "9", "h", "y"]),
            ("Erase Reports", ["esc", "9", "i", "y"]),
            ("Erase DataStore", ["esc", "9", "j", "y"]),
            ("Erase BlockStore", ["esc", "9", "k", "a"]),
            ("Erase Debugs", ["esc", "9", "k", "b"]),
            ("Immediate Reset", ["esc", "9", "l"]),
            ("Factory Reset", ["esc", "9", "v", "y"]),
            ("Reset Bluetooth Name", ["esc", "9", "d", "w", "b", chr(1)]),
        ]
        columns = 2
        for index, (label, commands) in enumerate(maintenance_commands):
            button = ctk.CTkButton(
                maintenance_frame,
                text=label,
                command=lambda command_list=commands: threading.Thread(
                    daemon=True,
                    target=self.send_commands,
                    args=(command_list,),
                ).start(),
            )
            button.grid(
                row=(index // columns) + 1,
                column=index % columns,
                padx=5,
                pady=5,
                sticky="ew",
            )
        maintenance_frame.grid_columnconfigure((0, 1), weight=1)

    def _setup_log_tabs(self):
        self.stager_log_text = ctk.CTkTextbox(self.stager_logs_tab)
        self.stager_log_text.pack(fill="both", expand=True, padx=5, pady=5)
        stager_log_buttons = ctk.CTkFrame(
            self.stager_logs_tab,
            fg_color="transparent",
        )
        stager_log_buttons.pack(padx=5, pady=(0, 5), anchor="e")
        ctk.CTkButton(
            stager_log_buttons,
            text="Open Stager Log",
            command=self.open_stager_log,
            width=140,
        ).pack(side="left", padx=(0, 5))
        ctk.CTkButton(
            stager_log_buttons,
            text="Clear Stager Log",
            command=self.clear_stager_log,
            width=140,
        ).pack(side="left")

        self.tracker_log_text = ctk.CTkTextbox(self.tracker_logs_tab)
        self.tracker_log_text.pack(fill="both", expand=True, padx=5, pady=5)
        ctk.CTkLabel(
            self.tracker_logs_tab,
            text="Keyboard Input Log",
        ).pack(anchor="w", padx=5, pady=(0, 2))
        self.keyboard_log_text = ctk.CTkTextbox(
            self.tracker_logs_tab,
            height=120,
        )
        self.keyboard_log_text.pack(fill="x", padx=5, pady=(0, 5))
        ctk.CTkButton(
            self.tracker_logs_tab,
            text="Clear Tracker Logs",
            command=self.clear_tracker_logs,
            width=140,
        ).pack(padx=5, pady=(0, 5), anchor="e")
        self._refresh_tracker_csv_view(force=True)
        self.tracker_log_running = True
        threading.Thread(daemon=True, target=self._update_tracker_log_loop).start()
        self._refresh_stager_log_view(force=True)
        threading.Thread(
            daemon=True,
            target=self._update_stager_log_loop,
        ).start()


# menu bar commands

# connection bar commands

    def set_selected_ports(self,ports):
        self.selected_comports = ports
        self.selected_comports_str.set(self.selected_comports)
        self.connect_bar.set_selected_ports(self.selected_comports)

    def clear_selected_ports(self):
        self.selected_comports = []
        self.selected_comports_str.set(self.selected_comports)
        self.connect_bar.set_selected_ports(self.selected_comports)

# option selection commands

    def get_option_selection_tasks(self):
            return self.option_selection.get_tasks()

    def get_option_selection_path(self):
            return self.option_selection.get_paths()

# main display commands

    def populate_display_frame(self):
        self.display_devices.populate_display_frame()

# footer commands
    def give_footer_results(self,results, previous_buffers=None):
        self.footer_bar.display_results(results)
        for result in results:
            status = "PASS" if result.get("result") else "FAIL"
            self.append_stager_log(
                f"{result.get('device')} - {status} - {result.get('message')}"
            )
            if result.get("result"):
                tasks = self.option_selection.get_tasks()
                if tasks.get("push_firm"):
                    self.tracker_pushed_files.add("firm")
                if tasks.get("push_pers"):
                    self.tracker_pushed_files.add("pers")
        self._record_tracker_states_after_run(previous_buffers)
        self.tracker_capture_enabled = True
        self._refresh_tracker_csv_view(force=True)

    def clear_footer_results(self):
        self.footer_bar.clear_results()

    def start_footer_info_loop(self):
        self.reset_progress_bar()
        file_size = 0
        for task in self.option_selection.get_ordered_tasks():
            path = task["path"]
            if path and os.path.isfile(path):
                file_size += os.path.getsize(path)
        self.set_progress_bar_total(file_size * len(self.devices))
        self.footer_bar.start_update_info_loop()

    def interrupt_footer_info_loop(self):
        self.footer_bar.interrupt_info_loop()

    def set_progress_bar_total(self,total):
        self.progress_bar_object.set_total(total)

    def get_progress_bar_total(self):
        return self.progress_bar_object.get_total()
    
    def get_progress_bar_progress(self):
        '''returns string of current progress in format : {self.progress}/{self.total}'''
        return self.progress_bar_object.current_progress()

    def get_progress_bar_percentage(self):
        return self.progress_bar_object.current_progress_as_percentage()
    
    def reset_progress_bar(self):
        self.progress_bar_object.reset_all()

    def append_stager_log(self,message):
        logger.info(message)

    def append_keyboard_log(self,key_name,sent):
        if not hasattr(self, "keyboard_log_text"):
            return
        timestamp = time.strftime("%H:%M:%S")
        device_count = len(self.devices)
        if sent and device_count:
            feedback = f"{key_name} sent to {device_count} device(s)"
        elif sent:
            feedback = f"{key_name}: no connected devices"
        else:
            feedback = f"{key_name} (modifier; not sent)"
        self.after(
            0,
            lambda: (
                self.keyboard_feedback.set(feedback),
                self.keyboard_log_text.insert(
                    tk.END,
                    f"[{timestamp}] {feedback}\n",
                ),
                self.keyboard_log_text.see(tk.END),
            ),
        )

    def open_stager_log(self):
        if os.path.isfile(self.stager_log_path):
            os.startfile(self.stager_log_path)

    def clear_stager_log(self):
        for handler in logging.getLogger().handlers:
            if getattr(handler, "baseFilename", None) == os.path.abspath(
                self.stager_log_path
            ):
                stream = getattr(handler, "stream", None)
                if stream:
                    stream.flush()
                    stream.seek(0)
                    stream.truncate(0)
        self.stager_log_text.delete("1.0", tk.END)

    def _refresh_stager_log_view(self, force=False):
        if not hasattr(self, "stager_log_text"):
            return
        try:
            with open(
                self.stager_log_path,
                "r",
                encoding="utf-8",
                errors="replace",
            ) as log_file:
                text = log_file.read()
        except (FileNotFoundError, OSError):
            text = ""

        if not force and getattr(
            self,
            "_stager_log_view_text",
            None,
        ) == text:
            return
        self._stager_log_view_text = text
        self.stager_log_text.delete("1.0", tk.END)
        self.stager_log_text.insert("1.0", text)
        self.stager_log_text.see(tk.END)

    def _update_stager_log_loop(self):
        while getattr(self, "stager_log_running", False):
            self.after(0, self._refresh_stager_log_view)
            time.sleep(0.25)

    def _ensure_tracker_csv(self):
        with self.tracker_csv_lock:
            if (
                os.path.isfile(self.tracker_csv_path)
                and os.path.getsize(self.tracker_csv_path) > 0
            ):
                return
            with open(
                self.tracker_csv_path,
                "w",
                newline="",
                encoding="utf-8",
            ) as csv_file:
                csv.writer(csv_file).writerow(
                    [
                        "Date Time",
                        "IMEI",
                        "ICCID",
                        "Firmware",
                        "Personality",
                        "Server IP",
                        "Server Connection",
                        "GPRS",
                        "GPS",
                    ]
                )

    def _selected_file_name(self, file_type):
        if file_type not in self.tracker_pushed_files:
            return "N/A"
        path = self.option_selection.get_path(file_type)
        if not path:
            return "N/A"
        return os.path.basename(path)

    def _personality_server_ips(self):
        path = self.option_selection.get_path("pers")
        if not path or not os.path.isfile(path):
            return []
        return get_personality_server_ips(path)

    def _parse_tracker_state(self, text):
        imei_match = re.search(r"\bIMEI\s*[:：]?\s*(\d{15,17})", text, re.I)
        iccid_match = re.search(r"\bICCID\s*[:：]?\s*(\d{18,20})", text, re.I)
        server_match = re.search(
            r"\bSRVR\s*[:：]?\s*((?:\d{1,3}\.){3}\d{1,3})"
            r"(?:\s+(Connected|Not\s+Connected|Trying|Disabled))?",
            text,
            re.I,
        )
        gprs_match = re.search(
            r"\bGPRS\s*[:：]?\s*(Connected|Trying|Disabled|Not\s+Connected)",
            text,
            re.I,
        )
        gps_match = re.search(
            r"\bGPS(?:\s+Fix)?\s*[:：]?\s*(TRUE|FALSE)",
            text,
            re.I,
        )
        return {
            "imei": imei_match.group(1) if imei_match else "N/A",
            "iccid": iccid_match.group(1) if iccid_match else "N/A",
            "server_ip": server_match.group(1) if server_match else "N/A",
            "server_connection": (
                re.sub(r"\s+", " ", server_match.group(2).strip())
                if server_match and server_match.group(2)
                else "N/A"
            ),
            "gprs": (
                re.sub(r"\s+", " ", gprs_match.group(1).strip())
                if gprs_match
                else "N/A"
            ),
            "gps": gps_match.group(1).upper() if gps_match else "N/A",
        }

    def _record_tracker_state(self, text):
        state = self._parse_tracker_state(text)
        imei = state["imei"]
        if imei == "N/A":
            return

        row = [
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            imei,
            state["iccid"],
            self._selected_file_name("firm"),
            self._selected_file_name("pers"),
            state["server_ip"],
            state["server_connection"],
            state["gprs"],
            state["gps"],
        ]
        self._ensure_tracker_csv()
        with self.tracker_csv_lock:
            with open(
                self.tracker_csv_path,
                "r",
                newline="",
                encoding="utf-8",
            ) as csv_file:
                rows = list(csv.reader(csv_file))

            matching_rows = [
                index
                for index, existing_row in enumerate(rows[1:], start=1)
                if len(existing_row) > 1 and existing_row[1] == imei
            ]
            should_write = not matching_rows
            if matching_rows:
                current_index = matching_rows[-1]
                previous_row = rows[current_index]
                became_connected = any(
                    previous_row[column].strip().lower() != "connected"
                    and row[column].strip().lower() == "connected"
                    for column in (6, 7)
                    if len(previous_row) > column
                )
                became_true = (
                    len(previous_row) > 8
                    and previous_row[8].strip().upper() != "TRUE"
                    and row[8].strip().upper() == "TRUE"
                )
                sim_changed = (
                    len(previous_row) > 2
                    and previous_row[2] != row[2]
                )
                files_changed = (
                    len(previous_row) > 4
                    and previous_row[3:5] != row[3:5]
                )
                if (
                    became_connected
                    or became_true
                    or sim_changed
                    or files_changed
                ):
                    rows[current_index] = row
                    should_write = True

                if len(matching_rows) > 1:
                    rows = [
                        existing_row
                        for index, existing_row in enumerate(rows)
                        if index not in matching_rows[:-1]
                    ]
                    should_write = True
            else:
                rows.append(row)

            if should_write:
                with open(
                    self.tracker_csv_path,
                    "w",
                    newline="",
                    encoding="utf-8",
                ) as csv_file:
                    csv.writer(csv_file).writerows(rows)

    def _record_tracker_states_after_run(self, previous_buffers=None, timeout=5):
        previous_buffers = previous_buffers or {}
        pending_devices = list(self.devices)
        deadline = time.monotonic() + timeout
        while pending_devices and time.monotonic() < deadline:
            for device in pending_devices[:]:
                text = device.listener.get_buffer()
                is_new_output = (
                    text != previous_buffers.get(device.serial_port_name)
                )
                if (
                    is_new_output
                    and self._parse_tracker_state(text)["imei"] != "N/A"
                ):
                    self._record_tracker_state(text)
                    pending_devices.remove(device)
            if pending_devices:
                time.sleep(0.1)

        for device in pending_devices:
            logger.warning(
                "No IMEI found on the post-run screen for %s; tracker row not written",
                device.serial_port_name,
            )

    def _record_tracker_updates(self, displayed_buffers):
        for device in list(self.devices):
            text = device.listener.get_buffer()
            previous_text = displayed_buffers.get(device.serial_port_name)
            displayed_buffers[device.serial_port_name] = text
            if (
                self.tracker_capture_enabled
                and text != previous_text
                and self._parse_tracker_state(text)["imei"] != "N/A"
            ):
                self._record_tracker_state(text)

    def clear_tracker_logs(self):
        self.keyboard_log_text.delete("1.0", tk.END)
        self._ensure_tracker_csv()
        with self.tracker_csv_lock:
            with open(
                self.tracker_csv_path,
                "w",
                newline="",
                encoding="utf-8",
            ) as csv_file:
                csv.writer(csv_file).writerow(
                    [
                        "Date Time",
                        "IMEI",
                        "ICCID",
                        "Firmware",
                        "Personality",
                        "Server IP",
                        "Server Connection",
                        "GPRS",
                        "GPS",
                    ]
                )
        self._refresh_tracker_csv_view(force=True)

    def _refresh_tracker_csv_view(self, force=False):
        if not hasattr(self, "tracker_log_text"):
            return
        try:
            with open(self.tracker_csv_path, "r", newline="", encoding="utf-8") as csv_file:
                rows = list(csv.reader(csv_file))
        except (FileNotFoundError, OSError, csv.Error):
            rows = []

        lines = []
        for row in rows:
            lines.append(",".join(row))
        text = "\n".join(lines)
        if not force and getattr(self, "_tracker_csv_view_text", None) == text:
            return
        self._tracker_csv_view_text = text
        self.tracker_log_text.delete("1.0", tk.END)
        self.tracker_log_text.insert("1.0", text)
        self.tracker_log_text.see(tk.END)

    def _update_tracker_log_loop(self):
        displayed_buffers = {}
        while getattr(self, "tracker_log_running", False):
            self._record_tracker_updates(displayed_buffers)
            self.after(0, self._refresh_tracker_csv_view)
            time.sleep(0.25)

# funcs
    def create_threadpool(self,function,items:list) ->list:
        results = []
        with concurrent.futures.ThreadPoolExecutor() as executor:# parallelism 
            tasks = [executor.submit(function,item) for item in items]
            for x in concurrent.futures.as_completed(tasks):
                results.append(x.result())
        return results

    def clear_child_in_frame(self,*frames):
        for frame in frames:
            for widgets in frame.winfo_children():
                widgets.destroy()
        
    def resource_path(self,relative_path) -> str:
        """ Get absolute path to resource, works for dev and for PyInstaller """
        base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(base_path, relative_path)
    
    def onKeyPress(self,event):
        print(f'You pressed: {event.keysym}')

    def copy_on_double_click(self,event):
        try:
            field_value = event.widget.get(tk.SEL_FIRST, tk.SEL_LAST)
            self.clipboard_clear()  # clear clipboard contents
            self.clipboard_append(field_value)  # append new value to clipbaord
        except Exception:
            pass
    
    def is_connection_live(self,unit):
        return unit.serial_port_name,unit.is_alive()
    
    #used by menu bar
    def send_commands(self,commands):
        for device in self.devices:
            device.write_commands(commands)

    def send_keyboard_key(self,event):
        control = bool(event.state & 0x4)
        payload = None
        key_names = {
            "Escape": "ESC",
            "Control_L": "CTRL",
            "Control_R": "CTRL",
            "Shift_L": "SHIFT",
            "Shift_R": "SHIFT",
            "Alt_L": "ALT",
            "Alt_R": "ALT",
            "Return": "ENTER",
            "KP_Enter": "ENTER",
            "Tab": "TAB",
            "BackSpace": "BACKSPACE",
            "Delete": "DELETE",
            "space": "SPACE",
        }
        key_map = {
            "Escape": "\x1b",
            "Return": "\r",
            "KP_Enter": "\r",
            "Tab": "\t",
            "BackSpace": "\b",
            "Delete": "\x7f",
        }

        if event.keysym in key_names:
            key_name = key_names[event.keysym]
        elif event.char and event.char.isprintable():
            key_name = event.char.upper()
        else:
            key_name = event.keysym.upper()

        if event.keysym in key_map:
            payload = key_map[event.keysym]
        elif control and event.keysym.lower() in "abcdefghijklmnopqrstuvwxyz":
            payload = chr(ord(event.keysym.lower()) - ord("a") + 1)
        elif event.char:
            payload = event.char

        if control and event.keysym.lower() in "abcdefghijklmnopqrstuvwxyz":
            key_name = f"CTRL+{event.keysym.upper()}"

        if payload:
            threading.Thread(
                daemon=True,
                target=self.send_commands,
                args=([payload],),
            ).start()
        if key_name:
            self.append_keyboard_log(key_name, payload is not None)

    # kill everything on close
    def close_window(self):
        self.tracker_log_running = False
        self.stager_log_running = False
        for device in self.devices:
            try:
                device.listener.interrupt()
                device.disconnect()
            except Exception as e: print(e)
        if self.display_handler:
            self.display_handler.interrupt()
        self.info_interrupt = True
        self.devices.clear()
        self.destroy()
        logger.info(f'Safely closed')

    def swap_theme(self):
        if ctk.get_appearance_mode() == "Dark":
            ctk.set_appearance_mode("Light")
        else:
            ctk.set_appearance_mode("Dark")


if __name__ == "__main__":
    format = "%(asctime)s.%(msecs)04d - %(message)s"
    logging.basicConfig(format=format,level=logging.INFO,datefmt="%H:%M:%S")
    Beryllium()
