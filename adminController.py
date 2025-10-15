from flask import request, jsonify
from datetime import datetime, date, timedelta
import logging
import csv
import io
from datetime import datetime, timedelta
import psycopg2
import psycopg2.extras
from psycopg2 import pool
from adminDatabase import (
    get_review_incentive_data,
    get_recruiter_incentive_summary,
    get_team_wise_incentive_summary,
    export_incentive_data,
    get_incentive_dashboard_stats
)
from adminHelper import create_admin_response
import io
import csv
from flask import send_file

# Import helper functions
# from adminHelper import (
#     validate_admin_required_fields, validate_email_format, 
#     hash_password, verify_password, generate_admin_jwt_token,
#     create_admin_response, log_admin_activity, generate_password_reset_token,
#     send_password_reset_email, format_export_filename
# )
# from adminHelper import export_dashboard_analytics

# # Import database functions
# from adminDatabase import (
#     # Authentication
#     get_admin_user_by_email, update_admin_last_login,
    
#     # Dashboard stats
  
    
#     # User management
#     get_all_users_admin, get_user_details_admin, get_user_activity_logs_admin,
#     get_user_performance_stats_admin, update_user_admin, deactivate_user_admin,
#     reset_user_password_admin, promote_user_to_admin_db,
    
#     # Ticket management
#     get_all_tickets_admin, get_ticket_details_admin, get_ticket_history_admin,
#     get_overdue_tickets_admin, get_ticket_statistics_admin, admin_update_ticket_status_db,
#     bulk_update_tickets_status_admin, bulk_send_reminders_admin, bulk_expire_tickets_admin,
    
#     # Review management
#     get_all_reviews_admin, get_review_details_admin, get_review_statistics_admin,
#     get_reviews_by_recruiter_admin, get_review_trends_admin,
    
#     # Export data functions
#     get_export_all_recruiters_data, get_export_single_recruiter_data,
#     get_export_reviews_data, get_export_tickets_data, get_export_user_activity_data,
    
    
    
#     # Comments management
#     get_all_candidate_comments_admin, delete_candidate_comment_admin
# )

# from adminDatabase import (
#     get_overview_analytics_data,
#     get_bu_wise_analysis_data,
#     get_recruiters_by_bu_data,
#     get_recruiter_analysis_data,
#     get_top_performers_data,
#     get_comments_analytics_data,
#     get_detailed_comments_data,
#     export_dashboard_analytics
# )


# =============================================================================
# CORRECTED IMPORTS FOR adminController.py
# =============================================================================

from adminHelper import (
    validate_admin_required_fields, validate_email_format, 
    hash_password, verify_password, generate_admin_jwt_token,
    create_admin_response, log_admin_activity, generate_password_reset_token,
    send_password_reset_email, format_export_filename,
    # Export function should be in adminHelper, not adminDatabase
    export_dashboard_analytics
)

# Import database functions - REMOVE export_dashboard_analytics from here
from adminDatabase import (
    # Authentication
    get_admin_user_by_email, update_admin_last_login,
    
    # NEW Dashboard functions (these need to be added to your adminDatabase.py)
    get_overview_analytics_data,
    get_bu_wise_analysis_data,
    get_recruiters_by_bu_data,
    get_recruiter_analysis_data,
    get_top_performers_data,
    get_comments_analytics_data,
    get_detailed_comments_data,
    get_all_candidate_comments_with_details,
    get_recruiter_performance_full,
    get_top_5_performers,
    AdminDatabaseManager,
    # User management
    get_all_users_admin, get_user_details_admin, get_user_activity_logs_admin,
    get_user_performance_stats_admin, update_user_admin, deactivate_user_admin,
    reset_user_password_admin, promote_user_to_admin_db,
    
    # Ticket management
    get_all_tickets_admin, get_ticket_details_admin, get_ticket_history_admin,
    get_overdue_tickets_admin, get_ticket_statistics_admin, admin_update_ticket_status_db,
    bulk_update_tickets_status_admin, bulk_send_reminders_admin, bulk_expire_tickets_admin,
    
    # Review management
    get_all_reviews_admin, get_review_details_admin, get_review_statistics_admin,
    get_reviews_by_recruiter_admin, get_review_trends_admin,
    
    # Export data functions
    get_export_all_recruiters_data, get_export_single_recruiter_data,
    get_export_reviews_data, get_export_tickets_data, get_export_user_activity_data,
    
    # Comments management
    get_all_candidate_comments_admin, delete_candidate_comment_admin,

    get_review_incentive_data_with_payment,get_incentive_dashboard_stats_with_payment,
    update_payment_status_bulk,create_payment_audit_log,mark_reviews_paid,mark_reviews_unpaid,get_recruiter_incentive_summary_with_payment,
    get_team_wise_incentive_summary_with_payment
    ,get_recruiter_incentive_summary_with_payment,
    process_batch_payment_transaction,
    get_payment_statistics,
    get_payment_audit_log_data

   
)

# =============================================================================
# SUMMARY OF WHAT YOU NEED TO DO:
# =============================================================================

"""
1. REMOVE this line from your imports:
   from adminDatabase import export_dashboard_analytics
   
2. MAKE SURE export_dashboard_analytics is in adminHelper.py (we provided this function earlier)

3. ADD these new database functions to your adminDatabase.py:
   - get_overview_analytics_data()
   - get_bu_wise_analysis_data() 
   - get_recruiters_by_bu_data()
   - get_recruiter_analysis_data()
   - get_top_performers_data()
   - get_comments_analytics_data()
   - get_detailed_comments_data()

4. MAKE SURE you have AdminDashboardController class in your adminController.py

The issue is that you're trying to import export_dashboard_analytics from adminDatabase, 
but it should be in adminHelper (and calls the database functions from there).
"""

# =============================================================================
# STEP-BY-STEP RESOLUTION:
# =============================================================================

"""
STEP 1: Fix your adminController.py imports (use the corrected imports above)

STEP 2: Add the export function to adminHelper.py:
```python
def export_dashboard_analytics(export_type, days, format_type):
    # This function should be in adminHelper.py
    # It will call database functions from adminDatabase.py
    pass
```

STEP 3: Add all the new database functions to adminDatabase.py:
```python
def get_overview_analytics_data(days=30):
    # Database function
    pass

def get_bu_wise_analysis_data(days=30, bu_id=None):
    # Database function  
    pass
# ... etc for all the functions
```

STEP 4: Add AdminDashboardController class to adminController.py if not already there
"""

admin_db_manager = AdminDatabaseManager()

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


class AdminAuthController:
    @staticmethod
    def admin_login():
        """Admin authentication endpoint"""
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = ['user_email', 'password']
            missing_fields = validate_admin_required_fields(data, required_fields)
            if missing_fields:
                return create_admin_response(False, f"Missing required fields: {', '.join(missing_fields)}", None, 400)
            
            # Get admin user by email
            admin_user = get_admin_user_by_email(data['user_email'])
            if not admin_user:
                return create_admin_response(False, "Invalid email or password", None, 401)
            
            # Check if user has admin role
            if admin_user.get('role') != 'admin':
                return create_admin_response(False, "Access denied. Admin privileges required.", None, 403)
            
            # Verify password
            if not verify_password(data['password'], admin_user['password_hash']):
                return create_admin_response(False, "Invalid email or password", None, 401)
            
            # Update last login
            update_admin_last_login(admin_user['user_id'])
            
            # Generate JWT token
            token = generate_admin_jwt_token(admin_user)
            
            # Prepare admin user data
            admin_data = {
                'user_id': admin_user['user_id'],
                'user_name': admin_user['user_name'],
                'user_email': admin_user['user_email'],
                'employee_id': admin_user['employee_id'],
                'role': admin_user['role'],
                'permissions': ['dashboard', 'user_management', 'ticket_management', 'review_management', 'export_data']
            }
            
            # Log admin activity
            log_admin_activity(admin_user['user_id'], "ADMIN_LOGIN", "Admin logged in successfully")
            
            return create_admin_response(True, "Admin login successful", {
                'token': token,
                'admin': admin_data
            })
            
        except Exception as e:
            logging.error(f"Admin login error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def validate_token(current_admin):
        """Validate admin token"""
        return create_admin_response(True, "Admin token is valid", {
            'user_id': current_admin['user_id'],
            'employee_id': current_admin['employee_id'],
            'role': current_admin['role']
        })

# class AdminDashboardController:
#     @staticmethod
#     def get_dashboard_stats(current_admin):
#         """Get comprehensive admin dashboard statistics"""
#         try:
#             dashboard_stats = get_admin_dashboard_stats()
            
#             # Log admin activity
#             log_admin_activity(current_admin['user_id'], "DASHBOARD_VIEW", "Admin viewed dashboard")
            
#             return create_admin_response(True, "Dashboard statistics retrieved successfully", dashboard_stats)
            
#         except Exception as e:
#             logging.error(f"Get admin dashboard stats error: {e}")
#             return create_admin_response(False, "Internal server error", None, 500)
    
#     @staticmethod
#     def get_overview_stats(current_admin):
#         """Get quick overview statistics"""
#         try:
#             overview_stats = get_system_overview_stats()
            
#             return create_admin_response(True, "Overview statistics retrieved successfully", overview_stats)
            
#         except Exception as e:
#             logging.error(f"Get overview stats error: {e}")
#             return create_admin_response(False, "Internal server error", None, 500)
    
#     @staticmethod
#     def get_recruiters_performance(current_admin):
#         """Get recruiter performance analytics"""
#         try:
#             # Get query parameters for filtering
#             limit = request.args.get('limit', 50, type=int)
#             sort_by = request.args.get('sort_by', 'total_stars')  # total_stars, reviews_received, five_star_reviews
#             sort_order = request.args.get('sort_order', 'desc')
            
#             performance_stats = get_recruiter_performance_stats(limit, sort_by, sort_order)
            
#             return create_admin_response(True, "Recruiter performance data retrieved successfully", performance_stats)
            
#         except Exception as e:
#             logging.error(f"Get recruiter performance error: {e}")
#             return create_admin_response(False, "Internal server error", None, 500)
    
#     @staticmethod
#     def get_review_trends(current_admin):
#         """Get review trends and analytics"""
#         try:
#             # Get query parameters
#             months = request.args.get('months', 12, type=int)
            
#             trends_data = get_review_trends_data(months)
            
#             return create_admin_response(True, "Review trends data retrieved successfully", trends_data)
            
#         except Exception as e:
#             logging.error(f"Get review trends error: {e}")
#             return create_admin_response(False, "Internal server error", None, 500)
    
#     @staticmethod
#     def get_system_statistics(current_admin):
#         """Get comprehensive system statistics"""
#         try:
#             system_stats = get_system_statistics_admin()
            
#             return create_admin_response(True, "System statistics retrieved successfully", system_stats)
            
#         except Exception as e:
#             logging.error(f"Get system statistics error: {e}")
#             return create_admin_response(False, "Internal server error", None, 500)
    
#     @staticmethod
#     def run_system_cleanup(current_admin):
#         """Run system maintenance and cleanup tasks"""
#         try:
#             cleanup_result = run_system_cleanup_admin()
            
#             # Log admin activity
#             log_admin_activity(current_admin['user_id'], "SYSTEM_CLEANUP", 
#                              f"Admin ran system cleanup: {cleanup_result}")
            
#             return create_admin_response(True, "System cleanup completed successfully", cleanup_result)
            
#         except Exception as e:
#             logging.error(f"System cleanup error: {e}")
#             return create_admin_response(False, "Internal server error", None, 500)
    
#     @staticmethod
#     def get_maintenance_status(current_admin):
#         """Get system maintenance status"""
#         try:
#             maintenance_status = get_maintenance_status_admin()
            
#             return create_admin_response(True, "Maintenance status retrieved successfully", maintenance_status)
            
#         except Exception as e:
#             logging.error(f"Get maintenance status error: {e}")
#             return create_admin_response(False, "Internal server error", None, 500)

class AdminDashboardController:
    @staticmethod
    def get_overview_analytics(current_admin):
        """Get overview analytics with candidate starts, requests, and reviews"""
        try:
            # Get query parameters for date filtering
            days = request.args.get('days', 30, type=int)  # Default last 30 days
            
            overview_data = get_overview_analytics_data(days)
            
            # Log admin activity
            log_admin_activity(current_admin['user_id'], "OVERVIEW_VIEW", f"Admin viewed overview analytics for {days} days")
            
            return create_admin_response(True, "Overview analytics retrieved successfully", overview_data)
            
        except Exception as e:
            logging.error(f"Get overview analytics error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_bu_wise_analysis(current_admin):
        """Get business unit wise analysis"""
        try:
            # Get query parameters
            days = request.args.get('days', 30, type=int)
            bu_id = request.args.get('bu_id', type=int)  # Optional BU filter
            
            bu_analysis_data = get_bu_wise_analysis_data(days, bu_id)
            
            # Log admin activity
            log_admin_activity(current_admin['user_id'], "BU_ANALYSIS_VIEW", 
                             f"Admin viewed BU analysis for {days} days, BU: {bu_id or 'all'}")
            
            return create_admin_response(True, "BU wise analysis retrieved successfully", bu_analysis_data)
            
        except Exception as e:
            logging.error(f"Get BU wise analysis error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_recruiters_by_bu(current_admin):
        """Get recruiters list by business unit"""
        try:
            bu_id = request.args.get('bu_id', type=int, required=True)
            days = request.args.get('days', 30, type=int)
            
            recruiters_data = get_recruiters_by_bu_data(bu_id, days)
            
            return create_admin_response(True, "Recruiters by BU retrieved successfully", recruiters_data)
            
        except Exception as e:
            logging.error(f"Get recruiters by BU error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_recruiter_analysis(current_admin):
        """Get recruiter wise analysis with top performers"""
        try:
            # Get query parameters
            days = request.args.get('days', 30, type=int)
            limit = request.args.get('limit', 50, type=int)
            sort_by = request.args.get('sort_by', 'response_rate')  # response_rate, total_starts, reviews_received, avg_rating
            sort_order = request.args.get('sort_order', 'desc')
            bu_id = request.args.get('bu_id', type=int)  # Optional BU filter
            
            recruiter_data = get_recruiter_analysis_data(days, limit, sort_by, sort_order, bu_id)
            print("Recruiter_data",recruiter_data)
            
            # Log admin activity
            log_admin_activity(current_admin['user_id'], "RECRUITER_ANALYSIS_VIEW", 
                             f"Admin viewed recruiter analysis for {days} days")
            
            return create_admin_response(True, "Recruiter analysisssss retrieved successfully", recruiter_data)
            
        except Exception as e:
            logging.error(f"Get recruiter analysis error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_top_performers(current_admin):
        """Get top 5 performers in different categories"""
        try:
            days = request.args.get('days', 30, type=int)
            category = request.args.get('category', 'response_rate')  # response_rate, reviews_received, total_starts, avg_rating
            
            top_performers_data = get_top_performers_data(days, category)
            
            return create_admin_response(True, "Top performers retrieved successfully", top_performers_data)
            
        except Exception as e:
            logging.error(f"Get top performers error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
        
    @staticmethod
    def get_all_candidate_comments_details(current_user):
        """Get all candidate comments with full details"""
        try:
            # Get query parameters
            candidate_id = request.args.get('candidate_id', type=int)
            recruiter_id = request.args.get('recruiter_id', type=int)
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            comment_reason = request.args.get('comment_reason')
            page = int(request.args.get('page', 1))
            per_page = int(request.args.get('per_page', 50))
            
            # Call database function
            from adminDatabase import get_all_candidate_comments_with_details
            result = get_all_candidate_comments_with_details(
                candidate_id=candidate_id,
                recruiter_id=recruiter_id,
                start_date=start_date,
                end_date=end_date,
                comment_reason=comment_reason,
                page=page,
                per_page=per_page
            )
            
            if result['success']:
                return create_admin_response(True, "Comments retrieved successfully", result['data'])
            else:
                return create_admin_response(False, result['message'], None, 500)
                
        except Exception as e:
            logging.error(f"Error getting candidate comments: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_recruiter_performance_full_details(current_user):
        """Get full recruiter performance with accordion details"""
        try:
            # Get query parameters
            bu_id = request.args.get('bu_id', type=int)
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            page = int(request.args.get('page', 1))
            per_page = int(request.args.get('per_page', 50))
            
            # Call database function
            from adminDatabase import get_recruiter_performance_full
            result = get_recruiter_performance_full(
                bu_id=bu_id,
                start_date=start_date,
                end_date=end_date,
                page=page,
                per_page=per_page
            )
            
            if result['success']:
                return create_admin_response(True, "Recruiter performance retrieved successfully", result['data'])
            else:
                return create_admin_response(False, result['message'], None, 500)
                
        except Exception as e:
            logging.error(f"Error getting recruiter performance: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_top_performing_recruiters(current_user):
        """Get top 5 performing recruiters"""
        try:
            # Get query parameters
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            bu_id = request.args.get('bu_id', type=int)
            
            # Call database function
            from adminDatabase import get_top_5_performers
            result = get_top_5_performers(
                start_date=start_date,
                end_date=end_date,
                bu_id=bu_id
            )
            
            if result['success']:
                return create_admin_response(True, "Top performers retrieved successfully", result['data'])
            else:
                return create_admin_response(False, result['message'], None, 500)
                
        except Exception as e:
            logging.error(f"Error getting top performers: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_comments_analytics(current_admin):
        """Get comments analytics for unrequested reviews"""
        try:
            days = request.args.get('days', 30, type=int)
            bu_id = request.args.get('bu_id', type=int)
            recruiter_id = request.args.get('recruiter_id', type=int)
            
            comments_data = get_comments_analytics_data(days, bu_id, recruiter_id)
            
            # Log admin activity
            log_admin_activity(current_admin['user_id'], "COMMENTS_ANALYTICS_VIEW", 
                             f"Admin viewed comments analytics for {days} days")
            
            return create_admin_response(True, "Comments analytics retrieved successfully", comments_data)
            
        except Exception as e:
            logging.error(f"Get comments analytics error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_detailed_comments(current_admin):
        """Get detailed comments list with pagination"""
        try:
            # Pagination parameters
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 50, type=int)
            
            # Filter parameters
            days = request.args.get('days', 30, type=int)
            bu_id = request.args.get('bu_id', type=int)
            recruiter_id = request.args.get('recruiter_id', type=int)
            comment_type = request.args.get('comment_type')
            comment_reason = request.args.get('comment_reason')
            
            comments_list = get_detailed_comments_data(page, per_page, days, bu_id, recruiter_id, comment_type, comment_reason)
            
            return create_admin_response(True, "Detailed comments retrieved successfully", comments_list)
            
        except Exception as e:
            logging.error(f"Get detailed comments error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def export_dashboard_data(current_admin):
        """Export dashboard data to CSV/Excel"""
        try:
            export_type = request.args.get('type', 'overview')  # overview, bu_analysis, recruiter_analysis, comments
            days = request.args.get('days', 30, type=int)
            format_type = request.args.get('format', 'csv')  # csv, excel
            
            export_data = export_dashboard_analytics(export_type, days, format_type)
            
            # Log admin activity
            log_admin_activity(current_admin['user_id'], "DATA_EXPORT", 
                             f"Admin exported {export_type} data in {format_type} format")
            
            return create_admin_response(True, "Data exported successfully", export_data)
            
        except Exception as e:
            logging.error(f"Export dashboard data error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)


class AdminUserController:
    @staticmethod
    def get_all_users(current_admin, filters=None):
        """Get all users with filtering and pagination - FIXED"""
        try:
            # Use passed filters or extract from request
            if filters is None:
                raw_params = clean_request_params()  # You'll need to import this
                filters = validate_and_convert_params(raw_params)
            
            print(f"DEBUG: Controller received filters: {filters}")
            
            users_data = get_all_users_admin(filters)
            
            # Log admin activity
            log_admin_activity(current_admin['user_id'], "USERS_VIEW", 
                             f"Admin viewed users list with filters: {filters}")
            
            return create_admin_response(True, "Users retrieved successfully", users_data)
            
        except Exception as e:
            logging.error(f"Get all users error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
        
    @staticmethod
    def get_user_details(current_admin, user_id):
        """Get detailed user information including performance stats"""
        try:
            user_details = get_user_details_admin(user_id)
            
            if not user_details:
                return create_admin_response(False, "User not found", None, 404)
            
            # Log admin activity
            log_admin_activity(current_admin['user_id'], "USER_DETAILS_VIEW", 
                             f"Admin viewed details for user {user_id}")
            
            return create_admin_response(True, "User details retrieved successfully", user_details)
            
        except Exception as e:
            logging.error(f"Get user details error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_user_activity(current_admin, user_id):
        """Get user activity history"""
        try:
            # Get query parameters
            limit = request.args.get('limit', 100, type=int)
            activity_type = request.args.get('activity_type')
            
            activity_logs = get_user_activity_logs_admin(user_id, limit, activity_type)
            
            return create_admin_response(True, "User activity retrieved successfully", activity_logs)
            
        except Exception as e:
            logging.error(f"Get user activity error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_user_performance(current_admin, user_id):
        """Get detailed user performance metrics"""
        try:
            # Get query parameters
            months = request.args.get('months', 12, type=int)
            
            performance_stats = get_user_performance_stats_admin(user_id, months)
            
            if not performance_stats:
                return create_admin_response(False, "User not found or no data available", None, 404)
            
            return create_admin_response(True, "User performance data retrieved successfully", performance_stats)
            
        except Exception as e:
            logging.error(f"Get user performance error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def update_user(current_admin, user_id):
        """Update user details and role"""
        try:
            data = request.get_json()
            
            # Validate that admin is not trying to modify their own role
            if user_id == current_admin['user_id'] and 'role' in data:
                return create_admin_response(False, "Cannot modify your own role", None, 400)
            
            # Fields that can be updated by admin
            updatable_fields = [
                'user_name', 'user_email', 'role', 'bu_id', 'bf_id', 
                'team_id', 'geo_id', 'lead_recruiter', 'phone_number', 'is_active'
            ]
            
            # Filter only updatable fields from request
            update_data = {k: v for k, v in data.items() if k in updatable_fields and v is not None}
            
            if not update_data:
                return create_admin_response(False, "No valid fields to update", None, 400)
            
            # Validate email format if email is being updated
            if 'user_email' in update_data and not validate_email_format(update_data['user_email']):
                return create_admin_response(False, "Invalid email format", None, 400)
            
            # Update user
            success = update_user_admin(user_id, update_data)
            
            if success:
                # Log admin activity
                log_admin_activity(current_admin['user_id'], "USER_UPDATE", 
                                 f"Admin updated user {user_id}: {list(update_data.keys())}")
                
                return create_admin_response(True, "User updated successfully")
            else:
                return create_admin_response(False, "Failed to update user", None, 400)
                
        except Exception as e:
            logging.error(f"Update user error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def deactivate_user(current_admin, user_id):
        """Deactivate user account"""
        try:
            data = request.get_json()
            reason = data.get('reason', 'Deactivated by admin')
            
            # Prevent admin from deactivating themselves
            if user_id == current_admin['user_id']:
                return create_admin_response(False, "Cannot deactivate your own account", None, 400)
            
            success = deactivate_user_admin(user_id, reason, current_admin['user_id'])
            
            if success:
                # Log admin activity
                log_admin_activity(current_admin['user_id'], "USER_DEACTIVATE", 
                                 f"Admin deactivated user {user_id}: {reason}")
                
                return create_admin_response(True, "User deactivated successfully")
            else:
                return create_admin_response(False, "Failed to deactivate user", None, 400)
                
        except Exception as e:
            logging.error(f"Deactivate user error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def reset_user_password(current_admin, user_id):
        """Reset user password (admin-initiated)"""
        try:
            data = request.get_json()
            
            # Generate temporary password or use provided one
            if 'temporary_password' in data:
                temp_password = data['temporary_password']
                if len(temp_password) < 8:
                    return create_admin_response(False, "Temporary password must be at least 8 characters", None, 400)
            else:
                # Generate random temporary password
                import secrets
                import string
                alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
                temp_password = ''.join(secrets.choice(alphabet) for i in range(12))
            
            # Hash the temporary password
            password_hash = hash_password(temp_password)
            
            # Reset user password
            success = reset_user_password_admin(user_id, password_hash, current_admin['user_id'])
            
            if success:
                # Send password reset email to user
                user_details = get_user_details_admin(user_id)
                if user_details and user_details['user_email']:
                    send_password_reset_email(user_details['user_email'], user_details['user_name'], temp_password)
                
                # Log admin activity (don't log the actual password)
                log_admin_activity(current_admin['user_id'], "PASSWORD_RESET", 
                                 f"Admin reset password for user {user_id}")
                
                return create_admin_response(True, "Password reset successfully. Email sent to user.", {
                    'temporary_password': temp_password  # Return for admin reference
                })
            else:
                return create_admin_response(False, "Failed to reset password", None, 400)
                
        except Exception as e:
            logging.error(f"Reset user password error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def promote_user_to_admin(current_admin, user_id):
        """Promote user to admin role"""
        try:
            data = request.get_json()
            reason = data.get('reason', 'Promoted by admin')
            
            success = promote_user_to_admin_db(user_id, current_admin['user_id'], reason)
            
            if success:
                # Log admin activity
                log_admin_activity(current_admin['user_id'], "USER_PROMOTE", 
                                 f"Admin promoted user {user_id} to admin: {reason}")
                
                return create_admin_response(True, "User promoted to admin successfully")
            else:
                return create_admin_response(False, "Failed to promote user", None, 400)
                
        except Exception as e:
            logging.error(f"Promote user error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_all_candidate_comments(current_admin):
        """Get all candidate comments across recruiters"""
        try:
            # Get query parameters
            page = request.args.get('page', 1, type=int)
            limit = request.args.get('limit', 50, type=int)
            recruiter_id = request.args.get('recruiter_id', type=int)
            candidate_id = request.args.get('candidate_id')
            
            filters = {
                'page': page,
                'limit': limit,
                'recruiter_id': recruiter_id,
                'candidate_id': candidate_id
            }
            
            comments_data = get_all_candidate_comments_admin(filters)
            
            return create_admin_response(True, "Candidate comments retrieved successfully", comments_data)
            
        except Exception as e:
            logging.error(f"Get all candidate comments error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def delete_candidate_comment(current_admin, comment_id):
        """Admin delete candidate comment"""
        try:
            data = request.get_json()
            reason = data.get('reason', 'Deleted by admin')
            
            success = delete_candidate_comment_admin(comment_id, current_admin['user_id'], reason)
            
            if success:
                # Log admin activity
                log_admin_activity(current_admin['user_id'], "COMMENT_DELETE", 
                                 f"Admin deleted comment {comment_id}: {reason}")
                
                return create_admin_response(True, "Comment deleted successfully")
            else:
                return create_admin_response(False, "Comment not found or already deleted", None, 404)
                
        except Exception as e:
            logging.error(f"Delete candidate comment error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)

class AdminTicketController:
    @staticmethod
    def get_all_tickets(current_admin, filters=None):
        """Get all tickets with filtering options - FIXED"""
        try:
            if filters is None:
                raw_params = clean_request_params()
                filters = validate_and_convert_params(raw_params)
            
            print(f"DEBUG: Ticket controller received filters: {filters}")
            
            tickets_data = get_all_tickets_admin(filters)
            
            return create_admin_response(True, "Tickets retrieved successfully", tickets_data)
            
        except Exception as e:
            logging.error(f"Get all tickets error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
        
    @staticmethod
    def get_ticket_details(current_admin, ticket_id):
        """Get detailed ticket information"""
        try:
            ticket_details = get_ticket_details_admin(ticket_id)
            
            if not ticket_details:
                return create_admin_response(False, "Ticket not found", None, 404)
            
            return create_admin_response(True, "Ticket details retrieved successfully", ticket_details)
            
        except Exception as e:
            logging.error(f"Get ticket details error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_ticket_history(current_admin, ticket_id):
        """Get ticket status change history"""
        try:
            ticket_history = get_ticket_history_admin(ticket_id)
            
            return create_admin_response(True, "Ticket history retrieved successfully", ticket_history)
            
        except Exception as e:
            logging.error(f"Get ticket history error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_overdue_tickets(current_admin):
        """Get overdue tickets across all recruiters"""
        try:
            days_overdue = request.args.get('days_overdue', 0, type=int)
            
            overdue_tickets = get_overdue_tickets_admin(days_overdue)
            
            return create_admin_response(True, "Overdue tickets retrieved successfully", overdue_tickets)
            
        except Exception as e:
            logging.error(f"Get overdue tickets error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_ticket_statistics(current_admin):
        """Get ticket statistics and trends"""
        try:
            months = request.args.get('months', 6, type=int)
            
            ticket_stats = get_ticket_statistics_admin(months)
            
            return create_admin_response(True, "Ticket statistics retrieved successfully", ticket_stats)
            
        except Exception as e:
            logging.error(f"Get ticket statistics error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def admin_update_ticket_status(current_admin, ticket_id):
        """Admin update ticket status (override capability)"""
        try:
            data = request.get_json()
            
            required_fields = ['ticket_status']
            missing_fields = validate_admin_required_fields(data, required_fields)
            if missing_fields:
                return create_admin_response(False, f"Missing required fields: {', '.join(missing_fields)}", None, 400)
            
            # Validate status
            valid_statuses = ['email_sent', 'in_progress', 'reminder_sent', 'review_received', 'closed', 'expired', 'cancelled']
            if data['ticket_status'] not in valid_statuses:
                return create_admin_response(False, f"Invalid status. Valid options: {', '.join(valid_statuses)}", None, 400)
            
            success = admin_update_ticket_status_db(
                ticket_id, 
                data['ticket_status'], 
                data.get('admin_notes'), 
                current_admin['user_id']
            )
            
            if success:
                # Log admin activity
                log_admin_activity(current_admin['user_id'], "TICKET_STATUS_UPDATE", 
                                 f"Admin updated ticket {ticket_id} status to {data['ticket_status']}")
                
                return create_admin_response(True, "Ticket status updated successfully")
            else:
                return create_admin_response(False, "Failed to update ticket status", None, 400)
                
        except Exception as e:
            logging.error(f"Admin update ticket status error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def bulk_update_ticket_status(current_admin):
        """Bulk update multiple ticket statuses"""
        try:
            data = request.get_json()
            
            required_fields = ['ticket_ids', 'ticket_status']
            missing_fields = validate_admin_required_fields(data, required_fields)
            if missing_fields:
                return create_admin_response(False, f"Missing required fields: {', '.join(missing_fields)}", None, 400)
            
            if not isinstance(data['ticket_ids'], list) or not data['ticket_ids']:
                return create_admin_response(False, "ticket_ids must be a non-empty list", None, 400)
            
            result = bulk_update_tickets_status_admin(
                data['ticket_ids'], 
                data['ticket_status'], 
                data.get('admin_notes'),
                current_admin['user_id']
            )
            
            # Log admin activity
            log_admin_activity(current_admin['user_id'], "BULK_TICKET_UPDATE", 
                             f"Admin bulk updated {result['updated_count']} tickets to {data['ticket_status']}")
            
            return create_admin_response(True, "Bulk ticket update completed", result)
            
        except Exception as e:
            logging.error(f"Bulk update ticket status error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def bulk_send_reminders(current_admin):
        """Bulk send reminders to multiple tickets"""
        try:
            data = request.get_json()
            
            ticket_ids = data.get('ticket_ids', [])
            if not isinstance(ticket_ids, list) or not ticket_ids:
                return create_admin_response(False, "ticket_ids must be a non-empty list", None, 400)
            
            result = bulk_send_reminders_admin(ticket_ids, current_admin['user_id'])
            
            # Log admin activity
            log_admin_activity(current_admin['user_id'], "BULK_REMINDERS", 
                             f"Admin sent bulk reminders for {result['sent_count']} tickets")
            
            return create_admin_response(True, "Bulk reminders sent", result)
            
        except Exception as e:
            logging.error(f"Bulk send reminders error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def bulk_expire_overdue_tickets(current_admin):
        """Bulk expire overdue tickets"""
        try:
            data = request.get_json()
            
            days_overdue = data.get('days_overdue', 30)
            
            result = bulk_expire_tickets_admin(days_overdue, current_admin['user_id'])
            
            # Log admin activity
            log_admin_activity(current_admin['user_id'], "BULK_EXPIRE_TICKETS", 
                             f"Admin expired {result['expired_count']} overdue tickets")
            
            return create_admin_response(True, "Bulk ticket expiration completed", result)
            
        except Exception as e:
            logging.error(f"Bulk expire tickets error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)

class AdminReviewController:
    @staticmethod
    def get_all_reviews(current_admin, filters=None):
        """Get all reviews with filtering and search - FIXED"""
        try:
            if filters is None:
                raw_params = clean_request_params()
                filters = validate_and_convert_params(raw_params)
            
            reviews_data = get_all_reviews_admin(filters)
            
            return create_admin_response(True, "Reviews retrieved successfully", reviews_data)
            
        except Exception as e:
            logging.error(f"Get all reviews error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
        
    @staticmethod
    def get_review_details(current_admin, review_id):
        """Get detailed review information"""
        try:
            review_details = get_review_details_admin(review_id)
            
            if not review_details:
                return create_admin_response(False, "Review not found", None, 404)
            
            return create_admin_response(True, "Review details retrieved successfully", review_details)
            
        except Exception as e:
            logging.error(f"Get review details error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_review_statistics(current_admin):
        """Get comprehensive review statistics"""
        try:
            months = request.args.get('months', 12, type=int)
            
            review_stats = get_review_statistics_admin(months)
            
            return create_admin_response(True, "Review statistics retrieved successfully", review_stats)
            
        except Exception as e:
            logging.error(f"Get review statistics error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_reviews_by_recruiter(current_admin, recruiter_id):
        """Get all reviews for a specific recruiter"""
        try:
            # Get query parameters
            page = request.args.get('page', 1, type=int)
            limit = request.args.get('limit', 50, type=int)
            months = request.args.get('months', 12, type=int)
            
            reviews_data = get_reviews_by_recruiter_admin(recruiter_id, page, limit, months)
            
            if not reviews_data:
                return create_admin_response(False, "Recruiter not found or no reviews available", None, 404)
            
            return create_admin_response(True, "Recruiter reviews retrieved successfully", reviews_data)
            
        except Exception as e:
            logging.error(f"Get reviews by recruiter error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_review_trends(current_admin):
        """Get review trends and analytics"""
        try:
            months = request.args.get('months', 12, type=int)
            group_by = request.args.get('group_by', 'month')  # month, week, day
            
            trends_data = get_review_trends_admin(months, group_by)
            
            return create_admin_response(True, "Review trends retrieved successfully", trends_data)
            
        except Exception as e:
            logging.error(f"Get review trends error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)


# class AdminIncentiveController:
    
#     @staticmethod
#     def calculate_week_number(date_obj):
#         """Calculate week number of the year"""
#         return date_obj.isocalendar()[1]
#     @staticmethod
    
#     def get_recruiter_history(current_user, recruiter_id):  # Accept recruiter_id as parameter
#         """
#         Get 6-month history for a specific recruiter
#         """
#         try:
#             months = request.args.get('months', 6, type=int)
            
#             # Calculate date range for past N months
#             end_date = datetime.now().date()
#             start_date = end_date - timedelta(days=months * 30)
            
#             connection = admin_db_manager.get_connection()
#             cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            
#             # Query to get monthly aggregated data
#             query = """
#                 SELECT 
#                     TO_CHAR(rd.review_received_date, 'Mon YYYY') as month,
#                     COUNT(rd.review_id) as review_count,
#                     AVG(rd.review_stars) as avg_rating,
#                     COUNT(rd.review_id) * 1000 as amount
#                 FROM review_details rd
#                 INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
#                 INNER JOIN users u ON rt.recruiter_id = u.user_id
#                 WHERE u.user_id = %s 
#                     AND rd.review_received_date >= %s
#                     AND rd.review_received_date <= %s
#                 GROUP BY TO_CHAR(rd.review_received_date, 'Mon YYYY'), 
#                         DATE_PART('year', rd.review_received_date),
#                         DATE_PART('month', rd.review_received_date)
#                 ORDER BY DATE_PART('year', rd.review_received_date) DESC,
#                         DATE_PART('month', rd.review_received_date) DESC
#                 LIMIT %s
#             """
            
#             cursor.execute(query, (recruiter_id, start_date, end_date, months))
#             history = cursor.fetchall()
            
#             cursor.close()
#             admin_db_manager.put_connection(connection)
            
#             # Format the response
#             formatted_history = []
#             for row in history:
#                 formatted_history.append({
#                     'month': row['month'],
#                     'review_count': row['review_count'],
#                     'avg_rating': round(float(row['avg_rating']), 2) if row['avg_rating'] else 0,
#                     'amount': row['amount']
#                 })
            
#             return create_admin_response(
#                 True,
#                 "Recruiter history retrieved successfully",
#                 {'history': formatted_history}
#             )
            
#         except Exception as e:
#             logging.error(f"Error getting recruiter history: {e}")
#             if 'connection' in locals():
#                 admin_db_manager.put_connection(connection)
#             return create_admin_response(False, "Failed to retrieve recruiter history", None, 500)   
    
#     @staticmethod
#     def get_date_range(filter_type, custom_from=None, custom_to=None):
#         """Get date range based on filter type"""
#         today = datetime.now().date()
        
#         if filter_type == '7days':
#             start_date = today - timedelta(days=7)
#             end_date = today
#         elif filter_type == '30days':
#             start_date = today - timedelta(days=30)
#             end_date = today
#         elif filter_type == '90days':
#             start_date = today - timedelta(days=90)
#             end_date = today
#         elif filter_type == 'current_quarter':
#             quarter = (today.month - 1) // 3
#             start_date = datetime(today.year, quarter * 3 + 1, 1).date()
#             if quarter == 3:
#                 end_date = datetime(today.year, 12, 31).date()
#             else:
#                 end_date = datetime(today.year, (quarter + 1) * 3 + 1, 1).date() - timedelta(days=1)
#         elif filter_type == 'custom':
#             if custom_from and custom_to:
#                 start_date = datetime.strptime(custom_from, '%Y-%m-%d').date()
#                 end_date = datetime.strptime(custom_to, '%Y-%m-%d').date()
#             else:
#                 start_date = today - timedelta(days=30)
#                 end_date = today
#         else:
#             # Default to last 30 days
#             start_date = today - timedelta(days=30)
#             end_date = today
        
#         return start_date, end_date
    
#     @staticmethod
#     def get_review_incentives(current_user):
#         """
#         Get review incentive calculations for all recruiters
#         Query params:
#         - filter_type: 7days, 30days, 90days, current_quarter, custom
#         - date_from: start date for custom range (YYYY-MM-DD)
#         - date_to: end date for custom range (YYYY-MM-DD)
#         - recruiter_id: filter by specific recruiter
#         - bu_id: filter by business unit
#         - team_id: filter by team
#         - page: pagination page number
#         - per_page: items per page (default 50)
#         """
#         try:
#             # Get filter parameters
#             filter_type = request.args.get('filter_type', '30days')
#             date_from = request.args.get('date_from')
#             date_to = request.args.get('date_to')
#             recruiter_id = request.args.get('recruiter_id', type=int)
#             bu_id = request.args.get('bu_id', type=int)
#             team_id = request.args.get('team_id', type=int)
#             page = request.args.get('page', 1, type=int)
#             per_page = request.args.get('per_page', 50, type=int)
            
#             # Get date range
#             start_date, end_date = AdminIncentiveController.get_date_range(
#                 filter_type, date_from, date_to
#             )
            
#             # Fetch data from database
#             incentive_data = get_review_incentive_data(
#                 start_date=start_date,
#                 end_date=end_date,
#                 recruiter_id=recruiter_id,
#                 bu_id=bu_id,
#                 team_id=team_id,
#                 page=page,
#                 per_page=per_page
#             )
            
#             # Process data to add week numbers and calculate totals
#             processed_data = []
#             recruiter_totals = {}
#             grand_total = 0
            
#             for record in incentive_data['records']:
#                 # Calculate week number
#                 review_date = record['review_date']
#                 if review_date:
#                     week_num = AdminIncentiveController.calculate_week_number(review_date)
#                 else:
#                     week_num = None
                
#                 # Calculate amount (₹1000 per review)
#                 amount = 1000
                
#                 # Build processed record
#                 processed_record = {
#                     'week_no': week_num,
#                     'review_date': record['review_date'].isoformat() if record['review_date'] else None,
#                     'candidate_name': f"{record['candidate_first_name']} {record['candidate_last_name']}",
#                     'candidate_id': record['candidate_id'],
#                     'recruiter_name': record['recruiter_name'],
#                     'recruiter_id': record['recruiter_id'],
#                     'employee_id': record['employee_id'],
#                     'lead_name': record['lead_recruiter'],
#                     'team_name': record['team_name'],
#                     'business_unit': record['bu_name'],
#                     'rating': record['review_stars'],
#                     'feedback': record['review_message'],
#                     'amount': amount,
#                     'ticket_number': record['ticket_number']
#                 }
                
#                 processed_data.append(processed_record)
                
#                 # Calculate recruiter totals
#                 if record['recruiter_id'] not in recruiter_totals:
#                     recruiter_totals[record['recruiter_id']] = {
#                         'recruiter_name': record['recruiter_name'],
#                         'employee_id': record['employee_id'],
#                         'team_name': record['team_name'],
#                         'total_reviews': 0,
#                         'total_amount': 0,
#                         'avg_rating': 0,
#                         'ratings_sum': 0
#                     }
                
#                 recruiter_totals[record['recruiter_id']]['total_reviews'] += 1
#                 recruiter_totals[record['recruiter_id']]['total_amount'] += amount
#                 recruiter_totals[record['recruiter_id']]['ratings_sum'] += record['review_stars'] or 0
                
#                 grand_total += amount
            
#             # Calculate average ratings
#             for recruiter_id in recruiter_totals:
#                 if recruiter_totals[recruiter_id]['total_reviews'] > 0:
#                     recruiter_totals[recruiter_id]['avg_rating'] = round(
#                         recruiter_totals[recruiter_id]['ratings_sum'] / 
#                         recruiter_totals[recruiter_id]['total_reviews'], 2
#                     )
#                 del recruiter_totals[recruiter_id]['ratings_sum']
            
#             # Get summary stats
#             summary_stats = get_incentive_dashboard_stats(
#                 start_date=start_date,
#                 end_date=end_date,
#                 bu_id=bu_id,
#                 team_id=team_id
#             )
            
#             response_data = {
#                 'date_range': {
#                     'from': start_date.isoformat(),
#                     'to': end_date.isoformat(),
#                     'filter_type': filter_type
#                 },
#                 'records': processed_data,
#                 'recruiter_summaries': list(recruiter_totals.values()),
#                 'grand_total': grand_total,
#                 'total_reviews': incentive_data['total_count'],
#                 'summary_stats': summary_stats,
#                 'pagination': {
#                     'page': page,
#                     'per_page': per_page,
#                     'total_records': incentive_data['total_count'],
#                     'total_pages': (incentive_data['total_count'] + per_page - 1) // per_page
#                 }
#             }
            
#             return create_admin_response(
#                 True, 
#                 "Review incentive data retrieved successfully", 
#                 response_data
#             )
            
#         except Exception as e:
#             logging.error(f"Error getting review incentives: {e}")
#             return create_admin_response(False, "Failed to retrieve incentive data", None, 500)
    
#     @staticmethod
#     def get_recruiter_incentive_summary(current_user):
#         """
#         Get incentive summary grouped by recruiter
#         """
#         try:
#             filter_type = request.args.get('filter_type', '30days')
#             date_from = request.args.get('date_from')
#             date_to = request.args.get('date_to')
#             bu_id = request.args.get('bu_id', type=int)
#             team_id = request.args.get('team_id', type=int)
            
#             start_date, end_date = AdminIncentiveController.get_date_range(
#                 filter_type, date_from, date_to
#             )
            
#             summary_data = get_recruiter_incentive_summary(
#                 start_date=start_date,
#                 end_date=end_date,
#                 bu_id=bu_id,
#                 team_id=team_id
#             )
            
#             return create_admin_response(
#                 True,
#                 "Recruiter incentive summary retrieved successfully",
#                 {
#                     'date_range': {
#                         'from': start_date.isoformat(),
#                         'to': end_date.isoformat()
#                     },
#                     'recruiters': summary_data
#                 }
#             )
            
#         except Exception as e:
#             logging.error(f"Error getting recruiter incentive summary: {e}")
#             return create_admin_response(False, "Failed to retrieve summary", None, 500)
    
#     @staticmethod
#     def export_incentive_report(current_user):
#         """
#         Export incentive data to CSV
#         """
#         try:
#             filter_type = request.args.get('filter_type', '30days')
#             date_from = request.args.get('date_from')
#             date_to = request.args.get('date_to')
#             recruiter_id = request.args.get('recruiter_id', type=int)
#             bu_id = request.args.get('bu_id', type=int)
#             team_id = request.args.get('team_id', type=int)
#             export_format = request.args.get('format', 'detailed')  # detailed or summary
            
#             start_date, end_date = AdminIncentiveController.get_date_range(
#                 filter_type, date_from, date_to
#             )
            
#             # Get data
#             if export_format == 'summary':
#                 data = get_recruiter_incentive_summary(
#                     start_date=start_date,
#                     end_date=end_date,
#                     bu_id=bu_id,
#                     team_id=team_id
#                 )
#                 headers = [
#                     'Employee ID', 'Recruiter Name', 'Team', 'Business Unit',
#                     'Total Reviews', 'Average Rating', 'Total Amount (INR)'
#                 ]
#             else:
#                 data_result = get_review_incentive_data(
#                     start_date=start_date,
#                     end_date=end_date,
#                     recruiter_id=recruiter_id,
#                     bu_id=bu_id,
#                     team_id=team_id,
#                     page=1,
#                     per_page=10000  # Get all records for export
#                 )
#                 data = data_result['records']
#                 headers = [
#                     'Week No', 'Date', 'Candidate Name', 'Recruiter Name', 
#                     'Employee ID', 'Lead Name', 'Team Name', 'Business Unit',
#                     'Rating', 'Feedback', 'Amount (INR)'
#                 ]
            
#             # Create CSV
#             output = io.StringIO()
#             writer = csv.writer(output)
            
#             # Write headers
#             writer.writerow(headers)
            
#             # Write data
#             if export_format == 'summary':
#                 for record in data:
#                     writer.writerow([
#                         record['employee_id'],
#                         record['recruiter_name'],
#                         record['team_name'],
#                         record['bu_name'],
#                         record['total_reviews'],
#                         record['avg_rating'],
#                         record['total_amount']
#                     ])
#             else:
#                 for record in data:
#                     week_num = AdminIncentiveController.calculate_week_number(
#                         record['review_date']
#                     ) if record['review_date'] else ''
                    
#                     writer.writerow([
#                         week_num,
#                         record['review_date'].isoformat() if record['review_date'] else '',
#                         f"{record['candidate_first_name']} {record['candidate_last_name']}",
#                         record['recruiter_name'],
#                         record['employee_id'],
#                         record['lead_recruiter'],
#                         record['team_name'],
#                         record['bu_name'],
#                         record['review_stars'],
#                         record['review_message'][:100] if record['review_message'] else '',
#                         1000
#                     ])
            
#             # Add summary row for detailed export
#             if export_format == 'detailed' and data:
#                 writer.writerow([])
#                 writer.writerow(['SUMMARY'])
#                 writer.writerow(['Total Reviews:', len(data)])
#                 writer.writerow(['Total Amount (INR):', len(data) * 1000])
            
#             # Prepare file for download
#             output.seek(0)
#             output_bytes = io.BytesIO(output.getvalue().encode())
#             output_bytes.seek(0)
            
#             filename = f"review_incentive_{export_format}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            
#             return send_file(
#                 output_bytes,
#                 mimetype='text/csv',
#                 as_attachment=True,
#                 download_name=filename
#             )
            
#         except Exception as e:
#             logging.error(f"Error exporting incentive report: {e}")
#             return create_admin_response(False, "Failed to export report", None, 500)
    
#     @staticmethod
#     def get_team_incentive_summary(current_user):
#         """Get incentive summary grouped by team"""
#         try:
#             filter_type = request.args.get('filter_type', '30days')
#             date_from = request.args.get('date_from')
#             date_to = request.args.get('date_to')
#             bu_id = request.args.get('bu_id', type=int)
            
#             start_date, end_date = AdminIncentiveController.get_date_range(
#                 filter_type, date_from, date_to
#             )
            
#             team_data = get_team_wise_incentive_summary(
#                 start_date=start_date,
#                 end_date=end_date,
#                 bu_id=bu_id
#             )
            
#             return create_admin_response(
#                 True,
#                 "Team incentive summary retrieved successfully",
#                 {
#                     'date_range': {
#                         'from': start_date.isoformat(),
#                         'to': end_date.isoformat()
#                     },
#                     'teams': team_data
#                 }
#             )
            
#         except Exception as e:
#             logging.error(f"Error getting team incentive summary: {e}")
#             return create_admin_response(False, "Failed to retrieve team summary", None, 500)


from flask import request, send_file
from datetime import datetime, timedelta
import logging
import io
import csv
import json
import psycopg2.extras

class AdminIncentiveController:
    
    @staticmethod
    def calculate_week_number(date_obj):
        """Calculate week number of the year"""
        return date_obj.isocalendar()[1]
    
    @staticmethod
    def get_date_range(filter_type, custom_from=None, custom_to=None):
        """Get date range based on filter type"""
        today = datetime.now().date()
        
        if filter_type == '7days':
            start_date = today - timedelta(days=7)
            end_date = today
        elif filter_type == '30days':
            start_date = today - timedelta(days=30)
            end_date = today
        elif filter_type == '90days':
            start_date = today - timedelta(days=90)
            end_date = today
        elif filter_type == 'current_quarter':
            quarter = (today.month - 1) // 3
            start_date = datetime(today.year, quarter * 3 + 1, 1).date()
            if quarter == 3:
                end_date = datetime(today.year, 12, 31).date()
            else:
                end_date = datetime(today.year, (quarter + 1) * 3 + 1, 1).date() - timedelta(days=1)
        elif filter_type == 'custom':
            if custom_from and custom_to:
                start_date = datetime.strptime(custom_from, '%Y-%m-%d').date()
                end_date = datetime.strptime(custom_to, '%Y-%m-%d').date()
            else:
                start_date = today - timedelta(days=30)
                end_date = today
        else:
            # Default to last 30 days
            start_date = today - timedelta(days=30)
            end_date = today
        
        return start_date, end_date
    
    @staticmethod
    def get_review_incentives(current_user):
        """
        Get review incentive calculations for all recruiters with payment status
        """
        try:
            # Get filter parameters
            filter_type = request.args.get('filter_type', '30days')
            date_from = request.args.get('date_from')
            date_to = request.args.get('date_to')
            recruiter_id = request.args.get('recruiter_id', type=int)
            bu_id = request.args.get('bu_id', type=int)
            team_id = request.args.get('team_id', type=int)
            payment_status = request.args.get('payment_status')  # New filter
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 50, type=int)
            
            # Get date range
            start_date, end_date = AdminIncentiveController.get_date_range(
                filter_type, date_from, date_to
            )
            
            # Fetch data from database with payment status
            incentive_data = get_review_incentive_data_with_payment(
                start_date=start_date,
                end_date=end_date,
                recruiter_id=recruiter_id,
                bu_id=bu_id,
                team_id=team_id,
                payment_status=payment_status,
                page=page,
                per_page=per_page
            )
            
            # Process data
            processed_data = []
            recruiter_totals = {}
            grand_total = 0
            paid_total = 0
            unpaid_total = 0
            
            for record in incentive_data['records']:
                # Calculate week number
                review_date = record['review_date']
                if review_date:
                    week_num = AdminIncentiveController.calculate_week_number(review_date)
                else:
                    week_num = None
                
                amount = 1000
                
                # Build processed record with payment status
                processed_record = {
                    'review_id': record['review_id'],
                    'week_no': week_num,
                    'review_date': record['review_date'].isoformat() if record['review_date'] else None,
                    'candidate_name': f"{record['candidate_first_name']} {record['candidate_last_name']}",
                    'candidate_id': record['candidate_id'],
                    'recruiter_name': record['recruiter_name'],
                    'recruiter_id': record['recruiter_id'],
                    'employee_id': record['employee_id'],
                    'lead_name': record['lead_recruiter'],
                    'team_name': record['team_name'],
                    'business_unit': record['bu_name'],
                    'rating': record['review_stars'],
                    'feedback': record['review_message'],
                    'amount': amount,
                    'ticket_number': record['ticket_number'],
                    'payment_status': record.get('payment_status', 'unpaid'),
                    'payment_date': record.get('payment_date'),
                    'payment_reference': record.get('payment_reference')
                }
                
                processed_data.append(processed_record)
                
                # Calculate recruiter totals with payment tracking
                if record['recruiter_id'] not in recruiter_totals:
                    recruiter_totals[record['recruiter_id']] = {
                        'recruiter_name': record['recruiter_name'],
                        'employee_id': record['employee_id'],
                        'team_name': record['team_name'],
                        'total_reviews': 0,
                        'paid_reviews': 0,
                        'unpaid_reviews': 0,
                        'total_amount': 0,
                        'paid_amount': 0,
                        'unpaid_amount': 0,
                        'avg_rating': 0,
                        'ratings_sum': 0
                    }
                
                recruiter_totals[record['recruiter_id']]['total_reviews'] += 1
                recruiter_totals[record['recruiter_id']]['total_amount'] += amount
                recruiter_totals[record['recruiter_id']]['ratings_sum'] += record['review_stars'] or 0
                
                if record.get('payment_status') == 'paid':
                    recruiter_totals[record['recruiter_id']]['paid_reviews'] += 1
                    recruiter_totals[record['recruiter_id']]['paid_amount'] += amount
                    paid_total += amount
                else:
                    recruiter_totals[record['recruiter_id']]['unpaid_reviews'] += 1
                    recruiter_totals[record['recruiter_id']]['unpaid_amount'] += amount
                    unpaid_total += amount
                
                grand_total += amount
            
            # Calculate average ratings
            for recruiter_id in recruiter_totals:
                if recruiter_totals[recruiter_id]['total_reviews'] > 0:
                    recruiter_totals[recruiter_id]['avg_rating'] = round(
                        recruiter_totals[recruiter_id]['ratings_sum'] / 
                        recruiter_totals[recruiter_id]['total_reviews'], 2
                    )
                del recruiter_totals[recruiter_id]['ratings_sum']
            
            # Get summary stats with payment status
            summary_stats = get_incentive_dashboard_stats_with_payment(
                start_date=start_date,
                end_date=end_date,
                bu_id=bu_id,
                team_id=team_id
            )
            
            response_data = {
                'date_range': {
                    'from': start_date.isoformat(),
                    'to': end_date.isoformat(),
                    'filter_type': filter_type
                },
                'records': processed_data,
                'recruiter_summaries': list(recruiter_totals.values()),
                'grand_total': grand_total,
                'paid_amount': paid_total,
                'unpaid_amount': unpaid_total,
                'total_reviews': incentive_data['total_count'],
                'summary_stats': summary_stats,
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total_records': incentive_data['total_count'],
                    'total_pages': (incentive_data['total_count'] + per_page - 1) // per_page
                }
            }
            
            return create_admin_response(
                True, 
                "Review incentive data retrieved successfully", 
                response_data
            )
            
        except Exception as e:
            logging.error(f"Error getting review incentives: {e}")
            return create_admin_response(False, "Failed to retrieve incentive data", None, 500)
    
    @staticmethod
    def update_payment_status(current_user):
        """Update payment status for multiple reviews"""
        try:
            data = request.get_json()
            review_ids = data.get('review_ids', [])
            payment_status = data.get('payment_status', 'unpaid')
            payment_date = data.get('payment_date')
            payment_notes = data.get('payment_notes', '')
            payment_reference = data.get('payment_reference', '')
            
            if not review_ids:
                return create_admin_response(False, "No review IDs provided", None, 400)
            
            if payment_status not in ['paid', 'unpaid', 'pending', 'cancelled']:
                return create_admin_response(False, "Invalid payment status", None, 400)
            
            # Update payment status in database
            updated_count = update_payment_status_bulk(
                review_ids=review_ids,
                payment_status=payment_status,
                payment_date=payment_date,
                payment_reference=payment_reference,
                payment_notes=payment_notes,
                updated_by=current_user['user_id']
            )
            
            # Create audit log entries
            create_payment_audit_log(
                review_ids=review_ids,
                new_status=payment_status,
                changed_by=current_user['user_id'],
                change_notes=payment_notes,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent', '')
            )
            
            return create_admin_response(
                True,
                f"Successfully updated payment status for {updated_count} reviews",
                {'updated_count': updated_count}
            )
            
        except Exception as e:
            logging.error(f"Error updating payment status: {e}")
            return create_admin_response(False, "Failed to update payment status", None, 500)
    
    @staticmethod
    def mark_reviews_as_paid(current_user):
        """Mark specific reviews as paid"""
        try:
            data = request.get_json()
            review_ids = data.get('review_ids', [])
            payment_date = data.get('payment_date', datetime.now().isoformat())
            payment_reference = data.get('payment_reference', '')
            payment_notes = data.get('payment_notes', 'Marked as paid by admin')
            payment_method = data.get('payment_method', 'bank_transfer')
            
            if not review_ids:
                return create_admin_response(False, "No review IDs provided", None, 400)
            
            # Update payment records
            updated_count = mark_reviews_paid(
                review_ids=review_ids,
                payment_date=payment_date,
                payment_reference=payment_reference,
                payment_notes=payment_notes,
                payment_method=payment_method,
                paid_by=current_user['user_id']
            )
            
            return create_admin_response(
                True,
                f"Successfully marked {updated_count} reviews as paid",
                {'updated_count': updated_count}
            )
            
        except Exception as e:
            logging.error(f"Error marking reviews as paid: {e}")
            return create_admin_response(False, "Failed to mark reviews as paid", None, 500)
    
    @staticmethod
    def mark_reviews_as_unpaid(current_user):
        """Mark specific reviews as unpaid"""
        try:
            data = request.get_json()
            review_ids = data.get('review_ids', [])
            reason = data.get('reason', 'Marked as unpaid by admin')
            
            if not review_ids:
                return create_admin_response(False, "No review IDs provided", None, 400)
            
            # Update payment records
            updated_count = mark_reviews_unpaid(
                review_ids=review_ids,
                reason=reason,
                updated_by=current_user['user_id']
            )
            
            return create_admin_response(
                True,
                f"Successfully marked {updated_count} reviews as unpaid",
                {'updated_count': updated_count}
            )
            
        except Exception as e:
            logging.error(f"Error marking reviews as unpaid: {e}")
            return create_admin_response(False, "Failed to mark reviews as unpaid", None, 500)
    
    @staticmethod
    def get_recruiter_history(current_user, recruiter_id):
        """Get 6-month history for a specific recruiter with payment tracking"""
        try:
            months = request.args.get('months', 6, type=int)
            
            # Calculate date range
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=months * 30)
            
            connection = admin_db_manager.get_connection()
            cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            
            # Query with payment status
            query = """
                SELECT 
                    TO_CHAR(rd.review_received_date, 'Mon YYYY') as month,
                    COUNT(rd.review_id) as review_count,
                    COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN 1 END) as paid_reviews,
                    AVG(rd.review_stars) as avg_rating,
                    COUNT(rd.review_id) * 1000 as amount,
                    SUM(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN 1000 ELSE 0 END) as paid_amount
                FROM review_details rd
                INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
                INNER JOIN users u ON rt.recruiter_id = u.user_id
                LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
                WHERE u.user_id = %s 
                    AND rd.review_received_date >= %s
                    AND rd.review_received_date <= %s
                GROUP BY TO_CHAR(rd.review_received_date, 'Mon YYYY'), 
                        DATE_PART('year', rd.review_received_date),
                        DATE_PART('month', rd.review_received_date)
                ORDER BY DATE_PART('year', rd.review_received_date) DESC,
                        DATE_PART('month', rd.review_received_date) DESC
                LIMIT %s
            """
            
            cursor.execute(query, (recruiter_id, start_date, end_date, months))
            history = cursor.fetchall()
            
            cursor.close()
            admin_db_manager.put_connection(connection)
            
            # Format the response
            formatted_history = []
            for row in history:
                formatted_history.append({
                    'month': row['month'],
                    'review_count': row['review_count'],
                    'paid_reviews': row['paid_reviews'],
                    'unpaid_reviews': row['review_count'] - row['paid_reviews'],
                    'avg_rating': round(float(row['avg_rating']), 2) if row['avg_rating'] else 0,
                    'amount': row['amount'],
                    'paid_amount': row['paid_amount'],
                    'unpaid_amount': row['amount'] - row['paid_amount']
                })
            
            return create_admin_response(
                True,
                "Recruiter history retrieved successfully",
                {'history': formatted_history}
            )
            
        except Exception as e:
            logging.error(f"Error getting recruiter history: {e}")
            if 'connection' in locals():
                admin_db_manager.put_connection(connection)
            return create_admin_response(False, "Failed to retrieve recruiter history", None, 500)
    
    @staticmethod
    def get_recruiter_incentive_summary(current_user):
        """Get incentive summary grouped by recruiter with payment status"""
        try:
            filter_type = request.args.get('filter_type', '30days')
            date_from = request.args.get('date_from')
            date_to = request.args.get('date_to')
            bu_id = request.args.get('bu_id', type=int)
            team_id = request.args.get('team_id', type=int)
            payment_status = request.args.get('payment_status')
            
            start_date, end_date = AdminIncentiveController.get_date_range(
                filter_type, date_from, date_to
            )
            
            summary_data = get_recruiter_incentive_summary_with_payment(
                start_date=start_date,
                end_date=end_date,
                bu_id=bu_id,
                team_id=team_id,
                payment_status=payment_status
            )
            
            return create_admin_response(
                True,
                "Recruiter incentive summary retrieved successfully",
                {
                    'date_range': {
                        'from': start_date.isoformat(),
                        'to': end_date.isoformat()
                    },
                    'recruiters': summary_data
                }
            )
            
        except Exception as e:
            logging.error(f"Error getting recruiter incentive summary: {e}")
            return create_admin_response(False, "Failed to retrieve summary", None, 500)
    
    @staticmethod
    def get_team_incentive_summary(current_user):
        """Get incentive summary grouped by team with payment status"""
        try:
            filter_type = request.args.get('filter_type', '30days')
            date_from = request.args.get('date_from')
            date_to = request.args.get('date_to')
            bu_id = request.args.get('bu_id', type=int)
            
            start_date, end_date = AdminIncentiveController.get_date_range(
                filter_type, date_from, date_to
            )
            
            team_data = get_team_wise_incentive_summary_with_payment(
                start_date=start_date,
                end_date=end_date,
                bu_id=bu_id
            )
            
            return create_admin_response(
                True,
                "Team incentive summary retrieved successfully",
                {
                    'date_range': {
                        'from': start_date.isoformat(),
                        'to': end_date.isoformat()
                    },
                    'teams': team_data
                }
            )
            
        except Exception as e:
            logging.error(f"Error getting team incentive summary: {e}")
            return create_admin_response(False, "Failed to retrieve team summary", None, 500)
    
    @staticmethod
    def export_incentive_report(current_user):
        """Export incentive data to CSV with payment status"""
        try:
            filter_type = request.args.get('filter_type', '30days')
            date_from = request.args.get('date_from')
            date_to = request.args.get('date_to')
            recruiter_id = request.args.get('recruiter_id', type=int)
            bu_id = request.args.get('bu_id', type=int)
            team_id = request.args.get('team_id', type=int)
            payment_status = request.args.get('payment_status')
            export_format = request.args.get('format', 'detailed')
            include_payment_status = request.args.get('include_payment_status', 'true').lower() == 'true'
            
            start_date, end_date = AdminIncentiveController.get_date_range(
                filter_type, date_from, date_to
            )
            
            # Get data
            if export_format == 'summary':
                data = get_recruiter_incentive_summary_with_payment(
                    start_date=start_date,
                    end_date=end_date,
                    bu_id=bu_id,
                    team_id=team_id,
                    payment_status=payment_status
                )
                headers = [
                    'Employee ID', 'Recruiter Name', 'Team', 'Business Unit',
                    'Total Reviews', 'Paid Reviews', 'Unpaid Reviews',
                    'Average Rating', 'Total Amount (INR)', 
                    'Paid Amount (INR)', 'Unpaid Amount (INR)'
                ]
            else:
                data_result = get_review_incentive_data_with_payment(
                    start_date=start_date,
                    end_date=end_date,
                    recruiter_id=recruiter_id,
                    bu_id=bu_id,
                    team_id=team_id,
                    payment_status=payment_status,
                    page=1,
                    per_page=100000
                )
                data = data_result['records']
                headers = [
                    'Week No', 'Date', 'Candidate Name', 'Recruiter Name', 
                    'Employee ID', 'Lead Name', 'Team Name', 'Business Unit',
                    'Rating', 'Feedback', 'Amount (INR)', 'Payment Status',
                    'Payment Date', 'Payment Reference'
                ]
            
            # Create CSV
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write headers
            writer.writerow(headers)
            
            # Write data
            if export_format == 'summary':
                for record in data:
                    writer.writerow([
                        record['employee_id'],
                        record['recruiter_name'],
                        record['team_name'],
                        record['bu_name'],
                        record['total_reviews'],
                        record.get('paid_reviews', 0),
                        record.get('unpaid_reviews', 0),
                        record['avg_rating'],
                        record['total_amount'],
                        record.get('paid_amount', 0),
                        record.get('unpaid_amount', 0)
                    ])
            else:
                for record in data:
                    week_num = AdminIncentiveController.calculate_week_number(
                        record['review_date']
                    ) if record['review_date'] else ''
                    
                    writer.writerow([
                        week_num,
                        record['review_date'].isoformat() if record['review_date'] else '',
                        f"{record['candidate_first_name']} {record['candidate_last_name']}",
                        record['recruiter_name'],
                        record['employee_id'],
                        record['lead_recruiter'],
                        record['team_name'],
                        record['bu_name'],
                        record['review_stars'],
                        record['review_message'][:100] if record['review_message'] else '',
                        1000,
                        record.get('payment_status', 'unpaid'),
                        record.get('payment_date', ''),
                        record.get('payment_reference', '')
                    ])
            
            # Add summary
            if export_format == 'detailed' and data:
                writer.writerow([])
                writer.writerow(['SUMMARY'])
                total_reviews = len(data)
                paid_reviews = len([r for r in data if r.get('payment_status') == 'paid'])
                unpaid_reviews = total_reviews - paid_reviews
                writer.writerow(['Total Reviews:', total_reviews])
                writer.writerow(['Paid Reviews:', paid_reviews])
                writer.writerow(['Unpaid Reviews:', unpaid_reviews])
                writer.writerow(['Total Amount (INR):', total_reviews * 1000])
                writer.writerow(['Paid Amount (INR):', paid_reviews * 1000])
                writer.writerow(['Unpaid Amount (INR):', unpaid_reviews * 1000])
            
            # Prepare file for download
            output.seek(0)
            output_bytes = io.BytesIO(output.getvalue().encode())
            output_bytes.seek(0)
            
            filename = f"review_incentive_{export_format}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            
            return send_file(
                output_bytes,
                mimetype='text/csv',
                as_attachment=True,
                download_name=filename
            )
            
        except Exception as e:
            logging.error(f"Error exporting incentive report: {e}")
            return create_admin_response(False, "Failed to export report", None, 500)
    
    @staticmethod
    def process_batch_payment(current_user):
        """Process batch payment for multiple recruiters"""
        try:
            data = request.get_json()
            recruiter_ids = data.get('recruiter_ids', [])
            payment_date = data.get('payment_date', datetime.now().isoformat())
            payment_method = data.get('payment_method', 'bank_transfer')
            batch_reference = data.get('batch_reference', f"BATCH_{datetime.now().strftime('%Y%m%d%H%M%S')}")
            bank_reference = data.get('bank_reference', '')
            notes = data.get('notes', '')
            
            if not recruiter_ids:
                return create_admin_response(False, "No recruiter IDs provided", None, 400)
            
            # Process batch payment
            batch_result = process_batch_payment_transaction(
                recruiter_ids=recruiter_ids,
                payment_date=payment_date,
                payment_method=payment_method,
                batch_reference=batch_reference,
                bank_reference=bank_reference,
                notes=notes,
                created_by=current_user['user_id']
            )
            
            return create_admin_response(
                True,
                f"Batch payment processed successfully",
                batch_result
            )
            
        except Exception as e:
            logging.error(f"Error processing batch payment: {e}")
            return create_admin_response(False, "Failed to process batch payment", None, 500)
    
    @staticmethod
    def get_payment_statistics(current_user):
        """Get payment statistics"""
        try:
            filter_type = request.args.get('filter_type', '30days')
            date_from = request.args.get('date_from')
            date_to = request.args.get('date_to')
            
            start_date, end_date = AdminIncentiveController.get_date_range(
                filter_type, date_from, date_to
            )
            
            stats = get_payment_statistics(start_date, end_date)
            
            return create_admin_response(
                True,
                "Payment statistics retrieved successfully",
                stats
            )
            
        except Exception as e:
            logging.error(f"Error getting payment statistics: {e}")
            return create_admin_response(False, "Failed to retrieve payment statistics", None, 500)
    
    @staticmethod
    def get_payment_audit_log(current_user):
        """Get payment audit log"""
        try:
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 50, type=int)
            recruiter_id = request.args.get('recruiter_id', type=int)
            review_id = request.args.get('review_id', type=int)
            
            audit_log = get_payment_audit_log_data(
                page=page,
                per_page=per_page,
                recruiter_id=recruiter_id,
                review_id=review_id
            )
            
            return create_admin_response(
                True,
                "Payment audit log retrieved successfully",
                audit_log
            )
            
        except Exception as e:
            logging.error(f"Error getting payment audit log: {e}")
            return create_admin_response(False, "Failed to retrieve audit log", None, 500)


class AdminExportController:
    @staticmethod
    def export_all_recruiters_data(current_admin):
        """Export all recruiters performance data to CSV"""
        try:
            # Get query parameters for filtering
            filter_period = request.args.get('filter_period', '30')  # days, 7, 30, 90, 365, all
            format_type = request.args.get('format', 'csv')  # csv, json
            include_inactive = request.args.get('include_inactive', False, type=bool)
            
            # Get export data
            export_data = get_export_all_recruiters_data(filter_period, include_inactive)
            
            if format_type == 'json':
                # Log admin activity
                log_admin_activity(current_admin['user_id'], "EXPORT_ALL_RECRUITERS_JSON", 
                                 f"Admin exported all recruiters data (JSON) - {filter_period} days")
                
                return create_admin_response(True, "Export data retrieved successfully", export_data)
            
            # Generate CSV
            output = io.StringIO()
            if export_data['recruiters']:
                fieldnames = [
                    'Date', 'Recruiter Name', 'Email ID', 'Employee ID', 'Business Unit', 
                    'Business Function', 'Candidate Name', 'Candidate Work Details', 
                    'Review Received', 'Stars', 'Google Review Live Link', 
                    'Review Requested Date', 'Review Received Date', 'Client Name',
                    'Job Title', 'Start Date', 'Total Reviews', 'Average Rating'
                ]
                
                writer = csv.DictWriter(output, fieldnames=fieldnames)
                writer.writeheader()
                
                for recruiter in export_data['recruiters']:
                    for review in recruiter.get('reviews', [{}]):  # Handle recruiters with no reviews
                        writer.writerow({
                            'Date': review.get('review_received_date', ''),
                            'Recruiter Name': recruiter['user_name'],
                            'Email ID': recruiter['user_email'],
                            'Employee ID': recruiter['employee_id'],
                            'Business Unit': recruiter['bu_name'],
                            'Business Function': recruiter['bf_name'],
                            'Candidate Name': review.get('candidate_name', ''),
                            'Candidate Work Details': f"{review.get('job_title', '')} at {review.get('client_name', '')}",
                            'Review Received': 'Yes' if review.get('review_message') else 'No',
                            'Stars': review.get('review_stars', ''),
                            'Google Review Live Link': review.get('review_url', ''),
                            'Review Requested Date': review.get('review_request_date', ''),
                            'Review Received Date': review.get('review_received_date', ''),
                            'Client Name': review.get('client_name', ''),
                            'Job Title': review.get('job_title', ''),
                            'Start Date': review.get('start_date', ''),
                            'Total Reviews': recruiter['total_reviews'],
                            'Average Rating': recruiter['average_rating']
                        })
            
            # Log admin activity
            log_admin_activity(current_admin['user_id'], "EXPORT_ALL_RECRUITERS_CSV", 
                             f"Admin exported all recruiters data (CSV) - {filter_period} days")
            
            # Prepare response
            filename = format_export_filename("all_recruiters_data", filter_period)
            csv_content = output.getvalue()
            output.close()
            
            response = create_admin_response(True, "CSV export generated successfully", {
                'filename': filename,
                'content': csv_content,
                'record_count': len(export_data['recruiters']),
                'generated_at': datetime.now().isoformat()
            })
            
            return response
            
        except Exception as e:
            logging.error(f"Export all recruiters data error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def export_single_recruiter_data(current_admin, recruiter_id):
        """Export single recruiter performance data to CSV"""
        try:
            # Get query parameters
            filter_period = request.args.get('filter_period', '30')
            format_type = request.args.get('format', 'csv')
            
            # Get export data
            export_data = get_export_single_recruiter_data(recruiter_id, filter_period)
            
            if not export_data or not export_data.get('recruiter'):
                return create_admin_response(False, "Recruiter not found or no data available", None, 404)
            
            if format_type == 'json':
                # Log admin activity
                log_admin_activity(current_admin['user_id'], "EXPORT_SINGLE_RECRUITER_JSON", 
                                 f"Admin exported recruiter {recruiter_id} data (JSON) - {filter_period} days")
                
                return create_admin_response(True, "Export data retrieved successfully", export_data)
            
            # Generate CSV
            output = io.StringIO()
            recruiter = export_data['recruiter']
            
            fieldnames = [
                'Date', 'Recruiter Name', 'Email ID', 'Employee ID', 'Business Unit', 
                'Business Function', 'Candidate Name', 'Candidate Work Details', 
                'Review Received', 'Stars', 'Google Review Live Link', 
                'Review Requested Date', 'Review Received Date', 'Client Name',
                'Job Title', 'Start Date', 'Review Message'
            ]
            
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            
            for review in recruiter.get('reviews', []):
                writer.writerow({
                    'Date': review.get('review_received_date', ''),
                    'Recruiter Name': recruiter['user_name'],
                    'Email ID': recruiter['user_email'],
                    'Employee ID': recruiter['employee_id'],
                    'Business Unit': recruiter['bu_name'],
                    'Business Function': recruiter['bf_name'],
                    'Candidate Name': review.get('candidate_name', ''),
                    'Candidate Work Details': f"{review.get('job_title', '')} at {review.get('client_name', '')}",
                    'Review Received': 'Yes' if review.get('review_message') else 'No',
                    'Stars': review.get('review_stars', ''),
                    'Google Review Live Link': review.get('review_url', ''),
                    'Review Requested Date': review.get('review_request_date', ''),
                    'Review Received Date': review.get('review_received_date', ''),
                    'Client Name': review.get('client_name', ''),
                    'Job Title': review.get('job_title', ''),
                    'Start Date': review.get('start_date', ''),
                    'Review Message': review.get('review_message', '')
                })
            
            # Log admin activity
            log_admin_activity(current_admin['user_id'], "EXPORT_SINGLE_RECRUITER_CSV", 
                             f"Admin exported recruiter {recruiter_id} data (CSV) - {filter_period} days")
            
            # Prepare response
            filename = format_export_filename(f"recruiter_{recruiter['employee_id']}_data", filter_period)
            csv_content = output.getvalue()
            output.close()
            
            return create_admin_response(True, "CSV export generated successfully", {
                'filename': filename,
                'content': csv_content,
                'record_count': len(recruiter.get('reviews', [])),
                'recruiter_name': recruiter['user_name'],
                'generated_at': datetime.now().isoformat()
            })
            
        except Exception as e:
            logging.error(f"Export single recruiter data error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def export_reviews_data(current_admin):
        """Export reviews data to CSV"""
        try:
            # Get query parameters
            filter_period = request.args.get('filter_period', '30')
            stars_filter = request.args.get('stars_filter', type=int)
            recruiter_id = request.args.get('recruiter_id', type=int)
            format_type = request.args.get('format', 'csv')
            
            export_data = get_export_reviews_data(filter_period, stars_filter, recruiter_id)
            
            if format_type == 'json':
                return create_admin_response(True, "Export data retrieved successfully", export_data)
            
            # Generate CSV
            output = io.StringIO()
            if export_data['reviews']:
                fieldnames = [
                    'Review ID', 'Ticket Number', 'Candidate Name', 'Recruiter Name', 
                    'Client Name', 'Review Stars', 'Review Message', 'Review Platform',
                    'Review URL', 'Review Received Date', 'Review Request Date',
                    'Job Title', 'Start Date', 'Business Unit', 'Geo Location'
                ]
                
                writer = csv.DictWriter(output, fieldnames=fieldnames)
                writer.writeheader()
                
                for review in export_data['reviews']:
                    writer.writerow({
                        'Review ID': review['review_id'],
                        'Ticket Number': review['ticket_number'],
                        'Candidate Name': review['candidate_name'],
                        'Recruiter Name': review['recruiter_name'],
                        'Client Name': review['client_name'],
                        'Review Stars': review['review_stars'],
                        'Review Message': review['review_message'],
                        'Review Platform': review['review_platform'],
                        'Review URL': review['review_url'],
                        'Review Received Date': review['review_received_date'],
                        'Review Request Date': review['review_request_date'],
                        'Job Title': review['job_title'],
                        'Start Date': review['start_date'],
                        'Business Unit': review['bu_name'],
                        'Geo Location': review['geo_name']
                    })
            
            # Log admin activity
            log_admin_activity(current_admin['user_id'], "EXPORT_REVIEWS_CSV", 
                             f"Admin exported reviews data (CSV) - {filter_period} days")
            
            filename = format_export_filename("reviews_data", filter_period)
            csv_content = output.getvalue()
            output.close()
            
            return create_admin_response(True, "CSV export generated successfully", {
                'filename': filename,
                'content': csv_content,
                'record_count': len(export_data['reviews']),
                'generated_at': datetime.now().isoformat()
            })
            
        except Exception as e:
            logging.error(f"Export reviews data error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def export_tickets_data(current_admin):
        """Export tickets data to CSV"""
        try:
            filter_period = request.args.get('filter_period', '30')
            status_filter = request.args.get('status_filter')
            recruiter_id = request.args.get('recruiter_id', type=int)
            format_type = request.args.get('format', 'csv')
            
            export_data = get_export_tickets_data(filter_period, status_filter, recruiter_id)
            
            if format_type == 'json':
                return create_admin_response(True, "Export data retrieved successfully", export_data)
            
            # Generate CSV
            output = io.StringIO()
            if export_data['tickets']:
                fieldnames = [
                    'Ticket ID', 'Ticket Number', 'Candidate Name', 'Recruiter Name', 
                    'Client Name', 'Status', 'Priority', 'Review Request Date', 
                    'Review Due Date', 'Email Sent Date', 'Last Reminder Date',
                    'Reminder Count', 'Job Title', 'Start Date', 'Notes'
                ]
                
                writer = csv.DictWriter(output, fieldnames=fieldnames)
                writer.writeheader()
                
                for ticket in export_data['tickets']:
                    writer.writerow({
                        'Ticket ID': ticket['ticket_id'],
                        'Ticket Number': ticket['ticket_number'],
                        'Candidate Name': ticket['candidate_name'],
                        'Recruiter Name': ticket['recruiter_name'],
                        'Client Name': ticket['client_name'],
                        'Status': ticket['ticket_status'],
                        'Priority': ticket['priority'],
                        'Review Request Date': ticket['review_request_date'],
                        'Review Due Date': ticket['review_due_date'],
                        'Email Sent Date': ticket['email_sent_at'],
                        'Last Reminder Date': ticket['last_reminder_sent_at'],
                        'Reminder Count': ticket['reminder_sent_count'],
                        'Job Title': ticket['job_title'],
                        'Start Date': ticket['start_date'],
                        'Notes': ticket['notes']
                    })
            
            log_admin_activity(current_admin['user_id'], "EXPORT_TICKETS_CSV", 
                             f"Admin exported tickets data (CSV) - {filter_period} days")
            
            filename = format_export_filename("tickets_data", filter_period)
            csv_content = output.getvalue()
            output.close()
            
            return create_admin_response(True, "CSV export generated successfully", {
                'filename': filename,
                'content': csv_content,
                'record_count': len(export_data['tickets']),
                'generated_at': datetime.now().isoformat()
            })
            
        except Exception as e:
            logging.error(f"Export tickets data error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def export_user_activity(current_admin, user_id):
        """Export user activity logs to CSV"""
        try:
            filter_period = request.args.get('filter_period', '30')
            activity_type = request.args.get('activity_type')
            format_type = request.args.get('format', 'csv')
            
            export_data = get_export_user_activity_data(user_id, filter_period, activity_type)
            
            if not export_data or not export_data.get('user'):
                return create_admin_response(False, "User not found", None, 404)
            
            if format_type == 'json':
                return create_admin_response(True, "Export data retrieved successfully", export_data)
            
            # Generate CSV
            output = io.StringIO()
            if export_data['activities']:
                fieldnames = [
                    'Date', 'Time', 'Activity Type', 'Description', 'IP Address', 
                    'User Agent', 'Additional Data', 'User Name', 'Employee ID'
                ]
                
                writer = csv.DictWriter(output, fieldnames=fieldnames)
                writer.writeheader()
                
                for activity in export_data['activities']:
                    created_at = datetime.fromisoformat(activity['created_at'].replace('Z', '+00:00'))
                    writer.writerow({
                        'Date': created_at.strftime('%Y-%m-%d'),
                        'Time': created_at.strftime('%H:%M:%S'),
                        'Activity Type': activity['activity_type'],
                        'Description': activity['activity_description'],
                        'IP Address': activity['ip_address'],
                        'User Agent': activity['user_agent'],
                        'Additional Data': activity['additional_data'],
                        'User Name': export_data['user']['user_name'],
                        'Employee ID': export_data['user']['employee_id']
                    })
            
            log_admin_activity(current_admin['user_id'], "EXPORT_USER_ACTIVITY_CSV", 
                             f"Admin exported user {user_id} activity data (CSV) - {filter_period} days")
            
            filename = format_export_filename(f"user_{export_data['user']['employee_id']}_activity", filter_period)
            csv_content = output.getvalue()
            output.close()
            
            return create_admin_response(True, "CSV export generated successfully", {
                'filename': filename,
                'content': csv_content,
                'record_count': len(export_data['activities']),
                'user_name': export_data['user']['user_name'],
                'generated_at': datetime.now().isoformat()
            })
            
        except Exception as e:
            logging.error(f"Export user activity error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_performance_summary_report(current_admin):
        """Get performance summary report"""
        try:
            months = request.args.get('months', 3, type=int)
            
            # Get comprehensive performance data
            from adminDatabase import get_performance_summary_report_data
            report_data = get_performance_summary_report_data(months)
            
            return create_admin_response(True, "Performance summary report generated", report_data)
            
        except Exception as e:
            logging.error(f"Get performance summary report error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_monthly_summary_report(current_admin):
        """Get monthly summary report"""
        try:
            year = request.args.get('year', datetime.now().year, type=int)
            month = request.args.get('month', datetime.now().month, type=int)
            
            from adminDatabase import get_monthly_summary_report_data
            report_data = get_monthly_summary_report_data(year, month)
            
            return create_admin_response(True, "Monthly summary report generated", report_data)
            
        except Exception as e:
            logging.error(f"Get monthly summary report error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def generate_custom_report(current_admin):
        """Generate custom report based on filters"""
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = ['report_type', 'filters']
            missing_fields = validate_admin_required_fields(data, required_fields)
            if missing_fields:
                return create_admin_response(False, f"Missing required fields: {', '.join(missing_fields)}", None, 400)
            
            from adminDatabase import generate_custom_report_data
            report_data = generate_custom_report_data(data['report_type'], data['filters'])
            
            # Log admin activity
            log_admin_activity(current_admin['user_id'], "CUSTOM_REPORT", 
                             f"Admin generated custom report: {data['report_type']}")
            
            return create_admin_response(True, "Custom report generated successfully", report_data)
            
        except Exception as e:
            logging.error(f"Generate custom report error: {e}")
            return create_admin_response(False, "Internal server error", None, 500)