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
import csv
import io
import pandas as pd
import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from functools import wraps
from flask import request, jsonify, current_app

# Email configuration for admin notifications
ADMIN_FROM_EMAIL = os.getenv('ADMIN_FROM_EMAIL', 'adminReviewTracker@vdartinc.com')
ADMIN_SMTP_SERVER = "smtp.gmail.com"
ADMIN_SMTP_PORT = 587
ADMIN_EMAIL_USERNAME = "sugil.s@vdartinc.com"
ADMIN_EMAIL_PASSWORD = "rwoe tqvb wwgj yvee"

# ===============================================
# ADMIN RESPONSE HELPER FUNCTIONS
# ===============================================

def create_admin_response(success=True, message="", data=None, status_code=200):
    """
    Create standardized admin API response with consistent format
    """
    response = {
        'success': success,
        'message': message,
        'timestamp': datetime.now().isoformat(),
        'module': 'admin'
    }
    
    if data is not None:
        response['data'] = data
    
    return jsonify(response), status_code

# ===============================================
# ADMIN VALIDATION FUNCTIONS
# ===============================================

def validate_admin_required_fields(data, required_fields):
    """
    Validate required fields in admin request data with detailed error messages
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

def validate_admin_permissions(current_admin, required_permissions):
    """
    Validate admin has required permissions for specific actions
    """
    if not current_admin or current_admin.get('role') != 'admin':
        return False
    
    # For now, all admins have full permissions
    # This can be expanded later for role-based permissions
    admin_permissions = ['dashboard', 'user_management', 'ticket_management', 'review_management', 'export_data', 'system_admin']
    
    if isinstance(required_permissions, str):
        required_permissions = [required_permissions]
    
    return all(perm in admin_permissions for perm in required_permissions)

def validate_date_range(start_date, end_date):
    """
    Validate date range parameters for admin queries
    """
    try:
        if start_date:
            start = datetime.strptime(start_date, '%Y-%m-%d')
        if end_date:
            end = datetime.strptime(end_date, '%Y-%m-%d')
        
        if start_date and end_date:
            if start > end:
                return False, "Start date cannot be after end date"
            
            # Check if date range is reasonable (not more than 2 years)
            if (end - start).days > 730:
                return False, "Date range cannot exceed 2 years"
        
        return True, "Valid date range"
        
    except ValueError:
        return False, "Invalid date format. Use YYYY-MM-DD"

def validate_export_parameters(filter_period, format_type='csv'):
    """
    Validate export parameters
    """
    valid_periods = ['7', '30', '90', '180', '365', 'all']
    valid_formats = ['csv', 'json', 'excel']
    
    if filter_period not in valid_periods:
        return False, f"Invalid filter period. Valid options: {', '.join(valid_periods)}"
    
    if format_type not in valid_formats:
        return False, f"Invalid format. Valid options: {', '.join(valid_formats)}"
    
    return True, "Valid export parameters"

# ===============================================
# ADMIN AUTHENTICATION & JWT FUNCTIONS
# ===============================================

def get_admin_jwt_secret():
    """
    Get JWT secret key for admin tokens
    """
    secret_key = None
    
    try:
        if current_app and hasattr(current_app, 'config'):
            secret_key = current_app.config.get('JWT_SECRET_KEY')
    except RuntimeError:
        pass
    
    if not secret_key:
        secret_key = os.getenv('JWT_SECRET_KEY')
    
    if not secret_key:
        secret_key = 'your-admin-jwt-secret-key'
        
    return secret_key

def generate_admin_jwt_token(admin_user_data, expires_in_hours=8):
    """
    Generate JWT token for admin authentication (shorter expiry for security)
    """
    try:
        payload = {
            'user_id': admin_user_data['user_id'],
            'employee_id': admin_user_data['employee_id'],
            'user_email': admin_user_data['user_email'],
            'user_name': admin_user_data.get('user_name', ''),
            'role': admin_user_data.get('role', 'admin'),
            'is_admin': True,
            'permissions': ['dashboard', 'user_management', 'ticket_management', 'review_management', 'export_data'],
            'iat': datetime.utcnow(),
            'exp': datetime.utcnow() + timedelta(hours=expires_in_hours)
        }
        
        secret_key = get_admin_jwt_secret()
        token = jwt.encode(payload, secret_key, algorithm='HS256')
        return token
        
    except Exception as e:
        logging.error(f"Admin JWT token generation error: {e}")
        raise e

def verify_admin_jwt_token(token):
    """
    Verify admin JWT token and return user data
    """
    try:
        secret_key = get_admin_jwt_secret()
        payload = jwt.decode(token, secret_key, algorithms=['HS256'])
        
        # Additional validation for admin tokens
        if not payload.get('is_admin') or payload.get('role') != 'admin':
            logging.warning(f"Non-admin token used for admin endpoint")
            return None
            
        return payload
        
    except jwt.ExpiredSignatureError:
        logging.warning("Admin JWT token expired")
        return None
    except jwt.InvalidTokenError as e:
        logging.warning(f"Invalid admin JWT token: {e}")
        return None
    except Exception as e:
        logging.error(f"Admin JWT verification unexpected error: {e}")
        return None

def admin_token_required(f):
    """
    Decorator to check admin JWT token for protected routes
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
                return create_admin_response(False, 'Invalid authorization header format', None, 401)
        
        if not token:
            return create_admin_response(False, 'Admin access token is missing', None, 401)
        
        current_admin = verify_admin_jwt_token(token)
        if not current_admin:
            return create_admin_response(False, 'Admin access token is invalid or expired', None, 401)
        
        # Log admin token usage for security monitoring
        logging.info(f"Admin token verified for user {current_admin.get('employee_id')} accessing {request.endpoint}")
        
        return f(current_admin, *args, **kwargs)
    
    return decorated

def admin_role_required(f):
    """
    Decorator to double-check admin role (used in combination with token_required)
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        current_admin = args[0] if args else None
        if not current_admin or current_admin.get('role') != 'admin' or not current_admin.get('is_admin'):
            logging.warning(f"Non-admin user attempted admin access: {current_admin.get('employee_id') if current_admin else 'unknown'}")
            return create_admin_response(False, 'Administrative privileges required', None, 403)
        return f(*args, **kwargs)
    
    return decorated

# ===============================================
# PASSWORD & SECURITY FUNCTIONS
# ===============================================

def hash_password(password):
    """
    Hash password using SHA-256 with salt (consistent with main system)
    """
    salt = secrets.token_hex(16)
    password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
    return f"{salt}${password_hash}"

def verify_password(password, hashed_password):
    """
    Verify password against hash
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
        logging.error(f"Admin password verification error: {e}")
        return False
    except Exception as e:
        logging.error(f"Unexpected admin password verification error: {e}")
        return False

def generate_password_reset_token(user_id, expires_in_hours=24):
    """
    Generate temporary password reset token
    """
    try:
        payload = {
            'user_id': user_id,
            'purpose': 'password_reset',
            'iat': datetime.utcnow(),
            'exp': datetime.utcnow() + timedelta(hours=expires_in_hours)
        }
        
        secret_key = get_admin_jwt_secret()
        token = jwt.encode(payload, secret_key, algorithm='HS256')
        return token
        
    except Exception as e:
        logging.error(f"Password reset token generation error: {e}")
        raise e

# ===============================================
# ADMIN EMAIL FUNCTIONS
# ===============================================

def send_admin_email(to_email, subject, body, cc_email=None):
    """
    Send email for admin notifications with enhanced error handling
    """
    try:
        # Validate inputs
        if not to_email:
            return False, "Recipient email is required"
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
        msg['From'] = ADMIN_FROM_EMAIL
        msg['To'] = to_email
        msg['Subject'] = f"[ADMIN] {subject}"
        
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
        
        server = smtplib.SMTP(ADMIN_SMTP_SERVER, ADMIN_SMTP_PORT)
        server.starttls()
        server.login(ADMIN_EMAIL_USERNAME, ADMIN_EMAIL_PASSWORD)
        text = msg.as_string()
        server.sendmail(ADMIN_FROM_EMAIL, recipients, text)
        server.quit()
        
        logging.info(f"Admin email sent successfully to {to_email}")
        return True, "Email sent successfully"
        
    except AttributeError as e:
        logging.error(f"Attribute error in admin send_email (likely None value): {e}")
        return False, f"Email parameter error: {str(e)}"
    except Exception as e:
        logging.error(f"Error sending admin email to {to_email if 'to_email' in locals() else 'unknown'}: {e}")
        return False, str(e)

def send_password_reset_email(user_email, user_name, temporary_password):
    """
    Send password reset email to user (admin-initiated)
    """
    try:
        subject = "Password Reset by Administrator"
        
        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #d73027;">🔐 Password Reset Notice</h2>
                
                <p>Dear {user_name},</p>
                
                <p>Your password has been reset by a system administrator. Please use the temporary password below to log in:</p>
                
                <div style="background-color: #f8f9fa; padding: 15px; border-left: 4px solid #d73027; margin: 15px 0; font-family: monospace;">
                    <strong>Temporary Password:</strong> {temporary_password}
                </div>
                
                <div style="background-color: #fff3cd; padding: 15px; border: 1px solid #ffeaa7; border-radius: 4px; margin: 15px 0;">
                    <strong>⚠️ Important Security Instructions:</strong>
                    <ul>
                        <li>Log in immediately and change this password</li>
                        <li>Choose a strong, unique password</li>
                        <li>Do not share this temporary password with anyone</li>
                        <li>Delete this email after changing your password</li>
                    </ul>
                </div>
                
                <p>
                    <a href="{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/login" 
                       style="background-color: #2c5aa0; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; display: inline-block;">
                        Login Now
                    </a>
                </p>
                
                <p>If you did not request this password reset, please contact your system administrator immediately.</p>
                
                <p>Best regards,<br>
                <strong>VDart Review System Administration</strong></p>
                
                <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                <p style="font-size: 12px; color: #666;">
                    This password reset was initiated by system administration. If you have questions, please contact your IT support team.
                </p>
            </div>
        </body>
        </html>
        """
        
        return send_admin_email(user_email, subject, body)
        
    except Exception as e:
        logging.error(f"Error sending password reset email: {e}")
        return False, str(e)

def send_user_promotion_notification(user_email, user_name, promoted_by_admin):
    """
    Send notification when user is promoted to admin
    """
    try:
        subject = "Account Promotion - Administrative Access Granted"
        
        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #28a745;">🎉 Administrative Access Granted</h2>
                
                <p>Dear {user_name},</p>
                
                <p>Congratulations! Your account has been upgraded with administrative privileges by {promoted_by_admin}.</p>
                
                <div style="background-color: #d4edda; padding: 15px; border-left: 4px solid #28a745; margin: 15px 0;">
                    <strong>New Capabilities:</strong>
                    <ul>
                        <li>Access to Admin Dashboard</li>
                        <li>User Management Functions</li>
                        <li>System-wide Ticket & Review Management</li>
                        <li>Data Export & Reporting</li>
                        <li>System Administration Tools</li>
                    </ul>
                </div>
                
                <p>
                    <a href="{os.getenv('ADMIN_FRONTEND_URL', 'http://localhost:3000/admin')}" 
                       style="background-color: #28a745; color: white; padding: 12px 25px; text-decoration: none; border-radius: 6px; display: inline-block; font-weight: bold;">
                        Access Admin Panel
                    </a>
                </p>
                
                <div style="background-color: #fff3cd; padding: 12px; border: 1px solid #ffeaa7; border-radius: 4px; margin: 15px 0;">
                    <strong>Important:</strong> With great power comes great responsibility. Please use your administrative access responsibly and in accordance with company policies.
                </div>
                
                <p>If you have any questions about your new role or need training on administrative functions, please contact the system administration team.</p>
                
                <p>Best regards,<br>
                <strong>VDart Review System Administration</strong></p>
            </div>
        </body>
        </html>
        """
        
        return send_admin_email(user_email, subject, body, cc_email="reviewTracker@vdartinc.com")
        
    except Exception as e:
        logging.error(f"Error sending promotion notification: {e}")
        return False, str(e)

# ===============================================
# ADMIN LOGGING FUNCTIONS
# ===============================================

def log_admin_activity(admin_id, activity, details=None, ip_address=None, user_agent=None):
    """
    Log admin activity with enhanced context and security tracking
    """
    try:
        from flask import request as flask_request
        
        # Get additional context from request if available
        if not ip_address and flask_request:
            ip_address = flask_request.remote_addr
        
        if not user_agent and flask_request:
            user_agent = flask_request.headers.get('User-Agent', 'unknown')
        
        log_data = {
            'admin_id': admin_id,
            'activity': activity,
            'details': details,
            'ip_address': ip_address or 'unknown',
            'user_agent': user_agent or 'unknown',
            'endpoint': flask_request.endpoint if flask_request else 'unknown',
            'method': flask_request.method if flask_request else 'unknown',
            'timestamp': datetime.now().isoformat(),
            'module': 'admin'
        }
        
        log_message = f"ADMIN {admin_id}: {activity}"
        if details:
            log_message += f" - {details}"
        
        logging.info(log_message)
        
        # Store in database if available
        try:
            from adminDatabase import log_admin_activity_db
            log_admin_activity_db(
                admin_id=admin_id,
                activity_type=activity,
                description=log_message,
                additional_data=log_data,
                ip_address=ip_address or 'unknown',
                user_agent=user_agent or 'unknown'
            )
        except ImportError:
            pass  # Database logging not available
        except Exception as e:
            logging.error(f"Failed to log admin activity to database: {e}")
            
    except Exception as e:
        logging.error(f"Error logging admin activity: {e}")

# ===============================================
# ADMIN DATA FORMATTING FUNCTIONS
# ===============================================

# def format_export_filename(base_name, filter_period, format_type='csv'):
#     """
#     Format filename for admin exports with timestamp and filters
#     """
#     try:
#         timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
#         # Add filter period to filename
#         period_suffix = ""
#         if filter_period == '7':
#             period_suffix = "_7days"
#         elif filter_period == '30':
#             period_suffix = "_30days"
#         elif filter_period == '90':
#             period_suffix = "_90days"
#         elif filter_period == '365':
#             period_suffix = "_1year"
#         elif filter_period == 'all':
#             period_suffix = "_all_time"
#         else:
#             period_suffix = f"_{filter_period}days"
        
#         extension = 'csv' if format_type == 'csv' else format_type
#         filename = f"{base_name}{period_suffix}_{timestamp}.{extension}"
        
#         # Sanitize filename
#         filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', filename)
        
#         return filename
        
#     except Exception as e:
#         logging.error(f"Error formatting export filename: {e}")
#         return f"{base_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

def format_admin_user_display(user_data):
    """
    Format user data for admin display with role indicators
    """
    try:
        display_name = user_data.get('user_name', 'Unknown')
        employee_id = user_data.get('employee_id', '')
        role = user_data.get('role', 'user')
        
        # Add role indicator
        if role == 'admin':
            display_name += " 👑"
        elif role == 'recruiter':
            display_name += " 📋"
        
        # Add employee ID if available
        if employee_id:
            display_name += f" ({employee_id})"
        
        return display_name
        
    except Exception as e:
        logging.error(f"Error formatting admin user display: {e}")
        return "Unknown User"

def format_admin_stats_display(stats_data):
    """
    Format statistics data for admin dashboard display
    """
    try:
        formatted_stats = {}
        
        for key, value in stats_data.items():
            if isinstance(value, float):
                # Format decimal places for percentages and ratings
                if 'rate' in key.lower() or 'percentage' in key.lower():
                    formatted_stats[key] = f"{value:.1f}%"
                elif 'rating' in key.lower() or 'avg' in key.lower():
                    formatted_stats[key] = f"{value:.2f}"
                else:
                    formatted_stats[key] = f"{value:.2f}"
            elif isinstance(value, int):
                # Add thousand separators for large numbers
                if value >= 1000:
                    formatted_stats[key] = f"{value:,}"
                else:
                    formatted_stats[key] = str(value)
            else:
                formatted_stats[key] = str(value) if value is not None else "N/A"
        
        return formatted_stats
        
    except Exception as e:
        logging.error(f"Error formatting admin stats display: {e}")
        return stats_data

# ===============================================
# ADMIN UTILITY FUNCTIONS
# ===============================================

def calculate_admin_date_range(period_filter):
    """
    Calculate date range based on admin filter period
    """
    try:
        end_date = datetime.now().date()
        
        if period_filter == '7':
            start_date = end_date - timedelta(days=7)
        elif period_filter == '30':
            start_date = end_date - timedelta(days=30)
        elif period_filter == '90':
            start_date = end_date - timedelta(days=90)
        elif period_filter == '180':
            start_date = end_date - timedelta(days=180)
        elif period_filter == '365':
            start_date = end_date - timedelta(days=365)
        elif period_filter == 'all':
            start_date = None
        else:
            # Default to 30 days
            start_date = end_date - timedelta(days=30)
        
        return start_date, end_date
        
    except Exception as e:
        logging.error(f"Error calculating admin date range: {e}")
        return datetime.now().date() - timedelta(days=30), datetime.now().date()

def get_admin_pagination_info(page, limit, total_count):
    """
    Calculate pagination information for admin list views
    """
    try:
        page = max(1, int(page))
        limit = max(1, min(100, int(limit)))  # Cap at 100 records per page
        total_count = max(0, int(total_count))
        
        total_pages = (total_count + limit - 1) // limit
        offset = (page - 1) * limit
        
        has_next = page < total_pages
        has_prev = page > 1
        
        return {
            'page': page,
            'limit': limit,
            'total_count': total_count,
            'total_pages': total_pages,
            'offset': offset,
            'has_next': has_next,
            'has_prev': has_prev,
            'start_record': offset + 1 if total_count > 0 else 0,
            'end_record': min(offset + limit, total_count)
        }
        
    except Exception as e:
        logging.error(f"Error calculating admin pagination: {e}")
        return {
            'page': 1,
            'limit': 20,
            'total_count': 0,
            'total_pages': 0,
            'offset': 0,
            'has_next': False,
            'has_prev': False,
            'start_record': 0,
            'end_record': 0
        }

def validate_admin_bulk_operation(operation_data, max_items=100):
    """
    Validate bulk operation parameters for admin actions
    """
    try:
        if not isinstance(operation_data, dict):
            return False, "Operation data must be a dictionary"
        
        # Check for required fields
        if 'items' not in operation_data or not operation_data['items']:
            return False, "No items specified for bulk operation"
        
        items = operation_data['items']
        if not isinstance(items, list):
            return False, "Items must be provided as a list"
        
        if len(items) > max_items:
            return False, f"Too many items. Maximum allowed: {max_items}"
        
        # Validate item IDs are integers
        for item in items:
            if not isinstance(item, (int, str)) or (isinstance(item, str) and not item.isdigit()):
                return False, "All item IDs must be valid integers"
        
        return True, "Valid bulk operation data"
        
    except Exception as e:
        logging.error(f"Error validating admin bulk operation: {e}")
        return False, f"Validation error: {str(e)}"

def sanitize_admin_search_query(search_query):
    """
    Sanitize search query for admin searches to prevent injection
    """
    try:
        if not search_query or not isinstance(search_query, str):
            return ""
        
        # Remove dangerous characters
        search_query = re.sub(r'[<>"\';\\]', '', search_query)
        
        # Limit length
        search_query = search_query[:100]
        
        # Strip whitespace
        search_query = search_query.strip()
        
        return search_query
        
    except Exception as e:
        logging.error(f"Error sanitizing admin search query: {e}")
        return ""

def generate_admin_report_summary(report_data, report_type):
    """
    Generate summary information for admin reports
    """
    try:
        summary = {
            'report_type': report_type,
            'generated_at': datetime.now().isoformat(),
            'total_records': 0,
            'summary_stats': {}
        }
        
        if report_type == 'user_performance':
            if 'users' in report_data:
                summary['total_records'] = len(report_data['users'])
                if report_data['users']:
                    total_reviews = sum(user.get('total_reviews', 0) for user in report_data['users'])
                    avg_rating = sum(user.get('avg_rating', 0) for user in report_data['users'] if user.get('avg_rating')) / len([u for u in report_data['users'] if u.get('avg_rating')])
                    
                    summary['summary_stats'] = {
                        'total_reviews_system': total_reviews,
                        'average_rating_system': round(avg_rating, 2) if avg_rating else 0,
                        'top_performer': max(report_data['users'], key=lambda x: x.get('avg_rating', 0)).get('user_name') if report_data['users'] else None
                    }
        
        elif report_type == 'review_analysis':
            if 'reviews' in report_data:
                summary['total_records'] = len(report_data['reviews'])
                if report_data['reviews']:
                    star_counts = {}
                    for review in report_data['reviews']:
                        stars = review.get('review_stars', 0)
                        star_counts[stars] = star_counts.get(stars, 0) + 1
                    
                    summary['summary_stats'] = {
                        'star_distribution': star_counts,
                        'most_common_rating': max(star_counts.items(), key=lambda x: x[1])[0] if star_counts else 0
                    }
        
        return summary
        
    except Exception as e:
        logging.error(f"Error generating admin report summary: {e}")
        return {
            'report_type': report_type,
            'generated_at': datetime.now().isoformat(),
            'total_records': 0,
            'summary_stats': {},
            'error': str(e)
        }

def mask_sensitive_admin_data(data, sensitive_fields=None):
    """
    Mask sensitive data in admin logs and responses
    """
    if sensitive_fields is None:
        sensitive_fields = [
            'password', 'password_hash', 'token', 'ssn', 'social_security',
            'credit_card', 'bank_account', 'secret_key', 'api_key', 'private_key'
        ]
    
    if isinstance(data, dict):
        masked_data = {}
        for key, value in data.items():
            if any(field in key.lower() for field in sensitive_fields):
                masked_data[key] = '*' * 8
            else:
                masked_data[key] = mask_sensitive_admin_data(value, sensitive_fields)
        return masked_data
    elif isinstance(data, list):
        return [mask_sensitive_admin_data(item, sensitive_fields) for item in data]
    else:
        return data

def validate_admin_ip_address(ip_address):
    """
    Validate admin IP address for security logging
    """
    try:
        if not ip_address or ip_address == 'unknown':
            return True  # Allow unknown IPs but log them
        
        # Basic IPv4/IPv6 validation
        import ipaddress
        ipaddress.ip_address(ip_address)
        return True
        
    except ValueError:
        logging.warning(f"Invalid IP address in admin request: {ip_address}")
        return False
    except Exception as e:
        logging.error(f"Error validating admin IP address: {e}")
        return False

def generate_admin_activity_summary(activities):
    """
    Generate summary of admin activities for reporting
    """
    try:
        if not activities:
            return {
                'total_activities': 0,
                'activity_types': {},
                'most_common_activity': None,
                'time_range': None
            }
        
        activity_types = {}
        for activity in activities:
            activity_type = activity.get('activity_type', 'unknown')
            activity_types[activity_type] = activity_types.get(activity_type, 0) + 1
        
        most_common = max(activity_types.items(), key=lambda x: x[1])[0] if activity_types else None
        
        # Get time range
        timestamps = [datetime.fromisoformat(a['created_at'].replace('Z', '+00:00')) for a in activities if a.get('created_at')]
        time_range = None
        if timestamps:
            time_range = {
                'earliest': min(timestamps).isoformat(),
                'latest': max(timestamps).isoformat()
            }
        
        return {
            'total_activities': len(activities),
            'activity_types': activity_types,
            'most_common_activity': most_common,
            'time_range': time_range
        }
        
    except Exception as e:
        logging.error(f"Error generating admin activity summary: {e}")
        return {
            'total_activities': 0,
            'activity_types': {},
            'most_common_activity': None,
            'time_range': None,
            'error': str(e)
        }


# =============================================================================
# UPDATES TO YOUR EXISTING adminHelper.py FILE
# =============================================================================

# ADD THESE IMPORTS at the top of your adminHelper.py file (after your existing imports):
import csv
import io
import pandas as pd
import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

# =============================================================================
# ADD THESE NEW EXPORT FUNCTIONS TO YOUR adminHelper.py FILE
# (Add them at the end of the file, before the last function)
# =============================================================================

# ===============================================
# DASHBOARD EXPORT FUNCTIONS
# ===============================================

def export_dashboard_analytics(export_type, days, format_type):
    """Export dashboard data to CSV/Excel format"""
    try:
        # This function will call the appropriate database functions
        # Import them from your adminDatabase file
        from adminDatabase import (
            get_overview_analytics_data,
            get_bu_wise_analysis_data, 
            get_recruiter_analysis_data,
            get_detailed_comments_data
        )
        
        # Get data based on export type
        if export_type == 'overview':
            data = get_overview_analytics_data(days)
            filename = format_export_filename("overview_analytics", str(days), format_type)
            
        elif export_type == 'bu_analysis':
            data = get_bu_wise_analysis_data(days)
            filename = format_export_filename("bu_analysis", str(days), format_type)
            
        elif export_type == 'recruiter_analysis':
            data = get_recruiter_analysis_data(days, limit=1000)
            filename = format_export_filename("recruiter_analysis", str(days), format_type)
            
        elif export_type == 'comments':
            data = get_detailed_comments_data(page=1, per_page=10000, days=days)
            filename = format_export_filename("comments_data", str(days), format_type)
            
        else:
            raise ValueError("Invalid export type")
        
        # Generate file based on format
        if format_type == 'csv':
            return generate_dashboard_csv_export(data, filename, export_type)
        elif format_type == 'excel':
            return generate_dashboard_excel_export(data, filename, export_type)
        else:
            raise ValueError("Invalid format type")
            
    except Exception as e:
        logging.error(f"Error exporting dashboard data: {e}")
        raise e

def generate_dashboard_csv_export(data, filename, export_type):
    """Generate CSV export for dashboard data"""
    output = io.StringIO()
    
    try:
        if export_type == 'overview':
            writer = csv.writer(output)
            writer.writerow(['Metric', 'Count', 'Percentage'])
            
            overview = data.get('overview', {})
            writer.writerow(['Total Candidates', overview.get('total_candidates', 0), '100.0'])
            writer.writerow(['Requests Sent', overview.get('requests_sent', 0), overview.get('requests_sent_percentage', 0)])
            writer.writerow(['Requests Not Sent', overview.get('requests_not_sent', 0), overview.get('requests_not_sent_percentage', 0)])
            writer.writerow(['Reviews Received', overview.get('reviews_received', 0), overview.get('reviews_received_percentage', 0)])
            writer.writerow(['Reviews Not Received', overview.get('reviews_not_received', 0), overview.get('reviews_not_received_percentage', 0)])
            writer.writerow(['Response Rate', '', overview.get('response_rate_percentage', 0)])
            
        elif export_type == 'bu_analysis':
            writer = csv.writer(output)
            writer.writerow(['BU Name', 'BU Code', 'Total Starts', 'Requests Sent', 'Requests Not Sent', 
                            'Reviews Received', 'Reviews Not Received', 'Response Rate %', 'Avg Rating', 'Five Star Reviews'])
            
            for bu in data.get('bu_analysis', []):
                writer.writerow([
                    bu.get('bu_name', ''), bu.get('bu_code', ''), bu.get('total_starts', 0),
                    bu.get('requests_sent', 0), bu.get('requests_not_sent', 0),
                    bu.get('reviews_received', 0), bu.get('reviews_not_received', 0),
                    bu.get('response_rate_percentage', 0), bu.get('avg_rating', 0),
                    bu.get('five_star_reviews', 0)
                ])
                
        elif export_type == 'recruiter_analysis':
            writer = csv.writer(output)
            writer.writerow(['Recruiter Name', 'Employee ID', 'BU Name', 'Total Starts', 'Requests Sent',
                            'Reviews Received', 'Response Rate %', 'Avg Rating', 'Five Star Reviews', 'Comments Count'])
            
            for recruiter in data.get('recruiters', []):
                writer.writerow([
                    recruiter.get('user_name', ''), recruiter.get('employee_id', ''),
                    recruiter.get('bu_name', ''), recruiter.get('total_starts', 0),
                    recruiter.get('requests_sent', 0), recruiter.get('reviews_received', 0),
                    recruiter.get('response_rate_percentage', 0), recruiter.get('avg_rating', 0),
                    recruiter.get('five_star_reviews', 0), recruiter.get('total_comments', 0)
                ])
                
        elif export_type == 'comments':
            writer = csv.writer(output)
            writer.writerow(['Comment ID', 'Candidate Name', 'Recruiter Name', 'Comment Type', 'Comment Reason',
                            'Comment Text', 'BU Name', 'Client', 'Job Title', 'Created At'])
            
            for comment in data.get('comments', []):
                writer.writerow([
                    comment.get('comment_id', ''), 
                    f"{comment.get('cfirstname', '')} {comment.get('clastname', '')}".strip(),
                    comment.get('recruiter_name', ''), comment.get('comment_type', ''),
                    comment.get('comment_reason', ''), comment.get('comment_text', ''),
                    comment.get('bu_name', ''), comment.get('client', ''),
                    comment.get('job_title', ''), comment.get('created_at', '')
                ])
        
        csv_content = output.getvalue()
        output.close()
        
        return {
            'filename': filename,
            'content': csv_content,
            'content_type': 'text/csv',
            'size': len(csv_content.encode('utf-8'))
        }
        
    except Exception as e:
        logging.error(f"Error generating CSV export: {e}")
        raise e

def generate_dashboard_excel_export(data, filename, export_type):
    """Generate Excel export for dashboard data using openpyxl"""
    output = io.BytesIO()
    
    try:
        # Create workbook and worksheet
        wb = Workbook()
        ws = wb.active
        ws.title = "Dashboard Data"
        
        # Define styles
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        
        if export_type == 'overview':
            overview = data.get('overview', {})
            
            # Set headers
            headers = ['Metric', 'Count', 'Percentage']
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
            
            # Add data rows
            rows_data = [
                ['Total Candidates', overview.get('total_candidates', 0), 100.0],
                ['Requests Sent', overview.get('requests_sent', 0), overview.get('requests_sent_percentage', 0)],
                ['Requests Not Sent', overview.get('requests_not_sent', 0), overview.get('requests_not_sent_percentage', 0)],
                ['Reviews Received', overview.get('reviews_received', 0), overview.get('reviews_received_percentage', 0)],
                ['Reviews Not Received', overview.get('reviews_not_received', 0), overview.get('reviews_not_received_percentage', 0)],
                ['Response Rate', '', overview.get('response_rate_percentage', 0)]
            ]
            
            for row_num, row_data in enumerate(rows_data, 2):
                for col_num, value in enumerate(row_data, 1):
                    ws.cell(row=row_num, column=col_num, value=value)
            
        elif export_type == 'bu_analysis':
            headers = ['BU Name', 'BU Code', 'Total Starts', 'Requests Sent', 'Requests Not Sent', 
                      'Reviews Received', 'Reviews Not Received', 'Response Rate %', 'Avg Rating', 'Five Star Reviews']
            
            # Set headers
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
            
            # Add data
            for row_num, bu in enumerate(data.get('bu_analysis', []), 2):
                row_data = [
                    bu.get('bu_name', ''), bu.get('bu_code', ''), bu.get('total_starts', 0),
                    bu.get('requests_sent', 0), bu.get('requests_not_sent', 0),
                    bu.get('reviews_received', 0), bu.get('reviews_not_received', 0),
                    bu.get('response_rate_percentage', 0), bu.get('avg_rating', 0),
                    bu.get('five_star_reviews', 0)
                ]
                for col_num, value in enumerate(row_data, 1):
                    ws.cell(row=row_num, column=col_num, value=value)
        
        elif export_type == 'recruiter_analysis':
            headers = ['Recruiter Name', 'Employee ID', 'BU Name', 'Total Starts', 'Requests Sent',
                      'Reviews Received', 'Response Rate %', 'Avg Rating', 'Five Star Reviews', 'Comments Count']
            
            # Set headers
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
            
            # Add data
            for row_num, recruiter in enumerate(data.get('recruiters', []), 2):
                row_data = [
                    recruiter.get('user_name', ''), recruiter.get('employee_id', ''),
                    recruiter.get('bu_name', ''), recruiter.get('total_starts', 0),
                    recruiter.get('requests_sent', 0), recruiter.get('reviews_received', 0),
                    recruiter.get('response_rate_percentage', 0), recruiter.get('avg_rating', 0),
                    recruiter.get('five_star_reviews', 0), recruiter.get('total_comments', 0)
                ]
                for col_num, value in enumerate(row_data, 1):
                    ws.cell(row=row_num, column=col_num, value=value)
        
        elif export_type == 'comments':
            headers = ['Comment ID', 'Candidate Name', 'Recruiter Name', 'Comment Type', 'Comment Reason',
                      'Comment Text', 'BU Name', 'Client', 'Job Title', 'Created At']
            
            # Set headers
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
            
            # Add data
            for row_num, comment in enumerate(data.get('comments', []), 2):
                row_data = [
                    comment.get('comment_id', ''),
                    f"{comment.get('cfirstname', '')} {comment.get('clastname', '')}".strip(),
                    comment.get('recruiter_name', ''), comment.get('comment_type', ''),
                    comment.get('comment_reason', ''), comment.get('comment_text', ''),
                    comment.get('bu_name', ''), comment.get('client', ''),
                    comment.get('job_title', ''), comment.get('created_at', '')
                ]
                for col_num, value in enumerate(row_data, 1):
                    ws.cell(row=row_num, column=col_num, value=value)
        
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Save to BytesIO
        wb.save(output)
        excel_content = output.getvalue()
        output.close()
        
        return {
            'filename': filename.replace('.csv', '.xlsx'),
            'content': excel_content,
            'content_type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'size': len(excel_content)
        }
        
    except Exception as e:
        logging.error(f"Error generating Excel export: {e}")
        raise e

# ===============================================
# UPDATE THE format_export_filename FUNCTION
# ===============================================

# REPLACE your existing format_export_filename function with this enhanced version:

def format_export_filename(base_name, filter_period, format_type='csv'):
    """
    Format filename for admin exports with timestamp and filters
    Enhanced version for dashboard exports
    """
    try:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Add filter period to filename
        period_suffix = ""
        if filter_period == '7':
            period_suffix = "_7days"
        elif filter_period == '30':
            period_suffix = "_30days"
        elif filter_period == '90':
            period_suffix = "_90days"
        elif filter_period == '180':
            period_suffix = "_180days"
        elif filter_period == '365':
            period_suffix = "_1year"
        elif filter_period == 'all':
            period_suffix = "_all_time"
        else:
            # Handle numeric strings
            try:
                days = int(filter_period)
                period_suffix = f"_{days}days"
            except (ValueError, TypeError):
                period_suffix = "_custom_period"
        
        extension = 'csv' if format_type == 'csv' else format_type
        filename = f"{base_name}{period_suffix}_{timestamp}.{extension}"
        
        # Sanitize filename - remove invalid characters
        filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', filename)
        
        return filename
        
    except Exception as e:
        logging.error(f"Error formatting export filename: {e}")
        return f"{base_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

# ===============================================
# ADDITIONAL HELPER FUNCTIONS FOR DASHBOARD
# ===============================================

def validate_dashboard_export_params(export_type, days, format_type):
    """Validate dashboard export parameters"""
    try:
        # Validate export type
        valid_export_types = ['overview', 'bu_analysis', 'recruiter_analysis', 'comments']
        if export_type not in valid_export_types:
            return False, f"Invalid export type. Valid options: {', '.join(valid_export_types)}"
        
        # Validate days
        try:
            days_int = int(days)
            if days_int < 1 or days_int > 365:
                return False, "Days must be between 1 and 365"
        except (ValueError, TypeError):
            return False, "Days must be a valid number"
        
        # Validate format
        valid_formats = ['csv', 'excel']
        if format_type not in valid_formats:
            return False, f"Invalid format type. Valid options: {', '.join(valid_formats)}"
        
        return True, "Valid export parameters"
        
    except Exception as e:
        logging.error(f"Error validating dashboard export parameters: {e}")
        return False, f"Validation error: {str(e)}"

def format_dashboard_response_data(data, data_type):
    """Format dashboard data for consistent API responses"""
    try:
        if data_type == 'overview':
            # Ensure all required fields are present with default values
            overview = data.get('overview', {})
            formatted_overview = {
                'total_candidates': overview.get('total_candidates', 0),
                'requests_sent': overview.get('requests_sent', 0),
                'requests_not_sent': overview.get('requests_not_sent', 0),
                'reviews_received': overview.get('reviews_received', 0),
                'reviews_not_received': overview.get('reviews_not_received', 0),
                'requests_sent_percentage': round(float(overview.get('requests_sent_percentage', 0)), 2),
                'requests_not_sent_percentage': round(float(overview.get('requests_not_sent_percentage', 0)), 2),
                'reviews_received_percentage': round(float(overview.get('reviews_received_percentage', 0)), 2),
                'reviews_not_received_percentage': round(float(overview.get('reviews_not_received_percentage', 0)), 2),
                'response_rate_percentage': round(float(overview.get('response_rate_percentage', 0)), 2)
            }
            data['overview'] = formatted_overview
            
        elif data_type == 'bu_analysis':
            # Format BU analysis data
            if 'bu_analysis' in data:
                for bu in data['bu_analysis']:
                    bu['response_rate_percentage'] = round(float(bu.get('response_rate_percentage', 0)), 2)
                    bu['avg_rating'] = round(float(bu.get('avg_rating', 0)), 2) if bu.get('avg_rating') else 0
            
        elif data_type == 'recruiter_analysis':
            # Format recruiter analysis data
            if 'recruiters' in data:
                for recruiter in data['recruiters']:
                    recruiter['response_rate_percentage'] = round(float(recruiter.get('response_rate_percentage', 0)), 2)
                    recruiter['avg_rating'] = round(float(recruiter.get('avg_rating', 0)), 2) if recruiter.get('avg_rating') else 0
        
        return data
        
    except Exception as e:
        logging.error(f"Error formatting dashboard response data: {e}")
        return data

def generate_dashboard_cache_key(endpoint, params):
    """Generate cache key for dashboard data"""
    try:
        import hashlib
        
        # Create consistent cache key from endpoint and parameters
        key_parts = [endpoint]
        if params:
            for key in sorted(params.keys()):
                if params[key] is not None:
                    key_parts.append(f"{key}:{params[key]}")
        
        key_string = "_".join(key_parts)
        cache_key = f"dashboard_{hashlib.md5(key_string.encode()).hexdigest()[:12]}"
        
        return cache_key
        
    except Exception as e:
        logging.error(f"Error generating dashboard cache key: {e}")
        return f"dashboard_default_{datetime.now().strftime('%Y%m%d_%H')}"

# =============================================================================
# INSTALLATION REQUIREMENTS
# =============================================================================

"""
To use the Excel export functionality, you need to install openpyxl:

pip install openpyxl

If you prefer using pandas for Excel export (alternative approach):
pip install pandas openpyxl

The current implementation uses openpyxl directly for better control over formatting.
"""

# =============================================================================
# SUMMARY OF CHANGES TO YOUR adminHelper.py:
# =============================================================================

"""
CHANGES TO MAKE:

1. ADD IMPORTS at the top:
   - import csv
   - import io  
   - import pandas as pd
   - import json
   - from openpyxl import Workbook
   - from openpyxl.styles import Font, PatternFill, Alignment

2. ADD NEW FUNCTIONS (copy-paste the entire functions):
   - export_dashboard_analytics()
   - generate_dashboard_csv_export()
   - generate_dashboard_excel_export()
   - validate_dashboard_export_params()
   - format_dashboard_response_data()
   - generate_dashboard_cache_key()

3. UPDATE EXISTING FUNCTION:
   - Replace your format_export_filename() with the enhanced version

4. INSTALL REQUIREMENTS:
   - pip install openpyxl

Your existing functions remain unchanged - these are pure additions that won't affect your current functionality.
"""