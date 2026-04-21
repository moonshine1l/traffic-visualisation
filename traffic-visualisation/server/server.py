from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
import json
from collections import defaultdict
from datetime import datetime
import threading
import queue

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, cors_allowed_origins="*")

# Store packages for real-time updates
packages_queue = queue.Queue()
received_packages = []
location_stats = defaultdict(int)
suspicious_packages = []

@app.route('/')
def index():
    """Serve the main page with Three.js visualisation"""
    return render_template('index.html')

@app.route('/api/packages', methods=['POST'])
def receive_package():
    """Receive package from sender and broadcast to frontend"""
    try:
        package = request.get_json()
        
        # Add received timestamp
        package['received_at'] = datetime.now().timestamp()
        received_packages.append(package)
        
        # Update location statistics
        location_key = f"{package['latitude']:.1f},{package['longitude']:.1f}"
        location_stats[location_key] += 1
        
        # Track suspicious packages
        if package['suspicious'] == 1:
            suspicious_packages.append(package)
        
        # Broadcast to all connected clients via WebSocket
        socketio.emit('new_package', package)
        
        # Broadcast updated stats
        socketio.emit('stats_update', {
            'total': len(received_packages),
            'suspicious': len(suspicious_packages),
            'unique_locations': len(location_stats),
            'top_locations': get_top_locations(5)
        })
        
        return jsonify({'status': 'success'}), 200
        
    except Exception as e:
        print(f"Error processing package: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/packages', methods=['GET'])
def get_packages():
    """Get all received packages (for initial load)"""
    return jsonify({
        'packages': received_packages,
        'stats': {
            'total': len(received_packages),
            'suspicious': len(suspicious_packages),
            'unique_locations': len(location_stats),
            'top_locations': get_top_locations(5)
        }
    })

@app.route('/api/packages/recent', methods=['GET'])
def get_recent_packages():
    """Get recent packages (last 100)"""
    limit = int(request.args.get('limit', 100))
    recent = received_packages[-limit:] if received_packages else []
    return jsonify({'packages': recent})

def get_top_locations(n=5):
    """Get top N locations by package count"""
    sorted_locations = sorted(
        location_stats.items(), 
        key=lambda x: x[1], 
        reverse=True
    )[:n]
    
    result = []
    for loc_key, count in sorted_locations:
        lat, lon = loc_key.split(',')
        result.append({
            'latitude': float(lat),
            'longitude': float(lon),
            'count': count
        })
    return result

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    print(f"Client connected: {request.sid}")
    emit('connected', {'status': 'ok'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    print(f"Client disconnected: {request.sid}")

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)