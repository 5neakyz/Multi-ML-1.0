# Multi-ML Source Guide

This directory contains the Python application source for the Multi-Stager desktop
utility. It discovers Windows serial ports, connects to supported ML units, displays
live device output, sends menu commands, and transfers firmware, certificates,
personalities, or BLE files with XMODEM.

## Running the Application

Run the application from the `src` directory so its relative imports and resource
paths resolve correctly:

```powershell
cd C:\Local-Code\Multi-ML-1.0\src
python -m pip install -r requirements.txt
python run_beryllium.py
```

The legacy Tkinter interface can be started with:

```powershell
python run_tungsten.py
```

The dependencies are:

- `customtkinter` for the Beryllium interface
- `pyserial` for COM-port discovery and serial communication
- `xmodem` for 1K XMODEM file transfers

Both interfaces are Windows-oriented and expect serial devices to communicate at
115200 baud.

## Directory Layout

```text
src/
├── run_beryllium.py       # Entry point for the modular CustomTkinter interface
├── run_tungsten.py        # Entry point for the legacy Tkinter interface
├── device.py              # Serial device operations and XMODEM transfers
├── listener.py            # Background serial output reader
├── serial_port_manager.py # Low-level pyserial connection lifecycle
├── stager.py              # Parallel staging workflow for connected devices
├── requirements.txt       # Python runtime dependencies
├── gui/                   # Desktop UI components
├── utils/                 # Shared UI and progress helpers
├── themes/                # CustomTkinter JSON color themes
└── assests/               # Icons, documentation, and the Forest Tk theme
```

## Application Entry Points

### `run_beryllium.py`

Starts `gui.beryllium.Beryllium`, the newer CustomTkinter application. This interface
provides tabs for device output and connection/options, a configurable port selector,
file-task controls, footer progress, and live serial text.

### `run_tungsten.py`

Starts `gui.tungsten_gui.TungstenGui`, an earlier Tkinter/ttk interface. It uses a
side port-selection panel and option controls instead of the newer tabbed layout.

## Core Runtime Modules

### `serial_port_manager.py`

`SerialPortManger` opens a named COM port with:

- baud rate: `115200`
- read timeout: `0.1` seconds
- write timeout: `0.2` seconds

It also owns the `pyserial` connection and provides `disconnect()`. The class name is
retained for compatibility even though it is misspelled as "Manger".

### `listener.py`

`Listener` runs a daemon thread that continuously reads bytes from a device. It:

- stores formatted text in an internal buffer
- clears the buffer after escape-sequence responses
- can pause and resume reads during file transfer
- can be interrupted during application shutdown

The listener removes common carriage-return, escape, tab, and screen-clear sequences
before decoding the received text with replacement characters for malformed UTF-8.

### `device.py`

`Device` inherits `SerialPortManger` and represents one connected unit. It:

- starts a `Listener` for serial output
- verifies that a unit responds with its menu
- sends menu key sequences one character at a time
- erases configuration
- pushes files through XMODEM 1K
- waits for firmware installation to complete
- reports the unit's final responsiveness

`push(path)` opens the unit's download menu, pauses the listener, sends the file, resumes
the listener, and checks for installation success. Its verification accepts known
response markers such as `Ctrl X`, `Hello`, or `Debug on PORTA`, and rejects responses
containing install failure or abort text.

### `stager.py`

`Stager` coordinates operations across a list of `Device` objects. It uses a thread pool
so devices are staged concurrently.

The Beryllium workflow supplies an ordered list of enabled file-transfer steps. Users
can change the order of the built-in tasks or add custom files; staging follows the
displayed order. Configuration is erased once, immediately before the first selected
firmware or personality step. Older callers that do not provide an explicit order
retain the legacy sequence.

Built-in task keys are:

- `push_cert`
- `push_firm`
- `push_pers`
- `push_BLE`

Custom file rows use generated `push_custom_*` keys. Each device returns a result
dictionary containing `device`, `result`, and `message`.

Reset and log-clear options exist in some UI code and menus, but the current `Stager`
workflow implements file and configuration operations rather than those extra maintenance
tasks.

## GUI Module Reference

### `gui/beryllium.py`

The `Beryllium` CustomTkinter application window. It constructs the footer, left-aligned
tab view, port selector, task selector, and device-display controls. The device view can
switch between a split-screen grid and one tab per connected device. The keyboard input
and quick device commands stay in the display tab's bottom control row.

### `gui/tungsten_gui.py`

The legacy `TungstenGui` Tkinter window. It provides a side bar for COM-port and
connection controls, staging checkboxes and file selectors, menu commands, a notebook
of live device text boxes, footer timing/progress values, and device-result colors.

### `gui/connect_bar.py`

Provides Beryllium's connection and Run controls. It creates `Device` objects for
selected ports, checks all connections in parallel, starts `Stager`, and forwards
results to the footer.

### `gui/port_selection.py`

Displays detected COM ports as checkboxes and reports selections back to the parent
window. It also refreshes the port list and has a disconnect-all action.

The current implementation temporarily adds `COM30` through `COM39` to make the layout
testable with simulated or absent hardware. Remove or replace that test block when
real-port-only behavior is required.

### `gui/option_selection.py`

Provides one numbered row per built-in file task, position selectors that reorder the
rows, and an Add Custom File action. Each custom row can be enabled, positioned, and
assigned a file. The component returns enabled steps in display order for `Stager`.

### `gui/display_devices.py`

Contains fixed, scrollable, and per-device tabbed text-display frames. `DisplayHandler`
creates one background polling thread per device and updates the matching text box when
that device's listener buffer changes.

### `gui/footer.py`

Displays elapsed time, byte progress, percentage progress, and per-device staging
results for Beryllium. Its update loop periodically reads progress from the shared
`Pb_data` instance.

### `gui/menu_bar.py` and `gui/custom_menu_bar.py`

Provide menu commands. Both expose unit menu navigation and maintenance sequences such
as erase configuration, erase reports, erase datastore, immediate reset, and factory
reset. `CustomMenuBar` is used by Beryllium; `MenuBar` is the older standard-Tk menu
implementation.

### `gui/help_menu.py`

Opens a top-level help window with the HTML help document in `assests/doc.html`.

## Utility Modules

### `utils/pb_data.py`

Stores staging progress and total byte count. It formats progress as `current/total`
and as a percentage.

### `utils/calc_sent_bytes.py`

Converts XMODEM packet activity into byte progress. XMODEM 1K packets contain padding
in the final packet, so this helper calculates the actual size of the final payload
instead of counting padding as transferred file data.

### `utils/custom_menu.py`

Small wrapper helpers for building CustomTkinter menu bars and buttons.

### `utils/get_resource_path.py`

Example/potential PyInstaller resource-path helper. It is not the primary implementation
used by the GUI entry points, which define their own `resource_path()` methods.

### `utils/example.py`

Standalone CustomTkinter menu demonstration code.

## Resources

### `assests/`

Contains application icons, images, HTML documentation, and the vendored Forest ttk
theme:

- `*.ico` and `*.png`: application branding and window icons
- `doc.html`: help content
- `Forest-ttk-theme-master/`: Tk theme TCL scripts and image assets

GUI resource lookup supports both source execution and PyInstaller builds: it uses
`sys._MEIPASS` when packaged and the module directory during normal execution.

### `themes/`

Contains CustomTkinter JSON theme definitions used by the Beryllium interface.
Available theme files include `beryllium.json`, `lavender.json`, `marathon.json`,
`metal.json`, `rime.json`, and a test theme.
