from flask import Flask, request, jsonify, session
from flask_cors import CORS
import numpy as np
import joblib
import os
from prediction_history_db import init_db, log_prediction, fetch_last
from login_db import init_auth_db, register_user, login_user, get_user_by_id
from datetime import timedelta

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = False  # Set to True in production with HTTPS
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)
app.config['SESSION_COOKIE_NAME'] = 'health_predictor_session'
CORS(app, supports_credentials=True, origins=['http://127.0.0.1:5000', 'http://localhost:5000'])

MODEL_DIR = "models"
# Targets supported by the backend. Keep in sync with train_model.py
MODEL_TARGETS = [
    "diabetes",
    "heart_disease",
    "stroke",
    "hypertension",
    "kidney_disease",
    "liver_disease",
    "cancer",
]

# container for loaded models
scaler = None
models = {}

def load_models():
    global scaler, models
    scaler_path = os.path.join(MODEL_DIR, "scaler.joblib")
    if not os.path.exists(scaler_path):
        raise FileNotFoundError(f"Scaler not found at {scaler_path}. Run train_model.py first.")

    scaler = joblib.load(scaler_path)
    print(f"Loaded scaler -> {scaler_path}")

    # Load each target model if present
    for target in MODEL_TARGETS:
        model_file = os.path.join(MODEL_DIR, f"{target}_model.joblib")
        if os.path.exists(model_file):
            try:
                models[target] = joblib.load(model_file)
                print(f"Loaded model for {target} -> {model_file}")
            except Exception as e:
                print(f"Failed to load {model_file}: {e}")
                models[target] = None
        else:
            print(f"Model file not found for {target}: {model_file}")
            models[target] = None

@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.json
    email = data.get('email', '').strip()
    password = data.get('password', '')
    
    if not email or not password:
        return jsonify({'success': False, 'message': 'Email and password required'}), 400
    
    success, message = register_user(email, password)
    return jsonify({'success': success, 'message': message})

@app.route('/api/login', methods=['POST'])
def api_login():
    print("Login request received")
    data = request.json
    print("Request data:", data)
    
    email = data.get('email', '').strip() if data else ''
    password = data.get('password', '') if data else ''
    
    print(f"Email provided: {email}")
    print(f"Password length: {len(password) if password else 0}")
    
    if not email or not password:
        print("Missing email or password")
        return jsonify({'success': False, 'message': 'Email and password required'}), 400
    
    success, user_id, message = login_user(email, password)
    print(f"Login attempt result - Success: {success}, User ID: {user_id}, Message: {message}")
    
    if success:
        session.permanent = True
        session['user_id'] = user_id
        session['user_email'] = message
        print("Session after login:", dict(session))
        return jsonify({'success': True, 'user_id': user_id, 'email': message})
    else:
        return jsonify({'success': False, 'message': message}), 401

@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({'success': True})

@app.route('/api/session', methods=['GET'])
def api_session():
    print("Session data:", dict(session))
    if 'user_id' in session:
        return jsonify({
            'logged_in': True,
            'user_id': session['user_id'],
            'email': session['user_email']
        })
    return jsonify({'logged_in': False})

@app.route('/api/predict', methods=['POST'])
def api_predict():
    print("\n=== Prediction Request ===")
    print("Current session:", dict(session))
    print("Request cookies:", dict(request.cookies))
    print("Request JSON data:", request.json)
    
    if 'user_id' not in session:
        print("No user_id in session!")
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    data = request.json
    
    try:
        # Validate Demographics
        gender = data.get('gender')
        if not gender or gender not in ['male', 'female']:
            return jsonify({'success': False, 'message': 'Please select a valid gender'}), 400

        age = float(data.get('age'))
        ethnicity = data.get('ethnicity')
        if not ethnicity:
            return jsonify({'success': False, 'message': 'Please select ethnicity'}), 400

        # Validate Vital Signs
        bmi = float(data.get('bmi'))
        systolic_bp = float(data.get('systolicBP'))
        diastolic_bp = float(data.get('diastolicBP'))

        # Validate Lab Values
        glucose = float(data.get('glucose'))
        total_cholesterol = float(data.get('totalCholesterol'))
        ldl = float(data.get('ldl'))
        hdl = float(data.get('hdl'))
        triglycerides = float(data.get('triglycerides'))

        # Get Medical History
        medical_history = {
            'previous_stroke': data.get('previousStroke', False),
            'heart_disease': data.get('heartDisease', False),
            'diabetes': data.get('diabetes', False),
            'kidney_disease': data.get('kidneyDisease', False),
            'liver_disease': data.get('liverDisease', False)
        }

        # Get Family History
        family_history = {
            'stroke': data.get('familyStroke', False),
            'hypertension': data.get('familyHypertension', False),
            'kidney': data.get('familyKidney', False),
            'liver': data.get('familyLiver', False),
            'cancer': data.get('familyCancer', False)
        }

        # Get Lifestyle Factors
        smoking_status = data.get('smokingStatus')
        physical_activity = data.get('physicalActivity')
        alcohol_consumption = data.get('alcoholConsumption')
        model_choice = data.get('model', 'diabetes')
        
        print("\nValidated input values:")
        print(f"Demographics: {gender}, {age}, {ethnicity}")
        print(f"Vital Signs: BMI={bmi}, BP={systolic_bp}/{diastolic_bp}")
        print(f"Lab Values: Glucose={glucose}, TC={total_cholesterol}, LDL={ldl}, HDL={hdl}, TG={triglycerides}")
        print(f"Medical History: {medical_history}")
        print(f"Family History: {family_history}")
        print(f"Lifestyle: Smoking={smoking_status}, Activity={physical_activity}, Alcohol={alcohol_consumption}")
        print(f"Model Choice: {model_choice}")
        
    except (ValueError, TypeError) as e:
        print(f"\nError parsing input values: {str(e)}")
        return jsonify({'success': False, 'message': 'Invalid input values. Please ensure all fields contain valid numbers.'}), 400
    
    features = {
        # Demographics
        'gender': gender,
        'age': age,
        'ethnicity': ethnicity,
        
        # Vital Signs
        'bmi': bmi,
        'systolic_bp': systolic_bp,
        'diastolic_bp': diastolic_bp,
        
        # Lab Values
        'glucose': glucose,
        'total_cholesterol': total_cholesterol,
        'ldl': ldl,
        'hdl': hdl,
        'triglycerides': triglycerides,
        
        # Medical History
        'medical_history': medical_history,
        
        # Family History
        'family_history': family_history,
        
        # Lifestyle
        'smoking_status': smoking_status,
        'physical_activity': physical_activity,
        'alcohol_consumption': alcohol_consumption
    }
    
    try:
        print("\nPreparing data for model:")
        # Convert gender to numeric
        gender_numeric = 1 if gender == 'male' else 0
        
        # Use core features compatible with existing models
        X = np.array([[
            gender_numeric, 
            age, 
            bmi, 
            glucose, 
            total_cholesterol, 
            systolic_bp
        ]])
        print(f"Input array shape: {X.shape}")
        print(f"Input array values: {X}")
        
        Xs = scaler.transform(X)
        print(f"Scaled input shape: {Xs.shape}")
        print(f"Scaled input values: {Xs}")
        
        # select model from loaded models dict
        if model_choice not in models or models.get(model_choice) is None:
            print(f"\nError: Model {model_choice} not found in loaded models")
            return jsonify({'success': False, 'message': f'Model "{model_choice}" not loaded. Please contact support.'}), 400
            
    except Exception as e:
        print(f"\nError during data preparation: {str(e)}")
        return jsonify({'success': False, 'message': 'Error preparing data for prediction. Please try again.'}), 500

    model = models[model_choice]
    model_name = model_choice.replace('_', ' ').title()

    pred = model.predict(Xs)[0]
    
    if hasattr(model, "predict_proba"):
        proba = model.predict_proba(Xs)[0]
        if len(proba) == 2:
            prob = proba[1]
        else:
            prob = proba[0]
    else:
        prob = float(pred)
    
    label = "High Risk" if pred == 1 else "Low Risk"
    
    # Store core features for prediction logging
    core_features = {
        'age': age,
        'bmi': bmi,
        'glucose': glucose,
        'total_cholesterol': total_cholesterol,
        'blood_pressure': f"{systolic_bp}/{diastolic_bp}"
    }
    
    log_prediction(model_choice, core_features, prob, label, session['user_id'])
    
    # Prepare detailed risk factors for response
    risk_factors = []
    
    # Add medical history risk factors
    if medical_history['previous_stroke']:
        risk_factors.append("Previous stroke/TIA")
    if medical_history['heart_disease']:
        risk_factors.append("Heart disease")
    if medical_history['diabetes']:
        risk_factors.append("Diabetes")
    if medical_history['kidney_disease']:
        risk_factors.append("Kidney disease")
    if medical_history['liver_disease']:
        risk_factors.append("Liver disease")
    
    # Add lifestyle risk factors
    if smoking_status == 'current':
        risk_factors.append("Current smoker")
    if alcohol_consumption in ['moderate', 'heavy']:
        risk_factors.append("Elevated alcohol consumption")
    if physical_activity == 'sedentary':
        risk_factors.append("Sedentary lifestyle")
    
    # Add family history risk factors
    family_risks = []
    if family_history['stroke']:
        family_risks.append("stroke")
    if family_history['hypertension']:
        family_risks.append("hypertension")
    if family_history['kidney']:
        family_risks.append("kidney disease")
    if family_history['liver']:
        family_risks.append("liver disease")
    if family_history['cancer']:
        family_risks.append("cancer")
    
    if family_risks:
        risk_factors.append(f"Family history of: {', '.join(family_risks)}")
    
    return jsonify({
        'success': True,
        'model': model_name,
        'prediction': int(pred),
        'probability': float(prob),
        'label': label,
        'features': features,
        'risk_factors': risk_factors,
        'lab_values': {
            'lipid_panel': {
                'total_cholesterol': total_cholesterol,
                'ldl': ldl,
                'hdl': hdl,
                'triglycerides': triglycerides
            },
            'blood_pressure': {
                'systolic': systolic_bp,
                'diastolic': diastolic_bp
            },
            'glucose': glucose
        }
    })

@app.route('/api/history', methods=['GET'])
def api_history():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    rows = fetch_last(50, session['user_id'])
    
    history = []
    for row in rows:
        history.append({
            'id': row[0],
            'timestamp': row[1],
            'model': row[2],
            'age': row[3],
            'bmi': row[4],
            'glucose': row[5],
            'cholesterol': row[6],
            'blood_pressure': row[7],
            'probability': row[8],
            'label': row[9]
        })
    
    return jsonify({'success': True, 'history': history})

@app.route('/')
def index():
    return app.send_static_file('index.html')

if __name__ == '__main__':
    init_db()
    init_auth_db()
    load_models()
    print("[OK] Models loaded successfully!")
    print("Starting Flask server...")
    print("Open http://127.0.0.1:5000 in your browser")
    app.run(debug=True, host='0.0.0.0', port=5000)
