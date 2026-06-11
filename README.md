Here is the updated `README.md` documentation, complete with the new mission waypoint features, ready to be pasted directly into your GitHub repository.

---

# ArduPilot .bin to KML Converter

A standalone, zero-hassle Python script that converts ArduPilot DataFlash logs (`.bin`) into Google Earth `.kml` files. Designed for clear, 3D visualization of drone flights, this tool automatically extracts both your **planned mission waypoints** and your **actual flight path**, applying intelligent smoothing and color-coding for effortless post-flight analysis.

## ✨ Key Features

* **Planned vs. Actual Comparison:** Extracts saved mission commands (`CMD`) and draws your planned waypoint path in purple, allowing you to easily compare it against the actual route flown.
* **Flight Mode Splitting:** Automatically detects flight mode changes and categorizes the actual flight path into separate, toggleable `<Folder>` structures in Google Earth.
* **Color-Coded Paths:** Flight modes are instantly recognizable with pre-configured color mapping (e.g., Green for Auto, Yellow for RTL).
* **Intelligent Path Smoothing:** Locks onto a single telemetry stream (prioritizing smoothed EKF position data) to prevent jagged, "sawtooth" altitude bouncing caused by mixing raw GPS and barometer data.
* **Relative Altitude Mapping:** Maps both the waypoints and flight path relative to the ground (`<altitudeMode>relativeToGround</altitudeMode>`), preventing the 3D lines from floating too high or clipping under the terrain due to Google Earth elevation discrepancies.
* **Decluttered Visuals:** Downsamples flight data points to draw distinct vertical lines to the ground, rather than rendering a solid, unreadable "wall" of polygons.
* **Zero-Setup Execution:** Automatically checks for and installs the required `pymavlink` library via `pip`. Just drop the script in your log folder and run it.

---

## 🛠️ Prerequisites

* **Python 3.6 or higher** installed on your system.
* Ensure Python is added to your system's `PATH` variable (this is an option during the Python Windows installation).

---

## 🚀 How to Use

1. Download `bin_to_kml.py`.
2. Place the script into the exact same directory as your ArduPilot `.bin` log files.
3. Run the script:
* **Windows:** Double-click `bin_to_kml.py`.
* **Command Line:** Open your terminal in the folder and run `python bin_to_kml.py`.


4. The script will automatically detect all `.bin` files, convert them, and save the `.kml` outputs next to the originals.
5. Double-click the generated `.kml` files to view them in Google Earth.

---

## 🎨 Visual Legend & Color Mapping

The KML file splits your data into manageable folders. You can toggle the planned mission or specific flight modes on and off in the Google Earth "Places" sidebar.

### Planned Mission

| Element | Color Representation |
| --- | --- |
| **Waypoint Path** | 🟪 Purple |

### Actual Flight Path

| Flight Mode | Color Representation |
| --- | --- |
| **AUTO** | 🟩 Green |
| **RTL** | 🟨 Yellow |
| **LOITER** | 🟥 Red |
| **ALT_HOLD** | ⬜ White |
| **STABILIZE** | 🟦 Blue |
| **(Other Modes)** | 🟪 Pink |

---

## ⚙️ Advanced Configuration

If you want to tweak the visual output, open `bin_to_kml.py` in any text editor and modify the variables at the top of the file:

* **`DOWNSAMPLE_RATE`:** Controls how many vertical lines are drawn connecting the flight path to the ground.
* Default is `5` (draws a line roughly once per second on a typical 5Hz log).
* *Increase* this number (e.g., 10) for fewer lines; *decrease* it to `1` for maximum line density.


* **`MODE_COLORS` & `WAYPOINT_COLOR`:** KML uses an `AABBGGRR` (Alpha, Blue, Green, Red) hex format. You can edit these variables to change the color of specific modes, modify transparency, or add custom ArduPilot modes (like `GUIDED` or `ACRO`).

---

## 🛑 Troubleshooting

* **"pip is not recognized as an internal or external command"**
* Your Python installation is not in your system PATH. Reinstall Python and make sure to check the box that says "Add Python to PATH".


* **The path looks completely flat on the ground in Google Earth**
* Ensure 3D Terrain is enabled in Google Earth (`Tools` > `Options` > `3D View` > Check `Use 3D Imagery`).


* **No files were found**
* Make sure `bin_to_kml.py` is inside the exact same folder as your `.bin` files, not in a parent directory.


* **Missing Waypoint Path**
* If the purple waypoint path doesn't appear, your log may not contain saved `CMD` messages, or the mission was not written to the drone prior to the flight log being generated.
