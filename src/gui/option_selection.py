import os
from tkinter import filedialog as fd

import customtkinter as ctk


class OptionSelection(ctk.CTkScrollableFrame):
    def __init__(self, parent, controller=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.parent = controller if controller is not None else parent
        self.pack(fill="both", expand=True)
        self.configure(border_width=1)
        self._scrollbar.configure(height=0)
        self.bind("<Enter>", self._bound_to_mousewheel)
        self.bind("<Leave>", self._unbound_from_mousewheel)

        self.rows = []
        self.custom_file_count = 0

        ctk.CTkLabel(self, text="Staging Files").pack(
            fill="x",
            padx=5,
            pady=(5, 2),
            anchor="w",
        )
        self.rows_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.rows_frame.pack(fill="x", expand=True, padx=2)

        for key, label in (
            ("push_cert", "Push Certificate"),
            ("push_firm", "Push Firmware"),
            ("push_pers", "Push Personality"),
            ("push_BLE", "Push BLE"),
        ):
            self._add_row(key, label, custom=False)

        self.add_custom_file_button = ctk.CTkButton(
            self,
            text="Add Custom File",
            command=self.add_custom_file,
            width=150,
        )
        self.add_custom_file_button.pack(anchor="w", padx=5, pady=5)

        maintenance_frame = ctk.CTkFrame(self)
        maintenance_frame.pack(fill="x", padx=5, pady=5)
        ctk.CTkLabel(maintenance_frame, text="Other Options (not available)").pack(
            anchor="w",
            padx=5,
            pady=(5, 2),
        )
        self.reset_ble = ctk.IntVar(value=0)
        self.clear_logs = ctk.IntVar(value=0)
        self.clear_log1 = ctk.IntVar(value=0)
        self.check_5 = ctk.CTkCheckBox(
            maintenance_frame,
            text="Reset Bluetooth",
            variable=self.reset_ble,
            state="disabled",
        )
        self.check_6 = ctk.CTkCheckBox(
            maintenance_frame,
            text="Clear logs 9HY",
            variable=self.clear_logs,
            state="disabled",
        )
        self.check_7 = ctk.CTkCheckBox(
            maintenance_frame,
            text="Clear logs 9IY",
            variable=self.clear_log1,
            state="disabled",
        )
        self.check_5.pack(anchor="w", padx=5, pady=2)
        self.check_6.pack(anchor="w", padx=5, pady=2)
        self.check_7.pack(anchor="w", padx=5, pady=2)

        self._refresh_rows()

    def _add_row(self, key, label, custom):
        row = {
            "key": key,
            "label": label,
            "custom": custom,
            "enabled": ctk.IntVar(value=0),
            "path": None,
            "path_text": ctk.StringVar(value="No file selected"),
        }
        row_frame = ctk.CTkFrame(self.rows_frame)
        row["frame"] = row_frame

        row["number_label"] = ctk.CTkLabel(row_frame, text="")
        row["number_label"].grid(row=0, column=0, padx=5, pady=5)

        row["checkbox"] = ctk.CTkCheckBox(
            row_frame,
            text=label,
            variable=row["enabled"],
            width=180,
        )
        row["checkbox"].grid(row=0, column=1, padx=5, pady=5, sticky="w")

        row["select_button"] = ctk.CTkButton(
            row_frame,
            text="Select File",
            width=100,
            command=lambda selected_row=row: self._select_file(selected_row),
        )
        row["select_button"].grid(row=0, column=2, padx=5, pady=5)

        row["path_label"] = ctk.CTkLabel(
            row_frame,
            textvariable=row["path_text"],
            anchor="w",
        )
        row["path_label"].grid(row=0, column=3, padx=5, pady=5, sticky="ew")

        ctk.CTkLabel(row_frame, text="Position").grid(
            row=0,
            column=4,
            padx=(5, 2),
            pady=5,
        )
        row["position_menu"] = ctk.CTkOptionMenu(
            row_frame,
            values=["1"],
            width=65,
            command=lambda position, selected_row=row: self._move_row(
                selected_row,
                int(position) - 1,
            ),
        )
        row["position_menu"].grid(row=0, column=5, padx=5, pady=5)

        row_frame.grid_columnconfigure(3, weight=1)
        self.rows.append(row)

    def _refresh_rows(self):
        positions = [str(index + 1) for index in range(len(self.rows))]
        for index, row in enumerate(self.rows):
            row["frame"].grid(row=index, column=0, padx=2, pady=2, sticky="ew")
            row["number_label"].configure(text=f"{index + 1}.")
            row["position_menu"].configure(values=positions)
            row["position_menu"].set(str(index + 1))
        self.rows_frame.grid_columnconfigure(0, weight=1)

    def _move_row(self, row, new_index):
        old_index = self.rows.index(row)
        new_index = max(0, min(new_index, len(self.rows) - 1))
        if old_index == new_index:
            return
        self.rows.pop(old_index)
        self.rows.insert(new_index, row)
        self._refresh_rows()

    def _select_file(self, row):
        path = fd.askopenfilename(parent=self.winfo_toplevel())
        if not path:
            return
        row["path"] = path
        row["path_text"].set(os.path.basename(path))

    def add_custom_file(self):
        self.custom_file_count += 1
        key = f"push_custom_{self.custom_file_count}"
        self._add_row(key, f"Custom File {self.custom_file_count}", custom=True)
        self._refresh_rows()

    def _bound_to_mousewheel(self, event):
        self.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbound_from_mousewheel(self, event):
        self.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event):
        if int(-1 * (event.delta / 120)) > 0:
            self._parent_canvas.yview("scroll", 20, "units")
        else:
            self._parent_canvas.yview("scroll", -20, "units")

    def get_path(self, file_type):
        key_by_type = {
            "cert": "push_cert",
            "firm": "push_firm",
            "pers": "push_pers",
            "ble": "push_BLE",
        }
        key = key_by_type[file_type]
        row = next(row for row in self.rows if row["key"] == key)
        return row["path"]

    def get_tasks(self):
        tasks = {
            row["key"]: row["enabled"].get()
            for row in self.rows
        }
        tasks.update(
            {
                "reset_ble": self.reset_ble.get(),
                "clear_logs_9HY": self.clear_logs.get(),
                "clear_logs_9IY": self.clear_log1.get(),
            }
        )
        return tasks

    def get_paths(self):
        return {
            row["key"]: row["path"]
            for row in self.rows
        }

    def get_ordered_tasks(self):
        return [
            {
                "key": row["key"],
                "label": row["label"],
                "path": row["path"],
            }
            for row in self.rows
            if row["enabled"].get()
        ]


if __name__ == "__main__":
    root = ctk.CTk()
    root.geometry("800x600")
    OptionSelection(parent=root)
    root.mainloop()
