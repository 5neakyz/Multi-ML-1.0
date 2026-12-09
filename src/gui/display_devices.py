import tkinter as tk
from tkinter import ttk
from tkinter import filedialog as fd
import customtkinter as ctk
import re
import time
import logging
import os
import threading
import math
import ipaddress

logger = logging.getLogger(__name__)


def get_personality_server_ips(personality_path):
    if not personality_path or not os.path.isfile(personality_path):
        return []
    try:
        with open(personality_path, "rb") as personality_file:
            personality_text = personality_file.read().decode(
                "utf-8",
                errors="replace",
            )
    except OSError:
        return []

    ips = []
    for line in personality_text.splitlines():
        match = re.match(
            r"^\s*(?:HostIP|DVRHostIP)\s+([0-9]{1,3}(?:\.[0-9]{1,3}){3})\s*$",
            line,
            re.I,
        )
        if not match:
            continue
        candidate = match.group(1)
        try:
            ipaddress.IPv4Address(candidate)
        except ipaddress.AddressValueError:
            continue
        if candidate not in ips:
            ips.append(candidate)
    return ips

class FixedDeviceDisplay(ctk.CTkFrame):
    def __init__(self, parent, controller=None, **kwargs):
        '''
        This works best for 4 devices or less
        '''
        super().__init__(parent, **kwargs)
        self.parent = controller if controller is not None else parent
        self.configure(border_width=1)
        self.grid_columnconfigure((0,1),minsize=200,weight=1)
        self.grid_rowconfigure(0,minsize=200,weight=1)


    def populate_display_frame(self):
        self.clear_child_in_frame(self)
        if self.parent.display_handler:
            self.parent.display_handler.interrupt()
        if not self.parent.devices:
            self.parent.display_handler = None
            ctk.CTkLabel(self, text="Connect to devices to view their output").grid(
                row=0,
                column=0,
                columnspan=2,
                padx=10,
                pady=10,
                sticky="nsew",
            )
            return
        text_boxes = []

        for device in self.parent.devices:
            text_box = ctk.CTkTextbox(self,border_width=1,height=self.winfo_height()/2)
            text_box._x_scrollbar.configure(height=1)
            #text_box.pack(expand=True,fill="both")
            text_boxes.append(text_box)

        # auto populate grid with each device
        col = 0
        row = 0
        cols = []
        rows = []
        for box in text_boxes:
            cols.append(col)
            rows.append(row)
            box.grid(column=col,row=row,padx=1,pady=1,sticky="NESW")
            col += 1
            if col > 1:
                col = 0
                row += 1

        self.grid_columnconfigure(list(set(cols)),minsize=200,weight=1)
        self.grid_rowconfigure(list(set(rows)),minsize=200,weight=1)

        self.parent.display_handler = DisplayHandler(
            text_boxes,
            self.parent.devices,
            controller=self.parent,
        )
        self.parent.display_handler.start_handler()

    def clear_child_in_frame(self,*frames):
        for frame in frames:
            for widgets in frame.winfo_children():
                widgets.destroy()    


class TabbedDeviceDisplay(ctk.CTkFrame):
    def __init__(self, parent, controller=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.parent = controller if controller is not None else parent
        self.configure(border_width=1)

    def populate_display_frame(self):
        if self.parent.display_handler:
            self.parent.display_handler.interrupt()
        for widget in self.winfo_children():
            widget.destroy()

        if not self.parent.devices:
            self.parent.display_handler = None
            ctk.CTkLabel(self, text="Connect to devices to view their output").pack(
                expand=True,
                padx=10,
                pady=10,
            )
            return

        notebook = ctk.CTkTabview(
            self,
            anchor="w",
            border_width=0,
        )
        notebook.pack(fill="both", expand=True)
        text_boxes = []

        for device in self.parent.devices:
            device_tab = notebook.add(device.serial_port_name)
            text_box = ctk.CTkTextbox(device_tab, border_width=1)
            text_box.pack(fill="both", expand=True, padx=2, pady=2)
            text_boxes.append(text_box)

        self.parent.display_handler = DisplayHandler(
            text_boxes,
            self.parent.devices,
            controller=self.parent,
        )
        self.parent.display_handler.start_handler()


class ScrollableDeviceDisplay(ctk.CTkScrollableFrame):
    def __init__(self, parent, controller=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.parent = controller if controller is not None else parent
        self.configure(border_width=1)
        # bug in custom tkinter that scroll bar is 200 by defualt
        self._scrollbar.configure(height=1)
        #scroll wheel
        # self.bind('<Enter>', self._bound_to_mousewheel)
        # self.bind('<Leave>', self._unbound_to_mousewheel)
        self._parent_canvas.bind('<Enter>', self._bound_to_mousewheel)
        self._parent_canvas.bind('<Leave>', self._unbound_to_mousewheel)
        self.grid_columnconfigure((0,1),minsize=200,weight=1)
        self.grid_rowconfigure(0,minsize=200,weight=1)


    def populate_display_frame(self):
        self.clear_child_in_frame(self)
        if self.parent.display_handler:
            self.parent.display_handler.interrupt()
        text_boxes = []

        for device in self.parent.devices:
            text_box = ctk.CTkTextbox(self,border_width=1,height=400)
            text_box._x_scrollbar.configure(height=1)
            #text_box.pack(expand=True,fill="both")
            text_boxes.append(text_box)

        # auto populate grid with each device
        col = 0
        row = 0
        cols = []
        rows = []
        for box in text_boxes:
            print(f'col:{col} row:{row}')
            cols.append(col)
            rows.append(row)
            box.grid(column=col,row=row,padx=1,pady=1,sticky="NESW")
            col += 1
            if col > 1:
                col = 0
                row += 1

        self.grid_columnconfigure(list(set(cols)),minsize=200,weight=1)
        self.grid_rowconfigure(list(set(rows)),minsize=200,weight=1)
        
        self.parent.display_handler = DisplayHandler(
            text_boxes,
            self.parent.devices,
            controller=self.parent,
        )
        self.parent.display_handler.start_handler()

    def clear_child_in_frame(self,*frames):
        for frame in frames:
            for widgets in frame.winfo_children():
                widgets.destroy()    

    def _bound_to_mousewheel(self, event):
        print("BOUND MAIN")
        self.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbound_to_mousewheel(self, event):
        print("UNBOUND MAIN")
        self.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event):
        if int(-1*(event.delta/120)) > 0: # +1 scroll up
            self._parent_canvas.yview("scroll",50, "units")
        else:
            self._parent_canvas.yview("scroll",-50, "units")


class DisplayHandler():
    def __init__(self,labels,devices,controller=None):
        logger.info(f'Creating Handler')

        self.labels = labels
        self.devices = devices
        self.controller = controller

        self.is_running = False
        self.needs_interrupt = False 

    def start_handler(self):
        self.is_running = True
        logger.info(f'Starting Handler')
        for device in self.devices:
            i = self.devices.index(device)
            label = self.labels[i]
            threading.Thread(target=self.handler, args=(label,device)).start()

    def interrupt(self):
        logger.info(f'Interrupting Handler')
        self.needs_interrupt = True

    def handler(self,text_box,device):
        logger.info(f'{device.serial_port_name}: Thread Started')
        tempbuffer = ""
        while self.is_running and not self.needs_interrupt:
            serialPortBuffer = device.listener.get_buffer()
            if serialPortBuffer != tempbuffer:
                text_box.delete('1.0',tk.END)
                text_box.insert(tk.INSERT, device.serial_port_name)
                text_box.insert(tk.INSERT, serialPortBuffer)
                self._apply_production_colours(
                    text_box,
                    serialPortBuffer,
                    len(device.serial_port_name),
                )
                tempbuffer = serialPortBuffer
            time.sleep(0.1)

    def _apply_production_colours(self, text_box, text, text_offset=0):
        if not re.search(
            r"(Production\s+Test\s+Screen|FW\s+Version|SRVR|GPRS|GPS\s+Fix)",
            text,
            re.I,
        ):
            return

        text_box.tag_config("pass", foreground="#2ecc71")
        text_box.tag_config("fail", foreground="#ff4d4d")
        text_box.tag_config("warning", foreground="#f1c40f")
        text_box.tag_config("disabled", foreground="#95a5a6")

        def tag_found_match(match, tag, group=0):
            start = match.start(group)
            end = match.end(group)
            start_index = text_box.index(
                f"1.0 + {text_offset + start} chars"
            )
            end_index = text_box.index(
                f"1.0 + {text_offset + end} chars"
            )
            text_box.tag_add(tag, start_index, end_index)

        def tag_match(pattern, tag, group=0):
            match = re.search(pattern, text, re.I)
            if match:
                tag_found_match(match, tag, group)

        firmware_path = None
        personality_path = None
        tasks = {}
        if self.controller:
            firmware_path = self.controller.option_selection.get_path("firm")
            personality_path = self.controller.option_selection.get_path("pers")
            tasks = self.controller.option_selection.get_tasks()

        fw_match = re.search(
            r"FW\s+Version\s*:?\s*([0-9]+(?:\.[0-9]+)+)",
            text,
            re.I,
        )
        if fw_match and tasks.get("push_firm"):
            expected_version = None
            if firmware_path:
                filename_match = re.search(
                    r"(?<!\d)(\d+(?:\.\d+){2,})(?!\d)",
                    os.path.basename(firmware_path),
                )
                if filename_match:
                    expected_version = filename_match.group(1)
            fw_version = fw_match.group(1)
            tag_match(
                r"FW\s+Version\s*:?\s*(" + re.escape(fw_version) + r")",
                "pass" if expected_version == fw_version else "fail",
                1,
            )

        server_match = re.search(
            r"\bSRVR\s*[:：]?\s*((?:\d{1,3}\.){3}\d{1,3})"
            r"(?:\s+(Connected|Not\s+Connected|Trying|Disabled))?",
            text,
            re.I,
        )
        if server_match and tasks.get("push_pers"):
            expected_ips = get_personality_server_ips(personality_path)
            server_ip = server_match.group(1)
            tag_match(
                re.escape(server_ip),
                "pass" if server_ip in expected_ips else "fail",
                0,
            )
            connection = server_match.group(2)
            if connection:
                tag_match(
                    re.escape(connection),
                    "pass" if connection.lower() == "connected" else "fail",
                    0,
                )

        gprs_match = re.search(
            r"\bGPRS\s*[:：]?\s*(Connected|Trying|Disabled|Not\s+Connected)",
            text,
            re.I,
        )
        if gprs_match:
            gprs = gprs_match.group(1).lower()
            gprs_tag = "pass" if gprs == "connected" else (
                "warning" if gprs == "trying" else "disabled"
            )
            tag_found_match(gprs_match, gprs_tag, 1)

        gps_match = re.search(
            r"\bGPS(?:\s+Fix)?\s*[:：]?\s*(TRUE|FALSE)",
            text,
            re.I,
        )
        if gps_match:
            gps_tag = "pass" if gps_match.group(1).lower() == "true" else "fail"
            tag_match(re.escape(gps_match.group(1)), gps_tag, 0)
if __name__ == "__main__":
    root = ctk.CTk()
    root.geometry(f"{500}x{200}")
    ScrollableDeviceDisplay(parent=root)
    root.mainloop()