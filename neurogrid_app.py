from flask import Flask, jsonify, request, render_template
import threading
import time
import random
import numpy as np
from datetime import datetime
import os

import database
from ai_engine import EnergyDNAEngine, EnergyPredictionModule, RLControllerDQN, SwarmNegotiator, DigitalTwin, fuse_energy_sources

app = Flask(__name__, template_folder='templates', static_folder='static')

# Initialize database
database.init_db()

# Thread lock for thread-safe state sharing
state_lock = threading.Lock()

# Global System State
system_state = {
    'env_state': {
        'hour': 12,
        'temp': 28.0,
        'ldr': 80.0,
        'wind_speed': 6.5,
        'vibration': 1.2,
        'rf_noise': 0.8
    },
    'load_w': 3.5,
    'fault_status': {
        'solar': False,
        'solar_dust': False,
        'wind': False,
        'piezo': False,
        'thermal': False,
        'vibration': False,
        'rf': False,
        'battery_degrade': False,
        'supercap_degrade': False
    },
    # Telemetry measurements
    'solar_v': 0.0, 'solar_i': 0.0, 'solar_p': 0.0,
    'wind_v': 0.0, 'wind_i': 0.0, 'wind_p': 0.0,
    'piezo_v': 0.0, 'piezo_i': 0.0, 'piezo_p': 0.0,
    'thermal_v': 0.0, 'thermal_i': 0.0, 'thermal_p': 0.0,
    'vibration_v': 0.0, 'vibration_i': 0.0, 'vibration_p': 0.0,
    'rf_v': 0.0, 'rf_i': 0.0, 'rf_p': 0.0,
    'battery_soc': 55.0,
    'battery_soh': 98.2,
    'battery_temp': 29.5,
    'charging_cycles': 34,
    'supercap_v': 3.2,
    'efficiency': 88.5,
    'total_harvested_p': 0.0,
    
    # AI Engine Data
    'selected_source': 'solar',
    'reasoning': 'Solar selected as primary source due to high DNA ranking and availability.',
    'dna_profiles': {},
    'rl_action': 0,
    'rl_reward': 0.0,
    'predictions_1h': {},
    'predictions_24h': {},
    'charging_strategy': 'Trickle charging from solar',
    
    # Digital Twin predictions
    'twin_predictions': [],
    
    # Swarm states
    'swarm_nodes': {},
    'swarm_trades': [],
    
    'fault_alerts': [],
    'step_counter': 0,
    'self_healing_status': 'Monitoring system health... No faults detected.'
}

# Instantiate AI objects
dna_engine = EnergyDNAEngine()
predictor = EnergyPredictionModule()
rl_controller = RLControllerDQN()
swarm = SwarmNegotiator()
twin = DigitalTwin()

def run_simulation_loop():
    global system_state
    
    # Pre-populate DNA with default profiles
    system_state['dna_profiles'] = dna_engine.calculate_dna(system_state['fault_status'])
    
    while True:
        with state_lock:
            # 1. Update Environment state
            env = system_state['env_state']
            env['hour'] = (env['hour'] + 1) % 24
            
            # Simulate diurnal light changes
            if 6 <= env['hour'] <= 18:
                # Sine wave peaking at 12 PM
                env['ldr'] = min(100.0, round(100.0 * np.sin((env['hour'] - 6) * np.pi / 12), 1))
            else:
                env['ldr'] = 0.0
                
            # Random fluctuations in wind, temperature, vibration, and RF noise
            env['temp'] = round(max(15.0, min(45.0, env['temp'] + np.random.normal(0, 0.2))), 1)
            env['wind_speed'] = round(max(0.0, min(20.0, env['wind_speed'] + np.random.normal(0, 0.4))), 2)
            env['vibration'] = round(max(0.0, min(5.0, env['vibration'] + np.random.normal(0, 0.15))), 2)
            env['rf_noise'] = round(max(0.1, min(2.0, env['rf_noise'] + np.random.normal(0, 0.05))), 2)
            
            # 2. Simulate raw physical power harvesting (Watts)
            faults = system_state['fault_status']
            
            # Solar
            if faults['solar']:
                solar_p = 0.0
            else:
                # 6W peak solar under optimal conditions
                solar_p = (env['ldr'] / 100.0) * 6.0
                if faults['solar_dust']:
                    solar_p *= 0.35  # Degradation from dust
            system_state['solar_p'] = round(solar_p, 3)
            system_state['solar_v'] = round(18.0 if solar_p > 0 else 0.0, 1) # Solar panel rating: 18V nominal
            system_state['solar_i'] = round((solar_p / 18.0) * 1000, 1) if solar_p > 0 else 0.0 # in mA
            
            # Wind (Mini turbine, rating 8W)
            if faults['wind']:
                wind_p = 0.0
            else:
                wind_p = 0.05 * (env['wind_speed'] ** 1.8)
            system_state['wind_p'] = round(wind_p, 3)
            system_state['wind_v'] = round(12.0 if wind_p > 0 else 0.0, 1) # 12V nominal
            system_state['wind_i'] = round((wind_p / 12.0) * 1000, 1) if wind_p > 0 else 0.0 # mA
            
            # Piezoelectric (Vibration impulses, rating 1.5W)
            if faults['piezo']:
                piezo_p = 0.0
            else:
                piezo_p = env['vibration'] * 0.22 + abs(np.random.normal(0, 0.02))
            system_state['piezo_p'] = round(piezo_p, 3)
            system_state['piezo_v'] = round(5.0 if piezo_p > 0 else 0.0, 1)
            system_state['piezo_i'] = round((piezo_p / 5.0) * 1000, 1) if piezo_p > 0 else 0.0
            
            # Thermoelectric Generator (TEG, rating 3W)
            # Operates on temp gradient between hot plate (simulated at 65C) and ambient temp
            if faults['thermal']:
                thermal_p = 0.0
            else:
                temp_diff = max(0.0, 65.0 - env['temp'])
                thermal_p = temp_diff * 0.06
            system_state['thermal_p'] = round(thermal_p, 3)
            system_state['thermal_v'] = round(3.3 if thermal_p > 0 else 0.0, 1)
            system_state['thermal_i'] = round((thermal_p / 3.3) * 1000, 1) if thermal_p > 0 else 0.0
            
            # Vibration Module (Electromagnetic harvester, rating 4W)
            if faults['vibration']:
                vib_p = 0.0
            else:
                vib_p = env['vibration'] * 0.7
            system_state['vibration_p'] = round(vib_p, 3)
            system_state['vibration_v'] = round(5.0 if vib_p > 0 else 0.0, 1)
            system_state['vibration_i'] = round((vib_p / 5.0) * 1000, 1) if vib_p > 0 else 0.0
            
            # RF Harvester
            if faults['rf']:
                rf_p = 0.0
            else:
                rf_p = env['rf_noise'] * 0.4
            system_state['rf_p'] = round(rf_p, 3)
            system_state['rf_v'] = round(1.8 if rf_p > 0 else 0.0, 1)
            system_state['rf_i'] = round((rf_p / 1.8) * 1000, 1) if rf_p > 0 else 0.0
            
            # Powers dictionary for updates
            raw_powers = {
                'solar': solar_p,
                'wind': wind_p,
                'piezo': piezo_p,
                'thermal': thermal_p,
                'vibration': vib_p,
                'rf': rf_p
            }
            system_state['total_harvested_p'] = round(sum(raw_powers.values()), 3)
            
            # 3. Dynamic DNA calculations
            dna_engine.update(raw_powers, faults)
            dna_profiles = dna_engine.calculate_dna(faults)
            system_state['dna_profiles'] = dna_profiles
            
            # 4. Energy Fusion Matrix
            contributions, fusion_reasoning = fuse_energy_sources(
                dna_profiles, raw_powers, faults, system_state['load_w']
            )
            system_state['reasoning'] = fusion_reasoning
            # Determine primary selected source
            if contributions:
                system_state['selected_source'] = max(contributions, key=contributions.get)
            else:
                system_state['selected_source'] = 'battery'
                
            # 5. Reinforcement Learning Action Selection
            rl_state = {
                'battery_soc': system_state['battery_soc'],
                'availability': system_state['total_harvested_p'],
                'load': system_state['load_w']
            }
            
            action = rl_controller.select_action(rl_state)
            system_state['rl_action'] = action
            
            # Smart Converter efficiency based on RL action
            # Action 0: Normal (88% efficiency)
            # Action 1: Supercap optimization (85% efficiency)
            # Action 2: Direct load supply bypass (93% efficiency)
            # Action 3: Eco mode (90% efficiency)
            base_eff = {0: 88.0, 1: 85.0, 2: 93.0, 3: 90.0}[action]
            system_state['efficiency'] = round(base_eff - (10.0 if faults['battery_degrade'] else 0.0), 1)
            
            net_power_in = system_state['total_harvested_p'] * (system_state['efficiency'] / 100.0)
            net_load = system_state['load_w']
            if action == 3:
                net_load *= 0.5 # Eco mode sheds 50% load
                
            load_met = net_power_in >= net_load
            
            # Calculate RL Reward
            is_fault = any(faults.values())
            reward = rl_controller.get_reward(action, system_state['efficiency'], system_state['battery_soc'], load_met, is_fault)
            system_state['rl_reward'] = reward
            
            # Next state simulation for RL learning
            next_soc = system_state['battery_soc']
            net_delta = net_power_in - net_load
            
            # Hybrid storage switching logic
            # If load demands a huge transient current (represented as load > 5W), draw from supercapacitor
            if net_load > 5.0 and system_state['supercap_v'] > 1.5 and not faults['supercap_degrade']:
                # Supercapacitor discharges to feed load
                system_state['supercap_v'] = max(0.5, round(system_state['supercap_v'] - 0.4, 2))
                next_soc = system_state['battery_soc'] # Save battery from high stress
            else:
                # Standard battery behavior
                # Charging/discharging SOC logic
                soc_delta = (net_delta / 12.0) * 100.0  # Assumes a small 12Wh battery
                next_soc = max(0.0, min(100.0, system_state['battery_soc'] + soc_delta))
                
                # Supercapacitor charges using surplus energy if available
                if net_delta > 0 and system_state['supercap_v'] < 5.0 and not faults['supercap_degrade']:
                    system_state['supercap_v'] = min(5.0, round(system_state['supercap_v'] + 0.15, 2))
                    
            next_state = {
                'battery_soc': next_soc,
                'availability': system_state['total_harvested_p'],
                'load': net_load
            }
            rl_controller.learn(rl_state, action, reward, next_state)
            
            # Update physical variables
            system_state['battery_soc'] = round(next_soc, 2)
            
            # Battery SOH decay logic
            soh_decay = 0.001
            if system_state['battery_soc'] < 10 or system_state['battery_soc'] > 95:
                soh_decay *= 5.0 # Accelerated degradation
            if faults['battery_degrade']:
                soh_decay *= 25.0
            system_state['battery_soh'] = round(max(40.0, system_state['battery_soh'] - soh_decay), 3)
            
            # Battery temperature
            system_state['battery_temp'] = round(env['temp'] + (1.5 * abs(net_delta)), 1)
            
            # Charging cycle counts (heuristic increment)
            if net_delta > 0 and system_state['battery_soc'] > 95.0 and random.random() < 0.05:
                system_state['charging_cycles'] += 1
                
            # 6. Digital Twin Fault Detection & Self-Healing
            detected = twin.detect_faults(raw_powers, env, faults)
            healing_actions = []
            
            if detected:
                system_state['self_healing_status'] = "Self-Healing Active: Anomaly detected! "
                for f in detected:
                    comp = f['component']
                    # Log fault alert to database if not logged already
                    # Simulating automatic isolation and redirection
                    if not faults[comp]:
                        # Temporarily auto-isolate component in hardware
                        faults[comp] = True
                        database.log_fault(
                            component=comp,
                            fault_type=f['fault_type'],
                            severity=f['severity'],
                            action_taken=f"Automatic isolation. Redirection of charge flow to active nodes."
                        )
                    healing_actions.append(f"Isolating {comp.upper()}. Updating Energy DNA profile to 0.")
                    # Force DNA score to 0
                    dna_profiles[comp]['score'] = 0.0
                
                system_state['self_healing_status'] += " -> ".join(healing_actions)
            else:
                system_state['self_healing_status'] = "Monitoring system health... All active nodes healthy."
                
            # 7. Predict failures
            system_state['twin_predictions'] = twin.predict_failures(
                system_state['battery_soh'],
                system_state['charging_cycles'],
                system_state['step_counter']
            )
            
            # 8. AI Predictions
            system_state['predictions_1h'] = predictor.predict(env, lookahead_hours=1)
            system_state['predictions_24h'] = predictor.predict(env, lookahead_hours=24)
            system_state['charging_strategy'] = predictor.get_charging_strategy(
                system_state['predictions_1h'], system_state['battery_soc']
            )
            
            # Log periodic predictions to SQLite database
            if system_state['step_counter'] % 10 == 0:
                database.log_prediction(
                    target_time=(datetime.now() + timedelta(hours=1)).strftime('%H:%M'),
                    predictions=system_state['predictions_1h']
                )
                
            # 9. Update Swarm nodes
            swarm.update_swarm(system_state['step_counter'])
            system_state['swarm_nodes'] = swarm.nodes
            system_state['swarm_trades'] = swarm.transaction_history
            
            # 10. Database Logging (every cycle)
            telemetry_data = {
                'solar_v': system_state['solar_v'], 'solar_i': system_state['solar_i'], 'solar_p': system_state['solar_p'],
                'wind_v': system_state['wind_v'], 'wind_i': system_state['wind_i'], 'wind_p': system_state['wind_p'],
                'piezo_v': system_state['piezo_v'], 'piezo_i': system_state['piezo_i'], 'piezo_p': system_state['piezo_p'],
                'thermal_v': system_state['thermal_v'], 'thermal_i': system_state['thermal_i'], 'thermal_p': system_state['thermal_p'],
                'vibration_v': system_state['vibration_v'], 'vibration_i': system_state['vibration_i'], 'vibration_p': system_state['vibration_p'],
                'rf_v': system_state['rf_v'], 'rf_i': system_state['rf_i'], 'rf_p': system_state['rf_p'],
                'battery_soc': system_state['battery_soc'], 'battery_soh': system_state['battery_soh'],
                'supercap_v': system_state['supercap_v'], 'load_w': system_state['load_w'], 'efficiency': system_state['efficiency']
            }
            database.log_telemetry(telemetry_data)
            
            # Log AI Decision
            dna_scores = {s: info['score'] for s, info in dna_profiles.items()}
            database.log_ai_decision(
                dna_scores, system_state['selected_source'], system_state['reasoning']
            )
            
            system_state['step_counter'] += 1
            
        time.sleep(2.0) # Ticks every 2 seconds for high-frequency dashboard responsiveness

# Start simulation thread
sim_thread = threading.Thread(target=run_simulation_loop, daemon=True)
sim_thread.start()

# Flask HTTP API Endpoints

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/telemetry', methods=['GET'])
def get_telemetry():
    with state_lock:
        state_copy = dict(system_state)
        # Fetch current fault alerts
        state_copy['fault_alerts'] = database.get_fault_alerts(limit=10)
    return jsonify(state_copy)

@app.route('/api/predictions', methods=['GET'])
def get_predictions():
    with state_lock:
        res = {
            'predictions_1h': system_state['predictions_1h'],
            'predictions_24h': system_state['predictions_24h'],
            'charging_strategy': system_state['charging_strategy']
        }
    return jsonify(res)

@app.route('/api/control', methods=['POST'])
def update_control():
    data = request.json
    with state_lock:
        if 'env_state' in data:
            for k, v in data['env_state'].items():
                if k in system_state['env_state']:
                    system_state['env_state'][k] = float(v)
        if 'load_w' in data:
            system_state['load_w'] = float(data['load_w'])
        if 'faults' in data:
            for k, v in data['faults'].items():
                if k in system_state['fault_status']:
                    system_state['fault_status'][k] = bool(v)
                    # If manually fixed, log it
                    if not v:
                        database.log_fault(
                            component=k,
                            fault_type="Manual Component Repair / Resolution",
                            severity="Info",
                            action_taken="Hardware component back online. Restarting DNA profiling.",
                            resolved=1
                        )
    return jsonify({'status': 'success', 'state': system_state})

@app.route('/api/history', methods=['GET'])
def get_history():
    limit = request.args.get('limit', default=30, type=int)
    history = database.get_telemetry_history(limit)
    return jsonify(history)

@app.route('/api/reset', methods=['POST'])
def reset_db():
    database.clear_all_data()
    with state_lock:
        system_state['battery_soc'] = 55.0
        system_state['battery_soh'] = 98.2
        system_state['supercap_v'] = 3.2
        system_state['charging_cycles'] = 34
        # Clear manual faults
        for k in system_state['fault_status'].keys():
            system_state['fault_status'][k] = False
    return jsonify({'status': 'database and telemetry reset successfully'})

@app.route('/api/deliverable/<name>', methods=['GET'])
def get_deliverable(name):
    mapping = {
        'circuit': 'hardware_design.md',
        'firmware': 'firmware_esp32.cpp',
        'paper': 'research_paper.md',
        'patent': 'patent_documentation.md',
        'reports': 'test_reports.md'
    }
    filename = mapping.get(name)
    if not filename:
        return jsonify({'error': 'Unknown deliverable'}), 404
        
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'deliverables', filename)
    if not os.path.exists(path):
        return jsonify({'content': f'File deliverables/{filename} is being compiled... Check back in a moment.'})
        
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        return jsonify({'content': content})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
