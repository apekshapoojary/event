from flask import Blueprint, render_template, session, redirect, url_for
from config import db
from bson.objectid import ObjectId

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard')
def dashboard():
    user_id = session.get('user_id')
    role = session.get('role')
    
    if not user_id:
        return redirect(url_for('auth.login'))

    if role in ['admin', 'organizer']:
        total_events = db.events.count_documents({})
        total_registrations = db.registrations.count_documents({})
        recent_registrations = list(db.registrations.find().sort("_id", -1).limit(5))
    else:
        user_doc = db.users.find_one({"_id": ObjectId(user_id)})
        if not user_doc:
            session.clear()
            return redirect(url_for('auth.login'))
        user_email = user_doc['email']
        recent_registrations = list(db.registrations.find({"email": user_email}).sort("_id", -1))
        total_events = db.events.count_documents({})
        total_registrations = len(recent_registrations)
    
    for reg in recent_registrations:
        event = db.events.find_one({"_id": reg['event_id']})
        reg['event_title'] = event['title'] if event else "Unknown"
        reg['event_date'] = event['date'] if event else "N/A"
        reg['event_venue'] = event.get('venue', 'N/A') if event else "N/A"
        reg['id_str'] = str(reg['_id'])
        
    return render_template('dashboard.html', 
                           total_events=total_events, 
                           total_registrations=total_registrations,
                           recent_registrations=recent_registrations,
                           role=role)

@dashboard_bp.route('/participants')
def participants():
    role = session.get('role')
    if role not in ['admin', 'organizer']:
        return redirect('/')
        
    registrations = list(db.registrations.find())
    for reg in registrations:
        event = db.events.find_one({"_id": reg['event_id']})
        reg['event_title'] = event['title'] if event else "Unknown"
        
    return render_template('participants.html', registrations=registrations)
