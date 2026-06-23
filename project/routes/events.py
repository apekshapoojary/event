from flask import Blueprint, render_template, request, redirect, url_for, flash
from config import db
from bson.objectid import ObjectId

events_bp = Blueprint('events', __name__)

@events_bp.route('/')
def home():
    events = list(db.events.find())
    return render_template('index.html', events=events)

@events_bp.route('/create_event', methods=['GET', 'POST'])
def create_event():
    if request.method == 'POST':
        data = {
            "title": request.form['title'],
            "date": request.form['date'],
            "venue": request.form['venue'],
            "description": request.form['description'],
            "coordinator": request.form.get('coordinator', 'N/A')
        }
        db.events.insert_one(data)
        flash('Event created successfully!', 'success')
        return redirect(url_for('events.home'))
    
    return render_template('create_event.html')

@events_bp.route('/event/<event_id>')
def event_details(event_id):
    event = db.events.find_one({"_id": ObjectId(event_id)})
    return render_template('event_details.html', event=event)
