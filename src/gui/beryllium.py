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
from gui.menu_bar import MenuBar
from gui.custom_menu_bar import CustomMenuBar
from gui.footer import Footer
from gui.option_selection import OptionSelection
from gui.connect_bar import ConnectBar
from gui.port_selection import PortSelection
from gui.display_devices import ScrollableDeviceDisplay, FixedDeviceDisplay
#247F4C

from utils.custom_menu import Menu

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
        #ctk.set_default_color_theme(self.resource_path("../themes/lavender.json"))
        ctk.set_default_color_theme(self.resource_path("../themes/beryllium.json"))
        ctk.set_default_color_theme(self.resource_path("../themes/marathon.json"))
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
 
# Menu Bar

        # self.menu_bar = MenuBar(self)
        # self.config(menu=self.menu_bar)

        self.menu_bar = CustomMenuBar(self)
        self.menu_bar.pack(side="top", fill="x")
# Footer Info Bar
        self.footer_bar = Footer(self)
        self.footer_bar.pack(fill="x",side="bottom")

# Main application tabs
        self.main_tabs = ctk.CTkTabview(self)
        self.main_tabs.pack(expand=True, fill="both")
        self.display_tab = self.main_tabs.add("Device Display")
        self.connection_tab = self.main_tabs.add("Connection & Options")

        self.connect_bar = ConnectBar(self.connection_tab, controller=self)
        self.port_selection = PortSelection(self.connection_tab, controller=self)
        self.port_selection.pack(fill="x", padx=1, pady=1)
        self.option_selection = OptionSelection(
            self.connection_tab,
            controller=self,
            height=100,
        )
        self.option_selection.pack(expand=True, fill="both")

        self.display_devices = FixedDeviceDisplay(self.display_tab, controller=self)
        self.display_devices.pack(expand=True, fill="both")
        self.mainloop()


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

    def clear_footer_results(self):
        self.footer_bar.clear_results()

    def start_footer_info_loop(self):
        self.reset_progress_bar()
        file_size = 0
        for file in self.get_option_selection_path().values():
            if file:
                file_size += os.stat(file).st_size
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

    # kill everything on close
    def close_window(self):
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
