from flask import Flask, render_template
from flask_socketio import SocketIO, emit
import math
import time
import ssl

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

is_tracking = False
start_time = None
total_distance = 0.0
last_lat = None
last_lon = None

def get_distance(lat1, lon1, lat2, lon2):
    R = 6371000  
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    return R * c

def get_time_elapsed():
    if start_time is None:
        return 0
    return time.time() - start_time

def get_avg_speed():
    elapsed = get_time_elapsed()
    if elapsed == 0:
        return 0
    return (total_distance / 1000) / (elapsed / 3600)

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('start')
def handle_start():
    global is_tracking, start_time, total_distance, last_lat, last_lon
    is_tracking = True
    start_time = time.time()
    total_distance = 0.0
    last_lat = None
    last_lon = None
    emit('status', 'Трекинг начат!')

@socketio.on('stop')
def handle_stop():
    global is_tracking
    is_tracking = False
    emit('status', 'Трекинг остановлен!')

@socketio.on('reset')
def handle_reset():
    global is_tracking, start_time, total_distance, last_lat, last_lon
    is_tracking = False
    start_time = None
    total_distance = 0.0
    last_lat = None
    last_lon = None
    emit('status', 'Данные сброшены!')

@socketio.on('location')
def handle_location(data):
    global total_distance, last_lat, last_lon
    
    if not is_tracking:
        return
    
    lat = data['lat']
    lon = data['lon']
    
    if last_lat is None:
        last_lat = lat
        last_lon = lon
    else:
        distance = get_distance(last_lat, last_lon, lat, lon)
        total_distance += distance
        
        last_lat = lat
        last_lon = lon
    
    emit('update', {
        'distance': round(total_distance / 1000, 2),
        'time': round(get_time_elapsed()),
        'avg_speed': round(get_avg_speed(), 2)
    })

@socketio.on('get_stats')
def handle_get_stats():
    emit('update', {
        'distance': round(total_distance / 1000, 2),
        'time': round(get_time_elapsed()),
        'avg_speed': round(get_avg_speed(), 2)
    })

if __name__ == '__main__':
    # Создаем SSL контекст для GPS
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain('cert.pem', 'key.pem')
    
    socketio.run(app, host='0.0.0.0', port=5003, debug=True, allow_unsafe_werkzeug=True, ssl_context=context)


