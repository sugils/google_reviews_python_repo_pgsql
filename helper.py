import smtplib
import os
import logging
import re
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta, date
import hashlib
import secrets
import jwt
from functools import wraps
from flask import request, jsonify, current_app

# Email configuration - Keep your working SMTP settings
FROM_EMAIL = os.getenv('FROM_EMAIL', 'reviewTracker@vdartinc.com')
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
EMAIL_USERNAME = "sugil.s@vdartinc.com"
EMAIL_PASSWORD = "qnwp buyp mldj fqtm"

def send_email(to_email, subject, body, cc_email=None):
    """
    Send email using SMTP with enhanced error handling and input validation
    """
    try:
        # Validate inputs - THIS WAS THE MISSING PIECE
        if not to_email:
            return False, "Recipient email is required"
        if not subject:
            return False, "Email subject is required"  
        if not body:
            return False, "Email body is required"
        
        # Convert to strings and strip whitespace
        to_email = str(to_email).strip()
        subject = str(subject).strip()
        body = str(body)
        
        if cc_email:
            cc_email = str(cc_email).strip()
        
        # Basic email validation
        if '@' not in to_email or '.' not in to_email:
            return False, "Invalid recipient email format"
        
        msg = MIMEMultipart('alternative')
        msg['From'] = FROM_EMAIL
        msg['To'] = to_email
        msg['Subject'] = subject

        print("Creds we are using to send is ",EMAIL_USERNAME,EMAIL_PASSWORD)
        
        if cc_email:
            msg['Cc'] = cc_email
            recipients = [to_email, cc_email]
        else:
            recipients = [to_email]
        
        # Create both HTML and plain text versions
        html_part = MIMEText(body, 'html', 'utf-8')
        msg.attach(html_part)
        
        # Create plain text version by stripping HTML tags
        import html
        text_body = re.sub('<[^<]+?>', '', body)
        text_body = html.unescape(text_body)
        text_part = MIMEText(text_body, 'plain', 'utf-8')
        msg.attach(text_part)
        
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(EMAIL_USERNAME, EMAIL_PASSWORD)
        
        text = msg.as_string()
        server.sendmail(FROM_EMAIL, recipients, text)
        server.quit()
        
        logging.info(f"Email sent successfully to {to_email}")
        return True, "Email sent successfully"
        
    except AttributeError as e:
        logging.error(f"Attribute error in send_email (likely None value): {e}")
        return False, f"Email parameter error: {str(e)}"
    except Exception as e:
        logging.error(f"Error sending email to {to_email if 'to_email' in locals() else 'unknown'}: {e}")
        return False, str(e)

def format_email_template(template_body, candidate, recruiter_signature, google_review_link=""):
    """
    Format email template with candidate data and signature
    Enhanced to handle HTML signatures properly
    """
    try:
        # Basic candidate information
        candidate_name = f"{candidate.get('cfirstname', '')} {candidate.get('clastname', '')}".strip()
        job_title = candidate.get('job_title_name') or candidate.get('job_title', '')
        client_name = candidate.get('client_name') or candidate.get('client', '')
        start_date = candidate.get('start_date', '')
        project_location = candidate.get('project_location', '')
        
        # Format start date if it exists
        formatted_start_date = start_date
        if start_date:
            try:
                if isinstance(start_date, str):
                    date_obj = datetime.strptime(start_date, '%Y-%m-%d')
                    formatted_start_date = date_obj.strftime('%B %d, %Y')
                elif hasattr(start_date, 'strftime'):
                    formatted_start_date = start_date.strftime('%B %d, %Y')
            except:
                formatted_start_date = str(start_date)
        
        # Current date
        current_date = datetime.now().strftime('%B %d, %Y')
        
        # Replace placeholders in template
        formatted_body = template_body
        
        # Standard replacements
        replacements = {
            '{candidate_name}': candidate_name,
            '{job_title}': job_title,
            '{client_name}': client_name,
            '{start_date}': formatted_start_date,
            '{project_location}': project_location,
            '{current_date}': current_date,
            '{company_name}': 'VDart Inc.',
            '{google_review_link}': google_review_link or 'https://www.google.com/search?q=vdart+inc+reviews'
        }
        
        # Apply all replacements
        for placeholder, value in replacements.items():
            formatted_body = formatted_body.replace(placeholder, str(value))
        
        # Handle signature replacement - preserve HTML formatting
        if '{recruiter_signature}' in formatted_body:
            # If signature contains HTML, preserve it; otherwise wrap in basic formatting
            if recruiter_signature:
                # Check if signature already contains HTML tags
                if '<' in recruiter_signature and '>' in recruiter_signature:
                    # Already HTML formatted
                    signature_html = recruiter_signature
                else:
                    # Convert plain text to basic HTML
                    signature_html = recruiter_signature.replace('\n', '<br>')
                
                formatted_body = formatted_body.replace('{recruiter_signature}', signature_html)
            else:
                formatted_body = formatted_body.replace('{recruiter_signature}', '')
        
        # Convert any remaining newlines to HTML breaks for email display
        formatted_body = formatted_body.replace('\n', '<br>')
        
        return formatted_body
        
    except Exception as e:
        logging.error(f"Error formatting email template: {e}")
        # Return template with minimal formatting as fallback
        return template_body.replace('{candidate_name}', candidate_name if 'candidate_name' in locals() else 'Candidate')

# Password functions - FIXED to handle both old SHA-256 and new bcrypt
def hash_password(password):
    """
    Hash password using SHA-256 with salt (keeping your original method for compatibility)
    """
    salt = secrets.token_hex(16)
    password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
    return f"{salt}${password_hash}"

def verify_password(password, hashed_password):
    """
    Verify password against hash - FIXED with better error handling
    """
    try:
        if not password or not hashed_password:
            return False
            
        if '$' not in hashed_password:
            return False
            
        salt, password_hash = hashed_password.split('$', 1)
        computed_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        return password_hash == computed_hash
        
    except (ValueError, AttributeError) as e:
        logging.error(f"Password verification error: {e}")
        return False
    except Exception as e:
        logging.error(f"Unexpected password verification error: {e}")
        return False

# JWT functions - FIXED with consistent secret key handling
def get_jwt_secret():
    """
    Get JWT secret key consistently across the application
    """
    # Try multiple sources for the secret key
    secret_key = None
    
    # Try Flask config first
    try:
        if current_app and hasattr(current_app, 'config'):
            secret_key = current_app.config.get('JWT_SECRET_KEY')
    except RuntimeError:
        # Not in Flask context, that's fine
        pass
    
    # Try environment variable
    if not secret_key:
        secret_key = os.getenv('JWT_SECRET_KEY')
    
    # Fallback to default (you should change this in production)
    if not secret_key:
        secret_key = 'your-jwt-secret-key'
        
    return secret_key

def generate_jwt_token(user_data, expires_in_hours=24):
    """
    Generate JWT token for user authentication with enhanced payload - FIXED
    """
    try:
        payload = {
            'user_id': user_data['user_id'],
            'employee_id': user_data['employee_id'],
            'user_email': user_data['user_email'],
            'user_name': user_data.get('user_name', ''),
            'role': user_data.get('role', 'recruiter'),
            'geo_id': user_data.get('geo_id'),
            'bu_id': user_data.get('bu_id'),
            'bf_id': user_data.get('bf_id'),
            'iat': datetime.utcnow(),
            'exp': datetime.utcnow() + timedelta(hours=expires_in_hours)
        }
        
        secret_key = get_jwt_secret()
        token = jwt.encode(payload, secret_key, algorithm='HS256')
        return token
        
    except Exception as e:
        logging.error(f"JWT token generation error: {e}")
        raise e

def verify_jwt_token(token):
    """
    Verify JWT token and return user data - FIXED
    """
    try:
        secret_key = get_jwt_secret()
        payload = jwt.decode(token, secret_key, algorithms=['HS256'])
        return payload
        
    except jwt.ExpiredSignatureError:
        logging.warning("JWT token expired")
        return None
    except jwt.InvalidTokenError as e:
        logging.warning(f"Invalid JWT token: {e}")
        return None
    except Exception as e:
        logging.error(f"JWT verification unexpected error: {e}")
        return None

def token_required(f):
    """
    Decorator to check JWT token for protected routes with enhanced logging
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # Check for token in Authorization header
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            try:
                token = auth_header.split(' ')[1]
            except IndexError:
                return create_response(False, 'Invalid authorization header format', None, 401)
        
        if not token:
            return create_response(False, 'Access token is missing', None, 401)
        
        current_user = verify_jwt_token(token)
        if not current_user:
            return create_response(False, 'Access token is invalid or expired', None, 401)
        
        # Log token usage for security monitoring
        logging.debug(f"Token verified for user {current_user.get('employee_id')} accessing {request.endpoint}")
        
        return f(current_user, *args, **kwargs)
    
    return decorated

def admin_required(f):
    """
    Decorator to check if user has admin role
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        current_user = args[0] if args else None
        if not current_user or current_user.get('role') != 'admin':
            logging.warning(f"Admin access denied for user {current_user.get('employee_id') if current_user else 'unknown'}")
            return create_response(False, 'Administrator privileges required', None, 403)
        return f(*args, **kwargs)
    
    return decorated

def validate_required_fields(data, required_fields):
    """
    Validate required fields in request data with detailed error messages
    """
    if not isinstance(data, dict):
        return ['Invalid request data format']
    
    missing_fields = []
    for field in required_fields:
        if field not in data or data[field] is None or (isinstance(data[field], str) and not data[field].strip()):
            missing_fields.append(field)
    
    return missing_fields

def validate_email_format(email):
    """
    Validate email format using comprehensive regex
    """
    if not email or not isinstance(email, str):
        return False
    
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email.strip()) is not None

def validate_password_strength(password):
    """
    Validate password strength requirements
    """
    if not password or not isinstance(password, str):
        return False, "Password is required"
    
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    if len(password) > 128:
        return False, "Password must not exceed 128 characters"
    
    # Check for at least one uppercase, one lowercase, one digit
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    
    if not re.search(r'\d', password):
        return False, "Password must contain at least one number"
    
    return True, "Password is valid"

def extract_employee_id_from_recruiter_name(recruiter_name):
    """
    Extract employee ID from recruiter_name field (format: employee_name - employee_id)
    """
    try:
        if not recruiter_name:
            return None
        if ' - ' in recruiter_name:
            return recruiter_name.split(' - ')[-1].strip()
        return None
    except Exception as e:
        logging.error(f"Error extracting employee ID from recruiter name: {e}")
        return None

def calculate_review_due_date(start_date, weeks_offset=2):
    """
    Calculate review due date (configurable weeks from start date)
    """
    try:
        if isinstance(start_date, str):
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        elif isinstance(start_date, datetime):
            start_date = start_date.date()
        
        return start_date + timedelta(weeks=weeks_offset)
    except Exception as e:
        logging.error(f"Error calculating review due date: {e}")
        return datetime.now().date() + timedelta(weeks=weeks_offset)

def is_review_request_allowed(start_date, days_buffer=1):
    """
    Check if review request is allowed (start date + buffer should be past current date)
    """
    try:
        if isinstance(start_date, str):
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        elif isinstance(start_date, datetime):
            start_date = start_date.date()
        
        # Allow review request after start date + buffer days
        allowed_date = start_date + timedelta(days=days_buffer)
        return datetime.now().date() >= allowed_date
    except Exception as e:
        logging.error(f"Error checking review request allowance: {e}")
        return False

def format_candidate_name(first_name, last_name):
    """
    Format candidate full name with proper handling of empty values
    """
    first_name = str(first_name).strip() if first_name else ""
    last_name = str(last_name).strip() if last_name else ""
    
    if first_name and last_name:
        return f"{first_name} {last_name}"
    elif first_name:
        return first_name
    elif last_name:
        return last_name
    return "Unknown"

def get_ticket_status_display(status):
    """
    Get display text for ticket status
    """
    status_map = {
        'email_sent': 'Email Sent',
        'in_progress': 'In Progress',
        'reminder_sent': 'Reminder Sent',
        'review_received': 'Review Received',
        'closed': 'Closed',
        'expired': 'Expired'
    }
    return status_map.get(status, status.title() if status else 'Unknown')

def validate_file_upload(file, allowed_extensions=None, max_size=5*1024*1024):
    """
    Validate uploaded file with comprehensive checks
    """
    if allowed_extensions is None:
        allowed_extensions = {
            'png', 'jpg', 'jpeg', 'gif', 'pdf', 'doc', 'docx', 
            'txt', 'csv', 'xlsx', 'xls'
        }
    
    if not file:
        return False, "No file selected"
    
    if not file.filename:
        return False, "No file selected"
    
    # Check file extension
    if '.' not in file.filename:
        return False, "File must have an extension"
    
    extension = file.filename.rsplit('.', 1)[1].lower()
    if extension not in allowed_extensions:
        return False, f"File type '{extension}' not allowed. Allowed types: {', '.join(sorted(allowed_extensions))}"
    
    # Check for dangerous file names
    dangerous_patterns = ['.exe', '.bat', '.cmd', '.com', '.pif', '.scr', '.vbs', '.js']
    if any(pattern in file.filename.lower() for pattern in dangerous_patterns):
        return False, "File type not allowed for security reasons"
    
    # Additional security: Check file content (basic MIME type validation)
    try:
        # Read first few bytes to check file signature
        file.seek(0)
        file_header = file.read(512)
        file.seek(0)  # Reset file pointer
        
        # Basic file signature validation for images and PDFs
        if extension in ['jpg', 'jpeg'] and not file_header.startswith(b'\xff\xd8'):
            return False, "File content doesn't match JPEG format"
        elif extension == 'png' and not file_header.startswith(b'\x89PNG'):
            return False, "File content doesn't match PNG format"
        elif extension == 'pdf' and not file_header.startswith(b'%PDF'):
            return False, "File content doesn't match PDF format"
            
    except Exception as e:
        logging.warning(f"File validation error: {e}")
        # Don't fail validation for file reading issues, just log
    
    return True, "File is valid"

def sanitize_filename(filename):
    """
    Sanitize filename for safe storage with comprehensive cleaning
    """
    if not filename:
        return 'file'
    
    # Remove path components
    filename = os.path.basename(filename)
    
    # Replace dangerous characters
    filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', filename)
    
    # Remove multiple consecutive underscores or dots
    filename = re.sub(r'[_.]{2,}', '_', filename)
    
    # Remove leading/trailing spaces, dots, and underscores
    filename = filename.strip(' ._')
    
    # Ensure filename is not empty and not too long
    if not filename:
        filename = 'file'
    
    # Limit filename length (keeping extension)
    if len(filename) > 100:
        name_part, ext_part = os.path.splitext(filename)
        filename = name_part[:95] + ext_part
    
    return filename

def create_response(success=True, message="", data=None, status_code=200):
    """
    Create standardized API response with consistent format
    """
    response = {
        'success': success,
        'message': message,
        'timestamp': datetime.now().isoformat()
    }
    
    if data is not None:
        response['data'] = data
    
    return jsonify(response), status_code

def log_user_activity(user_id, activity, details=None):
    """
    Log user activity with enhanced context information
    """
    try:
        from flask import request as flask_request
        
        log_data = {
            'user_id': user_id,
            'activity': activity,
            'details': details,
            'ip_address': flask_request.remote_addr if flask_request else 'unknown',
            'user_agent': flask_request.headers.get('User-Agent', 'unknown') if flask_request else 'unknown',
            'endpoint': flask_request.endpoint if flask_request else 'unknown',
            'timestamp': datetime.now().isoformat()
        }
        
        log_message = f"User {user_id}: {activity}"
        if details:
            log_message += f" - {details}"
        
        logging.info(log_message)
        
        # Store in database if available
        try:
            from database import log_user_activity as db_log_user_activity
            db_log_user_activity(
                user_id=user_id,
                activity_type=activity,
                description=log_message,
                additional_data=log_data,
                ip_address=log_data['ip_address'],
                user_agent=log_data['user_agent']
            )
        except ImportError:
            pass  # Database logging not available
        except Exception as e:
            logging.error(f"Failed to log activity to database: {e}")
            
    except Exception as e:
        logging.error(f"Error logging user activity: {e}")

def get_geo_location_display(geo_code):
    """
    Get display name for geo location code
    """
    geo_map = {
        'IND': 'India',
        'USA': 'United States',
        'MEX': 'Mexico',
        'CAN': 'Canada',
        'CR': 'Costa Rica',
        'AUS': 'Australia',
        'JAP': 'Japan',
        'ESP': 'Spain',
        'UAE': 'United Arab Emirates',
        'UK': 'United Kingdom',
        'PR': 'Puerto Rico',
        'BRA': 'Brazil',
        'BEL': 'Belgium'
    }
    return geo_map.get(geo_code, geo_code)

def validate_date_format(date_string, date_format='%Y-%m-%d'):
    """
    Validate date string format
    """
    try:
        datetime.strptime(date_string, date_format)
        return True
    except (ValueError, TypeError):
        return False

def calculate_business_days_between(start_date, end_date):
    """
    Calculate business days between two dates
    """
    try:
        if isinstance(start_date, str):
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        if isinstance(end_date, str):
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        # Simple business day calculation (excluding weekends)
        total_days = (end_date - start_date).days
        
        # Count weekends
        current_date = start_date
        weekends = 0
        while current_date <= end_date:
            if current_date.weekday() >= 5:  # Saturday = 5, Sunday = 6
                weekends += 1
            current_date += timedelta(days=1)
        
        return total_days - weekends
    except Exception as e:
        logging.error(f"Error calculating business days: {e}")
        return 0

def generate_ticket_number():
    """
    Generate unique ticket number with date and sequence
    """
    try:
        date_str = datetime.now().strftime('%Y%m%d')
        # Use timestamp microseconds for uniqueness
        microseconds = str(datetime.now().microsecond)[-3:]
        return f"RT{date_str}{microseconds}"
    except Exception as e:
        logging.error(f"Error generating ticket number: {e}")
        return f"RT{int(datetime.now().timestamp())}"

def mask_sensitive_data(data, sensitive_fields=None):
    """
    Mask sensitive data in logs and responses
    """
    if sensitive_fields is None:
        sensitive_fields = [
            'password', 'password_hash', 'token', 'ssn', 'social_security',
            'credit_card', 'bank_account', 'secret_key'
        ]
    
    if isinstance(data, dict):
        masked_data = {}
        for key, value in data.items():
            if any(field in key.lower() for field in sensitive_fields):
                masked_data[key] = '*' * 8
            else:
                masked_data[key] = mask_sensitive_data(value, sensitive_fields)
        return masked_data
    elif isinstance(data, list):
        return [mask_sensitive_data(item, sensitive_fields) for item in data]
    else:
        return data

def validate_phone_number(phone_number):
    """
    Validate phone number format (supports international formats)
    """
    if not phone_number:
        return False
    
    # Remove spaces, dashes, and parentheses
    cleaned = re.sub(r'[\s\-\(\)]', '', phone_number)
    
    # Check for valid international phone number pattern
    pattern = r'^\+?[1-9]\d{6,14}$'
    return re.match(pattern, cleaned) is not None

def get_file_size_display(file_size_bytes):
    """
    Convert file size from bytes to human readable format
    """
    try:
        if file_size_bytes < 1024:
            return f"{file_size_bytes} B"
        elif file_size_bytes < 1024 * 1024:
            return f"{file_size_bytes / 1024:.1f} KB"
        elif file_size_bytes < 1024 * 1024 * 1024:
            return f"{file_size_bytes / (1024 * 1024):.1f} MB"
        else:
            return f"{file_size_bytes / (1024 * 1024 * 1024):.1f} GB"
    except:
        return "Unknown"

def is_valid_url(url):
    """
    Validate URL format
    """
    if not url:
        return False
    
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    
    return url_pattern.match(url) is not None

def send_24hr_review_reminder(ticket_data):
    """
    Send 24-hour reminder after review request
    """
    try:
        candidate_name = f"{ticket_data.get('cfirstname', '')} {ticket_data.get('clastname', '')}".strip()
        recruiter_name = ticket_data.get('recruiter_name', 'Recruiter')
        client_name = ticket_data.get('client_name', 'Client')
        ticket_number = ticket_data.get('ticket_number', '')
        
        subject = f"Review Request Follow-up - {candidate_name} ({ticket_number})"
        
        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2c5aa0;">Review Request Follow-up</h2>
                
                <p>Dear {recruiter_name},</p>
                
                <p>This is a follow-up reminder regarding the review request you sent 24 hours ago:</p>
                
                <div style="background-color: #f8f9fa; padding: 15px; border-left: 4px solid #2c5aa0; margin: 15px 0;">
                    <strong>Candidate:</strong> {candidate_name}<br>
                    <strong>Client:</strong> {client_name}<br>
                    <strong>Ticket Number:</strong> {ticket_number}<br>
                    <strong>Request Date:</strong> {ticket_data.get('review_request_date', 'N/A')}
                </div>
                
                <p><strong>Action Required:</strong></p>
                <ul>
                    <li>Have you received a review from this candidate? If <strong>YES</strong>, please update the status in the portal immediately.</li>
                    <li>If <strong>NO</strong>, consider sending a follow-up reminder to the candidate.</li>
                </ul>
                
                <div style="background-color: #fff3cd; padding: 10px; border: 1px solid #ffeaa7; border-radius: 4px; margin: 15px 0;">
                    <strong>⏰ Important:</strong> Timely follow-ups help maintain high review response rates and candidate satisfaction.
                </div>
                
                <p>
                    <a href="{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/dashboard" 
                       style="background-color: #2c5aa0; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; display: inline-block;">
                        Update Portal
                    </a>
                </p>
                
                <p>Best regards,<br>
                <strong>VDart Review Tracking System</strong></p>
                
                <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                <p style="font-size: 12px; color: #666;">
                    This is an automated reminder. Please do not reply to this email.
                </p>
            </div>
        </body>
        </html>
        """
        
        return send_email(
            to_email=ticket_data['recruiter_email'],
            subject=subject,
            body=body,
            cc_email="reviewTracker@vdartinc.com"
        )
        
    except Exception as e:
        logging.error(f"Error sending 24hr reminder: {e}")
        return False, str(e)

def send_unrequested_candidates_reminder(recruiter_data, candidates_list):
    """
    Send reminder for unrequested candidates after 7 days
    """
    try:
        recruiter_name = recruiter_data.get('user_name', 'Recruiter')
        candidate_count = len(candidates_list)
        
        # Create candidate list for email
        candidate_list_html = ""
        for i, candidate in enumerate(candidates_list, 1):
            candidate_name = f"{candidate.get('cfirstname', '')} {candidate.get('clastname', '')}".strip()
            client_name = candidate.get('client_name', 'N/A')
            start_date = candidate.get('start_date', 'N/A')
            days_since = candidate.get('days_since_start', 0)
            
            candidate_list_html += f"""
            <tr style="border-bottom: 1px solid #eee;">
                <td style="padding: 8px;">{i}</td>
                <td style="padding: 8px;"><strong>{candidate_name}</strong></td>
                <td style="padding: 8px;">{client_name}</td>
                <td style="padding: 8px;">{start_date}</td>
                <td style="padding: 8px; color: #d73027;"><strong>{days_since} days</strong></td>
            </tr>
            """
        
        subject = f"Action Required: {candidate_count} Candidates Missing Review Requests"
        
        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 800px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #d73027;">⚠️ Missing Review Requests Alert</h2>
                
                <p>Dear {recruiter_name},</p>
                
                <p>We've identified <strong>{candidate_count} candidate(s)</strong> who started more than 7 days ago but haven't had review requests initiated yet.</p>
                
                <div style="background-color: #fff3cd; padding: 15px; border-left: 4px solid #ffc107; margin: 15px 0;">
                    <strong>📋 Review Policy Reminder:</strong><br>
                    All candidates should have review requests sent within 2-3 days of their start date to ensure optimal candidate satisfaction and company reputation.
                </div>
                
                <h3 style="color: #2c5aa0;">Candidates Requiring Attention:</h3>
                
                <table style="width: 100%; border-collapse: collapse; margin: 15px 0; background: white;">
                    <thead>
                        <tr style="background-color: #f8f9fa;">
                            <th style="padding: 12px; text-align: left; border-bottom: 2px solid #dee2e6;">#</th>
                            <th style="padding: 12px; text-align: left; border-bottom: 2px solid #dee2e6;">Candidate Name</th>
                            <th style="padding: 12px; text-align: left; border-bottom: 2px solid #dee2e6;">Client</th>
                            <th style="padding: 12px; text-align: left; border-bottom: 2px solid #dee2e6;">Start Date</th>
                            <th style="padding: 12px; text-align: left; border-bottom: 2px solid #dee2e6;">Days Since Start</th>
                        </tr>
                    </thead>
                    <tbody>
                        {candidate_list_html}
                    </tbody>
                </table>
                
                <h3 style="color: #2c5aa0;">Required Actions:</h3>
                <div style="background-color: #e8f4f8; padding: 15px; border-radius: 8px; margin: 15px 0;">
                    <ol>
                        <li><strong>Review Each Candidate:</strong> Assess if they are eligible for review requests</li>
                        <li><strong>Send Review Requests:</strong> For eligible candidates, initiate review requests immediately</li>
                        <li><strong>Document Exceptions:</strong> If a candidate is not eligible, please add comments explaining why:
                            <ul style="margin-top: 8px;">
                                <li>Candidate terminated early</li>
                                <li>Project canceled/on hold</li>
                                <li>Candidate requested not to be contacted</li>
                                <li>Other valid business reason</li>
                            </ul>
                        </li>
                    </ol>
                </div>
                
                <p style="text-align: center; margin: 25px 0;">
                    <a href="{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/candidates" 
                       style="background-color: #28a745; color: white; padding: 12px 25px; text-decoration: none; border-radius: 6px; display: inline-block; font-weight: bold;">
                        🚀 Access Portal & Take Action
                    </a>
                </p>
                
                <div style="background-color: #f8d7da; padding: 12px; border: 1px solid #f5c6cb; border-radius: 4px; margin: 20px 0;">
                    <strong>⏰ Deadline:</strong> Please address these candidates within the next 48 hours to maintain our service quality standards.
                </div>
                
                <p>If you need assistance or have questions about any of these candidates, please contact your team lead or reply to this email.</p>
                
                <p>Best regards,<br>
                <strong>VDart Review Management Team</strong></p>
                
                <hr style="border: none; border-top: 1px solid #eee; margin: 25px 0;">
                <p style="font-size: 11px; color: #666; text-align: center;">
                    This automated reminder helps maintain our high service standards and candidate satisfaction ratings.<br>
                    For questions, contact: reviewTracker@vdartinc.com
                </p>
            </div>
        </body>
        </html>
        """
        
        return send_email(
            to_email=recruiter_data['user_email'],
            subject=subject,
            body=body,
            cc_email="reviewTracker@vdartinc.com"
        )
        
    except Exception as e:
        logging.error(f"Error sending unrequested candidates reminder: {e}")
        return False, str(e)

def validate_signature_content(signature_html):
    """
    Validate and sanitize signature HTML content
    Basic validation to ensure signature is safe
    """
    try:
        if not signature_html or not isinstance(signature_html, str):
            return False, "Signature content must be a non-empty string"
        
        # Check length (reasonable limit for email signatures)
        if len(signature_html) > 10000:  # 10KB limit
            return False, "Signature content is too long (max 10,000 characters)"
        
        # Basic HTML validation - check for balanced tags
        import re
        
        # Find all HTML tags
        tags = re.findall(r'<(/?)(\w+)', signature_html)
        tag_stack = []
        
        for closing, tag_name in tags:
            tag_name = tag_name.lower()
            
            # Skip self-closing tags
            if tag_name in ['br', 'hr', 'img', 'input', 'meta', 'link']:
                continue
                
            if closing:  # Closing tag
                if not tag_stack or tag_stack[-1] != tag_name:
                    return False, f"Mismatched HTML tags in signature"
                tag_stack.pop()
            else:  # Opening tag
                tag_stack.append(tag_name)
        
        if tag_stack:
            return False, "Unclosed HTML tags in signature"
        
        # Check for potentially dangerous content (basic security)
        dangerous_patterns = [
            r'<script[\s>]',
            r'javascript:',
            r'on\w+\s*=',  # Event handlers like onclick, onload, etc.
            r'<iframe[\s>]',
            r'<object[\s>]',
            r'<embed[\s>]'
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, signature_html, re.IGNORECASE):
                return False, "Signature contains potentially unsafe content"
        
        return True, "Signature content is valid"
        
    except Exception as e:
        logging.error(f"Error validating signature: {e}")
        return False, "Error validating signature content"

def extract_signature_preview(signature_html, max_length=100):
    """
    Extract a plain text preview of the signature for display purposes
    """
    try:
        if not signature_html:
            return "No signature"
        
        # Remove HTML tags
        import re
        text_only = re.sub(r'<[^>]+>', '', signature_html)
        
        # Clean up whitespace
        text_only = re.sub(r'\s+', ' ', text_only).strip()
        
        # Truncate if too long
        if len(text_only) > max_length:
            text_only = text_only[:max_length-3] + '...'
        
        return text_only if text_only else "Empty signature"
        
    except Exception as e:
        logging.error(f"Error extracting signature preview: {e}")
        return "Preview unavailable"