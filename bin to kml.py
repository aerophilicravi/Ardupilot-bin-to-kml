import os
import sys
import subprocess
import importlib.util

# --- CONFIGURATION ---
DOWNSAMPLE_RATE = 5 

# KML Colors are AABBGGRR (Alpha, Blue, Green, Red)
MODE_COLORS = {
    'AUTO': 'ff00ff00',       # Green
    'RTL': 'ff00ffff',        # Yellow
    'LOITER': 'ff0000ff',     # Red
    'ALT_HOLD': 'ffffffff',   # White
    'STABILIZE': 'ffff0000',  # Blue
}
DEFAULT_COLOR = 'ffff00ff'    # Pink for any other unlisted modes

# KML Color for Waypoint Path (Purple: Alpha=FF, Blue=80, Green=00, Red=80)
WAYPOINT_COLOR = 'ff800080'   

# ArduCopter mode number mapping
MODE_MAP = {
    0: 'STABILIZE', 1: 'ACRO', 2: 'ALT_HOLD', 3: 'AUTO', 
    4: 'GUIDED', 5: 'LOITER', 6: 'RTL', 7: 'CIRCLE', 
    9: 'LAND', 11: 'DRIFT', 14: 'SMART_RTL'
}

def install_dependencies():
    print("Checking for required dependencies...")
    if importlib.util.find_spec("pymavlink") is None:
        print("Required library 'pymavlink' not found. Installing now...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "pymavlink"])
            print("Successfully installed 'pymavlink'.\n")
        except subprocess.CalledProcessError as e:
            print(f"\n[Error] Failed to install 'pymavlink'. Error: {e}")
            input("Press Enter to exit...")
            sys.exit(1)
    else:
        print("Dependencies are satisfied.\n")

def convert_bin_to_kml(bin_filepath):
    from pymavlink import mavutil

    base_name = os.path.basename(bin_filepath)
    kml_filepath = os.path.splitext(bin_filepath)[0] + ".kml"
    
    print(f"Processing: {base_name}")
    
    try:
        mlog = mavutil.mavlink_connection(bin_filepath)
    except Exception as e:
        print(f"[Error] Failed to read {base_name}: {e}")
        return

    segments_by_mode = {}
    mission_waypoints = {}
    current_mode = 'UNKNOWN'
    current_segment_coords = []
    
    point_counter = 0
    locked_pos_type = None 
    home_alt = None 

    while True:
        try:
            # We now listen for 'CMD' to grab the mission waypoints
            m = mlog.recv_match(type=['GPS', 'POS', 'MODE', 'CMD'])
            if m is None:
                break
            
            msg_type = m.get_type()
            
            # --- Handle Flight Mode Changes ---
            if msg_type == 'MODE':
                mode_val = getattr(m, 'Mode', getattr(m, 'ModeNum', None))
                
                if isinstance(mode_val, int):
                    new_mode = MODE_MAP.get(mode_val, f"MODE_{mode_val}")
                else:
                    new_mode = str(mode_val).upper().replace(' ', '_')
                
                if new_mode != current_mode:
                    if len(current_segment_coords) > 0:
                        segments_by_mode.setdefault(current_mode, []).append(current_segment_coords)
                        current_segment_coords = [current_segment_coords[-1]]
                    current_mode = new_mode

            # --- Handle Planned Mission Waypoints ---
            elif msg_type == 'CMD':
                cnum = getattr(m, 'CNum', None)
                lat = getattr(m, 'Lat', None)
                lon = getattr(m, 'Lng', getattr(m, 'Lon', None))
                # Mission altitudes in ArduPilot are typically relative to home/ground by default
                alt = getattr(m, 'Alt', 0.0) 

                if cnum is not None and lat is not None and lon is not None:
                    # Fix ArduPilot coordinate scaling for commands
                    if abs(lat) > 180.0: lat = lat / 1e7
                    if abs(lon) > 180.0: lon = lon / 1e7
                    
                    if lat != 0.0 and lon != 0.0:
                        mission_waypoints[cnum] = f"{lon},{lat},{alt}"

            # --- Handle Live GPS/Position Locations ---
            elif msg_type in ['GPS', 'POS']:
                if locked_pos_type is None:
                    locked_pos_type = msg_type
                
                if msg_type != locked_pos_type:
                    continue

                lat = getattr(m, 'Lat', None)
                lon = getattr(m, 'Lng', getattr(m, 'Lon', None))
                alt = getattr(m, 'Alt', 0.0) 
                
                rel_alt = getattr(m, 'RelHomeAlt', getattr(m, 'RelAlt', None))
                
                if lat is not None and lon is not None:
                    if abs(lat) > 180.0: lat = lat / 1e7
                    if abs(lon) > 180.0: lon = lon / 1e7
                    
                    if lat != 0.0 and lon != 0.0:
                        if rel_alt is None:
                            if home_alt is None:
                                home_alt = alt
                            rel_alt = alt - home_alt

                        point_counter += 1
                        
                        if point_counter % DOWNSAMPLE_RATE == 0:
                            current_segment_coords.append(f"{lon},{lat},{rel_alt}")
                            
        except Exception:
            continue

    if len(current_segment_coords) > 0:
        segments_by_mode.setdefault(current_mode, []).append(current_segment_coords)

    if not segments_by_mode and not mission_waypoints:
        print(f"[Skipped] No valid flight or waypoint data found in {base_name}.")
        return

    # --- Build KML ---
    kml_content = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<kml xmlns="http://www.opengis.net/kml/2.2">',
        '  <Document>',
        f'    <name>{base_name} Analysis</name>'
    ]

    # 1. Add Mission Waypoints Folder (if any exist)
    if mission_waypoints:
        # Sort waypoints by Command Number to ensure the path connects in the right order
        sorted_wp_coords = [mission_waypoints[k] for k in sorted(mission_waypoints.keys())]
        wp_coords_str = ' '.join(sorted_wp_coords)
        poly_wp_color = f"40{WAYPOINT_COLOR[2:]}" # Transparent purple for extrusion curtain
        
        kml_content.extend([
            '    <Folder>',
            '      <name>Planned Mission Waypoints</name>',
            '      <Placemark>',
            '        <name>Waypoint Path</name>',
            '        <Style>',
            '          <LineStyle>',
            f'            <color>{WAYPOINT_COLOR}</color>',
            '            <width>5</width>',
            '          </LineStyle>',
            '          <PolyStyle>',
            f'            <color>{poly_wp_color}</color>',
            '          </PolyStyle>',
            '        </Style>',
            '        <LineString>',
            '          <extrude>1</extrude>',
            '          <tessellate>1</tessellate>',
            '          <altitudeMode>relativeToGround</altitudeMode>',
            '          <coordinates>',
            f'            {wp_coords_str}',
            '          </coordinates>',
            '        </LineString>',
            '      </Placemark>',
            '    </Folder>'
        ])

    # 2. Add Actual Flight Path Folders
    for mode, segments in segments_by_mode.items():
        if not segments: continue
        
        color = MODE_COLORS.get(mode, DEFAULT_COLOR)
        poly_color = f"40{color[2:]}" 

        kml_content.extend([
            '    <Folder>',
            f'      <name>Actual Flight: {mode}</name>'
        ])
        
        for idx, coords in enumerate(segments):
            if len(coords) < 2: 
                continue 
                
            coords_str = ' '.join(coords)
            kml_content.extend([
                '      <Placemark>',
                f'        <name>{mode} Segment {idx + 1}</name>',
                '        <Style>',
                '          <LineStyle>',
                f'            <color>{color}</color>',
                '            <width>4</width>',
                '          </LineStyle>',
                '          <PolyStyle>',
                f'            <color>{poly_color}</color>',
                '          </PolyStyle>',
                '        </Style>',
                '        <LineString>',
                '          <extrude>1</extrude>',
                '          <tessellate>1</tessellate>',
                '          <altitudeMode>relativeToGround</altitudeMode>',
                '          <coordinates>',
                f'            {coords_str}',
                '          </coordinates>',
                '        </LineString>',
                '      </Placemark>'
            ])
            
        kml_content.append('    </Folder>')
        
    kml_content.extend(['  </Document>', '</kml>\n'])

    try:
        with open(kml_filepath, 'w') as f:
            f.write('\n'.join(kml_content))
        print(f"[Success] Generated: {os.path.basename(kml_filepath)} (Included Waypoints & Flight Path)")
    except Exception as e:
        print(f"[Error] Could not write {kml_filepath}: {e}")

def main():
    print("=" * 50)
    print(" ArduPilot .bin to .kml Converter")
    print(" (Smoothed Paths, Relative Alt, Mission Waypoints)")
    print("=" * 50)
    
    install_dependencies()
    
    if getattr(sys, 'frozen', False):
        current_dir = os.path.dirname(sys.executable)
    else:
        current_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
        
    bin_files = [f for f in os.listdir(current_dir) if f.lower().endswith('.bin')]
    
    if not bin_files:
        print(f"No .bin files were found in: {current_dir}")
    else:
        print(f"Found {len(bin_files)} .bin file(s). Beginning conversion...\n")
        for bin_file in bin_files:
            full_path = os.path.join(current_dir, bin_file)
            convert_bin_to_kml(full_path)
    
    print("\n" + "=" * 50)
    input("Press Enter to exit...")

if __name__ == "__main__":
    main()