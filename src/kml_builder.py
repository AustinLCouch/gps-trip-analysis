"""
File: kml_builder.py
Contributors: Austin Couch | Jack Schneider
Program Description:

KML builder module for generating Google Earth visualization files.

This module handles all the XML/KML formatting. It takes clean data from the parser
and generates valid KML output with visual markers for:
- The route itself (yellow line)
- Stops where we were stationary (red markers)
- Left turns where we changed heading significantly (yellow markers)

We use the Header / Body / Footer pattern to keep this clean and modular.
This module doesn't care where the data came from - it just generates visuals.
"""


def get_header(name="GPS Path"):
    """
    Returns the static KML header with style definitions.
    
    KML files are just XML with specific namespaces and structure.
    We define three styles upfront:
    - yellowLine: Used for drawing the route as a path
    - redStop: Used for marking stops (speed < 1 mph)
    - yellowTurn: Used for marking left turns (heading change -30 to -120 degrees)
    
    Args:
        name: The name that will appear in Google Earth for this document
    
    Returns:
        String containing the KML header and style definitions
    """
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>{name}</name>
    
    <Style id="yellowLine">
      <LineStyle>
        <color>7f00ffff</color>
        <width>4</width>
      </LineStyle>
    </Style>
    
    <Style id="redStop">
      <IconStyle>
        <color>ff0000ff</color>
        <scale>0.8</scale>
        <Icon>
          <href>http://maps.google.com/mapfiles/kml/paddle/stop.png</href>
        </Icon>
      </IconStyle>
    </Style>
    
    <Style id="yellowTurn">
      <IconStyle>
        <color>ff00ffff</color>
        <scale>0.8</scale>
        <Icon>
          <href>http://maps.google.com/mapfiles/kml/paddle/ylw-blank.png</href>
        </Icon>
      </IconStyle>
    </Style>
"""


def get_footer():
    """
    Returns the static KML footer.
    
    This closes all the XML tags we opened in get_header().
    
    Returns:
        String containing the KML footer
    """
    return """  </Document>
</kml>
"""


def generate_kml_body(data_points):
    """
    Generates the main KML body with the route and event markers.
    
    This function does the heavy lifting:
    1. Draws the route as a continuous yellow line connecting all points
    2. Scans through the data and marks stops (where speed < 1 mph)
    3. Detects left turns by comparing headings between consecutive points
       (only when moving faster than 5 mph to avoid noise)
    
    The left turn detection math handles compass wrap-around (e.g., 10° to 350°).
    We mark a left turn when the heading changes between -30° and -120°.
    
    Args:
        data_points: List of dictionaries from parser.parse_gps_log()
                    Each dict should have: latitude, longitude, speed, heading
    
    Returns:
        String containing all the KML body content (placemarks and linestring)
    """
    kml_body = ""
    
    # --- 1. Draw the Route as a continuous yellow line ---
    # This creates a LineString that connects all our data points in order
    kml_body += """
    <Placemark>
      <name>Route</name>
      <styleUrl>#yellowLine</styleUrl>
      <LineString>
        <extrude>1</extrude>
        <tessellate>1</tessellate>
        <altitudeMode>absolute</altitudeMode>
        <coordinates>
    """
    
    # Add each point's coordinates to the line
    # KML format for coordinates is: longitude,latitude,altitude
    # (Yes, longitude comes first - it's confusing, but that's the spec)
    for p in data_points:
        kml_body += f"{p['longitude']},{p['latitude']},10 \n"
    
    # Close the line string
    kml_body += """
        </coordinates>
      </LineString>
    </Placemark>
    """
    
    # --- 2. Detect stops and turns, add markers for each ---
    # We need to track the previous heading to detect changes
    previous_heading = None
    
    for i, p in enumerate(data_points):
        speed = p['speed']
        heading = p['heading']
        
        # A. Stop Detection
        # If we're moving slower than 1 mph, we're essentially stopped
        # Drop a red marker here
        if speed < 1.0:
            kml_body += f"""
            <Placemark>
              <name>Stop</name>
              <styleUrl>#redStop</styleUrl>
              <Point><coordinates>{p['longitude']},{p['latitude']},10</coordinates></Point>
            </Placemark>
            """
        
        # B. Left Turn Detection
        # Only check for turns if:
        # 1. We're moving (speed > 5 mph) - this filters out GPS noise when stopped
        # 2. We have a previous heading to compare against (not the first point)
        if speed > 5.0 and previous_heading is not None:
            # Calculate the difference in heading between this point and the last
            diff = heading - previous_heading
            
            # Handle compass wrap-around
            # Example: going from 10° to 350° is actually a -20° turn, not +340°
            # We need to normalize this to the -180 to +180 range
            if diff > 180:
                diff -= 360
            if diff < -180:
                diff += 360
            
            # A left turn is when heading decreases significantly
            # We define "significant" as between -30° and -120°
            # (If it's more than -120°, it might be a right turn being measured the wrong way,
            #  or some other weird maneuver)
            if -120 < diff < -30:
                kml_body += f"""
                <Placemark>
                  <name>Left Turn</name>
                  <styleUrl>#yellowTurn</styleUrl>
                  <Point><coordinates>{p['longitude']},{p['latitude']},10</coordinates></Point>
                </Placemark>
                """
        
        # Update our tracking variable for the next iteration
        previous_heading = heading
    
    return kml_body
