from flask_mail import Mail, Message
from flask import current_app
from threading import Thread

mail = Mail()

def send_async_email(app, msg):
    with app.app_context():
        try:
            mail.send(msg)
        except Exception as e:
            print(f"[Email Service] Failed to send email in background thread: {e}")

def send_templated_email(msg):
    app = current_app._get_current_object()
    
    # If mock mode is configured, skip actual sending and log to terminal
    if app.config.get('MAIL_MOCK', False):
        print("\n" + "📧 " * 5 + " [MOCK EMAIL DISPATCHED] " + "📧 " * 5)
        print(f"To: {msg.recipients}")
        print(f"Subject: {msg.subject}")
        print(f"Body:\n{msg.body}")
        if msg.attachments:
            print(f"Attachments: {[a[0] for a in msg.attachments]}")
        print("="*60 + "\n")
        return True

    # Otherwise send asynchronously using a background thread
    Thread(target=send_async_email, args=(app, msg)).start()
    return True

def send_registration_email(to_email, user_name, event_name, qr_code_path=None):
    msg = Message(f"Registration Confirmed: {event_name}",
                  recipients=[to_email])
    msg.body = f"Hi {user_name},\n\nYou have successfully registered for {event_name}.\n\nYour entry pass QR code is attached to this email and is also available in your dashboard.\n\nBest regards,\nEventLink Team"
    
    if qr_code_path:
        try:
            with current_app.open_resource(qr_code_path) as fp:
                msg.attach("Entry_Pass_QR.png", "image/png", fp.read())
        except Exception as e:
            print(f"[Email Service] Failed to attach QR code: {e}")
            
    return send_templated_email(msg)

def send_certificate_email(to_email, user_name, event_name, pdf_path):
    msg = Message(f"Your Certificate of Achievement: {event_name}",
                  recipients=[to_email])
    msg.body = f"Hi {user_name},\n\nCongratulations! You have completed {event_name}. Please find your certificate attached.\n\nBest regards,\nEventLink Team"
    
    try:
        with current_app.open_resource(pdf_path) as fp:
            msg.attach(f"Certificate_{event_name.replace(' ', '_')}.pdf", "application/pdf", fp.read())
    except Exception as e:
        print(f"[Email Service] Failed to attach certificate: {e}")
        
    return send_templated_email(msg)
