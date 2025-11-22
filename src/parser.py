"""
File: parser.py
Contributors: Austin Couch | Jack Schneider
Program Description:

Parser module for GPS NMEA data.

This handles the "dirty work" of reading raw NMEA sentences and converting them
into a clean, usable format. We filter for $GPRMC sentences because they contain
both speed and location data, which is exactly what we need for the KML visualization.

The big hurdle here is converting from NMEA's "Degrees Minutes" format to "Decimal Degrees"
format that Google Earth expects. The math is straightforward once you understand it.
"""


def dms_to_decimal(value, direction):
    """
    Converts NMEA dddmm.mmmm format to decimal degrees.
    
    Example: 4308.3063 N -> 43 + (08.3063 / 60) = 43.1384
    
    NMEA stores coordinates as: [degrees][minutes].[decimal minutes]
    We need to extract the degrees, get the decimal portion as minutes, then combine them.
    
    Args:
        value: Raw coordinate string in dddmm.mmmm format
        direction: Cardinal direction (N/S for latitude, E/W for longitude)
    
    Returns:
        Float representing decimal degrees (negative for S or W)
    """
    if not value or value == '':
        return 0.0
    
    # NMEA format is dddmm.mmmm - the decimal point is our anchor
    dot_index = value.find('.')
    
    # Minutes always occupy the 2 digits before the decimal point
    # Everything before those 2 digits is degrees
    degrees_len = dot_index - 2
    
    degrees = float(value[:degrees_len])
    minutes = float(value[degrees_len:])
    
    # Convert: decimal_degrees = degrees + (minutes / 60)
    decimal_degrees = degrees + (minutes / 60)
    
    # South and West are negative in the coordinate system
    if direction == 'S' or direction == 'W':
        decimal_degrees = -decimal_degrees
        
    return decimal_degrees


def parse_gps_log(filepath):
    """
    Reads a raw GPS log file and returns a clean list of data points.
    
    We filter for $GPRMC sentences because they're the "Recommended Minimum" sentences
    that contain speed and location information. Other sentence types exist (like $GPGGA)
    but they don't give us everything we need.
    
    We also validate that:
    - The sentence has enough fields (at least 10)
    - The status field is 'A' (Active/Valid), not 'V' (void/invalid)
    - All the numbers we're extracting are actually valid floats
    
    Args:
        filepath: Path to the GPS log file
    
    Returns:
        List of dictionaries, each containing latitude, longitude, speed (mph),
        heading (degrees), and timestamp from the GPS data
    """
    clean_data = []
    
    with open(filepath, 'r') as file:
        for line in file:
            parts = line.strip().split(',')
            
            # Validate the line has enough fields before we try to access indices
            if len(parts) < 10:
                continue
            
            # We only care about GPRMC sentences - they have speed and heading
            if parts[0] == '$GPRMC':
                # Status 'A' means Active/Valid data. 'V' means void/invalid.
                # Skip any lines with invalid data.
                if parts[2] != 'A':
                    continue
                
                try:
                    # Parse coordinates and convert from NMEA format to decimal degrees
                    # Index 3: Latitude value
                    # Index 4: Latitude direction (N/S)
                    # Index 5: Longitude value
                    # Index 6: Longitude direction (E/W)
                    
                    # Index 7 is Speed (in knots) - we'll convert to mph
                    # Index 8 is Track Angle (heading in degrees true north) - needed for turn detection
                    # Index 1 is Timestamp (UTC)
                    
                    speed_knots = float(parts[7]) if parts[7] else 0.0
                    track_angle = float(parts[8]) if parts[8] else 0.0
                    
                    point = {
                        'latitude': dms_to_decimal(parts[3], parts[4]),
                        'longitude': dms_to_decimal(parts[5], parts[6]),
                        'speed': speed_knots * 1.15078,  # Convert knots to mph (1 knot = 1.15078 mph)
                        'heading': track_angle,           # Track angle in degrees from true north
                        'timestamp': parts[1]             # UTC time from the GPS receiver
                    }
                    clean_data.append(point)
                    
                except ValueError:
                    # If we can't convert a number, just skip this line
                    # This can happen with malformed data or missing fields
                    continue
    
    return clean_data


def calculate_trip_duration(data_points):
    """
    Calculates the trip duration from start to finish.
    
    Uses the timestamp from the first moving point (speed > 0) and last moving point.
    
    Args:
        data_points: List of data point dictionaries
    
    Returns:
        Tuple of (start_time, end_time, duration_string)
    """
    if not data_points or len(data_points) < 2:
        return None, None, "No data"
    
    # Find first and last timestamps
    start_time = data_points[0]['timestamp']
    end_time = data_points[-1]['timestamp']
    
    # Parse times in format HHmmss.sss
    def parse_time(time_str):
        # Remove decimal portion if present
        time_str = time_str.split('.')[0] if '.' in time_str else time_str
        if len(time_str) >= 6:
            hours = int(time_str[0:2])
            minutes = int(time_str[2:4])
            seconds = int(time_str[4:6])
            return hours * 3600 + minutes * 60 + seconds
        return 0
    
    start_seconds = parse_time(start_time)
    end_seconds = parse_time(end_time)
    
    # Handle case where time wraps to next day
    duration_seconds = end_seconds - start_seconds
    if duration_seconds < 0:
        duration_seconds += 24 * 3600
    
    # Convert to hours, minutes, seconds
    hours = duration_seconds // 3600
    remaining = duration_seconds % 3600
    minutes = remaining // 60
    seconds = remaining % 60
    
    duration_str = f"{int(hours):02d}:{int(minutes):02d}:{int(seconds):02d}"
    
    return start_time, end_time, duration_str
