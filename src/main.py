"""
File: main.py
Contributors: Austin Couch | Jack Schneider
Program Description:

Main entry point for the GPS to KML conversion pipeline.

This file orchestrates the entire process:
1. Parse raw GPS NMEA data from a text file
2. Generate KML visualization output
3. Write the result to a file for viewing in Google Earth

The modular separation here is intentional - we keep parser.py and kml_builder.py
independent so different team members can work on them without breaking each other's code.
"""

import os
import sys

# Add the parent directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(__file__))

from parser import parse_gps_log, calculate_trip_duration
from kml_builder import get_header, get_footer, generate_kml_body


# Configuration
# Adjust this path to point to any GPS log file in the data/ directory
INPUT_FILE = "../data/2025_09_08__Home_to_RIT.txt"
OUTPUT_FILE = "output_route.kml"


def main():
    """
    Main orchestration function.
    
    This is the glue that proves our architecture works:
    - Parser handles the data extraction
    - KML Builder handles the visualization
    - Main just ties them together
    """
    
    print(f"Processing {INPUT_FILE}...")
    
    # Step 1: Parse the raw GPS data
    # This returns a clean list of data points with lat, lon, speed, heading, timestamp
    gps_data = parse_gps_log(INPUT_FILE)
    print(f"Parsed {len(gps_data)} valid data points.")
    
    # Sanity check - make sure we actually got data
    if not gps_data:
        print("Error: No data found. Check file path or format.")
        return
    
    # Step 1b: Calculate and print trip duration
    start_time, end_time, duration = calculate_trip_duration(gps_data)
    print(f"Trip duration: {duration}")
    
    # Step 2: Generate KML output
    # We write everything to a file using the Header/Body/Footer pattern
    with open(OUTPUT_FILE, "w") as f:
        # Write the KML header and style definitions
        f.write(get_header("GPS Trip"))
        
        # Generate and write the main content (route line + markers)
        body_content = generate_kml_body(gps_data)
        f.write(body_content)
        
        # Write the KML footer to close all tags
        f.write(get_footer())
    
    print(f"Success! KML saved to {OUTPUT_FILE}")
    print("You can now open this file in Google Earth to visualize your route.")


if __name__ == "__main__":
    main()
