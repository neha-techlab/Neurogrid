import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.neural_network import MLPRegressor
import random
import time
from datetime import datetime, timedelta

class EnergyDNAEngine:
    """
    Analyzes historical and current performance of each energy source.
    Generates DNA metrics: Capacity, Efficiency, Stability, Reliability, Conversion Losses, etc.
    """
    def __init__(self):
        self.sources = ['solar', 'wind', 'piezo', 'thermal', 'vibration', 'rf']
        self.history = {source: [] for source in self.sources}
        self.max_window = 60 # Store last 60 steps
        
        # Base losses coefficients
        self.base_losses = {
            'solar': 0.08,     # 8% converter/MPPT losses
            'wind': 0.12,      # 12% rectifier losses
            'piezo': 0.30,     # 30% bridge rectifier losses
            'thermal': 0.15,   # 15% boost converter losses
            'vibration': 0.25, # 25% harvesting circuit losses
            'rf': 0.40         # 40% RF rectification losses
        }

    def update(self, current_powers, fault_status):
        for source in self.sources:
            # If component has a fault, force power to 0 or highly degraded
            val = 0.0 if fault_status.get(source, False) else current_powers.get(source, 0.0)
            self.history[source].append(val)
            if len(self.history[source]) > self.max_window:
                self.history[source].pop(0)

    def calculate_dna(self, fault_status):
        dna_profiles = {}
        for s in self.sources:
            vals = self.history[s]
            if not vals:
                dna_profiles[s] = self._get_default_dna(s, fault_status.get(s, False))
                continue
                
            mean_power = np.mean(vals)
            std_power = np.std(vals)
            max_power = max(vals) if vals else 1e-5
            
            # 1. Capacity
            capacity = min(100.0, (mean_power / 10.0) * 100.0) # Assume 10W is max capacity
            
            # 2. Efficiency
            base_eff = 1.0 - self.base_losses[s]
            # Thermal or dust faults degrade efficiency
            if fault_status.get(s, False):
                base_eff = 0.0
            elif s == 'solar' and fault_status.get('solar_dust', False):
                base_eff *= 0.4  # 60% degradation
            efficiency = base_eff * 100.0
            
            # 3. Stability
            stability = 100.0 if std_power == 0 else max(0.0, (1.0 - (std_power / (mean_power + 1e-5))) * 100.0)
            if len(vals) < 5:
                stability = 80.0
                
            # 4. Reliability
            active_cycles = sum(1 for v in vals if v > 0.05)
            reliability = (active_cycles / len(vals)) * 100.0 if vals else 50.0
            if fault_status.get(s, False):
                reliability = 0.0
                
            # 5. Environmental Dependency
            # Solar, wind and thermal are highly environmental dependent
            env_dep = {
                'solar': 95.0,
                'wind': 90.0,
                'piezo': 20.0,
                'thermal': 85.0,
                'vibration': 30.0,
                'rf': 10.0
            }[s]
            
            # Overal rating
            score = (capacity * 0.3 + efficiency * 0.3 + stability * 0.2 + reliability * 0.2)
            if fault_status.get(s, False):
                score = 0.0
                
            dna_profiles[s] = {
                'score': round(score, 1),
                'capacity': round(capacity, 1),
                'efficiency': round(efficiency, 1),
                'stability': round(stability, 1),
                'reliability': round(reliability, 1),
                'losses': round(self.base_losses[s] * 100.0, 1),
                'env_dependency': env_dep
            }
            
        return dna_profiles

    def _get_default_dna(self, source, is_faulty):
        if is_faulty:
            return {'score': 0.0, 'capacity': 0.0, 'efficiency': 0.0, 'stability': 0.0, 'reliability': 0.0, 'losses': 100.0, 'env_dependency': 50.0}
        
        defaults = {
            'solar': {'score': 85.0, 'capacity': 80.0, 'efficiency': 92.0, 'stability': 75.0, 'reliability': 90.0, 'losses': 8.0, 'env_dependency': 95.0},
            'wind': {'score': 65.0, 'capacity': 60.0, 'efficiency': 88.0, 'stability': 50.0, 'reliability': 60.0, 'losses': 12.0, 'env_dependency': 90.0},
            'piezo': {'score': 40.0, 'capacity': 30.0, 'efficiency': 70.0, 'stability': 30.0, 'reliability': 40.0, 'losses': 30.0, 'env_dependency': 20.0},
            'thermal': {'score': 70.0, 'capacity': 50.0, 'efficiency': 85.0, 'stability': 90.0, 'reliability': 95.0, 'losses': 15.0, 'env_dependency': 85.0},
            'vibration': {'score': 55.0, 'capacity': 40.0, 'efficiency': 75.0, 'stability': 45.0, 'reliability': 60.0, 'losses': 25.0, 'env_dependency': 30.0},
            'rf': {'score': 30.0, 'capacity': 15.0, 'efficiency': 60.0, 'stability': 95.0, 'reliability': 98.0, 'losses': 40.0, 'env_dependency': 10.0}
        }
        return defaults[source]


class EnergyPredictionModule:
    """
    Uses Scikit-learn regressors to predict future energy generation from sources.
    Uses input parameters: temperature, light (LDR), wind speed, vibration, and time of day.
    """
    def __init__(self):
        self.sources = ['solar', 'wind', 'piezo', 'thermal', 'vibration', 'rf']
        self.models = {}
        self.is_trained = False
        self._pretrain_models()

    def _pretrain_models(self):
        # Generate synthetic historical data to pre-train Scikit-learn Random Forests
        np.random.seed(42)
        n_samples = 500
        
        # Features: [hour, temp, ldr, wind_speed, vibration, rf_noise]
        hours = np.random.randint(0, 24, n_samples)
        temps = np.random.uniform(15, 45, n_samples)
        ldrs = np.random.uniform(0, 100, n_samples)
        wind_speeds = np.random.uniform(0, 15, n_samples)
        vibrations = np.random.uniform(0, 5, n_samples)
        rf_noises = np.random.uniform(0.1, 1.5, n_samples)
        
        X = np.column_stack((hours, temps, ldrs, wind_speeds, vibrations, rf_noises))
        
        # Targets
        # Solar depends heavily on LDR (light) and hour
        y_solar = ldrs * 0.08 * (np.sin((hours - 6) * np.pi / 12) + 1.0) / 2.0
        y_solar = np.where((hours < 6) | (hours > 18), 0, y_solar)
        
        # Wind depends on wind speed
        y_wind = 0.05 * (wind_speeds ** 2)
        
        # Piezo depends on vibration
        y_piezo = vibrations * 0.4 + np.random.normal(0, 0.1, n_samples)
        
        # Thermal depends on temperature difference (assume ambient temp delta from a hot pipe at 65C)
        y_thermal = np.maximum(0, (65.0 - temps) * 0.15)
        
        # Vibration depends on vibration
        y_vibration = vibrations * 0.8 + np.random.normal(0, 0.2, n_samples)
        
        # RF depends on RF noise
        y_rf = rf_noises * 0.3
        
        targets = {
            'solar': np.clip(y_solar, 0, 8.0),
            'wind': np.clip(y_wind, 0, 10.0),
            'piezo': np.clip(y_piezo, 0, 2.0),
            'thermal': np.clip(y_thermal, 0, 5.0),
            'vibration': np.clip(y_vibration, 0, 4.0),
            'rf': np.clip(y_rf, 0, 1.0)
        }
        
        for s in self.sources:
            # Use Gradient Boosting or Random Forest
            model = RandomForestRegressor(n_estimators=10, random_state=42)
            model.fit(X, targets[s])
            self.models[s] = model
            
        self.is_trained = True

    def predict(self, current_state, lookahead_hours=1):
        """
        Input state: {hour, temp, ldr, wind_speed, vibration, rf_noise}
        """
        if not self.is_trained:
            return {s: 0.0 for s in self.sources}
            
        # Adjust features for lookahead hours
        pred_hour = (current_state['hour'] + lookahead_hours) % 24
        
        # Simple weather progression simulation
        pred_temp = current_state['temp']
        if 6 <= pred_hour < 14:
            pred_temp += 1.0 * lookahead_hours
        elif 14 <= pred_hour < 22:
            pred_temp -= 0.8 * lookahead_hours
            
        pred_ldr = current_state['ldr']
        if pred_hour < 6 or pred_hour > 18:
            pred_ldr = 0
        else:
            pred_ldr = 100 * np.sin((pred_hour - 6) * np.pi / 12)
            
        pred_wind = max(0, current_state['wind_speed'] + np.random.normal(0, 0.5))
        pred_vib = max(0, current_state['vibration'] + np.random.normal(0, 0.2))
        pred_rf = max(0.1, current_state['rf_noise'] + np.random.normal(0, 0.05))
        
        X_pred = np.array([[pred_hour, pred_temp, pred_ldr, pred_wind, pred_vib, pred_rf]])
        
        predictions = {}
        for s in self.sources:
            val = self.models[s].predict(X_pred)[0]
            predictions[s] = round(max(0.0, float(val)), 3)
            
        return predictions

    def get_charging_strategy(self, predictions, battery_soc):
        total_pred = sum(predictions.values())
        
        if battery_soc < 30:
            if total_pred > 5.0:
                return "Fast charge active: Solar + Wind prioritized. Supercapacitor storage routed to peak load dampening."
            else:
                return "Low availability critical charge: Combine all micro-harvesters (Piezo + RF + Thermal). Activate eco-load profile."
        elif battery_soc > 90:
            return "Trickle charge mode: Supercapacitor fully active. Enable load auxiliary services (cooling fan, extra RF sensors)."
        else:
            if predictions['solar'] > 3.0:
                return "Solar optimized tracking: MPPT adjustment in progress. Divert transient wind spikes to supercapacitor."
            return "Cooperative fusion: Balanced draw. Dynamic duty cycle optimized for storage lifetime preservation."


def fuse_energy_sources(dna_profiles, current_powers, fault_status, current_load):
    """
    Intelligent Energy Fusion: Dynamically allocates contribution percentages
    based on source availability, DNA profile metrics, and fault statuses.
    """
    active_sources = {}
    total_avail = 0.0
    
    for s, p in current_powers.items():
        if fault_status.get(s, False):
            continue
        active_sources[s] = p
        total_avail += p
        
    if total_avail == 0:
        return {s: 0.0 for s in current_powers.keys()}, "System offline. Draw 100% from Battery."
        
    contributions = {}
    # Use DNA Score to weight the contribution. Higher DNA score = higher drawing priority
    weights = {}
    for s in active_sources.keys():
        dna_score = dna_profiles.get(s, {}).get('score', 50.0)
        # Weight depends on power available * DNA score
        weights[s] = active_sources[s] * (dna_score / 100.0)
        
    total_weight = sum(weights.values())
    if total_weight == 0:
        # Fallback to direct proportional allocation
        weights = active_sources
        total_weight = sum(weights.values())
        
    for s in current_powers.keys():
        if s in weights and total_weight > 0:
            contributions[s] = round((weights[s] / total_weight) * 100.0, 1)
        else:
            contributions[s] = 0.0
            
    # Compile a detailed reasoning string for explainability
    reasoning = "Fusion Matrix updated: "
    sorted_weights = sorted(weights.items(), key=lambda x: x[1], reverse=True)
    reasons = []
    for s, w in sorted_weights:
        if w > 0:
            reasons.append(f"{s.capitalize()} selected ({contributions[s]}% share, DNA score: {dna_profiles[s]['score']}%)")
    for s in current_powers.keys():
        if fault_status.get(s, False):
            reasons.append(f"{s.capitalize()} disabled (Fault Alert active)")
            
    reasoning += ", ".join(reasons) + "."
    return contributions, reasoning


class RLControllerDQN:
    """
    Simulated Reinforcement Learning Controller implementing Deep Q-Network logic.
    Optimizes Battery/Supercapacitor charge allocation and dynamic duty cycle.
    """
    def __init__(self):
        # Actions:
        # 0: Standard battery charge/discharge
        # 1: Quick-charge Supercapacitor from transient spikes
        # 2: Direct load supply bypass (minimum converter losses)
        # 3: Low-power load shedding (Eco-mode activation)
        self.actions = [0, 1, 2, 3]
        self.learning_rate = 0.05
        self.discount_factor = 0.9
        
        # Simple Tabular + Neural Network hybrid Q-table
        # Keys represent quantized state buckets: (battery_level_q, availability_q, load_q)
        self.q_table = {}
        
    def _quantize_state(self, state):
        # state = {'battery_soc': SOC, 'availability': W, 'load': W}
        soc_q = int(state['battery_soc'] // 25) # 0, 1, 2, 3, 4
        avail_q = int(min(4, state['availability'] // 3)) # 0 to 4
        load_q = int(min(3, state['load'] // 4)) # 0 to 3
        return (soc_q, avail_q, load_q)

    def select_action(self, state_dict, epsilon=0.1):
        state = self._quantize_state(state_dict)
        if state not in self.q_table:
            self.q_table[state] = [0.0] * len(self.actions)
            
        if random.random() < epsilon:
            return random.choice(self.actions)
        else:
            return np.argmax(self.q_table[state])

    def learn(self, state_dict, action, reward, next_state_dict):
        state = self._quantize_state(state_dict)
        next_state = self._quantize_state(next_state_dict)
        
        if state not in self.q_table:
            self.q_table[state] = [0.0] * len(self.actions)
        if next_state not in self.q_table:
            self.q_table[next_state] = [0.0] * len(self.actions)
            
        # Q-learning update
        old_val = self.q_table[state][action]
        next_max = max(self.q_table[next_state])
        new_val = old_val + self.learning_rate * (reward + self.discount_factor * next_max - old_val)
        self.q_table[state][action] = round(new_val, 4)

    def get_reward(self, action, efficiency, battery_soc, load_met, fault_active):
        # Reward criteria:
        # High efficiency = positive reward
        # Failing to meet load = negative reward
        # Battery overcharge/undercharge (SOC < 10% or SOC > 98%) = negative reward
        # Faults active = negative reward
        reward = efficiency * 0.1
        
        if not load_met:
            reward -= 5.0
            
        if battery_soc < 15 or battery_soc > 95:
            reward -= 3.0
            
        if action == 3 and battery_soc > 50:
            # Unnecessary eco-mode penalization
            reward -= 2.0
            
        if fault_active:
            reward -= 1.0
            
        return round(reward, 2)


class SwarmNegotiator:
    """
    Simulates a Swarm Energy Negotiation Protocol (SENP) network.
    Coordinates 4 distinct harvesting nodes trading surplus energy over MQTT/LoRa.
    """
    def __init__(self):
        self.nodes = {
            'Node-1 (Solar Primary)': {'power': 4.5, 'soc': 65.0, 'load': 3.0, 'status': 'Healthy'},
            'Node-2 (Wind Primary)': {'power': 2.0, 'soc': 40.0, 'load': 5.0, 'status': 'Healthy'},
            'Node-3 (Piezo/Vibe Primary)': {'power': 0.8, 'soc': 82.0, 'load': 0.5, 'status': 'Healthy'},
            'Node-4 (Thermal/RF Micro)': {'power': 0.3, 'soc': 25.0, 'load': 1.2, 'status': 'Degraded'}
        }
        self.transaction_history = []

    def update_swarm(self, step_counter):
        # Dynamically vary swarm loads and generation slightly
        self.nodes['Node-1 (Solar Primary)']['power'] = max(0.0, 5.0 + 2.0 * np.sin(step_counter * 0.05))
        self.nodes['Node-2 (Wind Primary)']['power'] = max(0.0, 3.0 + np.random.normal(0, 0.4))
        self.nodes['Node-3 (Piezo/Vibe Primary)']['power'] = max(0.2, 1.0 + 0.5 * np.sin(step_counter * 0.2))
        
        # Run negotiations
        deficits = []
        surpluses = []
        
        for name, node in self.nodes.items():
            net = node['power'] - node['load']
            node['soc'] = max(0.0, min(100.0, node['soc'] + net * 0.1))
            
            # Decide if node needs energy or has surplus
            if node['soc'] < 35.0 and net < 0:
                deficits.append((name, abs(net)))
            elif node['soc'] > 75.0 and net > 0:
                surpluses.append((name, net))
                
        # Handle matching
        trades = []
        for def_node, def_amt in deficits:
            for surp_node, surp_amt in list(surpluses):
                if surp_amt > 0:
                    trade_amt = min(def_amt, surp_amt)
                    
                    # Update local nodes
                    self.nodes[def_node]['soc'] = min(100.0, self.nodes[def_node]['soc'] + trade_amt * 0.1)
                    self.nodes[surp_node]['soc'] = max(0.0, self.nodes[surp_node]['soc'] - trade_amt * 0.1)
                    
                    trade_msg = f"SENP: {surp_node} exported {round(trade_amt,2)}W to {def_node} (Mesh Balance)"
                    trades.append(trade_msg)
                    
                    surp_amt -= trade_amt
                    def_amt -= trade_amt
                    if def_amt <= 0:
                        break
                        
        if trades:
            self.transaction_history.extend(trades)
            if len(self.transaction_history) > 15:
                self.transaction_history = self.transaction_history[-15:]
        return trades


class DigitalTwin:
    """
    Virtual Replica monitoring physical simulation health, predicting failures,
    and managing the self-healing routine.
    """
    def __init__(self):
        # Ideal model parameters
        self.expected_efficiency = {
            'solar': 0.92,
            'wind': 0.88,
            'piezo': 0.70,
            'thermal': 0.85,
            'vibration': 0.75,
            'rf': 0.60
        }
        
    def detect_faults(self, physical_powers, environment, fault_status):
        """
        Compares physical measurements with expected models.
        Flags issues like converter malfunctions, sensor faults, or source shading.
        """
        detected_faults = []
        
        # 1. Solar anomaly check
        # High LDR but 0 solar voltage/power
        if environment['ldr'] > 40 and physical_powers['solar'] < 0.1 and not fault_status.get('solar', False):
            detected_faults.append({
                'component': 'solar',
                'fault_type': 'Solar PV Malfunction (Short Circuit / Shading)',
                'severity': 'High'
            })
            
        # 2. Wind turbine check
        if environment['wind_speed'] > 8.0 and physical_powers['wind'] < 0.2 and not fault_status.get('wind', False):
            detected_faults.append({
                'component': 'wind',
                'fault_type': 'Turbine Stall / Rectifier Malfunction',
                'severity': 'Critical'
            })
            
        # 3. Piezo/vibration sensor check
        if environment['vibration'] > 3.0 and physical_powers['piezo'] < 0.05 and not fault_status.get('piezo', False):
            detected_faults.append({
                'component': 'piezo',
                'fault_type': 'Piezo Sensor Connection Fail',
                'severity': 'Medium'
            })
            
        return detected_faults

    def predict_failures(self, battery_soh, charging_cycles, history_len):
        predictions = []
        if battery_soh < 75.0:
            predictions.append("High alert: Battery internal resistance exceeds threshold. Scheduling cell balancing.")
        if charging_cycles > 450:
            predictions.append("Predictive Twin: Supercapacitor leakage current spike anticipated in 30 cycles.")
        if history_len > 100:
            predictions.append("Predictive Maintenance: Wind turbine bearings require lubrication due to vibration harmonics.")
        return predictions
