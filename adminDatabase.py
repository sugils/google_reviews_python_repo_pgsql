import psycopg2
import psycopg2.extras
from psycopg2 import pool
import os
from datetime import datetime, timedelta, date
import logging
import time
import json
import base64
import traceback
class AdminDatabaseManager:
    def __init__(self):
        self.connection_pool = None
        self.max_retries = 3
        self.init_connection_pool()
    
    def init_connection_pool(self):
        for attempt in range(self.max_retries):
            try:
                self.connection_pool = psycopg2.pool.SimpleConnectionPool(
                    1, 20,
                    host=os.getenv('DB_HOST', 'aws-1-us-east-2.pooler.supabase.com'),
                    database=os.getenv('DB_NAME', 'postgres'),
                    user=os.getenv('DB_USER', 'postgres.kloixkwqgzawtsscqsic '),
                    password=os.getenv('DB_PASSWORD', 'Vdart@123'),
                    port=os.getenv('DB_PORT', '6543')
                    connect_timeout=10,
                    keepalives_idle=600,
                    keepalives_interval=30,
                    keepalives_count=3
                )
                logging.info("Admin database connection pool created successfully")
                return
            except Exception as e:
                logging.error(f"Attempt {attempt + 1} failed to create connection pool: {e}")
                if attempt == self.max_retries - 1:
                    raise e
                time.sleep(2)  # Wait before retry
    
    def get_connection(self):
        try:
            if not self.connection_pool:
                self.init_connection_pool()
            return self.connection_pool.getconn()
        except Exception as e:
            logging.error(f"Error getting connection: {e}")
            # Try to reinitialize pool
            self.init_connection_pool()
            return self.connection_pool.getconn()
    
    def put_connection(self, connection):
        try:
            if connection and self.connection_pool:
                self.connection_pool.putconn(connection)
        except Exception as e:
            logging.error(f"Error returning connection: {e}")
    def close_all_connections(self):
        self.connection_pool.closeall()

# Initialize admin database manager
admin_db_manager = AdminDatabaseManager()

# ===============================================
# ADMIN AUTHENTICATION FUNCTIONS
# ===============================================

def get_admin_user_by_email(user_email):
    """Get admin user by email address"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT u.*, g.geo_name, g.geo_code, bu.bu_name, bf.bf_name, t.team_name
            FROM users u
            LEFT JOIN geo_locations g ON u.geo_id = g.geo_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            WHERE u.user_email = %s AND u.is_active = true AND u.role = 'admin'
        """
        cursor.execute(query, (user_email,))
        user = cursor.fetchone()
        return dict(user) if user else None
    except Exception as e:
        logging.error(f"Error getting admin user by email: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

# ===============================================
# ADMIN REVIEW MANAGEMENT FUNCTIONS
# ===============================================

# def get_all_reviews_admin(filters):
#     """Get all reviews with admin filtering and search capabilities"""
#     connection = admin_db_manager.get_connection()
#     try:
#         cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
#         base_query = """
#             SELECT rd.*, rt.ticket_number, rt.review_request_date,
#                    p.cfirstname, p.clastname, p.job_title, p.start_date,
#                    u.user_name as recruiter_name, u.employee_id as recruiter_employee_id,
#                    c.client_name, g.geo_name, bu.bu_name
#             FROM review_details rd
#             JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
#             JOIN paperworkdetails p ON rt.candidate_id = p.id
#             JOIN users u ON rt.recruiter_id = u.user_id
#             LEFT JOIN clients c ON p.client_id = c.client_id
#             LEFT JOIN geo_locations g ON rt.geo_id = g.geo_id
#             LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
#             WHERE rt.is_active = true
#         """
        
#         params = []
#         conditions = []
        
#         # Apply filters
#         if filters.get('recruiter_id'):
#             conditions.append("rt.recruiter_id = %s")
#             params.append(filters['recruiter_id'])
        
#         if filters.get('stars'):
#             conditions.append("rd.review_stars = %s")
#             params.append(filters['stars'])
        
#         if filters.get('date_from'):
#             conditions.append("rd.created_at >= %s")
#             params.append(filters['date_from'])
        
#         if filters.get('date_to'):
#             conditions.append("rd.created_at <= %s")
#             params.append(filters['date_to'])
        
#         if filters.get('search'):
#             conditions.append("(p.cfirstname ILIKE %s OR p.clastname ILIKE %s OR u.user_name ILIKE %s OR c.client_name ILIKE %s)")
#             search_term = f"%{filters['search']}%"
#             params.extend([search_term, search_term, search_term, search_term])
        
#         # Add conditions to query
#         if conditions:
#             base_query += " AND " + " AND ".join(conditions)
        
#         # Count total records
#         count_query = f"SELECT COUNT(*) FROM review_details rd JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id WHERE rt.is_active = true"
#         if conditions:
#             count_query += " AND " + " AND ".join(conditions)
        
#         cursor.execute(count_query, params)
#         total_count = cursor.fetchone()[0]
        
#         # Add sorting and pagination
#         base_query += " ORDER BY rd.created_at DESC"
        
#         limit = filters.get('limit', 50)
#         offset = (filters.get('page', 1) - 1) * limit
#         base_query += f" LIMIT {limit} OFFSET {offset}"
        
#         cursor.execute(base_query, params)
#         reviews = cursor.fetchall()
        
#         return {
#             'reviews': [dict(review) for review in reviews],
#             'pagination': {
#                 'page': filters.get('page', 1),
#                 'limit': limit,
#                 'total_count': total_count,
#                 'total_pages': (total_count + limit - 1) // limit
#             }
#         }
        
#     except Exception as e:
#         logging.error(f"Error getting all reviews admin: {e}")
#         raise e
#     finally:
#         cursor.close()
#         admin_db_manager.put_connection(connection)

def get_review_details_admin(review_id):
    """Get detailed review information for admin"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        cursor.execute("""
            SELECT rd.*, rt.ticket_number, rt.ticket_status, rt.review_request_date,
                   rt.email_sent_at, rt.recruiter_signature,
                   p.cfirstname, p.clastname, p.cemail, p.job_title, p.start_date,
                   u.user_name as recruiter_name, u.user_email as recruiter_email,
                   u.employee_id as recruiter_employee_id,
                   c.client_name, g.geo_name, bu.bu_name, bf.bf_name
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN geo_locations g ON rt.geo_id = g.geo_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            WHERE rd.review_id = %s
        """, (review_id,))
        
        # review = cursor.fetchone()
        review = cursor.fetchone()
        if review:
            review = dict(review)
            if review.get('review_screenshot_binary'):
                review['review_screenshot_binary'] = base64.b64encode(
                    review['review_screenshot_binary']
                ).decode('utf-8')
            return review
        return None
        
    except Exception as e:
        logging.error(f"Error getting review details admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_review_statistics_admin(months=12):
    """Get comprehensive review statistics for admin"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Overall statistics
        cursor.execute("""
            SELECT 
                COUNT(rd.review_id) as total_reviews,
                AVG(rd.review_stars::float) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_stars,
                COUNT(CASE WHEN rd.review_stars = 4 THEN 1 END) as four_stars,
                COUNT(CASE WHEN rd.review_stars = 3 THEN 1 END) as three_stars,
                COUNT(CASE WHEN rd.review_stars = 2 THEN 1 END) as two_stars,
                COUNT(CASE WHEN rd.review_stars = 1 THEN 1 END) as one_stars,
                COUNT(DISTINCT rt.recruiter_id) as active_recruiters
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            WHERE rt.is_active = true
            AND rd.created_at >= CURRENT_DATE - INTERVAL '%s months'
        """, (months,))
        
        overall_stats = cursor.fetchone()
        
        # Monthly breakdown
        cursor.execute("""
            SELECT 
                DATE_TRUNC('month', rd.created_at) as month,
                COUNT(rd.review_id) as review_count,
                AVG(rd.review_stars::float) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_stars,
                COUNT(CASE WHEN rd.review_stars >= 4 THEN 1 END) as positive_reviews
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            WHERE rt.is_active = true
            AND rd.created_at >= CURRENT_DATE - INTERVAL '%s months'
            GROUP BY DATE_TRUNC('month', rd.created_at)
            ORDER BY month
        """, (months,))
        
        monthly_stats = cursor.fetchall()
        
        # Top performing business units
        cursor.execute("""
            SELECT 
                bu.bu_name,
                COUNT(rd.review_id) as total_reviews,
                AVG(rd.review_stars::float) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_count
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            JOIN users u ON rt.recruiter_id = u.user_id
            JOIN business_units bu ON u.bu_id = bu.bu_id
            WHERE rt.is_active = true
            AND rd.created_at >= CURRENT_DATE - INTERVAL '%s months'
            GROUP BY bu.bu_id, bu.bu_name
            HAVING COUNT(rd.review_id) >= 5
            ORDER BY avg_rating DESC, total_reviews DESC
        """, (months,))
        
        bu_stats = cursor.fetchall()
        
        return {
            'overall_stats': dict(overall_stats),
            'monthly_stats': [dict(stat) for stat in monthly_stats],
            'business_unit_stats': [dict(stat) for stat in bu_stats],
            'period_months': months
        }
        
    except Exception as e:
        logging.error(f"Error getting review statistics admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_reviews_by_recruiter_admin(recruiter_id, page=1, limit=50, months=12):
    """Get all reviews for a specific recruiter (admin view)"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Get recruiter info first
        cursor.execute("""
            SELECT u.*, bu.bu_name, bf.bf_name, g.geo_name
            FROM users u
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            LEFT JOIN geo_locations g ON u.geo_id = g.geo_id
            WHERE u.user_id = %s
        """, (recruiter_id,))
        
        recruiter = cursor.fetchone()
        if not recruiter:
            return None
        
        # Get reviews with pagination
        offset = (page - 1) * limit
        cursor.execute("""
            SELECT rd.*, rt.ticket_number, rt.review_request_date,
                   p.cfirstname, p.clastname, p.job_title, p.start_date,
                   c.client_name, g.geo_name
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN geo_locations g ON rt.geo_id = g.geo_id
            WHERE rt.recruiter_id = %s
            AND rt.is_active = true
            AND rd.created_at >= CURRENT_DATE - INTERVAL '%s months'
            ORDER BY rd.created_at DESC
            LIMIT %s OFFSET %s
        """, (recruiter_id, months, limit, offset))
        
        reviews = cursor.fetchall()
        
        # Get total count
        cursor.execute("""
            SELECT COUNT(*)
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            WHERE rt.recruiter_id = %s
            AND rt.is_active = true
            AND rd.created_at >= CURRENT_DATE - INTERVAL '%s months'
        """, (recruiter_id, months))
        
        total_count = cursor.fetchone()[0]
        
        # Get summary stats
        cursor.execute("""
            SELECT 
                COUNT(rd.review_id) as total_reviews,
                AVG(rd.review_stars::float) as avg_rating,
                SUM(rd.review_stars) as total_stars,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_count,
                COUNT(CASE WHEN rd.review_stars >= 4 THEN 1 END) as positive_reviews
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            WHERE rt.recruiter_id = %s
            AND rt.is_active = true
            AND rd.created_at >= CURRENT_DATE - INTERVAL '%s months'
        """, (recruiter_id, months))
        
        stats = cursor.fetchone()
        
        return {
            'recruiter': dict(recruiter),
            'reviews': [dict(review) for review in reviews],
            'stats': dict(stats),
            'pagination': {
                'page': page,
                'limit': limit,
                'total_count': total_count,
                'total_pages': (total_count + limit - 1) // limit
            },
            'period_months': months
        }
        
    except Exception as e:
        logging.error(f"Error getting reviews by recruiter admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_review_trends_admin(months=12, group_by='month'):
    """Get review trends and analytics (admin view)"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Determine date truncation based on group_by parameter
        if group_by == 'week':
            date_trunc = 'week'
        elif group_by == 'day':
            date_trunc = 'day'
        else:
            date_trunc = 'month'
        
        # Trends by time period
        cursor.execute(f"""
            SELECT 
                DATE_TRUNC('{date_trunc}', rd.created_at) as period,
                COUNT(rd.review_id) as review_count,
                AVG(rd.review_stars::float) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_stars,
                COUNT(CASE WHEN rd.review_stars >= 4 THEN 1 END) as positive_reviews,
                COUNT(DISTINCT rt.recruiter_id) as active_recruiters
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            WHERE rt.is_active = true
            AND rd.created_at >= CURRENT_DATE - INTERVAL '%s months'
            GROUP BY DATE_TRUNC('{date_trunc}', rd.created_at)
            ORDER BY period
        """, (months,))
        
        trends = cursor.fetchall()
        
        # Rating distribution trends
        cursor.execute(f"""
            SELECT 
                DATE_TRUNC('{date_trunc}', rd.created_at) as period,
                rd.review_stars,
                COUNT(*) as count
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            WHERE rt.is_active = true
            AND rd.created_at >= CURRENT_DATE - INTERVAL '%s months'
            GROUP BY DATE_TRUNC('{date_trunc}', rd.created_at), rd.review_stars
            ORDER BY period, rd.review_stars
        """, (months,))
        
        rating_distribution = cursor.fetchall()
        
        return {
            'trends': [dict(trend) for trend in trends],
            'rating_distribution': [dict(rating) for rating in rating_distribution],
            'group_by': group_by,
            'period_months': months
        }
        
    except Exception as e:
        logging.error(f"Error getting review trends admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

# ===============================================
# ADMIN EXPORT DATA FUNCTIONS
# ===============================================

# def get_export_all_recruiters_data(filter_period, include_inactive=False):
#     """Get export data for all recruiters"""
#     connection = admin_db_manager.get_connection()
#     cursor = None
#     try:
#         cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
#         # Date filter
#         if filter_period == 'all':
#             date_condition = ""
#             date_params = []
#         else:
#             days = int(filter_period)
#             # Build interval directly in SQL, cannot parameterize INTERVAL
#             date_condition = f"AND rd.created_at >= CURRENT_DATE - INTERVAL '{days} days'"
#             date_params = []
        
#         # Active/inactive filter
#         active_condition = "" if include_inactive else "AND u.is_active = true"
        
#         query = f"""
#             SELECT 
#                 u.user_id, u.user_name, u.user_email, u.employee_id,
#                 bu.bu_name, bf.bf_name, g.geo_name, t.team_name,
#                 COUNT(rd.review_id) as total_reviews,
#                 AVG(rd.review_stars::float) as average_rating,
#                 SUM(rd.review_stars) as total_stars,
#                 ARRAY_AGG(
#                     JSON_BUILD_OBJECT(
#                         'review_id', rd.review_id,
#                         'candidate_name', CONCAT(p.cfirstname, ' ', p.clastname),
#                         'job_title', p.job_title,
#                         'client_name', c.client_name,
#                         'start_date', p.start_date,
#                         'review_stars', rd.review_stars,
#                         'review_message', rd.review_message,
#                         'review_url', rd.review_url,
#                         'review_request_date', rt.review_request_date,
#                         'review_received_date', rd.review_received_date
#                     ) ORDER BY rd.created_at DESC
#                 ) FILTER (WHERE rd.review_id IS NOT NULL) as reviews
#             FROM users u
#             LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
#             LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
#             LEFT JOIN geo_locations g ON u.geo_id = g.geo_id
#             LEFT JOIN teams t ON u.team_id = t.team_id
#             LEFT JOIN review_tickets rt ON u.user_id = rt.recruiter_id AND rt.is_active = true
#             LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id {date_condition}
#             LEFT JOIN paperworkdetails p ON rt.candidate_id = p.id
#             LEFT JOIN clients c ON p.client_id = c.client_id
#             WHERE u.role = 'recruiter' {active_condition}
#             GROUP BY u.user_id, u.user_name, u.user_email, u.employee_id,
#                      bu.bu_name, bf.bf_name, g.geo_name, t.team_name
#             ORDER BY u.user_name
#         """
        
#         cursor.execute(query, date_params)
#         recruiters = cursor.fetchall() or []   # safeguard against None
        
#         return {
#             'recruiters': [dict(r) for r in recruiters],
#             'filter_period': filter_period,
#             'include_inactive': include_inactive,
#             'generated_at': datetime.now().isoformat()
#         }
        
#     except Exception as e:
#         logging.error(f"Error getting export all recruiters data: {e}")
#         raise e
#     finally:
#         if cursor:
#             cursor.close()
#         admin_db_manager.put_connection(connection)
def get_export_all_recruiters_data(filter_period, include_inactive=False):
    """Get export data for all recruiters"""
    connection = admin_db_manager.get_connection()
    cursor = None
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Date filter
        if filter_period == 'all':
            date_condition = ""
            date_params = []
        else:
            days = int(filter_period)
            # Build interval directly in SQL, cannot parameterize INTERVAL
            date_condition = f"AND rd.created_at >= CURRENT_DATE - INTERVAL '{days} days'"
            date_params = []
        
        # Active/inactive filter
        active_condition = "" if include_inactive else "AND u.is_active = true"
        
        query = f"""
            SELECT 
                u.user_id, 
                u.user_name, 
                u.user_email, 
                u.employee_id,
                COALESCE(bu.bu_name, 'N/A') as bu_name, 
                COALESCE(bf.bf_name, 'N/A') as bf_name, 
                COALESCE(g.geo_name, 'N/A') as geo_name, 
                COALESCE(t.team_name, 'N/A') as team_name,
                COUNT(rd.review_id) as total_reviews,
                AVG(rd.review_stars::float) as average_rating,
                COALESCE(SUM(rd.review_stars), 0) as total_stars,
                COALESCE(
                    ARRAY_AGG(
                        JSON_BUILD_OBJECT(
                            'review_id', rd.review_id,
                            'candidate_name', CONCAT(COALESCE(p.cfirstname, ''), ' ', COALESCE(p.clastname, '')),
                            'job_title', COALESCE(p.job_title, 'N/A'),
                            'client_name', COALESCE(c.client_name, 'N/A'),
                            'start_date', p.start_date,
                            'review_stars', rd.review_stars,
                            'review_message', COALESCE(rd.review_message, ''),
                            'review_url', COALESCE(rd.review_url, ''),
                            'review_request_date', rt.review_request_date,
                            'review_received_date', rd.review_received_date
                        ) ORDER BY rd.created_at DESC
                    ) FILTER (WHERE rd.review_id IS NOT NULL),
                    ARRAY[]::json[]
                ) as reviews
            FROM users u
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            LEFT JOIN geo_locations g ON u.geo_id = g.geo_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN review_tickets rt ON u.user_id = rt.recruiter_id AND rt.is_active = true
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id {date_condition}
            LEFT JOIN paperworkdetails p ON rt.candidate_id = p.id
            LEFT JOIN clients c ON p.client_id = c.client_id
            WHERE u.role = 'recruiter' {active_condition}
            GROUP BY u.user_id, u.user_name, u.user_email, u.employee_id,
                     bu.bu_name, bf.bf_name, g.geo_name, t.team_name
            ORDER BY u.user_name
        """
        
        cursor.execute(query, date_params)
        result = cursor.fetchall()
        
        # Handle None result explicitly
        if result is None:
            recruiters = []
        else:
            recruiters = [dict(r) for r in result]
        
        # Process the recruiters data to handle None values in nested structures
        processed_recruiters = []
        for recruiter in recruiters:
            # Ensure reviews is a list (could be None from database)
            if recruiter.get('reviews') is None:
                recruiter['reviews'] = []
            
            # Ensure numeric values are properly handled
            if recruiter.get('total_reviews') is None:
                recruiter['total_reviews'] = 0
            
            if recruiter.get('average_rating') is None:
                recruiter['average_rating'] = 0.0
            
            if recruiter.get('total_stars') is None:
                recruiter['total_stars'] = 0
            
            processed_recruiters.append(recruiter)
        
        return {
            'recruiters': processed_recruiters,
            'filter_period': filter_period,
            'include_inactive': include_inactive,
            'generated_at': datetime.now().isoformat()
        }
        
    except Exception as e:
        logging.error(f"Error getting export all recruiters data: {e}")
        logging.error(f"Query: {query}")  # Log the actual query for debugging
        raise e
    finally:
        if cursor:
            cursor.close()
        admin_db_manager.put_connection(connection)
        
def get_export_single_recruiter_data(recruiter_id, filter_period):
    """Get export data for a single recruiter"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Get recruiter details
        cursor.execute("""
            SELECT u.*, bu.bu_name, bf.bf_name, g.geo_name, t.team_name
            FROM users u
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            LEFT JOIN geo_locations g ON u.geo_id = g.geo_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            WHERE u.user_id = %s
        """, (recruiter_id,))
        
        recruiter = cursor.fetchone()
        if not recruiter:
            return None
        
        # Determine date filter
        if filter_period == 'all':
            date_condition = ""
            date_params = [recruiter_id]
        else:
            days = int(filter_period)
            date_condition = "AND rd.created_at >= CURRENT_DATE - INTERVAL '%s days'"
            date_params = [recruiter_id, days]
        
        # Get reviews for this recruiter
        cursor.execute(f"""
            SELECT 
                rd.*, rt.ticket_number, rt.review_request_date,
                CONCAT(p.cfirstname, ' ', p.clastname) as candidate_name,
                p.job_title, p.start_date, c.client_name, g.geo_name
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN geo_locations g ON rt.geo_id = g.geo_id
            WHERE rt.recruiter_id = %s
            AND rt.is_active = true
            {date_condition}
            ORDER BY rd.created_at DESC
        """, date_params)
        
        reviews = cursor.fetchall()
        
        return {
            'recruiter': dict(recruiter),
            'reviews': [dict(review) for review in reviews],
            'filter_period': filter_period,
            'generated_at': datetime.now().isoformat()
        }
        
    except Exception as e:
        logging.error(f"Error getting export single recruiter data: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_export_reviews_data(filter_period, stars_filter=None, recruiter_id=None):
    """Get export data for reviews"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build query conditions
        conditions = ["rt.is_active = true"]
        params = []
        
        # Date filter
        if filter_period != 'all':
            days = int(filter_period)
            conditions.append("rd.created_at >= CURRENT_DATE - INTERVAL '%s days'")
            params.append(days)
        
        # Stars filter
        if stars_filter:
            conditions.append("rd.review_stars = %s")
            params.append(stars_filter)
        
        # Recruiter filter
        if recruiter_id:
            conditions.append("rt.recruiter_id = %s")
            params.append(recruiter_id)
        
        where_clause = " AND ".join(conditions)
        
        cursor.execute(f"""
            SELECT 
                rd.review_id, rt.ticket_number,
                CONCAT(p.cfirstname, ' ', p.clastname) as candidate_name,
                u.user_name as recruiter_name, u.employee_id as recruiter_employee_id,
                c.client_name, rd.review_stars, rd.review_message, rd.review_platform,
                rd.review_url, rd.review_received_date, rt.review_request_date,
                p.job_title, p.start_date, bu.bu_name, g.geo_name
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN geo_locations g ON rt.geo_id = g.geo_id
            WHERE {where_clause}
            ORDER BY rd.created_at DESC
        """, params)
        
        reviews = cursor.fetchall()
        
        return {
            'reviews': [dict(review) for review in reviews],
            'filter_period': filter_period,
            'stars_filter': stars_filter,
            'recruiter_id': recruiter_id,
            'generated_at': datetime.now().isoformat()
        }
        
    except Exception as e:
        logging.error(f"Error getting export reviews data: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_export_tickets_data(filter_period, status_filter=None, recruiter_id=None):
    """Get export data for tickets"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build query conditions
        conditions = ["rt.is_active = true"]
        params = []
        
        # Date filter
        if filter_period != 'all':
            days = int(filter_period)
            conditions.append("rt.created_at >= CURRENT_DATE - INTERVAL '%s days'")
            params.append(days)
        
        # Status filter
        if status_filter:
            conditions.append("rt.ticket_status = %s")
            params.append(status_filter)
        
        # Recruiter filter
        if recruiter_id:
            conditions.append("rt.recruiter_id = %s")
            params.append(recruiter_id)
        
        where_clause = " AND ".join(conditions)
        
        cursor.execute(f"""
            SELECT 
                rt.ticket_id, rt.ticket_number,
                CONCAT(p.cfirstname, ' ', p.clastname) as candidate_name,
                u.user_name as recruiter_name, u.employee_id as recruiter_employee_id,
                c.client_name, rt.ticket_status, rt.priority,
                rt.review_request_date, rt.review_due_date, rt.email_sent_at,
                rt.last_reminder_sent_at, rt.reminder_sent_count,
                p.job_title, p.start_date, rt.notes
            FROM review_tickets rt
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN clients c ON p.client_id = c.client_id
            WHERE {where_clause}
            ORDER BY rt.created_at DESC
        """, params)
        
        tickets = cursor.fetchall()
        
        return {
            'tickets': [dict(ticket) for ticket in tickets],
            'filter_period': filter_period,
            'status_filter': status_filter,
            'recruiter_id': recruiter_id,
            'generated_at': datetime.now().isoformat()
        }
        
    except Exception as e:
        logging.error(f"Error getting export tickets data: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_export_user_activity_data(user_id, filter_period, activity_type=None):
    """Get export data for user activity logs"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Get user details first
        cursor.execute("""
            SELECT user_name, user_email, employee_id
            FROM users
            WHERE user_id = %s
        """, (user_id,))
        
        user = cursor.fetchone()
        if not user:
            return None
        
        # Build query conditions
        conditions = ["ual.user_id = %s"]
        params = [user_id]
        
        # Date filter
        if filter_period != 'all':
            days = int(filter_period)
            conditions.append("ual.created_at >= CURRENT_DATE - INTERVAL '%s days'")
            params.append(days)
        
        # Activity type filter
        if activity_type:
            conditions.append("ual.activity_type = %s")
            params.append(activity_type)
        
        where_clause = " AND ".join(conditions)
        
        cursor.execute(f"""
            SELECT 
                ual.activity_id, ual.activity_type, ual.activity_description,
                ual.additional_data, ual.ip_address, ual.user_agent, ual.created_at
            FROM user_activity_logs ual
            WHERE {where_clause}
            ORDER BY ual.created_at DESC
        """, params)
        
        activities = cursor.fetchall()
        
        return {
            'user': dict(user),
            'activities': [dict(activity) for activity in activities],
            'filter_period': filter_period,
            'activity_type': activity_type,
            'generated_at': datetime.now().isoformat()
        }
        
    except Exception as e:
        logging.error(f"Error getting export user activity data: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

# ===============================================
# ADMIN SYSTEM MANAGEMENT FUNCTIONS
# ===============================================

def get_system_statistics_admin():
    """Get comprehensive system statistics for admin"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        stats = {}
        
        # Database health metrics
        cursor.execute("""
            SELECT 
                (SELECT COUNT(*) FROM users WHERE is_active = true) as active_users,
                (SELECT COUNT(*) FROM users WHERE is_active = false) as inactive_users,
                (SELECT COUNT(*) FROM paperworkdetails) as total_candidates,
                (SELECT COUNT(*) FROM review_tickets WHERE is_active = true) as total_tickets,
                (SELECT COUNT(*) FROM review_details) as total_reviews,
                (SELECT COUNT(*) FROM user_activity_logs WHERE created_at >= CURRENT_DATE - INTERVAL '24 hours') as recent_activity,
                (SELECT COUNT(*) FROM review_tickets WHERE ticket_status IN ('email_sent', 'in_progress', 'reminder_sent')) as pending_requests
        """)
        
        basic_stats = cursor.fetchone()
        stats['basic_metrics'] = dict(basic_stats)
        
        # Performance metrics
        cursor.execute("""
            SELECT 
                AVG(review_stars::float) as overall_avg_rating,
                COUNT(CASE WHEN review_stars = 5 THEN 1 END) as total_five_stars,
                COUNT(CASE WHEN review_stars >= 4 THEN 1 END) as positive_reviews,
                (SELECT AVG(EXTRACT(days FROM (rd.created_at - rt.created_at))) 
                 FROM review_details rd 
                 JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id 
                 WHERE rt.is_active = true) as avg_response_days
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            WHERE rt.is_active = true
        """)
        
        performance_stats = cursor.fetchone()
        stats['performance_metrics'] = dict(performance_stats)
        
        # Storage and capacity metrics
        cursor.execute("""
            SELECT 
                pg_size_pretty(pg_database_size(current_database())) as database_size,
                (SELECT COUNT(*) FROM pg_stat_activity WHERE state = 'active') as active_connections,
                (SELECT setting FROM pg_settings WHERE name = 'max_connections') as max_connections
        """)
        
        storage_stats = cursor.fetchone()
        stats['storage_metrics'] = dict(storage_stats)
        
        return stats
        
    except Exception as e:
        logging.error(f"Error getting system statistics admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def run_system_cleanup_admin():
    """Run system maintenance and cleanup tasks"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        cleanup_results = {}
        
        # 1. Mark expired tickets
        cursor.execute("""
            UPDATE review_tickets 
            SET ticket_status = 'expired',
                admin_updated_at = CURRENT_TIMESTAMP
            WHERE ticket_status NOT IN ('review_received', 'closed', 'expired')
            AND review_due_date < CURRENT_DATE - INTERVAL '30 days'
            AND is_active = true
        """)
        cleanup_results['expired_tickets'] = cursor.rowcount
        
        # 2. Clean old activity logs (older than 1 year)
        cursor.execute("""
            DELETE FROM user_activity_logs 
            WHERE created_at < CURRENT_DATE - INTERVAL '1 year'
        """)
        cleanup_results['cleaned_activity_logs'] = cursor.rowcount
        
        # 3. Update user statistics cache (if you have one)
        # This would be custom based on your caching strategy
        
        connection.commit()
        
        cleanup_results['cleanup_date'] = datetime.now().isoformat()
        cleanup_results['status'] = 'completed'
        
        return cleanup_results
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error running system cleanup admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_maintenance_status_admin():
    """Get system maintenance status and recommendations"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        maintenance_status = {}
        
        # Check for overdue tickets
        cursor.execute("""
            SELECT COUNT(*) as count
            FROM review_tickets 
            WHERE ticket_status NOT IN ('review_received', 'closed', 'expired')
            AND review_due_date < CURRENT_DATE - INTERVAL '30 days'
            AND is_active = true
        """)
        overdue_result = cursor.fetchone()
        maintenance_status['overdue_tickets_needing_cleanup'] = overdue_result['count']
        
        # Check for old activity logs
        cursor.execute("""
            SELECT COUNT(*) as count
            FROM user_activity_logs 
            WHERE created_at < CURRENT_DATE - INTERVAL '1 year'
        """)
        old_logs_result = cursor.fetchone()
        maintenance_status['old_activity_logs'] = old_logs_result['count']
        
        # Check for inactive users with data
        cursor.execute("""
            SELECT COUNT(DISTINCT u.user_id) as count
            FROM users u
            JOIN review_tickets rt ON u.user_id = rt.recruiter_id
            WHERE u.is_active = false
            AND rt.is_active = true
        """)
        inactive_users_result = cursor.fetchone()
        maintenance_status['inactive_users_with_data'] = inactive_users_result['count']
        
        # Database size analysis
        cursor.execute("""
            SELECT 
                schemaname,
                tablename,
                pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size,
                pg_total_relation_size(schemaname||'.'||tablename) as size_bytes
            FROM pg_tables 
            WHERE schemaname = 'public'
            ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
            LIMIT 10
        """)
        
        table_sizes = cursor.fetchall()
        maintenance_status['largest_tables'] = [dict(table) for table in table_sizes]
        
        # Generate recommendations
        recommendations = []
        if maintenance_status['overdue_tickets_needing_cleanup'] > 0:
            recommendations.append(f"Consider cleaning up {maintenance_status['overdue_tickets_needing_cleanup']} overdue tickets")
        
        if maintenance_status['old_activity_logs'] > 1000:
            recommendations.append(f"Consider archiving {maintenance_status['old_activity_logs']} old activity logs")
        
        if maintenance_status['inactive_users_with_data'] > 0:
            recommendations.append(f"Review data for {maintenance_status['inactive_users_with_data']} inactive users")
        
        maintenance_status['recommendations'] = recommendations
        maintenance_status['last_checked'] = datetime.now().isoformat()
        
        return maintenance_status
        
    except Exception as e:
        logging.error(f"Error getting maintenance status admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

# ===============================================
# ADMIN COMMENT MANAGEMENT FUNCTIONS
# ===============================================

def get_all_candidate_comments_admin(filters):
    """Get all candidate comments across recruiters (admin view)"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        base_query = """
            SELECT cc.*, 
                   CONCAT(p.cfirstname, ' ', p.clastname) as candidate_name,
                   u.user_name as recruiter_name, u.employee_id as recruiter_employee_id,
                   c.client_name, p.job_title, p.start_date
            FROM candidate_comments cc
            JOIN paperworkdetails p ON cc.candidate_id = p.id
            JOIN users u ON cc.recruiter_id = u.user_id
            LEFT JOIN clients c ON p.client_id = c.client_id
            WHERE cc.is_active = true
        """
        
        params = []
        conditions = []
        
        # Apply filters
        if filters.get('recruiter_id'):
            conditions.append("cc.recruiter_id = %s")
            params.append(filters['recruiter_id'])
        
        if filters.get('candidate_id'):
            conditions.append("cc.candidate_id = %s")
            params.append(filters['candidate_id'])
        
        # Add conditions to query
        if conditions:
            base_query += " AND " + " AND ".join(conditions)
        
        # Count total records
        count_query = f"SELECT COUNT(*) FROM candidate_comments cc WHERE cc.is_active = true"
        if conditions:
            count_query += " AND " + " AND ".join(conditions)
        
        cursor.execute(count_query, params)
        total_count = cursor.fetchone()[0]
        
        # Add sorting and pagination
        base_query += " ORDER BY cc.created_at DESC"
        
        limit = filters.get('limit', 50)
        offset = (filters.get('page', 1) - 1) * limit
        base_query += f" LIMIT {limit} OFFSET {offset}"
        
        cursor.execute(base_query, params)
        comments = cursor.fetchall()
        
        return {
            'comments': [dict(comment) for comment in comments],
            'pagination': {
                'page': filters.get('page', 1),
                'limit': limit,
                'total_count': total_count,
                'total_pages': (total_count + limit - 1) // limit
            }
        }
        
    except Exception as e:
        logging.error(f"Error getting all candidate comments admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def delete_candidate_comment_admin(comment_id, admin_id, reason):
    """Admin delete candidate comment with reason"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        cursor.execute("""
            UPDATE candidate_comments 
            SET is_active = false, 
                deleted_by_admin = %s,
                admin_deletion_reason = %s,
                admin_deleted_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE comment_id = %s AND is_active = true
        """, (admin_id, reason, comment_id))
        
        connection.commit()
        return cursor.rowcount > 0
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error deleting candidate comment admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

# ===============================================
# ADMIN DROPDOWN DATA
# ===============================================


# ===============================================
# ADDITIONAL ADMIN REPORTING FUNCTIONS
# ===============================================

def get_performance_summary_report_data(months=3):
    """Get performance summary report data"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Top performers summary
        cursor.execute("""
            SELECT 
                u.user_name, u.employee_id,
                COUNT(rd.review_id) as total_reviews,
                AVG(rd.review_stars::float) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_count,
                bu.bu_name, bf.bf_name
            FROM users u
            JOIN review_tickets rt ON u.user_id = rt.recruiter_id
            JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            WHERE u.role = 'recruiter' AND u.is_active = true
            AND rd.created_at >= CURRENT_DATE - INTERVAL '%s months'
            GROUP BY u.user_id, u.user_name, u.employee_id, bu.bu_name, bf.bf_name
            HAVING COUNT(rd.review_id) >= 3
            ORDER BY avg_rating DESC, total_reviews DESC
            LIMIT 10
        """, (months,))
        
        top_performers = cursor.fetchall()
        
        # System-wide metrics
        cursor.execute("""
            SELECT 
                COUNT(DISTINCT rt.recruiter_id) as active_recruiters,
                COUNT(rd.review_id) as total_reviews,
                AVG(rd.review_stars::float) as system_avg_rating,
                COUNT(CASE WHEN rd.review_stars >= 4 THEN 1 END) as positive_reviews,
                (COUNT(CASE WHEN rd.review_stars >= 4 THEN 1 END) * 100.0 / COUNT(rd.review_id)) as satisfaction_rate
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            WHERE rt.is_active = true
            AND rd.created_at >= CURRENT_DATE - INTERVAL '%s months'
        """, (months,))
        
        system_metrics = cursor.fetchone()
        
        return {
            'top_performers': [dict(performer) for performer in top_performers],
            'system_metrics': dict(system_metrics),
            'report_period': f"Last {months} months",
            'generated_at': datetime.now().isoformat()
        }
        
    except Exception as e:
        logging.error(f"Error getting performance summary report data: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_monthly_summary_report_data(year, month):
    """Get monthly summary report data"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Monthly statistics
        cursor.execute("""
            SELECT 
                COUNT(rt.ticket_id) as tickets_created,
                COUNT(rd.review_id) as reviews_received,
                AVG(rd.review_stars::float) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_reviews,
                COUNT(DISTINCT rt.recruiter_id) as active_recruiters,
                COUNT(DISTINCT rt.candidate_id) as unique_candidates
            FROM review_tickets rt
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE EXTRACT(year FROM rt.created_at) = %s
            AND EXTRACT(month FROM rt.created_at) = %s
            AND rt.is_active = true
        """, (year, month))
        
        monthly_stats = cursor.fetchone()
        
        # Daily breakdown for the month
        cursor.execute("""
            SELECT 
                EXTRACT(day FROM rt.created_at) as day,
                COUNT(rt.ticket_id) as tickets_created,
                COUNT(rd.review_id) as reviews_received
            FROM review_tickets rt
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE EXTRACT(year FROM rt.created_at) = %s
            AND EXTRACT(month FROM rt.created_at) = %s
            AND rt.is_active = true
            GROUP BY EXTRACT(day FROM rt.created_at)
            ORDER BY day
        """, (year, month))
        
        daily_breakdown = cursor.fetchall()
        
        return {
            'monthly_summary': dict(monthly_stats),
            'daily_breakdown': [dict(day) for day in daily_breakdown],
            'report_month': f"{year}-{month:02d}",
            'generated_at': datetime.now().isoformat()
        }
        
    except Exception as e:
        logging.error(f"Error getting monthly summary report data: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def generate_custom_report_data(report_type, filters):
    """Generate custom report based on type and filters"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        if report_type == 'recruiter_comparison':
            # Compare multiple recruiters
            recruiter_ids = filters.get('recruiter_ids', [])
            months = filters.get('months', 6)
            
            if not recruiter_ids:
                return {'error': 'No recruiter IDs provided'}
            
            placeholders = ','.join(['%s'] * len(recruiter_ids))
            query = f"""
                SELECT 
                    u.user_name, u.employee_id,
                    COUNT(rd.review_id) as total_reviews,
                    AVG(rd.review_stars::float) as avg_rating,
                    COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_count,
                    COUNT(rt.ticket_id) as total_tickets,
                    (COUNT(rd.review_id) * 100.0 / COUNT(rt.ticket_id)) as response_rate
                FROM users u
                LEFT JOIN review_tickets rt ON u.user_id = rt.recruiter_id AND rt.is_active = true
                LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
                WHERE u.user_id IN ({placeholders})
                AND (rt.created_at IS NULL OR rt.created_at >= CURRENT_DATE - INTERVAL '%s months')
                GROUP BY u.user_id, u.user_name, u.employee_id
                ORDER BY avg_rating DESC
            """
            
            cursor.execute(query, recruiter_ids + [months])
            comparison_data = cursor.fetchall()
            
            return {
                'report_type': 'recruiter_comparison',
                'comparison_data': [dict(data) for data in comparison_data],
                'filters': filters,
                'generated_at': datetime.now().isoformat()
            }
        
        elif report_type == 'business_unit_analysis':
            # Analyze performance by business unit
            months = filters.get('months', 6)
            
            cursor.execute("""
                SELECT 
                    bu.bu_name,
                    COUNT(DISTINCT rt.recruiter_id) as recruiters_count,
                    COUNT(rd.review_id) as total_reviews,
                    AVG(rd.review_stars::float) as avg_rating,
                    COUNT(CASE WHEN rd.review_stars >= 4 THEN 1 END) as positive_reviews,
                    (COUNT(CASE WHEN rd.review_stars >= 4 THEN 1 END) * 100.0 / NULLIF(COUNT(rd.review_id), 0)) as satisfaction_rate
                FROM business_units bu
                JOIN users u ON bu.bu_id = u.bu_id
                LEFT JOIN review_tickets rt ON u.user_id = rt.recruiter_id AND rt.is_active = true
                LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
                WHERE u.role = 'recruiter' AND u.is_active = true
                AND (rd.created_at IS NULL OR rd.created_at >= CURRENT_DATE - INTERVAL '%s months')
                GROUP BY bu.bu_id, bu.bu_name
                HAVING COUNT(rd.review_id) > 0
                ORDER BY avg_rating DESC
            """, (months,))
            
            bu_analysis = cursor.fetchall()
            
            return {
                'report_type': 'business_unit_analysis',
                'analysis_data': [dict(data) for data in bu_analysis],
                'filters': filters,
                'generated_at': datetime.now().isoformat()
            }
        
        else:
            return {'error': f'Unknown report type: {report_type}'}
            
    except Exception as e:
        logging.error(f"Error generating custom report data: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def update_admin_last_login(user_id):
    """Update admin's last login timestamp"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = "UPDATE users SET last_login_at = CURRENT_TIMESTAMP WHERE user_id = %s"
        cursor.execute(query, (user_id,))
        connection.commit()
    except Exception as e:
        connection.rollback()
        logging.error(f"Error updating admin last login: {e}")
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

# ===============================================
# ADMIN DASHBOARD STATISTICS
# ===============================================

# def get_admin_dashboard_stats():
#     """Get comprehensive admin dashboard statistics"""
#     connection = admin_db_manager.get_connection()
#     try:
#         cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
#         # Total statistics
#         stats = {}
        
#         # Total users
#         cursor.execute("SELECT COUNT(*) as total, COUNT(CASE WHEN role = 'admin' THEN 1 END) as admins FROM users WHERE is_active = true")
#         user_stats = cursor.fetchone()
#         stats['total_users'] = user_stats['total']
#         stats['total_admins'] = user_stats['admins']
#         stats['total_recruiters'] = user_stats['total'] - user_stats['admins']
        
#         # Total reviews and stars
#         cursor.execute("""
#             SELECT 
#                 COUNT(*) as total_reviews,
#                 SUM(review_stars) as total_stars,
#                 AVG(review_stars::float) as average_rating,
#                 COUNT(CASE WHEN review_stars = 5 THEN 1 END) as five_star_reviews,
#                 COUNT(CASE WHEN review_stars = 1 THEN 1 END) as one_star_reviews
#             FROM review_details rd
#             JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
#             WHERE rt.is_active = true
#         """)
#         review_stats = cursor.fetchone()
#         stats.update({
#             'total_reviews': review_stats['total_reviews'] or 0,
#             'total_stars': review_stats['total_stars'] or 0,
#             'average_rating': float(review_stats['average_rating'] or 0),
#             'five_star_reviews': review_stats['five_star_reviews'] or 0,
#             'one_star_reviews': review_stats['one_star_reviews'] or 0
#         })
        
#         # Review requests statistics
#         cursor.execute("""
#             SELECT 
#                 COUNT(*) as total_requests,
#                 COUNT(CASE WHEN ticket_status = 'email_sent' THEN 1 END) as sent,
#                 COUNT(CASE WHEN ticket_status = 'review_received' THEN 1 END) as received,
#                 COUNT(CASE WHEN ticket_status IN ('email_sent', 'in_progress', 'reminder_sent') THEN 1 END) as pending
#             FROM review_tickets 
#             WHERE is_active = true
#         """)
#         ticket_stats = cursor.fetchone()
#         stats.update({
#             'total_requests': ticket_stats['total_requests'] or 0,
#             'requests_sent': ticket_stats['sent'] or 0,
#             'reviews_received': ticket_stats['received'] or 0,
#             'requests_pending': ticket_stats['pending'] or 0
#         })
        
#         # Best performing recruiters
#         cursor.execute("""
#             SELECT 
#                 u.user_id, u.user_name, u.employee_id,
#                 COUNT(rd.review_id) as total_reviews,
#                 SUM(rd.review_stars) as total_stars,
#                 AVG(rd.review_stars::float) as avg_rating,
#                 COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_count
#             FROM users u
#             JOIN review_tickets rt ON u.user_id = rt.recruiter_id
#             JOIN review_details rd ON rt.ticket_id = rd.ticket_id
#             WHERE u.role = 'recruiter' AND u.is_active = true
#             GROUP BY u.user_id, u.user_name, u.employee_id
#             HAVING COUNT(rd.review_id) >= 3
#             ORDER BY total_stars DESC, avg_rating DESC
#             LIMIT 5
#         """)
#         top_performers = cursor.fetchall()
#         stats['best_performers'] = [dict(performer) for performer in top_performers]
        
#         # Recruiter with most 5 stars
#         cursor.execute("""
#             SELECT 
#                 u.user_id, u.user_name, u.employee_id,
#                 COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_count,
#                 COUNT(rd.review_id) as total_reviews
#             FROM users u
#             JOIN review_tickets rt ON u.user_id = rt.recruiter_id
#             JOIN review_details rd ON rt.ticket_id = rd.ticket_id
#             WHERE u.role = 'recruiter' AND u.is_active = true
#             GROUP BY u.user_id, u.user_name, u.employee_id
#             ORDER BY five_star_count DESC, total_reviews DESC
#             LIMIT 1
#         """)
#         most_five_stars = cursor.fetchone()
#         stats['most_five_stars'] = dict(most_five_stars) if most_five_stars else None
        
#         # Recruiter with least 5 stars (but has reviews)
#         cursor.execute("""
#             SELECT 
#                 u.user_id, u.user_name, u.employee_id,
#                 COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_count,
#                 COUNT(rd.review_id) as total_reviews
#             FROM users u
#             JOIN review_tickets rt ON u.user_id = rt.recruiter_id
#             JOIN review_details rd ON rt.ticket_id = rd.ticket_id
#             WHERE u.role = 'recruiter' AND u.is_active = true
#             GROUP BY u.user_id, u.user_name, u.employee_id
#             HAVING COUNT(rd.review_id) >= 3
#             ORDER BY five_star_count ASC, total_reviews DESC
#             LIMIT 1
#         """)
#         least_five_stars = cursor.fetchone()
#         stats['least_five_stars'] = dict(least_five_stars) if least_five_stars else None
        
#         # Most reviews received
#         cursor.execute("""
#             SELECT 
#                 u.user_id, u.user_name, u.employee_id,
#                 COUNT(rd.review_id) as total_reviews,
#                 AVG(rd.review_stars::float) as avg_rating
#             FROM users u
#             JOIN review_tickets rt ON u.user_id = rt.recruiter_id
#             JOIN review_details rd ON rt.ticket_id = rd.ticket_id
#             WHERE u.role = 'recruiter' AND u.is_active = true
#             GROUP BY u.user_id, u.user_name, u.employee_id
#             ORDER BY total_reviews DESC
#             LIMIT 1
#         """)
#         most_reviews = cursor.fetchone()
#         stats['most_reviews_received'] = dict(most_reviews) if most_reviews else None
        
#         # Least reviews received (but has some)
#         cursor.execute("""
#             SELECT 
#                 u.user_id, u.user_name, u.employee_id,
#                 COUNT(rd.review_id) as total_reviews,
#                 AVG(rd.review_stars::float) as avg_rating
#             FROM users u
#             JOIN review_tickets rt ON u.user_id = rt.recruiter_id
#             JOIN review_details rd ON rt.ticket_id = rd.ticket_id
#             WHERE u.role = 'recruiter' AND u.is_active = true
#             GROUP BY u.user_id, u.user_name, u.employee_id
#             HAVING COUNT(rd.review_id) > 0
#             ORDER BY total_reviews ASC
#             LIMIT 1
#         """)
#         least_reviews = cursor.fetchone()
#         stats['least_reviews_received'] = dict(least_reviews) if least_reviews else None
        
#         # Recent activity summary (last 30 days)
#         cursor.execute("""
#             SELECT 
#                 COUNT(CASE WHEN rt.created_at >= CURRENT_DATE - INTERVAL '30 days' THEN 1 END) as recent_requests,
#                 COUNT(CASE WHEN rd.created_at >= CURRENT_DATE - INTERVAL '30 days' THEN 1 END) as recent_reviews
#             FROM review_tickets rt
#             LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
#             WHERE rt.is_active = true
#         """)
#         recent_activity = cursor.fetchone()
#         stats['recent_activity'] = dict(recent_activity)
        
#         return stats
        
#     except Exception as e:
#         logging.error(f"Error getting admin dashboard stats: {e}")
#         raise e
#     finally:
#         cursor.close()
#         admin_db_manager.put_connection(connection)

# def get_system_overview_stats():
#     """Get quick system overview statistics"""
#     connection = admin_db_manager.get_connection()
#     try:
#         cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
#         # System health metrics
#         cursor.execute("""
#             SELECT 
#                 (SELECT COUNT(*) FROM users WHERE is_active = true) as active_users,
#                 (SELECT COUNT(*) FROM paperworkdetails WHERE start_date >= CURRENT_DATE - INTERVAL '30 days') as new_candidates_30d,
#                 (SELECT COUNT(*) FROM review_tickets WHERE created_at >= CURRENT_DATE - INTERVAL '7 days') as new_requests_7d,
#                 (SELECT COUNT(*) FROM review_details WHERE created_at >= CURRENT_DATE - INTERVAL '7 days') as new_reviews_7d,
#                 (SELECT COUNT(*) FROM review_tickets WHERE ticket_status IN ('email_sent', 'in_progress', 'reminder_sent') 
#                  AND review_due_date < CURRENT_DATE) as overdue_tickets
#         """)
        
#         overview = cursor.fetchone()
#         return dict(overview)
        
#     except Exception as e:
#         logging.error(f"Error getting system overview stats: {e}")
#         raise e
#     finally:
#         cursor.close()
#         admin_db_manager.put_connection(connection)


# def get_review_trends_data(months=12):
#     """Get review trends and analytics data"""
#     connection = admin_db_manager.get_connection()
#     try:
#         cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
#         # Monthly trends
#         cursor.execute("""
#             SELECT 
#                 DATE_TRUNC('month', rd.created_at) as month,
#                 COUNT(rd.review_id) as review_count,
#                 AVG(rd.review_stars::float) as avg_rating,
#                 COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_stars,
#                 COUNT(CASE WHEN rd.review_stars = 4 THEN 1 END) as four_stars,
#                 COUNT(CASE WHEN rd.review_stars = 3 THEN 1 END) as three_stars,
#                 COUNT(CASE WHEN rd.review_stars = 2 THEN 1 END) as two_stars,
#                 COUNT(CASE WHEN rd.review_stars = 1 THEN 1 END) as one_stars
#             FROM review_details rd
#             JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
#             WHERE rt.is_active = true
#             AND rd.created_at >= CURRENT_DATE - INTERVAL '%s months'
#             GROUP BY DATE_TRUNC('month', rd.created_at)
#             ORDER BY month
#         """, (months,))
        
#         monthly_trends = cursor.fetchall()
        
#         # Platform distribution
#         cursor.execute("""
#             SELECT 
#                 review_platform,
#                 COUNT(*) as count,
#                 AVG(review_stars::float) as avg_rating
#             FROM review_details rd
#             JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
#             WHERE rt.is_active = true
#             AND rd.created_at >= CURRENT_DATE - INTERVAL '%s months'
#             GROUP BY review_platform
#             ORDER BY count DESC
#         """, (months,))
        
#         platform_distribution = cursor.fetchall()
        
#         return {
#             'monthly_trends': [dict(trend) for trend in monthly_trends],
#             'platform_distribution': [dict(platform) for platform in platform_distribution],
#             'period_months': months
#         }
        
#     except Exception as e:
#         logging.error(f"Error getting review trends data: {e}")
#         raise e
#     finally:
#         cursor.close()
#         admin_db_manager.put_connection(connection)


def get_overview_analytics_data(days=30):
    """Get overview analytics with candidate starts, requests, and reviews"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Calculate date filter
        date_filter = f"AND pd.start_date >= CURRENT_DATE - INTERVAL '{days} days'" if days else ""
        
        # Get comprehensive overview statistics - FIXED ROUND functions
        cursor.execute(f"""
            WITH overview_stats AS (
                SELECT 
                    -- Total candidates (starts)
                    COUNT(pd.id) as total_candidates,
                    
                    -- Requests sent (has review ticket)
                    COUNT(CASE WHEN rt.ticket_id IS NOT NULL THEN 1 END) as requests_sent,
                    
                    -- Requests not sent (no review ticket)
                    COUNT(CASE WHEN rt.ticket_id IS NULL THEN 1 END) as requests_not_sent,
                    
                    -- Reviews received
                    COUNT(CASE WHEN rd.review_id IS NOT NULL THEN 1 END) as reviews_received,
                    
                    -- Reviews not received (has ticket but no review)
                    COUNT(CASE WHEN rt.ticket_id IS NOT NULL AND rd.review_id IS NULL THEN 1 END) as reviews_not_received
                    
                FROM paperworkdetails pd
                LEFT JOIN review_tickets rt ON pd.id = rt.candidate_id AND rt.is_active = true
                LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
                WHERE pd.status = 'Active' {date_filter}
            )
            SELECT 
                total_candidates,
                requests_sent,
                requests_not_sent,
                reviews_received,
                reviews_not_received,
                
                -- Calculate percentages - FIXED with CAST to NUMERIC
                CASE WHEN total_candidates > 0 THEN 
                    ROUND(CAST((requests_sent * 100.0 / total_candidates) AS NUMERIC), 2) 
                ELSE 0 END as requests_sent_percentage,
                
                CASE WHEN total_candidates > 0 THEN 
                    ROUND(CAST((requests_not_sent * 100.0 / total_candidates) AS NUMERIC), 2) 
                ELSE 0 END as requests_not_sent_percentage,
                
                CASE WHEN total_candidates > 0 THEN 
                    ROUND(CAST((reviews_received * 100.0 / total_candidates) AS NUMERIC), 2) 
                ELSE 0 END as reviews_received_percentage,
                
                CASE WHEN total_candidates > 0 THEN 
                    ROUND(CAST((reviews_not_received * 100.0 / total_candidates) AS NUMERIC), 2) 
                ELSE 0 END as reviews_not_received_percentage,
                
                -- Response rate (reviews received / requests sent)
                CASE WHEN requests_sent > 0 THEN 
                    ROUND(CAST((reviews_received * 100.0 / requests_sent) AS NUMERIC), 2) 
                ELSE 0 END as response_rate_percentage
                
            FROM overview_stats
        """)
        
        overview_stats = cursor.fetchone()
        
        # Get additional insights with ALL STAR RATINGS BREAKDOWN - FIXED
        cursor.execute(f"""
            SELECT 
                ROUND(CAST(AVG(rd.review_stars) AS NUMERIC), 2) as average_rating,
                
                -- Individual star counts - FIXED TO INCLUDE ALL RATINGS
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_reviews,
                COUNT(CASE WHEN rd.review_stars = 4 THEN 1 END) as four_star_reviews,
                COUNT(CASE WHEN rd.review_stars = 3 THEN 1 END) as three_star_reviews,
                COUNT(CASE WHEN rd.review_stars = 2 THEN 1 END) as two_star_reviews,
                COUNT(CASE WHEN rd.review_stars = 1 THEN 1 END) as one_star_reviews,
                
                -- Additional metrics
                COUNT(CASE WHEN rd.review_stars >= 4 THEN 1 END) as four_plus_star_reviews,
                MIN(rd.review_received_date) as first_review_date,
                MAX(rd.review_received_date) as latest_review_date
                
            FROM paperworkdetails pd
            LEFT JOIN review_tickets rt ON pd.id = rt.candidate_id AND rt.is_active = true
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE pd.status = 'Active' {date_filter}
        """)
        
        additional_stats = cursor.fetchone()
        
        # Recent activity trends (last 7 days vs previous 7 days)
        cursor.execute(f"""
            SELECT 
                COUNT(CASE WHEN pd.created_at >= CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as new_candidates_7d,
                COUNT(CASE WHEN rt.created_at >= CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as new_requests_7d,
                COUNT(CASE WHEN rd.created_at >= CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as new_reviews_7d,
                COUNT(CASE WHEN pd.created_at BETWEEN CURRENT_DATE - INTERVAL '14 days' AND CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as prev_candidates_7d,
                COUNT(CASE WHEN rt.created_at BETWEEN CURRENT_DATE - INTERVAL '14 days' AND CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as prev_requests_7d,
                COUNT(CASE WHEN rd.created_at BETWEEN CURRENT_DATE - INTERVAL '14 days' AND CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as prev_reviews_7d
            FROM paperworkdetails pd
            LEFT JOIN review_tickets rt ON pd.id = rt.candidate_id AND rt.is_active = true
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE pd.status = 'Active'
        """)
        
        trend_stats = cursor.fetchone()
        
        return {
            'overview': dict(overview_stats) if overview_stats else {},
            'additional_insights': dict(additional_stats) if additional_stats else {},
            'recent_trends': dict(trend_stats) if trend_stats else {},
            'period_days': days
        }
        
    except Exception as e:
        logging.error(f"Error getting overview analytics data: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_bu_wise_analysis_data(days=30, bu_id=None):
    """Get business unit wise analysis - FIXED to include proper recruiter count"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        date_filter = f"AND pd.start_date >= CURRENT_DATE - INTERVAL '{days} days'" if days else ""
        bu_filter = f"AND bu.bu_id = {bu_id}" if bu_id else ""
        
        cursor.execute(f"""
            SELECT 
                bu.bu_id,
                bu.bu_name,
                bu.bu_code,
                
                -- Total starts (candidates)
                COUNT(DISTINCT pd.id) as total_starts,
                
                -- Request sent
                COUNT(DISTINCT CASE WHEN rt.ticket_id IS NOT NULL THEN pd.id END) as requests_sent,
                
                -- Requests not sent
                COUNT(DISTINCT CASE WHEN rt.ticket_id IS NULL THEN pd.id END) as requests_not_sent,
                
                -- Reviews received
                COUNT(DISTINCT CASE WHEN rd.review_id IS NOT NULL THEN pd.id END) as reviews_received,
                
                -- Reviews not received
                COUNT(DISTINCT CASE WHEN rt.ticket_id IS NOT NULL AND rd.review_id IS NULL THEN pd.id END) as reviews_not_received,
                
                -- Calculate percentages
                CASE WHEN COUNT(DISTINCT pd.id) > 0 THEN 
                    ROUND(CAST((COUNT(DISTINCT CASE WHEN rt.ticket_id IS NOT NULL THEN pd.id END) * 100.0 / COUNT(DISTINCT pd.id)) AS NUMERIC), 2) 
                ELSE 0 END as requests_sent_percentage,
                
                CASE WHEN COUNT(DISTINCT pd.id) > 0 THEN 
                    ROUND(CAST((COUNT(DISTINCT CASE WHEN rt.ticket_id IS NULL THEN pd.id END) * 100.0 / COUNT(DISTINCT pd.id)) AS NUMERIC), 2) 
                ELSE 0 END as requests_not_sent_percentage,
                
                CASE WHEN COUNT(DISTINCT pd.id) > 0 THEN 
                    ROUND(CAST((COUNT(DISTINCT CASE WHEN rd.review_id IS NOT NULL THEN pd.id END) * 100.0 / COUNT(DISTINCT pd.id)) AS NUMERIC), 2) 
                ELSE 0 END as reviews_received_percentage,
                
                -- Response rate
                CASE WHEN COUNT(DISTINCT CASE WHEN rt.ticket_id IS NOT NULL THEN pd.id END) > 0 THEN 
                    ROUND(CAST((COUNT(DISTINCT CASE WHEN rd.review_id IS NOT NULL THEN pd.id END) * 100.0 / COUNT(DISTINCT CASE WHEN rt.ticket_id IS NOT NULL THEN pd.id END)) AS NUMERIC), 2) 
                ELSE 0 END as response_rate_percentage,
                
                -- Additional metrics
                ROUND(CAST(AVG(rd.review_stars) AS NUMERIC), 2) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_reviews,
                
                -- FIXED: Count active recruiters properly
                COUNT(DISTINCT CASE WHEN pd.recruiter_name IS NOT NULL THEN pd.recruiter_name END) as active_recruiters
                
            FROM business_units bu
            LEFT JOIN paperworkdetails pd ON bu.bu_id = pd.bu_id AND pd.status = 'Active'
            LEFT JOIN review_tickets rt ON pd.id = rt.candidate_id AND rt.is_active = true
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE bu.is_active = true {date_filter} {bu_filter}
            GROUP BY bu.bu_id, bu.bu_name, bu.bu_code
            HAVING COUNT(pd.id) > 0
            ORDER BY total_starts DESC, response_rate_percentage DESC
        """)
        
        bu_analysis = cursor.fetchall()
        
        # Get BU summary statistics
        cursor.execute(f"""
            SELECT 
                COUNT(DISTINCT bu.bu_id) as total_business_units,
                SUM(CASE WHEN pd.id IS NOT NULL THEN 1 ELSE 0 END) as total_candidates_all_bu,
                ROUND(CAST(AVG(CASE WHEN rt.ticket_id IS NOT NULL AND rd.review_id IS NOT NULL THEN 100.0 ELSE 0 END) AS NUMERIC), 2) as avg_response_rate_all_bu,
                ROUND(CAST(AVG(rd.review_stars) AS NUMERIC), 2) as avg_rating_all_bu
            FROM business_units bu
            LEFT JOIN paperworkdetails pd ON bu.bu_id = pd.bu_id AND pd.status = 'Active'
            LEFT JOIN review_tickets rt ON pd.id = rt.candidate_id AND rt.is_active = true
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE bu.is_active = true {date_filter} {bu_filter}
        """)
        
        summary_stats = cursor.fetchone()
        
        return {
            'bu_analysis': [dict(bu) for bu in bu_analysis],
            'summary': dict(summary_stats) if summary_stats else {},
            'period_days': days,
            'filtered_bu_id': bu_id
        }
        
    except Exception as e:
        logging.error(f"Error getting BU wise analysis data: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_recruiters_by_bu_data(bu_id, days=30):
    """Get recruiters list by business unit - FIXED PostgreSQL functions"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        date_filter = f"AND pd.start_date >= CURRENT_DATE - INTERVAL '{days} days'" if days else ""
        
        cursor.execute(f"""
            SELECT 
                u.user_id,
                u.user_name,
                u.employee_id,
                u.user_email,
                bu.bu_name,
                bu.bu_code,
                
                -- Candidate metrics
                COUNT(pd.id) as total_candidates,
                COUNT(CASE WHEN rt.ticket_id IS NOT NULL THEN 1 END) as requests_sent,
                COUNT(CASE WHEN rd.review_id IS NOT NULL THEN 1 END) as reviews_received,
                
                -- Response rate - FIXED
                CASE WHEN COUNT(CASE WHEN rt.ticket_id IS NOT NULL THEN 1 END) > 0 THEN 
                    ROUND(CAST((COUNT(CASE WHEN rd.review_id IS NOT NULL THEN 1 END) * 100.0 / COUNT(CASE WHEN rt.ticket_id IS NOT NULL THEN 1 END)) AS NUMERIC), 2) 
                ELSE 0 END as response_rate_percentage,
                
                -- Review metrics - FIXED
                ROUND(CAST(AVG(rd.review_stars) AS NUMERIC), 2) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_reviews,
                
                -- Activity metrics
                u.last_login_at,
                COUNT(CASE WHEN rt.created_at >= CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as recent_requests_7d
                
            FROM users u
            JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN paperworkdetails pd ON u.user_name = pd.recruiter_name AND pd.status = 'Active'
            LEFT JOIN review_tickets rt ON pd.id = rt.candidate_id AND rt.recruiter_id = u.user_id AND rt.is_active = true
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE u.bu_id = %s AND u.role = 'recruiter' AND u.is_active = true {date_filter}
            GROUP BY u.user_id, u.user_name, u.employee_id, u.user_email, bu.bu_name, bu.bu_code, u.last_login_at
            ORDER BY total_candidates DESC, response_rate_percentage DESC
        """, (bu_id,))
        
        recruiters = cursor.fetchall()
        
        return {
            'recruiters': [dict(recruiter) for recruiter in recruiters],
            'bu_id': bu_id,
            'period_days': days,
            'total_recruiters': len(recruiters)
        }
        
    except Exception as e:
        logging.error(f"Error getting recruiters by BU data: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)


def get_recruiter_analysis_data(days=30, limit=50, sort_by='response_rate', sort_order='desc', bu_id=None):
    """Get recruiter wise analysis with performance metrics - FIXED PostgreSQL functions"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Filters
        date_filter = f"AND pd.start_date >= CURRENT_DATE - INTERVAL '{days} days'" if days else ""
        bu_filter = f"AND u.bu_id = {bu_id}" if bu_id else ""
        
        # Map sort_by to actual column names
        sort_mapping = {
            'response_rate': 'response_rate_percentage',
            'total_starts': 'total_starts',
            'reviews_received': 'reviews_received',
            'avg_rating': 'avg_rating'
        }
        sort_column = sort_mapping.get(sort_by, 'response_rate_percentage')
        sort_direction = 'DESC' if sort_order.lower() == 'desc' else 'ASC'
        
        # Main query
        cursor.execute(f"""
            SELECT 
                u.user_id,
                u.user_name,
                u.employee_id,
                u.user_email,
                bu.bu_name,
                bf.bf_name,
                
                -- Performance metrics
                COUNT(pd.id) as total_starts,
                COUNT(CASE WHEN rt.ticket_id IS NOT NULL THEN 1 END) as requests_sent,
                COUNT(CASE WHEN rd.review_id IS NOT NULL THEN 1 END) as reviews_received,
                
                -- Response rate
                CASE WHEN COUNT(CASE WHEN rt.ticket_id IS NOT NULL THEN 1 END) > 0 THEN 
                    ROUND(CAST((COUNT(CASE WHEN rd.review_id IS NOT NULL THEN 1 END) * 100.0 
                              / COUNT(CASE WHEN rt.ticket_id IS NOT NULL THEN 1 END)) AS NUMERIC), 2) 
                ELSE 0 END as response_rate_percentage,
                
                -- Rating metrics
                ROUND(CAST(AVG(rd.review_stars) AS NUMERIC), 2) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_reviews,
                COUNT(CASE WHEN rd.review_stars = 4 THEN 1 END) as four_star_reviews,
                COUNT(CASE WHEN rd.review_stars <= 2 THEN 1 END) as low_star_reviews,
                
                -- Additional insights
                u.last_login_at,
                COUNT(CASE WHEN rt.created_at >= CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as recent_activity_7d,
                COUNT(CASE WHEN rt.ticket_id IS NULL THEN 1 END) as requests_not_sent,
                
                -- Comments for not requested reviews
                COUNT(cc.comment_id) as total_comments,
                COUNT(CASE WHEN cc.comment_type = 'no_review_request' THEN 1 END) as no_review_comments
                
            FROM users u
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            LEFT JOIN paperworkdetails pd 
                   ON TRIM(SPLIT_PART(pd.recruiter_name, '-', 2)) = u.employee_id::TEXT
                  AND pd.status = 'Active'
            LEFT JOIN review_tickets rt ON pd.id = rt.candidate_id AND rt.recruiter_id = u.user_id AND rt.is_active = true
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            LEFT JOIN candidate_comments cc ON pd.id = cc.candidate_id AND cc.recruiter_id = u.user_id AND cc.is_active = true
            WHERE u.role = 'recruiter' AND u.is_active = true {date_filter} {bu_filter}
            GROUP BY u.user_id, u.user_name, u.employee_id, u.user_email, bu.bu_name, bf.bf_name, u.last_login_at
            HAVING COUNT(pd.id) > 0
            ORDER BY {sort_column} {sort_direction}
            LIMIT %s
        """, (limit,))
        
        recruiters_analysis = cursor.fetchall()
        
        return {
            'recruiters': [dict(recruiter) for recruiter in recruiters_analysis],
            'filters': {
                'period_days': days,
                'limit': limit,
                'sort_by': sort_by,
                'sort_order': sort_order,
                'bu_id': bu_id
            },
            'total_records': len(recruiters_analysis)
        }
        
    except Exception as e:
        logging.error(f"Error getting recruiter analysis data: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_top_performers_data(days=30, category='response_rate'):
    """Get top 5 performers in different categories - FIXED PostgreSQL functions"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        date_filter = f"AND pd.start_date >= CURRENT_DATE - INTERVAL '{days} days'" if days else ""
        
        # Category-specific queries
        category_queries = {
            'response_rate': 'response_rate_percentage DESC, reviews_received DESC',
            'reviews_received': 'reviews_received DESC, avg_rating DESC',
            'total_starts': 'total_starts DESC, response_rate_percentage DESC',
            'avg_rating': 'avg_rating DESC, reviews_received DESC'
        }
        
        order_clause = category_queries.get(category, category_queries['response_rate'])
        print("order_clause",order_clause)
        
        cursor.execute(f"""
            SELECT 
                u.user_id,
                u.user_name,
                u.employee_id,
                bu.bu_name,
                
                COUNT(pd.id) as total_starts,
                COUNT(CASE WHEN rt.ticket_id IS NOT NULL THEN 1 END) as requests_sent,
                COUNT(CASE WHEN rd.review_id IS NOT NULL THEN 1 END) as reviews_received,
                
                -- Response rate - FIXED
                CASE WHEN COUNT(CASE WHEN rt.ticket_id IS NOT NULL THEN 1 END) > 0 THEN 
                    ROUND(CAST((COUNT(CASE WHEN rd.review_id IS NOT NULL THEN 1 END) * 100.0 / COUNT(CASE WHEN rt.ticket_id IS NOT NULL THEN 1 END)) AS NUMERIC), 2) 
                ELSE 0 END as response_rate_percentage,
                
                -- Average rating - FIXED
                COALESCE(ROUND(CAST(AVG(rd.review_stars) AS NUMERIC), 2), 0) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_reviews
                
            FROM users u
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN paperworkdetails pd ON u.user_name = pd.recruiter_name AND pd.status = 'Active'
            LEFT JOIN review_tickets rt ON pd.id = rt.candidate_id AND rt.recruiter_id = u.user_id AND rt.is_active = true
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE u.role = 'recruiter' AND u.is_active = true {date_filter}
            GROUP BY u.user_id, u.user_name, u.employee_id, bu.bu_name
            HAVING COUNT(pd.id) >= 3  -- Minimum threshold for meaningful comparison
            ORDER BY {order_clause}
            LIMIT 5
        """)
        
        top_performers = cursor.fetchall()
        
        return {
            'top_performers': [dict(performer) for performer in top_performers],
            'category': category,
            'period_days': days
        }
        
    except Exception as e:
        logging.error(f"Error getting top performers data: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)


def get_comments_analytics_data(days=30, bu_id=None, recruiter_id=None):
    """Get comments analytics for unrequested reviews - FIXED PostgreSQL functions"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Main query filters (use cc/u alias)
        date_filter = f"AND cc.created_at >= CURRENT_DATE - INTERVAL '{days} days'" if days else ""
        bu_filter = f"AND u.bu_id = {bu_id}" if bu_id else ""
        recruiter_filter = f"AND cc.recruiter_id = {recruiter_id}" if recruiter_id else ""
        
        # Subquery filters (use c2 alias instead of cc)
        date_filter_sub = f"AND c2.created_at >= CURRENT_DATE - INTERVAL '{days} days'" if days else ""
        
        # Comments summary statistics
        cursor.execute(f"""
            SELECT 
                COUNT(DISTINCT cc.comment_id) as total_comments,
                COUNT(DISTINCT cc.candidate_id) as candidates_with_comments,
                COUNT(DISTINCT cc.recruiter_id) as recruiters_with_comments,
                
                -- Comment type breakdown
                COUNT(CASE WHEN cc.comment_type = 'no_review_request' THEN 1 END) as no_review_request_comments,
                COUNT(CASE WHEN cc.comment_type = 'general' THEN 1 END) as general_comments,
                COUNT(CASE WHEN cc.comment_type = 'ticket_follow_up' THEN 1 END) as ticket_followup_comments,
                
                -- Comment reason breakdown
                COUNT(CASE WHEN cc.comment_reason = 'candidate_terminated' THEN 1 END) as candidate_terminated,
                COUNT(CASE WHEN cc.comment_reason = 'project_cancelled' THEN 1 END) as project_cancelled,
                COUNT(CASE WHEN cc.comment_reason = 'poor_performance' THEN 1 END) as poor_performance,
                COUNT(CASE WHEN cc.comment_reason = 'client_feedback_negative' THEN 1 END) as client_feedback_negative,
                COUNT(CASE WHEN cc.comment_reason = 'other' THEN 1 END) as other_reasons
                
            FROM candidate_comments cc
            JOIN users u ON cc.recruiter_id = u.user_id
            WHERE cc.is_active = true {date_filter} {bu_filter} {recruiter_filter}
        """)
        
        comments_summary = cursor.fetchone()
        
        # Top reasons for not requesting reviews - FIXED percentage calculation
        cursor.execute(f"""
            SELECT 
                cc.comment_reason,
                COUNT(*) as count,
                ROUND(
                    CAST( (COUNT(*) * 100.0 / GREATEST((
                        SELECT COUNT(*) 
                        FROM candidate_comments c2
                        WHERE c2.is_active = true {date_filter_sub}
                    ), 1)) AS NUMERIC), 2
                ) as percentage
            FROM candidate_comments cc
            JOIN users u ON cc.recruiter_id = u.user_id
            WHERE cc.is_active = true 
              AND cc.comment_type = 'no_review_request' 
              {date_filter} {bu_filter} {recruiter_filter}
            GROUP BY cc.comment_reason
            ORDER BY count DESC
        """)
        
        top_reasons = cursor.fetchall()
        
        # BU wise comment distribution
        cursor.execute(f"""
            SELECT 
                bu.bu_name,
                bu.bu_code,
                COUNT(cc.comment_id) as comment_count,
                COUNT(DISTINCT cc.candidate_id) as candidates_count,
                COUNT(DISTINCT cc.recruiter_id) as recruiters_count
            FROM candidate_comments cc
            JOIN users u ON cc.recruiter_id = u.user_id
            JOIN business_units bu ON u.bu_id = bu.bu_id
            WHERE cc.is_active = true {date_filter} {recruiter_filter}
            GROUP BY bu.bu_name, bu.bu_code
            ORDER BY comment_count DESC
        """)
        
        bu_distribution = cursor.fetchall()
        
        return {
            'summary': dict(comments_summary) if comments_summary else {},
            'top_reasons': [dict(reason) for reason in top_reasons],
            'bu_distribution': [dict(bu) for bu in bu_distribution],
            'filters': {
                'period_days': days,
                'bu_id': bu_id,
                'recruiter_id': recruiter_id
            }
        }
        
    except Exception as e:
        logging.error(f"Error getting comments analytics data: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)


def get_detailed_comments_data(page=1, per_page=50, days=30, bu_id=None, recruiter_id=None, comment_type=None, comment_reason=None):
    """Get detailed comments list with pagination - No ROUND issues here"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build filters
        filters = ["cc.is_active = true"]
        params = []
        
        if days:
            filters.append(f"cc.created_at >= CURRENT_DATE - INTERVAL %s")
            params.append(f"{days} days")
        
        if bu_id:
            filters.append("u.bu_id = %s")
            params.append(bu_id)
        
        if recruiter_id:
            filters.append("cc.recruiter_id = %s")
            params.append(recruiter_id)
        
        if comment_type:
            filters.append("cc.comment_type = %s")
            params.append(comment_type)
        
        if comment_reason:
            filters.append("cc.comment_reason = %s")
            params.append(comment_reason)
        
        where_clause = "WHERE " + " AND ".join(filters) if filters else ""
        
        # Get total count
        cursor.execute(f"""
            SELECT COUNT(*) as total_count
            FROM candidate_comments cc
            JOIN users u ON cc.recruiter_id = u.user_id
            JOIN paperworkdetails pd ON cc.candidate_id = pd.id
            {where_clause}
        """, params)
        
        total_count = cursor.fetchone()['total_count']
        
        # Calculate pagination
        offset = (page - 1) * per_page
        total_pages = (total_count + per_page - 1) // per_page
        
        # Get detailed comments
        cursor.execute(f"""
            SELECT 
                cc.comment_id,
                cc.candidate_id,
                cc.comment_text,
                cc.comment_reason,
                cc.comment_type,
                cc.created_at,
                cc.updated_at,
                
                -- Recruiter details
                u.user_name as recruiter_name,
                u.employee_id as recruiter_employee_id,
                u.user_email as recruiter_email,
                
                -- Candidate details
                pd.cfirstname,
                pd.clastname,
                pd.cemail,
                pd.client,
                pd.job_title,
                pd.start_date,
                pd.end_date,
                
                -- Business unit
                bu.bu_name,
                bu.bu_code,
                
                -- Related ticket info (if any)
                rt.ticket_number,
                rt.ticket_status,
                cc.related_ticket_id
                
            FROM candidate_comments cc
            JOIN users u ON cc.recruiter_id = u.user_id
            JOIN paperworkdetails pd ON cc.candidate_id = pd.id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN review_tickets rt ON cc.related_ticket_id = rt.ticket_id
            {where_clause}
            ORDER BY cc.created_at DESC
            LIMIT %s OFFSET %s
        """, params + [per_page, offset])
        
        comments = cursor.fetchall()
        
        return {
            'comments': [dict(comment) for comment in comments],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total_pages': total_pages,
                'total_count': total_count,
                'has_next': page < total_pages,
                'has_prev': page > 1
            },
            'filters': {
                'days': days,
                'bu_id': bu_id,
                'recruiter_id': recruiter_id,
                'comment_type': comment_type,
                'comment_reason': comment_reason
            }
        }
        
    except Exception as e:
        logging.error(f"Error getting detailed comments data: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_candidate_comments_details_data(page=1, per_page=50, start_date=None, end_date=None, 
                                        candidate_id=None, recruiter_id=None, comment_reason=None):
    """Get candidate comments with full details for display - FIXED for BU mapping"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build filters
        filters = ["cc.is_active = true"]
        params = []
        
        if start_date:
            filters.append("cc.created_at >= %s")
            params.append(start_date)
        
        if end_date:
            filters.append("cc.created_at <= %s")
            params.append(end_date)
        
        if candidate_id:
            filters.append("cc.candidate_id = %s")
            params.append(candidate_id)
        
        if recruiter_id:
            filters.append("cc.recruiter_id = %s")
            params.append(recruiter_id)
        
        if comment_reason:
            filters.append("cc.comment_reason = %s")
            params.append(comment_reason)
        
        where_clause = "WHERE " + " AND ".join(filters) if filters else ""
        
        # Get total count
        cursor.execute(f"""
            SELECT COUNT(*) as total_count
            FROM candidate_comments cc
            {where_clause}
        """, params)
        
        total_count = cursor.fetchone()['total_count']
        
        # Calculate pagination
        offset = (page - 1) * per_page
        total_pages = (total_count + per_page - 1) // per_page
        
        # Get detailed comments with proper BU and recruiter info
        cursor.execute(f"""
            SELECT 
                cc.comment_id,
                cc.comment_text as comment,
                cc.comment_reason as reason,
                cc.comment_type,
                cc.created_at,
                
                -- Business unit from candidate's record
                bu.bu_name as business_unit,
                
                -- Recruiter who left comment
                u.user_name as recruiter_name,
                u.employee_id as recruiter_employee_id,
                
                -- Candidate this comment is for
                CONCAT(pd.cfirstname, ' ', pd.clastname) as candidate_name,
                pd.job_title,
                pd.client,
                pd.start_date,
                
                -- Additional context for frontend
                pd.id as candidate_id,
                u.user_id as recruiter_id
                
            FROM candidate_comments cc
            LEFT JOIN users u ON cc.recruiter_id = u.user_id
            LEFT JOIN paperworkdetails pd ON cc.candidate_id = pd.id
            LEFT JOIN business_units bu ON pd.bu_id = bu.bu_id
            {where_clause}
            ORDER BY cc.created_at DESC
            LIMIT %s OFFSET %s
        """, params + [per_page, offset])
        
        comments = cursor.fetchall()
        
        return {
            'comments': [dict(comment) for comment in comments],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total_pages': total_pages,
                'total_count': total_count,
                'has_next': page < total_pages,
                'has_prev': page > 1
            }
        }
        
    except Exception as e:
        logging.error(f"Error getting candidate comments details: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_top_performing_recruiters_data(start_date=None, end_date=None, bu_id=None):
    """Get top 5 performers based on review count and quality - FIXED"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build filters
        filters = ["u.role = 'recruiter'", "u.is_active = true"]
        params = []
        
        if start_date:
            filters.append("pd.start_date >= %s")
            params.append(start_date)
        
        if end_date:
            filters.append("pd.start_date <= %s")
            params.append(end_date)
        
        if bu_id:
            filters.append("u.bu_id = %s")
            params.append(bu_id)
        
        where_clause = "WHERE " + " AND ".join(filters) if filters else ""
        
        # Get top performers sorted by review count and quality
        cursor.execute(f"""
            SELECT 
                u.user_id as recruiter_id,
                u.user_name as name,
                u.employee_id,
                bu.bu_name as business_unit,
                
                -- Metrics object for frontend
                COUNT(DISTINCT pd.id) as total_starts,
                COUNT(DISTINCT CASE WHEN rd.review_id IS NOT NULL THEN pd.id END) as reviews_received,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_reviews,
                COUNT(CASE WHEN rd.review_stars = 4 THEN 1 END) as four_star_reviews,
                
                -- Calculate high quality reviews (4-5 stars)
                COUNT(CASE WHEN rd.review_stars >= 4 THEN 1 END) as high_quality_reviews,
                
                -- Average rating
                COALESCE(ROUND(CAST(AVG(rd.review_stars) AS NUMERIC), 2), 0) as avg_rating,
                
                -- Response rate
                CASE WHEN COUNT(DISTINCT CASE WHEN rt.ticket_id IS NOT NULL THEN pd.id END) > 0 THEN 
                    ROUND(CAST((COUNT(DISTINCT CASE WHEN rd.review_id IS NOT NULL THEN pd.id END) * 100.0 / 
                               COUNT(DISTINCT CASE WHEN rt.ticket_id IS NOT NULL THEN pd.id END)) AS NUMERIC), 2) 
                ELSE 0 END as response_rate
                
            FROM users u
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN paperworkdetails pd ON 
                (pd.recruiter_name = u.user_name OR 
                 pd.recruiter_name LIKE '%' || u.employee_id || '%')
                AND pd.status = 'Active'
            LEFT JOIN review_tickets rt ON pd.id = rt.candidate_id AND rt.is_active = true
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            {where_clause}
            GROUP BY u.user_id, u.user_name, u.employee_id, bu.bu_name
            HAVING COUNT(DISTINCT pd.id) >= 1
            ORDER BY 
                reviews_received DESC,  -- Primary: Most reviews
                high_quality_reviews DESC,  -- Secondary: Most 4-5 star reviews
                avg_rating DESC  -- Tertiary: Highest average
            LIMIT 5
        """, params)
        
        top_performers = cursor.fetchall()
        
        # Format for frontend with metrics object
        formatted_performers = []
        for idx, performer in enumerate(top_performers):
            formatted_performers.append({
                'rank': idx + 1,
                'recruiter_id': performer['recruiter_id'],
                'name': performer['name'],
                'employee_id': performer['employee_id'],
                'business_unit': performer['business_unit'],
                'metrics': {
                    'total_starts': performer['total_starts'],
                    'reviews_received': performer['reviews_received'],
                    'high_quality_reviews': performer['high_quality_reviews'],
                    'avg_rating': float(performer['avg_rating']) if performer['avg_rating'] else 0.0,
                    'response_rate': float(performer['response_rate']) if performer['response_rate'] else 0.0,
                    'total_stars': performer['reviews_received']  # For backward compatibility
                }
            })
        
        return {
            'top_performers': formatted_performers,
            'filters': {
                'start_date': start_date,
                'end_date': end_date,
                'bu_id': bu_id
            }
        }
        
    except Exception as e:
        logging.error(f"Error getting top performing recruiters: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

# Add these functions to your existing adminDatabase.py file

# Fixed versions of the functions for adminDatabase.py

# Fixed versions of the functions for adminDatabase.py

def get_all_candidate_comments_with_details(candidate_id=None, recruiter_id=None, 
                                           start_date=None, end_date=None, 
                                           comment_reason=None, page=1, per_page=50):
    """
    Get all candidate comments with full details including BU information
    This function properly maps comments to business units
    """
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build filters
        filters = ["cc.is_active = true"]
        params = []
        
        if start_date:
            filters.append("cc.created_at >= %s")
            params.append(start_date)
        
        if end_date:
            filters.append("cc.created_at <= %s")
            params.append(end_date)
        
        if candidate_id:
            filters.append("cc.candidate_id = %s")
            params.append(candidate_id)
        
        if recruiter_id:
            filters.append("cc.recruiter_id = %s")
            params.append(recruiter_id)
        
        if comment_reason:
            filters.append("cc.comment_reason = %s")
            params.append(comment_reason)
        
        where_clause = "WHERE " + " AND ".join(filters) if filters else ""
        
        # Get total count
        count_query = f"""
            SELECT COUNT(*) as total_count
            FROM candidate_comments cc
            {where_clause}
        """
        cursor.execute(count_query, params)
        
        count_result = cursor.fetchone()
        total_count = count_result['total_count'] if count_result else 0
        
        # Calculate pagination
        offset = (page - 1) * per_page
        total_pages = max(1, (total_count + per_page - 1) // per_page)
        
        # Get detailed comments with proper BU mapping
        detail_query = f"""
            SELECT 
                cc.comment_id,
                cc.comment_text as comment,
                cc.comment_reason as reason,
                cc.comment_type,
                cc.created_at,
                
                -- Business unit from candidate's record
                COALESCE(bu.bu_name, 'Unknown') as business_unit,
                
                -- Recruiter who left comment
                u.user_name as recruiter_name,
                u.user_id as recruiter_id,
                
                -- Candidate info
                COALESCE(pd.cfirstname || ' ' || pd.clastname, 'Unknown') as candidate_name,
                COALESCE(pd.job_title, '') as job_title,
                COALESCE(pd.client, '') as client,
                pd.start_date
                
            FROM candidate_comments cc
            LEFT JOIN users u ON cc.recruiter_id = u.user_id
            LEFT JOIN paperworkdetails pd ON cc.candidate_id = pd.id
            LEFT JOIN business_units bu ON pd.bu_id = bu.bu_id
            {where_clause}
            ORDER BY cc.created_at DESC
            LIMIT %s OFFSET %s
        """
        
        cursor.execute(detail_query, params + [per_page, offset])
        comments = cursor.fetchall()
        
        # Format comments for frontend
        formatted_comments = []
        for comment in comments:
            formatted_comments.append({
                'comment_id': comment.get('comment_id'),
                'comment': comment.get('comment', ''),
                'reason': comment.get('reason', 'Other'),
                'comment_type': comment.get('comment_type'),
                'created_at': comment.get('created_at'),
                'business_unit': comment.get('business_unit', 'Unknown'),
                'who_left_comment': {
                    'recruiter_name': comment.get('recruiter_name', 'Unknown'),
                    'recruiter_id': comment.get('recruiter_id')
                },
                'for_which_candidate': {
                    'name': comment.get('candidate_name', 'Unknown'),
                    'job_title': comment.get('job_title', ''),
                    'business_unit': comment.get('business_unit', 'Unknown')
                }
            })
        
        return {
            'success': True,
            'data': {
                'comments': formatted_comments,
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total_pages': total_pages,
                    'total_count': total_count,
                    'has_next': page < total_pages,
                    'has_prev': page > 1
                }
            }
        }
        
    except Exception as e:
        logging.error(f"Error getting candidate comments details: {str(e)}")
        logging.error(f"Traceback: {traceback.format_exc()}")
        return {
            'success': False,
            'message': f"Database error: {str(e)}",
            'data': {
                'comments': [],
                'pagination': {
                    'page': 1,
                    'per_page': per_page,
                    'total_pages': 1,
                    'total_count': 0,
                    'has_next': False,
                    'has_prev': False
                }
            }
        }
    finally:
        if cursor:
            cursor.close()
        admin_db_manager.put_connection(connection)

# def get_recruiter_performance_full(bu_id=None, start_date=None, end_date=None, 
#                                    page=1, per_page=50):
#     """
#     Get full recruiter performance with expandable details
#     Includes header info and detailed review list
#     """
#     connection = admin_db_manager.get_connection()
#     cursor = None
#     try:
#         cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
#         # Filters
#         user_filters = ["u.role = 'recruiter'", "u.is_active = true"]
#         params = []
        
#         if bu_id:
#             user_filters.append("u.bu_id = %s")
#             params.append(bu_id)
        
#         # Join conditions
#         join_conditions = ["pd.status = 'Active'"]
        
#         if start_date:
#             join_conditions.append("pd.start_date >= %s")
#             params.append(start_date)
        
#         if end_date:
#             join_conditions.append("pd.start_date <= %s")
#             params.append(end_date)
        
#         user_where_clause = "WHERE " + " AND ".join(user_filters)
#         join_condition_str = " AND ".join(join_conditions)
        
#         # Pagination
#         offset = (page - 1) * per_page
#         params_with_pagination = params + [per_page, offset]
        
#         recruiter_query = f"""
#             SELECT 
#                 u.user_id as recruiter_id,
#                 u.user_name as recruiter_name,
#                 u.employee_id,
#                 COALESCE(u.user_email, '') as email,
#                 COALESCE(bu.bu_name, 'Unknown') as business_unit,
#                 COALESCE(bf.bf_name, '') as business_function,
                
#                 COUNT(DISTINCT pd.id) as total_starts,
#                 COUNT(DISTINCT CASE WHEN rd.review_id IS NOT NULL THEN pd.id END) as total_reviews_received,
#                 COALESCE(ROUND(CAST(AVG(rd.review_stars) AS NUMERIC), 2), 0) as avg_rating,
#                 COALESCE(SUM(CASE WHEN rd.review_stars IS NOT NULL THEN rd.review_stars ELSE 0 END), 0) as total_stars
                
#             FROM users u
#             LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
#             LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
#             LEFT JOIN paperworkdetails pd ON 
#                 (pd.recruiter_name = u.user_name OR 
#                  pd.recruiter_name LIKE '%' || u.employee_id::text || '%')
#                 AND {join_condition_str}
#             LEFT JOIN review_tickets rt ON pd.id = rt.candidate_id AND rt.is_active = true
#             LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
#             {user_where_clause}
#             GROUP BY u.user_id, u.user_name, u.employee_id, u.user_email, bu.bu_name, bf.bf_name
#             HAVING COUNT(DISTINCT pd.id) > 0
#             ORDER BY total_reviews_received DESC, avg_rating DESC
#             LIMIT %s OFFSET %s
#         """
        
#         logging.debug(f"Recruiter Query: {recruiter_query}")
#         logging.debug(f"Params: {params_with_pagination}")
        
#         cursor.execute(recruiter_query, params_with_pagination)
#         recruiters = cursor.fetchall()
        
#         if not recruiters:
#             return {
#                 'success': True,
#                 'data': {
#                     'recruiters': [],
#                     'pagination': {
#                         'page': page,
#                         'per_page': per_page,
#                         'total_count': 0,
#                         'has_next': False,
#                         'has_prev': False
#                     }
#                 }
#             }
        
#         formatted_recruiters = []
#         for recruiter in recruiters:
#             recruiter_dict = dict(recruiter) if recruiter else {}
            
#             if recruiter_dict.get('recruiter_id'):
#                 detail_query = """
#                     SELECT 
#                         rd.review_id,
#                         COALESCE(pd.cfirstname, '') || ' ' || COALESCE(pd.clastname, '') as candidate_name,
#                         pd.job_title,
#                         rd.review_stars as stars,
#                         rd.review_message,
#                         rd.review_received_date
#                     FROM review_details rd
#                     JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
#                     JOIN paperworkdetails pd ON rt.candidate_id = pd.id
#                     WHERE rt.recruiter_id = %s
#                     AND rd.review_stars IS NOT NULL
#                     ORDER BY rd.review_received_date DESC
#                     LIMIT 100
#                 """
#                 cursor.execute(detail_query, (recruiter_dict['recruiter_id'],))
#                 details = cursor.fetchall()
                
#                 formatted_recruiters.append({
#                     'header': recruiter_dict,
#                     'details': [dict(detail) for detail in details] if details else []
#                 })
#             else:
#                 formatted_recruiters.append({
#                     'header': recruiter_dict,
#                     'details': []
#                 })
        
#         return {
#             'success': True,
#             'data': {
#                 'recruiters': formatted_recruiters,
#                 'pagination': {
#                     'page': page,
#                     'per_page': per_page,
#                     'total_count': len(formatted_recruiters),
#                     'has_next': len(recruiters) == per_page,
#                     'has_prev': page > 1
#                 }
#             }
#         }
        
#     except Exception as e:
#         logging.error(f"Error getting recruiter performance full: {str(e)}")
#         logging.error(f"Traceback: {traceback.format_exc()}")
#         return {
#             'success': False,
#             'message': f"Database error: {str(e)}",
#             'data': {
#                 'recruiters': [],
#                 'pagination': {
#                     'page': page,
#                     'per_page': per_page,
#                     'total_count': 0,
#                     'has_next': False,
#                     'has_prev': False
#                 }
#             }
#         }
#     finally:
#         if cursor:
#             cursor.close()
#         admin_db_manager.put_connection(connection)


# def get_top_5_performers(start_date=None, end_date=None, bu_id=None):
#     """
#     Get top 5 performers based on review count and quality
#     Sorted by: 1) Total reviews, 2) High quality reviews (4-5 stars), 3) Average rating
#     """
#     connection = admin_db_manager.get_connection()
#     cursor = None
#     try:
#         cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
#         user_filters = ["u.role = 'recruiter'", "u.is_active = true"]
#         params = []
        
#         if bu_id:
#             user_filters.append("u.bu_id = %s")
#             params.append(bu_id)
        
#         user_where_clause = "WHERE " + " AND ".join(user_filters)
        
#         join_conditions = ["pd.status = 'Active'"]
        
#         if start_date:
#             join_conditions.append("pd.start_date >= %s")
#             params.append(start_date)
        
#         if end_date:
#             join_conditions.append("pd.start_date <= %s")
#             params.append(end_date)
        
#         join_condition_str = " AND ".join(join_conditions)
        
#         query = f"""
#             SELECT 
#                 u.user_id as recruiter_id,
#                 u.user_name as name,
#                 u.employee_id,
#                 COALESCE(bu.bu_name, 'Unknown') as business_unit,
                
#                 COUNT(DISTINCT CASE WHEN rd.review_id IS NOT NULL THEN pd.id END) as reviews_received,
#                 COUNT(CASE WHEN rd.review_stars >= 4 THEN 1 END) as high_quality_reviews,
#                 COALESCE(ROUND(CAST(AVG(rd.review_stars) AS NUMERIC), 2), 0) as avg_rating,
                
#                 CASE WHEN COUNT(DISTINCT CASE WHEN rt.ticket_id IS NOT NULL THEN pd.id END) > 0 THEN 
#                     ROUND(CAST((COUNT(DISTINCT CASE WHEN rd.review_id IS NOT NULL THEN pd.id END) * 100.0 / 
#                                COUNT(DISTINCT CASE WHEN rt.ticket_id IS NOT NULL THEN pd.id END)) AS NUMERIC), 2) 
#                 ELSE 0 END as response_rate,
                
#                 COUNT(DISTINCT pd.id) as total_starts
#             FROM users u
#             LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
#             LEFT JOIN paperworkdetails pd ON 
#                 (pd.recruiter_name = u.user_name OR 
#                  pd.recruiter_name LIKE '%' || u.employee_id::text || '%')
#                 AND {join_condition_str}
#             LEFT JOIN review_tickets rt ON pd.id = rt.candidate_id AND rt.is_active = true
#             LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
#             {user_where_clause}
#             GROUP BY u.user_id, u.user_name, u.employee_id, bu.bu_name
#             HAVING COUNT(DISTINCT pd.id) >= 1
#             ORDER BY reviews_received DESC, high_quality_reviews DESC, avg_rating DESC
#             LIMIT 5
#         """
        
#         logging.debug(f"Top Performers Query: {query}")
#         logging.debug(f"Params: {params}")
        
#         cursor.execute(query, params)
#         top_performers = cursor.fetchall()
        
#         formatted_performers = []
#         for idx, performer in enumerate(top_performers or []):
#             performer_dict = dict(performer) if performer else {}
#             formatted_performers.append({
#                 'rank': idx + 1,
#                 'recruiter_id': performer_dict.get('recruiter_id'),
#                 'name': performer_dict.get('name', 'Unknown'),
#                 'user_name': performer_dict.get('name', 'Unknown'),
#                 'employee_id': performer_dict.get('employee_id'),
#                 'business_unit': performer_dict.get('business_unit', 'Unknown'),
#                 'metrics': {
#                     'total_starts': int(performer_dict.get('total_starts', 0)),
#                     'reviews_received': int(performer_dict.get('reviews_received', 0)),
#                     'high_quality_reviews': int(performer_dict.get('high_quality_reviews', 0)),
#                     'avg_rating': float(performer_dict.get('avg_rating', 0)),
#                     'response_rate': float(performer_dict.get('response_rate', 0)),
#                 }
#             })
        
#         return {
#             'success': True,
#             'data': {
#                 'top_performers': formatted_performers
#             }
#         }
        
#     except Exception as e:
#         logging.error(f"Error getting top 5 performers: {str(e)}")
#         logging.error(f"Traceback: {traceback.format_exc()}")
#         return {
#             'success': True,
#             'data': {
#                 'top_performers': []
#             }
#         }
#     finally:
#         if cursor:
#             cursor.close()
#         admin_db_manager.put_connection(connection)


# Also make sure you have this import at the top of your adminDatabase.py file:
# ===============================================
# ADMIN USER MANAGEMENT FUNCTIONS
# ===============================================



def get_all_users_admin(raw_filters):
    """Get all users with admin filtering capabilities - COMPLETELY REWRITTEN"""
    connection = None
    cursor = None
    
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Validate and clean parameters
        filters = validate_database_params(raw_filters)
        print(f"DEBUG: Database function received validated filters: {filters}")
        
        # Build base query
        base_query = """
            SELECT u.user_id, u.user_name, u.user_email, u.employee_id, u.role, 
                   u.is_active, u.created_at, u.updated_at, u.last_login_at,
                   u.geo_id, u.bu_id, u.bf_id, u.team_id,
                   COALESCE(g.geo_name, 'N/A') as geo_name, 
                   COALESCE(g.geo_code, 'N/A') as geo_code, 
                   COALESCE(bu.bu_name, 'N/A') as bu_name, 
                   COALESCE(bf.bf_name, 'N/A') as bf_name, 
                   COALESCE(t.team_name, 'N/A') as team_name
            FROM users u
            LEFT JOIN geo_locations g ON u.geo_id = g.geo_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id  
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            WHERE 1=1
        """
        
        params = []
        conditions = []
        
        # Apply filters
        if filters.get('search'):
            conditions.append("""(
                COALESCE(u.user_name, '') ILIKE %s OR 
                COALESCE(u.user_email, '') ILIKE %s OR 
                COALESCE(u.employee_id, '') ILIKE %s
            )""")
            search_term = f"%{filters['search']}%"
            params.extend([search_term, search_term, search_term])

        if filters.get('role'):
            conditions.append("u.role = %s")
            params.append(filters['role'])

        if filters.get('status'):
            if filters['status'].lower() == 'active':
                conditions.append("u.is_active = true")
            elif filters['status'].lower() == 'inactive':
                conditions.append("u.is_active = false")

        # Numeric filters
        for filter_key, column in [('bu_id', 'u.bu_id'), ('bf_id', 'u.bf_id'), ('geo_id', 'u.geo_id')]:
            if filters.get(filter_key):
                conditions.append(f"{column} = %s")
                params.append(filters[filter_key])

        # Apply conditions
        if conditions:
            base_query += " AND " + " AND ".join(conditions)

        # Count query
        count_query = f"SELECT COUNT(*) as count FROM users u WHERE 1=1"
        if conditions:
            count_query += " AND " + " AND ".join(conditions)

        # Execute count
        count_result = safe_execute_with_retry(cursor, count_query, params, 'fetchone')
        total_count = count_result['count'] if count_result else 0
        
        print(f"DEBUG: Total count found: {total_count}")

        # If no results, check if database has any users at all
        if total_count == 0:
            cursor.execute("SELECT COUNT(*) as count FROM users")
            total_users = cursor.fetchone()
            print(f"DEBUG: Total users in database: {total_users['count'] if total_users else 0}")

        # Add pagination
        page = filters.get('page', 1)
        limit = filters.get('limit', 20)
        offset = (page - 1) * limit

        base_query += " ORDER BY u.created_at DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        # Execute main query
        users = safe_execute_with_retry(cursor, base_query, params, 'fetchall')
        print(f"DEBUG: Query returned {len(users or [])} users")

        # Add stats for each user
        users_with_stats = []
        for user in users or []:
            user_dict = dict(user)

            # Get ticket count
            try:
                cursor.execute("SELECT COUNT(*) as cnt FROM review_tickets WHERE recruiter_id = %s AND is_active = true", 
                              [user['user_id']])
                ticket_result = cursor.fetchone()
                user_dict['total_tickets'] = ticket_result['cnt'] if ticket_result else 0
            except Exception as e:
                print(f"DEBUG: Error getting tickets for user {user['user_id']}: {e}")
                user_dict['total_tickets'] = 0

            # Get review stats
            try:
                cursor.execute("""
                    SELECT COUNT(rd.review_id) as cnt, 
                           COALESCE(AVG(rd.review_stars::numeric), 0) as avg_rating
                    FROM review_details rd 
                    JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id 
                    WHERE rt.recruiter_id = %s AND rt.is_active = true
                """, [user['user_id']])
                review_result = cursor.fetchone()
                if review_result:
                    user_dict['total_reviews'] = int(review_result['cnt'] or 0)
                    user_dict['avg_rating'] = float(review_result['avg_rating'] or 0)
                else:
                    user_dict['total_reviews'] = 0
                    user_dict['avg_rating'] = 0.0
            except Exception as e:
                print(f"DEBUG: Error getting reviews for user {user['user_id']}: {e}")
                user_dict['total_reviews'] = 0
                user_dict['avg_rating'] = 0.0

            users_with_stats.append(user_dict)

        total_pages = max(1, (total_count + limit - 1) // limit) if total_count > 0 else 1

        result = {
            'users': users_with_stats,
            'pagination': {
                'page': page,
                'limit': limit,
                'total_count': total_count,
                'total_pages': total_pages
            }
        }
        
        print(f"DEBUG: Returning {len(users_with_stats)} users")
        return result

    except Exception as e:
        logging.error(f"Error in get_all_users_admin: {e}", exc_info=True)
        print(f"DEBUG: Exception in database function: {e}")
        return {
            'users': [],
            'pagination': {
                'page': 1,
                'limit': 20,
                'total_count': 0,
                'total_pages': 1
            }
        }
    finally:
        if cursor:
            cursor.close()
        if connection:
            admin_db_manager.put_connection(connection)

def get_user_activity_logs_admin(user_id, limit=100, activity_type=None):
    """Get user activity logs for admin review"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        query = """
            SELECT ual.*, u.user_name, u.employee_id
            FROM user_activity_logs ual
            JOIN users u ON ual.user_id = u.user_id
            WHERE ual.user_id = %s
        """
        params = [user_id]
        
        if activity_type:
            query += " AND ual.activity_type = %s"
            params.append(activity_type)
        
        query += " ORDER BY ual.created_at DESC LIMIT %s"
        params.append(limit)
        
        cursor.execute(query, params)
        logs = cursor.fetchall()
        
        return [dict(log) for log in logs]
        
    except Exception as e:
        logging.error(f"Error getting user activity logs admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_user_performance_stats_admin(user_id, months=12):
    """Get detailed user performance metrics"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Monthly performance breakdown
        cursor.execute("""
            SELECT 
                DATE_TRUNC('month', rt.created_at) as month,
                COUNT(rt.ticket_id) as tickets_raised,
                COUNT(CASE WHEN rt.ticket_status = 'review_received' THEN 1 END) as reviews_received,
                COUNT(rd.review_id) as actual_reviews,
                AVG(rd.review_stars::float) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_stars
            FROM review_tickets rt
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE rt.recruiter_id = %s 
            AND rt.created_at >= CURRENT_DATE - INTERVAL '%s months'
            AND rt.is_active = true
            GROUP BY DATE_TRUNC('month', rt.created_at)
            ORDER BY month
        """, (user_id, months))
        
        monthly_stats = cursor.fetchall()
        
        # Overall performance summary
        cursor.execute("""
            SELECT 
                COUNT(rt.ticket_id) as total_tickets,
                COUNT(CASE WHEN rt.ticket_status = 'review_received' THEN 1 END) as completed_tickets,
                COUNT(rd.review_id) as total_reviews,
                AVG(rd.review_stars::float) as overall_avg_rating,
                SUM(rd.review_stars) as total_stars,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_reviews,
                COUNT(CASE WHEN rt.ticket_status IN ('email_sent', 'in_progress', 'reminder_sent') THEN 1 END) as pending_requests,
                COUNT(CASE WHEN rt.ticket_status = 'expired' THEN 1 END) as expired_requests
            FROM review_tickets rt
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE rt.recruiter_id = %s 
            AND rt.created_at >= CURRENT_DATE - INTERVAL '%s months'
            AND rt.is_active = true
        """, (user_id, months))
        
        overall_stats = cursor.fetchone()
        
        return {
            'monthly_performance': [dict(stat) for stat in monthly_stats],
            'overall_stats': dict(overall_stats),
            'period_months': months
        }
        
    except Exception as e:
        logging.error(f"Error getting user performance stats admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def update_user_admin(user_id, update_data):
    """Update user information (admin capability)"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        # Build dynamic update query
        set_clauses = []
        params = {}
        
        for key, value in update_data.items():
            set_clauses.append(f"{key} = %({key})s")
            params[key] = value
        
        params['user_id'] = user_id
        params['updated_at'] = datetime.now()
        set_clauses.append("updated_at = %(updated_at)s")
        
        query = f"UPDATE users SET {', '.join(set_clauses)} WHERE user_id = %(user_id)s"
        cursor.execute(query, params)
        connection.commit()
        
        return cursor.rowcount > 0
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error updating user admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def deactivate_user_admin(user_id, reason, admin_id):
    """Deactivate user account (admin action)"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        # Update user status
        cursor.execute("""
            UPDATE users 
            SET is_active = false, 
                updated_at = CURRENT_TIMESTAMP,
                deactivated_at = CURRENT_TIMESTAMP,
                deactivated_by = %s,
                deactivation_reason = %s
            WHERE user_id = %s
        """, (admin_id, reason, user_id))
        
        connection.commit()
        return cursor.rowcount > 0
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error deactivating user admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def reset_user_password_admin(user_id, password_hash, admin_id):
    """Reset user password (admin action)"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        cursor.execute("""
            UPDATE users 
            SET password_hash = %s,
                password_reset_at = CURRENT_TIMESTAMP,
                password_reset_by = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = %s
        """, (password_hash, admin_id, user_id))
        
        connection.commit()
        return cursor.rowcount > 0
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error resetting user password admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def promote_user_to_admin_db(user_id, admin_id, reason):
    """Promote user to admin role"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        cursor.execute("""
            UPDATE users 
            SET role = 'admin',
                promoted_to_admin_at = CURRENT_TIMESTAMP,
                promoted_by = %s,
                promotion_reason = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = %s AND role != 'admin'
        """, (admin_id, reason, user_id))
        
        connection.commit()
        return cursor.rowcount > 0
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error promoting user to admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

# ===============================================
# ADMIN TICKET MANAGEMENT FUNCTIONS
# ===============================================




def get_all_tickets_admin(raw_filters):
    """Get all tickets with admin filtering capabilities - COMPLETELY REWRITTEN"""
    connection = None
    cursor = None
    
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        filters = validate_database_params(raw_filters)
        print(f"DEBUG: Ticket database function received: {filters}")
        
        base_query = """
            SELECT rt.ticket_id, rt.ticket_number, rt.ticket_status, rt.priority,
                   rt.review_request_date, rt.review_due_date, rt.created_at,
                   rt.recruiter_id, rt.candidate_id, rt.geo_id, rt.notes,
                   COALESCE(p.cfirstname, '') as cfirstname, 
                   COALESCE(p.clastname, '') as clastname, 
                   COALESCE(p.cemail, '') as cemail, 
                   COALESCE(p.job_title, '') as job_title, 
                   p.start_date,
                   COALESCE(c.client_name, 'N/A') as client_name, 
                   COALESCE(g.geo_name, 'N/A') as geo_name,
                   COALESCE(u.user_name, 'N/A') as recruiter_name, 
                   COALESCE(u.employee_id, 'N/A') as recruiter_employee_id,
                   rd.review_stars, rd.review_message, rd.review_received_date,
                   (CASE WHEN rt.review_due_date < CURRENT_DATE 
                         AND rt.ticket_status NOT IN ('review_received', 'closed', 'expired') 
                    THEN true ELSE false END) as is_overdue
            FROM review_tickets rt
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN geo_locations g ON rt.geo_id = g.geo_id
            JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE rt.is_active = true
        """
        
        params = []
        conditions = []
        
        # Apply filters
        if filters.get('status'):
            conditions.append("rt.ticket_status = %s")
            params.append(filters['status'])
        
        if filters.get('recruiter_id'):
            conditions.append("rt.recruiter_id = %s")
            params.append(filters['recruiter_id'])
        
        if filters.get('date_from'):
            conditions.append("rt.created_at >= %s::date")
            params.append(filters['date_from'])
        
        if filters.get('date_to'):
            conditions.append("rt.created_at <= %s::date + INTERVAL '1 day'")
            params.append(filters['date_to'])
        
        if filters.get('overdue_only'):
            conditions.append("""rt.review_due_date < CURRENT_DATE 
                               AND rt.ticket_status NOT IN ('review_received', 'closed', 'expired')""")

        # Apply conditions
        if conditions:
            base_query += " AND " + " AND ".join(conditions)

        # Count query
        count_query = """
            SELECT COUNT(*) as count
            FROM review_tickets rt
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            JOIN users u ON rt.recruiter_id = u.user_id
            WHERE rt.is_active = true
        """
        if conditions:
            count_query += " AND " + " AND ".join(conditions)

        count_result = safe_execute_with_retry(cursor, count_query, params, 'fetchone')
        total_count = count_result['count'] if count_result else 0
        
        print(f"DEBUG: Tickets - Total count: {total_count}")

        # Pagination
        page = filters.get('page', 1)
        limit = filters.get('limit', 50)
        offset = (page - 1) * limit

        base_query += " ORDER BY rt.created_at DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        tickets = safe_execute_with_retry(cursor, base_query, params, 'fetchall')
        total_pages = max(1, (total_count + limit - 1) // limit) if total_count > 0 else 1

        result = {
            'tickets': [dict(ticket) for ticket in tickets or []],
            'pagination': {
                'page': page,
                'limit': limit,
                'total_count': total_count,
                'total_pages': total_pages
            }
        }
        
        print(f"DEBUG: Tickets - Returning {len(tickets or [])} tickets")
        return result

    except Exception as e:
        logging.error(f"Error in get_all_tickets_admin: {e}", exc_info=True)
        return {
            'tickets': [],
            'pagination': {
                'page': 1,
                'limit': 50,
                'total_count': 0,
                'total_pages': 1
            }
        }
    finally:
        if cursor:
            cursor.close()
        if connection:
            admin_db_manager.put_connection(connection)

def get_all_reviews_admin(raw_filters):
    """Get all reviews with admin filtering and search capabilities - COMPLETELY REWRITTEN"""
    connection = None
    cursor = None
    
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        filters = validate_database_params(raw_filters)
        
        base_query = """
            SELECT rd.review_id, rd.review_stars, rd.review_message, rd.review_platform,
                   rd.review_url, rd.review_received_date, rd.created_at,
                   rt.ticket_number, rt.review_request_date, rt.recruiter_id,
                   COALESCE(p.cfirstname, '') as cfirstname, 
                   COALESCE(p.clastname, '') as clastname, 
                   COALESCE(p.job_title, '') as job_title, 
                   p.start_date,
                   COALESCE(u.user_name, 'N/A') as recruiter_name, 
                   COALESCE(u.employee_id, 'N/A') as recruiter_employee_id,
                   COALESCE(c.client_name, 'N/A') as client_name, 
                   COALESCE(g.geo_name, 'N/A') as geo_name, 
                   COALESCE(bu.bu_name, 'N/A') as bu_name
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN geo_locations g ON rt.geo_id = g.geo_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            WHERE rt.is_active = true
        """
        
        params = []
        conditions = []
        
        # Apply filters
        if filters.get('recruiter_id'):
            conditions.append("rt.recruiter_id = %s")
            params.append(filters['recruiter_id'])
        
        if filters.get('stars'):
            conditions.append("rd.review_stars = %s")
            params.append(filters['stars'])
        
        if filters.get('date_from'):
            conditions.append("rd.created_at >= %s::date")
            params.append(filters['date_from'])
        
        if filters.get('date_to'):
            conditions.append("rd.created_at <= %s::date + INTERVAL '1 day'")
            params.append(filters['date_to'])
        
        if filters.get('search'):
            conditions.append("""(
                COALESCE(p.cfirstname, '') ILIKE %s OR 
                COALESCE(p.clastname, '') ILIKE %s OR 
                COALESCE(u.user_name, '') ILIKE %s OR 
                COALESCE(c.client_name, '') ILIKE %s
            )""")
            search_term = f"%{filters['search']}%"
            params.extend([search_term, search_term, search_term, search_term])

        # Apply conditions
        if conditions:
            base_query += " AND " + " AND ".join(conditions)

        # Count query
        count_query = """
            SELECT COUNT(*) as count
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            JOIN users u ON rt.recruiter_id = u.user_id
            WHERE rt.is_active = true
        """
        if conditions:
            count_query += " AND " + " AND ".join(conditions)

        count_result = safe_execute_with_retry(cursor, count_query, params, 'fetchone')
        total_count = count_result['count'] if count_result else 0

        # Pagination
        page = filters.get('page', 1)
        limit = filters.get('limit', 50)
        offset = (page - 1) * limit

        base_query += " ORDER BY rd.created_at DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        reviews = safe_execute_with_retry(cursor, base_query, params, 'fetchall')
        total_pages = max(1, (total_count + limit - 1) // limit) if total_count > 0 else 1

        return {
            'reviews': [dict(review) for review in reviews or []],
            'pagination': {
                'page': page,
                'limit': limit,
                'total_count': total_count,
                'total_pages': total_pages
            }
        }

    except Exception as e:
        logging.error(f"Error in get_all_reviews_admin: {e}", exc_info=True)
        return {
            'reviews': [],
            'pagination': {
                'page': 1,
                'limit': 50,
                'total_count': 0,
                'total_pages': 1
            }
        }
    finally:
        if cursor:
            cursor.close()
        if connection:
            admin_db_manager.put_connection(connection)


def get_ticket_history_admin(ticket_id):
    """Get ticket status change history"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        cursor.execute("""
            SELECT tsh.*, u.user_name as updated_by_name, u.role as updated_by_role
            FROM ticket_status_history tsh
            LEFT JOIN users u ON tsh.updated_by = u.user_id
            WHERE tsh.ticket_id = %s
            ORDER BY tsh.updated_at DESC
        """, (ticket_id,))
        
        history = cursor.fetchall()
        return [dict(h) for h in history]
        
    except Exception as e:
        logging.error(f"Error getting ticket history admin: {e}")
        return []
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_overdue_tickets_admin(days_overdue=0):
    """Get overdue tickets with admin details"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        cursor.execute("""
            SELECT rt.*, 
                   p.cfirstname, p.clastname, p.cemail,
                   u.user_name as recruiter_name, u.user_email as recruiter_email,
                   c.client_name,
                   (CURRENT_DATE - rt.review_due_date) as days_overdue,
                   (CURRENT_DATE - rt.review_request_date) as days_since_request
            FROM review_tickets rt
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN clients c ON p.client_id = c.client_id
            WHERE rt.ticket_status NOT IN ('review_received', 'closed', 'expired')
            AND rt.review_due_date < CURRENT_DATE - INTERVAL '%s days'
            AND rt.is_active = true
            ORDER BY rt.review_due_date ASC
        """, (days_overdue,))
        
        tickets = cursor.fetchall()
        return [dict(ticket) for ticket in tickets]
        
    except Exception as e:
        logging.error(f"Error getting overdue tickets admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_ticket_statistics_admin(months=6):
    """Get comprehensive ticket statistics"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Monthly ticket trends
        cursor.execute("""
            SELECT 
                DATE_TRUNC('month', rt.created_at) as month,
                COUNT(*) as total_tickets,
                COUNT(CASE WHEN rt.ticket_status = 'email_sent' THEN 1 END) as sent_tickets,
                COUNT(CASE WHEN rt.ticket_status = 'review_received' THEN 1 END) as completed_tickets,
                COUNT(CASE WHEN rt.ticket_status = 'expired' THEN 1 END) as expired_tickets,
                COUNT(CASE WHEN rt.review_due_date < rt.created_at::date + INTERVAL '2 weeks' THEN 1 END) as overdue_tickets
            FROM review_tickets rt
            WHERE rt.created_at >= CURRENT_DATE - INTERVAL '%s months'
            AND rt.is_active = true
            GROUP BY DATE_TRUNC('month', rt.created_at)
            ORDER BY month
        """, (months,))
        
        monthly_stats = cursor.fetchall()
        
        # Status distribution
        cursor.execute("""
            SELECT 
                ticket_status,
                COUNT(*) as count,
                ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) as percentage
            FROM review_tickets rt
            WHERE rt.created_at >= CURRENT_DATE - INTERVAL '%s months'
            AND rt.is_active = true
            GROUP BY ticket_status
            ORDER BY count DESC
        """, (months,))
        
        status_distribution = cursor.fetchall()
        
        # Performance metrics
        cursor.execute("""
            SELECT 
                COUNT(*) as total_tickets,
                COUNT(CASE WHEN ticket_status = 'review_received' THEN 1 END) as successful_tickets,
                ROUND(COUNT(CASE WHEN ticket_status = 'review_received' THEN 1 END) * 100.0 / COUNT(*), 2) as success_rate,
                AVG(EXTRACT(days FROM (COALESCE(rd.created_at, CURRENT_TIMESTAMP) - rt.created_at))) as avg_completion_days
            FROM review_tickets rt
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE rt.created_at >= CURRENT_DATE - INTERVAL '%s months'
            AND rt.is_active = true
        """, (months,))
        
        performance_metrics = cursor.fetchone()
        
        return {
            'monthly_trends': [dict(stat) for stat in monthly_stats],
            'status_distribution': [dict(stat) for stat in status_distribution],
            'performance_metrics': dict(performance_metrics),
            'period_months': months
        }
        
    except Exception as e:
        logging.error(f"Error getting ticket statistics admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def admin_update_ticket_status_db(ticket_id, status, admin_notes, admin_id):
    """Admin update ticket status with override capability"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        # Update ticket
        cursor.execute("""
            UPDATE review_tickets 
            SET ticket_status = %s, 
                admin_notes = %s,
                admin_updated_by = %s,
                admin_updated_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE ticket_id = %s
        """, (status, admin_notes, admin_id, ticket_id))
        
        connection.commit()
        return cursor.rowcount > 0
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error admin updating ticket status: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

# ===============================================
# BULK OPERATIONS
# ===============================================

def bulk_update_tickets_status_admin(ticket_ids, status, admin_notes, admin_id):
    """Bulk update multiple ticket statuses"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        cursor.execute("""
            UPDATE review_tickets 
            SET ticket_status = %s,
                admin_notes = %s,
                admin_updated_by = %s,
                admin_updated_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE ticket_id = ANY(%s)
        """, (status, admin_notes, admin_id, ticket_ids))
        
        updated_count = cursor.rowcount
        connection.commit()
        
        return {
            'updated_count': updated_count,
            'ticket_ids': ticket_ids,
            'new_status': status
        }
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error bulk updating tickets status admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def bulk_send_reminders_admin(ticket_ids, admin_id):
    """Bulk send reminders for multiple tickets"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Get ticket details for sending reminders
        cursor.execute("""
            SELECT rt.ticket_id, rt.ticket_number, 
                   p.cfirstname, p.clastname, p.cemail,
                   u.user_name as recruiter_name, u.user_email as recruiter_email
            FROM review_tickets rt
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            JOIN users u ON rt.recruiter_id = u.user_id
            WHERE rt.ticket_id = ANY(%s)
            AND rt.ticket_status NOT IN ('review_received', 'closed', 'expired')
        """, (ticket_ids,))
        
        tickets = cursor.fetchall()
        
        sent_count = 0
        failed_count = 0
        results = []
        
        for ticket in tickets:
            try:
                # Here you would integrate with your email sending function
                # For now, we'll just update the reminder count
                cursor.execute("""
                    UPDATE review_tickets 
                    SET reminder_sent_count = reminder_sent_count + 1,
                        last_reminder_sent_at = CURRENT_TIMESTAMP,
                        admin_reminder_sent_by = %s
                    WHERE ticket_id = %s
                """, (admin_id, ticket['ticket_id']))
                
                sent_count += 1
                results.append({
                    'ticket_id': ticket['ticket_id'],
                    'status': 'sent',
                    'candidate_name': f"{ticket['cfirstname']} {ticket['clastname']}"
                })
                
            except Exception as e:
                failed_count += 1
                results.append({
                    'ticket_id': ticket['ticket_id'],
                    'status': 'failed',
                    'error': str(e)
                })
        
        connection.commit()
        
        return {
            'sent_count': sent_count,
            'failed_count': failed_count,
            'total_processed': len(tickets),
            'results': results
        }
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error bulk sending reminders admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def bulk_expire_tickets_admin(days_overdue, admin_id):
    """Bulk expire overdue tickets"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        cursor.execute("""
            UPDATE review_tickets 
            SET ticket_status = 'expired',
                admin_expired_by = %s,
                admin_expired_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE ticket_status NOT IN ('review_received', 'closed', 'expired')
            AND review_due_date < CURRENT_DATE - INTERVAL '%s days'
            AND is_active = true
        """, (admin_id, days_overdue))
        
        expired_count = cursor.rowcount
        connection.commit()
        
        return {
            'expired_count': expired_count,
            'days_overdue_threshold': days_overdue
        }
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error bulk expiring tickets admin: {e}")
        raise e
    finally:
        cursor.close()
        admin_db_manager.put

# Complete replacement functions for adminDatabase.py
# Replace the problematic functions with these corrected versions

def get_admin_dropdown_data():
    """Get all dropdown data for admin forms - with proper error handling"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        dropdown_data = {}
        
        # Core tables that exist in your schema
        core_tables = {
            'geo_locations': 'geo_name',
            'business_units': 'bu_name', 
            'business_functions': 'bf_name',
            'teams': 'team_name',
            'clients': 'client_name'
        }
        
        # Get core dropdown data with individual error handling
        for table, name_column in core_tables.items():
            try:
                cursor.execute(f"SELECT * FROM {table} WHERE is_active = true ORDER BY {name_column}")
                results = cursor.fetchall()
                dropdown_data[table] = [dict(result) for result in results]
            except Exception as e:
                logging.warning(f"Failed to load {table}: {e}")
                dropdown_data[table] = []
        
        # Get user roles safely
        try:
            cursor.execute("SELECT DISTINCT role FROM users WHERE is_active = true AND role IS NOT NULL ORDER BY role")
            roles = cursor.fetchall()
            dropdown_data['user_roles'] = [role['role'] for role in roles if role['role']]
        except Exception:
            dropdown_data['user_roles'] = ['recruiter', 'admin']
        
        # Get ticket statuses safely
        try:
            cursor.execute("SELECT DISTINCT ticket_status FROM review_tickets WHERE ticket_status IS NOT NULL ORDER BY ticket_status")
            statuses = cursor.fetchall()
            dropdown_data['ticket_statuses'] = [status['ticket_status'] for status in statuses if status['ticket_status']]
        except Exception:
            dropdown_data['ticket_statuses'] = ['email_sent', 'in_progress', 'review_received', 'closed', 'expired']
        
        return dropdown_data
        
    except Exception as e:
        logging.error(f"Error getting admin dropdown data: {e}")
        # Return minimal working data
        return {
            'geo_locations': [],
            'business_units': [],
            'business_functions': [],
            'teams': [],
            'clients': [],
            'user_roles': ['recruiter', 'admin'],
            'ticket_statuses': ['email_sent', 'in_progress', 'review_received', 'closed', 'expired']
        }
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)


def safe_execute_query(cursor, query, params=None, fetch_method='fetchall'):
    """
    Safely execute a query with proper error handling
    """
    try:
        cursor.execute(query, params or [])
        if fetch_method == 'fetchone':
            return cursor.fetchone()
        elif fetch_method == 'fetchall':
            return cursor.fetchall()
        elif fetch_method == 'rowcount':
            return cursor.rowcount
        else:
            return None
    except Exception as e:
        logging.error(f"Database query error: {e}")
        logging.error(f"Query: {query}")
        logging.error(f"Params: {params}")
        raise e

def get_all_users_admin(filters):
    """Get all users with admin filtering capabilities - COMPLETELY FIXED"""
    connection = None
    cursor = None
    
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        # Simplified base query - no complex subqueries in SELECT
        base_query = """
            SELECT u.user_id, u.user_name, u.user_email, u.employee_id, u.role, 
                   u.is_active, u.created_at, u.updated_at, u.last_login_at,
                   u.geo_id, u.bu_id, u.bf_id, u.team_id,
                   COALESCE(g.geo_name, 'N/A') as geo_name, 
                   COALESCE(g.geo_code, 'N/A') as geo_code, 
                   COALESCE(bu.bu_name, 'N/A') as bu_name, 
                   COALESCE(bf.bf_name, 'N/A') as bf_name, 
                   COALESCE(t.team_name, 'N/A') as team_name
            FROM users u
            LEFT JOIN geo_locations g ON u.geo_id = g.geo_id AND g.is_active = true
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id AND bu.is_active = true
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id AND bf.is_active = true
            LEFT JOIN teams t ON u.team_id = t.team_id AND t.is_active = true
            WHERE 1=1
        """

        params = []
        conditions = []

        # Apply filters with proper validation and sanitization
        if filters.get('search') and str(filters['search']).strip():
            search_term = f"%{str(filters['search']).strip()}%"
            conditions.append("""(
                COALESCE(u.user_name, '') ILIKE %s OR 
                COALESCE(u.user_email, '') ILIKE %s OR 
                COALESCE(u.employee_id, '') ILIKE %s
            )""")
            params.extend([search_term, search_term, search_term])

        if filters.get('role') and str(filters['role']).strip():
            conditions.append("u.role = %s")
            params.append(str(filters['role']).strip())

        if filters.get('status'):
            if str(filters['status']).lower() == 'active':
                conditions.append("u.is_active = true")
            elif str(filters['status']).lower() == 'inactive':
                conditions.append("u.is_active = false")

        # Handle numeric IDs safely
        for filter_key, column in [('bu_id', 'u.bu_id'), ('bf_id', 'u.bf_id'), ('geo_id', 'u.geo_id')]:
            if filters.get(filter_key):
                try:
                    id_value = int(filters[filter_key])
                    if id_value > 0:  # Only positive IDs
                        conditions.append(f"{column} = %s")
                        params.append(id_value)
                except (ValueError, TypeError):
                    logging.warning(f"Invalid {filter_key}: {filters.get(filter_key)}")
                    continue

        # Add conditions to main query
        if conditions:
            base_query += " AND " + " AND ".join(conditions)

        # Count query - simplified and consistent with main query
        count_query = """
            SELECT COUNT(*) as count 
            FROM users u
            LEFT JOIN geo_locations g ON u.geo_id = g.geo_id AND g.is_active = true
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id AND bu.is_active = true
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id AND bf.is_active = true
            LEFT JOIN teams t ON u.team_id = t.team_id AND t.is_active = true
            WHERE 1=1
        """
        if conditions:
            count_query += " AND " + " AND ".join(conditions)

        # Execute count query
        count_result = safe_execute_query(cursor, count_query, params, 'fetchone')
        total_count = count_result['count'] if count_result else 0

        # Handle pagination safely
        try:
            limit = max(1, min(int(filters.get('limit', 20)), 1000))
            page = max(1, int(filters.get('page', 1)))
        except (ValueError, TypeError):
            limit = 20
            page = 1
            
        offset = (page - 1) * limit

        # Add sorting and pagination
        base_query += " ORDER BY u.created_at DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        # Execute main query
        users = safe_execute_query(cursor, base_query, params, 'fetchall')

        # Calculate stats separately to avoid complex joins
        users_with_stats = []
        for user in users or []:
            user_dict = dict(user)

            # Get tickets count safely
            try:
                ticket_query = "SELECT COUNT(*) as cnt FROM review_tickets WHERE recruiter_id = %s AND is_active = true"
                ticket_result = safe_execute_query(cursor, ticket_query, [user['user_id']], 'fetchone')
                user_dict['total_tickets'] = ticket_result['cnt'] if ticket_result else 0
            except Exception as e:
                logging.warning(f"Error getting tickets for user {user['user_id']}: {e}")
                user_dict['total_tickets'] = 0

            # Get reviews count and average safely
            try:
                review_query = """
                    SELECT COUNT(rd.review_id) as cnt, 
                           COALESCE(AVG(rd.review_stars::numeric), 0) as avg_rating
                    FROM review_details rd 
                    JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id 
                    WHERE rt.recruiter_id = %s AND rt.is_active = true
                """
                review_result = safe_execute_query(cursor, review_query, [user['user_id']], 'fetchone')
                if review_result:
                    user_dict['total_reviews'] = int(review_result['cnt'] or 0)
                    user_dict['avg_rating'] = float(review_result['avg_rating'] or 0)
                else:
                    user_dict['total_reviews'] = 0
                    user_dict['avg_rating'] = 0.0
            except Exception as e:
                logging.warning(f"Error getting reviews for user {user['user_id']}: {e}")
                user_dict['total_reviews'] = 0
                user_dict['avg_rating'] = 0.0

            users_with_stats.append(user_dict)

        total_pages = max(1, (total_count + limit - 1) // limit) if total_count > 0 else 1

        return {
            'users': users_with_stats,
            'pagination': {
                'page': page,
                'limit': limit,
                'total_count': total_count,
                'total_pages': total_pages
            }
        }

    except Exception as e:
        logging.error(f"Error in get_all_users_admin: {e}", exc_info=True)
        return {
            'users': [],
            'pagination': {
                'page': 1,
                'limit': 20,
                'total_count': 0,
                'total_pages': 1
            }
        }
    finally:
        if cursor:
            cursor.close()
        if connection:
            admin_db_manager.put_connection(connection)



def get_recruiter_performance_stats(limit=50, sort_by='total_stars', sort_order='desc'):
    """Get recruiter performance statistics - COMPLETELY FIXED"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build sort clause
        valid_sort_columns = {
            'total_stars': 'total_stars',
            'reviews_received': 'total_reviews',
            'five_star_reviews': 'five_star_count',
            'avg_rating': 'avg_rating',
            'user_name': 'user_name'
        }
        
        sort_column = valid_sort_columns.get(sort_by, 'total_stars')
        order = 'DESC' if sort_order.lower() == 'desc' else 'ASC'
        
        # Simplified query with proper numeric handling
        query = f"""
            SELECT 
                u.user_id, u.user_name, u.user_email, u.employee_id,
                COALESCE(bu.bu_name, 'N/A') as bu_name, 
                COALESCE(bf.bf_name, 'N/A') as bf_name, 
                COALESCE(g.geo_name, 'N/A') as geo_name,
                COALESCE(review_stats.total_reviews, 0) as total_reviews,
                COALESCE(review_stats.total_stars, 0) as total_stars,
                COALESCE(review_stats.avg_rating, 0.0) as avg_rating,
                COALESCE(review_stats.five_star_count, 0) as five_star_count,
                COALESCE(review_stats.four_star_count, 0) as four_star_count,
                COALESCE(review_stats.three_star_count, 0) as three_star_count,
                COALESCE(review_stats.two_star_count, 0) as two_star_count,
                COALESCE(review_stats.one_star_count, 0) as one_star_count,
                COALESCE(ticket_stats.total_requests, 0) as total_requests,
                COALESCE(ticket_stats.pending_requests, 0) as pending_requests,
                u.created_at as user_created_at
            FROM users u
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            LEFT JOIN geo_locations g ON u.geo_id = g.geo_id
            LEFT JOIN (
                SELECT 
                    rt.recruiter_id,
                    COUNT(rd.review_id)::integer as total_reviews,
                    COALESCE(SUM(rd.review_stars), 0)::integer as total_stars,
                    CAST(COALESCE(AVG(rd.review_stars::numeric), 0) AS numeric(10,2)) as avg_rating,
                    COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END)::integer as five_star_count,
                    COUNT(CASE WHEN rd.review_stars = 4 THEN 1 END)::integer as four_star_count,
                    COUNT(CASE WHEN rd.review_stars = 3 THEN 1 END)::integer as three_star_count,
                    COUNT(CASE WHEN rd.review_stars = 2 THEN 1 END)::integer as two_star_count,
                    COUNT(CASE WHEN rd.review_stars = 1 THEN 1 END)::integer as one_star_count
                FROM review_tickets rt
                JOIN review_details rd ON rt.ticket_id = rd.ticket_id
                WHERE rt.is_active = true
                GROUP BY rt.recruiter_id
            ) review_stats ON u.user_id = review_stats.recruiter_id
            LEFT JOIN (
                SELECT 
                    recruiter_id,
                    COUNT(*)::integer as total_requests,
                    COUNT(CASE WHEN ticket_status IN ('email_sent', 'in_progress', 'reminder_sent') THEN 1 END)::integer as pending_requests
                FROM review_tickets
                WHERE is_active = true
                GROUP BY recruiter_id
            ) ticket_stats ON u.user_id = ticket_stats.recruiter_id
            WHERE u.role = 'recruiter' AND u.is_active = true
            ORDER BY {sort_column} {order}, u.user_name ASC
            LIMIT %s
        """
        
        cursor.execute(query, (min(max(limit, 1), 1000),))
        performers = cursor.fetchall()
        
        return {
            'recruiters': [dict(performer) for performer in performers],
            'sort_by': sort_by,
            'sort_order': sort_order,
            'total_count': len(performers)
        }
        
    except Exception as e:
        logging.error(f"Error getting recruiter performance stats: {e}")
        return {
            'recruiters': [],
            'sort_by': sort_by,
            'sort_order': sort_order,
            'total_count': 0
        }
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)


def safe_execute_with_retry(cursor, query, params=None, fetch_method='fetchall', max_retries=2):
    """Execute query with retry mechanism"""
    for attempt in range(max_retries + 1):
        try:
            cursor.execute(query, params or [])
            
            if fetch_method == 'fetchone':
                return cursor.fetchone()
            elif fetch_method == 'fetchall':
                return cursor.fetchall()
            elif fetch_method == 'rowcount':
                return cursor.rowcount
            else:
                return None
                
        except Exception as e:
            logging.error(f"Query attempt {attempt + 1} failed: {e}")
            if attempt == max_retries:
                raise e
            time.sleep(0.5)  # Brief pause before retry

def validate_database_params(filters):
    """Validate parameters before database queries"""
    validated = {}
    
    # Only include non-empty, valid parameters
    for key, value in (filters or {}).items():
        if value is not None and value != '' and str(value).strip():
            
            # Type-specific validation
            if key in ['page', 'limit', 'recruiter_id', 'stars', 'bu_id', 'bf_id', 'geo_id']:
                try:
                    int_val = int(value)
                    if int_val > 0:
                        validated[key] = int_val
                except (ValueError, TypeError):
                    continue
                    
            elif key in ['overdue_only', 'include_inactive']:
                validated[key] = str(value).lower() in ['true', '1', 'yes', 'on']
                
            elif key in ['date_from', 'date_to']:
                try:
                    # Validate date format
                    from datetime import datetime
                    datetime.strptime(str(value), '%Y-%m-%d')
                    validated[key] = str(value)
                except ValueError:
                    continue
                    
            else:
                validated[key] = str(value).strip()
    
    # Set safe defaults
    validated['page'] = validated.get('page', 1)
    validated['limit'] = min(validated.get('limit', 20), 1000)
    
    return validated


def test_database_connection_comprehensive():
    """Comprehensive database connection and query test"""
    connection = None
    cursor = None
    
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        print("=== DATABASE CONNECTION TEST ===")
        
        # Test 1: Basic connection
        cursor.execute("SELECT 1 as test")
        result = cursor.fetchone()
        print(f"✓ Basic connection: {result}")
        
        # Test 2: Check table existence and counts
        tables_to_check = ['users', 'review_tickets', 'review_details', 'paperworkdetails']
        for table in tables_to_check:
            try:
                cursor.execute(f"SELECT COUNT(*) as count FROM {table}")
                count = cursor.fetchone()
                print(f"✓ Table {table}: {count['count']} rows")
            except Exception as e:
                print(f"✗ Table {table}: ERROR - {e}")
        
        # Test 3: Check users table specifically
        cursor.execute("SELECT user_id, user_name, role, is_active FROM users WHERE is_active = true LIMIT 3")
        sample_users = cursor.fetchall()
        print(f"✓ Sample active users: {len(sample_users)} found")
        for user in sample_users:
            print(f"  - {user['user_name']} ({user['role']})")
        
        # Test 4: Test with empty filter (should return results)
        print("\n=== TESTING EMPTY FILTER ===")
        empty_result = get_all_users_admin({})
        print(f"✓ Empty filter test: {len(empty_result['users'])} users, {empty_result['pagination']['total_count']} total")
        
        # Test 5: Test with minimal filter
        print("\n=== TESTING MINIMAL FILTER ===")
        minimal_result = get_all_users_admin({'page': 1, 'limit': 5})
        print(f"✓ Minimal filter test: {len(minimal_result['users'])} users, {minimal_result['pagination']['total_count']} total")
        
        return True
        
    except Exception as e:
        print(f"✗ Database test failed: {e}")
        return False
    finally:
        if cursor:
            cursor.close()
        if connection:
            admin_db_manager.put_connection(connection)


# ===============================================
# MISSING FUNCTIONS FOR adminDatabase.py
# Add these to your adminDatabase.py file
# ===============================================

import time

def get_user_details_admin(user_id):
    """Get detailed user information for admin"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # User basic details
        cursor.execute("""
            SELECT u.*, 
                   COALESCE(g.geo_name, 'N/A') as geo_name, 
                   COALESCE(g.geo_code, 'N/A') as geo_code, 
                   COALESCE(bu.bu_name, 'N/A') as bu_name, 
                   COALESCE(bf.bf_name, 'N/A') as bf_name, 
                   COALESCE(t.team_name, 'N/A') as team_name
            FROM users u
            LEFT JOIN geo_locations g ON u.geo_id = g.geo_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            WHERE u.user_id = %s
        """, (user_id,))
        
        user = cursor.fetchone()
        if not user:
            return None
        
        user_details = dict(user)
        
        # Performance statistics
        cursor.execute("""
            SELECT 
                COUNT(rt.ticket_id) as total_tickets,
                COUNT(CASE WHEN rt.ticket_status = 'review_received' THEN 1 END) as completed_tickets,
                COUNT(CASE WHEN rt.ticket_status IN ('email_sent', 'in_progress', 'reminder_sent') THEN 1 END) as pending_tickets,
                COUNT(CASE WHEN rt.ticket_status = 'expired' THEN 1 END) as expired_tickets
            FROM review_tickets rt
            WHERE rt.recruiter_id = %s AND rt.is_active = true
        """, (user_id,))
        
        ticket_stats = cursor.fetchone()
        user_details['ticket_stats'] = dict(ticket_stats) if ticket_stats else {}
        
        # Review statistics
        cursor.execute("""
            SELECT 
                COUNT(rd.review_id) as total_reviews,
                COALESCE(AVG(rd.review_stars::float), 0) as avg_rating,
                COALESCE(SUM(rd.review_stars), 0) as total_stars,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_count,
                COUNT(CASE WHEN rd.review_stars = 4 THEN 1 END) as four_star_count,
                COUNT(CASE WHEN rd.review_stars = 3 THEN 1 END) as three_star_count,
                COUNT(CASE WHEN rd.review_stars = 2 THEN 1 END) as two_star_count,
                COUNT(CASE WHEN rd.review_stars = 1 THEN 1 END) as one_star_count
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            WHERE rt.recruiter_id = %s
        """, (user_id,))
        
        review_stats = cursor.fetchone()
        user_details['review_stats'] = dict(review_stats) if review_stats else {}
        
        # Recent activity (last 10)
        try:
            cursor.execute("""
                SELECT activity_type, activity_description, created_at
                FROM user_activity_logs
                WHERE user_id = %s
                ORDER BY created_at DESC
                LIMIT 10
            """, (user_id,))
            
            recent_activity = cursor.fetchall()
            user_details['recent_activity'] = [dict(activity) for activity in recent_activity]
        except Exception:
            user_details['recent_activity'] = []
        
        # Candidate comments count
        try:
            cursor.execute("""
                SELECT COUNT(*) as comment_count
                FROM candidate_comments
                WHERE recruiter_id = %s AND is_active = true
            """, (user_id,))
            
            comment_count = cursor.fetchone()
            user_details['candidate_comments_count'] = comment_count['comment_count'] if comment_count else 0
        except Exception:
            user_details['candidate_comments_count'] = 0
        
        return user_details
        
    except Exception as e:
        logging.error(f"Error getting user details admin: {e}")
        return None
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_user_activity_logs_admin(user_id, limit=100, activity_type=None):
    """Get user activity logs for admin review"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        query = """
            SELECT ual.*, u.user_name, u.employee_id
            FROM user_activity_logs ual
            JOIN users u ON ual.user_id = u.user_id
            WHERE ual.user_id = %s
        """
        params = [user_id]
        
        if activity_type:
            query += " AND ual.activity_type = %s"
            params.append(activity_type)
        
        query += " ORDER BY ual.created_at DESC LIMIT %s"
        params.append(limit)
        
        cursor.execute(query, params)
        logs = cursor.fetchall()
        
        return [dict(log) for log in logs]
        
    except Exception as e:
        logging.error(f"Error getting user activity logs admin: {e}")
        return []
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_user_performance_stats_admin(user_id, months=12):
    """Get detailed user performance metrics"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Monthly performance breakdown
        cursor.execute("""
            SELECT 
                DATE_TRUNC('month', rt.created_at) as month,
                COUNT(rt.ticket_id) as tickets_raised,
                COUNT(CASE WHEN rt.ticket_status = 'review_received' THEN 1 END) as reviews_received,
                COUNT(rd.review_id) as actual_reviews,
                COALESCE(AVG(rd.review_stars::float), 0) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_stars
            FROM review_tickets rt
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE rt.recruiter_id = %s 
            AND rt.created_at >= CURRENT_DATE - INTERVAL '%s months'
            AND rt.is_active = true
            GROUP BY DATE_TRUNC('month', rt.created_at)
            ORDER BY month
        """, (user_id, months))
        
        monthly_stats = cursor.fetchall()
        
        # Overall performance summary
        cursor.execute("""
            SELECT 
                COUNT(rt.ticket_id) as total_tickets,
                COUNT(CASE WHEN rt.ticket_status = 'review_received' THEN 1 END) as completed_tickets,
                COUNT(rd.review_id) as total_reviews,
                COALESCE(AVG(rd.review_stars::float), 0) as overall_avg_rating,
                COALESCE(SUM(rd.review_stars), 0) as total_stars,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_reviews,
                COUNT(CASE WHEN rt.ticket_status IN ('email_sent', 'in_progress', 'reminder_sent') THEN 1 END) as pending_requests,
                COUNT(CASE WHEN rt.ticket_status = 'expired' THEN 1 END) as expired_requests
            FROM review_tickets rt
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE rt.recruiter_id = %s 
            AND rt.created_at >= CURRENT_DATE - INTERVAL '%s months'
            AND rt.is_active = true
        """, (user_id, months))
        
        overall_stats = cursor.fetchone()
        
        return {
            'monthly_performance': [dict(stat) for stat in monthly_stats],
            'overall_stats': dict(overall_stats) if overall_stats else {},
            'period_months': months
        }
        
    except Exception as e:
        logging.error(f"Error getting user performance stats admin: {e}")
        return {
            'monthly_performance': [],
            'overall_stats': {},
            'period_months': months
        }
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def update_user_admin(user_id, update_data):
    """Update user information (admin capability)"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        # Build dynamic update query
        set_clauses = []
        params = {}
        
        for key, value in update_data.items():
            set_clauses.append(f"{key} = %({key})s")
            params[key] = value
        
        params['user_id'] = user_id
        params['updated_at'] = datetime.now()
        set_clauses.append("updated_at = %(updated_at)s")
        
        query = f"UPDATE users SET {', '.join(set_clauses)} WHERE user_id = %(user_id)s"
        cursor.execute(query, params)
        connection.commit()
        
        return cursor.rowcount > 0
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error updating user admin: {e}")
        return False
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def deactivate_user_admin(user_id, reason, admin_id):
    """Deactivate user account (admin action)"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        # Update user status
        cursor.execute("""
            UPDATE users 
            SET is_active = false, 
                updated_at = CURRENT_TIMESTAMP,
                deactivated_at = CURRENT_TIMESTAMP,
                deactivated_by = %s,
                deactivation_reason = %s
            WHERE user_id = %s
        """, (admin_id, reason, user_id))
        
        connection.commit()
        return cursor.rowcount > 0
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error deactivating user admin: {e}")
        return False
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def reset_user_password_admin(user_id, password_hash, admin_id):
    """Reset another user's password (admin action only)"""
    if user_id == admin_id:
        logging.warning("Admin attempted to reset their own password via admin route.")
        return False   # or raise an exception
    
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE users 
            SET password_hash = %s,
                password_reset_at = CURRENT_TIMESTAMP,
                password_reset_by = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = %s
        """, (password_hash, admin_id, user_id))
        
        connection.commit()
        return cursor.rowcount > 0
    except Exception as e:
        connection.rollback()
        logging.error(f"Error resetting user password admin: {e}")
        return False
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def promote_user_to_admin_db(user_id, admin_id, reason):
    """Promote user to admin role"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        cursor.execute("""
            UPDATE users 
            SET role = 'admin',
                promoted_to_admin_at = CURRENT_TIMESTAMP,
                promoted_by = %s,
                promotion_reason = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = %s AND role != 'admin'
        """, (admin_id, reason, user_id))
        
        connection.commit()
        return cursor.rowcount > 0
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error promoting user to admin: {e}")
        return False
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_ticket_details_admin(ticket_id):
    """Get detailed ticket information for admin"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        cursor.execute("""
            SELECT rt.*, 
                   COALESCE(p.cfirstname, '') as cfirstname, 
                   COALESCE(p.clastname, '') as clastname, 
                   COALESCE(p.cemail, '') as cemail, 
                   COALESCE(p.job_title, '') as job_title, 
                   p.start_date, 
                   COALESCE(p.recruiter_name, '') as paperwork_recruiter_name,
                   COALESCE(c.client_name, 'N/A') as client_name, 
                   COALESCE(g.geo_name, 'N/A') as geo_name, 
                   COALESCE(bf.bf_name, 'N/A') as bf_name,
                   COALESCE(u.user_name, 'N/A') as recruiter_full_name, 
                   COALESCE(u.user_email, 'N/A') as recruiter_email,
                   rd.review_id, rd.review_stars, rd.review_message, rd.review_received_date,
                   rd.review_platform, rd.review_url, rd.review_screenshot_path
            FROM review_tickets rt
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN geo_locations g ON rt.geo_id = g.geo_id
            LEFT JOIN business_functions bf ON rt.bf_id = bf.bf_id
            JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE rt.ticket_id = %s
        """, (ticket_id,))
        
        ticket = cursor.fetchone()
        return dict(ticket) if ticket else None
        
    except Exception as e:
        logging.error(f"Error getting ticket details admin: {e}")
        return None
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_ticket_history_admin(ticket_id):
    """Get ticket status change history"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        try:
            cursor.execute("""
                SELECT tsh.*, u.user_name as updated_by_name, u.role as updated_by_role
                FROM ticket_status_history tsh
                LEFT JOIN users u ON tsh.updated_by = u.user_id
                WHERE tsh.ticket_id = %s
                ORDER BY tsh.updated_at DESC
            """, (ticket_id,))
            
            history = cursor.fetchall()
            return [dict(h) for h in history]
        except Exception:
            # If table doesn't exist, return empty list
            return []
        
    except Exception as e:
        logging.error(f"Error getting ticket history admin: {e}")
        return []
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_overdue_tickets_admin(days_overdue=0):
    """Get overdue tickets with admin details"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        cursor.execute("""
            SELECT rt.*, 
                   COALESCE(p.cfirstname, '') as cfirstname, 
                   COALESCE(p.clastname, '') as clastname, 
                   COALESCE(p.cemail, '') as cemail,
                   COALESCE(u.user_name, 'N/A') as recruiter_name, 
                   COALESCE(u.user_email, 'N/A') as recruiter_email,
                   COALESCE(c.client_name, 'N/A') as client_name,
                   (CURRENT_DATE - rt.review_due_date) as days_overdue,
                   (CURRENT_DATE - rt.review_request_date) as days_since_request
            FROM review_tickets rt
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN clients c ON p.client_id = c.client_id
            WHERE rt.ticket_status NOT IN ('review_received', 'closed', 'expired')
            AND rt.review_due_date < CURRENT_DATE - INTERVAL '%s days'
            AND rt.is_active = true
            ORDER BY rt.review_due_date ASC
        """, (days_overdue,))
        
        tickets = cursor.fetchall()
        return [dict(ticket) for ticket in tickets]
        
    except Exception as e:
        logging.error(f"Error getting overdue tickets admin: {e}")
        return []
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def get_ticket_statistics_admin(months=6):
    """Get comprehensive ticket statistics"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Monthly ticket trends
        cursor.execute("""
            SELECT 
                DATE_TRUNC('month', rt.created_at) as month,
                COUNT(*) as total_tickets,
                COUNT(CASE WHEN rt.ticket_status = 'email_sent' THEN 1 END) as sent_tickets,
                COUNT(CASE WHEN rt.ticket_status = 'review_received' THEN 1 END) as completed_tickets,
                COUNT(CASE WHEN rt.ticket_status = 'expired' THEN 1 END) as expired_tickets,
                COUNT(CASE WHEN rt.review_due_date < CURRENT_DATE THEN 1 END) as overdue_tickets
            FROM review_tickets rt
            WHERE rt.created_at >= CURRENT_DATE - INTERVAL '%s months'
            AND rt.is_active = true
            GROUP BY DATE_TRUNC('month', rt.created_at)
            ORDER BY month
        """, (months,))
        
        monthly_stats = cursor.fetchall()
        
        # Status distribution
        cursor.execute("""
            SELECT 
                ticket_status,
                COUNT(*) as count,
                ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) as percentage
            FROM review_tickets rt
            WHERE rt.created_at >= CURRENT_DATE - INTERVAL '%s months'
            AND rt.is_active = true
            GROUP BY ticket_status
            ORDER BY count DESC
        """, (months,))
        
        status_distribution = cursor.fetchall()
        
        # Performance metrics
        cursor.execute("""
            SELECT 
                COUNT(*) as total_tickets,
                COUNT(CASE WHEN ticket_status = 'review_received' THEN 1 END) as successful_tickets,
                ROUND(COUNT(CASE WHEN ticket_status = 'review_received' THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0), 2) as success_rate,
                AVG(EXTRACT(days FROM (COALESCE(rd.created_at, CURRENT_TIMESTAMP) - rt.created_at))) as avg_completion_days
            FROM review_tickets rt
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE rt.created_at >= CURRENT_DATE - INTERVAL '%s months'
            AND rt.is_active = true
        """, (months,))
        
        performance_metrics = cursor.fetchone()
        
        return {
            'monthly_trends': [dict(stat) for stat in monthly_stats],
            'status_distribution': [dict(stat) for stat in status_distribution],
            'performance_metrics': dict(performance_metrics) if performance_metrics else {},
            'period_months': months
        }
        
    except Exception as e:
        logging.error(f"Error getting ticket statistics admin: {e}")
        return {
            'monthly_trends': [],
            'status_distribution': [],
            'performance_metrics': {},
            'period_months': months
        }
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def admin_update_ticket_status_db(ticket_id, status, admin_notes, admin_id):
    """Admin update ticket status with override capability"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        # Update ticket
        cursor.execute("""
            UPDATE review_tickets 
            SET ticket_status = %s, 
                admin_notes = %s,
                admin_updated_by = %s,
                admin_updated_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE ticket_id = %s
        """, (status, admin_notes, admin_id, ticket_id))
        
        connection.commit()
        return cursor.rowcount > 0
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error admin updating ticket status: {e}")
        return False
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def bulk_update_tickets_status_admin(ticket_ids, status, admin_notes, admin_id):
    """Bulk update multiple ticket statuses"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        cursor.execute("""
            UPDATE review_tickets 
            SET ticket_status = %s,
                admin_notes = %s,
                admin_updated_by = %s,
                admin_updated_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE ticket_id = ANY(%s)
        """, (status, admin_notes, admin_id, ticket_ids))
        
        updated_count = cursor.rowcount
        connection.commit()
        
        return {
            'updated_count': updated_count,
            'ticket_ids': ticket_ids,
            'new_status': status
        }
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error bulk updating tickets status admin: {e}")
        return {
            'updated_count': 0,
            'ticket_ids': [],
            'new_status': status
        }
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def bulk_send_reminders_admin(ticket_ids, admin_id):
    """Bulk send reminders for multiple tickets"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Get ticket details for sending reminders
        cursor.execute("""
            SELECT rt.ticket_id, rt.ticket_number, 
                   COALESCE(p.cfirstname, '') as cfirstname, 
                   COALESCE(p.clastname, '') as clastname, 
                   COALESCE(p.cemail, '') as cemail,
                   COALESCE(u.user_name, 'N/A') as recruiter_name, 
                   COALESCE(u.user_email, 'N/A') as recruiter_email
            FROM review_tickets rt
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            JOIN users u ON rt.recruiter_id = u.user_id
            WHERE rt.ticket_id = ANY(%s)
            AND rt.ticket_status NOT IN ('review_received', 'closed', 'expired')
        """, (ticket_ids,))
        
        tickets = cursor.fetchall()
        
        sent_count = 0
        failed_count = 0
        results = []
        
        for ticket in tickets:
            try:
                # Update the reminder count
                cursor.execute("""
                    UPDATE review_tickets 
                    SET reminder_sent_count = COALESCE(reminder_sent_count, 0) + 1,
                        last_reminder_sent_at = CURRENT_TIMESTAMP,
                        admin_reminder_sent_by = %s
                    WHERE ticket_id = %s
                """, (admin_id, ticket['ticket_id']))
                
                sent_count += 1
                results.append({
                    'ticket_id': ticket['ticket_id'],
                    'status': 'sent',
                    'candidate_name': f"{ticket['cfirstname']} {ticket['clastname']}"
                })
                
            except Exception as e:
                failed_count += 1
                results.append({
                    'ticket_id': ticket['ticket_id'],
                    'status': 'failed',
                    'error': str(e)
                })
        
        connection.commit()
        
        return {
            'sent_count': sent_count,
            'failed_count': failed_count,
            'total_processed': len(tickets),
            'results': results
        }
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error bulk sending reminders admin: {e}")
        return {
            'sent_count': 0,
            'failed_count': 0,
            'total_processed': 0,
            'results': []
        }
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)

def bulk_expire_tickets_admin(days_overdue, admin_id):
    """Bulk expire overdue tickets"""
    connection = admin_db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        cursor.execute("""
            UPDATE review_tickets 
            SET ticket_status = 'expired',
                admin_expired_by = %s,
                admin_expired_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE ticket_status NOT IN ('review_received', 'closed', 'expired')
            AND review_due_date < CURRENT_DATE - INTERVAL '%s days'
            AND is_active = true
        """, (admin_id, days_overdue))
        
        expired_count = cursor.rowcount
        connection.commit()
        
        return {
            'expired_count': expired_count,
            'days_overdue_threshold': days_overdue
        }
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error bulk expiring tickets admin: {e}")
        return {
            'expired_count': 0,
            'days_overdue_threshold': days_overdue
        }
    finally:
        cursor.close()
        admin_db_manager.put_connection(connection)


# def get_all_candidate_comments_with_details(candidate_id=None, recruiter_id=None, 
#                                            start_date=None, end_date=None, 
#                                            comment_reason=None, page=1, per_page=50):
#     """
#     Get all candidate comments with full details
#     """
    
#     conn = None
#     cursor = None
    
#     try:
#         conn = admin_db_manager.get_connection()
#         cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
#         # Calculate offset
#         offset = (page - 1) * per_page
        
#         # Build query with filters
#         query = """
#             SELECT 
#                 cc.comment_id,
#                 cc.comment_text as comment,
#                 cc.comment_reason as reason,
#                 cc.comment_type,
#                 cc.created_at as date_dropped,
#                 cc.is_active,
#                 cc.related_ticket_id,
                
#                 -- Candidate details
#                 cc.candidate_id,
#                 pd.cfirstname || ' ' || pd.clastname as candidate_name,
#                 pd.cemail as candidate_email,
#                 pd.client as client_name,
#                 pd.job_title as candidate_job_title,
#                 pd.start_date as candidate_start_date,
#                 pd.end_date as candidate_end_date,
                
#                 -- Recruiter details
#                 cc.recruiter_id,
#                 u.user_name as recruiter_name,
#                 u.employee_id as recruiter_employee_id,
#                 u.user_email as recruiter_email,
                
#                 -- Business Unit details
#                 bu.bu_name as business_unit,
#                 bf.bf_name as business_function
                
#             FROM candidate_comments cc
#             INNER JOIN paperworkdetails pd ON cc.candidate_id = pd.id
#             INNER JOIN users u ON cc.recruiter_id = u.user_id
#             LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
#             LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
#             WHERE cc.is_active = true
#         """
        
#         params = []
        
#         # Add filters
#         if candidate_id:
#             query += " AND cc.candidate_id = %s"
#             params.append(candidate_id)
        
#         if recruiter_id:
#             query += " AND cc.recruiter_id = %s"
#             params.append(recruiter_id)
        
#         if comment_reason:
#             query += " AND cc.comment_reason = %s"
#             params.append(comment_reason)
        
#         if start_date:
#             query += " AND cc.created_at >= %s"
#             params.append(start_date)
        
#         if end_date:
#             query += " AND cc.created_at <= %s"
#             params.append(end_date)
        
#         # Get total count
#         count_query = f"SELECT COUNT(*) FROM ({query}) as count_query"
#         cursor.execute(count_query, params)
#         total_count = cursor.fetchone()['count']
        
#         # Add ordering and pagination
#         query += " ORDER BY cc.created_at DESC LIMIT %s OFFSET %s"
#         params.extend([per_page, offset])
        
#         # Execute main query
#         cursor.execute(query, params)
#         comments = cursor.fetchall()
        
#         # Format response
#         formatted_comments = []
#         for comment in comments:
#             formatted_comments.append({
#                 'comment_id': comment['comment_id'],
#                 'comment': comment['comment'],
#                 'reason': comment['reason'],
#                 'comment_type': comment['comment_type'],
#                 'date_dropped': comment['date_dropped'].isoformat() if comment['date_dropped'] else None,
#                 'who_left_comment': {
#                     'recruiter_id': comment['recruiter_id'],
#                     'recruiter_name': comment['recruiter_name'],
#                     'employee_id': comment['recruiter_employee_id'],
#                     'email': comment['recruiter_email']
#                 },
#                 'for_which_candidate': {
#                     'candidate_id': comment['candidate_id'],
#                     'name': comment['candidate_name'],
#                     'email': comment['candidate_email'],
#                     'client': comment['client_name'],
#                     'job_title': comment['candidate_job_title'],
#                     'start_date': comment['candidate_start_date'].isoformat() if comment['candidate_start_date'] else None,
#                     'end_date': comment['candidate_end_date'].isoformat() if comment['candidate_end_date'] else None
#                 },
#                 'business_unit': comment['business_unit'],
#                 'business_function': comment['business_function'],
#                 'related_ticket_id': comment['related_ticket_id']
#             })
        
#         result = {
#             'success': True,
#             'data': {
#                 'comments': formatted_comments,
#                 'pagination': {
#                     'total': total_count,
#                     'page': page,
#                     'per_page': per_page,
#                     'total_pages': (total_count + per_page - 1) // per_page
#                 }
#             }
#         }
        
#         cursor.close()
#         admin_db_manager.put_connection(conn)
#         return result
        
#     except Exception as e:
#         logging.error(f"Error in get_all_candidate_comments_with_details: {e}")
#         if cursor:
#             cursor.close()
#         if conn:
#             admin_db_manager.put_connection(conn)
#         return {'success': False, 'message': str(e)}

def get_recruiter_performance_full(bu_id=None, start_date=None, end_date=None, page=1, per_page=50):
    """
    Get full recruiter performance with accordion details
    """
    conn = None
    cursor = None

    try:
        conn = admin_db_manager.get_connection()
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        # Calculate offset
        offset = (page - 1) * per_page

        # Main query
        query = """
            WITH review_agg AS (
                SELECT 
                    rt.recruiter_id,
                    COUNT(DISTINCT rd.review_id) as total_reviews_received,
                    COALESCE(AVG(rd.review_stars), 0) as avg_rating,
                    COALESCE(SUM(rd.review_stars), 0) as total_stars
                FROM review_tickets rt
                LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
                WHERE rt.is_active = true
                GROUP BY rt.recruiter_id
            ),
            start_agg AS (
                SELECT 
                    TRIM(SPLIT_PART(pd.recruiter_name, '-', 2)) as recruiter_emp_id,
                    COUNT(DISTINCT pd.id) as total_starts
                FROM paperworkdetails pd
                WHERE pd.status = 'Active'
                  AND pd.start_date IS NOT NULL
                  AND (%s::DATE IS NULL OR pd.start_date >= %s)
                  AND (%s::DATE IS NULL OR pd.end_date <= %s)
                GROUP BY TRIM(SPLIT_PART(pd.recruiter_name, '-', 2))
            )
            SELECT 
                u.user_id as recruiter_id,
                u.employee_id,
                u.user_name as recruiter_name,
                u.user_email,
                bu.bu_name as business_unit,
                bf.bf_name as business_function,
                COALESCE(sa.total_starts, 0) as total_starts,
                COALESCE(ra.total_reviews_received, 0) as total_reviews_received,
                COALESCE(ra.avg_rating, 0) as avg_rating,
                COALESCE(ra.total_stars, 0) as total_stars
            FROM users u
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            LEFT JOIN start_agg sa ON u.employee_id = sa.recruiter_emp_id
            LEFT JOIN review_agg ra ON u.user_id = ra.recruiter_id
            WHERE u.role = 'recruiter' AND u.is_active = true
        """

        params = [start_date, start_date, end_date, end_date]

        if bu_id:
            query += " AND u.bu_id = %s"
            params.append(bu_id)

        query += """
            ORDER BY total_stars DESC, avg_rating DESC, total_reviews_received DESC
            LIMIT %s OFFSET %s
        """
        params.extend([per_page, offset])

        # Execute main query
        cursor.execute(query, params)
        recruiters = cursor.fetchall()

        formatted_recruiters = []
        for recruiter in recruiters:
            # Accordion detail query
            detail_query = """
                SELECT 
                    rt.ticket_id,
                    rt.ticket_number,
                    pd.cfirstname || ' ' || pd.clastname as candidate_name,
                    pd.client as client_name,
                    pd.job_title,
                    rt.review_request_date,
                    rt.ticket_status,
                    rd.review_received_date,
                    rd.review_stars as stars,
                    rd.review_message,
                    rd.review_platform
                FROM review_tickets rt
                INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
                LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
                WHERE rt.recruiter_id = %s
                ORDER BY rt.review_request_date DESC
            """
            cursor.execute(detail_query, [recruiter['recruiter_id']])
            review_details = cursor.fetchall()

            formatted_details = [
                {
                    'ticket_id': d['ticket_id'],
                    'ticket_number': d['ticket_number'],
                    'candidate_name': d['candidate_name'],
                    'client': d['client_name'],
                    'job_title': d['job_title'],
                    'request_date': d['review_request_date'].isoformat() if d['review_request_date'] else None,
                    'status': d['ticket_status'],
                    'received_date': d['review_received_date'].isoformat() if d['review_received_date'] else None,
                    'stars': d['stars'],
                    'review_message': d['review_message'],
                    'platform': d['review_platform']
                }
                for d in review_details
            ]

            formatted_recruiters.append({
                'header': {
                    'recruiter_id': recruiter['recruiter_id'],
                    'employee_id': recruiter['employee_id'],
                    'recruiter_name': recruiter['recruiter_name'],
                    'email': recruiter['user_email'],
                    'business_unit': recruiter['business_unit'],
                    'business_function': recruiter['business_function'],
                    'total_starts': recruiter['total_starts'],
                    'total_reviews_received': recruiter['total_reviews_received'],
                    'avg_rating': float(recruiter['avg_rating']) if recruiter['avg_rating'] else 0,
                    'total_stars': int(recruiter['total_stars']) if recruiter['total_stars'] else 0
                },
                'details': formatted_details
            })

        # Count query
        count_query = """
            SELECT COUNT(*) as count
            FROM users u
            WHERE u.role = 'recruiter' AND u.is_active = true
        """
        count_params = []
        if bu_id:
            count_query += " AND u.bu_id = %s"
            count_params.append(bu_id)

        cursor.execute(count_query, count_params)
        total_count = cursor.fetchone()['count']

        result = {
            'success': True,
            'data': {
                'recruiters': formatted_recruiters,
                'pagination': {
                    'total': total_count,
                    'page': page,
                    'per_page': per_page,
                    'total_pages': (total_count + per_page - 1) // per_page
                }
            }
        }

        cursor.close()
        admin_db_manager.put_connection(conn)
        return result

    except Exception as e:
        logging.error(f"Error in get_recruiter_performance_full: {e}")
        if cursor:
            cursor.close()
        if conn:
            admin_db_manager.put_connection(conn)
        return {'success': False, 'message': str(e)}

def get_top_5_performers(start_date=None, end_date=None, bu_id=None):
    """
    Get top 5 performing recruiters based on stars, avg rating, and reviews.
    """

    conn = None
    cursor = None

    try:
        conn = admin_db_manager.get_connection()
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        # --- Build dynamic WHERE filters ---
        filters = [
            "u.role = 'recruiter'",
            "u.is_active = true",
            "(%s IS NULL OR rd.review_received_date >= %s)",
            "(%s IS NULL OR rd.review_received_date <= %s)"
        ]
        params = [start_date, start_date, end_date, end_date]

        if bu_id:
            filters.append("u.bu_id = %s")
            params.append(bu_id)

        where_clause = " AND ".join(filters)

        # --- Main query ---
        query = f"""
            WITH recruiter_performance AS (
                SELECT
                    u.user_id,
                    u.employee_id,
                    u.user_name AS recruiter_name,
                    u.user_email,
                    bu.bu_name AS business_unit,
                    bf.bf_name AS business_function,

                    COUNT(DISTINCT pd.id) FILTER (
                        WHERE pd.start_date IS NOT NULL
                          AND pd.status = 'Active'
                    ) AS total_candidates,

                    COUNT(DISTINCT rt.ticket_id) AS total_requests,
                    COUNT(DISTINCT rd.review_id) AS reviews_received,
                    COALESCE(AVG(rd.review_stars), 0) AS avg_rating,
                    COALESCE(SUM(rd.review_stars), 0) AS total_stars,

                    (
                        COALESCE(SUM(rd.review_stars), 0) * 0.4 +
                        COALESCE(AVG(rd.review_stars), 0) * 20 * 0.3 +
                        COUNT(DISTINCT rd.review_id) * 0.3
                    ) AS performance_score,

                    COUNT(DISTINCT rd.review_id) FILTER (WHERE rd.review_stars = 5) AS five_star_reviews,
                    COUNT(DISTINCT rd.review_id) FILTER (WHERE rd.review_stars >= 4) AS four_plus_star_reviews,

                    CASE 
                        WHEN COUNT(DISTINCT rt.ticket_id) > 0 THEN
                            (COUNT(DISTINCT rd.review_id)::float / COUNT(DISTINCT rt.ticket_id) * 100)
                        ELSE 0
                    END AS response_rate

                FROM users u
                LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
                LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
                LEFT JOIN paperworkdetails pd
                    ON TRIM(SPLIT_PART(pd.recruiter_name, '-', 2)) = u.employee_id
                   AND pd.status = 'Active'
                LEFT JOIN review_tickets rt
                    ON pd.id = rt.candidate_id
                   AND rt.is_active = true
                LEFT JOIN review_details rd
                    ON rt.ticket_id = rd.ticket_id
                WHERE {where_clause}
                GROUP BY u.user_id, u.employee_id, u.user_name, u.user_email, bu.bu_name, bf.bf_name
                HAVING COUNT(DISTINCT rd.review_id) > 0
            )
            SELECT *, RANK() OVER (ORDER BY performance_score DESC) AS rank
            FROM recruiter_performance
            ORDER BY performance_score DESC, total_stars DESC, avg_rating DESC, reviews_received DESC
            LIMIT 5
        """

        # Execute query
        cursor.execute(query, params)
        top_performers = cursor.fetchall()

        # --- Handle no data ---
        if not top_performers:
            return {
                'success': True,
                'data': {
                    'top_performers': [],
                    'filters_applied': {
                        'start_date': start_date,
                        'end_date': end_date,
                        'business_unit_id': bu_id
                    },
                    'message': 'No performers found with reviews in the specified criteria'
                }
            }

        # --- Format response ---
        formatted_performers = []
        rank = 1
        for performer in top_performers:
            # Recent reviews query
            recent_reviews_query = """
                SELECT 
                    COALESCE(pd.cfirstname, '') || ' ' || COALESCE(pd.clastname, '') AS candidate_name,
                    pd.client,
                    rd.review_stars,
                    rd.review_received_date,
                    rd.review_message
                FROM review_details rd
                INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
                INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
                WHERE rt.recruiter_id = %s
            """
            review_params = [performer['user_id']]

            if start_date:
                recent_reviews_query += " AND rd.review_received_date >= %s"
                review_params.append(start_date)
            if end_date:
                recent_reviews_query += " AND rd.review_received_date <= %s"
                review_params.append(end_date)

            recent_reviews_query += " ORDER BY rd.review_received_date DESC LIMIT 5"
            cursor.execute(recent_reviews_query, review_params)
            recent_reviews = cursor.fetchall()

            formatted_reviews = [
                {
                    'candidate': r['candidate_name'].strip() if r['candidate_name'] else 'Unknown',
                    'client': r['client'],
                    'stars': r['review_stars'],
                    'date': r['review_received_date'].isoformat() if r['review_received_date'] else None,
                    'message': r['review_message'][:100] + '...' if r['review_message'] and len(r['review_message']) > 100 else r['review_message']
                }
                for r in recent_reviews
            ]

            formatted_performers.append({
                'rank': rank,
                'recruiter_id': performer['user_id'],
                'employee_id': performer['employee_id'],
                'name': performer['recruiter_name'],
                'email': performer['user_email'],
                'business_unit': performer['business_unit'],
                'business_function': performer['business_function'],
                'metrics': {
                    'total_stars': int(performer['total_stars']) if performer['total_stars'] else 0,
                    'avg_rating': round(float(performer['avg_rating']), 2) if performer['avg_rating'] else 0,
                    'reviews_received': int(performer['reviews_received']) if performer['reviews_received'] else 0,
                    'total_candidates': int(performer['total_candidates']) if performer['total_candidates'] else 0,
                    'total_requests': int(performer['total_requests']) if performer['total_requests'] else 0,
                    'response_rate': round(float(performer['response_rate']), 1) if performer['response_rate'] else 0,
                    'five_star_reviews': int(performer['five_star_reviews']) if performer['five_star_reviews'] else 0,
                    'four_plus_star_reviews': int(performer['four_plus_star_reviews']) if performer['four_plus_star_reviews'] else 0,
                    'performance_score': round(float(performer['performance_score']), 2) if performer['performance_score'] else 0
                },
                'recent_reviews': formatted_reviews
            })
            rank += 1

        result = {
            'success': True,
            'data': {
                'top_performers': formatted_performers,
                'filters_applied': {
                    'start_date': start_date,
                    'end_date': end_date,
                    'business_unit_id': bu_id
                }
            }
        }

        cursor.close()
        admin_db_manager.put_connection(conn)
        return result

    except Exception as e:
        logging.error(f"Error in get_top_5_performers: {e}")
        import traceback
        logging.error(f"Traceback: {traceback.format_exc()}")
        if cursor:
            cursor.close()
        if conn:
            admin_db_manager.put_connection(conn)
        return {'success': False, 'message': str(e)}



# adminDatabase.py - Add these functions to your existing file

import psycopg2
import psycopg2.extras
import logging
from datetime import datetime, timedelta

def get_review_incentive_data(start_date, end_date, recruiter_id=None, bu_id=None, team_id=None, page=1, per_page=50):
    """
    Get review incentive data with all required details
    """
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build WHERE clause
        where_conditions = ["rd.review_received_date BETWEEN %s AND %s"]
        params = [start_date, end_date]
        
        if recruiter_id:
            where_conditions.append("u.user_id = %s")
            params.append(recruiter_id)
        
        if bu_id:
            where_conditions.append("bu.bu_id = %s")
            params.append(bu_id)
        
        if team_id:
            where_conditions.append("t.team_id = %s")
            params.append(team_id)
        
        where_clause = " AND ".join(where_conditions)
        
        # Calculate offset for pagination
        offset = (page - 1) * per_page
        
        # Main query to get review details
        query = f"""
            SELECT 
                rd.review_id,
                rd.review_received_date as review_date,
                rd.review_stars,
                rd.review_message,
                rt.ticket_id,
                rt.ticket_number,
                rt.candidate_id,
                pd.cfirstname as candidate_first_name,
                pd.clastname as candidate_last_name,
                pd.cemail as candidate_email,
                pd.job_title,
                u.user_id as recruiter_id,
                u.user_name as recruiter_name,
                u.employee_id,
                u.user_email as recruiter_email,
                u.lead_recruiter,
                t.team_id,
                t.team_name,
                bu.bu_id,
                bu.bu_name,
                bf.bf_id,
                bf.bf_name,
                c.client_name,
                pd.end_client,
                pd.project_location
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            LEFT JOIN clients c ON pd.client_id = c.client_id
            WHERE {where_clause}
            ORDER BY rd.review_received_date DESC, u.user_name, pd.cfirstname
            LIMIT %s OFFSET %s
        """
        
        params.extend([per_page, offset])
        cursor.execute(query, params)
        records = cursor.fetchall()
        
        # Get total count
        count_query = f"""
            SELECT COUNT(*) as total
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            WHERE {where_clause}
        """
        
        cursor.execute(count_query, params[:-2])  # Exclude limit and offset
        total_count = cursor.fetchone()['total']
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return {
            'records': [dict(record) for record in records],
            'total_count': total_count
        }
        
    except Exception as e:
        logging.error(f"Database error in get_review_incentive_data: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e


def get_recruiter_incentive_summary(start_date, end_date, bu_id=None, team_id=None):
    """
    Get summary of incentives grouped by recruiter
    """
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build WHERE clause
        where_conditions = ["rd.review_received_date BETWEEN %s AND %s"]
        params = [start_date, end_date]
        
        if bu_id:
            where_conditions.append("bu.bu_id = %s")
            params.append(bu_id)
        
        if team_id:
            where_conditions.append("t.team_id = %s")
            params.append(team_id)
        
        where_clause = " AND ".join(where_conditions)
        
        query = f"""
            SELECT 
                u.user_id as recruiter_id,
                u.user_name as recruiter_name,
                u.employee_id,
                u.user_email as recruiter_email,
                u.lead_recruiter,
                t.team_name,
                bu.bu_name,
                COUNT(rd.review_id) as total_reviews,
                AVG(rd.review_stars) as avg_rating,
                COUNT(rd.review_id) * 1000 as total_amount,
                MIN(rd.review_received_date) as first_review_date,
                MAX(rd.review_received_date) as last_review_date,
                COUNT(DISTINCT pd.id) as unique_candidates,
                COUNT(DISTINCT c.client_id) as unique_clients,
                ARRAY_AGG(DISTINCT 
                    CASE 
                        WHEN rd.review_stars = 5 THEN '5 Star'
                        WHEN rd.review_stars = 4 THEN '4 Star'
                        WHEN rd.review_stars = 3 THEN '3 Star'
                        WHEN rd.review_stars <= 2 THEN '2 Star or Less'
                    END
                ) as rating_distribution
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN clients c ON pd.client_id = c.client_id
            WHERE {where_clause}
            GROUP BY u.user_id, u.user_name, u.employee_id, u.user_email, 
                     u.lead_recruiter, t.team_name, bu.bu_name
            ORDER BY total_reviews DESC, avg_rating DESC
        """
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        # Process results to format properly
        processed_results = []
        for row in results:
            processed_results.append({
                'recruiter_id': row['recruiter_id'],
                'recruiter_name': row['recruiter_name'],
                'employee_id': row['employee_id'],
                'recruiter_email': row['recruiter_email'],
                'lead_recruiter': row['lead_recruiter'],
                'team_name': row['team_name'],
                'bu_name': row['bu_name'],
                'total_reviews': row['total_reviews'],
                'avg_rating': round(float(row['avg_rating']), 2) if row['avg_rating'] else 0,
                'total_amount': row['total_amount'],
                'first_review_date': row['first_review_date'].isoformat() if row['first_review_date'] else None,
                'last_review_date': row['last_review_date'].isoformat() if row['last_review_date'] else None,
                'unique_candidates': row['unique_candidates'],
                'unique_clients': row['unique_clients'],
                'rating_distribution': row['rating_distribution']
            })
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return processed_results
        
    except Exception as e:
        logging.error(f"Database error in get_recruiter_incentive_summary: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e


def get_team_wise_incentive_summary(start_date, end_date, bu_id=None):
    """
    Get incentive summary grouped by team
    """
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build WHERE clause
        where_conditions = ["rd.review_received_date BETWEEN %s AND %s"]
        params = [start_date, end_date]
        
        if bu_id:
            where_conditions.append("bu.bu_id = %s")
            params.append(bu_id)
        
        where_clause = " AND ".join(where_conditions)
        
        query = f"""
            SELECT 
                t.team_id,
                t.team_name,
                bu.bu_name,
                COUNT(DISTINCT u.user_id) as total_recruiters,
                COUNT(rd.review_id) as total_reviews,
                AVG(rd.review_stars) as avg_rating,
                COUNT(rd.review_id) * 1000 as total_amount,
                COUNT(DISTINCT pd.id) as unique_candidates,
                MAX(rd.review_received_date) as last_review_date
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            WHERE {where_clause}
            GROUP BY t.team_id, t.team_name, bu.bu_name
            ORDER BY total_reviews DESC
        """
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        # Process results
        processed_results = []
        for row in results:
            processed_results.append({
                'team_id': row['team_id'],
                'team_name': row['team_name'] or 'No Team Assigned',
                'bu_name': row['bu_name'],
                'total_recruiters': row['total_recruiters'],
                'total_reviews': row['total_reviews'],
                'avg_rating': round(float(row['avg_rating']), 2) if row['avg_rating'] else 0,
                'total_amount': row['total_amount'],
                'unique_candidates': row['unique_candidates'],
                'last_review_date': row['last_review_date'].isoformat() if row['last_review_date'] else None,
                'avg_reviews_per_recruiter': round(row['total_reviews'] / row['total_recruiters'], 2) if row['total_recruiters'] > 0 else 0
            })
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return processed_results
        
    except Exception as e:
        logging.error(f"Database error in get_team_wise_incentive_summary: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e


def get_incentive_dashboard_stats(start_date, end_date, bu_id=None, team_id=None):
    """
    Get dashboard statistics for incentive overview
    """
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build WHERE clause
        where_conditions = ["rd.review_received_date BETWEEN %s AND %s"]
        params = [start_date, end_date]
        
        if bu_id:
            where_conditions.append("bu.bu_id = %s")
            params.append(bu_id)
        
        if team_id:
            where_conditions.append("t.team_id = %s")
            params.append(team_id)
        
        where_clause = " AND ".join(where_conditions)
        
        # Get overall stats
        stats_query = f"""
            SELECT 
                COUNT(DISTINCT u.user_id) as total_recruiters_with_reviews,
                COUNT(rd.review_id) as total_reviews,
                COUNT(rd.review_id) * 1000 as total_incentive_amount,
                AVG(rd.review_stars) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_reviews,
                COUNT(CASE WHEN rd.review_stars = 4 THEN 1 END) as four_star_reviews,
                COUNT(CASE WHEN rd.review_stars = 3 THEN 1 END) as three_star_reviews,
                COUNT(CASE WHEN rd.review_stars <= 2 THEN 1 END) as low_star_reviews,
                COUNT(DISTINCT pd.id) as unique_candidates,
                COUNT(DISTINCT c.client_id) as unique_clients,
                COUNT(DISTINCT bu.bu_id) as unique_business_units,
                COUNT(DISTINCT t.team_id) as unique_teams
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN clients c ON pd.client_id = c.client_id
            WHERE {where_clause}
        """
        
        cursor.execute(stats_query, params)
        stats = cursor.fetchone()
        
        # Get top performers
        top_performers_query = f"""
            SELECT 
                u.user_name as recruiter_name,
                u.employee_id,
                COUNT(rd.review_id) as review_count,
                AVG(rd.review_stars) as avg_rating
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            WHERE {where_clause}
            GROUP BY u.user_id, u.user_name, u.employee_id
            ORDER BY review_count DESC, avg_rating DESC
            LIMIT 5
        """
        
        cursor.execute(top_performers_query, params)
        top_performers = cursor.fetchall()
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return {
            'overview': {
                'total_recruiters_with_reviews': stats['total_recruiters_with_reviews'],
                'total_reviews': stats['total_reviews'],
                'total_incentive_amount': stats['total_incentive_amount'],
                'avg_rating': round(float(stats['avg_rating']), 2) if stats['avg_rating'] else 0,
                'unique_candidates': stats['unique_candidates'],
                'unique_clients': stats['unique_clients'],
                'unique_business_units': stats['unique_business_units'],
                'unique_teams': stats['unique_teams']
            },
            'rating_distribution': {
                '5_star': stats['five_star_reviews'],
                '4_star': stats['four_star_reviews'],
                '3_star': stats['three_star_reviews'],
                '2_star_or_less': stats['low_star_reviews']
            },
            'top_performers': [
                {
                    'recruiter_name': p['recruiter_name'],
                    'employee_id': p['employee_id'],
                    'review_count': p['review_count'],
                    'avg_rating': round(float(p['avg_rating']), 2) if p['avg_rating'] else 0,
                    'incentive_amount': p['review_count'] * 1000
                }
                for p in top_performers
            ]
        }
        
    except Exception as e:
        logging.error(f"Database error in get_incentive_dashboard_stats: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e


def export_incentive_data(start_date, end_date, recruiter_id=None, bu_id=None, team_id=None):
    """
    Export incentive data for download
    """
    try:
        # Get all data without pagination for export
        data = get_review_incentive_data(
            start_date=start_date,
            end_date=end_date,
            recruiter_id=recruiter_id,
            bu_id=bu_id,
            team_id=team_id,
            page=1,
            per_page=100000  # Large number to get all records
        )
        
        return data['records']
        
    except Exception as e:
        logging.error(f"Database error in export_incentive_data: {e}")
        raise e

# Add these functions to your AdminDatabase.py file
def get_review_incentive_data_with_payment(start_date, end_date, recruiter_id=None, bu_id=None, 
                                          team_id=None, payment_status=None, page=1, per_page=50):
    """Get review incentive data with payment status - ONLY FOR 4+ STAR REVIEWS"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build WHERE clause - ADD RATING FILTER
        where_conditions = [
            "rd.review_received_date BETWEEN %s AND %s",
            "rd.review_stars >= 4"  # ONLY 4 and 5 star reviews qualify for incentives
        ]
        params = [start_date, end_date]
        
        if recruiter_id:
            where_conditions.append("u.user_id = %s")
            params.append(recruiter_id)
        
        if bu_id:
            where_conditions.append("bu.bu_id = %s")
            params.append(bu_id)
        
        if team_id:
            where_conditions.append("t.team_id = %s")
            params.append(team_id)
        
        if payment_status:
            where_conditions.append("COALESCE(ip.payment_status, 'unpaid') = %s")
            params.append(payment_status)
        
        where_clause = " AND ".join(where_conditions)
        
        # Calculate offset
        offset = (page - 1) * per_page
        
        # Main query with payment status and rating filter
        query = f"""
            SELECT 
                rd.review_id,
                rd.review_received_date as review_date,
                rd.review_stars,
                rd.review_message,
                rt.ticket_id,
                rt.ticket_number,
                rt.candidate_id,
                pd.cfirstname as candidate_first_name,
                pd.clastname as candidate_last_name,
                pd.cemail as candidate_email,
                pd.job_title,
                u.user_id as recruiter_id,
                u.user_name as recruiter_name,
                u.employee_id,
                u.user_email as recruiter_email,
                u.lead_recruiter,
                t.team_id,
                t.team_name,
                bu.bu_id,
                bu.bu_name,
                bf.bf_id,
                bf.bf_name,
                c.client_name,
                pd.end_client,
                pd.project_location,
                COALESCE(ip.payment_status, 'unpaid') as payment_status,
                ip.payment_date,
                ip.payment_reference,
                ip.payment_notes,
                ip.payment_method
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            LEFT JOIN clients c ON pd.client_id = c.client_id
            LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
            WHERE {where_clause}
            ORDER BY rd.review_received_date DESC, u.user_name, pd.cfirstname
            LIMIT %s OFFSET %s
        """
        
        params.extend([per_page, offset])
        cursor.execute(query, params)
        records = cursor.fetchall()
        
        # Get total count - with rating filter
        count_query = f"""
            SELECT COUNT(*) as total
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
            WHERE {where_clause}
        """
        
        cursor.execute(count_query, params[:-2])
        total_count = cursor.fetchone()['total']
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return {
            'records': [dict(record) for record in records],
            'total_count': total_count
        }
        
    except Exception as e:
        logging.error(f"Database error in get_review_incentive_data_with_payment: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e


def get_recruiter_incentive_summary_with_payment(start_date, end_date, bu_id=None, team_id=None, payment_status=None):
    """Get summary of incentives grouped by recruiter with payment status - ONLY FOR 4+ STAR REVIEWS"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build WHERE clause with rating filter
        where_conditions = [
            "rd.review_received_date BETWEEN %s AND %s",
            "rd.review_stars >= 4"  # ONLY 4 and 5 star reviews
        ]
        params = [start_date, end_date]
        
        if bu_id:
            where_conditions.append("bu.bu_id = %s")
            params.append(bu_id)
        
        if team_id:
            where_conditions.append("t.team_id = %s")
            params.append(team_id)
        
        if payment_status:
            where_conditions.append("COALESCE(ip.payment_status, 'unpaid') = %s")
            params.append(payment_status)
        
        where_clause = " AND ".join(where_conditions)
        
        query = f"""
            SELECT 
                u.user_id as recruiter_id,
                u.user_name as recruiter_name,
                u.employee_id,
                u.user_email as recruiter_email,
                u.lead_recruiter,
                t.team_name,
                bu.bu_name,
                COUNT(rd.review_id) as total_reviews,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN 1 END) as paid_reviews,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'unpaid' THEN 1 END) as unpaid_reviews,
                AVG(rd.review_stars) as avg_rating,
                COUNT(rd.review_id) * 1000 as total_amount,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN 1 END) * 1000 as paid_amount,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'unpaid' THEN 1 END) * 1000 as unpaid_amount,
                MIN(rd.review_received_date) as first_review_date,
                MAX(rd.review_received_date) as last_review_date,
                COUNT(DISTINCT pd.id) as unique_candidates,
                COUNT(DISTINCT c.client_id) as unique_clients,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_reviews,
                COUNT(CASE WHEN rd.review_stars = 4 THEN 1 END) as four_star_reviews
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN clients c ON pd.client_id = c.client_id
            LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
            WHERE {where_clause}
            GROUP BY u.user_id, u.user_name, u.employee_id, u.user_email, 
                     u.lead_recruiter, t.team_name, bu.bu_name
            ORDER BY total_reviews DESC, avg_rating DESC
        """
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        # Process results
        processed_results = []
        for row in results:
            processed_results.append({
                'recruiter_id': row['recruiter_id'],
                'recruiter_name': row['recruiter_name'],
                'employee_id': row['employee_id'],
                'recruiter_email': row['recruiter_email'],
                'lead_recruiter': row['lead_recruiter'],
                'team_name': row['team_name'],
                'bu_name': row['bu_name'],
                'total_reviews': row['total_reviews'],
                'paid_reviews': row['paid_reviews'],
                'unpaid_reviews': row['unpaid_reviews'],
                'five_star_reviews': row['five_star_reviews'],
                'four_star_reviews': row['four_star_reviews'],
                'avg_rating': round(float(row['avg_rating']), 2) if row['avg_rating'] else 0,
                'total_amount': row['total_amount'],
                'paid_amount': row['paid_amount'],
                'unpaid_amount': row['unpaid_amount'],
                'first_review_date': row['first_review_date'].isoformat() if row['first_review_date'] else None,
                'last_review_date': row['last_review_date'].isoformat() if row['last_review_date'] else None,
                'unique_candidates': row['unique_candidates'],
                'unique_clients': row['unique_clients']
            })
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return processed_results
        
    except Exception as e:
        logging.error(f"Database error in get_recruiter_incentive_summary_with_payment: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e


def get_team_wise_incentive_summary_with_payment(start_date, end_date, bu_id=None):
    """Get incentive summary grouped by team with payment status - ONLY FOR 4+ STAR REVIEWS"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build WHERE clause with rating filter
        where_conditions = [
            "rd.review_received_date BETWEEN %s AND %s",
            "rd.review_stars >= 4"  # ONLY 4 and 5 star reviews
        ]
        params = [start_date, end_date]
        
        if bu_id:
            where_conditions.append("bu.bu_id = %s")
            params.append(bu_id)
        
        where_clause = " AND ".join(where_conditions)
        
        query = f"""
            SELECT 
                t.team_id,
                t.team_name,
                bu.bu_name,
                COUNT(DISTINCT u.user_id) as total_recruiters,
                COUNT(rd.review_id) as total_reviews,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN 1 END) as paid_reviews,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'unpaid' THEN 1 END) as unpaid_reviews,
                AVG(rd.review_stars) as avg_rating,
                COUNT(rd.review_id) * 1000 as total_amount,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN 1 END) * 1000 as paid_amount,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'unpaid' THEN 1 END) * 1000 as unpaid_amount,
                COUNT(DISTINCT pd.id) as unique_candidates,
                MAX(rd.review_received_date) as last_review_date,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_reviews,
                COUNT(CASE WHEN rd.review_stars = 4 THEN 1 END) as four_star_reviews
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
            WHERE {where_clause}
            GROUP BY t.team_id, t.team_name, bu.bu_name
            ORDER BY total_reviews DESC
        """
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        # Process results
        processed_results = []
        for row in results:
            processed_results.append({
                'team_id': row['team_id'],
                'team_name': row['team_name'] or 'No Team Assigned',
                'bu_name': row['bu_name'],
                'total_recruiters': row['total_recruiters'],
                'total_reviews': row['total_reviews'],
                'paid_reviews': row['paid_reviews'],
                'unpaid_reviews': row['unpaid_reviews'],
                'five_star_reviews': row['five_star_reviews'],
                'four_star_reviews': row['four_star_reviews'],
                'avg_rating': round(float(row['avg_rating']), 2) if row['avg_rating'] else 0,
                'total_amount': row['total_amount'],
                'paid_amount': row['paid_amount'],
                'unpaid_amount': row['unpaid_amount'],
                'unique_candidates': row['unique_candidates'],
                'last_review_date': row['last_review_date'].isoformat() if row['last_review_date'] else None,
                'avg_reviews_per_recruiter': round(row['total_reviews'] / row['total_recruiters'], 2) if row['total_recruiters'] > 0 else 0
            })
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return processed_results
        
    except Exception as e:
        logging.error(f"Database error in get_team_wise_incentive_summary_with_payment: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e


def get_incentive_dashboard_stats_with_payment(start_date, end_date, bu_id=None, team_id=None):
    """Get dashboard statistics with payment tracking - ONLY FOR 4+ STAR REVIEWS"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build WHERE clause with rating filter
        where_conditions = [
            "rd.review_received_date BETWEEN %s AND %s",
            "rd.review_stars >= 4"  # ONLY 4 and 5 star reviews qualify
        ]
        params = [start_date, end_date]
        
        if bu_id:
            where_conditions.append("bu.bu_id = %s")
            params.append(bu_id)
        
        if team_id:
            where_conditions.append("t.team_id = %s")
            params.append(team_id)
        
        where_clause = " AND ".join(where_conditions)
        
        # Get overall stats with payment status - only for qualifying reviews
        stats_query = f"""
            SELECT 
                COUNT(DISTINCT u.user_id) as total_recruiters_with_reviews,
                COUNT(rd.review_id) as total_reviews,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN 1 END) as paid_reviews,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'unpaid' THEN 1 END) as unpaid_reviews,
                COUNT(rd.review_id) * 1000 as total_incentive_amount,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN 1 END) * 1000 as paid_amount,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'unpaid' THEN 1 END) * 1000 as unpaid_amount,
                AVG(rd.review_stars) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_reviews,
                COUNT(CASE WHEN rd.review_stars = 4 THEN 1 END) as four_star_reviews,
                COUNT(DISTINCT pd.id) as unique_candidates,
                COUNT(DISTINCT c.client_id) as unique_clients,
                COUNT(DISTINCT bu.bu_id) as unique_business_units,
                COUNT(DISTINCT t.team_id) as unique_teams
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN clients c ON pd.client_id = c.client_id
            LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
            WHERE {where_clause}
        """
        
        cursor.execute(stats_query, params)
        stats = cursor.fetchone()
        
        # Get count of non-qualifying reviews (1-3 stars) for reference
        non_qualifying_query = f"""
            SELECT 
                COUNT(rd.review_id) as non_qualifying_reviews,
                COUNT(CASE WHEN rd.review_stars = 3 THEN 1 END) as three_star_reviews,
                COUNT(CASE WHEN rd.review_stars <= 2 THEN 1 END) as low_star_reviews
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            WHERE rd.review_received_date BETWEEN %s AND %s
              AND rd.review_stars < 4
        """
        
        # Adjust parameters for non-qualifying query
        non_qual_params = [start_date, end_date]
        if bu_id:
            non_qualifying_query += " AND bu.bu_id = %s"
            non_qual_params.append(bu_id)
        if team_id:
            non_qualifying_query += " AND t.team_id = %s"
            non_qual_params.append(team_id)
        
        cursor.execute(non_qualifying_query, non_qual_params)
        non_qualifying = cursor.fetchone()
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return {
            'overview': {
                'total_recruiters_with_reviews': stats['total_recruiters_with_reviews'],
                'total_qualifying_reviews': stats['total_reviews'],  # Only 4+ star
                'paid_reviews': stats['paid_reviews'],
                'unpaid_reviews': stats['unpaid_reviews'],
                'total_incentive_amount': stats['total_incentive_amount'],
                'paid_amount': stats['paid_amount'],
                'unpaid_amount': stats['unpaid_amount'],
                'avg_rating': round(float(stats['avg_rating']), 2) if stats['avg_rating'] else 0,
                'unique_candidates': stats['unique_candidates'],
                'unique_clients': stats['unique_clients'],
                'unique_business_units': stats['unique_business_units'],
                'unique_teams': stats['unique_teams']
            },
            'qualifying_distribution': {
                '5_star': stats['five_star_reviews'],
                '4_star': stats['four_star_reviews']
            },
            'non_qualifying_distribution': {
                '3_star': non_qualifying['three_star_reviews'],
                '2_star_or_less': non_qualifying['low_star_reviews'],
                'total_non_qualifying': non_qualifying['non_qualifying_reviews']
            },
            'payment_status_distribution': {
                'paid': stats['paid_reviews'],
                'unpaid': stats['unpaid_reviews']
            }
        }
        
    except Exception as e:
        logging.error(f"Database error in get_incentive_dashboard_stats_with_payment: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e

def update_payment_status_bulk(review_ids, payment_status, payment_date=None, 
                              payment_reference=None, payment_notes=None, updated_by=None):
    """Update payment status for multiple reviews"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor()
        
        updated_count = 0
        
        for review_id in review_ids:
            # First check if payment record exists
            check_query = """
                SELECT payment_id FROM incentive_payments 
                WHERE review_id = %s
            """
            cursor.execute(check_query, (review_id,))
            existing = cursor.fetchone()
            
            if existing:
                # Update existing record
                update_query = """
                    UPDATE incentive_payments 
                    SET payment_status = %s,
                        payment_date = %s,
                        payment_reference = %s,
                        payment_notes = %s,
                        paid_by = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE review_id = %s
                """
                cursor.execute(update_query, (
                    payment_status,
                    payment_date,
                    payment_reference,
                    payment_notes,
                    updated_by,
                    review_id
                ))
            else:
                # Create new payment record
                # First get recruiter_id and ticket_id
                info_query = """
                    SELECT rt.recruiter_id, rt.ticket_id 
                    FROM review_details rd
                    INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
                    WHERE rd.review_id = %s
                """
                cursor.execute(info_query, (review_id,))
                info = cursor.fetchone()
                
                if info:
                    insert_query = """
                        INSERT INTO incentive_payments 
                        (review_id, recruiter_id, ticket_id, amount, payment_status, 
                         payment_date, payment_reference, payment_notes, paid_by)
                        VALUES (%s, %s, %s, 1000, %s, %s, %s, %s, %s)
                    """
                    cursor.execute(insert_query, (
                        review_id,
                        info[0],  # recruiter_id
                        info[1],  # ticket_id
                        payment_status,
                        payment_date,
                        payment_reference,
                        payment_notes,
                        updated_by
                    ))
            
            updated_count += 1
        
        connection.commit()
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return updated_count
        
    except Exception as e:
        logging.error(f"Database error in update_payment_status_bulk: {e}")
        if connection:
            connection.rollback()
            admin_db_manager.put_connection(connection)
        raise e


def mark_reviews_paid(review_ids, payment_date, payment_reference, payment_notes, payment_method, paid_by):
    """Mark specific reviews as paid"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor()
        
        updated_count = 0
        
        for review_id in review_ids:
            # Check if payment record exists
            check_query = """
                SELECT payment_id FROM incentive_payments 
                WHERE review_id = %s
            """
            cursor.execute(check_query, (review_id,))
            existing = cursor.fetchone()
            
            if existing:
                # Update existing record
                update_query = """
                    UPDATE incentive_payments 
                    SET payment_status = 'paid',
                        payment_date = %s,
                        payment_reference = %s,
                        payment_notes = %s,
                        payment_method = %s,
                        paid_by = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE review_id = %s
                """
                cursor.execute(update_query, (
                    payment_date,
                    payment_reference,
                    payment_notes,
                    payment_method,
                    paid_by,
                    review_id
                ))
            else:
                # Create new payment record
                info_query = """
                    SELECT rt.recruiter_id, rt.ticket_id 
                    FROM review_details rd
                    INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
                    WHERE rd.review_id = %s
                """
                cursor.execute(info_query, (review_id,))
                info = cursor.fetchone()
                
                if info:
                    insert_query = """
                        INSERT INTO incentive_payments 
                        (review_id, recruiter_id, ticket_id, amount, payment_status, 
                         payment_date, payment_reference, payment_notes, payment_method, paid_by)
                        VALUES (%s, %s, %s, 1000, 'paid', %s, %s, %s, %s, %s)
                    """
                    cursor.execute(insert_query, (
                        review_id,
                        info[0],  # recruiter_id
                        info[1],  # ticket_id
                        payment_date,
                        payment_reference,
                        payment_notes,
                        payment_method,
                        paid_by
                    ))
            
            updated_count += 1
        
        connection.commit()
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return updated_count
        
    except Exception as e:
        logging.error(f"Database error in mark_reviews_paid: {e}")
        if connection:
            connection.rollback()
            admin_db_manager.put_connection(connection)
        raise e


def mark_reviews_unpaid(review_ids, reason, updated_by):
    """Mark specific reviews as unpaid"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor()
        
        updated_count = 0
        
        for review_id in review_ids:
            # Update to unpaid status
            update_query = """
                UPDATE incentive_payments 
                SET payment_status = 'unpaid',
                    payment_date = NULL,
                    payment_reference = NULL,
                    payment_notes = %s,
                    paid_by = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE review_id = %s
            """
            cursor.execute(update_query, (reason, updated_by, review_id))
            
            if cursor.rowcount == 0:
                # Create unpaid record if doesn't exist
                info_query = """
                    SELECT rt.recruiter_id, rt.ticket_id 
                    FROM review_details rd
                    INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
                    WHERE rd.review_id = %s
                """
                cursor.execute(info_query, (review_id,))
                info = cursor.fetchone()
                
                if info:
                    insert_query = """
                        INSERT INTO incentive_payments 
                        (review_id, recruiter_id, ticket_id, amount, payment_status, payment_notes, paid_by)
                        VALUES (%s, %s, %s, 1000, 'unpaid', %s, %s)
                    """
                    cursor.execute(insert_query, (
                        review_id, info[0], info[1], reason, updated_by
                    ))
            
            updated_count += 1
        
        connection.commit()
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return updated_count
        
    except Exception as e:
        logging.error(f"Database error in mark_reviews_unpaid: {e}")
        if connection:
            connection.rollback()
            admin_db_manager.put_connection(connection)
        raise e


def create_payment_audit_log(review_ids, new_status, changed_by, change_notes, ip_address, user_agent):
    """Create audit log entries for payment status changes"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor()
        
        for review_id in review_ids:
            # Get current payment status and info
            query = """
                SELECT payment_id, payment_status, recruiter_id 
                FROM incentive_payments 
                WHERE review_id = %s
            """
            cursor.execute(query, (review_id,))
            result = cursor.fetchone()
            
            if result:
                payment_id, old_status, recruiter_id = result
            else:
                # Get recruiter_id from review details
                info_query = """
                    SELECT rt.recruiter_id 
                    FROM review_details rd
                    INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
                    WHERE rd.review_id = %s
                """
                cursor.execute(info_query, (review_id,))
                recruiter_info = cursor.fetchone()
                payment_id = None
                old_status = 'unpaid'
                recruiter_id = recruiter_info[0] if recruiter_info else None
            
            # Insert audit log entry
            audit_query = """
                INSERT INTO incentive_payment_audit 
                (payment_id, review_id, recruiter_id, old_status, new_status, 
                 changed_by, change_notes, ip_address, user_agent)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(audit_query, (
                payment_id,
                review_id,
                recruiter_id,
                old_status,
                new_status,
                changed_by,
                change_notes,
                ip_address,
                user_agent
            ))
        
        connection.commit()
        cursor.close()
        admin_db_manager.put_connection(connection)
        
    except Exception as e:
        logging.error(f"Database error in create_payment_audit_log: {e}")
        if connection:
            connection.rollback()
            admin_db_manager.put_connection(connection)
        raise e


def process_batch_payment_transaction(recruiter_ids, payment_date, payment_method, 
                                     batch_reference, bank_reference, notes, created_by):
    """Process batch payment for multiple recruiters - ONLY FOR 4+ STAR REVIEWS"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor()
        
        # Get all unpaid reviews for selected recruiters - ONLY 4+ STARS
        query = """
            SELECT rd.review_id, rt.recruiter_id, rt.ticket_id, rd.review_stars
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
            WHERE rt.recruiter_id = ANY(%s)
              AND COALESCE(ip.payment_status, 'unpaid') = 'unpaid'
              AND rd.review_stars >= 4  -- ONLY 4 and 5 star reviews qualify
        """
        cursor.execute(query, (recruiter_ids,))
        unpaid_reviews = cursor.fetchall()
        
        if not unpaid_reviews:
            cursor.close()
            admin_db_manager.put_connection(connection)
            return {
                'batch_id': None,
                'message': 'No unpaid qualifying reviews (4+ stars) found for selected recruiters',
                'processed_count': 0
            }
        
        # Create batch payment record
        batch_query = """
            INSERT INTO incentive_batch_payments 
            (batch_reference, payment_date, total_reviews, total_amount, 
             payment_method, bank_reference, created_by, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING batch_id
        """
        
        total_reviews = len(unpaid_reviews)
        total_amount = total_reviews * 1000
        
        cursor.execute(batch_query, (
            batch_reference,
            payment_date,
            total_reviews,
            total_amount,
            payment_method,
            bank_reference,
            created_by,
            notes
        ))
        
        batch_id = cursor.fetchone()[0]
        
        # Update payment status for all qualifying reviews
        for review_id, recruiter_id, ticket_id, review_stars in unpaid_reviews:
            # Check if payment record exists
            check_query = "SELECT payment_id FROM incentive_payments WHERE review_id = %s"
            cursor.execute(check_query, (review_id,))
            existing = cursor.fetchone()
            
            if existing:
                payment_id = existing[0]
                # Update existing record
                update_query = """
                    UPDATE incentive_payments 
                    SET payment_status = 'paid',
                        payment_date = %s,
                        payment_method = %s,
                        payment_reference = %s,
                        payment_notes = %s,
                        paid_by = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE payment_id = %s
                """
                cursor.execute(update_query, (
                    payment_date,
                    payment_method,
                    batch_reference,
                    f'Batch payment: {batch_reference} (Rating: {review_stars} stars)',
                    created_by,
                    payment_id
                ))
            else:
                # Create new payment record
                insert_query = """
                    INSERT INTO incentive_payments 
                    (review_id, recruiter_id, ticket_id, amount, payment_status, 
                     payment_date, payment_method, payment_reference, payment_notes, paid_by)
                    VALUES (%s, %s, %s, 1000, 'paid', %s, %s, %s, %s, %s)
                    RETURNING payment_id
                """
                cursor.execute(insert_query, (
                    review_id,
                    recruiter_id,
                    ticket_id,
                    payment_date,
                    payment_method,
                    batch_reference,
                    f'Batch payment: {batch_reference} (Rating: {review_stars} stars)',
                    created_by
                ))
                payment_id = cursor.fetchone()[0]
            
            # Add to batch payment details
            detail_query = """
                INSERT INTO incentive_batch_payment_details 
                (batch_id, payment_id, review_id, recruiter_id, amount)
                VALUES (%s, %s, %s, %s, 1000)
            """
            cursor.execute(detail_query, (batch_id, payment_id, review_id, recruiter_id))
        
        connection.commit()
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        # Count reviews by rating
        five_star_count = sum(1 for r in unpaid_reviews if r[3] == 5)
        four_star_count = sum(1 for r in unpaid_reviews if r[3] == 4)
        
        return {
            'batch_id': batch_id,
            'batch_reference': batch_reference,
            'processed_count': total_reviews,
            'five_star_reviews': five_star_count,
            'four_star_reviews': four_star_count,
            'total_amount': total_amount,
            'message': f'Successfully processed batch payment for {total_reviews} qualifying reviews (4+ stars)'
        }
        
    except Exception as e:
        logging.error(f"Database error in process_batch_payment_transaction: {e}")
        if connection:
            connection.rollback()
            admin_db_manager.put_connection(connection)
        raise e

def get_payment_statistics(start_date, end_date):
    """Get payment statistics for dashboard"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Overall payment stats
        stats_query = """
            SELECT 
                COUNT(*) as total_payment_records,
                COUNT(CASE WHEN payment_status = 'paid' THEN 1 END) as paid_count,
                COUNT(CASE WHEN payment_status = 'unpaid' THEN 1 END) as unpaid_count,
                COUNT(CASE WHEN payment_status = 'pending' THEN 1 END) as pending_count,
                SUM(CASE WHEN payment_status = 'paid' THEN amount ELSE 0 END) as total_paid_amount,
                SUM(CASE WHEN payment_status = 'unpaid' THEN amount ELSE 0 END) as total_unpaid_amount,
                COUNT(DISTINCT recruiter_id) as total_recruiters,
                COUNT(DISTINCT CASE WHEN payment_status = 'paid' THEN recruiter_id END) as recruiters_paid,
                AVG(CASE WHEN payment_status = 'paid' THEN amount END) as avg_payment_amount
            FROM incentive_payments ip
            WHERE EXISTS (
                SELECT 1 FROM review_details rd 
                WHERE rd.review_id = ip.review_id 
                  AND rd.review_received_date BETWEEN %s AND %s
            )
        """
        
        cursor.execute(stats_query, (start_date, end_date))
        stats = cursor.fetchone()
        
        # Recent batch payments
        batch_query = """
            SELECT 
                batch_id,
                batch_reference,
                payment_date,
                total_reviews,
                total_amount,
                payment_method,
                bank_reference
            FROM incentive_batch_payments
            WHERE payment_date BETWEEN %s AND %s
            ORDER BY payment_date DESC
            LIMIT 10
        """
        
        cursor.execute(batch_query, (start_date, end_date))
        recent_batches = cursor.fetchall()
        
        # Payment trend by month
        trend_query = """
            SELECT 
                TO_CHAR(payment_date, 'Mon YYYY') as month,
                COUNT(*) as payment_count,
                SUM(amount) as payment_amount
            FROM incentive_payments
            WHERE payment_status = 'paid'
              AND payment_date IS NOT NULL
              AND payment_date BETWEEN %s AND %s
            GROUP BY TO_CHAR(payment_date, 'Mon YYYY'),
                     DATE_PART('year', payment_date),
                     DATE_PART('month', payment_date)
            ORDER BY DATE_PART('year', payment_date) DESC,
                     DATE_PART('month', payment_date) DESC
            LIMIT 12
        """
        
        cursor.execute(trend_query, (start_date, end_date))
        payment_trends = cursor.fetchall()
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return {
            'statistics': dict(stats) if stats else {},
            'recent_batches': [dict(batch) for batch in recent_batches],
            'payment_trends': [dict(trend) for trend in payment_trends]
        }
        
    except Exception as e:
        logging.error(f"Database error in get_payment_statistics: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e


def get_payment_audit_log_data(page=1, per_page=50, recruiter_id=None, review_id=None):
    """Get payment audit log with filtering"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build WHERE clause
        where_conditions = []
        params = []
        
        if recruiter_id:
            where_conditions.append("ipa.recruiter_id = %s")
            params.append(recruiter_id)
        
        if review_id:
            where_conditions.append("ipa.review_id = %s")
            params.append(review_id)
        
        where_clause = "WHERE " + " AND ".join(where_conditions) if where_conditions else ""
        
        # Calculate offset
        offset = (page - 1) * per_page
        
        # Main query
        query = f"""
            SELECT 
                ipa.audit_id,
                ipa.payment_id,
                ipa.review_id,
                ipa.recruiter_id,
                u1.user_name as recruiter_name,
                ipa.old_status,
                ipa.new_status,
                ipa.changed_by,
                u2.user_name as changed_by_name,
                ipa.change_date,
                ipa.change_notes,
                ipa.ip_address,
                ipa.user_agent
            FROM incentive_payment_audit ipa
            LEFT JOIN users u1 ON ipa.recruiter_id = u1.user_id
            LEFT JOIN users u2 ON ipa.changed_by = u2.user_id
            {where_clause}
            ORDER BY ipa.change_date DESC
            LIMIT %s OFFSET %s
        """
        
        params.extend([per_page, offset])
        cursor.execute(query, params)
        records = cursor.fetchall()
        
        # Get total count
        count_query = f"""
            SELECT COUNT(*) as total
            FROM incentive_payment_audit ipa
            {where_clause}
        """
        
        cursor.execute(count_query, params[:-2] if params else [])
        total_count = cursor.fetchone()['total']
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return {
            'audit_logs': [dict(record) for record in records],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total_records': total_count,
                'total_pages': (total_count + per_page - 1) // per_page
            }
        }
        
    except Exception as e:
        logging.error(f"Database error in get_payment_audit_log_data: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e

# Add these helper functions to your AdminDatabase.py file

def get_recruiter_review_ids(recruiter_id, start_date, end_date):
    """Get all review IDs for a recruiter in a date range"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor()
        
        query = """
            SELECT rd.review_id
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            WHERE rt.recruiter_id = %s
              AND rd.review_received_date BETWEEN %s AND %s
        """
        
        cursor.execute(query, (recruiter_id, start_date, end_date))
        review_ids = [row[0] for row in cursor.fetchall()]
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return review_ids
        
    except Exception as e:
        logging.error(f"Error getting recruiter review IDs: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        return []


def get_recruiter_payment_history_data(recruiter_id, months=6, include_details=False):
    """Get payment history data for a recruiter"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Calculate date range
        from datetime import datetime, timedelta
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=months * 30)
        
        # Get monthly summary
        summary_query = """
            SELECT 
                TO_CHAR(rd.review_received_date, 'Mon YYYY') as month,
                COUNT(rd.review_id) as total_reviews,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN 1 END) as paid_reviews,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'unpaid' THEN 1 END) as unpaid_reviews,
                SUM(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN 1000 ELSE 0 END) as paid_amount,
                SUM(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'unpaid' THEN 1000 ELSE 0 END) as unpaid_amount,
                AVG(rd.review_stars) as avg_rating
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
            WHERE rt.recruiter_id = %s
              AND rd.review_received_date >= %s
              AND rd.review_received_date <= %s
            GROUP BY TO_CHAR(rd.review_received_date, 'Mon YYYY'),
                     DATE_PART('year', rd.review_received_date),
                     DATE_PART('month', rd.review_received_date)
            ORDER BY DATE_PART('year', rd.review_received_date) DESC,
                     DATE_PART('month', rd.review_received_date) DESC
        """
        
        cursor.execute(summary_query, (recruiter_id, start_date, end_date))
        monthly_summary = cursor.fetchall()
        
        result = {
            'recruiter_id': recruiter_id,
            'date_range': {
                'from': start_date.isoformat(),
                'to': end_date.isoformat()
            },
            'monthly_summary': [dict(row) for row in monthly_summary]
        }
        
        # Include detailed review list if requested
        if include_details:
            details_query = """
                SELECT 
                    rd.review_id,
                    rd.review_received_date,
                    pd.cfirstname || ' ' || pd.clastname as candidate_name,
                    rd.review_stars,
                    COALESCE(ip.payment_status, 'unpaid') as payment_status,
                    ip.payment_date,
                    ip.payment_reference,
                    ip.amount
                FROM review_details rd
                INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
                INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
                LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
                WHERE rt.recruiter_id = %s
                  AND rd.review_received_date >= %s
                  AND rd.review_received_date <= %s
                ORDER BY rd.review_received_date DESC
            """
            
            cursor.execute(details_query, (recruiter_id, start_date, end_date))
            details = cursor.fetchall()
            result['review_details'] = [dict(row) for row in details]
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return result
        
    except Exception as e:
        logging.error(f"Error getting recruiter payment history: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e


def get_pending_payments_data(start_date, end_date, bu_id=None, team_id=None):
    """Get all pending payments data"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build WHERE clause
        where_conditions = [
            "rd.review_received_date BETWEEN %s AND %s",
            "COALESCE(ip.payment_status, 'unpaid') = 'unpaid'"
        ]
        params = [start_date, end_date]
        
        if bu_id:
            where_conditions.append("u.bu_id = %s")
            params.append(bu_id)
        
        if team_id:
            where_conditions.append("u.team_id = %s")
            params.append(team_id)
        
        where_clause = " AND ".join(where_conditions)
        
        query = f"""
            SELECT 
                u.user_id as recruiter_id,
                u.user_name as recruiter_name,
                u.employee_id,
                t.team_name,
                bu.bu_name,
                COUNT(rd.review_id) as unpaid_reviews,
                COUNT(rd.review_id) * 1000 as unpaid_amount,
                MIN(rd.review_received_date) as oldest_review_date,
                MAX(rd.review_received_date) as latest_review_date
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
            WHERE {where_clause}
            GROUP BY u.user_id, u.user_name, u.employee_id, t.team_name, bu.bu_name
            ORDER BY unpaid_reviews DESC
        """
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return {
            'pending_payments': [dict(row) for row in results],
            'total_unpaid_amount': sum(row['unpaid_amount'] for row in results),
            'total_unpaid_reviews': sum(row['unpaid_reviews'] for row in results)
        }
        
    except Exception as e:
        logging.error(f"Error getting pending payments: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e


def verify_payment_status_data(review_ids):
    """Verify payment status for given review IDs"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Get payment status for each review
        query = """
            SELECT 
                rd.review_id,
                COALESCE(ip.payment_status, 'unpaid') as payment_status,
                ip.payment_date,
                ip.payment_reference,
                ip.payment_method,
                ip.amount
            FROM review_details rd
            LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
            WHERE rd.review_id = ANY(%s)
        """
        
        cursor.execute(query, (review_ids,))
        results = cursor.fetchall()
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        # Summarize verification
        paid_count = sum(1 for r in results if r['payment_status'] == 'paid')
        unpaid_count = len(results) - paid_count
        
        return {
            'total_reviews': len(results),
            'paid_reviews': paid_count,
            'unpaid_reviews': unpaid_count,
            'verification_details': [dict(row) for row in results]
        }
        
    except Exception as e:
        logging.error(f"Error verifying payment status: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e


def get_payment_summary_data(start_date, end_date, payment_status='all', include_details=False):
    """Get payment summary data"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build WHERE clause
        where_conditions = ["rd.review_received_date BETWEEN %s AND %s"]
        params = [start_date, end_date]
        
        if payment_status != 'all':
            where_conditions.append("COALESCE(ip.payment_status, 'unpaid') = %s")
            params.append(payment_status)
        
        where_clause = " AND ".join(where_conditions)
        
        # Get summary
        summary_query = f"""
            SELECT 
                COUNT(rd.review_id) as total_reviews,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN 1 END) as paid_reviews,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'unpaid' THEN 1 END) as unpaid_reviews,
                SUM(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN 1000 ELSE 0 END) as paid_amount,
                SUM(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'unpaid' THEN 1000 ELSE 0 END) as unpaid_amount,
                COUNT(DISTINCT rt.recruiter_id) as total_recruiters,
                COUNT(DISTINCT CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN rt.recruiter_id END) as recruiters_paid
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
            WHERE {where_clause}
        """
        
        cursor.execute(summary_query, params)
        summary = cursor.fetchone()
        
        result = {
            'date_range': {
                'from': start_date.isoformat(),
                'to': end_date.isoformat()
            },
            'summary': dict(summary) if summary else {}
        }
        
        # Include details if requested
        if include_details:
            details_query = f"""
                SELECT 
                    u.user_name as recruiter_name,
                    u.employee_id,
                    t.team_name,
                    bu.bu_name,
                    COUNT(rd.review_id) as total_reviews,
                    COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN 1 END) as paid_reviews,
                    COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'unpaid' THEN 1 END) as unpaid_reviews,
                    SUM(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'paid' THEN 1000 ELSE 0 END) as paid_amount,
                    SUM(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'unpaid' THEN 1000 ELSE 0 END) as unpaid_amount
                FROM review_details rd
                INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
                INNER JOIN users u ON rt.recruiter_id = u.user_id
                LEFT JOIN teams t ON u.team_id = t.team_id
                LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
                LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
                WHERE {where_clause}
                GROUP BY u.user_name, u.employee_id, t.team_name, bu.bu_name
                ORDER BY total_reviews DESC
            """
            
            cursor.execute(details_query, params)
            details = cursor.fetchall()
            result['recruiter_details'] = [dict(row) for row in details]
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        return result
        
    except Exception as e:
        logging.error(f"Error getting payment summary: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e


def validate_batch_payment_data(recruiter_ids):
    """Validate batch payment before processing"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Check for unpaid reviews for each recruiter
        validation_query = """
            SELECT 
                rt.recruiter_id,
                u.user_name as recruiter_name,
                COUNT(rd.review_id) as total_reviews,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'unpaid' THEN 1 END) as unpaid_reviews,
                COUNT(CASE WHEN COALESCE(ip.payment_status, 'unpaid') = 'unpaid' THEN 1 END) * 1000 as unpaid_amount
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
            WHERE rt.recruiter_id = ANY(%s)
            GROUP BY rt.recruiter_id, u.user_name
        """
        
        cursor.execute(validation_query, (recruiter_ids,))
        results = cursor.fetchall()
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        # Calculate totals
        total_unpaid_reviews = sum(r['unpaid_reviews'] for r in results)
        total_unpaid_amount = sum(r['unpaid_amount'] for r in results)
        
        return {
            'is_valid': total_unpaid_reviews > 0,
            'total_recruiters': len(results),
            'total_unpaid_reviews': total_unpaid_reviews,
            'total_unpaid_amount': total_unpaid_amount,
            'recruiter_details': [dict(row) for row in results]
        }
        
    except Exception as e:
        logging.error(f"Error validating batch payment: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e


def get_pending_payments_summary_data(bu_id=None, team_id=None):
    """Get pending payments summary by recruiter - ONLY FOR 4+ STAR REVIEWS"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Build WHERE clause with rating filter
        where_conditions = [
            "COALESCE(ip.payment_status, 'unpaid') = 'unpaid'",
            "rd.review_stars >= 4"  # ONLY 4 and 5 star reviews qualify
        ]
        params = []
        
        if bu_id:
            where_conditions.append("u.bu_id = %s")
            params.append(bu_id)
        
        if team_id:
            where_conditions.append("u.team_id = %s")
            params.append(team_id)
        
        where_clause = " AND ".join(where_conditions)
        
        query = f"""
            SELECT 
                u.user_id as recruiter_id,
                u.user_name as recruiter_name,
                u.employee_id,
                t.team_name,
                bu.bu_name,
                COUNT(rd.review_id) as unpaid_reviews,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_unpaid,
                COUNT(CASE WHEN rd.review_stars = 4 THEN 1 END) as four_star_unpaid,
                COUNT(rd.review_id) * 1000 as unpaid_amount,
                MIN(rd.review_received_date) as oldest_unpaid_date,
                MAX(rd.review_received_date) as latest_unpaid_date,
                AVG(rd.review_stars) as avg_rating
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
            WHERE {where_clause}
            GROUP BY u.user_id, u.user_name, u.employee_id, t.team_name, bu.bu_name
            HAVING COUNT(rd.review_id) > 0
            ORDER BY unpaid_amount DESC
        """
        
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        results = cursor.fetchall()
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        # Calculate summary statistics
        total_unpaid = sum(r['unpaid_amount'] for r in results)
        total_reviews = sum(r['unpaid_reviews'] for r in results)
        total_five_star = sum(r['five_star_unpaid'] for r in results)
        total_four_star = sum(r['four_star_unpaid'] for r in results)
        
        return {
            'summary_statistics': {
                'total_recruiters': len(results),
                'total_unpaid_reviews': total_reviews,
                'total_five_star_unpaid': total_five_star,
                'total_four_star_unpaid': total_four_star,
                'total_unpaid_amount': total_unpaid,
                'average_unpaid_per_recruiter': total_unpaid / len(results) if results else 0
            },
            'recruiter_summary': [dict(row) for row in results]
        }
        
    except Exception as e:
        logging.error(f"Error getting pending payments summary: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e

def get_invoice_data(batch_id=None, recruiter_ids=None, invoice_number=None, invoice_date=None, due_date=None):
    """Get data for generating invoice"""
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        invoice_items = []
        
        if batch_id:
            # Get invoice data from batch payment
            query = """
                SELECT 
                    u.user_name as recruiter_name,
                    u.employee_id,
                    COUNT(bpd.review_id) as review_count,
                    SUM(bpd.amount) as total_amount
                FROM incentive_batch_payment_details bpd
                INNER JOIN users u ON bpd.recruiter_id = u.user_id
                WHERE bpd.batch_id = %s
                GROUP BY u.user_name, u.employee_id
            """
            cursor.execute(query, (batch_id,))
            
        elif recruiter_ids:
            # Get invoice data for specific recruiters
            query = """
                SELECT 
                    u.user_name as recruiter_name,
                    u.employee_id,
                    COUNT(rd.review_id) as review_count,
                    COUNT(rd.review_id) * 1000 as total_amount
                FROM review_details rd
                INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
                INNER JOIN users u ON rt.recruiter_id = u.user_id
                LEFT JOIN incentive_payments ip ON rd.review_id = ip.review_id
                WHERE u.user_id = ANY(%s)
                  AND COALESCE(ip.payment_status, 'unpaid') = 'paid'
                GROUP BY u.user_name, u.employee_id
            """
            cursor.execute(query, (recruiter_ids,))
        
        results = cursor.fetchall()
        
        cursor.close()
        admin_db_manager.put_connection(connection)
        
        # Calculate totals
        total_amount = sum(r['total_amount'] for r in results)
        total_reviews = sum(r['review_count'] for r in results)
        
        return {
            'invoice_number': invoice_number,
            'invoice_date': invoice_date,
            'due_date': due_date,
            'invoice_items': [dict(row) for row in results],
            'summary': {
                'total_recruiters': len(results),
                'total_reviews': total_reviews,
                'total_amount': total_amount
            }
        }
        
    except Exception as e:
        logging.error(f"Error getting invoice data: {e}")
        if connection:
            admin_db_manager.put_connection(connection)
        raise e




# Add this at the end of adminDatabase.py
def test_database_connection_comprehensive():
    """Comprehensive database connection and query test"""
    connection = None
    cursor = None
    
    try:
        connection = admin_db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        print("=== DATABASE CONNECTION TEST ===")
        
        # Test 1: Basic connection
        cursor.execute("SELECT 1 as test")
        result = cursor.fetchone()
        print(f"✓ Basic connection: {result}")
        
        # Test 2: Check table existence and counts
        tables_to_check = ['users', 'review_tickets', 'review_details', 'paperworkdetails']
        for table in tables_to_check:
            try:
                cursor.execute(f"SELECT COUNT(*) as count FROM {table}")
                count = cursor.fetchone()
                print(f"✓ Table {table}: {count['count']} rows")
            except Exception as e:
                print(f"✗ Table {table}: ERROR - {e}")
        
        # Test 3: Check users table specifically
        cursor.execute("SELECT user_id, user_name, role, is_active FROM users WHERE is_active = true LIMIT 3")
        sample_users = cursor.fetchall()
        print(f"✓ Sample active users: {len(sample_users)} found")
        for user in sample_users:
            print(f"  - {user['user_name']} ({user['role']})")
        
        # Test 4: Test with empty filter (should return results)
        print("\n=== TESTING EMPTY FILTER ===")
        empty_result = get_all_users_admin({})
        print(f"✓ Empty filter test: {len(empty_result['users'])} users, {empty_result['pagination']['total_count']} total")
        
        # Test 5: Test with minimal filter
        print("\n=== TESTING MINIMAL FILTER ===")
        minimal_result = get_all_users_admin({'page': 1, 'limit': 5})
        print(f"✓ Minimal filter test: {len(minimal_result['users'])} users, {minimal_result['pagination']['total_count']} total")
        
        return True
        
    except Exception as e:
        print(f"✗ Database test failed: {e}")
        return False
    finally:
        if cursor:
            cursor.close()
        if connection:
            admin_db_manager.put_connection(connection)
