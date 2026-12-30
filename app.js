// NeuroGrid Frontend Logic & Canvas Particle Flow

let currentChartTab = 'power';
let selectedDeliverable = 'circuit';
let telemetryHistory = [];
let chartInitialized = false;

// Sliders and Inputs
const sliderLdr = document.getElementById('slider-ldr');
const sliderWind = document.getElementById('slider-wind');
const sliderVib = document.getElementById('slider-vib');
const sliderTemp = document.getElementById('slider-temp');
const sliderLoad = document.getElementById('slider-load');

const valLdr = document.getElementById('val-ldr');
const valWind = document.getElementById('val-wind');
const valVib = document.getElementById('val-vib');
const valTemp = document.getElementById('val-temp');
const valLoad = document.getElementById('val-load');

// Canvas Setup
const canvas = document.getElementById('energy-flow-canvas');
const ctx = canvas.getContext('2d');

// Set canvas resolution
function resizeCanvas() {
    canvas.width = canvas.parentElement.clientWidth;
    canvas.height = canvas.parentElement.clientHeight;
}
window.addEventListener('resize', resizeCanvas);
resizeCanvas();

// Component nodes coordinate layout on canvas
const nodes = {
    // Sources (left column)
    solar: { label: 'Solar PV', x: 50, y: 40, size: 20, color: '#f59e0b', powerKey: 'solar_p', valKey: 'solar_v', active: true },
    wind: { label: 'Wind Turb', x: 50, y: 95, size: 20, color: '#3b82f6', powerKey: 'wind_p', valKey: 'wind_v', active: true },
    piezo: { label: 'Piezo Gen', x: 50, y: 150, size: 20, color: '#8b5cf6', powerKey: 'piezo_p', valKey: 'piezo_v', active: true },
    thermal: { label: 'TEG Heat', x: 50, y: 205, size: 20, color: '#10b981', powerKey: 'thermal_p', valKey: 'thermal_v', active: true },
    vibration: { label: 'Electromg', x: 50, y: 260, size: 20, color: '#ec4899', powerKey: 'vibration_p', valKey: 'vibration_v', active: true },
    rf: { label: 'RF Antenna', x: 50, y: 315, size: 20, color: '#06b6d4', powerKey: 'rf_p', valKey: 'rf_v', active: true },
    
    // Middle components
    uei: { label: 'Universal UEI', x: 230, y: 180, width: 80, height: 70, color: '#e2e8f0', status: 'Optimal' },
    converter: { label: 'Buck/Boost', x: 350, y: 180, width: 80, height: 70, color: '#06b6d4', status: 'Active' },
    
    // Storage & Load (right column)
    load: { label: 'System Load', x: 500, y: 80, width: 90, height: 50, color: '#f59e0b' },
    battery: { label: 'Li-ion Bat', x: 500, y: 180, width: 90, height: 50, color: '#10b981' },
    supercap: { label: 'Supercap', x: 500, y: 280, width: 90, height: 50, color: '#06b6d4' }
};

// Particle Class for flow animation
class Particle {
    constructor(startX, startY, endX, endY, speed, color) {
        this.startX = startX;
        this.startY = startY;
        this.endX = endX;
        this.endY = endY;
        this.x = startX;
        this.y = startY;
        this.progress = 0;
        this.speed = speed + Math.random() * 0.01;
        this.color = color;
        this.size = 2 + Math.random() * 2;
    }

    draw() {
        ctx.beginPath();
        ctx.arc(this.x, this.y, this.size, 0, Math.PI * 2);
        ctx.fillStyle = this.color;
        ctx.shadowBlur = 6;
        ctx.shadowColor = this.color;
        ctx.fill();
        ctx.shadowBlur = 0; // Reset
    }

    update() {
        this.progress += this.speed;
        if (this.progress >= 1) {
            this.progress = 0;
            this.x = this.startX;
            this.y = this.startY;
        } else {
            this.x = this.startX + (this.endX - this.startX) * this.progress;
            this.y = this.startY + (this.endY - this.startY) * this.progress;
        }
    }
}

let flowParticles = [];

// Initialize particles mapping
function initParticles() {
    flowParticles = [];
    
    // Add particles from each source to UEI
    const sources = ['solar', 'wind', 'piezo', 'thermal', 'vibration', 'rf'];
    sources.forEach(src => {
        const node = nodes[src];
        for (let i = 0; i < 4; i++) {
            // Stagger initial progress
            const p = new Particle(node.x, node.y, nodes.uei.x, nodes.uei.y + nodes.uei.height/2, 0.005 + Math.random() * 0.01, node.color);
            p.progress = Math.random();
            flowParticles.push(p);
        }
    });

    // Add particles from UEI to Converter
    for (let i = 0; i < 6; i++) {
        const p = new Particle(nodes.uei.x + nodes.uei.width, nodes.uei.y + nodes.uei.height/2, nodes.converter.x, nodes.converter.y + nodes.converter.height/2, 0.015, '#06b6d4');
        p.progress = Math.random();
        flowParticles.push(p);
    }

    // Add particles from Converter to outputs
    const outputs = ['load', 'battery', 'supercap'];
    outputs.forEach(out => {
        const node = nodes[out];
        for (let i = 0; i < 5; i++) {
            const p = new Particle(nodes.converter.x + nodes.converter.width, nodes.converter.y + nodes.converter.height/2, node.x, node.y + node.height/2, 0.01, node.color);
            p.progress = Math.random();
            flowParticles.push(p);
        }
    });
}
initParticles();

// Animation Loop
function animate() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    // Draw wire connections
    ctx.lineWidth = 2;
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.04)';
    
    // Wires from sources to UEI
    const sources = ['solar', 'wind', 'piezo', 'thermal', 'vibration', 'rf'];
    sources.forEach(src => {
        ctx.beginPath();
        ctx.moveTo(nodes[src].x, nodes[src].y);
        ctx.lineTo(nodes.uei.x, nodes.uei.y + nodes.uei.height/2);
        ctx.stroke();
    });

    // Wires from UEI to Converter
    ctx.beginPath();
    ctx.moveTo(nodes.uei.x + nodes.uei.width, nodes.uei.y + nodes.uei.height/2);
    ctx.lineTo(nodes.converter.x, nodes.converter.y + nodes.converter.height/2);
    ctx.stroke();

    // Wires from Converter to storage/load
    const outputs = ['load', 'battery', 'supercap'];
    outputs.forEach(out => {
        ctx.beginPath();
        ctx.moveTo(nodes.converter.x + nodes.converter.width, nodes.converter.y + nodes.converter.height/2);
        ctx.lineTo(nodes[out].x, nodes[out].y + nodes[out].height/2);
        ctx.stroke();
    });

    // Update and draw particles if their source is generating power and active
    flowParticles.forEach(p => {
        let shouldFlow = true;
        
        // Find which line this particle belongs to
        sources.forEach(src => {
            if (p.color === nodes[src].color && !nodes[src].active) {
                shouldFlow = false;
            }
        });

        if (p.color === '#06b6d4') { // UEI to converter
            const activeCount = sources.filter(s => nodes[s].active).length;
            if (activeCount === 0) shouldFlow = false;
        }

        if (shouldFlow) {
            p.update();
            p.draw();
        }
    });

    // Draw component node rectangles/dials
    
    // 1. Draw Sources
    sources.forEach(src => {
        const node = nodes[src];
        ctx.beginPath();
        ctx.arc(node.x, node.y, node.size, 0, Math.PI * 2);
        ctx.fillStyle = node.active ? 'rgba(0, 0, 0, 0.6)' : 'rgba(239, 68, 68, 0.15)';
        ctx.strokeStyle = node.active ? node.color : '#ef4444';
        ctx.lineWidth = 2.5;
        ctx.shadowBlur = node.active ? 8 : 0;
        ctx.shadowColor = node.color;
        ctx.fill();
        ctx.stroke();
        ctx.shadowBlur = 0;

        // Draw icon label
        ctx.fillStyle = node.active ? '#f8fafc' : '#ef4444';
        ctx.font = 'bold 9px var(--font-header)';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(node.label.substring(0, 5).toUpperCase(), node.x, node.y);

        // Text labels side of the nodes
        ctx.fillStyle = '#94a3b8';
        ctx.font = '10px var(--font-body)';
        ctx.textAlign = 'left';
        ctx.fillText(node.label, node.x + 28, node.y - 4);
        
        // Draw Power
        ctx.fillStyle = node.active ? node.color : '#ef4444';
        ctx.font = 'bold 10px monospace';
        ctx.fillText(node.powerVal || '0.00W', node.x + 28, node.y + 8);
    });

    // 2. Draw UEI Box
    const uei = nodes.uei;
    ctx.fillStyle = 'rgba(16, 24, 40, 0.85)';
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.1)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.roundRect(uei.x, uei.y, uei.width, uei.height, 10);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = '#f8fafc';
    ctx.font = 'bold 10px var(--font-header)';
    ctx.textAlign = 'center';
    ctx.fillText('UEI PORT', uei.x + uei.width/2, uei.y + 22);

    ctx.fillStyle = varColorForUei();
    ctx.font = '9px monospace';
    ctx.fillText(uei.status || 'Optimal', uei.x + uei.width/2, uei.y + 40);
    ctx.fillText(uei.modeText || 'AUTO', uei.x + uei.width/2, uei.y + 52);

    // 3. Draw Smart Converter Box
    const conv = nodes.converter;
    ctx.fillStyle = 'rgba(16, 24, 40, 0.85)';
    ctx.strokeStyle = '#06b6d4';
    ctx.lineWidth = 2;
    ctx.shadowBlur = 6;
    ctx.shadowColor = '#06b6d4';
    ctx.beginPath();
    ctx.roundRect(conv.x, conv.y, conv.width, conv.height, 10);
    ctx.fill();
    ctx.stroke();
    ctx.shadowBlur = 0;

    ctx.fillStyle = '#f8fafc';
    ctx.font = 'bold 10px var(--font-header)';
    ctx.fillText('CONVERTER', conv.x + conv.width/2, conv.y + 22);
    ctx.fillStyle = '#06b6d4';
    ctx.fillText(conv.opMode || 'BUCK-BOOST', conv.x + conv.width/2, conv.y + 40);
    ctx.fillStyle = '#94a3b8';
    ctx.fillText(`D: ${conv.duty || '45'}%`, conv.x + conv.width/2, conv.y + 52);

    // 4. Draw Right Outputs (Load, Battery, Supercap)
    outputs.forEach(out => {
        const node = nodes[out];
        ctx.fillStyle = 'rgba(16, 24, 40, 0.85)';
        ctx.strokeStyle = node.color;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.roundRect(node.x, node.y, node.width, node.height, 8);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = '#f8fafc';
        ctx.font = 'bold 10px var(--font-header)';
        ctx.textAlign = 'center';
        ctx.fillText(node.label.toUpperCase(), node.x + node.width/2, node.y + 20);

        ctx.fillStyle = node.color;
        ctx.font = 'bold 11px monospace';
        ctx.fillText(node.displayVal || '0.0W', node.x + node.width/2, node.y + 38);
    });

    requestAnimationFrame(animate);
}

function varColorForUei() {
    const activeCount = ['solar', 'wind', 'piezo', 'thermal', 'vibration', 'rf'].filter(s => nodes[s].active).length;
    if (activeCount === 6) return '#10b981';
    if (activeCount > 2) return '#06b6d4';
    if (activeCount > 0) return '#f59e0b';
    return '#ef4444';
}

requestAnimationFrame(animate);

// Event Listeners for Sliders to update backend values in real-time
function setupControls() {
    const updateBackend = () => {
        valLdr.textContent = sliderLdr.value;
        valWind.textContent = parseFloat(sliderWind.value).toFixed(1);
        valVib.textContent = parseFloat(sliderVib.value).toFixed(1);
        valTemp.textContent = sliderTemp.value;
        valLoad.textContent = parseFloat(sliderLoad.value).toFixed(1);

        fetch('/api/control', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                env_state: {
                    ldr: parseFloat(sliderLdr.value),
                    wind_speed: parseFloat(sliderWind.value),
                    vibration: parseFloat(sliderVib.value),
                    temp: parseFloat(sliderTemp.value)
                },
                load_w: parseFloat(sliderLoad.value)
            })
        }).catch(err => console.error("Error setting controls: ", err));
    };

    sliderLdr.addEventListener('input', updateBackend);
    sliderWind.addEventListener('input', updateBackend);
    sliderVib.addEventListener('input', updateBackend);
    sliderTemp.addEventListener('input', updateBackend);
    sliderLoad.addEventListener('input', updateBackend);
}
setupControls();

// API: Toggle individual faults
function toggleFault(faultType) {
    const btn = document.getElementById(`btn-fault-${faultType}`);
    const isAct = btn.classList.contains('active');
    
    fetch('/api/control', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            faults: { [faultType]: !isAct }
        })
    }).then(res => res.json())
      .then(data => updateTelemetryUI(data.state))
      .catch(err => console.error("Error toggling fault:", err));
}

// API: Reset all faults
function resetFaults() {
    fetch('/api/reset', {
        method: 'POST'
    }).then(res => res.json())
      .then(data => {
          console.log(data.status);
          // Redraw slider positions
          sliderLdr.value = 80;
          sliderWind.value = 6.5;
          sliderVib.value = 1.2;
          sliderTemp.value = 28;
          sliderLoad.value = 3.5;
          
          valLdr.textContent = "80";
          valWind.textContent = "6.5";
          valVib.textContent = "1.2";
          valTemp.textContent = "28";
          valLoad.textContent = "3.5";
      })
      .catch(err => console.error("Error resetting system:", err));
}

// Core loop: Fetch Telemetry and update UI cards
function pollTelemetry() {
    fetch('/api/telemetry')
        .then(res => res.json())
        .then(data => {
            updateTelemetryUI(data);
            if (!chartInitialized) {
                fetchHistoryAndInitializeChart();
            } else {
                appendTelemetryToHistory(data);
            }
        })
        .catch(err => console.error("Telemetry fetch error:", err));
}

function updateTelemetryUI(data) {
    // 1. Header system time
    document.getElementById('system-time').textContent = new Date().toISOString().replace('T', ' ').substring(0, 19);

    // 2. Stat indicators
    document.getElementById('stat-total-in').textContent = data.total_harvested_p.toFixed(3) + " W";
    document.getElementById('stat-soc').textContent = data.battery_soc.toFixed(2) + "%";
    document.getElementById('stat-cap').textContent = data.supercap_v.toFixed(2) + " V";
    document.getElementById('stat-eff').textContent = data.efficiency.toFixed(1) + "%";

    // 3. Canvas updates
    const sources = ['solar', 'wind', 'piezo', 'thermal', 'vibration', 'rf'];
    sources.forEach(s => {
        nodes[s].active = !data.fault_status[s];
        nodes[s].powerVal = data[`${s}_p`].toFixed(3) + "W";
    });

    nodes.solar.displayVal = data.solar_v.toFixed(1) + "V";
    nodes.wind.displayVal = data.wind_v.toFixed(1) + "V";
    
    // Update UEI mode status
    const activeCount = sources.filter(s => !data.fault_status[s]).length;
    nodes.uei.status = activeCount === 0 ? 'FAIL-SAFE' : (activeCount < 4 ? 'Degraded' : 'Optimal');
    nodes.uei.modeText = activeCount === 0 ? 'ISOLATED' : (data.load_w > 5.0 ? 'PEAK MODE' : 'AUTO MPPT');

    // Update converter display values
    nodes.converter.opMode = data.total_harvested_p > 4.0 ? 'BUCK MODE' : 'BOOST MODE';
    nodes.converter.duty = data.total_harvested_p > 0 ? Math.round(35 + (data.total_harvested_p * 4.5)) : 0;
    
    nodes.load.displayVal = data.load_w.toFixed(1) + "W";
    nodes.battery.displayVal = data.battery_soc.toFixed(1) + "%";
    nodes.supercap.displayVal = data.supercap_v.toFixed(2) + "V";

    // 4. Update fault button UI states
    const faultKeys = {
        'solar': 'solar',
        'wind': 'wind',
        'piezo': 'piezo',
        'thermal': 'thermal',
        'vibration': 'vibration',
        'rf': 'rf',
        'battery_degrade': 'battery_degrade',
        'supercap_degrade': 'supercap_degrade',
        'solar_dust': 'solar_dust'
    };
    for (const [key, stateName] of Object.entries(faultKeys)) {
        const btn = document.getElementById(`btn-fault-${key}`);
        if (btn) {
            if (data.fault_status[stateName]) {
                btn.classList.add('active');
            } else {
                btn.classList.remove('active');
            }
        }
    }

    // 5. AI Explanation
    document.getElementById('ai-source').textContent = data.selected_source.toUpperCase();
    const actionLabels = {
        0: 'Standard Charge',
        1: 'Supercap Peak Boost',
        2: 'Direct Load Bypass',
        3: 'Eco-Mode Active'
    };
    document.getElementById('ai-rl-action').textContent = actionLabels[data.rl_action] || 'Standard';
    
    const rewardVal = data.rl_reward;
    const rEl = document.getElementById('ai-reward');
    rEl.textContent = (rewardVal >= 0 ? '+' : '') + rewardVal.toFixed(2);
    rEl.style.color = rewardVal >= 0 ? 'var(--neon-green)' : 'var(--neon-red)';
    
    document.getElementById('ai-explain-txt').textContent = data.reasoning;

    // Self Healing state formatting
    const healEl = document.getElementById('healing-alert-box');
    const healTxtEl = document.getElementById('ai-healing-txt');
    healTxtEl.textContent = data.self_healing_status;
    if (data.self_healing_status.includes('Active') || data.self_healing_status.includes('Anomaly')) {
        healEl.classList.add('warning-state');
    } else {
        healEl.classList.remove('warning-state');
    }

    // 6. DNA Table update
    const tableBody = document.getElementById('dna-table-body');
    tableBody.innerHTML = '';
    const sortedDna = Object.entries(data.dna_profiles).sort((a, b) => b[1].score - a[1].score);
    
    sortedDna.forEach(([src, info]) => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td class="dna-source-name">${src.toUpperCase()}</td>
            <td class="dna-score-col">${info.score}%</td>
            <td>${info.capacity}%</td>
            <td>${info.stability}%</td>
            <td>${info.reliability}%</td>
            <td class="dna-losses-col">${info.losses}%</td>
        `;
        tableBody.appendChild(tr);
    });

    // 7. Swarm Node update
    for (const [nodeId, nData] of Object.entries(data.swarm_nodes)) {
        // Find node elements: node-1, node-2, etc.
        const num = nodeId.split('-')[1].split(' ')[0];
        const el = document.getElementById(`node-${num}`);
        if (el) {
            el.querySelector('.node-gen').textContent = nData.power.toFixed(1) + "W";
            el.querySelector('.node-load').textContent = nData.load.toFixed(1) + "W";
            el.querySelector('.node-soc').textContent = Math.round(nData.soc) + "%";
            
            const statusEl = el.querySelector('.node-status');
            statusEl.textContent = nData.status;
            
            statusEl.className = 'node-status ' + (
                nData.status === 'Healthy' ? 'text-ok' : 
                (nData.status === 'Degraded' ? 'text-degraded' : 'text-fault')
            );
        }
    }

    // Transaction trading logs
    const logsEl = document.getElementById('trade-logs');
    logsEl.innerHTML = '';
    if (data.swarm_trades && data.swarm_trades.length > 0) {
        data.swarm_trades.forEach(t => {
            const div = document.createElement('div');
            div.className = 'trade-log-item';
            div.textContent = `[${new Date().toLocaleTimeString()}] ${t}`;
            logsEl.appendChild(div);
        });
        logsEl.scrollTop = logsEl.scrollHeight; // Scroll to bottom
    } else {
        logsEl.innerHTML = '<div style="color:var(--text-secondary); text-align:center; padding:20px;">No mesh trades registered.</div>';
    }

    // 8. Digital Twin SOH display
    document.getElementById('twin-soh-bar').style.width = data.battery_soh + "%";
    document.getElementById('twin-soh-text').textContent = data.battery_soh.toFixed(2) + "%";
    
    const capHealthIdx = data.fault_status['supercap_degrade'] ? 30.0 : 100.0;
    document.getElementById('twin-cap-bar').style.width = capHealthIdx + "%";
    document.getElementById('twin-cap-text').textContent = capHealthIdx + "%";
    
    // Alerts
    const alertsUl = document.getElementById('twin-predictions');
    alertsUl.innerHTML = '';
    if (data.twin_predictions && data.twin_predictions.length > 0) {
        data.twin_predictions.forEach(alertMsg => {
            const li = document.createElement('li');
            li.textContent = alertMsg;
            alertsUl.appendChild(li);
        });
    } else {
        alertsUl.innerHTML = '<li>Twin model active. Aging parameters stable.</li>';
    }
}

// Analytics and Plotly.js charts implementation
function fetchHistoryAndInitializeChart() {
    fetch('/api/history?limit=30')
        .then(res => res.json())
        .then(history => {
            telemetryHistory = history;
            if (telemetryHistory.length > 0) {
                renderPlotlyChart();
                chartInitialized = true;
            }
        });
}

function appendTelemetryToHistory(data) {
    telemetryHistory.push(data);
    if (telemetryHistory.length > 40) {
        telemetryHistory.shift();
    }
    updatePlotlyChart();
}

function showChartTab(tab) {
    currentChartTab = tab;
    
    // Toggle active classes on tab buttons
    const btns = document.querySelectorAll('.chart-controls .btn-tab');
    btns.forEach(b => b.classList.remove('active'));
    
    // Set clicked button to active
    event.target.classList.add('active');
    
    renderPlotlyChart();
}

function renderPlotlyChart() {
    const chartDiv = document.getElementById('telemetry-chart');
    if (!telemetryHistory || telemetryHistory.length === 0) return;

    const timestamps = telemetryHistory.map(h => h.timestamp.split(' ')[1] || h.timestamp);

    let traces = [];
    let layout = {
        paper_bgcolor: 'rgba(0,0,0,0)',
        plot_bgcolor: 'rgba(0,0,0,0)',
        margin: { l: 45, r: 20, t: 20, b: 40 },
        xaxis: {
            gridcolor: 'rgba(255,255,255,0.03)',
            tickcolor: 'rgba(255,255,255,0.1)',
            tickfont: { color: '#94a3b8', size: 9 },
        },
        yaxis: {
            gridcolor: 'rgba(255,255,255,0.03)',
            tickcolor: 'rgba(255,255,255,0.1)',
            tickfont: { color: '#94a3b8', size: 10 }
        },
        legend: {
            font: { color: '#f0f4f8', size: 10 },
            orientation: 'h',
            y: 1.15
        }
    };

    if (currentChartTab === 'power') {
        const sources = ['solar', 'wind', 'piezo', 'thermal', 'vibration', 'rf'];
        const colors = { solar: '#f59e0b', wind: '#3b82f6', piezo: '#8b5cf6', thermal: '#10b981', vibration: '#ec4899', rf: '#06b6d4' };
        
        sources.forEach(src => {
            traces.push({
                x: timestamps,
                y: telemetryHistory.map(h => h[`${src}_p`]),
                name: src.toUpperCase() + ' (W)',
                type: 'scatter',
                mode: 'lines',
                line: { color: colors[src], width: 2, shape: 'spline' }
            });
        });
        layout.yaxis.title = { text: 'Harvested Power (W)', font: { color: '#94a3b8', size: 11 } };
        
    } else if (currentChartTab === 'storage') {
        traces.push({
            x: timestamps,
            y: telemetryHistory.map(h => h.battery_soc),
            name: 'Battery SOC (%)',
            type: 'scatter',
            mode: 'lines',
            line: { color: '#10b981', width: 2.5 }
        });
        traces.push({
            x: timestamps,
            y: telemetryHistory.map(h => h.supercap_v),
            name: 'Supercapacitor (V)',
            type: 'scatter',
            mode: 'lines',
            yaxis: 'y2',
            line: { color: '#06b6d4', width: 2, dash: 'dot' }
        });
        
        layout.yaxis.title = { text: 'Battery SOC (%)', font: { color: '#10b981', size: 11 } };
        layout.yaxis2 = {
            title: { text: 'Supercapacitor Voltage (V)', font: { color: '#06b6d4', size: 11 } },
            overlaying: 'y',
            side: 'right',
            gridcolor: 'transparent',
            tickcolor: 'rgba(255,255,255,0.1)',
            tickfont: { color: '#94a3b8', size: 10 }
        };
        
    } else if (currentChartTab === 'prediction') {
        // Get the latest values vs predicted next hour values
        const lastRec = telemetryHistory[telemetryHistory.length - 1];
        
        // Fetch prediction from REST API
        fetch('/api/predictions')
            .then(res => res.json())
            .then(predData => {
                const sources = ['solar', 'wind', 'piezo', 'thermal', 'vibration', 'rf'];
                const currentVals = sources.map(s => lastRec[`${s}_p`]);
                const predictedVals = sources.map(s => predData.predictions_1h[s] || 0.0);
                
                const barTraces = [
                    {
                        x: sources.map(s => s.toUpperCase()),
                        y: currentVals,
                        name: 'Current Power (W)',
                        type: 'bar',
                        marker: { color: 'rgba(59, 130, 246, 0.4)', line: { color: '#3b82f6', width: 1 } }
                    },
                    {
                        x: sources.map(s => s.toUpperCase()),
                        y: predictedVals,
                        name: 'Predicted Next Hour (W)',
                        type: 'bar',
                        marker: { color: 'rgba(6, 182, 212, 0.65)', line: { color: '#06b6d4', width: 1 } }
                    }
                ];
                
                layout.yaxis.title = { text: 'Power Levels (W)', font: { color: '#94a3b8', size: 11 } };
                layout.barmode = 'group';
                
                Plotly.newPlot(chartDiv, barTraces, layout, { displayModeBar: false });
            });
        return; // Plotly drawn inside async callback
    }

    Plotly.newPlot(chartDiv, traces, layout, { displayModeBar: false });
}

function updatePlotlyChart() {
    const chartDiv = document.getElementById('telemetry-chart');
    if (!chartInitialized || currentChartTab === 'prediction') {
        // Redraw prediction charts completely due to async API updates
        if (currentChartTab === 'prediction') renderPlotlyChart();
        return;
    }
    
    const timestamps = telemetryHistory.map(h => h.timestamp.split(' ')[1] || h.timestamp);
    
    if (currentChartTab === 'power') {
        const sources = ['solar', 'wind', 'piezo', 'thermal', 'vibration', 'rf'];
        const updateData = {};
        
        sources.forEach((src, idx) => {
            updateData[`y[${idx}]`] = [telemetryHistory.map(h => h[`${src}_p`])];
            updateData[`x[${idx}]`] = [timestamps];
        });
        
        Plotly.update(chartDiv, updateData);
        
    } else if (currentChartTab === 'storage') {
        const updateData = {
            'y[0]': [telemetryHistory.map(h => h.battery_soc)],
            'x[0]': [timestamps],
            'y[1]': [telemetryHistory.map(h => h.supercap_v)],
            'x[1]': [timestamps]
        };
        Plotly.update(chartDiv, updateData);
    }
}

// Deliverables Hub document dynamic fetch loader
function showDeliverable(delName) {
    selectedDeliverable = delName;
    
    // Toggle active styles on tabs
    const btns = document.querySelectorAll('.deliverables-card .btn-tab');
    btns.forEach(b => b.classList.remove('active'));
    
    // Set active
    event.target.classList.add('active');
    
    const viewer = document.getElementById('deliverable-viewer');
    viewer.innerHTML = '<div class="loading-del">Loading technical deliverable markdown from workspace...</div>';
    
    fetch(`/api/deliverable/${delName}`)
        .then(res => res.json())
        .then(data => {
            // Render basic formatted HTML of the markdown document
            viewer.innerHTML = parseMarkdownToHTML(data.content);
        })
        .catch(err => {
            viewer.innerHTML = `<div class="loading-del" style="color:var(--neon-red);">Failed to load deliverable. Verify server is running and files exist in /deliverables/.</div>`;
            console.error("Error loading deliverable:", err);
        });
}

// Super simple Markdown parser for styled viewing in UI
function parseMarkdownToHTML(md) {
    if (!md) return "No content found.";
    let html = md;
    
    // Headings
    html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');
    html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
    html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
    
    // Bold & Italics
    html = html.replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>');
    html = html.replace(/\*(.*?)\*/gim, '<em>$1</em>');
    
    // Alerts (IMPORTANT, NOTE, etc.)
    html = html.replace(/^> \[!NOTE\]\s*\n*(.*?)$/gim, '<div style="background:rgba(255,255,255,0.03); border-left:3px solid var(--text-secondary); padding:10px; margin:10px 0;"><strong>NOTE:</strong> $1</div>');
    html = html.replace(/^> \[!IMPORTANT\]\s*\n*(.*?)$/gim, '<div style="background:rgba(6, 182, 212, 0.05); border-left:3px solid var(--neon-cyan); padding:10px; margin:10px 0; color:#fff;"><strong>IMPORTANT:</strong> $1</div>');
    
    // Code blocks
    html = html.replace(/```(.*?)\n([\s\S]*?)```/gim, '<pre><code>$2</code></pre>');
    
    // Inline code
    html = html.replace(/`(.*?)`/gim, '<code>$1</code>');
    
    // Bulleted list items
    html = html.replace(/^\*\s(.*$)/gim, '<li>$1</li>');
    html = html.replace(/^-\s(.*$)/gim, '<li>$1</li>');
    
    // Line breaks
    html = html.replace(/\n$/gim, '<br>');
    
    return html;
}

// Initial polls
pollTelemetry();
setInterval(pollTelemetry, 2000);

// Default deliverable load
setTimeout(() => {
    // Trigger click on first tab to populate viewer
    const firstTab = document.querySelector('.deliverables-card .btn-tab');
    if (firstTab) firstTab.click();
}, 500);
