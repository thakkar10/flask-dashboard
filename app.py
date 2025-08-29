# Import Flask framework for creating web application
from flask import Flask, render_template, jsonify
# Import subprocess to run system commands
import subprocess
# Import json for handling JSON data
import json
# Import d atetime for timestamps
from datetime import datetime
# Import threading for running background tasks
import threading
# Import time for delays and timing
import time
# Import requests for making HTTP requests to check web app health
import requests
# Import docker for interacting with Docker containers
import docker
# Import our database module
from database import db

# Create a Flask application instance
# __name__ tells Flask where to look for templates, static files, etc.
app = Flask(__name__)

# Define the port number where our dashboard will run
PORT = 5051

# Create a Docker client to interact with Docker daemon
# from_env() automatically detects Docker settings from environment
DOCKER_CLIENT = docker.from_env()

# Define the services we want to monitor
# Each service has a name, port, and health check URL
SERVICES = {
    'web_app': {
        'name': 'my-web-app',        # Name of the Docker container
        'port': 8081,                # Port the web app runs on
        'health_check_url': 'http://localhost:8081'  # URL to check if app is healthy
    },
    'database': {
        'name': 'my-database',       # Name of the database container
        'port': 5433                 # Actual PostgreSQL port
    },
    'redis': {
        'name': 'my-redis',          # Name of the Redis container
        'port': 6380                 # Actual Redis port
    }
}

# Global variables to store data across different parts of the application
alerts = []        # List to store all generated alerts
system_state = {}  # Dictionary to store current system/container status

# Healing statistics
healing_stats = {
    'total_heals': 0,
    'successful_heals': 0,
    'failed_heals': 0,
    'last_heal_time': None
}

def check_docker_services():
    """
    Main monitoring function that checks Docker containers and web application health
    This function runs every 10 seconds in the background
    """
    # Use global variables so we can modify them from within this function
    global alerts, system_state

    web_app_health = 'unknown'
    response_time = 0
    
    try:
        # STEP 1: Get status of all running Docker containers
        # containers.list() returns a list of all containers (running, stopped, etc.)
        containers = DOCKER_CLIENT.containers.list()
        
        # Create a dictionary to store container information
        container_status = {}
        
        # Loop through each container and extract important information
        for container in containers:
            # Store container info in our dictionary using container name as key
            container_status[container.name] = {
                'status': container.status,  # 'running', 'stopped', 'exited', etc.
                'image': container.image.tags[0] if container.image.tags else 'unknown',  # Docker image name
                'ports': container.ports  # Port mappings (e.g., {'5000/tcp': [{'HostPort': '5000'}]})
            }
        
        # STEP 2: Check if our web application is responding
        web_app_health = 'unknown'  # Default status
        response_time = 0           # Default response time
        
        try:
            # Make an HTTP GET request to the health check URL
            # timeout=5 means wait max 5 seconds for response
            response = requests.get(SERVICES['web_app']['health_check_url'], timeout=5)
            
            # If we get a 200 status code, app is healthy; otherwise unhealthy
            web_app_health = 'healthy' if response.status_code == 200 else 'unhealthy'
            
            # Calculate how long the request took (in seconds)
            response_time = response.elapsed.total_seconds()
            
        except:
            # If the request fails (timeout, connection error, etc.), app is down
            web_app_health = 'down'
        
        # STEP 3: Update our global system state with all the information we collected
        system_state = {
            'containers': container_status,      # Status of all containers
            'web_app_health': web_app_health,    # Health of web application
            'response_time': response_time,      # How fast web app responds
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # When this check was done
        }
        
        # STEP 4: Generate alerts based on what we found
        new_alerts = []  # List to store any new alerts we generate
        
        # Check each service we're monitoring
        for service_name, service_config in SERVICES.items():
            container_name = service_config['name']  # Get the container name for this service
            
            # Check if this container exists in our container list
            if container_name in container_status:
                # If container exists but is not running, create a critical alert
                if container_status[container_name]['status'] != 'running':
                    new_alerts.append({
                        'type': 'critical',  # Critical alert type
                        'message': f'Container {container_name} is {container_status[container_name]["status"]}',
                        'service': service_name,  # Which service this alert is for
                        'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    })
            else:
                # If container doesn't exist at all, create a critical alert
                new_alerts.append({
                    'type': 'critical',
                    'message': f'Container {container_name} not found',
                    'service': service_name,
                    'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })
        
        # STEP 5: Check web application specific health issues
        if web_app_health == 'down':
            # If web app is completely down, create critical alert
            new_alerts.append({
                'type': 'critical',
                'message': 'Web application is down!',
                'service': 'web_app',
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        elif web_app_health == 'unhealthy':
            # If web app responds but with error status, create warning
            new_alerts.append({
                'type': 'warning',
                'message': 'Web application is unhealthy',
                'service': 'web_app',
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        
        # If web app is slow (takes more than 2 seconds), create warning
        if response_time > 2.0:
            new_alerts.append({
                'type': 'warning',
                'message': f'Slow response time: {response_time:.2f}s',
                'service': 'web_app',
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        
        # STEP 6: Add all new alerts to our global alerts list
        alerts.extend(new_alerts)
        
        # STEP 7: Keep only the last 50 alerts to prevent memory issues
        if len(alerts) > 50:
            alerts = alerts[-50:]  # Keep only the last 50 alerts
        
        # STEP 8: Save data to database
        save_monitoring_data(container_status, web_app_health, response_time, new_alerts)
        
        # STEP 9: Auto-heal containers that are down
        auto_heal_containers()
            
    except Exception as e:
        # If anything goes wrong in the monitoring process, print the error
        print(f"Error in Docker monitoring: {e}")

def save_monitoring_data(container_status, web_app_health, response_time, new_alerts):
    """
    Save monitoring data to the database
    This function stores all the monitoring information for later analysis
    """
    try:
        # Get system metrics
        system_metrics = get_system_metrics()
        
        # Count running containers
        running_containers = sum(1 for status in container_status.values() if status['status'] == 'running')
        
        # Save system metrics to database
        db.save_system_metrics({
            'cpu_percent': system_metrics.get('cpu_percent', 0),
            'memory_percent': system_metrics.get('memory_percent', 0),
            'disk_percent': system_metrics.get('disk_percent', 0),
            'container_count': running_containers,
            'alert_count': len(new_alerts)
        })
        
        # Save container status to database
        for container_name, status in container_status.items():
            db.save_container_status(
                container_name=container_name,
                status=status['status'],
                image=status.get('image', 'unknown')
            )
        
        # Save new alerts to database
        for alert in new_alerts:
            db.save_alert(
                alert_type=alert['type'],
                message=alert['message'],
                service=alert.get('service', 'unknown')
            )
            
    except Exception as e:
        print(f"Error saving monitoring data: {e}")

def auto_heal_containers():
    """
    Automatically restart containers that are down
    This is the core self-healing functionality
    """
    global healing_stats
    
    try:
        # Get all containers
        containers = DOCKER_CLIENT.containers.list(all=True)
        
        # Check each container and restart if needed
        for container in containers:
            # Only heal containers we're monitoring
            container_name = container.name
            if container_name in [service['name'] for service in SERVICES.values()]:
                
                # Check if container is not running
                if container.status != 'running':
                    try:
                        # Attempt to restart the container
                        container.restart()
                        
                        # Update healing statistics
                        healing_stats['total_heals'] += 1
                        healing_stats['successful_heals'] += 1
                        healing_stats['last_heal_time'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        
                        # Log the healing action
                        healing_message = f"Auto-healed: Container {container_name} was {container.status}, automatically restarted"
                        print(f"🔧 {healing_message}")
                        
                        # Add to alerts for dashboard display
                        alerts.append({
                            'type': 'info',
                            'message': healing_message,
                            'service': container_name,
                            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            'healing_action': True
                        })
                        
                    except Exception as e:
                        # Update failed healing statistics
                        healing_stats['total_heals'] += 1
                        healing_stats['failed_heals'] += 1
                        
                        # Log if healing failed
                        error_message = f"Auto-healing failed for {container_name}: {str(e)}"
                        print(f"❌ {error_message}")
                        
                        alerts.append({
                            'type': 'critical',
                            'message': error_message,
                            'service': container_name,
                            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        })
                        
    except Exception as e:
        print(f"Error in auto-healing: {e}")

def check_service_health(service_name, service_config):
    """
    Check the health of a specific service
    Returns detailed health information
    """
    try:
        container_name = service_config['name']
        health_info = {
            'name': service_name,
            'container_name': container_name,
            'status': 'unknown',
            'response_time': 0,
            'details': {},
            'last_check': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # Try to get container info
        try:
            container = DOCKER_CLIENT.containers.get(container_name)
            health_info['details']['container_status'] = container.status
            health_info['details']['container_id'] = container.id[:12]
            
            # Check if container is running
            if container.status == 'running':
                health_info['status'] = 'healthy'
                
                # For web services, check HTTP response
                if service_name == 'web_app':
                    start_time = time.time()
                    try:
                        response = requests.get(service_config['health_check_url'], timeout=5)
                        health_info['response_time'] = time.time() - start_time
                        
                        if response.status_code == 200:
                            health_info['status'] = 'healthy'
                            health_info['details']['http_status'] = response.status_code
                        else:
                            health_info['status'] = 'unhealthy'
                            health_info['details']['http_status'] = response.status_code
                            
                    except Exception as e:
                        health_info['status'] = 'unhealthy'
                        health_info['details']['error'] = str(e)
                
                # For database, check if port is accessible
                elif service_name == 'database':
                    try:
                        import socket
                        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        sock.settimeout(5)
                        result = sock.connect_ex(('localhost', service_config['port']))
                        sock.close()
                        
                        if result == 0:
                            health_info['status'] = 'healthy'
                            health_info['details']['port_status'] = 'open'
                        else:
                            health_info['status'] = 'unhealthy'
                            health_info['details']['port_status'] = 'closed'
                            
                    except Exception as e:
                        health_info['status'] = 'unhealthy'
                        health_info['details']['error'] = str(e)
                
                # For Redis, check if port is accessible
                elif service_name == 'redis':
                    try:
                        import socket
                        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        sock.settimeout(5)
                        result = sock.connect_ex(('localhost', service_config['port']))
                        sock.close()
                        
                        if result == 0:
                            health_info['status'] = 'healthy'
                            health_info['details']['port_status'] = 'open'
                        else:
                            health_info['status'] = 'unhealthy'
                            health_info['details']['port_status'] = 'closed'
                            
                    except Exception as e:
                        health_info['status'] = 'unhealthy'
                        health_info['details']['error'] = str(e)
                        
            else:
                health_info['status'] = 'unhealthy'
                health_info['details']['reason'] = f'Container is {container.status}'
                
        except Exception as e:
            health_info['status'] = 'unhealthy'
            health_info['details']['error'] = f'Container not found: {str(e)}'
        
        return health_info
        
    except Exception as e:
        return {
            'name': service_name,
            'status': 'error',
            'details': {'error': str(e)},
            'last_check': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

def get_system_metrics():
    """
    Get system-level metrics for health check
    """
    try:
        import psutil
        
        metrics = {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_percent': psutil.disk_usage('/').percent,
            'load_average': psutil.getloadavg(),
            'uptime': time.time() - psutil.boot_time()
        }
        
        return metrics
        
    except Exception as e:
        return {
            'error': str(e),
            'cpu_percent': 0,
            'memory_percent': 0,
            'disk_percent': 0
        }

def start_monitoring():
    """
    Function to start the background monitoring process
    This creates a separate thread that runs continuously in the background
    """
    def monitor_loop():
        """
        Inner function that runs in a loop forever
        This is what actually does the monitoring work
        """
        while True:  # Run forever (until the program stops)
            check_docker_services()  # Call our main monitoring function
            time.sleep(10)  # Wait 10 seconds before checking again
    
    # Create a new thread that will run the monitor_loop function
    # daemon=True means this thread will stop when the main program stops
    monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
    
    # Start the monitoring thread (this makes it begin running)
    monitor_thread.start()

def check_service_health(service_name, service_config):
    """
    Check the health of a specific serivce 
    Returns detailed health info
    """
    try:
        container_name = service_config['name']
        health_info = {'name': service_name,
            'container_name': container_name,
            'status': 'unknown',
            'response_time': 0,
            'details': {},
            'last_check': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        
        # Try to get container info
        try: 
            container = DOCKER_CLIENT.containers.get(container_name)
            health_info['details']['container_status'] = container.status
            health_info['details']['container_id'] = container.id[:12]

            # Check if container is running
            if container.status == 'running':
                health_info['status'] = 'healthy'

                # For web services, check HTTP response
                if service_name == 'web_app':
                    start_time = time.time()
                    try:
                        response = requests.get(service_config['health_check_url'], timeout=5)
                        health_info['response_time'] = time.time() - start_time

                        if response.status_code == 200:
                            health_info['status'] = 'healthy'
                            health_info['details']['http_status'] = response.status_code
                        else:
                            health_info['status'] = 'unhealthy'
                            health_info['details']['http_status'] = response.status_code
                            
                    except Exception as e:
                        health_info['status'] = 'unhealthy'
                        health_info['details']['error'] = str(e)
                
                # For database, check if port is accessible
                elif service_name == 'database':
                    try:
                        import socket
                        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        sock.settimeout(5)
                        result = sock.connect_ex(('localhost', service_config['port']))
                        sock.close()
                        
                        if result == 0:
                            health_info['status'] = 'healthy'
                            health_info['details']['port_status'] = 'open'
                        else:
                            health_info['status'] = 'unhealthy'
                            health_info['details']['port_status'] = 'closed'
                            
                    except Exception as e:
                        health_info['status'] = 'unhealthy'
                        health_info['details']['error'] = str(e)
                
                # For Redis, check if port is accessible
                elif service_name == 'redis':
                    try:
                        import socket
                        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        sock.settimeout(5)
                        result = sock.connect_ex(('localhost', service_config['port']))
                        sock.close()
                        
                        if result == 0:
                            health_info['status'] = 'healthy'
                            health_info['details']['port_status'] = 'open'
                        else:
                            health_info['status'] = 'unhealthy'
                            health_info['details']['port_status'] = 'closed'
                            
                    except Exception as e:
                        health_info['status'] = 'unhealthy'
                        health_info['details']['error'] = str(e)
                        
            else:
                health_info['status'] = 'unhealthy'
                health_info['details']['reason'] = f'Container is {container.status}'
                
        except Exception as e:
            health_info['status'] = 'unhealthy'
            health_info['details']['error'] = f'Container not found: {str(e)}'
        
        return health_info
        
    except Exception as e:
        return {
            'name': service_name,
            'status': 'error',
            'details': {'error': str(e)},
            'last_check': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }           

def get_system_metrics():
    """ 
    Get system-level metruics for health check
    """
    try:
        import psutil
        metrics = {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_percent': psutil.disk_usage('/').percent,
            'load_average': psutil.getloadavg(),
            'uptime': time.time() - psutil.boot_time()
        }

        return metrics
    
    except Exception as e:
        return { 
            'error': str(e),
            'cpu_percent': 0,
            'memory_percent': 0,
            'disk_percent': 0
        }


@app.route('/')
def home():
    """
    Main route for the dashboard homepage
    When someone visits http://localhost:5051/, this function runs
    """
    # Render the index.html template and send it to the browser
    return render_template('index.html')

@app.route('/status')
def status():
    """Simple status page to check if the dashboard is running"""
    return jsonify({
        'status': 'running',
        'message': 'Dashboard is working!',
        'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'version': '1.0.0'
    })

@app.route('/api/containers')
def get_containers():
    """
    API endpoint to get status of all Docker containers
    When called, returns JSON with list of all containers and their status
    """
    try:
        # Get list of all Docker containers (running, stopped, etc.)
        containers = DOCKER_CLIENT.containers.list()
        
        # Create a list to store container information
        container_list = []
        
        # Loop through each container and extract its information
        for container in containers:
            # Add container info to our list
            container_list.append({
                'name': container.name,  # Name of the container
                'status': container.status,  # Current status (running, stopped, etc.)
                'image': container.image.tags[0] if container.image.tags else 'unknown',  # Docker image name
                'ports': container.ports  # Port mappings
            })
        
        # Return JSON response with container information
        return jsonify({
            'containers': container_list,  # List of all containers
            'count': len(container_list),  # Total number of containers
            'status': 'success'  # Indicate the request was successful
        })
    except Exception as e:
        # If anything goes wrong, return error response
        return jsonify({"error": str(e), "status": "error"}), 500

@app.route('/api/restart/<container_name>')
def restart_container(container_name):
    """
    API endpoint to restart a specific Docker container
    <container_name> is a URL parameter - the name of the container to restart
    Example: /api/restart/my-web-app
    """
    try:
        # Get the container object by its name
        container = DOCKER_CLIENT.containers.get(container_name)
        
        # Restart the container (this is the actual healing action!)
        container.restart()
        
        # Return success message
        return jsonify({
            'message': f'Container {container_name} restarted successfully',
            'status': 'success'
        })
    except Exception as e:
        # If anything goes wrong (container not found, permission error, etc.)
        return jsonify({"error": str(e), "status": "error"}), 500

@app.route('/api/alerts')
def get_alerts():
    """
    API endpoint to get all current alerts
    Returns JSON with list of all alerts that have been generated
    """
    # Return JSON response with all alerts
    return jsonify({
        'alerts': alerts,  # List of all alerts
        'count': len(alerts),  # Total number of alerts
        'status': 'success'  # Indicate the request was successful
    })

@app.route('/api/system-state')
def get_system_state():
    """
    API endpoint to get current system state
    Returns JSON with real-time information about containers and web app health
    """
    # Return JSON response with current system state
    return jsonify({
        'system_state': system_state,  # Current status of all monitored services
        'status': 'success'  # Indicate the request was successful
    })

@app.route('/api/healing-stats')
def get_healing_stats():
    """Get healing statistics"""
    return jsonify({
        'healing_stats': healing_stats,
        'status': 'success'
    })

@app.route('/health')
def health_check():
    """
    Advanced health check endpoint for your monitoring system
    Returns detailed health status of all services
    """

    try:
        health_status = {
            'status': 'healthy',
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'services': {},
            'overall_health': 'healthy',
            'response_time': 0
        }
    
        # Check each service individually
        for service_name, service_config in SERVICES.items():
            service_health = check_service_health(service_name, service_config)
            health_status['services'][service_name] = service_health
            
            # If any service is unhealthy, overall health is unhealthy
            if service_health['status'] != 'healthy':
                health_status['overall_health'] = 'unhealthy'

        #add system metrics
        health_status['system_metrics'] = get_system_metrics()

        #determine HTTP status code
        status_code = 200 if health_status['overall_health'] == 'healthy' else 503

        return jsonify(health_status), status_code

    except Exception as e:
        return jsonify({
        'status': 'error',
            'message': str(e),
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }), 500
    
@app.route('/api/health-details')
def get_health_details():
    """Get detailed health info for all services"""
    try:
        health_details = {
           'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'services': {} 
        }

        for service_name, service_config in SERVICES.items():
            health_details['services'][service_name] = check_service_health(service_name, service_config)
        
        return jsonify(health_details)
    
    except Exception as e:
        return jsonify({"error": str(e), "status": "error"}), 500

@app.route('/api/database/stats')
def get_database_stats():
    """Get database statistics"""
    try:
        stats = db.get_database_stats()
        return jsonify({
            'database_stats': stats,
            'status': 'success'
        })
    except Exception as e:
        return jsonify({"error": str(e), "status": "error"}), 500

@app.route('/api/database/metrics')
def get_stored_metrics():
    """Get stored system metrics from database"""
    try:
        metrics = db.get_recent_metrics(hours=24)
        return jsonify({
            'metrics': metrics,
            'count': len(metrics),
            'status': 'success'
        })
    except Exception as e:
        return jsonify({"error": str(e), "status": "error"}), 500

@app.route('/api/database/alerts')
def get_stored_alerts():
    """Get stored alerts from database"""
    try:
        stored_alerts = db.get_recent_alerts(hours=24)
        return jsonify({
            'alerts': stored_alerts,
            'count': len(stored_alerts),
            'status': 'success'
        })
    except Exception as e:
        return jsonify({"error": str(e), "status": "error"}), 500

@app.route('/api/logs/<container_name>')
def get_container_logs(container_name):
    """Get logs for a specific container"""
    try:
        # Get the container
        container = DOCKER_CLIENT.containers.get(container_name)
        
        # Get the last 100 lines of logs
        logs = container.logs(tail=100, timestamps=True).decode('utf-8')
        
        return jsonify({
            'logs': logs,
            'container_name': container_name,
            'status': 'success'
        })
    except Exception as e:
        return jsonify({"error": str(e), "status": "error"}), 500


if __name__ == '__main__':
    """
    This block runs only when the script is executed directly (not imported)
    This is the entry point of our application
    """
    # Print startup messages to the console
    print(f"🚀 My Dashboard Starting...")
    print(f"📊 Dashboard will be available at: http://localhost:{PORT}")
    
    # Start the background monitoring thread before starting the web server
    # This ensures monitoring begins immediately
    start_monitoring()
    
    # Start the Flask web server
    # host='0.0.0.0' means accept connections from any IP address
    # port=PORT uses our defined port (5051)
    # debug=True enables debug mode (auto-reload on code changes, detailed error messages)
    app.run(host='0.0.0.0', port=PORT, debug=True) 