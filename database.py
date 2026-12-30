import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'neurogrid.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Telemetry Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            solar_v REAL, solar_i REAL, solar_p REAL,
            wind_v REAL, wind_i REAL, wind_p REAL,
            piezo_v REAL, piezo_i REAL, piezo_p REAL,
            thermal_v REAL, thermal_i REAL, thermal_p REAL,
            vibration_v REAL, vibration_i REAL, vibration_p REAL,
            rf_v REAL, rf_i REAL, rf_p REAL,
            battery_soc REAL, battery_soh REAL,
            supercap_v REAL, load_w REAL, efficiency REAL
        )
    ''')
    
    # 2. AI Decisions Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ai_decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            solar_dna REAL, wind_dna REAL, piezo_dna REAL,
            thermal_dna REAL, vibration_dna REAL, rf_dna REAL,
            selected_source TEXT, reasoning TEXT
        )
    ''')
    
    # 3. Predictions Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            target_time TEXT NOT NULL,
            predicted_solar REAL, predicted_wind REAL,
            predicted_piezo REAL, predicted_thermal REAL,
            predicted_vibration REAL, predicted_rf REAL
        )
    ''')
    
    # 4. Fault Alerts Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS fault_alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            component TEXT NOT NULL,
            fault_type TEXT NOT NULL,
            severity TEXT NOT NULL,
            action_taken TEXT NOT NULL,
            resolved INTEGER DEFAULT 0
        )
    ''')
    
    conn.commit()
    conn.close()

def log_telemetry(data):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO telemetry (
            timestamp, solar_v, solar_i, solar_p,
            wind_v, wind_i, wind_p,
            piezo_v, piezo_i, piezo_p,
            thermal_v, thermal_i, thermal_p,
            vibration_v, vibration_i, vibration_p,
            rf_v, rf_i, rf_p,
            battery_soc, battery_soh, supercap_v, load_w, efficiency
        ) VALUES (
            ?, ?, ?, ?,
            ?, ?, ?,
            ?, ?, ?,
            ?, ?, ?,
            ?, ?, ?,
            ?, ?, ?,
            ?, ?, ?, ?, ?
        )
    ''', (
        datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        data.get('solar_v', 0), data.get('solar_i', 0), data.get('solar_p', 0),
        data.get('wind_v', 0), data.get('wind_i', 0), data.get('wind_p', 0),
        data.get('piezo_v', 0), data.get('piezo_i', 0), data.get('piezo_p', 0),
        data.get('thermal_v', 0), data.get('thermal_i', 0), data.get('thermal_p', 0),
        data.get('vibration_v', 0), data.get('vibration_i', 0), data.get('vibration_p', 0),
        data.get('rf_v', 0), data.get('rf_i', 0), data.get('rf_p', 0),
        data.get('battery_soc', 0), data.get('battery_soh', 0),
        data.get('supercap_v', 0), data.get('load_w', 0), data.get('efficiency', 0)
    ))
    conn.commit()
    conn.close()

def log_ai_decision(dna, selected_source, reasoning):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO ai_decisions (
            timestamp, solar_dna, wind_dna, piezo_dna,
            thermal_dna, vibration_dna, rf_dna,
            selected_source, reasoning
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        dna.get('solar', 0), dna.get('wind', 0), dna.get('piezo', 0),
        dna.get('thermal', 0), dna.get('vibration', 0), dna.get('rf', 0),
        selected_source, reasoning
    ))
    conn.commit()
    conn.close()

def log_prediction(target_time, predictions):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO predictions (
            timestamp, target_time, predicted_solar, predicted_wind,
            predicted_piezo, predicted_thermal, predicted_vibration, predicted_rf
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        target_time,
        predictions.get('solar', 0), predictions.get('wind', 0),
        predictions.get('piezo', 0), predictions.get('thermal', 0),
        predictions.get('vibration', 0), predictions.get('rf', 0)
    ))
    conn.commit()
    conn.close()

def log_fault(component, fault_type, severity, action_taken, resolved=0):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO fault_alerts (
            timestamp, component, fault_type, severity, action_taken, resolved
        ) VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        component, fault_type, severity, action_taken, resolved
    ))
    conn.commit()
    conn.close()

def get_telemetry_history(limit=50):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM telemetry ORDER BY id DESC LIMIT ?', (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in reversed(rows)]

def get_ai_decisions_history(limit=10):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM ai_decisions ORDER BY id DESC LIMIT ?', (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_fault_alerts(limit=20):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM fault_alerts ORDER BY id DESC LIMIT ?', (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def clear_all_data():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM telemetry')
    cursor.execute('DELETE FROM ai_decisions')
    cursor.execute('DELETE FROM predictions')
    cursor.execute('DELETE FROM fault_alerts')
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    print("Database initialized successfully at:", DB_PATH)
