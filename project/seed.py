from config import db
from flask_bcrypt import Bcrypt
import os

bcrypt = Bcrypt()

def seed_data():
    print("Seeding dummy data...")
    
    # Clear existing data for fresh start
    db.users.delete_many({})
    db.events.delete_many({})
    db.registrations.delete_many({})

    # 2. Add Dummy Users
    hashed_pass = bcrypt.generate_password_hash("student123").decode('utf-8')
    admin_hashed = bcrypt.generate_password_hash("1234").decode('utf-8')
    
    users = [
        {
            "name": "Arjun Sharma",
            "email": "arjun@student.edu",
            "password": hashed_pass,
            "role": "student"
        },
        {
            "name": "Main admin",
            "email": "admin@gmail.com",
            "password": admin_hashed,
            "role": "admin"
        }
    ]
    db.users.insert_many(users)
    print("Inserted dummy users (Passwords: 'student123' and '1234').")

    # 3. Add Dummy Events
    events = [
        {
            "title": "Tech Nirvana 2026",
            "date": "2026-05-15",
            "venue": "Main Tech Hall",
            "coordinator": "Dr. Ramesh Babu",
            "category": "Technology",
            "description": "Premium hackathon and AI workshop stream."
        },
        {
            "title": "Cultural Vibrance",
            "date": "2026-06-10",
            "venue": "Open Air Theater",
            "coordinator": "Prof. Sangeeta Rao",
            "category": "Cultural",
            "description": "National level art and performance festival."
        },
        {
            "title": "Annual Sports Meet",
            "date": "2026-04-20",
            "venue": "University Stadium",
            "coordinator": "Mr. Vikram Singh",
            "category": "Sports",
            "description": "Multi-discipline athletic championship."
        },
        {
            "title": "Robotics Challenge",
            "date": "2026-07-05",
            "venue": "Lab 402",
            "coordinator": "Prof. Alan Turing",
            "category": "Technology",
            "description": "Combat robotics and automation contest."
        }
    ]
    db.events.insert_many(events)
    print("Inserted dummy events.")

    # 4. Add Dummy Registrations
    all_events = list(db.events.find())
    registrations = [
        {"name": "Arjun Sharma", "email": "arjun@student.edu", "event_id": all_events[0]["_id"], "attendance": True, "qr_code": "static/uploads/dummy_qr.png"},
        {"name": "Priya Patel", "email": "priya@student.edu", "event_id": all_events[0]["_id"], "attendance": False, "qr_code": "static/uploads/dummy_qr.png"},
        {"name": "Rahul Verma", "email": "rahul@student.edu", "event_id": all_events[1]["_id"], "attendance": False, "qr_code": "static/uploads/dummy_qr.png"},
        {"name": "Sneha Reddy", "email": "sneha@student.edu", "event_id": all_events[2]["_id"], "attendance": True, "qr_code": "static/uploads/dummy_qr.png"}
    ]
    db.registrations.insert_many(registrations)
    print("Inserted dummy registrations.")

    print("Seeding complete!")

if __name__ == "__main__":
    from flask import Flask
    app = Flask(__name__)
    bcrypt.init_app(app)
    with app.app_context():
        seed_data()
