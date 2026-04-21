import csv
import json
import time
import requests
import sys
from datetime import datetime

def load_and_send_data(csv_file, server_url="http://flask-server:5000/api/packages"):
    """Read CSV and send packages to Flask server with timestamp delays"""
    
    packages = []
    
    # Read CSV file
    with open(csv_file, 'r') as file:
        reader = csv.DictReader(file)
        for row in reader:
            packages.append({
                'ip': row['ip address'],
                'latitude': float(row['Latitude']),
                'longitude': float(row['Longitude']),
                'timestamp': int(row['Timestamp']),
                'suspicious': int(float(row['suspicious']))
            })
    
    # Sort by timestamp
    packages.sort(key=lambda x: x['timestamp'])
    
    # Get base time (first timestamp)
    base_time = packages[0]['timestamp']
    current_time = time.time()
    base_real_time = current_time
    
    print(f"Starting to send {len(packages)} packages...")
    print(f"First timestamp: {datetime.fromtimestamp(base_time)}")
    
    for i, package in enumerate(packages):
        # Calculate delay based on timestamp difference
        expected_delay = package['timestamp'] - base_time
        elapsed = time.time() - base_real_time
        
        if elapsed < expected_delay:
            time.sleep(expected_delay - elapsed)
        
        # Send package to server
        try:
            response = requests.post(
                server_url,
                json=package,
                headers={'Content-Type': 'application/json'}
            )
            
            if response.status_code == 200:
                print(f"[{i+1}/{len(packages)}] Sent: {package['ip']} "
                      f"({package['latitude']}, {package['longitude']}) "
                      f"- Suspicious: {package['suspicious']}")
            else:
                print(f"Failed to send package {i+1}: {response.status_code}")
                
        except requests.exceptions.ConnectionError:
            print(f"Connection error. Is the Flask server running?")
            time.sleep(2)
        except Exception as e:
            print(f"Error sending package: {e}")
    
    print("All packages sent!")

if __name__ == "__main__":
    csv_file = "/data/ip_addresses.csv"
    if len(sys.argv) > 1:
        csv_file = sys.argv[1]
    
    load_and_send_data(csv_file)