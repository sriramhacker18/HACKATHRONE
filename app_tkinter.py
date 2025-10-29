"""
Tkinter GUI for Health Risk Predictor (supports multiple disease models).
Run after you have trained and saved models with train_model.py.
"""
import tkinter as tk
from tkinter import ttk, messagebox
import joblib
import numpy as np
from prediction_history_db import init_db, log_prediction, fetch_last
from login_db import init_auth_db, register_user, login_user, get_user_by_id
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, "models")

# supported targets - keep in sync with train_model.py
MODEL_TARGETS = [
	"diabetes",
	"heart_disease",
	"stroke",
	"hypertension",
	"kidney_disease",
	"liver_disease",
	"cancer",
]

def load_models():
	scaler_path = os.path.join(MODEL_DIR, "scaler.joblib")
	if not os.path.exists(scaler_path):
		raise FileNotFoundError(f"Scaler not found at {scaler_path}. Run train_model.py first.")

	scaler = joblib.load(scaler_path)

	models = {}
	for target in MODEL_TARGETS:
		p = os.path.join(MODEL_DIR, f"{target}_model.joblib")
		if os.path.exists(p):
			try:
				models[target] = joblib.load(p)
			except Exception:
				models[target] = None
		else:
			models[target] = None

	return scaler, models


class LoginWindow:
	def __init__(self, root):
		self.root = root
		self.root.title("Login - Health Risk Predictor")
		self.root.attributes('-fullscreen', True)
		self.root.bind('<Escape>', lambda e: self.root.quit())
		self.root.configure(bg='black')
        
		self.user_id = None
		self.user_email = None
        
		# Configure style
		style = ttk.Style()
		style.theme_use('clam')
		style.configure('.', background='black', foreground='white', fieldbackground='#1a1a1a', bordercolor='white')
		style.configure('TFrame', background='black')
		style.configure('TLabel', background='black', foreground='white', font=('Arial', 11))
		style.configure('TButton', background='#333333', foreground='white', bordercolor='white', font=('Arial', 11))
		style.map('TButton', background=[('active', '#555555')])
		style.configure('TEntry', fieldbackground='#1a1a1a', foreground='white', bordercolor='white')
        
		self.create_login_widgets()
		init_db()
		init_auth_db()
    
	def create_login_widgets(self):
		# Main container
		main_frame = tk.Frame(self.root, bg='black')
		main_frame.place(relx=0.5, rely=0.5, anchor='center')
        
		# Title
		title = tk.Label(main_frame, text="Intelligent System for Disease Forecasting", 
						font=('Arial', 28, 'bold'), bg='black', fg='white')
		title.pack(pady=(0, 10))
        
		subtitle = tk.Label(main_frame, text="User Authentication", 
						   font=('Arial', 16, 'italic'), bg='black', fg='#888888')
		subtitle.pack(pady=(0, 40))
        
		# Login frame
		login_frame = tk.Frame(main_frame, bg='#1a1a1a', relief='solid', borderwidth=2)
		login_frame.pack(padx=40, pady=20)
        
		# Email
		tk.Label(login_frame, text="Email:", font=('Arial', 12), bg='#1a1a1a', fg='white').grid(
			row=0, column=0, sticky='e', padx=20, pady=(30, 15))
		self.email_entry = ttk.Entry(login_frame, width=30, font=('Arial', 12))
		self.email_entry.grid(row=0, column=1, padx=20, pady=(30, 15))
        
		# Password
		tk.Label(login_frame, text="Password:", font=('Arial', 12), bg='#1a1a1a', fg='white').grid(
			row=1, column=0, sticky='e', padx=20, pady=15)
		self.password_entry = ttk.Entry(login_frame, width=30, font=('Arial', 12), show='*')
		self.password_entry.grid(row=1, column=1, padx=20, pady=15)
        
		# Buttons
		button_frame = tk.Frame(login_frame, bg='#1a1a1a')
		button_frame.grid(row=2, column=0, columnspan=2, pady=(20, 30))
        
		login_btn = ttk.Button(button_frame, text="Login", command=self.login)
		login_btn.pack(side='left', padx=10, ipadx=20, ipady=5)
        
		register_btn = ttk.Button(button_frame, text="Register", command=self.register)
		register_btn.pack(side='left', padx=10, ipadx=20, ipady=5)
        
		exit_btn = ttk.Button(button_frame, text="Exit", command=self.exit_app)
		exit_btn.pack(side='left', padx=10, ipadx=20, ipady=5)
        
		# Status
		self.status_label = tk.Label(main_frame, text="", font=('Arial', 10), 
									 bg='black', fg='#ff6666')
		self.status_label.pack(pady=10)
        
		# Bind Enter key
		self.email_entry.bind('<Return>', lambda e: self.password_entry.focus())
		self.password_entry.bind('<Return>', lambda e: self.login())
    
	def login(self):
		email = self.email_entry.get().strip()
		password = self.password_entry.get()
        
		if not email or not password:
			self.status_label.config(text="Please enter both email and password", fg='#ff6666')
			return
        
		success, user_id, message = login_user(email, password)
        
		if success:
			self.user_id = user_id
			self.user_email = email
			self.open_main_app()
		else:
			self.status_label.config(text=message, fg='#ff6666')
			self.password_entry.delete(0, 'end')
    
	def register(self):
		email = self.email_entry.get().strip()
		password = self.password_entry.get()
        
		if not email or not password:
			self.status_label.config(text="Please enter both email and password", fg='#ff6666')
			return
        
		success, message = register_user(email, password)
        
		if success:
			self.status_label.config(text="Registration successful! Please login.", fg='#00ff00')
			self.password_entry.delete(0, 'end')
		else:
			self.status_label.config(text=message, fg='#ff6666')
    
	def open_main_app(self):
		self.root.destroy()
		root = tk.Tk()
		app = App(root, self.user_id, self.user_email)
		root.mainloop()
    
	def exit_app(self):
		"""Exit the application"""
		self.root.quit()
		self.root.destroy()


class App:
	def __init__(self, root, user_id, user_email):
		self.root = root
		self.user_id = user_id
		self.user_email = user_email
		self.root.title("HackThrone — Health Risk Predictor 🩺")
        
		# Fullscreen mode
		self.root.attributes('-fullscreen', True)
		self.root.bind('<Escape>', lambda e: self.root.attributes('-fullscreen', False))
		self.root.bind('<F11>', lambda e: self.root.attributes('-fullscreen', True))
        
		# Black background and white foreground
		self.root.configure(bg='black')
        
		# Configure style for dark theme
		style = ttk.Style()
		style.theme_use('clam')
		style.configure('.', background='black', foreground='white', fieldbackground='#1a1a1a', bordercolor='white')
		style.configure('TFrame', background='black')
		style.configure('TLabel', background='black', foreground='white')
		style.configure('TButton', background='#333333', foreground='white', bordercolor='white')
		style.map('TButton', background=[('active', '#555555')])
		style.configure('TEntry', fieldbackground='#1a1a1a', foreground='white', bordercolor='white')
		style.configure('TCombobox', fieldbackground='#1a1a1a', foreground='white', bordercolor='white', arrowcolor='white')
		style.configure('Treeview', background='#1a1a1a', foreground='white', fieldbackground='#1a1a1a')
		style.configure('Treeview.Heading', background='#333333', foreground='white')
        
		self.create_widgets()
		init_db()
		try:
			self.scaler, self.models = load_models()
			loaded = [k for k,v in self.models.items() if v is not None]
			self.status_var.set(f"Models loaded: {', '.join(loaded) or 'none'} | User: {self.user_email}")
		except Exception as e:
			self.scaler = None
			self.models = {k: None for k in MODEL_TARGETS}
			self.status_var.set(f"Model load failed: {e}")

	def create_widgets(self):
		# Main title
		title = tk.Label(self.root, text="Intelligent System for Disease Forecasting from Medical Records", 
						font=('Arial', 26, 'bold'), bg='black', fg='white', pady=30)
		title.pack()
        
		# User info and logout
		user_frame = tk.Frame(self.root, bg='black')
		user_frame.pack()
        
		user_label = tk.Label(user_frame, text=f"Logged in as: {self.user_email}", 
							 font=('Arial', 12), bg='black', fg='#00ff00')
		user_label.pack(side='left', padx=10)
        
		logout_btn = ttk.Button(user_frame, text="Logout", command=self.logout)
		logout_btn.pack(side='left', padx=10)
        
		# Subtitle
		subtitle = tk.Label(self.root, text="AI-Powered Health Risk Assessment", 
						   font=('Arial', 14, 'italic'), bg='black', fg='#888888')
		subtitle.pack()
        
		frame = ttk.Frame(self.root, padding=20)
		frame.pack(fill="both", expand=True, pady=(50, 20))
        
		# Center the frame
		frame.grid_columnconfigure(0, weight=1)
		frame.grid_columnconfigure(1, weight=0)
		frame.grid_columnconfigure(2, weight=0)
		frame.grid_columnconfigure(3, weight=1)
		frame.grid_rowconfigure(0, weight=1)

		# Inputs - centered with better alignment
		left = ttk.Frame(frame)
		left.grid(row=0, column=1, sticky="n", padx=30)
        
		# Input section header
		input_header = tk.Label(left, text="Patient Health Metrics", 
							   font=('Arial', 16, 'bold'), bg='black', fg='#00ff00')
		input_header.grid(row=0, column=0, columnspan=2, pady=(0, 20))

		labels = ["Age", "BMI", "Glucose", "Cholesterol", "Blood Pressure"]
		self.entries = {}
        
		# Set consistent column widths
		left.grid_columnconfigure(0, minsize=150)
		left.grid_columnconfigure(1, minsize=250)
        
		for i, label in enumerate(labels):
			label_widget = ttk.Label(left, text=label + ":", font=('Arial', 11))
			label_widget.grid(row=i+1, column=0, sticky="e", pady=10, padx=(0, 15))
			e = ttk.Entry(left, width=25, font=('Arial', 11))
			e.grid(row=i+1, column=1, pady=10, sticky="ew")
			self.entries[label.lower().replace(" ", "_")] = e

		# Model selector with better styling - map display names to keys
		ttk.Label(left, text="Model:", font=('Arial', 11)).grid(row=7, column=0, sticky="e", pady=15, padx=(0, 15))
		self.model_var = tk.StringVar(value="diabetes")
		display_names = [k.replace('_',' ').title() for k in MODEL_TARGETS]
		# Use the model keys as values but show display names to user
		model_box = ttk.Combobox(left, textvariable=self.model_var, 
								values=MODEL_TARGETS, 
								state="readonly", width=23, font=('Arial', 11))
		model_box.grid(row=7, column=1, pady=15, sticky="ew")

		predict_btn = ttk.Button(left, text="🔍 Analyze Health Risk", command=self.predict)
		predict_btn.grid(row=8, column=0, columnspan=2, pady=20, ipadx=20, ipady=5)

		# Right panel: result & logs
		right = ttk.Frame(frame)
		right.grid(row=0, column=2, padx=30, sticky="n")
        
		result_header = tk.Label(right, text="Analysis Results", 
								font=('Arial', 16, 'bold'), bg='black', fg='#00ff00')
		result_header.pack(anchor="center", pady=(0, 10))

		self.result_text = tk.Text(right, height=8, width=55, state="disabled", wrap="word", 
									bg='#1a1a1a', fg='white', insertbackground='white', 
									relief='solid', borderwidth=2, font=('Arial', 10))
		self.result_text.pack(pady=10)

		logs_header = tk.Label(right, text="My Prediction History", 
							  font=('Arial', 16, 'bold'), bg='black', fg='#00ff00')
		logs_header.pack(anchor="center", pady=(20, 10))
        
		self.log_tree = ttk.Treeview(right, columns=("id","ts","model","prob","label"), 
									 show="headings", height=10)
		for col, w, txt in [("id", 40, "ID"), ("ts", 130, "Timestamp"), 
							("model", 100, "Model"), ("prob", 80, "Probability"), 
							("label", 100, "Risk Level")]:
			self.log_tree.heading(col, text=txt)
			self.log_tree.column(col, width=w, anchor="center")
		self.log_tree.pack()

		refresh_btn = ttk.Button(right, text="Refresh Logs 🔁", command=self.refresh_logs)
		refresh_btn.pack(pady=8, anchor="center")

		# status
		self.status_var = tk.StringVar(value="Initializing...")
		status = ttk.Label(self.root, textvariable=self.status_var, relief="sunken", anchor="w", 
						  background='#333333', foreground='white')
		status.pack(side="bottom", fill="x")

		self.refresh_logs()

	def predict(self):
		try:
			features = {
				"age": float(self.entries["age"].get()),
				"bmi": float(self.entries["bmi"].get()),
				"glucose": float(self.entries["glucose"].get()),
				"cholesterol": float(self.entries["cholesterol"].get()),
				"blood_pressure": float(self.entries["blood_pressure"].get())
			}
		except ValueError:
			messagebox.showerror("Input error", "Please enter valid numeric values for all fields.")
			return

		if not (self.scaler and self.models):
			messagebox.showerror("Model error", "Models not loaded. Train models first (train_model.py).")
			return

		X = np.array([[features["age"], features["bmi"], features["glucose"], features["cholesterol"], features["blood_pressure"]]])
		Xs = self.scaler.transform(X)
		model_choice = self.model_var.get()
		model = self.models.get(model_choice)
		if model is None:
			messagebox.showerror("Model error", f"Model '{model_choice}' is not available. Train it first or choose another model.")
			return
        
		try:
			if hasattr(model, "predict_proba"):
				prob = float(model.predict_proba(Xs)[0][1]) if model.predict_proba(Xs).shape[1] > 1 else float(model.predict_proba(Xs)[0][0])
			else:
				prob = float(model.predict(Xs)[0])
			label = "High risk" if prob >= 0.5 else "Low risk"
		except Exception as e:
			messagebox.showerror("Prediction error", f"Failed to make prediction: {e}")
			return

		# Display
		self.result_text.configure(state="normal")
		self.result_text.delete("1.0","end")
		out = f"Model: {model_choice}\nProbability of disease: {prob:.3f}\nAssessment: {label}\n\nAdvice:\n"
		out += "• If risk is high → consult a doctor; review lifestyle & tests. \n• This is a statistical prediction, not a diagnosis."
		self.result_text.insert("1.0", out)
		self.result_text.configure(state="disabled")

		# Log
		try:
			init_db()
			log_prediction(model_choice, features, prob, label, self.user_id)
			self.status_var.set(f"Logged prediction (prob {prob:.3f}) | User: {self.user_email}")
			self.refresh_logs()
		except Exception as e:
			self.status_var.set(f"Logging failed: {e}")

	def refresh_logs(self):
		try:
			rows = fetch_last(10, user_id=self.user_id)
			for i in self.log_tree.get_children():
				self.log_tree.delete(i)
			for r in rows:
				_id, ts, model, age, bmi, glucose, chol, bp, prob, label = r
				if "T" in ts:
					date_part = ts.split("T")[0]
					time_part = ts.split("T")[1][:8]
					display_ts = f"{date_part} {time_part}"
				else:
					display_ts = ts[:19] if len(ts) > 19 else ts
				self.log_tree.insert("", "end", values=(_id, display_ts, model, f"{prob:.3f}", label))
		except Exception as e:
			self.status_var.set(f"Failed to refresh logs: {e}")
    
	def logout(self):
		"""Logout and return to login screen"""
		self.root.destroy()
		root = tk.Tk()
		login_window = LoginWindow(root)
		root.mainloop()

if __name__ == "__main__":
	root = tk.Tk()
	login_window = LoginWindow(root)
	root.mainloop()

