# Self-Healing Infrastructure Dashboard

A simple monitoring dashboard that tracks Docker containers and automatically restarts them when they go down. Perfect for learning about system monitoring and automation!

## What This Project Does

- **Monitors Docker Containers** - Tracks the status of your running containers
- **Self-Healing** - Automatically restarts containers that stop working
- **Real-time Charts** - Shows CPU, memory, and disk usage over time
- **Health Checks** - Monitors web applications and services
- **Database Storage** - Saves monitoring data for later analysis
- **Beautiful UI** - Modern dashboard with easy-to-use interface

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Start the Simple Web App (Optional)
This creates a test application for your dashboard to monitor:
```bash
python simple_web_app.py
```
This will start a web app on `http://localhost:8081`

### 3. Start Your Dashboard
```bash
python app.py
```
Your dashboard will be available at `http://localhost:5051`

## How to Use

### Dashboard Features

1. **Overview Tab** - See system metrics and quick actions
2. **Containers Tab** - View all Docker containers and their status
3. **Health Checks Tab** - Monitor service health and performance
4. **Alerts Tab** - View system alerts and warnings
5. **System Logs Tab** - See real-time activity logs
6. **Database Tab** - View stored monitoring data

### Testing the Self-Healing

1. Start a test container:
```bash
docker run -d --name my-web-app -p 8081:80 nginx
```

2. Stop the container to test healing:
```bash
docker stop my-web-app
```

3. Watch your dashboard automatically restart it!

### API Endpoints

- `GET /` - Main dashboard
- `GET /status` - Check if dashboard is running
- `GET /health` - Advanced health check
- `GET /api/containers` - Get container status
- `GET /api/alerts` - Get current alerts
- `GET /api/logs/<container_name>` - Get container logs
- `GET /api/database/stats` - Get database statistics

## Project Structure

```
my_dashboard/
├── app.py              # Main dashboard application
├── simple_web_app.py   # Test web app to monitor
├── database.py         # Database operations
├── requirements.txt    # Python dependencies
├── templates/
│   └── index.html     # Dashboard UI
├── monitoring.db       # SQLite database (created automatically)
└── README.md          # This file
```

## Learning Concepts

This project teaches you about:

- **Flask Web Development** - Building web applications
- **Docker Integration** - Working with containers
- **Database Design** - Storing and retrieving data
- **Real-time Monitoring** - Tracking system health
- **API Development** - Creating REST endpoints
- **Frontend Development** - HTML, CSS, JavaScript
- **System Administration** - Monitoring and automation

## Troubleshooting

### Common Issues

1. **"Docker not found"** - Make sure Docker is installed and running
2. **"Port already in use"** - Change the port in `app.py` (line 18)
3. **"Module not found"** - Run `pip install -r requirements.txt`

### Getting Help

- Check the console output for error messages
- Visit `http://localhost:5051/status` to see if the dashboard is running
- Look at the logs in the "System Logs" tab

## Next Steps

Once you're comfortable with this project, you could:

1. Add more containers to monitor
2. Create custom health checks
3. Add email notifications
4. Deploy to a cloud service
5. Add user authentication
6. Create mobile-friendly interface

## Requirements

- Python 3.7+
- Docker (for container monitoring)
- Basic understanding of Python and web development

---

**Note**: This is a learning project. For production use, you'd want to add security features, error handling, and more robust monitoring capabilities.

