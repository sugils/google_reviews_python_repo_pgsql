from flask import Flask, request, jsonify
from flask_cors import CORS
import logging
import os
from datetime import datetime,timedelta
import psycopg2
import psycopg2.extras
from psycopg2 import pool

# Import user controllers
from controller import (
    AuthController, UserController, LookupController, CandidateController,
    ReviewController, TemplateController, DashboardController, SignatureController,
    ReminderController, CommentController
)

# Import admin controllers
from adminController import (
    AdminDashboardController, AdminUserController,
    AdminTicketController, AdminReviewController, AdminExportController
)



from adminDatabase import test_database_connection_comprehensive, AdminDatabaseManager
admin_db_manager = AdminDatabaseManager()


# Import helper functions (use regular helper for unified auth)
from helper import token_required, admin_required, create_response
from adminHelper import create_admin_response
from config import ProductionConfig, DevelopmentConfig



# Initialize Flask app
app = Flask(__name__)

# Determine environment
ENV = os.getenv('FLASK_ENV', 'production')
if ENV == 'development':
    app.config.from_object(DevelopmentConfig)
else:
    app.config.from_object(ProductionConfig)

# Configure CORS
CORS(app, 
     origins=app.config['CORS_ORIGINS'],
     methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
     allow_headers=["Content-Type", "Authorization", "X-Requested-With"],
     supports_credentials=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)

# Configuration
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-here')
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'your-jwt-secret-key')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Base URL prefixes
API_PREFIX = '/api/candidateReviews'
ADMIN_API_PREFIX = '/api/admin'

# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    return create_response(True, "Application is running", {
        'timestamp': datetime.now().isoformat(),
        'status': 'healthy',
        'version': '2.0.0'
    })

# ===============================================
# USER AUTHENTICATION ROUTES
# ===============================================

@app.route(f'{API_PREFIX}/auth/register', methods=['POST'])
def register():
    return AuthController.register()

@app.route(f'{API_PREFIX}/auth/login', methods=['POST'])
def login():
    return AuthController.login()

# ===============================================
# PUBLIC LOOKUP/DROPDOWN DATA ROUTES (NO AUTH REQUIRED)
# ===============================================

@app.route(f'{API_PREFIX}/public/dropdown-data', methods=['GET'])
def get_public_dropdown_data():
    """Get all dropdown data for registration form - PUBLIC ACCESS"""
    return LookupController.get_dropdown_data_public()

@app.route(f'{API_PREFIX}/public/teams', methods=['GET'])
def get_public_filtered_teams():
    """Get teams filtered by business unit and function - PUBLIC ACCESS"""
    return LookupController.get_filtered_teams_public()

@app.route(f'{API_PREFIX}/public/clients', methods=['GET'])
def get_public_filtered_clients():
    """Get clients filtered by geo location - PUBLIC ACCESS"""
    return LookupController.get_filtered_clients_public()

# ===============================================
# USER PROFILE ROUTES
# ===============================================

@app.route(f'{API_PREFIX}/user/profile', methods=['GET'])
@token_required
def get_profile(current_user):
    return UserController.get_profile(current_user)

@app.route(f'{API_PREFIX}/user/profile', methods=['PUT'])
@token_required
def update_profile(current_user):
    return UserController.update_profile(current_user)

# ===============================================
# PROTECTED LOOKUP/DROPDOWN DATA ROUTES (AUTH REQUIRED)
# ===============================================

@app.route(f'{API_PREFIX}/lookups/dropdown-data', methods=['GET'])
@token_required
def get_dropdown_data(current_user):
    """Get all dropdown data - AUTHENTICATED ACCESS"""
    return LookupController.get_dropdown_data(current_user)

@app.route(f'{API_PREFIX}/lookups/teams', methods=['GET'])
@token_required
def get_filtered_teams(current_user):
    """Get teams filtered by business unit and function - AUTHENTICATED ACCESS"""
    return LookupController.get_filtered_teams(current_user)

@app.route(f'{API_PREFIX}/lookups/clients', methods=['GET'])
@token_required
def get_filtered_clients(current_user):
    """Get clients filtered by geo location - AUTHENTICATED ACCESS"""
    return LookupController.get_filtered_clients(current_user)

# ===============================================
# DASHBOARD ROUTES
# ===============================================

@app.route(f'{API_PREFIX}/dashboard', methods=['GET'])
@token_required
def get_dashboard_data(current_user):
    return DashboardController.get_dashboard_data(current_user)

@app.route(f'{API_PREFIX}/dashboard/analytics', methods=['GET'])
@token_required
def get_analytics(current_user):
    return DashboardController.get_analytics(current_user)

# ===============================================
# CANDIDATE ROUTES
# ===============================================

@app.route(f'{API_PREFIX}/candidates', methods=['GET'])
@token_required
def get_candidates(current_user):
    return CandidateController.get_candidates(current_user)

@app.route(f'{API_PREFIX}/candidates/details', methods=['GET'])
@token_required
def get_candidate_details(current_user):
    return CandidateController.get_candidate_details(current_user)

@app.route(f'{API_PREFIX}/candidates/upcoming', methods=['GET'])
@token_required
def get_upcoming_candidates(current_user):
    return CandidateController.get_upcoming_candidates(current_user)

@app.route(f'{API_PREFIX}/candidates/search', methods=['GET'])
@token_required
def search_candidates(current_user):
    return CandidateController.search_candidates(current_user)

# ===============================================
# CANDIDATE COMMENTS ROUTES
# ===============================================

@app.route(f'{API_PREFIX}/candidates/comments', methods=['POST'])
@token_required
def add_candidate_comment(current_user):
    """Add a comment for a candidate"""
    return CommentController.add_candidate_comment(current_user)

@app.route(f'{API_PREFIX}/candidates/<int:candidate_id>/comments', methods=['GET'])
@token_required
def get_candidate_comments(current_user, candidate_id):
    """Get all comments for a candidate"""
    return CommentController.get_candidate_comments(current_user, candidate_id)

@app.route(f'{API_PREFIX}/candidates/comments/<int:comment_id>', methods=['PUT'])
@token_required
def update_candidate_comment(current_user, comment_id):
    """Update a candidate comment"""
    return CommentController.update_candidate_comment(current_user, comment_id)

@app.route(f'{API_PREFIX}/candidates/comments/<int:comment_id>', methods=['DELETE'])
@token_required
def delete_candidate_comment(current_user, comment_id):
    """Delete a candidate comment"""
    return CommentController.delete_candidate_comment(current_user, comment_id)

# ===============================================
# REVIEW TICKET ROUTES
# ===============================================

@app.route(f'{API_PREFIX}/reviews/create', methods=['POST'])
@token_required
def raise_review_request(current_user):
    return ReviewController.raise_review_request(current_user)

@app.route(f'{API_PREFIX}/reviews/tickets', methods=['GET'])
@token_required
def get_tickets(current_user):
    return ReviewController.get_tickets(current_user)

@app.route(f'{API_PREFIX}/reviews/update', methods=['PUT'])
@token_required
def update_ticket(current_user):
    return ReviewController.update_ticket(current_user)

@app.route(f'{API_PREFIX}/reviews/update-status', methods=['POST'])
@token_required
def update_review_status(current_user):
    """Update review ticket status"""
    return ReviewController.update_review_status(current_user)

@app.route(f'{API_PREFIX}/reviews/submit', methods=['POST'])
@token_required
def submit_review(current_user):
    return ReviewController.submit_review(current_user)

@app.route(f'{API_PREFIX}/reviews/reminder', methods=['POST'])
@token_required
def send_reminder(current_user):
    return ReviewController.send_reminder(current_user)

# ===============================================
# EMAIL TEMPLATE ROUTES
# ===============================================

@app.route(f'{API_PREFIX}/templates', methods=['GET'])
@token_required
def get_templates(current_user):
    return TemplateController.get_templates(current_user)

@app.route(f'{API_PREFIX}/templates', methods=['POST'])
@token_required
def create_template(current_user):
    return TemplateController.create_template(current_user)

# ===============================================
# SIGNATURE ROUTES
# ===============================================

@app.route(f'{API_PREFIX}/signatures', methods=['GET'])
@token_required
def get_user_signatures(current_user):
    """Get all signatures for the current user"""
    return SignatureController.get_user_signatures(current_user)

@app.route(f'{API_PREFIX}/signatures/<int:signature_id>', methods=['GET'])
@token_required
def get_signature_by_id(current_user, signature_id):
    """Get a specific signature by ID"""
    return SignatureController.get_signature_by_id(current_user, signature_id)

@app.route(f'{API_PREFIX}/signatures', methods=['POST'])
@token_required
def create_signature(current_user):
    """Create a new signature"""
    return SignatureController.create_signature(current_user)

@app.route(f'{API_PREFIX}/signatures/<int:signature_id>', methods=['PUT'])
@token_required
def update_signature(current_user, signature_id):
    """Update an existing signature"""
    return SignatureController.update_signature(current_user, signature_id)

@app.route(f'{API_PREFIX}/signatures/<int:signature_id>', methods=['DELETE'])
@token_required
def delete_signature(current_user, signature_id):
    """Delete a signature"""
    return SignatureController.delete_signature(current_user, signature_id)

@app.route(f'{API_PREFIX}/signatures/<int:signature_id>/set-default', methods=['POST'])
@token_required
def set_default_signature(current_user, signature_id):
    """Set a signature as default"""
    return SignatureController.set_default_signature(current_user, signature_id)

@app.route(f'{API_PREFIX}/signatures/default', methods=['GET'])
@token_required
def get_default_signature(current_user):
    """Get the default signature for the current user"""
    return SignatureController.get_default_signature(current_user)

@app.route(f'{API_PREFIX}/signatures/preview', methods=['POST'])
@token_required
def preview_signature(current_user):
    """Preview signature HTML content"""
    return SignatureController.preview_signature(current_user)

# ===============================================
# FILE UPLOAD ROUTES
# ===============================================

@app.route(f'{API_PREFIX}/upload', methods=['POST'])
@token_required
def upload_file(current_user):
    try:
        if 'file' not in request.files:
            return create_response(False, "No file uploaded", None, 400)
        
        file = request.files['file']
        if file.filename == '':
            return create_response(False, "No file selected", None, 400)
        
        # Validate file
        from helper import validate_file_upload, sanitize_filename
        is_valid, message = validate_file_upload(file)
        if not is_valid:
            return create_response(False, message, None, 400)
        
        # Create upload directory if it doesn't exist
        upload_dir = os.path.join(os.getcwd(), 'uploads')
        if not os.path.exists(upload_dir):
            os.makedirs(upload_dir)
        
        # Generate unique filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_filename = sanitize_filename(file.filename)
        filename = f"{current_user['employee_id']}_{timestamp}_{safe_filename}"
        filepath = os.path.join(upload_dir, filename)
        
        # Save file
        file.save(filepath)
        
        # Log activity
        from database import log_user_activity as db_log_user_activity
        db_log_user_activity(
            current_user['user_id'], 
            "FILE_UPLOAD", 
            f"File uploaded: {filename}", 
            {"filename": filename, "file_size": os.path.getsize(filepath)}
        )
        
        return create_response(True, "File uploaded successfully", {
            'filename': filename,
            'filepath': f"/uploads/{filename}",
            'file_size': os.path.getsize(filepath)
        })
        
    except Exception as e:
        logging.error(f"File upload error: {e}")
        return create_response(False, "File upload failed", None, 500)

@app.route(f'{API_PREFIX}/uploads/<filename>', methods=['GET'])
@token_required
def get_uploaded_file(current_user, filename):
    """Serve uploaded files securely"""
    try:
        from flask import send_from_directory
        upload_dir = os.path.join(os.getcwd(), 'uploads')
        
        # Security check - ensure filename doesn't contain path traversal
        if '..' in filename or '/' in filename or '\\' in filename:
            return create_response(False, "Invalid filename", None, 400)
        
        # Check if file exists
        filepath = os.path.join(upload_dir, filename)
        if not os.path.exists(filepath):
            return create_response(False, "File not found", None, 404)
        
        return send_from_directory(upload_dir, filename)
        
    except Exception as e:
        logging.error(f"File serve error: {e}")
        return create_response(False, "Failed to serve file", None, 500)

# ===============================================
# REMINDER ADMIN ROUTES
# ===============================================

@app.route(f'{API_PREFIX}/admin/reminders/24hr', methods=['POST'])
@token_required
@admin_required
def trigger_24hr_reminders(current_user):
    """Manually trigger 24-hour reminders - Admin only"""
    return ReminderController.process_24hr_reminders()

@app.route(f'{API_PREFIX}/admin/reminders/unrequested', methods=['POST'])
@token_required
@admin_required
def trigger_unrequested_reminders(current_user):
    """Manually trigger unrequested candidates reminders - Admin only"""
    return ReminderController.process_unrequested_candidates_reminders()

@app.route(f'{API_PREFIX}/admin/reminders/status', methods=['GET'])
@token_required
@admin_required
def get_reminder_status(current_user):
    """Get reminder system status and statistics"""
    try:
        from database import get_pending_review_reminders, get_unrequested_candidates
        
        pending_24hr = get_pending_review_reminders()
        unrequested = get_unrequested_candidates()
        
        # Group unrequested by recruiter
        unrequested_by_recruiter = {}
        for candidate in unrequested:
            recruiter_id = candidate.get('recruiter_user_id')
            if recruiter_id and recruiter_id not in unrequested_by_recruiter:
                unrequested_by_recruiter[recruiter_id] = {
                    'recruiter_name': candidate.get('recruiter_full_name'),
                    'recruiter_email': candidate.get('recruiter_email'),
                    'count': 0
                }
            if recruiter_id:
                unrequested_by_recruiter[recruiter_id]['count'] += 1
        
        status_data = {
            "24hr_reminders": {
                "pending_count": len(pending_24hr),
                "tickets": [
                    {
                        "ticket_id": t['ticket_id'],
                        "candidate_name": f"{t['cfirstname']} {t['clastname']}",
                        "recruiter_name": t['recruiter_name'],
                        "days_since_request": (datetime.now().date() - t['review_request_date']).days if t['review_request_date'] else 0
                    }
                    for t in pending_24hr[:10]  # Show first 10
                ]
            },
            "unrequested_reminders": {
                "total_candidates": len(unrequested),
                "affected_recruiters": len(unrequested_by_recruiter),
                "recruiter_summary": list(unrequested_by_recruiter.values())[:10]  # Show first 10
            }
        }
        
        return create_response(True, "Reminder status retrieved", status_data)
        
    except Exception as e:
        logging.error(f"Error getting reminder status: {e}")
        return create_response(False, "Internal server error", None, 500)

# ===============================================
# ADMIN DASHBOARD ROUTES
# ===============================================

# @app.route(f'{ADMIN_API_PREFIX}/dashboard', methods=['GET'])
# @token_required
# @admin_required
# def get_admin_dashboard(current_user):
#     """Main admin dashboard with comprehensive statistics"""
#     return AdminDashboardController.get_dashboard_stats(current_user)

# @app.route(f'{ADMIN_API_PREFIX}/dashboard/overview', methods=['GET'])
# @token_required
# @admin_required
# def get_dashboard_overview(current_user):
#     """Quick overview statistics"""
#     return AdminDashboardController.get_overview_stats(current_user)

# @app.route(f'{ADMIN_API_PREFIX}/dashboard/recruiters-performance', methods=['GET'])
# @token_required
# @admin_required
# def get_recruiters_performance(current_user):
#     """Recruiter performance analytics"""
#     return AdminDashboardController.get_recruiters_performance(current_user)

# @app.route(f'{ADMIN_API_PREFIX}/dashboard/review-trends', methods=['GET'])
# @token_required
# @admin_required
# def get_review_trends(current_user):
#     """Review trends and analytics"""
#     return AdminDashboardController.get_review_trends(current_user)


# Admin Dashboard Routes for app.py

# =============================================================================
# SECTION 1: OVERVIEW ANALYTICS
# =============================================================================

@app.route(f'{ADMIN_API_PREFIX}/dashboard/overview', methods=['GET'])
@token_required
@admin_required
def get_admin_overview_analytics(current_user):
    """
    Get overview analytics with candidate starts, requests, and reviews
    Query params: days (optional, default: 30)
    """
    return AdminDashboardController.get_overview_analytics(current_user)


# =============================================================================
# SECTION 2: BUSINESS UNIT WISE ANALYSIS
# =============================================================================

@app.route(f'{ADMIN_API_PREFIX}/dashboard/bu-analysis', methods=['GET'])
@token_required
@admin_required
def get_admin_bu_analysis(current_user):
    """
    Get business unit wise analysis
    Query params: days (optional, default: 30), bu_id (optional)
    """
    return AdminDashboardController.get_bu_wise_analysis(current_user)


@app.route(f'{ADMIN_API_PREFIX}/dashboard/bu/<int:bu_id>/recruiters', methods=['GET'])
@token_required
@admin_required
def get_bu_recruiters(current_user, bu_id):
    """
    Get recruiters list by business unit
    Query params: days (optional, default: 30)
    """
    # Set bu_id in request args for controller
    request.view_args['bu_id'] = bu_id
    return AdminDashboardController.get_recruiters_by_bu(current_user)


# =============================================================================
# SECTION 3: RECRUITER WISE ANALYSIS
# =============================================================================

@app.route(f'{ADMIN_API_PREFIX}/dashboard/recruiter-analysis', methods=['GET'])
@token_required
@admin_required
def get_admin_recruiter_analysis(current_user):
    """
    Get recruiter wise analysis with performance metrics
    Query params: 
    - days (optional, default: 30)
    - limit (optional, default: 50) 
    - sort_by (optional, default: response_rate) - response_rate, total_starts, reviews_received, avg_rating
    - sort_order (optional, default: desc) - desc, asc
    - bu_id (optional) - filter by business unit
    """
    
    return AdminDashboardController.get_recruiter_analysis(current_user)


@app.route(f'{ADMIN_API_PREFIX}/dashboard/top-performers', methods=['GET'])
@token_required
@admin_required
def get_admin_top_performers(current_user):
    """
    Get top 5 performers in different categories
    Query params:
    - days (optional, default: 30)
    - category (optional, default: response_rate) - response_rate, reviews_received, total_starts, avg_rating
    """
    return AdminDashboardController.get_top_performers(current_user)


# =============================================================================
# SECTION 4: COMMENTS ANALYTICS
# =============================================================================

@app.route(f'{ADMIN_API_PREFIX}/dashboard/comments-analytics', methods=['GET'])
@token_required
@admin_required
def get_admin_comments_analytics(current_user):
    """
    Get comments analytics for unrequested reviews
    Query params:
    - days (optional, default: 30)
    - bu_id (optional) - filter by business unit
    - recruiter_id (optional) - filter by recruiter
    """
    return AdminDashboardController.get_comments_analytics(current_user)


@app.route(f'{ADMIN_API_PREFIX}/dashboard/comments/detailed', methods=['GET'])
@token_required
@admin_required
def get_admin_detailed_comments(current_user):
    """
    Get detailed comments list with pagination
    Query params:
    - page (optional, default: 1)
    - per_page (optional, default: 50)
    - days (optional, default: 30)
    - bu_id (optional) - filter by business unit
    - recruiter_id (optional) - filter by recruiter
    - comment_type (optional) - filter by comment type
    - comment_reason (optional) - filter by comment reason
    """
    return AdminDashboardController.get_detailed_comments(current_user)


# =============================================================================
# ADDITIONAL UTILITY ROUTES
# =============================================================================

@app.route(f'{ADMIN_API_PREFIX}/dashboard/export', methods=['GET'])
@token_required
@admin_required
def export_admin_dashboard_data(current_user):
    """
    Export dashboard data to CSV/Excel
    Query params:
    - type (required) - overview, bu_analysis, recruiter_analysis, comments
    - days (optional, default: 30)
    - format (optional, default: csv) - csv, excel
    """
    return AdminDashboardController.export_dashboard_data(current_user)


# =============================================================================
# LEGACY ROUTES (Updated for backward compatibility)
# =============================================================================

@app.route(f'{ADMIN_API_PREFIX}/dashboard', methods=['GET'])
@token_required
@admin_required
def get_admin_dashboard_legacy(current_user):
    """
    Legacy main admin dashboard - redirects to overview analytics
    """
    return AdminDashboardController.get_overview_analytics(current_user)


@app.route(f'{ADMIN_API_PREFIX}/dashboard/recruiters-performance', methods=['GET'])
@token_required
@admin_required  
def get_recruiters_performance_legacy(current_user):
    """
    Legacy recruiter performance - redirects to recruiter analysis
    """
    return AdminDashboardController.get_recruiter_analysis(current_user)


@app.route(f'{ADMIN_API_PREFIX}/dashboard/review-trends', methods=['GET'])
@token_required
@admin_required
def get_review_trends_legacy(current_user):
    """
    Legacy review trends - can be integrated later or deprecated
    """
    return AdminDashboardController.get_review_trends(current_user)


# =============================================================================
# HELPER ROUTES FOR DROPDOWNS/FILTERS
# =============================================================================

@app.route(f'{ADMIN_API_PREFIX}/dashboard/filters/business-units', methods=['GET'])
@token_required
@admin_required
def get_business_units_filter(current_user):
    """Get business units list for filtering"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        cursor.execute("""
            SELECT 
                bu.bu_id,
                bu.bu_name,
                bu.bu_code,
                COUNT(DISTINCT u.user_id) as recruiter_count,
                COUNT(DISTINCT pd.id) as candidate_count
            FROM business_units bu
            LEFT JOIN users u ON bu.bu_id = u.bu_id AND u.role = 'recruiter' AND u.is_active = true
            LEFT JOIN paperworkdetails pd ON bu.bu_id = pd.bu_id AND pd.status = 'Active'
            WHERE bu.is_active = true
            GROUP BY bu.bu_id, bu.bu_name, bu.bu_code
            ORDER BY bu.bu_name
        """)
        
        business_units = cursor.fetchall()
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return create_admin_response(True, "Business units retrieved successfully", 
                                   [dict(bu) for bu in business_units])
        
    except Exception as e:
        logging.error(f"Error getting business units filter: {e}")
        return create_admin_response(False, "Internal server error", None, 500)


@app.route(f'{ADMIN_API_PREFIX}/dashboard/filters/recruiters', methods=['GET'])
@token_required
@admin_required
def get_recruiters_filter(current_user):
    """Get recruiters list for filtering"""
    try:
        bu_id = request.args.get('bu_id', type=int)
        
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        bu_filter = f"AND u.bu_id = {bu_id}" if bu_id else ""
        
        cursor.execute(f"""
            SELECT 
                u.user_id,
                u.user_name,
                u.employee_id,
                u.user_email,
                bu.bu_name,
                COUNT(DISTINCT pd.id) as candidate_count
            FROM users u
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN paperworkdetails pd ON u.user_name = pd.recruiter_name AND pd.status = 'Active'
            WHERE u.role = 'recruiter' AND u.is_active = true {bu_filter}
            GROUP BY u.user_id, u.user_name, u.employee_id, u.user_email, bu.bu_name
            ORDER BY u.user_name
        """)
        
        recruiters = cursor.fetchall()
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return create_admin_response(True, "Recruiters retrieved successfully", 
                                   [dict(recruiter) for recruiter in recruiters])
        
    except Exception as e:
        logging.error(f"Error getting recruiters filter: {e}")
        return create_admin_response(False, "Internal server error", None, 500)


@app.route(f'{ADMIN_API_PREFIX}/dashboard/filters/comment-options', methods=['GET'])
@token_required
@admin_required
def get_comment_filter_options(current_user):
    """Get comment filter options (types and reasons)"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Get comment types
        cursor.execute("""
            SELECT DISTINCT comment_type, COUNT(*) as count
            FROM candidate_comments 
            WHERE is_active = true AND comment_type IS NOT NULL
            GROUP BY comment_type
            ORDER BY count DESC
        """)
        comment_types = cursor.fetchall()
        
        # Get comment reasons
        cursor.execute("""
            SELECT DISTINCT comment_reason, COUNT(*) as count
            FROM candidate_comments 
            WHERE is_active = true AND comment_reason IS NOT NULL
            GROUP BY comment_reason
            ORDER BY count DESC
        """)
        comment_reasons = cursor.fetchall()
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        filter_options = {
            'comment_types': [dict(ct) for ct in comment_types],
            'comment_reasons': [dict(cr) for cr in comment_reasons]
        }
        
        return create_admin_response(True, "Comment filter options retrieved successfully", filter_options)
        
    except Exception as e:
        logging.error(f"Error getting comment filter options: {e}")
        return create_admin_response(False, "Internal server error", None, 500)

# ===============================================
# ADMIN USER MANAGEMENT ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/users', methods=['GET'])
@token_required
@admin_required
def get_all_users_admin(current_user):
    """Get all users with filtering and pagination - FIXED"""
    try:
        # Clean and validate parameters
        raw_params = clean_request_params()
        validated_params = validate_and_convert_params(raw_params)
        
        print(f"DEBUG: Raw params: {raw_params}")
        print(f"DEBUG: Validated params: {validated_params}")
        
        return AdminUserController.get_all_users(current_user, validated_params)
        
    except Exception as e:
        logging.error(f"Error in get_all_users_admin route: {e}")
        return create_response(False, "Internal server error", None, 500)

@app.route(f'{ADMIN_API_PREFIX}/users/<int:user_id>', methods=['GET'])
@token_required
@admin_required
def get_user_details_admin(current_user, user_id):
    """Get detailed user information including performance stats"""
    return AdminUserController.get_user_details(current_user, user_id)

@app.route(f'{ADMIN_API_PREFIX}/users/<int:user_id>/activity', methods=['GET'])
@token_required
@admin_required
def get_user_activity_admin(current_user, user_id):
    """Get user activity history"""
    return AdminUserController.get_user_activity(current_user, user_id)

@app.route(f'{ADMIN_API_PREFIX}/users/<int:user_id>/performance', methods=['GET'])
@token_required
@admin_required
def get_user_performance_admin(current_user, user_id):
    """Get detailed user performance metrics"""
    return AdminUserController.get_user_performance(current_user, user_id)

@app.route(f'{ADMIN_API_PREFIX}/users/<int:user_id>', methods=['PUT'])
@token_required
@admin_required
def update_user_admin(current_user, user_id):
    """Update user details and role"""
    return AdminUserController.update_user(current_user, user_id)

@app.route(f'{ADMIN_API_PREFIX}/users/<int:user_id>/deactivate', methods=['POST'])
@token_required
@admin_required
def deactivate_user_admin(current_user, user_id):
    """Deactivate user account"""
    return AdminUserController.deactivate_user(current_user, user_id)

@app.route(f'{ADMIN_API_PREFIX}/users/<int:user_id>/reset-password', methods=['POST'])
@token_required
@admin_required
def reset_user_password_admin(current_user, user_id):
    """Reset user password (admin-initiated)"""
    return AdminUserController.reset_user_password(current_user, user_id)

@app.route(f'{ADMIN_API_PREFIX}/users/<int:user_id>/promote', methods=['POST'])
@token_required
@admin_required
def promote_user_to_admin(current_user, user_id):
    """Promote user to admin role"""
    return AdminUserController.promote_user_to_admin(current_user, user_id)

# ===============================================
# ADMIN TICKET MANAGEMENT ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/tickets', methods=['GET'])
@token_required
@admin_required
def get_all_tickets_admin(current_user):
    """Get all tickets with filtering options - FIXED"""
    try:
        raw_params = clean_request_params()
        validated_params = validate_and_convert_params(raw_params)
        
        print(f"DEBUG: Tickets - Raw params: {raw_params}")
        print(f"DEBUG: Tickets - Validated params: {validated_params}")
        
        return AdminTicketController.get_all_tickets(current_user, validated_params)
        
    except Exception as e:
        logging.error(f"Error in get_all_tickets_admin route: {e}")
        return create_response(False, "Internal server error", None, 500)



@app.route(f'{ADMIN_API_PREFIX}/tickets/<int:ticket_id>', methods=['GET'])
@token_required
@admin_required
def get_ticket_details_admin(current_user, ticket_id):
    """Get detailed ticket information"""
    return AdminTicketController.get_ticket_details(current_user, ticket_id)

@app.route(f'{ADMIN_API_PREFIX}/tickets/<int:ticket_id>/history', methods=['GET'])
@token_required
@admin_required
def get_ticket_history_admin(current_user, ticket_id):
    """Get ticket status change history"""
    return AdminTicketController.get_ticket_history(current_user, ticket_id)

@app.route(f'{ADMIN_API_PREFIX}/tickets/overdue', methods=['GET'])
@token_required
@admin_required
def get_overdue_tickets_admin(current_user):
    """Get overdue tickets across all recruiters"""
    return AdminTicketController.get_overdue_tickets(current_user)

@app.route(f'{ADMIN_API_PREFIX}/tickets/stats', methods=['GET'])
@token_required
@admin_required
def get_ticket_statistics_admin(current_user):
    """Get ticket statistics and trends"""
    return AdminTicketController.get_ticket_statistics(current_user)

@app.route(f'{ADMIN_API_PREFIX}/tickets/<int:ticket_id>/update-status', methods=['POST'])
@token_required
@admin_required
def admin_update_ticket_status(current_user, ticket_id):
    """Admin update ticket status (override capability)"""
    return AdminTicketController.admin_update_ticket_status(current_user, ticket_id)

# ===============================================
# ADMIN REVIEW MANAGEMENT ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/reviews', methods=['GET'])
@token_required
@admin_required
def get_all_reviews_admin(current_user):
    """Get all reviews with filtering and search - FIXED"""
    try:
        raw_params = clean_request_params()
        validated_params = validate_and_convert_params(raw_params)
        
        return AdminReviewController.get_all_reviews(current_user, validated_params)
        
    except Exception as e:
        logging.error(f"Error in get_all_reviews_admin route: {e}")
        return create_response(False, "Internal server error", None, 500)

@app.route(f'{ADMIN_API_PREFIX}/reviews/<int:review_id>', methods=['GET'])
@token_required
@admin_required
def get_review_details_admin(current_user, review_id):
    """Get detailed review information"""
    return AdminReviewController.get_review_details(current_user, review_id)

@app.route(f'{ADMIN_API_PREFIX}/reviews/stats', methods=['GET'])
@token_required
@admin_required
def get_review_statistics_admin(current_user):
    """Get comprehensive review statistics"""
    return AdminReviewController.get_review_statistics(current_user)

@app.route(f'{ADMIN_API_PREFIX}/reviews/by-recruiter/<int:recruiter_id>', methods=['GET'])
@token_required
@admin_required
def get_reviews_by_recruiter_admin(current_user, recruiter_id):
    """Get all reviews for a specific recruiter"""
    return AdminReviewController.get_reviews_by_recruiter(current_user, recruiter_id)

@app.route(f'{ADMIN_API_PREFIX}/reviews/trends', methods=['GET'])
@token_required
@admin_required
def get_review_trends_admin(current_user):
    """Get review trends and analytics"""
    return AdminReviewController.get_review_trends(current_user)

# ===============================================
# ADMIN EXPORT ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/export/all-recruiters', methods=['GET'])
@token_required
@admin_required
def export_all_recruiters_data(current_user):
    """Export all recruiters performance data to CSV"""
    return AdminExportController.export_all_recruiters_data(current_user)

@app.route(f'{ADMIN_API_PREFIX}/export/recruiter/<int:recruiter_id>', methods=['GET'])
@token_required
@admin_required
def export_single_recruiter_data(current_user, recruiter_id):
    """Export single recruiter performance data to CSV"""
    return AdminExportController.export_single_recruiter_data(current_user, recruiter_id)

@app.route(f'{ADMIN_API_PREFIX}/export/reviews', methods=['GET'])
@token_required
@admin_required
def export_reviews_data(current_user):
    """Export reviews data to CSV"""
    return AdminExportController.export_reviews_data(current_user)

@app.route(f'{ADMIN_API_PREFIX}/export/tickets', methods=['GET'])
@token_required
@admin_required
def export_tickets_data(current_user):
    """Export tickets data to CSV"""
    return AdminExportController.export_tickets_data(current_user)

@app.route(f'{ADMIN_API_PREFIX}/export/user-activity/<int:user_id>', methods=['GET'])
@token_required
@admin_required
def export_user_activity(current_user, user_id):
    """Export user activity logs to CSV"""
    return AdminExportController.export_user_activity(current_user, user_id)

# ===============================================
# ADMIN SYSTEM MANAGEMENT ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/system/stats', methods=['GET'])
@token_required
@admin_required
def get_system_statistics(current_user):
    """Get comprehensive system statistics"""
    return AdminDashboardController.get_system_statistics(current_user)

@app.route(f'{ADMIN_API_PREFIX}/system/cleanup', methods=['POST'])
@token_required
@admin_required
def run_system_cleanup(current_user):
    """Run system maintenance and cleanup tasks"""
    return AdminDashboardController.run_system_cleanup(current_user)

@app.route(f'{ADMIN_API_PREFIX}/system/maintenance', methods=['GET'])
@token_required
@admin_required
def get_maintenance_status(current_user):
    """Get system maintenance status"""
    return AdminDashboardController.get_maintenance_status(current_user)

# ===============================================
# ADMIN REPORTING ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/reports/performance-summary', methods=['GET'])
@token_required
@admin_required
def get_performance_summary_report(current_user):
    """Get performance summary report"""
    return AdminExportController.get_performance_summary_report(current_user)

@app.route(f'{ADMIN_API_PREFIX}/reports/monthly-summary', methods=['GET'])
@token_required
@admin_required
def get_monthly_summary_report(current_user):
    """Get monthly summary report"""
    return AdminExportController.get_monthly_summary_report(current_user)

@app.route(f'{ADMIN_API_PREFIX}/reports/custom', methods=['POST'])
@token_required
@admin_required
def generate_custom_report(current_user):
    """Generate custom report based on filters"""
    return AdminExportController.generate_custom_report(current_user)

# ===============================================
# ADMIN COMMENT MANAGEMENT ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/comments', methods=['GET'])
@token_required
@admin_required
def get_all_candidate_comments_admin(current_user):
    """Get all candidate comments across recruiters"""
    return AdminUserController.get_all_candidate_comments(current_user)

@app.route(f'{ADMIN_API_PREFIX}/comments/<int:comment_id>', methods=['DELETE'])
@token_required
@admin_required
def delete_candidate_comment_admin(current_user, comment_id):
    """Admin delete candidate comment"""
    return AdminUserController.delete_candidate_comment(current_user, comment_id)

# ===============================================
# ADMIN BULK OPERATIONS ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/bulk/update-status', methods=['POST'])
@token_required
@admin_required
def bulk_update_ticket_status(current_user):
    """Bulk update multiple ticket statuses"""
    return AdminTicketController.bulk_update_ticket_status(current_user)

@app.route(f'{ADMIN_API_PREFIX}/bulk/send-reminders', methods=['POST'])
@token_required
@admin_required
def bulk_send_reminders(current_user):
    """Bulk send reminders to multiple tickets"""
    return AdminTicketController.bulk_send_reminders(current_user)

@app.route(f'{ADMIN_API_PREFIX}/bulk/expire-tickets', methods=['POST'])
@token_required
@admin_required
def bulk_expire_overdue_tickets(current_user):
    """Bulk expire overdue tickets"""
    return AdminTicketController.bulk_expire_overdue_tickets(current_user)

# ===============================================
# LOOKUP DATA ROUTES FOR ADMIN
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/lookups/dropdown-data', methods=['GET'])
@token_required
@admin_required
def get_admin_dropdown_data(current_user):
    """Get all dropdown data for admin forms"""
    from adminDatabase import get_admin_dropdown_data as get_dropdown_data
    try:
        dropdown_data = get_dropdown_data()
        return create_response(True, "Dropdown data retrieved successfully", dropdown_data)
    except Exception as e:
        logging.error(f"Get admin dropdown data error: {e}")
        return create_response(False, "Internal server error", None, 500)

# ===============================================
# UTILITY ENDPOINTS
# ===============================================

@app.route(f'{API_PREFIX}/utils/validate-token', methods=['GET'])
@token_required
def validate_token(current_user):
    """Validate if token is still valid"""
    return create_response(True, "Token is valid", {
        'user_id': current_user['user_id'],
        'employee_id': current_user['employee_id'],
        'role': current_user['role']
    })

@app.route(f'{API_PREFIX}/utils/system-info', methods=['GET'])
@token_required
def get_system_info(current_user):
    """Get basic system information"""
    try:
        from database import get_system_stats
        
        system_info = {
            'version': '2.0.0',
            'timestamp': datetime.now().isoformat(),
            'user_info': {
                'user_id': current_user['user_id'],
                'employee_id': current_user['employee_id'],
                'role': current_user['role']
            }
        }
        
        if current_user.get('role') == 'admin':
            system_info['system_stats'] = get_system_stats()
        
        return create_response(True, "System information retrieved", system_info)
        
    except Exception as e:
        logging.error(f"Get system info error: {e}")
        return create_response(False, "Internal server error", None, 500)

# ===============================================
# ERROR HANDLERS
# ===============================================

@app.errorhandler(404)
def not_found(error):
    return create_response(False, "Endpoint not found", None, 404)

@app.errorhandler(500)
def internal_error(error):
    logging.error(f"Internal server error: {error}")
    return create_response(False, "Internal server error", None, 500)

@app.errorhandler(400)
def bad_request(error):
    return create_response(False, "Bad request", None, 400)

@app.errorhandler(401)
def unauthorized(error):
    return create_response(False, "Unauthorized access", None, 401)

@app.errorhandler(403)
def forbidden(error):
    return create_response(False, "Access forbidden", None, 403)

@app.errorhandler(413)
def request_entity_too_large(error):
    return create_response(False, "File too large", None, 413)

# ===============================================
# REQUEST/RESPONSE MIDDLEWARE
# ===============================================

@app.before_request
def log_request_info():
    """Log incoming requests"""
    if request.endpoint and request.endpoint != 'health_check':
        logging.info(f"Request: {request.method} {request.path} from {request.remote_addr}")

@app.after_request
def log_response_info(response):
    """Log outgoing responses and add headers"""
    if request.endpoint and request.endpoint != 'health_check':
        logging.info(f"Response: {response.status_code} for {request.method} {request.path}")
    
    # Add security headers
    response.headers.add('X-Content-Type-Options', 'nosniff')
    response.headers.add('X-Frame-Options', 'DENY')
    response.headers.add('X-XSS-Protection', '1; mode=block')
    
    return response

# ===============================================
# APPLICATION STARTUP
# ===============================================

def initialize_database():
    """Initialize database connections and run any startup checks"""
    try:
        from database import db_manager
        logging.info("Database connection pool initialized successfully")
        
        connection = db_manager.get_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT 1")
        cursor.close()
        db_manager.put_connection(connection)
        
        logging.info("Database connection test successful")
        
    except Exception as e:
        logging.error(f"Database initialization failed: {e}")
        raise e

def setup_reminder_scheduler():
    """
    Setup scheduled jobs for reminders using APScheduler
    Call this function in your app initialization
    """
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from apscheduler.triggers.cron import CronTrigger
        import atexit
        
        scheduler = BackgroundScheduler()
        
        # Schedule 24-hour reminders - Run every 2 hours during business hours
        scheduler.add_job(
            func=ReminderController.process_24hr_reminders,
            trigger=CronTrigger(hour='9-17/2'),  # Every 2 hours from 9 AM to 5 PM
            id='24hr_reminders',
            name='Process 24-hour review reminders',
            replace_existing=True
        )
        
        # Schedule unrequested candidates reminders - Run daily at 9 AM
        scheduler.add_job(
            func=ReminderController.process_unrequested_candidates_reminders,
            trigger=CronTrigger(hour=9, minute=0),  # Daily at 9:00 AM
            id='unrequested_reminders',
            name='Process unrequested candidates reminders',
            replace_existing=True
        )
        
        scheduler.start()
        
        # Shut down the scheduler when exiting the app
        atexit.register(lambda: scheduler.shutdown())
        
        logging.info("Reminder scheduler initialized successfully")
        return scheduler
        
    except ImportError:
        logging.warning("APScheduler not installed. Scheduled reminders will not work. Install with: pip install APScheduler")
        return None
    except Exception as e:
        logging.error(f"Error setting up reminder scheduler: {e}")
        return None


# ===============================================
# 1. FLASK ROUTE FIXES (app.py additions)
# ===============================================

def clean_request_params():
    """Clean and validate request parameters from query parameters"""
    raw_args = request.args.to_dict()
    cleaned = {}
    
    for key, value in raw_args.items():
        # Skip empty strings, None, and whitespace-only values
        if value and str(value).strip() and str(value).strip().lower() not in ['none', 'null', 'undefined', '']:
            cleaned[key] = str(value).strip()
    
    return cleaned

def validate_and_convert_params(params):
    """Validate and convert parameters to appropriate types"""
    validated = {}
    
    # String parameters
    for key in ['search', 'status', 'role', 'date_from', 'date_to']:
        if key in params and params[key]:
            validated[key] = str(params[key]).strip()
    
    # Integer parameters  
    for key in ['page', 'limit', 'recruiter_id', 'stars', 'bu_id', 'bf_id', 'geo_id', 'user_id', 'months']:
        if key in params and params[key]:
            try:
                value = int(params[key])
                if value > 0:  # Only positive integers
                    validated[key] = value
            except (ValueError, TypeError):
                logging.warning(f"Invalid {key}: {params[key]}")
                continue
    
    # Boolean parameters
    for key in ['overdue_only', 'include_inactive']:
        if key in params:
            if isinstance(params[key], bool):
                validated[key] = params[key]
            else:
                validated[key] = str(params[key]).lower() in ['true', '1', 'yes', 'on']
    
    # Set defaults for pagination
    validated['page'] = validated.get('page', 1)
    validated['limit'] = min(validated.get('limit', 20), 1000)  # Cap at 1000
    
    return validated

@app.route(f'{ADMIN_API_PREFIX}/debug/test-connection', methods=['GET'])
@token_required
@admin_required  
def debug_test_connection(current_user):
    """Debug endpoint to test database connectivity"""
    try:
        success = test_database_connection_comprehensive()
        
        return jsonify({
            'status': 'success' if success else 'error',
            'database_test': success,
            'message': 'Database connection test completed',
            'timestamp': datetime.now().isoformat()
        }), 200 if success else 500
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Database test failed: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500


# API 1: Get all candidate comments with details
@app.route(f'{ADMIN_API_PREFIX}/performance/candidate-comments', methods=['GET'])
@token_required
@admin_required
def get_all_candidate_comments_with_details(current_user):
    """
    Fetch all comments left against candidates with full details
    Query params:
    - candidate_id (optional): Filter by specific candidate
    - recruiter_id (optional): Filter by specific recruiter
    - start_date (optional): Filter comments from this date
    - end_date (optional): Filter comments to this date
    - comment_reason (optional): Filter by comment reason
    - page (optional): Page number for pagination
    - per_page (optional): Items per page (default: 50)
    """
    return AdminDashboardController.get_all_candidate_comments_details(current_user)

# API 2: Get full recruiter performance with accordion details
@app.route(f'{ADMIN_API_PREFIX}/performance/recruiter-full-details', methods=['GET'])
@token_required
@admin_required
def get_recruiter_performance_full(current_user):
    """
    Get full recruiter performance with expandable details
    Query params:
    - bu_id (optional): Filter by business unit
    - start_date (optional): Filter from date
    - end_date (optional): Filter to date
    - page (optional): Page number for pagination
    - per_page (optional): Items per page (default: 50)
    """
    return AdminDashboardController.get_recruiter_performance_full_details(current_user)

# API 3: Get top 5 performing recruiters
@app.route(f'{ADMIN_API_PREFIX}/performance/top-performers', methods=['GET'])
@token_required
@admin_required
def get_top_performing_recruiters(current_user):
    """
    Get top 5 performing recruiters based on overall stars, avg rating, and reviews received
    Query params:
    - start_date (optional): Filter from date
    - end_date (optional): Filter to date
    - bu_id (optional): Filter by business unit
    """
    return AdminDashboardController.get_top_performing_recruiters(current_user)



# Add these routes to your app.py file

# Import the new controllers at the top of app.py
from adminController import AdminIncentiveController
from controller import UserIncentiveController

# ===============================================
# ADMIN REVIEW INCENTIVE ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/incentives/calculate', methods=['GET'])
@token_required
@admin_required
def calculate_review_incentives(current_user):
    """
    Calculate review incentives for all recruiters
    Query params:
    - filter_type: 7days, 30days, 90days, current_quarter, custom
    - date_from: start date for custom range (YYYY-MM-DD)
    - date_to: end date for custom range (YYYY-MM-DD)
    - recruiter_id: filter by specific recruiter
    - bu_id: filter by business unit
    - team_id: filter by team
    - page: pagination page number
    - per_page: items per page (default 50)
    """
    return AdminIncentiveController.get_review_incentives(current_user)


@app.route(f'{ADMIN_API_PREFIX}/incentives/summary/recruiter', methods=['GET'])
@token_required
@admin_required
def get_admin_recruiter_incentive_summary(current_user):
    """
    Get incentive summary grouped by recruiter
    Query params:
    - filter_type: 7days, 30days, 90days, current_quarter, custom
    - date_from: start date for custom range
    - date_to: end date for custom range
    - bu_id: filter by business unit
    - team_id: filter by team
    """
    return AdminIncentiveController.get_recruiter_incentive_summary(current_user)


@app.route(f'{ADMIN_API_PREFIX}/incentives/summary/team', methods=['GET'])
@token_required
@admin_required
def get_admin_team_incentive_summary(current_user):
    """
    Get incentive summary grouped by team
    Query params:
    - filter_type: 7days, 30days, 90days, current_quarter, custom
    - date_from: start date for custom range
    - date_to: end date for custom range
    - bu_id: filter by business unit
    """
    return AdminIncentiveController.get_team_incentive_summary(current_user)


@app.route(f'{ADMIN_API_PREFIX}/incentives/export', methods=['GET'])
@token_required
@admin_required
def export_admin_incentive_report(current_user):
    """
    Export incentive report to CSV
    Query params:
    - filter_type: 7days, 30days, 90days, current_quarter, custom
    - date_from: start date for custom range
    - date_to: end date for custom range
    - recruiter_id: filter by specific recruiter
    - bu_id: filter by business unit
    - team_id: filter by team
    - format: detailed or summary (default: detailed)
    """
    return AdminIncentiveController.export_incentive_report(current_user)


# ===============================================
# USER REVIEW INCENTIVE ROUTES
# ===============================================

@app.route(f'{API_PREFIX}/incentives/my-incentives', methods=['GET'])
@token_required
def get_user_incentives(current_user):
    """
    Get logged-in user's incentive details
    Query params:
    - filter_type: 7days, 30days, 90days, current_quarter, current_month, custom
    - date_from: start date for custom range (YYYY-MM-DD)
    - date_to: end date for custom range (YYYY-MM-DD)
    - page: pagination page number
    - per_page: items per page (default 20)
    """
    return UserIncentiveController.get_my_incentives(current_user)


@app.route(f'{API_PREFIX}/incentives/my-dashboard', methods=['GET'])
@token_required
def get_user_incentive_dashboard(current_user):
    """
    Get user's incentive dashboard with key metrics
    Shows current month, previous month, quarter and year stats
    """
    return UserIncentiveController.get_incentive_dashboard(current_user)


@app.route(f'{API_PREFIX}/incentives/my-history', methods=['GET'])
@token_required
def get_user_incentive_history(current_user):
    """
    Get user's historical incentive data grouped by month
    Query params:
    - months: number of months to retrieve (default 6, max 12)
    """
    return UserIncentiveController.get_incentive_history(current_user)


@app.route(f'{API_PREFIX}/incentives/my-incentives/export', methods=['GET'])
@token_required
def export_user_incentives(current_user):
    """
    Export user's incentive data to CSV
    Query params:
    - filter_type: 7days, 30days, 90days, current_quarter, current_month, custom
    - date_from: start date for custom range
    - date_to: end date for custom range
    """
    return UserIncentiveController.export_my_incentives(current_user)


@app.route(f'{API_PREFIX}/incentives/my-ranking', methods=['GET'])
@token_required
def get_user_incentive_ranking(current_user):
    """
    Get user's ranking among all recruiters
    Query params:
    - filter_type: current_month, current_quarter, custom
    - date_from: start date for custom range
    - date_to: end date for custom range
    """
    try:
        from database import get_user_ranking
        
        filter_type = request.args.get('filter_type', 'current_month')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        # Get date range
        start_date, end_date = UserIncentiveController.get_date_range(
            filter_type, date_from, date_to
        )
        
        ranking = get_user_ranking(
            user_id=current_user['user_id'],
            start_date=start_date,
            end_date=end_date
        )
        
        return create_response(
            True,
            "Ranking retrieved successfully",
            {
                'date_range': {
                    'from': start_date.isoformat(),
                    'to': end_date.isoformat()
                },
                'ranking': ranking
            }
        )
        
    except Exception as e:
        logging.error(f"Error getting user ranking: {e}")
        return create_response(False, "Failed to retrieve ranking", None, 500)


@app.route(f'{API_PREFIX}/incentives/my-team-comparison', methods=['GET'])
@token_required
def get_user_team_comparison(current_user):
    """
    Compare user's performance with team average
    Query params:
    - filter_type: current_month, current_quarter, custom
    - date_from: start date for custom range
    - date_to: end date for custom range
    """
    try:
        from database import get_user_team_comparison
        
        filter_type = request.args.get('filter_type', 'current_month')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        # Get date range
        start_date, end_date = UserIncentiveController.get_date_range(
            filter_type, date_from, date_to
        )
        
        comparison = get_user_team_comparison(
            user_id=current_user['user_id'],
            start_date=start_date,
            end_date=end_date
        )
        
        return create_response(
            True,
            "Team comparison retrieved successfully",
            {
                'date_range': {
                    'from': start_date.isoformat(),
                    'to': end_date.isoformat()
                },
                'comparison': comparison
            }
        )
        
    except Exception as e:
        logging.error(f"Error getting team comparison: {e}")
        return create_response(False, "Failed to retrieve comparison", None, 500)


# ===============================================
# ADMIN BULK INCENTIVE OPERATIONS
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/incentives/bulk-approve', methods=['POST'])
@token_required
@admin_required
def bulk_approve_incentives(current_user):
    """
    Bulk approve incentives for payment processing
    Request body:
    - recruiter_ids: list of recruiter IDs
    - date_from: start date
    - date_to: end date
    - approval_notes: notes for approval
    """
    try:
        data = request.get_json()
        recruiter_ids = data.get('recruiter_ids', [])
        date_from = data.get('date_from')
        date_to = data.get('date_to')
        approval_notes = data.get('approval_notes', '')
        
        if not recruiter_ids:
            return create_response(False, "No recruiters selected", None, 400)
        
        # Log the approval action
        from database import log_user_activity
        log_user_activity(
            current_user['user_id'],
            'INCENTIVE_BULK_APPROVAL',
            f"Approved incentives for {len(recruiter_ids)} recruiters",
            {
                'recruiter_ids': recruiter_ids,
                'date_range': f"{date_from} to {date_to}",
                'notes': approval_notes
            }
        )
        
        return create_response(
            True,
            f"Incentives approved for {len(recruiter_ids)} recruiters",
            {
                'approved_count': len(recruiter_ids),
                'date_range': f"{date_from} to {date_to}"
            }
        )
        
    except Exception as e:
        logging.error(f"Error in bulk approve incentives: {e}")
        return create_response(False, "Failed to approve incentives", None, 500)


@app.route(f'{ADMIN_API_PREFIX}/incentives/payment-report', methods=['GET'])
@token_required
@admin_required
def generate_payment_report(current_user):
    """
    Generate payment report for finance team
    Query params:
    - month: month number (1-12)
    - year: year (YYYY)
    - quarter: quarter number (1-4) - alternative to month
    """
    try:
        month = request.args.get('month', type=int)
        year = request.args.get('year', type=int)
        quarter = request.args.get('quarter', type=int)
        
        if not year:
            year = datetime.now().year
        
        if quarter:
            # Calculate quarter date range
            start_month = (quarter - 1) * 3 + 1
            start_date = datetime(year, start_month, 1).date()
            if quarter == 4:
                end_date = datetime(year, 12, 31).date()
            else:
                end_date = datetime(year, start_month + 3, 1).date() - timedelta(days=1)
        elif month:
            # Calculate month date range
            start_date = datetime(year, month, 1).date()
            if month == 12:
                end_date = datetime(year, 12, 31).date()
            else:
                end_date = datetime(year, month + 1, 1).date() - timedelta(days=1)
        else:
            # Default to current month
            today = datetime.now()
            start_date = datetime(today.year, today.month, 1).date()
            end_date = today.date()
        
        # Get summary data for payment
        from adminDatabase import get_recruiter_incentive_summary
        payment_data = get_recruiter_incentive_summary(
            start_date=start_date,
            end_date=end_date
        )
        
        # Calculate totals
        total_amount = sum(r['total_amount'] for r in payment_data)
        total_reviews = sum(r['total_reviews'] for r in payment_data)
        
        return create_response(
            True,
            "Payment report generated successfully",
            {
                'period': {
                    'from': start_date.isoformat(),
                    'to': end_date.isoformat(),
                    'type': 'quarter' if quarter else 'month'
                },
                'summary': {
                    'total_recruiters': len(payment_data),
                    'total_reviews': total_reviews,
                    'total_amount': total_amount
                },
                'recruiters': payment_data
            }
        )
        
    except Exception as e:
        logging.error(f"Error generating payment report: {e}")
        return create_response(False, "Failed to generate payment report", None, 500)

# In your admin routes file (where other incentive routes are defined)
@app.route(f'{ADMIN_API_PREFIX}/incentives/recruiter/<int:recruiter_id>/history', methods=['GET'])
@token_required
@admin_required
def get_recruiter_history_route(current_user, recruiter_id):
    return AdminIncentiveController.get_recruiter_history(current_user, recruiter_id)

# Add these routes to your app.py file after the existing incentive routes

# ===============================================
# ADMIN INCENTIVE PAYMENT TRACKING ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/incentives/update-payment-status', methods=['POST'])
@token_required
@admin_required
def update_payment_status(current_user):
    """
    Update payment status for multiple reviews
    Request body:
    - review_ids: Array of review IDs to update
    - payment_status: 'paid' or 'unpaid'
    - payment_date: ISO date string when marked as paid
    - payment_notes: Optional notes about payment
    - payment_reference: Optional payment reference/transaction ID
    """
    return AdminIncentiveController.update_payment_status(current_user)


@app.route(f'{ADMIN_API_PREFIX}/incentives/mark-paid', methods=['POST'])
@token_required
@admin_required
def mark_reviews_as_paid(current_user):
    """
    Mark specific reviews as paid
    Request body:
    - review_ids: Array of review IDs
    - payment_date: Payment date (ISO format)
    - payment_reference: Payment reference/transaction ID
    - payment_notes: Payment notes
    - payment_method: Payment method (bank_transfer, cash, etc.)
    """
    return AdminIncentiveController.mark_reviews_as_paid(current_user)


@app.route(f'{ADMIN_API_PREFIX}/incentives/mark-unpaid', methods=['POST'])
@token_required
@admin_required
def mark_reviews_as_unpaid(current_user):
    """
    Mark specific reviews as unpaid
    Request body:
    - review_ids: Array of review IDs
    - reason: Reason for marking as unpaid
    """
    return AdminIncentiveController.mark_reviews_as_unpaid(current_user)


@app.route(f'{ADMIN_API_PREFIX}/incentives/recruiter/<int:recruiter_id>/payment-status', methods=['POST'])
@token_required
@admin_required
def update_recruiter_payment_status(current_user, recruiter_id):
    """
    Bulk update payment status for all reviews of a recruiter
    Request body:
    - payment_status: 'paid' or 'unpaid'
    - date_from: Start date for filtering reviews
    - date_to: End date for filtering reviews
    - payment_date: Payment date if marking as paid
    - payment_reference: Payment reference if marking as paid
    """
    try:
        data = request.get_json()
        payment_status = data.get('payment_status', 'unpaid')
        date_from = data.get('date_from')
        date_to = data.get('date_to')
        payment_date = data.get('payment_date')
        payment_reference = data.get('payment_reference')
        
        # Get all reviews for this recruiter in date range
        from adminDatabase import get_recruiter_review_ids
        review_ids = get_recruiter_review_ids(
            recruiter_id=recruiter_id,
            start_date=date_from,
            end_date=date_to
        )
        
        if not review_ids:
            return create_admin_response(False, "No reviews found for recruiter", None, 404)
        
        # Update payment status
        from adminDatabase import update_payment_status_bulk
        updated_count = update_payment_status_bulk(
            review_ids=review_ids,
            payment_status=payment_status,
            payment_date=payment_date,
            payment_reference=payment_reference,
            payment_notes=f"Bulk update for recruiter {recruiter_id}",
            updated_by=current_user['user_id']
        )
        
        return create_admin_response(
            True,
            f"Updated payment status for {updated_count} reviews",
            {'updated_count': updated_count}
        )
        
    except Exception as e:
        logging.error(f"Error updating recruiter payment status: {e}")
        return create_admin_response(False, "Failed to update payment status", None, 500)


@app.route(f'{ADMIN_API_PREFIX}/incentives/recruiter/<int:recruiter_id>/payment-history', methods=['GET'])
@token_required
@admin_required
def get_recruiter_payment_history(current_user, recruiter_id):
    """
    Get payment history for a specific recruiter
    Query params:
    - months: Number of months of history (default: 6)
    - include_details: Include detailed review list (true/false)
    """
    try:
        months = request.args.get('months', 6, type=int)
        include_details = request.args.get('include_details', 'false').lower() == 'true'
        
        from adminDatabase import get_recruiter_payment_history_data
        history = get_recruiter_payment_history_data(
            recruiter_id=recruiter_id,
            months=months,
            include_details=include_details
        )
        
        return create_admin_response(
            True,
            "Payment history retrieved successfully",
            history
        )
        
    except Exception as e:
        logging.error(f"Error getting recruiter payment history: {e}")
        return create_admin_response(False, "Failed to retrieve payment history", None, 500)


@app.route(f'{ADMIN_API_PREFIX}/incentives/process-batch-payment', methods=['POST'])
@token_required
@admin_required
def process_batch_payment(current_user):
    """
    Process batch payment for multiple recruiters
    Request body:
    - recruiter_ids: Array of recruiter IDs
    - payment_date: Payment date
    - payment_method: Payment method
    - batch_reference: Batch payment reference
    - bank_reference: Bank transaction reference
    - notes: Additional notes
    """
    return AdminIncentiveController.process_batch_payment(current_user)


@app.route(f'{ADMIN_API_PREFIX}/incentives/payment-statistics', methods=['GET'])
@token_required
@admin_required
def get_payment_statistics(current_user):
    """
    Get payment statistics
    Query params:
    - filter_type: 7days, 30days, 90days, current_quarter, custom
    - date_from: Start date for custom range
    - date_to: End date for custom range
    """
    return AdminIncentiveController.get_payment_statistics(current_user)


@app.route(f'{ADMIN_API_PREFIX}/incentives/payment-audit-log', methods=['GET'])
@token_required
@admin_required
def get_payment_audit_log(current_user):
    """
    Get payment audit log
    Query params:
    - page: Page number (default: 1)
    - per_page: Items per page (default: 50)
    - recruiter_id: Filter by recruiter
    - review_id: Filter by review
    """
    return AdminIncentiveController.get_payment_audit_log(current_user)


@app.route(f'{ADMIN_API_PREFIX}/incentives/pending-payments', methods=['GET'])
@token_required
@admin_required
def get_pending_payments(current_user):
    """
    Get all pending payments
    Query params:
    - bu_id: Filter by business unit
    - team_id: Filter by team
    - days: Number of days to look back (default: 30)
    """
    try:
        bu_id = request.args.get('bu_id', type=int)
        team_id = request.args.get('team_id', type=int)
        days = request.args.get('days', 30, type=int)
        
        from datetime import datetime, timedelta
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days)
        
        from adminDatabase import get_pending_payments_data
        pending = get_pending_payments_data(
            start_date=start_date,
            end_date=end_date,
            bu_id=bu_id,
            team_id=team_id
        )
        
        return create_admin_response(
            True,
            "Pending payments retrieved successfully",
            pending
        )
        
    except Exception as e:
        logging.error(f"Error getting pending payments: {e}")
        return create_admin_response(False, "Failed to retrieve pending payments", None, 500)


@app.route(f'{ADMIN_API_PREFIX}/incentives/verify-payment-status', methods=['POST'])
@token_required
@admin_required
def verify_payment_status(current_user):
    """
    Verify payment status for reviews
    Request body:
    - review_ids: Array of review IDs to verify
    """
    try:
        data = request.get_json()
        review_ids = data.get('review_ids', [])
        
        if not review_ids:
            return create_admin_response(False, "No review IDs provided", None, 400)
        
        from adminDatabase import verify_payment_status_data
        verification = verify_payment_status_data(review_ids)
        
        return create_admin_response(
            True,
            "Payment status verified",
            verification
        )
        
    except Exception as e:
        logging.error(f"Error verifying payment status: {e}")
        return create_admin_response(False, "Failed to verify payment status", None, 500)


@app.route(f'{ADMIN_API_PREFIX}/incentives/payment-summary', methods=['GET'])
@token_required
@admin_required
def get_payment_summary(current_user):
    """
    Get payment summary report
    Query params:
    - date_from: Start date
    - date_to: End date
    - payment_status: Filter by payment status (paid/unpaid/all)
    - include_details: Include detailed breakdown (true/false)
    """
    try:
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        payment_status = request.args.get('payment_status', 'all')
        include_details = request.args.get('include_details', 'false').lower() == 'true'
        
        if not date_from or not date_to:
            # Default to current month
            from datetime import datetime
            today = datetime.now()
            date_from = datetime(today.year, today.month, 1).date()
            date_to = today.date()
        else:
            from datetime import datetime
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
        
        from adminDatabase import get_payment_summary_data
        summary = get_payment_summary_data(
            start_date=date_from,
            end_date=date_to,
            payment_status=payment_status,
            include_details=include_details
        )
        
        return create_admin_response(
            True,
            "Payment summary retrieved successfully",
            summary
        )
        
    except Exception as e:
        logging.error(f"Error getting payment summary: {e}")
        return create_admin_response(False, "Failed to retrieve payment summary", None, 500)


@app.route(f'{ADMIN_API_PREFIX}/incentives/export-payment-report', methods=['GET'])
@token_required
@admin_required
def export_payment_report(current_user):
    """
    Export payment report with status tracking
    Query params:
    - date_from: Start date
    - date_to: End date
    - payment_status: Filter by payment status
    - format: Export format (csv/excel)
    - include_payment_status: Include payment status column
    - include_payment_details: Include payment details columns
    """
    try:
        from datetime import datetime
        import csv
        import io
        from flask import send_file
        
        # Get parameters
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        payment_status = request.args.get('payment_status')
        export_format = request.args.get('format', 'csv')
        
        # Get date range
        filter_type = request.args.get('filter_type', '30days')
        start_date, end_date = AdminIncentiveController.get_date_range(
            filter_type, date_from, date_to
        )
        
        # Get data with payment status
        from adminDatabase import get_review_incentive_data_with_payment
        data_result = get_review_incentive_data_with_payment(
            start_date=start_date,
            end_date=end_date,
            payment_status=payment_status,
            page=1,
            per_page=100000  # Get all records for export
        )
        
        # Create CSV with payment status columns
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Headers with payment status
        headers = [
            'Week No', 'Date', 'Review ID', 'Candidate Name', 
            'Recruiter Name', 'Employee ID', 'Lead Name', 
            'Team Name', 'Business Unit', 'Rating', 
            'Amount (INR)', 'Payment Status', 'Payment Date', 
            'Payment Reference', 'Payment Method', 'Payment Notes'
        ]
        writer.writerow(headers)
        
        # Write data
        total_paid = 0
        total_unpaid = 0
        
        for record in data_result['records']:
            week_num = AdminIncentiveController.calculate_week_number(
                record['review_date']
            ) if record['review_date'] else ''
            
            payment_status_val = record.get('payment_status', 'unpaid')
            if payment_status_val == 'paid':
                total_paid += 1000
            else:
                total_unpaid += 1000
            
            writer.writerow([
                week_num,
                record['review_date'].isoformat() if record['review_date'] else '',
                record['review_id'],
                f"{record['candidate_first_name']} {record['candidate_last_name']}",
                record['recruiter_name'],
                record['employee_id'],
                record['lead_recruiter'],
                record['team_name'],
                record['bu_name'],
                record['review_stars'],
                1000,
                payment_status_val,
                record.get('payment_date', ''),
                record.get('payment_reference', ''),
                record.get('payment_method', ''),
                record.get('payment_notes', '')
            ])
        
        # Add summary
        writer.writerow([])
        writer.writerow(['PAYMENT SUMMARY'])
        writer.writerow(['Total Reviews:', len(data_result['records'])])
        writer.writerow(['Paid Reviews:', total_paid // 1000])
        writer.writerow(['Unpaid Reviews:', total_unpaid // 1000])
        writer.writerow(['Total Amount:', (total_paid + total_unpaid)])
        writer.writerow(['Paid Amount:', total_paid])
        writer.writerow(['Unpaid Amount:', total_unpaid])
        
        # Prepare file for download
        output.seek(0)
        output_bytes = io.BytesIO(output.getvalue().encode())
        output_bytes.seek(0)
        
        filename = f"payment_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return send_file(
            output_bytes,
            mimetype='text/csv',
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        logging.error(f"Error exporting payment report: {e}")
        return create_admin_response(False, "Failed to export payment report", None, 500)


@app.route(f'{ADMIN_API_PREFIX}/incentives/validate-batch', methods=['POST'])
@token_required
@admin_required
def validate_batch_payment(current_user):
    """
    Validate batch payment before processing
    Request body:
    - recruiter_ids: Array of recruiter IDs to validate
    """
    try:
        data = request.get_json()
        recruiter_ids = data.get('recruiter_ids', [])
        
        if not recruiter_ids:
            return create_admin_response(False, "No recruiter IDs provided", None, 400)
        
        from adminDatabase import validate_batch_payment_data
        validation = validate_batch_payment_data(recruiter_ids)
        
        return create_admin_response(
            True,
            "Batch payment validated",
            validation
        )
        
    except Exception as e:
        logging.error(f"Error validating batch payment: {e}")
        return create_admin_response(False, "Failed to validate batch payment", None, 500)


@app.route(f'{ADMIN_API_PREFIX}/incentives/payment-methods', methods=['GET'])
@token_required
@admin_required
def get_payment_methods(current_user):
    """Get available payment methods"""
    try:
        payment_methods = [
            {'value': 'bank_transfer', 'label': 'Bank Transfer'},
            {'value': 'cash', 'label': 'Cash'},
            {'value': 'cheque', 'label': 'Cheque'},
            {'value': 'online_transfer', 'label': 'Online Transfer'},
            {'value': 'payroll', 'label': 'Payroll'},
            {'value': 'other', 'label': 'Other'}
        ]
        
        return create_admin_response(
            True,
            "Payment methods retrieved successfully",
            payment_methods
        )
        
    except Exception as e:
        logging.error(f"Error getting payment methods: {e}")
        return create_admin_response(False, "Failed to retrieve payment methods", None, 500)


@app.route(f'{ADMIN_API_PREFIX}/incentives/pending-summary', methods=['GET'])
@token_required
@admin_required
def get_pending_payments_summary(current_user):
    """
    Get pending payments summary by recruiter
    Query params:
    - bu_id: Filter by business unit
    - team_id: Filter by team
    """
    try:
        bu_id = request.args.get('bu_id', type=int)
        team_id = request.args.get('team_id', type=int)
        
        from adminDatabase import get_pending_payments_summary_data
        summary = get_pending_payments_summary_data(
            bu_id=bu_id,
            team_id=team_id
        )
        
        return create_admin_response(
            True,
            "Pending payments summary retrieved successfully",
            summary
        )
        
    except Exception as e:
        logging.error(f"Error getting pending payments summary: {e}")
        return create_admin_response(False, "Failed to retrieve pending payments summary", None, 500)


@app.route(f'{ADMIN_API_PREFIX}/incentives/generate-invoice', methods=['POST'])
@token_required
@admin_required
def generate_payment_invoice(current_user):
    """
    Generate payment invoice for processed payments
    Request body:
    - batch_id: Batch payment ID
    - recruiter_ids: Array of recruiter IDs
    - invoice_date: Invoice date
    - due_date: Payment due date
    """
    try:
        data = request.get_json()
        batch_id = data.get('batch_id')
        recruiter_ids = data.get('recruiter_ids', [])
        invoice_date = data.get('invoice_date')
        due_date = data.get('due_date')
        
        # Generate invoice number
        from datetime import datetime
        invoice_number = f"INV-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # Get payment details for invoice
        from adminDatabase import get_invoice_data
        invoice_data = get_invoice_data(
            batch_id=batch_id,
            recruiter_ids=recruiter_ids,
            invoice_number=invoice_number,
            invoice_date=invoice_date,
            due_date=due_date
        )
        
        # Log invoice generation
        from database import log_user_activity
        log_user_activity(
            current_user['user_id'],
            'INVOICE_GENERATED',
            f"Generated invoice {invoice_number}",
            invoice_data
        )
        
        return create_admin_response(
            True,
            "Invoice generated successfully",
            invoice_data
        )
        
    except Exception as e:
        logging.error(f"Error generating invoice: {e}")
        return create_admin_response(False, "Failed to generate invoice", None, 500)



# Run application
if __name__ == '__main__':
    initialize_database()
    setup_reminder_scheduler() 
    
    port = int(os.getenv('PORT', 5000))
    debug_mode = os.getenv('FLASK_ENV', 'production') == 'development'
    
    logging.info(f"Starting application on port {port}, debug mode: {debug_mode}")
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=debug_mode
    )