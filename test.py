import smtplib
from email.mime.text import MIMEText

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
EMAIL_USERNAME = "sugil.s@vdartinc.com"
EMAIL_PASSWORD = "rwoetqvbwwgjyvee"

def test_email():
    msg = MIMEText("Hello! This is a test email sent from Python using Gmail App Password.")
    msg["Subject"] = "Test Email"
    msg["From"] = EMAIL_USERNAME
    msg["To"] = "sugilsanthosh243@gmail.com"  # replace with a test recipient

    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
        server.starttls()
        server.login(EMAIL_USERNAME, EMAIL_PASSWORD)
        server.send_message(msg)

    print("✅ Test email sent successfully!")

test_email()
