# Simple Flask web app for monitoring
# This is a basic web application that your dashboard will monitor
from flask import Flask, jsonify
import time
import random

# Create Flask app
app = Flask(__name__)

# Simple counter to track requests
request_count = 0

@app.route('/')
def home():
    """Main homepage - returns a simple welcome message"""
    global request_count
    request_count += 1
    
    return jsonify({
        'message': 'Hello from Simple Web App!',
        'status': 'running',
        'requests_handled': request_count,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    })

@app.route('/health')
def health():
    """Health check endpoint - returns 200 OK if app is healthy"""
    return jsonify({
        'status': 'healthy',
        'message': 'Web app is running normally',
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    })

@app.route('/slow')
def slow_endpoint():
    """Simulates a slow endpoint for testing"""
    time.sleep(2)  # Wait 2 seconds to simulate slow response
    return jsonify({
        'message': 'This endpoint is intentionally slow',
        'response_time': '2+ seconds',
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    })

@app.route('/random-error')
def random_error():
    """Sometimes returns an error for testing"""
    if random.random() < 0.3:  # 30% chance of error
        return jsonify({
            'error': 'Random error occurred',
            'status': 'error'
        }), 500
    else:
        return jsonify({
            'message': 'No error this time',
            'status': 'success'
        })

@app.route('/api/data')
def get_data():
    """Returns some sample data"""
    return jsonify({
        'data': [
            {'id': 1, 'name': 'Item 1', 'value': random.randint(1, 100)},
            {'id': 2, 'name': 'Item 2', 'value': random.randint(1, 100)},
            {'id': 3, 'name': 'Item 3', 'value': random.randint(1, 100)}
        ],
        'total_requests': request_count,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    })

if __name__ == '__main__':
    print("🚀 Starting Simple Web App...")
    print("📊 App will be available at: http://localhost:8081")
    print("🔍 Health check at: http://localhost:8081/health")
    
    # Run the app on port 8081 (same as configured in dashboard)
    app.run(host='0.0.0.0', port=8081, debug=True)
