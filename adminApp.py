from flask import Flask, request, jsonify
from flask_cors import CORS
import logging
import os
from datetime import datetime

# Import admin controllers
from adminController import (
    AdminAuthController, AdminDashboardController, AdminUserController,
    AdminTicketController, AdminReviewController, AdminExportController
)

# Import helper functions
from adminHelper import admin_token_required, admin_role_required, create_admin_response

# Initialize Flask app
app = Flask(__name__)

# Configure CORS - More permissive configuration
CORS(app, 
     origins=["http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:3000"],
     methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
     allow_headers=["Content-Type", "Authorization", "X-Requested-With"],
     supports_credentials=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s %(message)s',
    handlers=[
        logging.FileHandler('admin_app.log'),
        logging.StreamHandler()
    ]
)

# Configuration

app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-here')
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'your-jwt-secret-key')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Base URL prefix for admin
ADMIN_API_PREFIX = '/api/admin'

# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    return create_admin_response(True, "Admin Application is running", {
        'timestamp': datetime.now().isoformat(),
        'status': 'healthy',
        'version': '1.0.0',
        'module': 'admin'
    })

# ===============================================
# ADMIN AUTHENTICATION ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/auth/login', methods=['POST'])
def admin_login():
    return AdminAuthController.admin_login()

@app.route(f'{ADMIN_API_PREFIX}/auth/validate-token', methods=['GET'])
@admin_token_required
def validate_admin_token(current_admin):
    return AdminAuthController.validate_token(current_admin)

# ===============================================
# ADMIN DASHBOARD ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/dashboard', methods=['GET'])
@admin_token_required
@admin_role_required
def get_admin_dashboard(current_admin):
    """Main admin dashboard with comprehensive statistics"""
    return AdminDashboardController.get_dashboard_stats(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/dashboard/overview', methods=['GET'])
@admin_token_required
@admin_role_required
def get_dashboard_overview(current_admin):
    """Quick overview statistics"""
    return AdminDashboardController.get_overview_stats(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/dashboard/recruiters-performance', methods=['GET'])
@admin_token_required
@admin_role_required
def get_recruiters_performance(current_admin):
    """Recruiter performance analytics"""
    return AdminDashboardController.get_recruiters_performance(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/dashboard/review-trends', methods=['GET'])
@admin_token_required
@admin_role_required
def get_review_trends(current_admin):
    """Review trends and analytics"""
    return AdminDashboardController.get_review_trends(current_admin)

# ===============================================
# ADMIN USER MANAGEMENT ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/users', methods=['GET'])
@admin_token_required
@admin_role_required
def get_all_users(current_admin):
    """Get all users with filtering and pagination"""
    return AdminUserController.get_all_users(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/users/<int:user_id>', methods=['GET'])
@admin_token_required
@admin_role_required
def get_user_details(current_admin, user_id):
    """Get detailed user information including performance stats"""
    return AdminUserController.get_user_details(current_admin, user_id)

@app.route(f'{ADMIN_API_PREFIX}/users/<int:user_id>/activity', methods=['GET'])
@admin_token_required
@admin_role_required
def get_user_activity(current_admin, user_id):
    """Get user activity history"""
    return AdminUserController.get_user_activity(current_admin, user_id)

@app.route(f'{ADMIN_API_PREFIX}/users/<int:user_id>/performance', methods=['GET'])
@admin_token_required
@admin_role_required
def get_user_performance(current_admin, user_id):
    """Get detailed user performance metrics"""
    return AdminUserController.get_user_performance(current_admin, user_id)

@app.route(f'{ADMIN_API_PREFIX}/users/<int:user_id>', methods=['PUT'])
@admin_token_required
@admin_role_required
def update_user(current_admin, user_id):
    """Update user details and role"""
    return AdminUserController.update_user(current_admin, user_id)

@app.route(f'{ADMIN_API_PREFIX}/users/<int:user_id>/deactivate', methods=['POST'])
@admin_token_required
@admin_role_required
def deactivate_user(current_admin, user_id):
    """Deactivate user account"""
    return AdminUserController.deactivate_user(current_admin, user_id)

@app.route(f'{ADMIN_API_PREFIX}/users/<int:user_id>/reset-password', methods=['POST'])
@admin_token_required
@admin_role_required
def reset_user_password(current_admin, user_id):
    """Reset user password (admin-initiated)"""
    return AdminUserController.reset_user_password(current_admin, user_id)

@app.route(f'{ADMIN_API_PREFIX}/users/<int:user_id>/promote', methods=['POST'])
@admin_token_required
@admin_role_required
def promote_user_to_admin(current_admin, user_id):
    """Promote user to admin role"""
    return AdminUserController.promote_user_to_admin(current_admin, user_id)

# ===============================================
# ADMIN TICKET MANAGEMENT ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/tickets', methods=['GET'])
@admin_token_required
@admin_role_required
def get_all_tickets(current_admin):
    """Get all tickets with filtering options"""
    return AdminTicketController.get_all_tickets(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/tickets/<int:ticket_id>', methods=['GET'])
@admin_token_required
@admin_role_required
def get_ticket_details(current_admin, ticket_id):
    """Get detailed ticket information"""
    return AdminTicketController.get_ticket_details(current_admin, ticket_id)

@app.route(f'{ADMIN_API_PREFIX}/tickets/<int:ticket_id>/history', methods=['GET'])
@admin_token_required
@admin_role_required
def get_ticket_history(current_admin, ticket_id):
    """Get ticket status change history"""
    return AdminTicketController.get_ticket_history(current_admin, ticket_id)

@app.route(f'{ADMIN_API_PREFIX}/tickets/overdue', methods=['GET'])
@admin_token_required
@admin_role_required
def get_overdue_tickets(current_admin):
    """Get overdue tickets across all recruiters"""
    return AdminTicketController.get_overdue_tickets(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/tickets/stats', methods=['GET'])
@admin_token_required
@admin_role_required
def get_ticket_statistics(current_admin):
    """Get ticket statistics and trends"""
    return AdminTicketController.get_ticket_statistics(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/tickets/<int:ticket_id>/update-status', methods=['POST'])
@admin_token_required
@admin_role_required
def admin_update_ticket_status(current_admin, ticket_id):
    """Admin update ticket status (override capability)"""
    return AdminTicketController.admin_update_ticket_status(current_admin, ticket_id)

# ===============================================
# ADMIN REVIEW MANAGEMENT ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/reviews', methods=['GET'])
@admin_token_required
@admin_role_required
def get_all_reviews(current_admin):
    """Get all reviews with filtering and search"""
    return AdminReviewController.get_all_reviews(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/reviews/<int:review_id>', methods=['GET'])
@admin_token_required
@admin_role_required
def get_review_details(current_admin, review_id):
    """Get detailed review information"""
    return AdminReviewController.get_review_details(current_admin, review_id)

@app.route(f'{ADMIN_API_PREFIX}/reviews/stats', methods=['GET'])
@admin_token_required
@admin_role_required
def get_review_statistics(current_admin):
    """Get comprehensive review statistics"""
    return AdminReviewController.get_review_statistics(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/reviews/by-recruiter/<int:recruiter_id>', methods=['GET'])
@admin_token_required
@admin_role_required
def get_reviews_by_recruiter(current_admin, recruiter_id):
    """Get all reviews for a specific recruiter"""
    return AdminReviewController.get_reviews_by_recruiter(current_admin, recruiter_id)

@app.route(f'{ADMIN_API_PREFIX}/reviews/trends', methods=['GET'])
@admin_token_required
@admin_role_required
def get_review_trends(current_admin):
    """Get review trends and analytics"""
    return AdminReviewController.get_review_trends(current_admin)

# ===============================================
# ADMIN EXPORT ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/export/all-recruiters', methods=['GET'])
@admin_token_required
@admin_role_required
def export_all_recruiters_data(current_admin):
    """Export all recruiters performance data to CSV"""
    return AdminExportController.export_all_recruiters_data(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/export/recruiter/<int:recruiter_id>', methods=['GET'])
@admin_token_required
@admin_role_required
def export_single_recruiter_data(current_admin, recruiter_id):
    """Export single recruiter performance data to CSV"""
    return AdminExportController.export_single_recruiter_data(current_admin, recruiter_id)

@app.route(f'{ADMIN_API_PREFIX}/export/reviews', methods=['GET'])
@admin_token_required
@admin_role_required
def export_reviews_data(current_admin):
    """Export reviews data to CSV"""
    return AdminExportController.export_reviews_data(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/export/tickets', methods=['GET'])
@admin_token_required
@admin_role_required
def export_tickets_data(current_admin):
    """Export tickets data to CSV"""
    return AdminExportController.export_tickets_data(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/export/user-activity/<int:user_id>', methods=['GET'])
@admin_token_required
@admin_role_required
def export_user_activity(current_admin, user_id):
    """Export user activity logs to CSV"""
    return AdminExportController.export_user_activity(current_admin, user_id)

# ===============================================
# ADMIN SYSTEM MANAGEMENT ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/system/stats', methods=['GET'])
@admin_token_required
@admin_role_required
def get_system_statistics(current_admin):
    """Get comprehensive system statistics"""
    return AdminDashboardController.get_system_statistics(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/system/cleanup', methods=['POST'])
@admin_token_required
@admin_role_required
def run_system_cleanup(current_admin):
    """Run system maintenance and cleanup tasks"""
    return AdminDashboardController.run_system_cleanup(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/system/maintenance', methods=['GET'])
@admin_token_required
@admin_role_required
def get_maintenance_status(current_admin):
    """Get system maintenance status"""
    return AdminDashboardController.get_maintenance_status(current_admin)

# ===============================================
# ADMIN REPORTING ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/reports/performance-summary', methods=['GET'])
@admin_token_required
@admin_role_required
def get_performance_summary_report(current_admin):
    """Get performance summary report"""
    return AdminExportController.get_performance_summary_report(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/reports/monthly-summary', methods=['GET'])
@admin_token_required
@admin_role_required
def get_monthly_summary_report(current_admin):
    """Get monthly summary report"""
    return AdminExportController.get_monthly_summary_report(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/reports/custom', methods=['POST'])
@admin_token_required
@admin_role_required
def generate_custom_report(current_admin):
    """Generate custom report based on filters"""
    return AdminExportController.generate_custom_report(current_admin)

# ===============================================
# ADMIN COMMENT MANAGEMENT ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/comments', methods=['GET'])
@admin_token_required
@admin_role_required
def get_all_candidate_comments(current_admin):
    """Get all candidate comments across recruiters"""
    return AdminUserController.get_all_candidate_comments(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/comments/<int:comment_id>', methods=['DELETE'])
@admin_token_required
@admin_role_required
def delete_candidate_comment(current_admin, comment_id):
    """Admin delete candidate comment"""
    return AdminUserController.delete_candidate_comment(current_admin, comment_id)

# ===============================================
# ADMIN BULK OPERATIONS ROUTES
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/bulk/update-status', methods=['POST'])
@admin_token_required
@admin_role_required
def bulk_update_ticket_status(current_admin):
    """Bulk update multiple ticket statuses"""
    return AdminTicketController.bulk_update_ticket_status(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/bulk/send-reminders', methods=['POST'])
@admin_token_required
@admin_role_required
def bulk_send_reminders(current_admin):
    """Bulk send reminders to multiple tickets"""
    return AdminTicketController.bulk_send_reminders(current_admin)

@app.route(f'{ADMIN_API_PREFIX}/bulk/expire-tickets', methods=['POST'])
@admin_token_required
@admin_role_required
def bulk_expire_overdue_tickets(current_admin):
    """Bulk expire overdue tickets"""
    return AdminTicketController.bulk_expire_overdue_tickets(current_admin)

# ===============================================
# LOOKUP DATA ROUTES FOR ADMIN
# ===============================================

@app.route(f'{ADMIN_API_PREFIX}/lookups/dropdown-data', methods=['GET'])
@admin_token_required
def get_admin_dropdown_data(current_admin):
    """Get all dropdown data for admin forms"""
    from adminDatabase import get_admin_dropdown_data as get_dropdown_data
    try:
        dropdown_data = get_dropdown_data()
        return create_admin_response(True, "Dropdown data retrieved successfully", dropdown_data)
    except Exception as e:
        logging.error(f"Get admin dropdown data error: {e}")
        return create_admin_response(False, "Internal server error", None, 500)

# ===============================================
# ERROR HANDLERS
# ===============================================

@app.errorhandler(404)
def not_found(error):
    return create_admin_response(False, "Admin endpoint not found", None, 404)

@app.errorhandler(500)
def internal_error(error):
    logging.error(f"Internal server error: {error}")
    return create_admin_response(False, "Internal server error", None, 500)

@app.errorhandler(400)
def bad_request(error):
    return create_admin_response(False, "Bad request", None, 400)

@app.errorhandler(401)
def unauthorized(error):
    return create_admin_response(False, "Unauthorized access", None, 401)

@app.errorhandler(403)
def forbidden(error):
    return create_admin_response(False, "Admin access forbidden", None, 403)

@app.errorhandler(413)
def request_entity_too_large(error):
    return create_admin_response(False, "File too large", None, 413)

# ===============================================
# REQUEST/RESPONSE MIDDLEWARE
# ===============================================

@app.before_request
def log_admin_request_info():
    """Log incoming admin requests"""
    if request.endpoint and request.endpoint != 'health_check':
        logging.info(f"Admin Request: {request.method} {request.path} from {request.remote_addr}")

@app.after_request
def log_admin_response_info(response):
    """Log outgoing admin responses and add headers"""
    if request.endpoint and request.endpoint != 'health_check':
        logging.info(f"Admin Response: {response.status_code} for {request.method} {request.path}")
    
    # Add security headers
    response.headers.add('X-Content-Type-Options', 'nosniff')
    response.headers.add('X-Frame-Options', 'DENY')
    response.headers.add('X-XSS-Protection', '1; mode=block')
    response.headers.add('X-Admin-Module', 'true')
    
    return response

# ===============================================
# APPLICATION STARTUP
# ===============================================

def initialize_admin_database():
    """Initialize admin database connections and run any startup checks"""
    try:
        from adminDatabase import admin_db_manager
        logging.info("Admin database connection pool initialized successfully")
        
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT 1")
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        logging.info("Admin database connection test successful")
        
    except Exception as e:
        logging.error(f"Admin database initialization failed: {e}")
        raise e

# Run application
if __name__ == '__main__':
    initialize_admin_database()
    
    port = int(os.getenv('ADMIN_PORT', 5001))  # Different port for admin
    debug_mode = os.getenv('FLASK_ENV', 'production') == 'development'
    
    logging.info(f"Starting Admin application on port {port}, debug mode: {debug_mode}")
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=debug_mode
    )