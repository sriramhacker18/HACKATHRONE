const API_BASE = '/api';

let currentUser = null;
let currentStep = 0;
let formSteps = [];

console.log('App.js is loading...');
document.addEventListener('DOMContentLoaded', async () => {
    console.log('DOM Content Loaded');
    await checkSession();
    console.log('Session checked');
    setupEventListeners();
    console.log('Event listeners set up');
});

async function checkSession() {
    console.log('Checking session...');
    try {
        console.log('Fetching session data...');
        const response = await fetch(`${API_BASE}/session`, {
            credentials: 'include'
        });
        console.log('Session response received:', response.status);
        const data = await response.json();
        console.log('Session data:', data);
        
        if (data.logged_in) {
            currentUser = {
                id: data.user_id,
                email: data.email
            };
            showAppPage();
        } else {
            showLoginPage();
        }
    } catch (error) {
        console.error('Session check failed:', error);
        showLoginPage();
    }
}

function setupEventListeners() {
    console.log('Setting up event listeners');
    // Login / Auth
    document.getElementById('loginBtn')?.addEventListener('click', (e) => { e.preventDefault(); handleLogin(); });
    document.getElementById('registerBtn')?.addEventListener('click', (e) => { e.preventDefault(); handleRegister(); });
    document.getElementById('logoutBtn')?.addEventListener('click', handleLogout);

    // Prediction form
    const predictionForm = document.getElementById('predictionForm');
    if (predictionForm) {
        predictionForm.addEventListener('submit', (e) => {
            console.log('Form submitted via predictionForm submit event');
            handlePredict(e);
        });
    }

    // History / utility buttons
    document.getElementById('refreshBtn')?.addEventListener('click', loadHistory);
    document.getElementById('clearBtn')?.addEventListener('click', clearForm);

    // Input key handling for login form
    document.getElementById('loginEmail')?.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') { document.getElementById('loginPassword')?.focus(); }
    });
    document.getElementById('loginPassword')?.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') { handleLogin(); }
    });

    // Multi-step form controls
    formSteps = Array.from(document.querySelectorAll('.form-step')) || [];
    currentStep = 0;
    showStep(currentStep);

    document.getElementById('nextStepBtn')?.addEventListener('click', (e) => {
        e.preventDefault();
        if (currentStep < formSteps.length - 1) {
            currentStep += 1;
            showStep(currentStep);
        }
    });

    document.getElementById('prevStepBtn')?.addEventListener('click', (e) => {
        e.preventDefault();
        if (currentStep > 0) {
            currentStep -= 1;
            showStep(currentStep);
        }
    });

    // Submit button in wizard should trigger the form submit
    document.getElementById('submitBtn')?.addEventListener('click', (e) => {
        e.preventDefault();
        if (predictionForm) {
            // requestSubmit is preferred when available (fires form validation)
            if (typeof predictionForm.requestSubmit === 'function') {
                predictionForm.requestSubmit();
            } else {
                // Fallback: dispatch a submit event
                predictionForm.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
            }
        }
    });

    // Result page back button
    document.getElementById('resultBackBtn')?.addEventListener('click', (e) => {
        e.preventDefault();
        document.getElementById('resultPage').style.display = 'none';
        document.getElementById('appPage').style.display = 'block';
    });
}

// Show a specific step of the multi-step form
function showStep(index) {
    if (!formSteps || formSteps.length === 0) return;
    formSteps.forEach((stepEl, idx) => {
        stepEl.style.display = (idx === index) ? 'block' : 'none';
    });

    // controls visibility
    const prevBtn = document.getElementById('prevStepBtn');
    const nextBtn = document.getElementById('nextStepBtn');
    const submitBtn = document.getElementById('submitBtn');

    if (prevBtn) prevBtn.style.display = index === 0 ? 'none' : 'inline-block';
    if (nextBtn) nextBtn.style.display = index === formSteps.length - 1 ? 'none' : 'inline-block';
    if (submitBtn) submitBtn.style.display = index === formSteps.length - 1 ? 'inline-block' : 'none';
}

function clearForm() {
    document.getElementById('predictionForm').reset();
    updateStatus('Form cleared');
}

function showLoginPage() {
    document.getElementById('loginPage').style.display = 'flex';
    document.getElementById('appPage').style.display = 'none';
}

function showAppPage() {
    document.getElementById('loginPage').style.display = 'none';
    document.getElementById('appPage').style.display = 'block';
    document.getElementById('userEmail').textContent = `Logged in as: ${currentUser.email}`;
    loadHistory();
    updateStatus('Ready');
}

async function handleLogin() {
    console.log('Login button clicked');
    const email = document.getElementById('loginEmail').value.trim();
    const password = document.getElementById('loginPassword').value;
    
    console.log('Login attempt with email:', email);
    
    if (!email || !password) {
        console.log('Email or password missing');
        showLoginStatus('Please enter both email and password', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            credentials: 'include',
            body: JSON.stringify({ email, password })
        });
        
        const data = await response.json();
        
        if (data.success) {
            currentUser = {
                id: data.user_id,
                email: data.email
            };
            showLoginStatus('Login successful!', 'success');
            setTimeout(() => {
                showAppPage();
            }, 500);
        } else {
            showLoginStatus(data.message || 'Login failed', 'error');
        }
    } catch (error) {
        console.error('Login error:', error);
        showLoginStatus('Login failed. Please try again.', 'error');
    }
}

async function handleRegister() {
    const email = document.getElementById('loginEmail').value.trim();
    const password = document.getElementById('loginPassword').value;
    
    if (!email || !password) {
        showLoginStatus('Please enter both email and password', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/register`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            credentials: 'include',
            body: JSON.stringify({ email, password })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showLoginStatus('Registration successful! Please login.', 'success');
            document.getElementById('loginPassword').value = '';
        } else {
            showLoginStatus(data.message || 'Registration failed', 'error');
        }
    } catch (error) {
        console.error('Registration error:', error);
        showLoginStatus('Registration failed. Please try again.', 'error');
    }
}

async function handleLogout() {
    try {
        await fetch(`${API_BASE}/logout`, {
            method: 'POST',
            credentials: 'include'
        });
        
        currentUser = null;
        document.getElementById('loginEmail').value = '';
        document.getElementById('loginPassword').value = '';
        showLoginPage();
        showLoginStatus('Logged out successfully', 'success');
    } catch (error) {
        console.error('Logout error:', error);
    }
}

async function handlePredict(event) {
    console.log('Form submission started');
    event.preventDefault();
    
    // Collect form data
    const formData = {
        // Demographics
        gender: document.getElementById('gender').value,
        age: parseFloat(document.getElementById('age').value),
        ethnicity: document.getElementById('ethnicity').value,

        // Medical History
        previousStroke: document.getElementById('previousStroke').checked,
        heartDisease: document.getElementById('heartDisease').checked,
        diabetes: document.getElementById('diabetes').checked,
        kidneyDisease: document.getElementById('kidneyDisease').checked,
        liverDisease: document.getElementById('liverDisease').checked,

        // Family History
        familyStroke: document.getElementById('familyStroke').checked,
        familyHypertension: document.getElementById('familyHypertension').checked,
        familyKidney: document.getElementById('familyKidney').checked,
        familyLiver: document.getElementById('familyLiver').checked,
        familyCancer: document.getElementById('familyCancer').checked,

        // Vital Signs
        bmi: parseFloat(document.getElementById('bmi').value),
        systolicBP: parseFloat(document.getElementById('systolicBP').value),
        diastolicBP: parseFloat(document.getElementById('diastolicBP').value),

        // Lab Values
        glucose: parseFloat(document.getElementById('glucose').value),
        totalCholesterol: parseFloat(document.getElementById('totalCholesterol').value),
        ldl: parseFloat(document.getElementById('ldl').value),
        hdl: parseFloat(document.getElementById('hdl').value),
        triglycerides: parseFloat(document.getElementById('triglycerides').value),

        // Lifestyle Factors
        smokingStatus: document.getElementById('smokingStatus').value,
        physicalActivity: document.getElementById('physicalActivity').value,
        alcoholConsumption: document.getElementById('alcoholConsumption').value,

        // Model Selection
        model: document.getElementById('model').value
    };
    // Log each form value individually for clarity (use current input IDs)
    console.log('Raw form values:', {
        age: document.getElementById('age')?.value,
        bmi: document.getElementById('bmi')?.value,
        glucose: document.getElementById('glucose')?.value,
        totalCholesterol: document.getElementById('totalCholesterol')?.value,
        systolicBP: document.getElementById('systolicBP')?.value,
        diastolicBP: document.getElementById('diastolicBP')?.value,
        model: document.getElementById('model')?.value
    });
    
    // Log the parsed form data with proper formatting
    console.log('Parsed form data:', JSON.stringify(formData, null, 2));
    
    // First check if gender is selected
    if (!formData.gender) {
        console.error('Gender not selected');
        updateStatus('Please select a gender');
        return;
    }

    // Then check if any required fields are empty
    const emptyFields = Object.entries(formData)
        .filter(([key, val]) => !['model', 'gender'].includes(key) && (val === '' || val === null || val === undefined))
        .map(([key]) => key);
    
    if (emptyFields.length > 0) {
        console.error('Empty fields found:', emptyFields);
        updateStatus('Please fill in all required fields');
        return;
    }

    // Then check if any numeric fields have invalid values
    // Only validate fields that should be numeric
    const numericFields = ['age','bmi','systolicBP','diastolicBP','glucose','totalCholesterol','ldl','hdl','triglycerides'];
    const invalidFields = numericFields.filter(key => {
        const val = formData[key];
        return (typeof val !== 'number') || isNaN(val) || val <= 0;
    });
    
    if (invalidFields.length > 0) {
        console.error('Invalid numeric values in fields:', invalidFields);
        updateStatus('Please enter valid positive numbers for: ' + invalidFields.join(', '));
        return;
    }
    
    updateStatus('Analyzing health data...');
    
    try {
        console.log('Sending request to:', `${API_BASE}/predict`);
        console.log('Request body:', JSON.stringify(formData, null, 2));
        
        const response = await fetch(`${API_BASE}/predict`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            credentials: 'include',
            body: JSON.stringify(formData)
        });
        
        console.log('Response status:', response.status);
        
        const data = await response.json();
        console.log('Received response:', data);
        
        if (data.success) {
            console.log('Calling displayPrediction with:', data);
            displayPrediction(data);
            loadHistory();
            updateStatus('Analysis complete');
        } else {
            console.error('Prediction failed:', data.message);
            updateStatus(data.message || 'Prediction failed');
        }
    } catch (error) {
        console.error('Prediction error:', error);
        updateStatus('Prediction failed. Please try again.');
    }
}

function displayPrediction(data) {
    console.log('Starting displayPrediction with data:', data);
    // Write results into both the right-panel result box and the standalone result page
    const resultBox = document.getElementById('resultBox');
    const resultBoxPage = document.getElementById('resultBoxPage');
    console.log('Found resultBox element:', resultBox, 'resultBoxPage:', resultBoxPage);
    const probability = ((data.probability || 0) * 100).toFixed(2);
    const riskClass = data.prediction === 1 ? 'high-risk' : 'low-risk';
    const riskIcon = data.prediction === 1 ? 'fa-exclamation-triangle' : 'fa-check-circle';
    console.log('Calculated values:', { probability, riskClass, riskIcon });
    const html = `
        <h3><i class="fas ${riskIcon}"></i> ${data.model} Analysis</h3>
        
        <!-- Risk Assessment -->
        <div class="result-section">
            <p><strong>Risk Assessment:</strong> <span class="${riskClass}">${data.label}</span></p>
            <p><strong>Confidence Level:</strong> ${probability}%</p>
            <div style="width: 100%; background: rgba(0,0,0,0.3); border-radius: 10px; height: 10px; margin: 15px 0;">
                <div style="width: ${probability}%; background: ${data.prediction === 1 ? 'linear-gradient(90deg, #ff6b6b, #ff8e53)' : 'linear-gradient(90deg, #00ffc8, #00d4ff)'}; height: 100%; border-radius: 10px; transition: width 1s ease;"></div>
            </div>
        </div>
        <hr>
        
        <!-- Demographics -->
        <div class="result-section">
            <h4><i class="fas fa-user"></i> Demographics</h4>
            <div class="metrics-grid">
                <p><i class="fas fa-venus-mars"></i> <strong>Gender:</strong> ${data.features.gender.charAt(0).toUpperCase() + data.features.gender.slice(1)}</p>
                <p><i class="fas fa-birthday-cake"></i> <strong>Age:</strong> ${data.features.age} yrs</p>
                <p><i class="fas fa-globe"></i> <strong>Ethnicity:</strong> ${data.features.ethnicity.charAt(0).toUpperCase() + data.features.ethnicity.slice(1)}</p>
                <p><i class="fas fa-weight"></i> <strong>BMI:</strong> ${data.features.bmi}</p>
            </div>
        </div>
        
        <!-- Lab Values -->
        <div class="result-section">
            <h4><i class="fas fa-flask"></i> Laboratory Values</h4>
            <div class="metrics-grid">
                <div class="lab-value">
                    <strong>Blood Pressure:</strong>
                    <span>${data.lab_values?.blood_pressure?.systolic || ''}/${data.lab_values?.blood_pressure?.diastolic || ''} mmHg</span>
                </div>
                <div class="lab-value">
                    <strong>Glucose:</strong>
                    <span>${data.lab_values?.glucose || ''} mg/dL</span>
                </div>
                <div class="lab-panel">
                    <strong>Lipid Panel:</strong>
                    <ul>
                        <li>Total: ${data.lab_values?.lipid_panel?.total_cholesterol || ''} mg/dL</li>
                        <li>LDL: ${data.lab_values?.lipid_panel?.ldl || ''} mg/dL</li>
                        <li>HDL: ${data.lab_values?.lipid_panel?.hdl || ''} mg/dL</li>
                        <li>Triglycerides: ${data.lab_values?.lipid_panel?.triglycerides || ''} mg/dL</li>
                    </ul>
                </div>
            </div>
        </div>
        
        <!-- Risk Factors -->
        ${data.risk_factors.length > 0 ? `
        <div class="result-section">
            <h4><i class="fas fa-exclamation-triangle"></i> Risk Factors</h4>
            <ul class="risk-factors-list">
                ${data.risk_factors.map(factor => `<li>${factor}</li>`).join('')}
            </ul>
        </div>
        ` : ''}
        
        <!-- Lifestyle -->
        <div class="result-section">
            <h4><i class="fas fa-running"></i> Lifestyle Factors</h4>
            <div class="metrics-grid">
                <p><i class="fas fa-smoking"></i> <strong>Smoking:</strong> ${String(data.features?.smoking_status || '').charAt(0).toUpperCase() + String(data.features?.smoking_status || '').slice(1)}</p>
                <p><i class="fas fa-walking"></i> <strong>Activity:</strong> ${String(data.features?.physical_activity || '').charAt(0).toUpperCase() + String(data.features?.physical_activity || '').slice(1)}</p>
                <p><i class="fas fa-wine-glass"></i> <strong>Alcohol:</strong> ${String(data.features?.alcohol_consumption || '').charAt(0).toUpperCase() + String(data.features?.alcohol_consumption || '').slice(1)}</p>
            </div>
        </div>
    `;

    // write to right-panel box if present
    try {
        if (resultBox) resultBox.innerHTML = html;
        if (resultBoxPage) resultBoxPage.innerHTML = html;
    } catch (err) {
        console.error('Error writing result HTML:', err);
    }

    // Switch to result page view (separate page) if available
    const resultPage = document.getElementById('resultPage');
    const appPage = document.getElementById('appPage');
    if (resultPage && appPage) {
        appPage.style.display = 'none';
        resultPage.style.display = 'block';
    }

}
async function loadHistory() {
    updateStatus('Loading prediction history...');
    
    try {
        const response = await fetch(`${API_BASE}/history`, {
            credentials: 'include'
        });
        console.log('History endpoint response status:', response.status);
        const data = await response.json();
        console.log('History endpoint response body:', data);

        if (!data || !Array.isArray(data.history)) {
            console.error('Malformed history response, expected { success: true, history: [] } or history array', data);
            updateStatus('Failed to load history (malformed response)');
            return;
        }

        console.log(`displaying ${data.history.length} history rows`);
        displayHistory(data.history);
        updateStatus(`Loaded ${data.history.length} predictions`);
    } catch (error) {
        console.error('History load error:', error);
        updateStatus('Failed to load history');
    }
}

function displayHistory(history) {
    const tbody = document.getElementById('historyBody');
    console.log('displayHistory called, history length:', Array.isArray(history) ? history.length : 'not-array', 'tbody element:', tbody);

    if (!tbody) {
        console.error('historyBody element not found in DOM. Ensure #historyBody exists in index.html');
        return;
    }

    if (!Array.isArray(history) || history.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="empty-state-text"><i class="fas fa-inbox"></i> No prediction history yet.</td></tr>';
        updateStats(history || []);
        return;
    }

    try {
        const rowsHtml = history.map(item => {
            // Defensive checks for item fields
            const timestamp = item.timestamp || item[1] || '';
            const date = timestamp ? new Date(timestamp) : null;
            const formattedDate = date && !isNaN(date) ? date.toLocaleString() : (timestamp || '');
            const probability = (typeof item.probability === 'number') ? (item.probability * 100).toFixed(1) : (item[8] ? (item[8] * 100).toFixed(1) : '0.0');
            const model = item.model || item[2] || '';
            const label = item.label || item[9] || '';
            const id = item.id || item[0] || '';

            return `
                <tr>
                    <td>${id}</td>
                    <td>${formattedDate}</td>
                    <td>${model}</td>
                    <td>${probability}%</td>
                    <td>${label}</td>
                </tr>
            `;
        }).join('');

        console.log('Generated history HTML length:', rowsHtml.length, 'preview:', rowsHtml.slice(0,200));
        tbody.innerHTML = rowsHtml;
    } catch (err) {
        console.error('Error rendering history rows:', err);
        tbody.innerHTML = '<tr><td colspan="5" class="empty-state-text"><i class="fas fa-inbox"></i> Failed to render history.</td></tr>';
    }

    updateStats(history);
}

function updateStats(history) {
    const totalPredictions = history.length;
    const highRiskCount = history.filter(item => item.label === 'High Risk').length;
    const lowRiskCount = history.filter(item => item.label === 'Low Risk').length;
    
    let avgRisk = 0;
    if (totalPredictions > 0) {
        const totalProb = history.reduce((sum, item) => sum + item.probability, 0);
        avgRisk = ((totalProb / totalPredictions) * 100).toFixed(1);
    }
    
    document.getElementById('totalPredictions').textContent = totalPredictions;
    document.getElementById('highRiskCount').textContent = highRiskCount;
    document.getElementById('lowRiskCount').textContent = lowRiskCount;
    document.getElementById('avgRisk').textContent = avgRisk + '%';
}

function showLoginStatus(message, type) {
    const statusEl = document.getElementById('loginStatus');
    statusEl.textContent = message;
    statusEl.className = `status-message ${type}`;
}

function updateStatus(message) {
    document.getElementById('statusBar').textContent = message;
}
