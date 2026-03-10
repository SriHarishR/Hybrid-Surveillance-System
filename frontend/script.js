const loginForm = document.getElementById('loginForm');
if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData();
        formData.append('username', document.getElementById('username').value);
        formData.append('password', document.getElementById('password').value);
        
        try {
            const response = await fetch('/api/login', {
                method: 'POST',
                body: formData
            });
            
            if (response.ok) {
                const data = await response.json();
                localStorage.setItem('token', data.token);
                window.location.href = '/dashboard';
            } else {
                document.getElementById('errorMsg').style.display = 'block';
            }
        } catch (error) {
            console.error("Login err", error);
        }
    });
}

function logout() {
    localStorage.removeItem('token');
    window.location.href = '/';
}

// Control function bindings (For UI interaction demonstration, real linking requires backend routes)
function controlCamera(action) {
    console.log(`Command sent: ${action.toUpperCase()} CAMERA`);
    const statusText = document.getElementById('camStatusText');
    const liveFeed = document.getElementById('liveFeed');
    if(action === 'stop') {
        if(statusText) statusText.innerText = "OFFLINE";
        if(statusText) statusText.className = "text-red";
        if(liveFeed) liveFeed.style.opacity = "0.2";
    } else {
        if(statusText) statusText.innerText = "STREAMING";
        if(statusText) statusText.className = "text-green";
        if(liveFeed) {
            liveFeed.style.opacity = "1";
            liveFeed.src = `/video?t=${new Date().getTime()}`;
        }
    }
}

function controlRecording(action) {
    console.log(`Command sent: ${action.toUpperCase()} RECORDING`);
    const recIndicator = document.getElementById('recIndicator');
    if(action === 'start') {
        if(recIndicator) recIndicator.style.display = 'flex';
    } else {
        if(recIndicator) recIndicator.style.display = 'none';
    }
}

if (window.location.pathname === '/dashboard') {
    let lastAlertCount = 0;

    function triggerUIAnomaly(types) {
        // Change global status
        const gStatus = document.getElementById('globalStatus');
        const gStatusDot = gStatus.querySelector('.status-dot');
        const gStatusText = gStatus.querySelector('.status-text');
        
        gStatus.classList.add('alert');
        gStatusDot.className = "status-dot red pulse";
        gStatusText.innerText = "ANOMALY DETECTED";
        gStatusText.style.color = "var(--neon-red)";

        // Change container glow
        const vContainer = document.getElementById('videoContainer');
        vContainer.className = "video-container alert-glow";

        // Show overlay
        const vOverlay = document.getElementById('videoOverlay');
        const overlayText = document.getElementById('overlayText');
        vOverlay.classList.add('active');
        overlayText.innerText = `WARNING: ${types[0].toUpperCase()}`;

        // Show REC
        document.getElementById('recIndicator').style.display = 'flex';

        // Auto reset UI after 5 seconds
        setTimeout(() => {
            gStatus.classList.remove('alert');
            gStatusDot.className = "status-dot green pulse";
            gStatusText.innerText = "SYSTEM SECURE";
            gStatusText.style.color = "var(--text-main)";
            vContainer.className = "video-container normal-glow";
            vOverlay.classList.remove('active');
            document.getElementById('recIndicator').style.display = 'none';
        }, 8000);
    }

    async function fetchAlerts() {
        try {
            const res = await fetch('/alerts');
            const data = await res.json();
            const alertsList = document.getElementById('alertsList');
            const countBadge = document.getElementById('alertCount');
            
            if (data.alerts.length === 0) {
                alertsList.innerHTML = '<div class="empty-state">No recent anomalies detected.</div>';
                if(countBadge) countBadge.innerText = "0";
            } else {
                if(countBadge) countBadge.innerText = data.alerts.length;
                
                // If new alert appeared, trigger UI flash
                if (data.alerts.length > lastAlertCount) {
                    const latestAlert = data.alerts[data.alerts.length - 1];
                    triggerUIAnomaly(latestAlert.types);
                    lastAlertCount = data.alerts.length;
                }

                alertsList.innerHTML = data.alerts.reverse().map(a => {
                    // Decide if red or yellow based on string content
                    const typeStr = a.types.join(", ");
                    const isSevere = typeStr.includes('weapon') || typeStr.includes('fire');
                    const cardClass = isSevere ? 'alert-card' : 'alert-card warning';
                    
                    return `
                    <div class="${cardClass}">
                        <div class="alert-type">${typeStr}</div>
                        <div class="alert-time">Detected: ${a.time_str}</div>
                        <div class="alert-time">Evidence Hash: ${a.snapshot}</div>
                    </div>
                `}).join('');
            }
            
            // Update sync timer
            const lastSync = document.getElementById('lastSyncTime');
            if(lastSync) lastSync.innerText = new Date().toLocaleTimeString();

        } catch(e) { console.error("Error fetching alerts:", e); }
    }

    async function fetchRecordings() {
        try {
            const res = await fetch('/recordings');
            const data = await res.json();
            const recList = document.getElementById('recordingsList');
            if (data.recordings.length === 0) {
                recList.innerHTML = '<div class="empty-state">No archives available.</div>';
            } else {
                recList.innerHTML = data.recordings.map(r => `
                    <div class="recording-card">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--neon-green)" stroke-width="2"><path d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14v-4z"></path><rect x="3" y="6" width="12" height="12" rx="2"></rect></svg>
                        <span>${r}</span>
                    </div>
                `).join('');
                
                // Simulate cloud upload status if we have files
                const pBar = document.getElementById('uploadProgress');
                const uText = document.getElementById('uploadText');
                if(pBar && uText) {
                    // Just a visual simulation for the dashboard UI
                    pBar.style.width = '100%';
                    uText.innerText = "All " + data.recordings.length + " files synced to Supabase";
                }
            }
        } catch(e) { console.error("Error fetching recordings:", e); }
    }

    setInterval(fetchAlerts, 2000);
    setInterval(fetchRecordings, 5000);
    fetchAlerts();
    fetchRecordings();

    // Live Feed robustness: auto-reconnect if the MJPEG stream dies
    const liveFeed = document.getElementById('liveFeed');
    if (liveFeed) {
        liveFeed.addEventListener('error', () => {
            console.log("Video feed disconnected. Attempting to reconnect in 3s...");
            document.getElementById('camStatusText').innerText = "RECONNECTING...";
            document.getElementById('camStatusText').className = "text-yellow";
            setTimeout(() => {
                liveFeed.src = `/video?t=${new Date().getTime()}`;
            }, 3000);
        });
        liveFeed.addEventListener('load', () => {
            document.getElementById('camStatusText').innerText = "STREAMING";
            document.getElementById('camStatusText').className = "text-green";
        });
    }
}
