from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import re
from flask import make_response
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import letter
from io import BytesIO

app = Flask(__name__)

# Database Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///patients.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Database Model
class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    dob = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    glucose = db.Column(db.Float, nullable=False)
    haemoglobin = db.Column(db.Float, nullable=False)
    cholesterol = db.Column(db.Float, nullable=False)
    remarks = db.Column(db.String(200))

# Create Database
with app.app_context():
    db.create_all()

# Validation Function
def is_valid_email(email):
    pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    return re.match(pattern, email)

# AI Prediction Function
def predict_health(glucose, haemoglobin, cholesterol):

    if glucose > 140:
        return "Possible Diabetes Risk"

    elif cholesterol > 240:
        return "High Cholesterol Risk"

    elif haemoglobin < 12:
        return "Possible Anemia"

    else:
        return "Healthy"

# Home Page
@app.route('/')
def index():
    patients = Patient.query.all()
    return render_template('index.html', patients=patients)

# Add Patient
@app.route('/add', methods=['GET', 'POST'])
def add_patient():

    error = ""

    if request.method == 'POST':

        full_name = request.form['full_name']
        dob = request.form['dob']
        email = request.form['email']
        glucose = request.form['glucose']
        haemoglobin = request.form['haemoglobin']
        cholesterol = request.form['cholesterol']

        # Validation
        if not is_valid_email(email):
            error = "Invalid Email Format"
            return render_template('add.html', error=error)

        try:
            glucose = float(glucose)
            haemoglobin = float(haemoglobin)
            cholesterol = float(cholesterol)
        except:
            error = "Blood values must be numeric"
            return render_template('add.html', error=error)

        # Future Date Validation
        if datetime.strptime(dob, '%Y-%m-%d').date() > datetime.today().date():
            error = "DOB cannot be future date"
            return render_template('add.html', error=error)

        # AI Prediction
        remarks = predict_health(glucose, haemoglobin, cholesterol)

        # Save Record
        patient = Patient(
            full_name=full_name,
            dob=dob,
            email=email,
            glucose=glucose,
            haemoglobin=haemoglobin,
            cholesterol=cholesterol,
            remarks=remarks
        )

        db.session.add(patient)
        db.session.commit()

        return redirect(url_for('index'))

    return render_template('add.html', error=error)

# Edit Patient
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_patient(id):

    patient = Patient.query.get_or_404(id)
    error = ""

    if request.method == 'POST':

        patient.full_name = request.form['full_name']
        patient.dob = request.form['dob']
        patient.email = request.form['email']

        try:
            patient.glucose = float(request.form['glucose'])
            patient.haemoglobin = float(request.form['haemoglobin'])
            patient.cholesterol = float(request.form['cholesterol'])
        except:
            error = "Blood values must be numeric"
            return render_template('edit.html', patient=patient, error=error)

        patient.remarks = predict_health(
            patient.glucose,
            patient.haemoglobin,
            patient.cholesterol
        )

        db.session.commit()

        return redirect(url_for('index'))

    return render_template('edit.html', patient=patient, error=error)

# Delete Patient
@app.route('/delete/<int:id>')
def delete_patient(id):

    patient = Patient.query.get_or_404(id)

    db.session.delete(patient)
    db.session.commit()

    return redirect(url_for('index'))

# Export PDF Report
@app.route('/export/pdf')
def export_pdf():

    patients = Patient.query.all()

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter
    )

    elements = []

    styles = getSampleStyleSheet()

    title = Paragraph(
        "Health Prediction Report",
        styles['Title']
    )

    elements.append(title)
    elements.append(Spacer(1, 20))

    # Table Data
    data = [[
        'ID',
        'Name',
        'DOB',
        'Email',
        'Glucose',
        'Haemoglobin',
        'Cholesterol',
        'Remarks'
    ]]

    for patient in patients:

        data.append([
            patient.id,
            patient.full_name,
            patient.dob,
            patient.email,
            patient.glucose,
            patient.haemoglobin,
            patient.cholesterol,
            patient.remarks
        ])

    # Create Table
    table = Table(data)

    # Table Styling
    table.setStyle(TableStyle([

        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),

        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),

        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),

        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),

        ('GRID', (0, 0), (-1, -1), 1, colors.black)

    ]))

    elements.append(table)

    # Build PDF
    doc.build(elements)

    pdf = buffer.getvalue()
    buffer.close()

    response = make_response(pdf)

    response.headers['Content-Type'] = 'application/pdf'

    response.headers['Content-Disposition'] = (
        'attachment; filename=health_report.pdf'
    )

    return response

# Run App
if __name__ == '__main__':
    app.run(debug=True)