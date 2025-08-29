# Simple database module for storing monitoring data
# Uses SQLite which is built into Python - no extra installation needed
import sqlite3
import json
from datetime import datetime

class MonitoringDatabase:
    """Simple database class for storing monitoring data"""
    
    def __init__(self, db_file='monitoring.db'):
        """Initialize database connection and create tables if they don't exist"""
        self.db_file = db_file
        self.init_database()
    
    def init_database(self):
        """Create the database tables if they don't exist"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        # Create table for storing system metrics
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                cpu_percent REAL,
                memory_percent REAL,
                disk_percent REAL,
                container_count INTEGER,
                alert_count INTEGER
            )
        ''')
        
        # Create table for storing alerts
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                alert_type TEXT NOT NULL,
                message TEXT NOT NULL,
                service TEXT,
                resolved INTEGER DEFAULT 0
            )
        ''')
        
        # Create table for storing container status
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS container_status (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                container_name TEXT NOT NULL,
                status TEXT NOT NULL,
                image TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
        print(f"✅ Database initialized: {self.db_file}")
    
    def save_system_metrics(self, metrics):
        """Save system metrics to database"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO system_metrics 
                (timestamp, cpu_percent, memory_percent, disk_percent, container_count, alert_count)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                metrics.get('cpu_percent', 0),
                metrics.get('memory_percent', 0),
                metrics.get('disk_percent', 0),
                metrics.get('container_count', 0),
                metrics.get('alert_count', 0)
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"❌ Error saving system metrics: {e}")
    
    def save_alert(self, alert_type, message, service=None):
        """Save an alert to the database"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO alerts (timestamp, alert_type, message, service)
                VALUES (?, ?, ?, ?)
            ''', (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                alert_type,
                message,
                service
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"❌ Error saving alert: {e}")
    
    def save_container_status(self, container_name, status, image=None):
        """Save container status to database"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO container_status (timestamp, container_name, status, image)
                VALUES (?, ?, ?, ?)
            ''', (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                container_name,
                status,
                image
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"❌ Error saving container status: {e}")
    
    def get_recent_metrics(self, hours=24):
        """Get system metrics from the last N hours"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM system_metrics 
                WHERE timestamp > datetime('now', '-{} hours')
                ORDER BY timestamp DESC
            '''.format(hours))
            
            results = cursor.fetchall()
            conn.close()
            
            # Convert to list of dictionaries
            metrics = []
            for row in results:
                metrics.append({
                    'id': row[0],
                    'timestamp': row[1],
                    'cpu_percent': row[2],
                    'memory_percent': row[3],
                    'disk_percent': row[4],
                    'container_count': row[5],
                    'alert_count': row[6]
                })
            
            return metrics
            
        except Exception as e:
            print(f"❌ Error getting recent metrics: {e}")
            return []
    
    def get_recent_alerts(self, hours=24):
        """Get alerts from the last N hours"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM alerts 
                WHERE timestamp > datetime('now', '-{} hours')
                ORDER BY timestamp DESC
            '''.format(hours))
            
            results = cursor.fetchall()
            conn.close()
            
            # Convert to list of dictionaries
            alerts = []
            for row in results:
                alerts.append({
                    'id': row[0],
                    'timestamp': row[1],
                    'alert_type': row[2],
                    'message': row[3],
                    'service': row[4],
                    'resolved': bool(row[5])
                })
            
            return alerts
            
        except Exception as e:
            print(f"❌ Error getting recent alerts: {e}")
            return []
    
    def get_database_stats(self):
        """Get basic statistics about the database"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            # Count records in each table
            cursor.execute('SELECT COUNT(*) FROM system_metrics')
            metrics_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM alerts')
            alerts_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM container_status')
            container_count = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'total_metrics_records': metrics_count,
                'total_alerts_records': alerts_count,
                'total_container_records': container_count,
                'database_file': self.db_file
            }
            
        except Exception as e:
            print(f"❌ Error getting database stats: {e}")
            return {}

# Create a global database instance
db = MonitoringDatabase()
