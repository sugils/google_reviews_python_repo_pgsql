"""
MySQL to PostgreSQL Data Sync API
Handles periodic data synchronization from PHP MySQL DB to Flask PostgreSQL DB
"""

from flask import Flask, jsonify
from flask_cors import CORS
import mysql.connector
import psycopg2
from psycopg2.extras import execute_batch
from datetime import datetime
import os
from dotenv import load_dotenv
import logging

load_dotenv()

app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# MySQL Configuration (PHP Database)
MYSQL_CONFIG = {
    'host': os.getenv('MYSQL_HOST', 'localhost'),
    'user': os.getenv('MYSQL_USER', 'formdata'),
    'password': os.getenv('MYSQL_PASSWORD', 'formdata@123'),
    'database': os.getenv('MYSQL_DATABASE', 'formdata'),
    'port': int(os.getenv('MYSQL_PORT', 3306))
}

# PostgreSQL Configuration
PG_CONFIG = {
    'host': os.getenv('PG_HOST', 'localhost'),
    'user': os.getenv('PG_USER', 'postgres'),
    'password': os.getenv('PG_PASSWORD', ''),
    'database': os.getenv('PG_DATABASE', 'your_pg_db'),
    'port': int(os.getenv('PG_PORT', 5432))
}


def get_mysql_connection():
    """Create MySQL connection"""
    try:
        logger.info(f"Attempting MySQL connection to {MYSQL_CONFIG['host']}:{MYSQL_CONFIG['port']}")
        logger.info(f"Using user: {MYSQL_CONFIG['user']}, database: {MYSQL_CONFIG['database']}")
        
        conn = mysql.connector.connect(**MYSQL_CONFIG)
        logger.info("MySQL connection successful")
        return conn
    except mysql.connector.Error as e:
        logger.error(f"MySQL Connection Error: {e}")
        logger.error(f"Error Code: {e.errno}")
        logger.error(f"SQL State: {e.sqlstate}")
        logger.error(f"Error Message: {e.msg}")
        raise


def get_pg_connection():
    """Create PostgreSQL connection"""
    try:
        conn = psycopg2.connect(**PG_CONFIG)
        return conn
    except psycopg2.Error as e:
        logger.error(f"PostgreSQL Connection Error: {e}")
        raise


@app.route('/api/sync/test-mysql', methods=['GET'])
def test_mysql_fetch():
    """Test endpoint to fetch data from MySQL (for testing)"""
    try:
        conn = get_mysql_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Fetch recent records for testing
        query = """
            SELECT * FROM paperworkdetails 
            ORDER BY created_at DESC 
            LIMIT 10
        """
        cursor.execute(query)
        records = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        # Convert datetime objects to strings
        for record in records:
            for key, value in record.items():
                if isinstance(value, (datetime)):
                    record[key] = value.isoformat()
        
        return jsonify({
            'success': True,
            'count': len(records),
            'data': records
        }), 200
        
    except Exception as e:
        logger.error(f"Test MySQL Fetch Error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/sync/fetch-new-records', methods=['GET'])
def fetch_new_records():
    """Fetch only new records from MySQL that don't exist in PostgreSQL"""
    try:
        mysql_conn = get_mysql_connection()
        pg_conn = get_pg_connection()
        
        mysql_cursor = mysql_conn.cursor(dictionary=True)
        pg_cursor = pg_conn.cursor()
        
        # Get existing pwcodes from PostgreSQL
        pg_cursor.execute("SELECT pwcode FROM paperworkdetails")
        existing_pwcodes = {row[0] for row in pg_cursor.fetchall()}
        
        # Fetch all records from MySQL
        mysql_cursor.execute("SELECT * FROM paperworkdetails ORDER BY created_at DESC")
        mysql_records = mysql_cursor.fetchall()
        
        # Filter new records
        new_records = [
            record for record in mysql_records 
            if record['pwcode'] not in existing_pwcodes
        ]
        
        mysql_cursor.close()
        mysql_conn.close()
        pg_cursor.close()
        pg_conn.close()
        
        # Convert datetime objects to strings
        for record in new_records:
            for key, value in record.items():
                if isinstance(value, datetime):
                    record[key] = value.isoformat()
        
        return jsonify({
            'success': True,
            'total_mysql_records': len(mysql_records),
            'existing_pg_records': len(existing_pwcodes),
            'new_records_count': len(new_records),
            'new_records': new_records[:5]  # Return first 5 for preview
        }), 200
        
    except Exception as e:
        logger.error(f"Fetch New Records Error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/sync/sync-data', methods=['POST'])
def sync_data():
    """
    Main sync endpoint - Fetches new data from MySQL and stores in PostgreSQL
    Only syncs records that don't exist in PG (based on pwcode)
    """
    try:
        mysql_conn = get_mysql_connection()
        pg_conn = get_pg_connection()
        
        mysql_cursor = mysql_conn.cursor(dictionary=True)
        pg_cursor = pg_conn.cursor()
        
        # Get existing pwcodes from PostgreSQL
        pg_cursor.execute("SELECT pwcode FROM paperworkdetails")
        existing_pwcodes = {row[0] for row in pg_cursor.fetchall()}
        
        logger.info(f"Found {len(existing_pwcodes)} existing records in PostgreSQL")
        
        # Fetch all records from MySQL
        mysql_cursor.execute("""
            SELECT * FROM paperworkdetails 
            ORDER BY created_at DESC
        """)
        mysql_records = mysql_cursor.fetchall()
        
        logger.info(f"Found {len(mysql_records)} total records in MySQL")
        
        # Filter new records
        new_records = [
            record for record in mysql_records 
            if record['pwcode'] not in existing_pwcodes
        ]
        
        logger.info(f"Identified {len(new_records)} new records to sync")
        
        if not new_records:
            mysql_cursor.close()
            mysql_conn.close()
            pg_cursor.close()
            pg_conn.close()
            return jsonify({
                'success': True,
                'message': 'No new records to sync',
                'synced_count': 0
            }), 200
        
        # Prepare insert query for PostgreSQL
        # Note: Excluding fields that don't exist in PG schema
        insert_query = """
            INSERT INTO paperworkdetails (
                cfirstname, clastname, cemail, cmobilenumber, cdob, clinkedinurl,
                ceipalid, clocation, chomeaddress, cssn, cwork_authorization_status,
                cv_validate_status, ccertifications, has_certifications, coverall_experience,
                crecent_job_title, ccandidate_source, cresume_attached, cphoto_id_attached,
                cwa_attached, cany_other_specify, employer_own_corporation, 
                employer_corporation_name, fed_id_number, contact_person_name,
                contact_person_designation, contact_person_address, contact_person_phone_number,
                contact_person_extension_number, contact_person_email_id, recruiter_name,
                benchsale_recruiter_name, benchsale_recruiter_phone_number,
                benchsale_recruiter_email_id, delivery_manager, delivery_account_lead,
                team_lead, associate_team_lead, client_account_lead, client_partner,
                associate_director_delivery, pt_support, pt_ownership, client, 
                client_manager, client_manager_email_id, end_client, geo, business_unit,
                entity, job_title, job_code, primary_skill, secondary_skill,
                experience_in_expertise_role, industry, business_track, project_location,
                start_date, end_date, duration, term, payrate, clientrate, margin,
                benifits, vendor_fee, payment_term, margin_deviation_approval,
                margin_deviation_reason, ratecard_adherence, ratecard_deviation_reason,
                ratecard_deviation_approved, payment_term_approval, payment_term_deviation_reason,
                coe_non_coe, type, status, reason, plc_code, plc_updated_at,
                plc_updated_by, created_at, submittedby, pwcode
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s
            )
        """
        
        # Prepare data for batch insert
        records_to_insert = []
        for record in new_records:
            records_to_insert.append((
                record.get('cfirstname'), record.get('clastname'), record.get('cemail'),
                record.get('cmobilenumber'), record.get('cdob'), record.get('clinkedinurl'),
                record.get('ceipalid'), record.get('clocation'), record.get('chomeaddress'),
                record.get('cssn'), record.get('cwork_authorization_status'),
                record.get('cv_validate_status'), record.get('ccertifications'),
                record.get('has_certifications'), record.get('coverall_experience'),
                record.get('crecent_job_title'), record.get('ccandidate_source'),
                record.get('cresume_attached'), record.get('cphoto_id_attached'),
                record.get('cwa_attached'), record.get('cany_other_specify'),
                record.get('employer_own_corporation'), record.get('employer_corporation_name'),
                record.get('fed_id_number'), record.get('contact_person_name'),
                record.get('contact_person_designation'), record.get('contact_person_address'),
                record.get('contact_person_phone_number'), record.get('contact_person_extension_number'),
                record.get('contact_person_email_id'), record.get('recruiter_name'),
                record.get('benchsale_recruiter_name'), record.get('benchsale_recruiter_phone_number'),
                record.get('benchsale_recruiter_email_id'), record.get('delivery_manager'),
                record.get('delivery_account_lead'), record.get('team_lead'),
                record.get('associate_team_lead'), record.get('client_account_lead'),
                record.get('client_partner'), record.get('associate_director_delivery'),
                record.get('pt_support'), record.get('pt_ownership'), record.get('client'),
                record.get('client_manager'), record.get('client_manager_email_id'),
                record.get('end_client'), record.get('geo'), record.get('business_unit'),
                record.get('entity'), record.get('job_title'), record.get('job_code'),
                record.get('primary_skill'), record.get('secondary_skill'),
                record.get('experience_in_expertise_role'), record.get('industry'),
                record.get('business_track'), record.get('project_location'),
                record.get('start_date'), record.get('end_date'), record.get('duration'),
                record.get('term'), record.get('payrate'), record.get('clientrate'),
                record.get('margin'), record.get('benifits'), record.get('vendor_fee'),
                record.get('payment_term'), record.get('margin_deviation_approval'),
                record.get('margin_deviation_reason'), record.get('ratecard_adherence'),
                record.get('ratecard_deviation_reason'), record.get('ratecard_deviation_approved'),
                record.get('payment_term_approval'), record.get('payment_term_deviation_reason'),
                record.get('coe_non_coe'), record.get('type'), record.get('status'),
                record.get('reason'), record.get('plc_code'), record.get('plc_updated_at'),
                record.get('plc_updated_by'), record.get('created_at'), record.get('submittedby'),
                record.get('pwcode')
            ))
        
        # Execute batch insert
        execute_batch(pg_cursor, insert_query, records_to_insert, page_size=100)
        pg_conn.commit()
        
        logger.info(f"Successfully synced {len(new_records)} records")
        
        # Close connections
        mysql_cursor.close()
        mysql_conn.close()
        pg_cursor.close()
        pg_conn.close()
        
        return jsonify({
            'success': True,
            'message': f'Successfully synced {len(new_records)} new records',
            'synced_count': len(new_records),
            'total_mysql_records': len(mysql_records),
            'existing_pg_records': len(existing_pwcodes)
        }), 200
        
    except Exception as e:
        logger.error(f"Sync Data Error: {e}")
        if pg_conn:
            pg_conn.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/sync/config', methods=['GET'])
def show_config():
    """Show current configuration (masked passwords)"""
    return jsonify({
        'mysql': {
            'host': MYSQL_CONFIG['host'],
            'port': MYSQL_CONFIG['port'],
            'user': MYSQL_CONFIG['user'],
            'password': '***' + MYSQL_CONFIG['password'][-3:] if MYSQL_CONFIG['password'] else 'NOT SET',
            'database': MYSQL_CONFIG['database']
        },
        'postgresql': {
            'host': PG_CONFIG['host'],
            'port': PG_CONFIG['port'],
            'user': PG_CONFIG['user'],
            'password': '***' + PG_CONFIG['password'][-3:] if PG_CONFIG['password'] else 'NOT SET',
            'database': PG_CONFIG['database']
        }
    }), 200


@app.route('/api/sync/test-connections', methods=['GET'])
def test_connections():
    """Test both MySQL and PostgreSQL connections"""
    result = {
        'mysql': {'connected': False, 'error': None},
        'postgresql': {'connected': False, 'error': None}
    }
    
    # Test MySQL
    try:
        conn = get_mysql_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        cursor.close()
        conn.close()
        result['mysql']['connected'] = True
        result['mysql']['message'] = 'MySQL connection successful'
    except Exception as e:
        result['mysql']['error'] = str(e)
        result['mysql']['message'] = f'MySQL connection failed: {str(e)}'
    
    # Test PostgreSQL
    try:
        conn = get_pg_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        cursor.close()
        conn.close()
        result['postgresql']['connected'] = True
        result['postgresql']['message'] = 'PostgreSQL connection successful'
    except Exception as e:
        result['postgresql']['error'] = str(e)
        result['postgresql']['message'] = f'PostgreSQL connection failed: {str(e)}'
    
    success = result['mysql']['connected'] and result['postgresql']['connected']
    
    return jsonify({
        'success': success,
        'connections': result
    }), 200 if success else 500


@app.route('/api/sync/status', methods=['GET', 'POST'])
def sync_status():
    """Get current sync status - compare record counts"""
    try:
        mysql_conn = get_mysql_connection()
        pg_conn = get_pg_connection()
        
        mysql_cursor = mysql_conn.cursor()
        pg_cursor = pg_conn.cursor()
        
        # Count MySQL records
        mysql_cursor.execute("SELECT COUNT(*) FROM paperworkdetails")
        mysql_count = mysql_cursor.fetchone()[0]
        
        # Count PostgreSQL records
        pg_cursor.execute("SELECT COUNT(*) FROM paperworkdetails")
        pg_count = pg_cursor.fetchone()[0]
        
        # Get latest record dates
        mysql_cursor.execute("SELECT MAX(created_at) FROM paperworkdetails")
        mysql_latest = mysql_cursor.fetchone()[0]
        
        pg_cursor.execute("SELECT MAX(created_at) FROM paperworkdetails")
        pg_latest = pg_cursor.fetchone()[0]
        
        mysql_cursor.close()
        mysql_conn.close()
        pg_cursor.close()
        pg_conn.close()
        
        return jsonify({
            'success': True,
            'mysql_records': mysql_count,
            'postgresql_records': pg_count,
            'records_to_sync': mysql_count - pg_count,
            'mysql_latest_record': mysql_latest.isoformat() if mysql_latest else None,
            'pg_latest_record': pg_latest.isoformat() if pg_latest else None,
            'in_sync': mysql_count == pg_count
        }), 200
        
    except Exception as e:
        logger.error(f"Sync Status Error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


if __name__ == '__main__':
    app.run(debug=True, port=5001)