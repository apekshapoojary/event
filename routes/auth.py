from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from config import db
from flask_bcrypt import Bcrypt

auth_bp = Blueprint('auth', __name__)
bcrypt = Bcrypt()

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role', 'student')

        if db.users.find_one({"email": email}):
            flash('Email already registered!', 'error')
            return redirect(url_for('auth.register'))

        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        db.users.insert_one({
            "name": name,
            "email": email,
            "password": hashed_password,
            "role": role
        })
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('register.html')

@auth_bp.route('/login/google')
def google_login():
    from flask import current_app
    client_id = current_app.config.get('GOOGLE_CLIENT_ID')
    
    # Check if we are in mock mode (placeholder ID)
    if client_id == 'PASTE_CLIENT_ID_HERE':
        # Simulate a successful Google Login for testing
        mock_user = {
            "name": "Google Test User",
            "email": "testuser@gmail.com",
            "role": "student"
        }
        user = db.users.find_one({"email": mock_user['email']})
        if not user:
            user_id = db.users.insert_one(mock_user).inserted_id
            user = db.users.find_one({"_id": user_id})
            
        session['user_id'] = str(user['_id'])
        session['role'] = user['role']
        session['name'] = user['name']
        flash('Successfully logged in via Google Simulation (Mock Mode)', 'success')
        return redirect(url_for('dashboard.dashboard'))

    redirect_uri = url_for('auth.google_callback', _external=True)
    scope = "openid email profile"
    google_auth_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?"
        f"client_id={client_id}&"
        f"redirect_uri={redirect_uri}&"
        f"scope={scope}&"
        f"response_type=code"
    )
    return redirect(google_auth_url)

@auth_bp.route('/login/google/callback')
def google_callback():
    code = request.args.get('code')
    if not code:
        flash('Google Login failed: Authorization code not found.', 'error')
        return redirect(url_for('auth.login'))
        
    from flask import current_app
    client_id = current_app.config.get('GOOGLE_CLIENT_ID')
    client_secret = current_app.config.get('GOOGLE_CLIENT_SECRET')
    
    if client_id == 'PASTE_CLIENT_ID_HERE' or client_secret == 'PASTE_CLIENT_SECRET_HERE':
        # Fallback to simulation if credentials aren't set
        mock_user = {
            "name": "Google Test User",
            "email": "testuser@gmail.com",
            "role": "student"
        }
        user = db.users.find_one({"email": mock_user['email']})
        if not user:
            user_id = db.users.insert_one(mock_user).inserted_id
            user = db.users.find_one({"_id": user_id})
        session['user_id'] = str(user['_id'])
        session['role'] = user['role']
        session['name'] = user['name']
        flash('Successfully logged in via Google Simulation (Credentials not set)', 'success')
        return redirect(url_for('dashboard.dashboard'))
        
    # Exchange authorization code for access token using standard library urllib
    try:
        import urllib.request
        import urllib.parse
        import json
        
        token_url = "https://oauth2.googleapis.com/token"
        redirect_uri = url_for('auth.google_callback', _external=True)
        
        data = urllib.parse.urlencode({
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code"
        }).encode('utf-8')
        
        req = urllib.request.Request(token_url, data=data, method="POST")
        with urllib.request.urlopen(req, timeout=10) as response:
            token_data = json.loads(response.read().decode('utf-8'))
            
        access_token = token_data.get('access_token')
        if not access_token:
            flash('Google Login failed: Access token could not be retrieved.', 'error')
            return redirect(url_for('auth.login'))
            
        # Fetch user profile details
        userinfo_url = "https://www.googleapis.com/oauth2/v3/userinfo"
        req_profile = urllib.request.Request(userinfo_url, headers={"Authorization": f"Bearer {access_token}"})
        with urllib.request.urlopen(req_profile, timeout=10) as response_profile:
            profile_data = json.loads(response_profile.read().decode('utf-8'))
            
        email = profile_data.get('email')
        name = profile_data.get('name') or profile_data.get('given_name') or 'Google User'
        
        if not email:
            flash('Google Login failed: Email details not found.', 'error')
            return redirect(url_for('auth.login'))
            
        # Check if user exists in database, or register them
        user = db.users.find_one({"email": email})
        if not user:
            # Create a new student record
            new_user = {
                "name": name,
                "email": email,
                "role": "student"
            }
            res = db.users.insert_one(new_user)
            user = db.users.find_one({"_id": res.inserted_id})
            
        # Log the user in
        session['user_id'] = str(user['_id'])
        session['role'] = user['role']
        session['name'] = user['name']
        
        if user['role'] in ['admin', 'organizer']:
            session['admin_id'] = str(user['_id'])
            session['admin_email'] = user['email']
            flash(f'Logged in as {user["role"].capitalize()}: {user["name"]}', 'success')
            return redirect(url_for('admin.dashboard'))
            
        flash(f'Welcome, {user["name"]}! Successfully authenticated via Google.', 'success')
        return redirect(url_for('dashboard.dashboard'))
        
    except Exception as e:
        flash(f'Google Authentication failed: {str(e)}', 'error')
        return redirect(url_for('auth.login'))

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        identifier = request.form.get('username')  # This can be name or email
        password = request.form.get('password')
        role_selected = request.form.get('role')
        
        # Check if user exists by email or name
        role_query = role_selected
        if role_selected == 'admin':
            role_query = {"$in": ["admin", "organizer"]}
            
        user = db.users.find_one({
            "$or": [{"email": identifier}, {"name": identifier}],
            "role": role_query
        })
        
        if user and bcrypt.check_password_hash(user['password'], password):
            session['user_id'] = str(user['_id'])
            session['role'] = user['role']
            session['name'] = user['name']
            
            if user['role'] in ['admin', 'organizer']:
                session['admin_id'] = str(user['_id'])
                session['admin_email'] = user['email']
                flash(f'Logged in as {user["role"].capitalize()}: {user["name"]}', 'success')
                return redirect(url_for('admin.dashboard'))
            else:
                flash(f'Welcome back, {user["name"]}!', 'success')
                return redirect(url_for('dashboard.dashboard'))
        else:
            flash('Invalid username or password.', 'error')

    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('events.home'))

@auth_bp.route('/login/firebase', methods=['POST'])
def firebase_login():
    from flask import jsonify
    data = request.json
    id_token = data.get('id_token')
    
    if not id_token:
        return jsonify({"status": "error", "message": "Missing ID Token"}), 400
        
    try:
        import urllib.request
        import urllib.parse
        import json
        
        # Verify the Firebase ID token via Firebase's Identity Toolkit accounts:lookup API
        from flask import current_app
        api_key = current_app.config.get('FIREBASE_API_KEY') or 'AIzaSyByNC6aSVFye8rEDwFyq-IMyVawdMU_Wtk'
        verify_url = f"https://identitytoolkit.googleapis.com/v1/accounts:lookup?key={api_key}"
        
        req_body = json.dumps({"idToken": id_token}).encode('utf-8')
        req = urllib.request.Request(
            verify_url,
            data=req_body,
            headers={'Content-Type': 'application/json'},
            method="POST"
        )
        
        with urllib.request.urlopen(req, timeout=10) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            
        users = res_data.get('users', [])
        if not users:
            return jsonify({"status": "error", "message": "No user found for this token"}), 400
            
        user_info = users[0]
        email = user_info.get('email')
        name = user_info.get('displayName') or 'Firebase User'
        
        if not email:
            return jsonify({"status": "error", "message": "Failed to extract email from token"}), 400
            
        # Log in or register the student
        user = db.users.find_one({"email": email})
        if not user:
            new_user = {
                "name": name,
                "email": email,
                "role": "student"
            }
            res = db.users.insert_one(new_user)
            user = db.users.find_one({"_id": res.inserted_id})
            
        session['user_id'] = str(user['_id'])
        session['role'] = user['role']
        session['name'] = user['name']
        
        if user['role'] in ['admin', 'organizer']:
            session['admin_id'] = str(user['_id'])
            session['admin_email'] = user['email']
            
        flash(f'Welcome, {user["name"]}! Successfully authenticated via Firebase.', 'success')
        return jsonify({"status": "success", "redirect": url_for('dashboard.dashboard')})
        
    except Exception as e:
        return jsonify({"status": "error", "message": f"Token verification failed: {str(e)}"}), 400
