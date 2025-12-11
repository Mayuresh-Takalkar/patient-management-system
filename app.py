from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-this'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///medical.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Models
class Doctor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    patients = db.relationship('Patient', backref='doctor', lazy=True)

class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    disease = db.Column(db.String(200), nullable=False)
    recovery_status = db.Column(db.String(50), nullable=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)

# Routes
@app.route('/')
def index():
    if 'doctor_id' in session:
        return redirect(url_for('patients'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if Doctor.query.filter_by(username=username).first():
            flash('Username already exists', 'danger')
            return redirect(url_for('register'))
        
        if Doctor.query.filter_by(email=email).first():
            flash('Email already exists', 'danger')
            return redirect(url_for('register'))
        
        hashed_password = generate_password_hash(password)
        new_doctor = Doctor(username=username, email=email, password=hashed_password)
        db.session.add(new_doctor)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        doctor = Doctor.query.filter_by(username=username).first()
        
        if doctor and check_password_hash(doctor.password, password):
            session['doctor_id'] = doctor.id
            session['username'] = doctor.username
            flash('Login successful!', 'success')
            return redirect(url_for('patients'))
        else:
            flash('Invalid username or password', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('login'))

@app.route('/patients')
def patients():
    if 'doctor_id' not in session:
        return redirect(url_for('login'))
    
    search = request.args.get('search', '')
    recovery_filter = request.args.get('recovery', '')
    
    query = Patient.query.filter_by(doctor_id=session['doctor_id'])
    
    if search:
        query = query.filter(
            (Patient.name.contains(search)) | 
            (Patient.email.contains(search)) | 
            (Patient.disease.contains(search))
        )
    
    if recovery_filter:
        query = query.filter_by(recovery_status=recovery_filter)
    
    patients = query.order_by(Patient.created_at.desc()).all()
    return render_template('patients.html', patients=patients)

@app.route('/patient/add', methods=['GET', 'POST'])
def add_patient():
    if 'doctor_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        new_patient = Patient(
            name=request.form['name'],
            email=request.form['email'],
            disease=request.form['disease'],
            recovery_status=request.form['recovery_status'],
            notes=request.form['notes'],
            doctor_id=session['doctor_id']
        )
        db.session.add(new_patient)
        db.session.commit()
        flash('Patient added successfully!', 'success')
        return redirect(url_for('patients'))
    
    return render_template('patient_form.html', patient=None)

@app.route('/patient/edit/<int:id>', methods=['GET', 'POST'])
def edit_patient(id):
    if 'doctor_id' not in session:
        return redirect(url_for('login'))
    
    patient = Patient.query.get_or_404(id)
    
    if patient.doctor_id != session['doctor_id']:
        flash('Unauthorized access', 'danger')
        return redirect(url_for('patients'))
    
    if request.method == 'POST':
        patient.name = request.form['name']
        patient.email = request.form['email']
        patient.disease = request.form['disease']
        patient.recovery_status = request.form['recovery_status']
        patient.notes = request.form['notes']
        db.session.commit()
        flash('Patient updated successfully!', 'success')
        return redirect(url_for('patients'))
    
    return render_template('patient_form.html', patient=patient)

@app.route('/patient/delete/<int:id>')
def delete_patient(id):
    if 'doctor_id' not in session:
        return redirect(url_for('login'))
    
    patient = Patient.query.get_or_404(id)
    
    if patient.doctor_id != session['doctor_id']:
        flash('Unauthorized access', 'danger')
        return redirect(url_for('patients'))
    
    db.session.delete(patient)
    db.session.commit()
    flash('Patient deleted successfully!', 'success')
    return redirect(url_for('patients'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)