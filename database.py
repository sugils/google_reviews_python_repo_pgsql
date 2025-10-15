import psycopg2
import psycopg2.extras
from psycopg2 import pool
import os
from datetime import datetime, timedelta, date
import logging
import json

class DatabaseManager:
    def __init__(self):
        self.connection_pool = None
        self.init_connection_pool()
    
    def init_connection_pool(self):
        try:
            self.connection_pool = psycopg2.pool.SimpleConnectionPool(
                1, 20,
                host=os.getenv('DB_HOST', 'aws-1-us-east-2.pooler.supabase.com'),
                database=os.getenv('DB_NAME', 'postgres'),
                user=os.getenv('DB_USER', 'postgres.kloixkwqgzawtsscqsic '),
                password=os.getenv('DB_PASSWORD', 'Vdart@123'),
                port=os.getenv('DB_PORT', '6543')
            )
            logging.info("Database connection pool created successfully")
        except Exception as e:
            logging.error(f"Error creating connection pool: {e}")
            raise e
    
    def get_connection(self):
        return self.connection_pool.getconn()
    
    def put_connection(self, connection):
        self.connection_pool.putconn(connection)
    
    def close_all_connections(self):
        self.connection_pool.closeall()

# Initialize database manager
db_manager = DatabaseManager()

# ===============================================
# LOOKUP/REFERENCE DATA FUNCTIONS
# ===============================================

def get_geo_locations():
    """Get all active geo locations"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = "SELECT * FROM geo_locations WHERE is_active = true ORDER BY geo_name"
        cursor.execute(query)
        locations = cursor.fetchall()
        return [dict(location) for location in locations]
    except Exception as e:
        logging.error(f"Error getting geo locations: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_business_units():
    """Get all active business units"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = "SELECT * FROM business_units WHERE is_active = true ORDER BY bu_name"
        cursor.execute(query)
        units = cursor.fetchall()
        return [dict(unit) for unit in units]
    except Exception as e:
        logging.error(f"Error getting business units: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_business_functions():
    """Get all active business functions"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = "SELECT * FROM business_functions WHERE is_active = true ORDER BY bf_name"
        cursor.execute(query)
        functions = cursor.fetchall()
        return [dict(function) for function in functions]
    except Exception as e:
        logging.error(f"Error getting business functions: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_teams(bu_id=None, bf_id=None):
    """Get teams, optionally filtered by business unit or function"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT t.*, bu.bu_name, bf.bf_name 
            FROM teams t 
            LEFT JOIN business_units bu ON t.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON t.bf_id = bf.bf_id
            WHERE t.is_active = true
        """
        params = []
        
        if bu_id:
            query += " AND t.bu_id = %s"
            params.append(bu_id)
        
        if bf_id:
            query += " AND t.bf_id = %s"
            params.append(bf_id)
            
        query += " ORDER BY t.team_name"
        cursor.execute(query, params)
        teams = cursor.fetchall()
        return [dict(team) for team in teams]
    except Exception as e:
        logging.error(f"Error getting teams: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_clients(geo_id=None):
    """Get clients, optionally filtered by geo location"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT c.*, g.geo_name 
            FROM clients c 
            LEFT JOIN geo_locations g ON c.geo_id = g.geo_id
            WHERE c.is_active = true
        """
        params = []
        
        if geo_id:
            query += " AND c.geo_id = %s"
            params.append(geo_id)
            
        query += " ORDER BY c.client_name"
        cursor.execute(query, params)
        clients = cursor.fetchall()
        return [dict(client) for client in clients]
    except Exception as e:
        logging.error(f"Error getting clients: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_job_titles(category=None):
    """Get job titles, optionally filtered by category"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = "SELECT * FROM job_titles WHERE is_active = true"
        params = []
        
        if category:
            query += " AND category = %s"
            params.append(category)
            
        query += " ORDER BY title_name"
        cursor.execute(query, params)
        titles = cursor.fetchall()
        return [dict(title) for title in titles]
    except Exception as e:
        logging.error(f"Error getting job titles: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_skills(skill_category=None):
    """Get skills, optionally filtered by category"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = "SELECT * FROM skills WHERE is_active = true"
        params = []
        
        if skill_category:
            query += " AND skill_category = %s"
            params.append(skill_category)
            
        query += " ORDER BY skill_name"
        cursor.execute(query, params)
        skills = cursor.fetchall()
        return [dict(skill) for skill in skills]
    except Exception as e:
        logging.error(f"Error getting skills: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_industries():
    """Get all active industries"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = "SELECT * FROM industries WHERE is_active = true ORDER BY industry_name"
        cursor.execute(query)
        industries = cursor.fetchall()
        return [dict(industry) for industry in industries]
    except Exception as e:
        logging.error(f"Error getting industries: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

# ===============================================
# USER RELATED OPERATIONS
# ===============================================

def create_user(user_data):
    """Create a new user"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = """
            INSERT INTO users (user_name, user_email, employee_id, password_hash, role,
                             bu_id, bf_id, team_id, geo_id, lead_recruiter, phone_number)
            VALUES (%(user_name)s, %(user_email)s, %(employee_id)s, %(password_hash)s, %(role)s,
                   %(bu_id)s, %(bf_id)s, %(team_id)s, %(geo_id)s, %(lead_recruiter)s, %(phone_number)s)
            RETURNING user_id
        """
        cursor.execute(query, user_data)
        user_id = cursor.fetchone()[0]
        connection.commit()
        return user_id
    except Exception as e:
        connection.rollback()
        logging.error(f"Error creating user: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_user_by_email(user_email):
    """Get user by email address"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT u.*, g.geo_name, g.geo_code, bu.bu_name, bf.bf_name, t.team_name
            FROM users u
            LEFT JOIN geo_locations g ON u.geo_id = g.geo_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            WHERE u.user_email = %s AND u.is_active = true
        """
        cursor.execute(query, (user_email,))
        user = cursor.fetchone()
        return dict(user) if user else None
    except Exception as e:
        logging.error(f"Error getting user by email: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_user_by_employee_id(employee_id):
    """Get user by employee ID"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT u.*, g.geo_name, g.geo_code, bu.bu_name, bf.bf_name, t.team_name
            FROM users u
            LEFT JOIN geo_locations g ON u.geo_id = g.geo_id
            LEFT JOIN business_units bu ON u.bu_id = bu.bu_id
            LEFT JOIN business_functions bf ON u.bf_id = bf.bf_id
            LEFT JOIN teams t ON u.team_id = t.team_id
            WHERE u.employee_id = %s AND u.is_active = true
        """
        cursor.execute(query, (employee_id,))
        user = cursor.fetchone()
        return dict(user) if user else None
    except Exception as e:
        logging.error(f"Error getting user by employee_id: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def update_user_profile(user_id, update_data):
    """Update user profile"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        # Build dynamic update query
        set_clauses = []
        params = {}
        
        for key, value in update_data.items():
            set_clauses.append(f"{key} = %({key})s")
            params[key] = value
        
        params['user_id'] = user_id
        
        query = f"UPDATE users SET {', '.join(set_clauses)} WHERE user_id = %(user_id)s"
        cursor.execute(query, params)
        connection.commit()
        return cursor.rowcount > 0
    except Exception as e:
        connection.rollback()
        logging.error(f"Error updating user profile: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def update_user_last_login(user_id):
    """Update user's last login timestamp"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = "UPDATE users SET last_login_at = CURRENT_TIMESTAMP WHERE user_id = %s"
        cursor.execute(query, (user_id,))
        connection.commit()
    except Exception as e:
        connection.rollback()
        logging.error(f"Error updating last login: {e}")
    finally:
        cursor.close()
        db_manager.put_connection(connection)

# ===============================================
# CANDIDATE RELATED OPERATIONS
# ===============================================

def get_candidates_for_recruiter(employee_id, limit=None, offset=None):
    """Get candidates assigned to a recruiter"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT p.*, g.geo_name, g.geo_code, bu.bu_name, c.client_name,
                   jt.title_name as job_title_name, s1.skill_name as primary_skill_name,
                   s2.skill_name as secondary_skill_name, i.industry_name
            FROM paperworkdetails p
            LEFT JOIN geo_locations g ON p.geo_id = g.geo_id
            LEFT JOIN business_units bu ON p.bu_id = bu.bu_id
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN job_titles jt ON p.job_title_id = jt.job_title_id
            LEFT JOIN skills s1 ON p.primary_skill_id = s1.skill_id
            LEFT JOIN skills s2 ON p.secondary_skill_id = s2.skill_id
            LEFT JOIN industries i ON p.industry_id = i.industry_id
            WHERE p.recruiter_name LIKE %s
            AND p.start_date IS NOT NULL
            ORDER BY p.start_date DESC
        """
        
        params = [f'%{employee_id}%']
        
        if limit:
            query += " LIMIT %s"
            params.append(limit)
        
        if offset:
            query += " OFFSET %s"
            params.append(offset)
            
        cursor.execute(query, params)
        candidates = cursor.fetchall()
        return [dict(candidate) for candidate in candidates]
    except Exception as e:
        logging.error(f"Error getting candidates for recruiter: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_candidate_by_id(candidate_id):
    """Get candidate details by ID"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT p.*, g.geo_name, g.geo_code, bu.bu_name, c.client_name,
                   jt.title_name as job_title_name, s1.skill_name as primary_skill_name,
                   s2.skill_name as secondary_skill_name, i.industry_name
            FROM paperworkdetails p
            LEFT JOIN geo_locations g ON p.geo_id = g.geo_id
            LEFT JOIN business_units bu ON p.bu_id = bu.bu_id
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN job_titles jt ON p.job_title_id = jt.job_title_id
            LEFT JOIN skills s1 ON p.primary_skill_id = s1.skill_id
            LEFT JOIN skills s2 ON p.secondary_skill_id = s2.skill_id
            LEFT JOIN industries i ON p.industry_id = i.industry_id
            WHERE p.id = %s
        """
        cursor.execute(query, (candidate_id,))
        candidate = cursor.fetchone()
        return dict(candidate) if candidate else None
    except Exception as e:
        logging.error(f"Error getting candidate by id: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_upcoming_candidates(employee_id, days_ahead=7):
    """Get candidates with upcoming start dates"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        future_date = datetime.now().date() + timedelta(days=days_ahead)
        query = """
            SELECT p.id as candidate_id, p.cfirstname, p.clastname, p.cemail, 
                   p.job_title, p.start_date, p.project_location, 
                   g.geo_name, c.client_name, jt.title_name as job_title_name
            FROM paperworkdetails p
            LEFT JOIN geo_locations g ON p.geo_id = g.geo_id
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN job_titles jt ON p.job_title_id = jt.job_title_id
            WHERE p.recruiter_name LIKE %s
            AND p.start_date BETWEEN %s AND %s
            ORDER BY p.start_date ASC
        """
        cursor.execute(query, (f'%{employee_id}%', datetime.now().date(), future_date))
        candidates = cursor.fetchall()
        return [dict(candidate) for candidate in candidates]
    except Exception as e:
        logging.error(f"Error getting upcoming candidates: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def search_candidates(search_params):
    """Search candidates with multiple filters"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        base_query = """
            SELECT p.*, g.geo_name, bu.bu_name, c.client_name,
                   jt.title_name as job_title_name, s1.skill_name as primary_skill_name
            FROM paperworkdetails p
            LEFT JOIN geo_locations g ON p.geo_id = g.geo_id
            LEFT JOIN business_units bu ON p.bu_id = bu.bu_id
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN job_titles jt ON p.job_title_id = jt.job_title_id
            LEFT JOIN skills s1 ON p.primary_skill_id = s1.skill_id
            WHERE 1=1
        """
        
        params = []
        conditions = []
        
        # Add search conditions based on parameters
        if search_params.get('recruiter_employee_id'):
            conditions.append("p.recruiter_name LIKE %s")
            params.append(f"%{search_params['recruiter_employee_id']}%")
        
        if search_params.get('client_id'):
            conditions.append("p.client_id = %s")
            params.append(search_params['client_id'])
        
        if search_params.get('geo_id'):
            conditions.append("p.geo_id = %s")
            params.append(search_params['geo_id'])
        
        if search_params.get('start_date_from'):
            conditions.append("p.start_date >= %s")
            params.append(search_params['start_date_from'])
        
        if search_params.get('start_date_to'):
            conditions.append("p.start_date <= %s")
            params.append(search_params['start_date_to'])
        
        if search_params.get('status'):
            conditions.append("p.status = %s")
            params.append(search_params['status'])
        
        # Add conditions to query
        if conditions:
            base_query += " AND " + " AND ".join(conditions)
        
        # Add ordering
        base_query += " ORDER BY p.start_date DESC"
        
        # Add pagination
        if search_params.get('limit'):
            base_query += " LIMIT %s"
            params.append(search_params['limit'])
        
        if search_params.get('offset'):
            base_query += " OFFSET %s"
            params.append(search_params['offset'])
        
        cursor.execute(base_query, params)
        candidates = cursor.fetchall()
        return [dict(candidate) for candidate in candidates]
    except Exception as e:
        logging.error(f"Error searching candidates: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

# ===============================================
# EMAIL TEMPLATE OPERATIONS
# ===============================================

def get_email_templates(geo_id=None, bf_id=None, template_type=None):
    """Get email templates with optional filters"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT et.*, g.geo_name, bf.bf_name, u.user_name as created_by_name
            FROM email_templates et
            LEFT JOIN geo_locations g ON et.geo_id = g.geo_id
            LEFT JOIN business_functions bf ON et.bf_id = bf.bf_id
            LEFT JOIN users u ON et.created_by = u.user_id
            WHERE et.is_active = true
        """
        params = []
        
        if geo_id:
            query += " AND (et.geo_id = %s OR et.geo_id IS NULL)"
            params.append(geo_id)
        
        if bf_id:
            query += " AND (et.bf_id = %s OR et.bf_id IS NULL)"
            params.append(bf_id)
        
        if template_type:
            query += " AND et.template_type = %s"
            params.append(template_type)
            
        query += " ORDER BY et.is_default DESC, et.template_name"
        cursor.execute(query, params)
        templates = cursor.fetchall()
        return [dict(template) for template in templates]
    except Exception as e:
        logging.error(f"Error getting email templates: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_template_by_id(template_id):
    """Get email template by ID"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT et.*, g.geo_name, bf.bf_name
            FROM email_templates et
            LEFT JOIN geo_locations g ON et.geo_id = g.geo_id
            LEFT JOIN business_functions bf ON et.bf_id = bf.bf_id
            WHERE et.template_id = %s AND et.is_active = true
        """
        cursor.execute(query, (template_id,))
        template = cursor.fetchone()
        return dict(template) if template else None
    except Exception as e:
        logging.error(f"Error getting template by id: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def create_email_template(template_data):
    """Create a new email template"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = """
            INSERT INTO email_templates (template_name, template_code, template_subject, 
                                       template_body, geo_id, bf_id, bu_id, google_review_link,
                                       template_type, available_placeholders, created_by)
            VALUES (%(template_name)s, %(template_code)s, %(template_subject)s, %(template_body)s,
                   %(geo_id)s, %(bf_id)s, %(bu_id)s, %(google_review_link)s,
                   %(template_type)s, %(available_placeholders)s, %(created_by)s)
            RETURNING template_id
        """
        cursor.execute(query, template_data)
        template_id = cursor.fetchone()[0]
        connection.commit()
        return template_id
    except Exception as e:
        connection.rollback()
        logging.error(f"Error creating email template: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

# ===============================================
# REVIEW TICKET OPERATIONS
# ===============================================

def create_review_ticket(ticket_data):
    """Create a new review ticket"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = """
            INSERT INTO review_tickets (candidate_id, recruiter_id, template_id, geo_id, bf_id,
                                      email_template_used, recruiter_signature, email_sent_to,
                                      email_cc, email_sent_at, review_request_date, review_due_date,
                                      ticket_status, priority, notes)
            VALUES (%(candidate_id)s, %(recruiter_id)s, %(template_id)s, %(geo_id)s, %(bf_id)s,
                   %(email_template_used)s, %(recruiter_signature)s, %(email_sent_to)s,
                   %(email_cc)s, %(email_sent_at)s, %(review_request_date)s, %(review_due_date)s,
                   %(ticket_status)s, %(priority)s, %(notes)s)
            RETURNING ticket_id, ticket_number
        """
        cursor.execute(query, ticket_data)
        result = cursor.fetchone()
        connection.commit()
        return {'ticket_id': result[0], 'ticket_number': result[1]}
    except Exception as e:
        connection.rollback()
        logging.error(f"Error creating review ticket: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)
        
def get_tickets_for_recruiter(recruiter_id, status_filter=None, limit=None):
    """Get review tickets for a recruiter"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT rt.*, 
                   p.cfirstname, p.clastname, p.cemail, p.job_title, p.start_date,
                   c.client_name, g.geo_name,
                   rd.review_stars, rd.review_message, rd.review_received_date,
                   rd.review_platform, rd.review_url
            FROM review_tickets rt
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN geo_locations g ON rt.geo_id = g.geo_id
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE rt.recruiter_id = %s AND rt.is_active = true
        """
        params = [str(recruiter_id)]
        
        if status_filter:
            query += " AND rt.ticket_status = %s"
            params.append(status_filter)
        
        query += " ORDER BY rt.created_at DESC"
        
        if limit:
            query += " LIMIT %s"
            params.append(limit)
            
        cursor.execute(query, params)
        tickets = cursor.fetchall()
        return [dict(ticket) for ticket in tickets]
    except Exception as e:
        logging.error(f"Error getting tickets for recruiter: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_ticket_by_id(ticket_id):
    """Get ticket details by ID"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT rt.*, 
                   p.cfirstname, p.clastname, p.cemail, p.job_title, p.start_date,
                   c.client_name, g.geo_name, bf.bf_name,
                   rd.review_id, rd.review_stars, rd.review_message, rd.review_received_date,
                   rd.review_platform, rd.review_url, rd.review_screenshot_path,
                   rd.is_verified, rd.verified_at
            FROM review_tickets rt
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN geo_locations g ON rt.geo_id = g.geo_id
            LEFT JOIN business_functions bf ON rt.bf_id = bf.bf_id
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE rt.ticket_id = %s AND rt.is_active = true
        """
        cursor.execute(query, (ticket_id,))
        ticket = cursor.fetchone()
        return dict(ticket) if ticket else None
    except Exception as e:
        logging.error(f"Error getting ticket by id: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def update_ticket_status(ticket_id, status, notes=None):
    """Update ticket status"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = "UPDATE review_tickets SET ticket_status = %s"
        params = [status]
        
        if notes:
            query += ", notes = %s"
            params.append(notes)
        
        query += " WHERE ticket_id = %s"
        params.append(ticket_id)
        
        cursor.execute(query, params)
        connection.commit()
        return cursor.rowcount > 0
    except Exception as e:
        connection.rollback()
        logging.error(f"Error updating ticket status: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def update_reminder_count(ticket_id):
    """Update reminder sent count and timestamp"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = """
            UPDATE review_tickets 
            SET reminder_sent_count = reminder_sent_count + 1,
                last_reminder_sent_at = CURRENT_TIMESTAMP,
                ticket_status = 'reminder_sent'
            WHERE ticket_id = %s
        """
        cursor.execute(query, (ticket_id,))
        connection.commit()
        return cursor.rowcount > 0
    except Exception as e:
        connection.rollback()
        logging.error(f"Error updating reminder count: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

# ===============================================
# REVIEW DETAILS OPERATIONS
# ===============================================

def create_review_details(review_data):
    """Create review details"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = """
            INSERT INTO review_details (ticket_id, review_received_date, review_message,
                                      review_stars, review_platform, review_url,
                                      review_screenshot_path, additional_documents_path,
                                      sentiment_score, review_category)
            VALUES (%(ticket_id)s, %(review_received_date)s, %(review_message)s,
                   %(review_stars)s, %(review_platform)s, %(review_url)s,
                   %(review_screenshot_path)s, %(additional_documents_path)s,
                   %(sentiment_score)s, %(review_category)s)
            RETURNING review_id
        """
        cursor.execute(query, review_data)
        review_id = cursor.fetchone()[0]
        connection.commit()
        return review_id
    except Exception as e:
        connection.rollback()
        logging.error(f"Error creating review details: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def verify_review(review_id, verified_by_user_id):
    """Mark review as verified"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = """
            UPDATE review_details 
            SET is_verified = true, verified_by = %s, verified_at = CURRENT_TIMESTAMP
            WHERE review_id = %s
        """
        cursor.execute(query, (verified_by_user_id, review_id))
        connection.commit()
        return cursor.rowcount > 0
    except Exception as e:
        connection.rollback()
        logging.error(f"Error verifying review: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

# ===============================================
# DASHBOARD & ANALYTICS OPERATIONS
# ===============================================

def get_dashboard_stats(recruiter_id):
    """Get dashboard statistics for a recruiter"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        recruiter_id_str = str(recruiter_id)
        
        stats = {}
        
        # Total tickets raised
        cursor.execute(
            "SELECT COUNT(*) FROM review_tickets WHERE recruiter_id = %s AND is_active = true",
            (recruiter_id_str,)
        )
        stats['total_raised'] = cursor.fetchone()[0]
        
        # Tickets by status
        cursor.execute("""
            SELECT ticket_status, COUNT(*) 
            FROM review_tickets 
            WHERE recruiter_id = %s AND is_active = true 
            GROUP BY ticket_status
        """, (recruiter_id_str,))
        
        status_counts = dict(cursor.fetchall())
        stats['email_sent'] = status_counts.get('email_sent', 0)
        stats['in_progress'] = status_counts.get('in_progress', 0)
        stats['reminder_sent'] = status_counts.get('reminder_sent', 0)
        stats['review_received'] = status_counts.get('review_received', 0)
        stats['closed'] = status_counts.get('closed', 0)
        stats['expired'] = status_counts.get('expired', 0)
        
        # Pending reviews (not closed)
        stats['pending_reviews'] = (stats['email_sent'] + stats['in_progress'] + 
                                   stats['reminder_sent'])
        
        # Overdue tickets
        cursor.execute("""
            SELECT COUNT(*) 
            FROM review_tickets 
            WHERE recruiter_id = %s AND is_active = true 
            AND ticket_status NOT IN ('review_received', 'closed', 'expired')
            AND review_due_date < CURRENT_DATE
        """, (recruiter_id_str,))
        stats['overdue_tickets'] = cursor.fetchone()[0]
        
        # Average review rating
        cursor.execute("""
            SELECT AVG(rd.review_stars) 
            FROM review_details rd
            JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            WHERE rt.recruiter_id = %s AND rd.review_stars IS NOT NULL
        """, (recruiter_id_str,))
        
        avg_rating = cursor.fetchone()[0]
        stats['average_rating'] = float(avg_rating) if avg_rating else 0.0
        
        return stats
    except Exception as e:
        logging.error(f"Error getting dashboard stats: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_monthly_review_stats(recruiter_id, months=12):
    """Get monthly review statistics"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        recruiter_id_str = str(recruiter_id)
        
        query = """
            SELECT 
                DATE_TRUNC('month', rt.created_at) as month,
                COUNT(*) as reviews_raised,
                COUNT(CASE WHEN rt.ticket_status = 'review_received' THEN 1 END) as reviews_received,
                COUNT(CASE WHEN rt.ticket_status = 'closed' THEN 1 END) as reviews_closed,
                AVG(rd.review_stars) as avg_rating
            FROM review_tickets rt
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
            WHERE rt.recruiter_id = %s AND rt.is_active = true
            AND rt.created_at >= CURRENT_DATE - INTERVAL '%s months'
            GROUP BY DATE_TRUNC('month', rt.created_at)
            ORDER BY month
        """
        cursor.execute(query, (recruiter_id_str, months))
        stats = cursor.fetchall()
        return [dict(stat) for stat in stats]
    except Exception as e:
        logging.error(f"Error getting monthly review stats: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_overdue_tickets(days_overdue=0):
    """Get overdue tickets across all recruiters"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT rt.*, 
                   p.cfirstname, p.clastname, p.cemail,
                   u.user_name as recruiter_name, u.user_email as recruiter_email,
                   (CURRENT_DATE - rt.review_due_date) as days_overdue
            FROM review_tickets rt
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            JOIN users u ON rt.recruiter_id = u.user_id
            WHERE rt.ticket_status NOT IN ('review_received', 'closed', 'expired')
            AND rt.review_due_date < CURRENT_DATE - INTERVAL '%s days'
            AND rt.is_active = true
            ORDER BY rt.review_due_date
        """
        cursor.execute(query, (days_overdue,))
        tickets = cursor.fetchall()
        return [dict(ticket) for ticket in tickets]
    except Exception as e:
        logging.error(f"Error getting overdue tickets: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

# ===============================================
# ACTIVITY LOGGING
# ===============================================

def log_user_activity(user_id, activity_type, description, additional_data=None, ip_address=None, user_agent=None):
    """Log user activity"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = """
            INSERT INTO user_activity_logs (user_id, activity_type, activity_description,
                                           additional_data, ip_address, user_agent)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        
        # Convert additional_data to JSON if it's a dict
        if isinstance(additional_data, dict):
            additional_data = json.dumps(additional_data)
        
        cursor.execute(query, (user_id, activity_type, description, 
                             additional_data, ip_address, user_agent))
        connection.commit()
    except Exception as e:
        connection.rollback()
        logging.error(f"Error logging user activity: {e}")
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_user_activity_logs(user_id, limit=100, activity_type=None):
    """Get user activity logs"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT * FROM user_activity_logs 
            WHERE user_id = %s
        """
        params = [user_id]
        
        if activity_type:
            query += " AND activity_type = %s"
            params.append(activity_type)
        
        query += " ORDER BY created_at DESC LIMIT %s"
        params.append(limit)
        
        cursor.execute(query, params)
        logs = cursor.fetchall()
        return [dict(log) for log in logs]
    except Exception as e:
        logging.error(f"Error getting user activity logs: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

# ===============================================
# UTILITY FUNCTIONS
# ===============================================

def get_system_stats():
    """Get overall system statistics"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        stats = {}
        
        # Total users
        cursor.execute("SELECT COUNT(*) FROM users WHERE is_active = true")
        stats['total_users'] = cursor.fetchone()[0]
        
        # Total candidates
        cursor.execute("SELECT COUNT(*) FROM paperworkdetails")
        stats['total_candidates'] = cursor.fetchone()[0]
        
        # Total tickets
        cursor.execute("SELECT COUNT(*) FROM review_tickets WHERE is_active = true")
        stats['total_tickets'] = cursor.fetchone()[0]
        
        # Total reviews received
        cursor.execute("""
            SELECT COUNT(*) FROM review_tickets 
            WHERE ticket_status = 'review_received' AND is_active = true
        """)
        stats['total_reviews'] = cursor.fetchone()[0]
        
        # Success rate
        if stats['total_tickets'] > 0:
            stats['success_rate'] = (stats['total_reviews'] / stats['total_tickets']) * 100
        else:
            stats['success_rate'] = 0.0
        
        return stats
    except Exception as e:
        logging.error(f"Error getting system stats: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def cleanup_expired_tickets():
    """Mark overdue tickets as expired (can be run as a scheduled job)"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        # Mark tickets as expired if they are 30 days past due date
        query = """
            UPDATE review_tickets 
            SET ticket_status = 'expired' 
            WHERE ticket_status NOT IN ('review_received', 'closed', 'expired')
            AND review_due_date < CURRENT_DATE - INTERVAL '30 days'
            AND is_active = true
        """
        cursor.execute(query)
        expired_count = cursor.rowcount
        connection.commit()
        
        logging.info(f"Marked {expired_count} tickets as expired")
        return expired_count
    except Exception as e:
        connection.rollback()
        logging.error(f"Error cleaning up expired tickets: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

# ===============================================
# USER SIGNATURE OPERATIONS
# ===============================================

def get_user_signatures(user_id):
    """Get all signatures for a user"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT signature_id, signature_name, signature_html, is_default, is_active, 
                   created_at, updated_at
            FROM user_signatures 
            WHERE user_id = %s AND is_active = true 
            ORDER BY is_default DESC, signature_name ASC
        """
        cursor.execute(query, (user_id,))
        signatures = cursor.fetchall()
        return [dict(signature) for signature in signatures]
    except Exception as e:
        logging.error(f"Error getting user signatures: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_signature_by_id(signature_id, user_id):
    """Get a specific signature by ID (with user verification)"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT signature_id, signature_name, signature_html, is_default, is_active,
                   created_at, updated_at
            FROM user_signatures 
            WHERE signature_id = %s AND user_id = %s AND is_active = true
        """
        cursor.execute(query, (signature_id, user_id))
        signature = cursor.fetchone()
        return dict(signature) if signature else None
    except Exception as e:
        logging.error(f"Error getting signature by ID: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def create_user_signature(signature_data):
    """Create a new user signature"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = """
            INSERT INTO user_signatures (user_id, signature_name, signature_html, is_default)
            VALUES (%(user_id)s, %(signature_name)s, %(signature_html)s, %(is_default)s)
            RETURNING signature_id
        """
        cursor.execute(query, signature_data)
        signature_id = cursor.fetchone()[0]
        connection.commit()
        return signature_id
    except Exception as e:
        connection.rollback()
        logging.error(f"Error creating user signature: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def update_user_signature(signature_id, user_id, update_data):
    """Update a user signature"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        # Build dynamic update query
        set_clauses = []
        params = {}
        
        for key, value in update_data.items():
            if key in ['signature_name', 'signature_html', 'is_default']:
                set_clauses.append(f"{key} = %({key})s")
                params[key] = value
        
        if not set_clauses:
            return False
        
        params['signature_id'] = signature_id
        params['user_id'] = user_id
        
        query = f"""
            UPDATE user_signatures 
            SET {', '.join(set_clauses)} 
            WHERE signature_id = %(signature_id)s AND user_id = %(user_id)s
        """
        
        cursor.execute(query, params)
        connection.commit()
        return cursor.rowcount > 0
    except Exception as e:
        connection.rollback()
        logging.error(f"Error updating user signature: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def delete_user_signature(signature_id, user_id):
    """Delete a user signature (soft delete)"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        # Check if this is the default signature
        cursor.execute("""
            SELECT is_default FROM user_signatures 
            WHERE signature_id = %s AND user_id = %s AND is_active = true
        """, (signature_id, user_id))
        
        result = cursor.fetchone()
        if not result:
            return False
        
        is_default = result[0]
        
        # Soft delete the signature
        cursor.execute("""
            UPDATE user_signatures 
            SET is_active = false 
            WHERE signature_id = %s AND user_id = %s
        """, (signature_id, user_id))
        
        # If this was the default signature, make another one default
        if is_default:
            cursor.execute("""
                UPDATE user_signatures 
                SET is_default = true 
                WHERE user_id = %s AND is_active = true 
                AND signature_id != %s
                ORDER BY created_at ASC 
                LIMIT 1
            """, (user_id, signature_id))
        
        connection.commit()
        return cursor.rowcount > 0
    except Exception as e:
        connection.rollback()
        logging.error(f"Error deleting user signature: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def set_default_signature(signature_id, user_id):
    """Set a signature as the default for a user"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        # First, unset all defaults for this user
        cursor.execute("""
            UPDATE user_signatures 
            SET is_default = false 
            WHERE user_id = %s AND is_active = true
        """, (user_id,))
        
        # Then set the specified signature as default
        cursor.execute("""
            UPDATE user_signatures 
            SET is_default = true 
            WHERE signature_id = %s AND user_id = %s AND is_active = true
        """, (signature_id, user_id))
        
        connection.commit()
        return cursor.rowcount > 0
    except Exception as e:
        connection.rollback()
        logging.error(f"Error setting default signature: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_default_signature(user_id):
    """Get the default signature for a user"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT signature_id, signature_name, signature_html, created_at, updated_at
            FROM user_signatures 
            WHERE user_id = %s AND is_default = true AND is_active = true
            LIMIT 1
        """
        cursor.execute(query, (user_id,))
        signature = cursor.fetchone()
        return dict(signature) if signature else None
    except Exception as e:
        logging.error(f"Error getting default signature: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

# ===============================================
# REMINDER SYSTEM FUNCTIONS
# ===============================================

def get_pending_review_reminders():
    """Get tickets that need 24-hour reminder after review request"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT rt.ticket_id, rt.ticket_number, rt.candidate_id, rt.recruiter_id,
                   rt.email_sent_at, rt.review_request_date, rt.ticket_status,
                   p.cfirstname, p.clastname, p.cemail, p.job_title, p.start_date,
                   u.user_name as recruiter_name, u.user_email as recruiter_email,
                   c.client_name, g.geo_name
            FROM review_tickets rt
            JOIN paperworkdetails p ON rt.candidate_id = p.id
            JOIN users u ON rt.recruiter_id = u.user_id
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN geo_locations g ON rt.geo_id = g.geo_id
            WHERE rt.ticket_status IN ('email_sent', 'in_progress', 'reminder_sent')
            AND rt.is_active = true
            AND rt.email_sent_at <= NOW() - INTERVAL '24 hours'
            AND (rt.last_24hr_reminder_sent_at IS NULL OR rt.last_24hr_reminder_sent_at <= NOW() - INTERVAL '7 days')
            ORDER BY rt.email_sent_at ASC
        """
        cursor.execute(query)
        tickets = cursor.fetchall()
        return [dict(ticket) for ticket in tickets]
    except Exception as e:
        logging.error(f"Error getting pending review reminders: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_unrequested_candidates():
    """Get candidates who started 7+ days ago but haven't had review requests"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT DISTINCT p.id as candidate_id, p.cfirstname, p.clastname, p.cemail, 
                   p.job_title, p.start_date, p.recruiter_name, p.project_location,
                   c.client_name, g.geo_name, i.industry_name,
                   u.user_id as recruiter_user_id, u.user_name as recruiter_full_name, 
                   u.user_email as recruiter_email,
                   EXTRACT(days FROM (CURRENT_DATE - p.start_date)) as days_since_start
            FROM paperworkdetails p
            LEFT JOIN clients c ON p.client_id = c.client_id
            LEFT JOIN geo_locations g ON p.geo_id = g.geo_id
            LEFT JOIN industries i ON p.industry_id = i.industry_id
            LEFT JOIN users u ON p.recruiter_name LIKE CONCAT('%%', u.employee_id, '%%')
            WHERE p.start_date IS NOT NULL
            AND p.start_date <= CURRENT_DATE - INTERVAL '7 days'
            AND p.id NOT IN (
                SELECT DISTINCT candidate_id 
                FROM review_tickets 
                WHERE is_active = true
            )
            AND u.user_id IS NOT NULL
            ORDER BY p.start_date ASC
        """
        cursor.execute(query)
        candidates = cursor.fetchall()
        return [dict(candidate) for candidate in candidates]
    except Exception as e:
        logging.error(f"Error getting unrequested candidates: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def update_24hr_reminder_sent(ticket_id):
    """Update the 24-hour reminder sent timestamp"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = """
            UPDATE review_tickets 
            SET last_24hr_reminder_sent_at = CURRENT_TIMESTAMP
            WHERE ticket_id = %s
        """
        cursor.execute(query, (ticket_id,))
        connection.commit()
        return cursor.rowcount > 0
    except Exception as e:
        connection.rollback()
        logging.error(f"Error updating 24hr reminder timestamp: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def create_unrequested_reminder_log(recruiter_id, candidate_ids, reminder_data):
    """Log when unrequested candidate reminders are sent"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = """
            INSERT INTO unrequested_reminders_log (recruiter_id, candidate_ids, reminder_sent_at, 
                                                 candidate_count, reminder_type, email_content)
            VALUES (%s, %s, CURRENT_TIMESTAMP, %s, 'unrequested_candidates', %s)
            RETURNING log_id
        """
        cursor.execute(query, (
            recruiter_id, 
            json.dumps(candidate_ids), 
            len(candidate_ids),
            json.dumps(reminder_data)
        ))
        log_id = cursor.fetchone()[0]
        connection.commit()
        return log_id
    except Exception as e:
        connection.rollback()
        logging.error(f"Error creating unrequested reminder log: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_unrequested_reminders_for_recruiter(recruiter_id, days_back=30):
    """Get unrequested reminder history for a recruiter"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT * FROM unrequested_reminders_log 
            WHERE recruiter_id = %s 
            AND reminder_sent_at >= CURRENT_DATE - INTERVAL '%s days'
            ORDER BY reminder_sent_at DESC
        """
        cursor.execute(query, (recruiter_id, days_back))
        reminders = cursor.fetchall()
        return [dict(reminder) for reminder in reminders]
    except Exception as e:
        logging.error(f"Error getting unrequested reminders for recruiter: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

# ===============================================
# CANDIDATE COMMENTS OPERATIONS
# ===============================================

def create_candidate_comment(comment_data):
    """Create a new candidate comment"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = """
            INSERT INTO candidate_comments (candidate_id, recruiter_id, comment_text, comment_reason,
                                          comment_type, related_ticket_id, is_active)
            VALUES (%(candidate_id)s, %(recruiter_id)s, %(comment_text)s, %(comment_reason)s,
                   %(comment_type)s, %(related_ticket_id)s, %(is_active)s)
            RETURNING comment_id
        """
        cursor.execute(query, comment_data)
        comment_id = cursor.fetchone()[0]
        connection.commit()
        return comment_id
    except Exception as e:
        connection.rollback()
        logging.error(f"Error creating candidate comment: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_candidate_comments(candidate_id, recruiter_id=None):
    """Get comments for a candidate"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT cc.*, u.user_name as recruiter_name, u.user_email as recruiter_email
            FROM candidate_comments cc
            JOIN users u ON cc.recruiter_id = u.user_id
            WHERE cc.candidate_id = %s AND cc.is_active = true
        """
        params = [candidate_id]
        
        if recruiter_id:
            query += " AND cc.recruiter_id = %s"
            params.append(recruiter_id)
        
        query += " ORDER BY cc.created_at DESC"
        
        cursor.execute(query, params)
        comments = cursor.fetchall()
        return [dict(comment) for comment in comments]
    except Exception as e:
        logging.error(f"Error getting candidate comments: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def update_candidate_comment(comment_id, recruiter_id, update_data):
    """Update a candidate comment"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        # Build dynamic update query
        set_clauses = []
        params = {}
        
        allowed_fields = ['comment_text', 'comment_reason', 'comment_type']
        for key, value in update_data.items():
            if key in allowed_fields:
                set_clauses.append(f"{key} = %({key})s")
                params[key] = value
        
        if not set_clauses:
            return False
        
        params['comment_id'] = comment_id
        params['recruiter_id'] = recruiter_id
        
        query = f"""
            UPDATE candidate_comments 
            SET {', '.join(set_clauses)}, updated_at = CURRENT_TIMESTAMP
            WHERE comment_id = %(comment_id)s AND recruiter_id = %(recruiter_id)s AND is_active = true
        """
        
        cursor.execute(query, params)
        connection.commit()
        return cursor.rowcount > 0
    except Exception as e:
        connection.rollback()
        logging.error(f"Error updating candidate comment: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def delete_candidate_comment(comment_id, recruiter_id):
    """Delete (soft delete) a candidate comment"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        query = """
            UPDATE candidate_comments 
            SET is_active = false, updated_at = CURRENT_TIMESTAMP
            WHERE comment_id = %(comment_id)s AND recruiter_id = %(recruiter_id)s AND is_active = true
        """
        cursor.execute(query, {'comment_id': comment_id, 'recruiter_id': recruiter_id})
        connection.commit()
        return cursor.rowcount > 0
    except Exception as e:
        connection.rollback()
        logging.error(f"Error deleting candidate comment: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)


# Add this function to your database.py file in the REVIEW TICKET OPERATIONS section

def update_ticket_status_with_notes(ticket_id, status, notes=None, updated_by=None):
    """Update ticket status with enhanced logging and validation"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor()
        
        # Build the update query with optional fields
        query = "UPDATE review_tickets SET ticket_status = %s, updated_at = CURRENT_TIMESTAMP"
        params = [status]
        
        if notes:
            query += ", notes = %s"
            params.append(notes)
        
        if updated_by:
            query += ", updated_by = %s"
            params.append(updated_by)
        
        # Handle specific status transitions
        if status == 'reminder_sent':
            query += ", reminder_sent_count = reminder_sent_count + 1, last_reminder_sent_at = CURRENT_TIMESTAMP"
        elif status == 'review_received':
            query += ", review_received_at = CURRENT_TIMESTAMP"
        elif status in ['closed', 'expired', 'cancelled']:
            query += ", closed_at = CURRENT_TIMESTAMP"
        
        query += " WHERE ticket_id = %s"
        params.append(ticket_id)
        
        cursor.execute(query, params)
        connection.commit()
        
        # Log the status change in ticket history (if you have a history table)
        try:
            history_query = """
                INSERT INTO ticket_status_history (ticket_id, old_status, new_status, updated_by, notes, updated_at)
                SELECT %s, ticket_status, %s, %s, %s, CURRENT_TIMESTAMP
                FROM review_tickets 
                WHERE ticket_id = %s
            """
            cursor.execute(history_query, (ticket_id, status, updated_by, notes, ticket_id))
            connection.commit()
        except Exception as history_error:
            logging.warning(f"Failed to log ticket history: {history_error}")
            # Don't fail the main update if history logging fails
        
        return cursor.rowcount > 0
        
    except Exception as e:
        connection.rollback()
        logging.error(f"Error updating ticket status with notes: {e}")
        raise e
    finally:
        cursor.close()
        db_manager.put_connection(connection)

def get_ticket_status_history(ticket_id):
    """Get status change history for a ticket"""
    connection = db_manager.get_connection()
    try:
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = """
            SELECT tsh.*, u.user_name as updated_by_name
            FROM ticket_status_history tsh
            LEFT JOIN users u ON tsh.updated_by = u.user_id
            WHERE tsh.ticket_id = %s
            ORDER BY tsh.updated_at DESC
        """
        cursor.execute(query, (ticket_id,))
        history = cursor.fetchall()
        return [dict(h) for h in history]
    except Exception as e:
        logging.error(f"Error getting ticket status history: {e}")
        return []
    finally:
        cursor.close()
        db_manager.put_connection(connection)


# database.py - Add these functions to your existing file

import psycopg2
import psycopg2.extras
import logging
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

def get_user_review_incentives(user_id, start_date, end_date, page=1, per_page=20):
    """
    Get review incentive data for a specific user
    """
    try:
        connection = db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Calculate offset
        offset = (page - 1) * per_page
        
        # Query to get user's reviews
        query = """
            SELECT 
                rd.review_id,
                rd.review_received_date as review_date,
                rd.review_stars,
                rd.review_message,
                rt.ticket_id,
                rt.ticket_number,
                pd.id as candidate_id,
                pd.cfirstname as candidate_first_name,
                pd.clastname as candidate_last_name,
                pd.cemail as candidate_email,
                pd.job_title,
                pd.project_location,
                pd.end_client,
                c.client_name,
                c.client_id
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
            LEFT JOIN clients c ON pd.client_id = c.client_id
            WHERE rt.recruiter_id = %s
                AND rd.review_received_date BETWEEN %s AND %s
            ORDER BY rd.review_received_date DESC
            LIMIT %s OFFSET %s
        """
        
        cursor.execute(query, (user_id, start_date, end_date, per_page, offset))
        records = cursor.fetchall()
        
        # Get total count
        count_query = """
            SELECT COUNT(*) as total
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            WHERE rt.recruiter_id = %s
                AND rd.review_received_date BETWEEN %s AND %s
        """
        
        cursor.execute(count_query, (user_id, start_date, end_date))
        total_count = cursor.fetchone()['total']
        
        cursor.close()
        db_manager.put_connection(connection)
        
        return {
            'records': [dict(record) for record in records],
            'total_count': total_count
        }
        
    except Exception as e:
        logging.error(f"Database error in get_user_review_incentives: {e}")
        if connection:
            db_manager.put_connection(connection)
        raise e


def get_user_incentive_summary(user_id, start_date, end_date):
    """
    Get incentive summary for a specific user
    """
    try:
        connection = db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        query = """
            SELECT 
                COUNT(*) as total_reviews,
                COUNT(*) * 1000 as total_amount,
                AVG(rd.review_stars) as avg_rating,
                COUNT(CASE WHEN rd.review_stars = 5 THEN 1 END) as five_star_count,
                COUNT(CASE WHEN rd.review_stars = 4 THEN 1 END) as four_star_count,
                COUNT(CASE WHEN rd.review_stars = 3 THEN 1 END) as three_star_count,
                COUNT(CASE WHEN rd.review_stars <= 2 THEN 1 END) as low_star_count,
                COUNT(DISTINCT pd.id) as unique_candidates,
                COUNT(DISTINCT c.client_id) as unique_clients,
                MIN(rd.review_received_date) as first_review_date,
                MAX(rd.review_received_date) as last_review_date
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
            LEFT JOIN clients c ON pd.client_id = c.client_id
            WHERE rt.recruiter_id = %s
                AND rd.review_received_date BETWEEN %s AND %s
        """
        
        cursor.execute(query, (user_id, start_date, end_date))
        result = cursor.fetchone()
        
        cursor.close()
        db_manager.put_connection(connection)
        
        if result:
            return {
                'total_reviews': result['total_reviews'] or 0,
                'total_amount': result['total_amount'] or 0,
                'avg_rating': round(float(result['avg_rating']), 2) if result['avg_rating'] else 0,
                'five_star_count': result['five_star_count'] or 0,
                'four_star_count': result['four_star_count'] or 0,
                'three_star_count': result['three_star_count'] or 0,
                'low_star_count': result['low_star_count'] or 0,
                'unique_candidates': result['unique_candidates'] or 0,
                'unique_clients': result['unique_clients'] or 0,
                'first_review_date': result['first_review_date'].isoformat() if result['first_review_date'] else None,
                'last_review_date': result['last_review_date'].isoformat() if result['last_review_date'] else None
            }
        else:
            return {
                'total_reviews': 0,
                'total_amount': 0,
                'avg_rating': 0,
                'five_star_count': 0,
                'four_star_count': 0,
                'three_star_count': 0,
                'low_star_count': 0,
                'unique_candidates': 0,
                'unique_clients': 0,
                'first_review_date': None,
                'last_review_date': None
            }
        
    except Exception as e:
        logging.error(f"Database error in get_user_incentive_summary: {e}")
        if connection:
            db_manager.put_connection(connection)
        raise e


def get_user_incentive_history(user_id, months=6):
    """
    Get monthly incentive history for a user
    """
    try:
        connection = db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Calculate start date (beginning of month X months ago)
        end_date = datetime.now().date()
        start_date = end_date - relativedelta(months=months)
        start_date = start_date.replace(day=1)
        
        query = """
            SELECT 
                DATE_TRUNC('month', rd.review_received_date) as month,
                COUNT(*) as review_count,
                COUNT(*) * 1000 as amount,
                AVG(rd.review_stars) as avg_rating,
                COUNT(DISTINCT pd.id) as unique_candidates
            FROM review_details rd
            INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
            INNER JOIN paperworkdetails pd ON rt.candidate_id = pd.id
            WHERE rt.recruiter_id = %s
                AND rd.review_received_date >= %s
            GROUP BY DATE_TRUNC('month', rd.review_received_date)
            ORDER BY month DESC
        """
        
        cursor.execute(query, (user_id, start_date))
        results = cursor.fetchall()
        
        # Format results
        history = []
        for row in results:
            history.append({
                'month': row['month'].strftime('%B %Y'),
                'month_date': row['month'].isoformat(),
                'review_count': row['review_count'],
                'amount': row['amount'],
                'avg_rating': round(float(row['avg_rating']), 2) if row['avg_rating'] else 0,
                'unique_candidates': row['unique_candidates']
            })
        
        cursor.close()
        db_manager.put_connection(connection)
        
        return history
        
    except Exception as e:
        logging.error(f"Database error in get_user_incentive_history: {e}")
        if connection:
            db_manager.put_connection(connection)
        raise e


def get_user_ranking(user_id, start_date, end_date):
    """
    Get user's ranking among all recruiters for the period
    """
    try:
        connection = db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Get all recruiters' performance
        query = """
            WITH recruiter_stats AS (
                SELECT 
                    rt.recruiter_id,
                    u.user_name,
                    COUNT(rd.review_id) as review_count,
                    AVG(rd.review_stars) as avg_rating
                FROM review_details rd
                INNER JOIN review_tickets rt ON rd.ticket_id = rt.ticket_id
                INNER JOIN users u ON rt.recruiter_id = u.user_id
                WHERE rd.review_received_date BETWEEN %s AND %s
                GROUP BY rt.recruiter_id, u.user_name
            ),
            ranked_recruiters AS (
                SELECT 
                    recruiter_id,
                    user_name,
                    review_count,
                    avg_rating,
                    RANK() OVER (ORDER BY review_count DESC) as review_rank,
                    RANK() OVER (ORDER BY avg_rating DESC) as rating_rank,
                    COUNT(*) OVER () as total_recruiters
                FROM recruiter_stats
            )
            SELECT *
            FROM ranked_recruiters
            WHERE recruiter_id = %s
        """
        
        cursor.execute(query, (start_date, end_date, user_id))
        result = cursor.fetchone()
        
        cursor.close()
        db_manager.put_connection(connection)
        
        if result:
            return {
                'review_count_rank': result['review_rank'],
                'rating_rank': result['rating_rank'],
                'total_recruiters': result['total_recruiters'],
                'review_count': result['review_count'],
                'avg_rating': round(float(result['avg_rating']), 2) if result['avg_rating'] else 0
            }
        else:
            return None
        
    except Exception as e:
        logging.error(f"Database error in get_user_ranking: {e}")
        if connection:
            db_manager.put_connection(connection)
        raise e


def get_user_team_comparison(user_id, start_date, end_date):
    """
    Compare user's performance with team average
    """
    try:
        connection = db_manager.get_connection()
        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # First get user's team
        cursor.execute("SELECT team_id FROM users WHERE user_id = %s", (user_id,))
        team_result = cursor.fetchone()
        
        if not team_result or not team_result['team_id']:
            cursor.close()
            db_manager.put_connection(connection)
            return None
        
        team_id = team_result['team_id']
        
        # Get team statistics
        query = """
            SELECT 
                u.user_id,
                u.user_name,
                COUNT(rd.review_id) as review_count,
                AVG(rd.review_stars) as avg_rating
            FROM users u
            LEFT JOIN review_tickets rt ON u.user_id = rt.recruiter_id
            LEFT JOIN review_details rd ON rt.ticket_id = rd.ticket_id
                AND rd.review_received_date BETWEEN %s AND %s
            WHERE u.team_id = %s
            GROUP BY u.user_id, u.user_name
        """
        
        cursor.execute(query, (start_date, end_date, team_id))
        team_members = cursor.fetchall()
        
        # Calculate team averages
        if team_members:
            team_total_reviews = sum(m['review_count'] or 0 for m in team_members)
            team_total_members = len(team_members)
            team_avg_reviews = team_total_reviews / team_total_members if team_total_members > 0 else 0
            
            ratings = [m['avg_rating'] for m in team_members if m['avg_rating']]
            team_avg_rating = sum(ratings) / len(ratings) if ratings else 0
            
            # Find user's stats
            user_stats = next((m for m in team_members if m['user_id'] == user_id), None)
            
            comparison = {
                'team_id': team_id,
                'team_member_count': team_total_members,
                'user_reviews': user_stats['review_count'] if user_stats else 0,
                'team_avg_reviews': round(team_avg_reviews, 2),
                'user_rating': round(float(user_stats['avg_rating']), 2) if user_stats and user_stats['avg_rating'] else 0,
                'team_avg_rating': round(team_avg_rating, 2),
                'user_rank_in_team': sorted(team_members, key=lambda x: x['review_count'] or 0, reverse=True).index(user_stats) + 1 if user_stats else None
            }
        else:
            comparison = None
        
        cursor.close()
        db_manager.put_connection(connection)
        
        return comparison
        
    except Exception as e:
        logging.error(f"Database error in get_user_team_comparison: {e}")
        if connection:
            db_manager.put_connection(connection)
        raise e
