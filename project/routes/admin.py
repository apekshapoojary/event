from flask import Blueprint, render_template, request, redirect, session, url_for, flash, jsonify, send_file
from config import db
from bson.objectid import ObjectId
import pandas as pd
import io
from flask_bcrypt import Bcrypt

bcrypt = Bcrypt()
from utils.certificate_service import generate_certificate
from utils.email_service import send_certificate_email

admin_bp = Blueprint('admin', __name__)

# Admin Login Page
@admin_bp.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        admin = db.users.find_one({"email": email, "role": "admin"})

        if admin and bcrypt.check_password_hash(admin['password'], password):
            session['admin_id'] = str(admin['_id'])
            session['admin_email'] = email
            session['role'] = 'admin'
            flash('Logged in as Administrator', 'success')
            return redirect(url_for('admin.dashboard'))
        else:
            flash('Invalid admin credentials', 'error')
    
    return render_template('admin_login.html')

@admin_bp.route('/admin/dashboard')
def dashboard():
    if 'admin_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('admin.admin_login'))

    total_events = db.events.count_documents({})
    total_registrations = db.registrations.count_documents({})
    total_users = db.users.count_documents({"role": "student"})

    return render_template(
        'admin_dashboard.html',
        total_events=total_events,
        total_registrations=total_registrations,
        total_users=total_users
    )

@admin_bp.route('/admin/events')
def admin_events():
    if 'admin_id' not in session:
        return redirect(url_for('admin.admin_login'))
    events = list(db.events.find())
    return render_template('admin_events.html', events=events)

@admin_bp.route('/admin/participants/<event_id>')
def participants(event_id):
    if 'admin_id' not in session:
        return redirect(url_for('admin.admin_login'))
    
    if event_id == 'total':
        event = None
        users = list(db.registrations.find())
    else:
        event = db.events.find_one({"_id": ObjectId(event_id)})
        users = list(db.registrations.find({"event_id": ObjectId(event_id)}))
    
    return render_template('admin_participants.html', users=users, event=event)

@admin_bp.route('/admin/scanner')
def scanner():
    if 'admin_id' not in session:
        return redirect(url_for('admin.admin_login'))
    return render_template('scanner.html')

@admin_bp.route('/admin/mark_attendance', methods=['POST'])
def mark_attendance():
    if 'admin_id' not in session:
        return jsonify({"status": "error", "message": "Unauthorized"}), 403
        
    data = request.json
    reg_id = data.get('reg_id')
    
    if not reg_id:
        return jsonify({"status": "error", "message": "Invalid QR Data"}), 400
        
    reg = db.registrations.find_one({"_id": ObjectId(reg_id)})
    if not reg:
        return jsonify({"status": "error", "message": "Participant not found"}), 404
        
    db.registrations.update_one({"_id": ObjectId(reg_id)}, {"$set": {"attendance": True}})
    
    event = db.events.find_one({"_id": reg['event_id']})
    
    return jsonify({
        "status": "success", 
        "name": reg['name'], 
        "event": event['title'] if event else "Unknown"
    })

@admin_bp.route('/admin/export_participants')
def export_participants():
    if 'admin_id' not in session:
        return redirect(url_for('admin.admin_login'))
        
    regs = list(db.registrations.find())
    data = []
    for r in regs:
        event = db.events.find_one({"_id": r['event_id']})
        data.append({
            "Name": r['name'],
            "Email": r['email'],
            "Event": event['title'] if event else "N/A",
            "Attendance": "Present" if r.get('attendance') else "Absent"
        })
        
    df = pd.DataFrame(data)
    
    # Save to buffer
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Participants')
    
    output.seek(0)
    
    return send_file(output, as_attachment=True, download_name="participants_export.xlsx", mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@admin_bp.route('/admin/generate_bulk_certificates')
def bulk_certificates():
    if 'admin_id' not in session:
        return redirect(url_for('admin.admin_login'))
        
    regs = list(db.registrations.find({"attendance": True}))
    count = 0
    for r in regs:
        event = db.events.find_one({"_id": r['event_id']})
        if event:
            cert_path = f"static/uploads/cert_{str(r['_id'])}.pdf"
            generate_certificate(r['name'], event['title'], event['date'], cert_path)
            # Optional: send email
            # send_certificate_email(r['email'], r['name'], event['title'], cert_path)
            count += 1
            
    flash(f'Successfully generated {count} certificates for present participants.', 'success')
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/admin/logout')
def admin_logout():
    session.pop('admin_id', None)
    session.pop('admin_email', None)
    session.pop('role', None)
    return redirect(url_for('admin.admin_login'))
