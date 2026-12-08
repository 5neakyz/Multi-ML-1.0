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

#my classes
from device import Device
from stager import Stager

from utils.pb_data import Pb_data

from gui.help_menu import HelpMenu
from gui.footer import Footer
from gui.option_selection import OptionSelection
from gui.connect_bar import ConnectBar
from gui.port_selection import PortSelection
from gui.display_devices import FixedDeviceDisplay, TabbedDeviceDisplay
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
        ctk.CTkButton(
            self.stager_logs_tab,
            text="Clear Stager Log",
            command=lambda: self.stager_log_text.delete("1.0", tk.END),
            width=140,
        ).pack(padx=5, pady=(0, 5), anchor="e")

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
        self.tracker_log_running = True
        threading.Thread(daemon=True, target=self._update_tracker_log_loop).start()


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
    def give_footer_results(self,results):
        self.footer_bar.display_results(results)
        for result in results:
            status = "PASS" if result.get("result") else "FAIL"
            self.append_stager_log(
                f"{result.get('device')} - {status} - {result.get('message')}"
            )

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
        if not hasattr(self, "stager_log_text"):
            return
        timestamp = time.strftime("%H:%M:%S")
        self.after(
            0,
            lambda: (
                self.stager_log_text.insert(
                    tk.END,
                    f"[{timestamp}] {message}\n",
                ),
                self.stager_log_text.see(tk.END),
            ),
        )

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

    def clear_tracker_logs(self):
        self.tracker_log_text.delete("1.0", tk.END)
        self.keyboard_log_text.delete("1.0", tk.END)

    def _update_tracker_log_loop(self):
        displayed_buffers = {}
        while getattr(self, "tracker_log_running", False):
            for device in list(self.devices):
                try:
                    serial_buffer = device.listener.get_buffer()
                except Exception:
                    continue
                if displayed_buffers.get(device.serial_port_name) == serial_buffer:
                    continue
                displayed_buffers[device.serial_port_name] = serial_buffer
                self.after(
                    0,
                    lambda name=device.serial_port_name, text=serial_buffer:
                        self._append_tracker_log(name, text),
                )
            time.sleep(0.25)

    def _append_tracker_log(self,device_name,text):
        if not hasattr(self, "tracker_log_text"):
            return
        self.tracker_log_text.delete("1.0", tk.END)
        for device in list(self.devices):
            try:
                buffer = device.listener.get_buffer()
            except Exception:
                buffer = ""
            self.tracker_log_text.insert(
                tk.END,
                f"{device.serial_port_name}\n{buffer}\n\n",
            )
        self.tracker_log_text.see(tk.END)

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
