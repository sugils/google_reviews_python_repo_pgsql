from flask import request, jsonify
from datetime import datetime, date
import logging

# Import ALL helper functions with correct names
from helper import (
    validate_required_fields, validate_email_format, validate_password_strength,
    hash_password, verify_password, generate_jwt_token, 
    send_email, format_email_template, send_24hr_review_reminder, 
    send_unrequested_candidates_reminder,
    extract_employee_id_from_recruiter_name, calculate_review_due_date,
    is_review_request_allowed, create_response, log_user_activity,
    validate_file_upload, sanitize_filename,
)

# Import ALL database functions
from database import (
    # User operations
    create_user, get_user_by_email, get_user_by_employee_id, 
    update_user_profile, update_user_last_login,
    
    # Lookup data operations
    get_geo_locations, get_business_units, get_business_functions, get_teams,
    get_clients, get_job_titles, get_skills, get_industries,
    
    # Candidate operations
    get_candidates_for_recruiter, get_candidate_by_id, get_upcoming_candidates,
    search_candidates,
    
    # Email template operations
    get_email_templates, get_template_by_id, create_email_template,
    
    # Review ticket operations
    create_review_ticket, get_tickets_for_recruiter, get_ticket_by_id,
    update_ticket_status, update_reminder_count, update_ticket_status_with_notes,  # Add this line
    get_ticket_status_history  ,
    
    # Review details operations
    create_review_details, verify_review,
    
    # Dashboard operations
    get_dashboard_stats, get_monthly_review_stats, get_overdue_tickets,
    
    # Activity logging
    log_user_activity as db_log_user_activity,
    
    # Signature operations
    get_user_signatures, get_signature_by_id, create_user_signature,
    update_user_signature, delete_user_signature, set_default_signature,
    get_default_signature,
    
    # Reminder operations
    get_pending_review_reminders, get_unrequested_candidates,
    update_24hr_reminder_sent, create_unrequested_reminder_log,
    
    # Comment operations
    create_candidate_comment, get_candidate_comments, 
    update_candidate_comment, delete_candidate_comment
)

class AuthController:
    @staticmethod
    def register():
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = [
                'user_name', 'user_email', 'employee_id', 'password', 'confirm_password',
                'bu_id', 'bf_id', 'team_id', 'geo_id'
            ]
            
            missing_fields = validate_required_fields(data, required_fields)
            if missing_fields:
                return create_response(False, f"Missing required fields: {', '.join(missing_fields)}", None, 400)
            
            # Validate email format
            if not validate_email_format(data['user_email']):
                return create_response(False, "Invalid email format", None, 400)
            
            # Validate password strength
            is_valid, message = validate_password_strength(data['password'])
            if not is_valid:
                return create_response(False, message, None, 400)
            
            # Check password confirmation
            if data['password'] != data['confirm_password']:
                return create_response(False, "Passwords do not match", None, 400)
            
            # Check if user already exists
            existing_user = get_user_by_email(data['user_email'])
            if existing_user:
                return create_response(False, "User with this email already exists", None, 400)
            
            existing_employee = get_user_by_employee_id(data['employee_id'])
            if existing_employee:
                return create_response(False, "User with this employee ID already exists", None, 400)
            
            # Hash password
            password_hash = hash_password(data['password'])
            
            # Prepare user data
            user_data = {
                'user_name': data['user_name'],
                'user_email': data['user_email'],
                'employee_id': data['employee_id'],
                'password_hash': password_hash,
                'role': data.get('role', 'recruiter'),
                'bu_id': data['bu_id'],
                'bf_id': data['bf_id'],
                'team_id': data['team_id'],
                'geo_id': data['geo_id'],
                'lead_recruiter': data.get('lead_recruiter'),
                'phone_number': data.get('phone_number')
            }
            
            # Create user
            user_id = create_user(user_data)
            
            # Log activity
            db_log_user_activity(user_id, "USER_REGISTRATION", "User registered successfully", 
                               {"employee_id": data['employee_id']})
            
            return create_response(True, "User registered successfully", {'user_id': user_id}, 201)
            
        except Exception as e:
            logging.error(f"Registration error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def login():
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = ['user_email', 'password']
            missing_fields = validate_required_fields(data, required_fields)
            if missing_fields:
                return create_response(False, f"Missing required fields: {', '.join(missing_fields)}", None, 400)
            
            # Get user by email
            user = get_user_by_email(data['user_email'])
            if not user:
                return create_response(False, "Invalid email or password", None, 401)
            
            # Verify password
            if not verify_password(data['password'], user['password_hash']):
                return create_response(False, "Invalid email or password", None, 401)
            
            # Update last login
            update_user_last_login(user['user_id'])
            
            # Generate JWT token
            token = generate_jwt_token(user)
            
            # Prepare user data (without sensitive info)
            user_data = {
                'user_id': user['user_id'],
                'user_name': user['user_name'],
                'user_email': user['user_email'],
                'employee_id': user['employee_id'],
                'role': user['role'],
                'geo_location': {
                    'geo_id': user['geo_id'],
                    'geo_name': user.get('geo_name'),
                    'geo_code': user.get('geo_code')
                },
                'business_unit': {
                    'bu_id': user['bu_id'],
                    'bu_name': user.get('bu_name')
                },
                'business_function': {
                    'bf_id': user['bf_id'],
                    'bf_name': user.get('bf_name')
                },
                'team': {
                    'team_id': user['team_id'],
                    'team_name': user.get('team_name')
                }
            }
            
            # Log activity
            db_log_user_activity(user['user_id'], "USER_LOGIN", "User logged in successfully")
            
            return create_response(True, "Login successful", {
                'token': token,
                'user': user_data
            })
            
        except Exception as e:
            logging.error(f"Login error: {e}")
            return create_response(False, "Internal server error", None, 500)

class UserController:
    @staticmethod
    def get_profile(current_user):
        try:
            user = get_user_by_employee_id(current_user['employee_id'])
            if not user:
                return create_response(False, "User not found", None, 404)
            
            # Remove sensitive data
            user_data = {k: v for k, v in user.items() if k != 'password_hash'}
            
            return create_response(True, "Profile retrieved successfully", user_data)
            
        except Exception as e:
            logging.error(f"Get profile error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def update_profile(current_user):
        try:
            data = request.get_json()
            
            # Fields that can be updated
            updatable_fields = [
                'user_name', 'bu_id', 'bf_id', 'team_id', 'geo_id', 
                'lead_recruiter', 'phone_number'
            ]
            
            # Filter only updatable fields from request
            update_data = {k: v for k, v in data.items() if k in updatable_fields and v is not None}
            
            if not update_data:
                return create_response(False, "No valid fields to update", None, 400)
            
            # Update user profile
            success = update_user_profile(current_user['user_id'], update_data)
            
            if success:
                db_log_user_activity(current_user['user_id'], "PROFILE_UPDATE", 
                                   "Profile updated successfully", update_data)
                return create_response(True, "Profile updated successfully")
            else:
                return create_response(False, "Failed to update profile", None, 400)
                
        except Exception as e:
            logging.error(f"Update profile error: {e}")
            return create_response(False, "Internal server error", None, 500)

class LookupController:
    @staticmethod
    def get_dropdown_data(current_user):
        """Get all dropdown data for forms - AUTHENTICATED"""
        try:
            dropdown_data = {
                'geo_locations': get_geo_locations(),
                'business_units': get_business_units(),
                'business_functions': get_business_functions(),
                'teams': get_teams(),
                'clients': get_clients(),
                'job_titles': get_job_titles(),
                'skills': get_skills(),
                'industries': get_industries()
            }
            
            return create_response(True, "Dropdown data retrieved successfully", dropdown_data)
            
        except Exception as e:
            logging.error(f"Get dropdown data error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_dropdown_data_public():
        """Get all dropdown data for registration form - PUBLIC ACCESS"""
        try:
            dropdown_data = {
                'geo_locations': get_geo_locations(),
                'business_units': get_business_units(),
                'business_functions': get_business_functions(),
                'teams': get_teams(),
                'clients': get_clients(),
                'job_titles': get_job_titles(),
                'skills': get_skills(),
                'industries': get_industries()
            }
            
            return create_response(True, "Public dropdown data retrieved successfully", dropdown_data)
            
        except Exception as e:
            logging.error(f"Get public dropdown data error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_filtered_teams(current_user):
        """Get teams filtered by business unit and function - AUTHENTICATED"""
        try:
            bu_id = request.args.get('bu_id', type=int)
            bf_id = request.args.get('bf_id', type=int)
            
            teams = get_teams(bu_id=bu_id, bf_id=bf_id)
            
            return create_response(True, "Teams retrieved successfully", teams)
            
        except Exception as e:
            logging.error(f"Get filtered teams error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_filtered_teams_public():
        """Get teams filtered by business unit and function - PUBLIC ACCESS"""
        try:
            bu_id = request.args.get('bu_id', type=int)
            bf_id = request.args.get('bf_id', type=int)
            
            teams = get_teams(bu_id=bu_id, bf_id=bf_id)
            
            return create_response(True, "Public teams retrieved successfully", teams)
            
        except Exception as e:
            logging.error(f"Get public filtered teams error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_filtered_clients(current_user):
        """Get clients filtered by geo location - AUTHENTICATED"""
        try:
            geo_id = request.args.get('geo_id', type=int)
            
            clients = get_clients(geo_id=geo_id)
            
            return create_response(True, "Clients retrieved successfully", clients)
            
        except Exception as e:
            logging.error(f"Get filtered clients error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_filtered_clients_public():
        """Get clients filtered by geo location - PUBLIC ACCESS"""
        try:
            geo_id = request.args.get('geo_id', type=int)
            
            clients = get_clients(geo_id=geo_id)
            
            return create_response(True, "Public clients retrieved successfully", clients)
            
        except Exception as e:
            logging.error(f"Get public filtered clients error: {e}")
            return create_response(False, "Internal server error", None, 500)
            
class CandidateController:
    @staticmethod
    def get_candidates(current_user):
        try:
            # Get query parameters for pagination and filtering
            page = request.args.get('page', 1, type=int)
            limit = request.args.get('limit', 20, type=int)
            offset = (page - 1) * limit
            
            candidates = get_candidates_for_recruiter(
                current_user['employee_id'], 
                limit=limit, 
                offset=offset
            )
            
            # Add additional flags for each candidate
            for candidate in candidates:
                # Check if review request is allowed
                candidate['can_request_review'] = is_review_request_allowed(candidate['start_date'])
                
                # Format candidate name
                candidate['full_name'] = f"{candidate.get('cfirstname', '')} {candidate.get('clastname', '')}"
                
                # Format display names from related tables
                candidate['geo_display'] = candidate.get('geo_name', candidate.get('geo'))
                candidate['business_unit_display'] = candidate.get('bu_name', candidate.get('business_unit'))
                candidate['client_display'] = candidate.get('client_name', candidate.get('client'))
            
            return create_response(True, "Candidates retrieved successfully", {
                'candidates': candidates,
                'pagination': {
                    'page': page,
                    'limit': limit,
                    'total_records': len(candidates)
                }
            })
            
        except Exception as e:
            logging.error(f"Get candidates error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_candidate_details(current_user):
        try:
            candidate_id = request.args.get('candidate_id')
            
            if not candidate_id:
                return create_response(False, "Candidate ID is required", None, 400)
            
            candidate = get_candidate_by_id(candidate_id)
            
            if not candidate:
                return create_response(False, "Candidate not found", None, 404)
            
            # Check if current user is the recruiter for this candidate
            recruiter_employee_id = extract_employee_id_from_recruiter_name(
                candidate.get('recruiter_name', '')
            )
            if recruiter_employee_id != current_user['employee_id']:
                return create_response(False, "Access denied", None, 403)
            
            # Add formatted names
            candidate['full_name'] = f"{candidate.get('cfirstname', '')} {candidate.get('clastname', '')}"
            candidate['can_request_review'] = is_review_request_allowed(candidate['start_date'])
            
            return create_response(True, "Candidate details retrieved successfully", candidate)
            
        except Exception as e:
            logging.error(f"Get candidate details error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_upcoming_candidates(current_user):
        try:
            days_ahead = request.args.get('days', 7, type=int)
            candidates = get_upcoming_candidates(current_user['employee_id'], days_ahead)
            
            # Add formatted names
            for candidate in candidates:
                candidate['full_name'] = f"{candidate.get('cfirstname', '')} {candidate.get('clastname', '')}"
            
            return create_response(True, "Upcoming candidates retrieved successfully", candidates)
            
        except Exception as e:
            logging.error(f"Get upcoming candidates error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def search_candidates(current_user):
        try:
            # Get search parameters
            search_params = {
                'recruiter_employee_id': current_user['employee_id'],  # Always filter by current user
                'client_id': request.args.get('client_id', type=int),
                'geo_id': request.args.get('geo_id', type=int),
                'start_date_from': request.args.get('start_date_from'),
                'start_date_to': request.args.get('start_date_to'),
                'status': request.args.get('status'),
                'limit': request.args.get('limit', 50, type=int),
                'offset': request.args.get('offset', 0, type=int)
            }
            
            # Remove None values
            search_params = {k: v for k, v in search_params.items() if v is not None}
            
            candidates = search_candidates(search_params)
            
            # Add formatted data
            for candidate in candidates:
                candidate['full_name'] = f"{candidate.get('cfirstname', '')} {candidate.get('clastname', '')}"
                candidate['can_request_review'] = is_review_request_allowed(candidate['start_date'])
            
            return create_response(True, "Candidates search completed", candidates)
            
        except Exception as e:
            logging.error(f"Search candidates error: {e}")
            return create_response(False, "Internal server error", None, 500)

class ReviewController:
    @staticmethod
    def raise_review_request(current_user):
        try:
            data = request.get_json()
            print("=== CONTROLLER DEBUG ===")
            print("Incoming payload:", data)
            
            # Validate required fields
            required_fields = ['candidate_id', 'template_id', 'recruiter_signature']
            missing_fields = validate_required_fields(data, required_fields)
            if missing_fields:
                return create_response(False, f"Missing required fields: {', '.join(missing_fields)}", None, 400)
            
            # Get candidate details
            candidate = get_candidate_by_id(data['candidate_id'])
            print("Candidate from DB:", candidate)
            
            if not candidate:
                return create_response(False, "Candidate not found", None, 404)
            
            # Validate candidate email
            candidate_email = candidate.get('cemail')
            print(f"Candidate email: {repr(candidate_email)} (type: {type(candidate_email)})")
            
            if not candidate_email:
                return create_response(False, "Candidate email not found", None, 400)
            
            # Verify recruiter access
            recruiter_name = candidate.get('recruiter_name', '')
            print("Recruiter name:", recruiter_name)
            recruiter_employee_id = extract_employee_id_from_recruiter_name(recruiter_name)
            print("Extracted employee ID:", recruiter_employee_id)
            
            if recruiter_employee_id != current_user['employee_id']:
                return create_response(False, "Access denied", None, 403)
            
            # Check if review request is allowed
            if not is_review_request_allowed(candidate['start_date']):
                return create_response(False, "Review request not allowed yet. Start date should be in the past.", None, 400)
            
            # Get email template
            template = get_template_by_id(data['template_id'])
            print("Template from DB:", template)
            
            if not template:
                return create_response(False, "Email template not found", None, 404)
            
            # Determine email content source
            if 'email_subject' in data and 'email_body' in data:
                print("=== USING FRONTEND EMAIL CONTENT ===")
                email_subject = data['email_subject']
                email_body = data['email_body']
                is_email_edited = data.get('is_email_edited', False)
                
                print(f"Frontend email_subject: {repr(email_subject)} (type: {type(email_subject)})")
                print(f"Frontend email_body: {repr(email_body[:100] if email_body else email_body)} (type: {type(email_body)})")
                print(f"Is edited: {is_email_edited}")
                
                # Validate the provided email content
                if not email_subject or not str(email_subject).strip():
                    return create_response(False, "Email subject is required", None, 400)
                
                if not email_body or not str(email_body).strip():
                    return create_response(False, "Email body is required", None, 400)
                    
            else:
                print("=== USING SERVER-SIDE TEMPLATE FORMATTING ===")
                
                # Validate template data
                template_body = template.get('template_body')
                template_subject = template.get('template_subject')
                
                print(f"Template body from DB: {repr(template_body[:100] if template_body else template_body)} (type: {type(template_body)})")
                print(f"Template subject from DB: {repr(template_subject)} (type: {type(template_subject)})")
                
                if not template_body:
                    return create_response(False, "Email template body is empty", None, 400)
                
                if not template_subject:
                    return create_response(False, "Email template subject is empty", None, 400)
                
                # Format email content on server
                email_body = format_email_template(
                    template_body,
                    candidate,
                    data['recruiter_signature'],
                    template.get('google_review_link', '')
                )
                
                print(f"Formatted email body: {repr(email_body[:100] if email_body else email_body)} (type: {type(email_body)})")
                
                # Format subject
                email_subject = template_subject
                candidate_name = f"{candidate.get('cfirstname', '')} {candidate.get('clastname', '')}".strip()
                
                # Replace placeholders in subject
                if email_subject:
                    email_subject = str(email_subject).replace('{candidate_name}', candidate_name)
                    email_subject = email_subject.replace('{company_name}', 'VDart Inc.')
                
                print(f"Final email subject: {repr(email_subject)} (type: {type(email_subject)})")
                
                is_email_edited = False
            
            # CRITICAL: Final validation before sending
            if email_subject is None:
                return create_response(False, "Email subject is None after processing", None, 500)
            
            if email_body is None:
                return create_response(False, "Email body is None after processing", None, 500)
            
            print(f"=== ABOUT TO SEND EMAIL ===")
            print(f"Final to_email: {repr(candidate_email)} (type: {type(candidate_email)})")
            print(f"Final subject: {repr(email_subject)} (type: {type(email_subject)})")
            print(f"Final body length: {len(email_body) if email_body else 0}")
            
            # Send email
            cc_email = "sugil.s@vdartinc.com"
            email_sent, email_message = send_email(
                candidate_email,
                email_subject,
                email_body,
                cc_email
            )
            
            print(f"Email send result: sent={email_sent}, message={email_message}")
            
            if not email_sent:
                return create_response(False, f"Failed to send email: {email_message}", None, 500)
            
            print("Email sent successfully, creating ticket...")
            
            # Create review ticket
            ticket_data = {
                'candidate_id': data['candidate_id'],
                'recruiter_id': current_user['user_id'],
                'template_id': data['template_id'],
                'geo_id': candidate.get('geo_id') or current_user.get('geo_id') or data.get('geo_id'),
                'bf_id': current_user.get('bf_id') or data.get('bf_id'),
                'email_template_used': template.get('template_name', 'Unknown Template'),
                'recruiter_signature': data['recruiter_signature'],
                'email_sent_to': candidate_email,
                'email_cc': cc_email,
                'email_sent_at': datetime.now(),
                'review_request_date': date.today(),
                'review_due_date': calculate_review_due_date(candidate['start_date']),
                'ticket_status': 'email_sent',
                'priority': data.get('priority', 'normal'),
                'notes': data.get('notes', '') + (f" [Email customized by user]" if is_email_edited else "")
            }
            
            result = create_review_ticket(ticket_data)
            print("Ticket created successfully:", result)
            
            ticket_id = result['ticket_id']
            ticket_number = result['ticket_number']
            
            # Log activity
            db_log_user_activity(
                current_user['user_id'], 
                "REVIEW_REQUEST_RAISED", 
                f"Review request raised for candidate {candidate.get('cfirstname', '')} {candidate.get('clastname', '')}", 
                {
                    "ticket_id": ticket_id,
                    "ticket_number": ticket_number,
                    "candidate_id": data['candidate_id'],
                    "template_id": data['template_id'],
                    "email_customized": is_email_edited
                }
            )
            
            return create_response(True, "Review request sent successfully", {
                'ticket_id': ticket_id,
                'ticket_number': ticket_number
            })
            
        except Exception as e:
            print(f"=== CONTROLLER ERROR ===")
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
            logging.error(f"Raise review request error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_tickets(current_user):
        try:
            # Get query parameters
            status_filter = request.args.get('status')
            limit = request.args.get('limit', 50, type=int)
            
            tickets = get_tickets_for_recruiter(
                current_user['user_id'], 
                status_filter=status_filter,
                limit=limit
            )
            
            # Add additional information to tickets
            for ticket in tickets:
                ticket['candidate_full_name'] = f"{ticket.get('cfirstname', '')} {ticket.get('clastname', '')}"
                ticket['is_overdue'] = (
                    ticket['review_due_date'] < date.today() 
                    if ticket['review_due_date'] and ticket['ticket_status'] not in ['review_received', 'closed', 'expired']
                    else False
                )
                ticket['days_since_request'] = (
                    (date.today() - ticket['review_request_date']).days 
                    if ticket['review_request_date'] else 0
                )
            
            return create_response(True, "Tickets retrieved successfully", tickets)
            
        except Exception as e:
            logging.error(f"Get tickets error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def update_ticket(current_user):
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = ['ticket_id', 'status']
            missing_fields = validate_required_fields(data, required_fields)
            if missing_fields:
                return create_response(False, f"Missing required fields: {', '.join(missing_fields)}", None, 400)
            
            # Get ticket details
            ticket = get_ticket_by_id(data['ticket_id'])
            if not ticket:
                return create_response(False, "Ticket not found", None, 404)
            
            # Check if user owns this ticket
            if ticket['recruiter_id'] != current_user['user_id']:
                return create_response(False, "Access denied", None, 403)
            
            # Update ticket status
            success = update_ticket_status(
                data['ticket_id'], 
                data['status'], 
                data.get('notes')
            )
            
            if success:
                db_log_user_activity(
                    current_user['user_id'], 
                    "TICKET_STATUS_UPDATED", 
                    f"Ticket {ticket['ticket_number']} status updated to {data['status']}", 
                    {
                        "ticket_id": data['ticket_id'],
                        "old_status": ticket['ticket_status'],
                        "new_status": data['status'],
                        "notes": data.get('notes')
                    }
                )
                return create_response(True, "Ticket status updated successfully")
            else:
                return create_response(False, "Failed to update ticket status", None, 400)
                
        except Exception as e:
            logging.error(f"Update ticket error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def submit_review(current_user):
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = [
                'ticket_id', 'review_received_date', 'review_message', 'review_stars'
            ]
            
            missing_fields = validate_required_fields(data, required_fields)
            if missing_fields:
                return create_response(False, f"Missing required fields: {', '.join(missing_fields)}", None, 400)
            
            # Get ticket details
            ticket = get_ticket_by_id(data['ticket_id'])
            if not ticket:
                return create_response(False, "Ticket not found", None, 404)
            
            # Check if user owns this ticket
            if ticket['recruiter_id'] != current_user['user_id']:
                return create_response(False, "Access denied", None, 403)
            
            # Validate review stars
            review_stars = int(data['review_stars'])
            if not (1 <= review_stars <= 5):
                return create_response(False, "Review stars must be between 1 and 5", None, 400)
            
            # Prepare review data
            review_data = {
                'ticket_id': data['ticket_id'],
                'review_received_date': data['review_received_date'],
                'review_message': data['review_message'],
                'review_stars': review_stars,
                'review_platform': data.get('review_platform', 'google'),
                'review_url': data.get('review_url'),
                'review_screenshot_path': data.get('review_screenshot_path'),
                'additional_documents_path': data.get('additional_documents_path'),
                'sentiment_score': data.get('sentiment_score'),
                'review_category': data.get('review_category')
            }
            
            # Create review details
            review_id = create_review_details(review_data)
            
            # Update ticket status to 'review_received'
            update_ticket_status(data['ticket_id'], 'review_received')
            
            # Log activity
            db_log_user_activity(
                current_user['user_id'], 
                "REVIEW_SUBMITTED", 
                f"Review submitted for ticket {ticket['ticket_number']}", 
                {
                    "ticket_id": data['ticket_id'],
                    "review_id": review_id,
                    "review_stars": review_stars,
                    "review_platform": review_data['review_platform']
                }
            )
            
            return create_response(True, "Review submitted successfully", {'review_id': review_id})
            
        except Exception as e:
            logging.error(f"Submit review error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def send_reminder(current_user):
        """Send reminder email for pending review"""
        try:
            data = request.get_json()
            
            ticket_id = data.get('ticket_id')
            if not ticket_id:
                return create_response(False, "Ticket ID is required", None, 400)
            
            # Get ticket details
            ticket = get_ticket_by_id(ticket_id)
            if not ticket:
                return create_response(False, "Ticket not found", None, 404)
            
            # Check if user owns this ticket
            if ticket['recruiter_id'] != current_user['user_id']:
                return create_response(False, "Access denied", None, 403)
            
            # Check if reminder is needed
            if ticket['ticket_status'] in ['review_received', 'closed', 'expired']:
                return create_response(False, "Reminder not needed for this ticket status", None, 400)
            
            # Get candidate details
            candidate_name = f"{ticket.get('cfirstname', '')} {ticket.get('clastname', '')}"
            
            # Prepare reminder email
            reminder_subject = f"Reminder: Google Review Request - {candidate_name}"
            reminder_body = f"""
            <html>
            <body>
            <p>Dear {candidate_name},</p>
            
            <p>This is a friendly reminder about the Google review request we sent earlier.</p>
            
            <p>We would greatly appreciate if you could take a few minutes to share your experience 
            working with VDart Inc. Your feedback helps us improve our services and assists other 
            professionals in making career decisions.</p>
            
            <p>Please use this link to leave your review: 
            <a href="{ticket.get('google_review_link', 'https://www.google.com/search?q=vdart+inc+reviews')}">Leave Review</a></p>
            
            <p>Thank you for your time and for being part of our team.</p>
            
            <p>Best regards,<br>
            {current_user['user_name']}<br>
            VDart Inc.</p>
            </body>
            </html>
            """
            
            # Send reminder email
            email_sent, email_message = send_email(
                ticket['cemail'],
                reminder_subject,
                reminder_body,
                cc_email="reviewTracker@vdartinc.com"
            )
            
            if not email_sent:
                return create_response(False, f"Failed to send reminder: {email_message}", None, 500)
            
            # Update reminder count
            update_reminder_count(ticket_id)
            
            # Log activity
            db_log_user_activity(
                current_user['user_id'], 
                "REMINDER_SENT", 
                f"Reminder sent for ticket {ticket['ticket_number']}", 
                {
                    "ticket_id": ticket_id,
                    "reminder_count": (ticket.get('reminder_sent_count', 0) + 1)
                }
            )
            
            return create_response(True, "Reminder sent successfully")
            
        except Exception as e:
            logging.error(f"Send reminder error: {e}")
            return create_response(False, "Internal server error", None, 500)

    # Add this method to your ReviewController class in controller.py

    @staticmethod
    def update_review_status(current_user):
        """Update review ticket status"""
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = ['ticket_id', 'ticket_status']
            missing_fields = validate_required_fields(data, required_fields)
            if missing_fields:
                return create_response(False, f"Missing required fields: {', '.join(missing_fields)}", None, 400)
            
            # Get ticket details to verify ownership
            ticket = get_ticket_by_id(data['ticket_id'])
            if not ticket:
                return create_response(False, "Ticket not found", None, 404)
            
            # Check if user owns this ticket
            if ticket['recruiter_id'] != current_user['user_id']:
                return create_response(False, "Access denied", None, 403)
            
            # Validate the new status
            valid_statuses = [
                'email_sent', 'in_progress', 'reminder_sent', 
                'review_received', 'closed', 'expired', 'cancelled'
            ]
            
            if data['ticket_status'] not in valid_statuses:
                return create_response(False, f"Invalid status. Valid statuses: {', '.join(valid_statuses)}", None, 400)
            
            # Check if status is actually changing
            if ticket['ticket_status'] == data['ticket_status']:
                return create_response(False, "New status must be different from current status", None, 400)
            
            # Update the ticket status
            success = update_ticket_status_with_notes(
                data['ticket_id'], 
                data['ticket_status'], 
                data.get('notes', f"Status updated from {ticket['ticket_status']} to {data['ticket_status']}"),
                current_user['user_id']
            )
            
            if success:
                # Log activity
                db_log_user_activity(
                    current_user['user_id'], 
                    "REVIEW_STATUS_UPDATED", 
                    f"Ticket {ticket['ticket_number']} status updated from {ticket['ticket_status']} to {data['ticket_status']}", 
                    {
                        "ticket_id": data['ticket_id'],
                        "old_status": ticket['ticket_status'],
                        "new_status": data['ticket_status'],
                        "notes": data.get('notes', ''),
                        "updated_by": current_user['user_id']
                    }
                )
                
                return create_response(True, "Review status updated successfully")
            else:
                return create_response(False, "Failed to update review status", None, 400)
                
        except Exception as e:
            logging.error(f"Update review status error: {e}")
            return create_response(False, "Internal server error", None, 500)
        
class TemplateController:
    @staticmethod
    def get_templates(current_user):
        try:
            geo_id = request.args.get('geo_id', type=int)
            bf_id = request.args.get('bf_id', type=int)
            template_type = request.args.get('template_type')
            
            # Use current user's geo and bf if not provided
            if not geo_id:
                geo_id = current_user.get('geo_id')
            if not bf_id:
                bf_id = current_user.get('bf_id')
            
            templates = get_email_templates(
                geo_id=geo_id, 
                bf_id=bf_id, 
                template_type=template_type
            )
            
            return create_response(True, "Templates retrieved successfully", templates)
            
        except Exception as e:
            logging.error(f"Get templates error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def create_template(current_user):
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = [
                'template_name', 'template_code', 'template_subject', 'template_body'
            ]
            
            missing_fields = validate_required_fields(data, required_fields)
            if missing_fields:
                return create_response(False, f"Missing required fields: {', '.join(missing_fields)}", None, 400)
            
            # Prepare template data
            template_data = {
                'template_name': data['template_name'],
                'template_code': data['template_code'],
                'template_subject': data['template_subject'],
                'template_body': data['template_body'],
                'geo_id': data.get('geo_id'),
                'bf_id': data.get('bf_id'),
                'bu_id': data.get('bu_id'),
                'google_review_link': data.get('google_review_link'),
                'template_type': data.get('template_type', 'review_request'),
                'available_placeholders': data.get('available_placeholders'),
                'created_by': current_user['user_id']
            }
            
            # Create template
            template_id = create_email_template(template_data)
            
            # Log activity
            db_log_user_activity(
                current_user['user_id'], 
                "TEMPLATE_CREATED", 
                f"Email template '{data['template_name']}' created", 
                {
                    "template_id": template_id,
                    "template_code": data['template_code']
                }
            )
            
            return create_response(True, "Template created successfully", {'template_id': template_id})
            
        except Exception as e:
            logging.error(f"Create template error: {e}")
            return create_response(False, "Internal server error", None, 500)

class DashboardController:
    @staticmethod
    def get_dashboard_data(current_user):
        try:
            # Get basic stats
            stats = get_dashboard_stats(current_user['user_id'])
            
            # Get monthly stats for charts
            monthly_stats = get_monthly_review_stats(current_user['user_id'])
            
            # Get upcoming candidates
            upcoming_candidates = get_upcoming_candidates(current_user['employee_id'], 7)
            
            # Get overdue tickets for current user
            overdue_tickets = get_overdue_tickets()
            user_overdue = [
                ticket for ticket in overdue_tickets 
                if ticket['recruiter_id'] == current_user['user_id']
            ]
            
            dashboard_data = {
                'stats': stats,
                'monthly_stats': monthly_stats,
                'upcoming_candidates': upcoming_candidates,
                'overdue_tickets': user_overdue,
                'summary': {
                    'total_candidates': len(get_candidates_for_recruiter(current_user['employee_id'], limit=1000)),
                    'success_rate': (
                        (stats['review_received'] / stats['total_raised'] * 100) 
                        if stats['total_raised'] > 0 else 0.0
                    )
                }
            }
            
            return create_response(True, "Dashboard data retrieved successfully", dashboard_data)
            
        except Exception as e:
            logging.error(f"Get dashboard data error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_analytics(current_user):
        try:
            # Get query parameters
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date') 
            months = request.args.get('months', 12, type=int)
            
            # Get comprehensive analytics
            analytics_data = {
                'monthly_stats': get_monthly_review_stats(current_user['user_id'], months),
                'basic_stats': get_dashboard_stats(current_user['user_id']),
                'overdue_analysis': {
                    'overdue_tickets': len([
                        t for t in get_overdue_tickets() 
                        if t['recruiter_id'] == current_user['user_id']
                    ])
                }
            }
            
            return create_response(True, "Analytics data retrieved successfully", analytics_data)
            
        except Exception as e:
            logging.error(f"Get analytics error: {e}")
            return create_response(False, "Internal server error", None, 500)

class SignatureController:
    @staticmethod
    def get_user_signatures(current_user):
        """Get all signatures for the current user"""
        try:
            signatures = get_user_signatures(current_user['user_id'])
            
            return create_response(True, "Signatures retrieved successfully", signatures)
            
        except Exception as e:
            logging.error(f"Get user signatures error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_signature_by_id(current_user, signature_id):
        """Get a specific signature by ID"""
        try:
            signature = get_signature_by_id(signature_id, current_user['user_id'])
            
            if not signature:
                return create_response(False, "Signature not found", None, 404)
            
            return create_response(True, "Signature retrieved successfully", signature)
            
        except Exception as e:
            logging.error(f"Get signature by ID error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def create_signature(current_user):
        """Create a new signature"""
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = ['signature_name', 'signature_html']
            missing_fields = validate_required_fields(data, required_fields)
            if missing_fields:
                return create_response(False, f"Missing required fields: {', '.join(missing_fields)}", None, 400)
            
            # Validate signature name length
            if not data['signature_name'].strip():
                return create_response(False, "Signature name cannot be empty", None, 400)
            
            if len(data['signature_name']) > 100:
                return create_response(False, "Signature name cannot exceed 100 characters", None, 400)
            
            # Validate HTML content
            if not data['signature_html'].strip():
                return create_response(False, "Signature HTML cannot be empty", None, 400)
            
            # Sanitize and validate HTML
            cleaned_html = SignatureController._sanitize_signature_html(data['signature_html'])
            if not cleaned_html:
                return create_response(False, "Invalid HTML content", None, 400)
            
            # Prepare signature data
            signature_data = {
                'user_id': current_user['user_id'],
                'signature_name': data['signature_name'].strip(),
                'signature_html': cleaned_html,
                'is_default': data.get('is_default', False)
            }
            
            # Create signature
            signature_id = create_user_signature(signature_data)
            
            # Log activity
            db_log_user_activity(
                current_user['user_id'], 
                "SIGNATURE_CREATED", 
                f"Email signature '{data['signature_name']}' created", 
                {
                    "signature_id": signature_id,
                    "signature_name": data['signature_name'],
                    "is_default": signature_data['is_default']
                }
            )
            
            return create_response(True, "Signature created successfully", {'signature_id': signature_id})
            
        except Exception as e:
            logging.error(f"Create signature error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def update_signature(current_user, signature_id):
        """Update an existing signature"""
        try:
            data = request.get_json()
            
            # Get current signature to verify ownership
            current_signature = get_signature_by_id(signature_id, current_user['user_id'])
            
            if not current_signature:
                return create_response(False, "Signature not found", None, 404)
            
            # Prepare update data
            update_data = {}
            
            if 'signature_name' in data:
                if not data['signature_name'].strip():
                    return create_response(False, "Signature name cannot be empty", None, 400)
                if len(data['signature_name']) > 100:
                    return create_response(False, "Signature name cannot exceed 100 characters", None, 400)
                update_data['signature_name'] = data['signature_name'].strip()
            
            if 'signature_html' in data:
                if not data['signature_html'].strip():
                    return create_response(False, "Signature HTML cannot be empty", None, 400)
                cleaned_html = SignatureController._sanitize_signature_html(data['signature_html'])
                if not cleaned_html:
                    return create_response(False, "Invalid HTML content", None, 400)
                update_data['signature_html'] = cleaned_html
            
            if 'is_default' in data:
                update_data['is_default'] = bool(data['is_default'])
            
            if not update_data:
                return create_response(False, "No valid fields to update", None, 400)
            
            # Update signature
            success = update_user_signature(signature_id, current_user['user_id'], update_data)
            
            if success:
                db_log_user_activity(
                    current_user['user_id'], 
                    "SIGNATURE_UPDATED", 
                    f"Email signature updated", 
                    {
                        "signature_id": signature_id,
                        "updated_fields": list(update_data.keys())
                    }
                )
                return create_response(True, "Signature updated successfully")
            else:
                return create_response(False, "Failed to update signature", None, 400)
                
        except Exception as e:
            logging.error(f"Update signature error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def delete_signature(current_user, signature_id):
        """Delete a signature"""
        try:
            # Get current signature to verify ownership
            current_signature = get_signature_by_id(signature_id, current_user['user_id'])
            
            if not current_signature:
                return create_response(False, "Signature not found", None, 404)
            
            # Delete signature
            success = delete_user_signature(signature_id, current_user['user_id'])
            
            if success:
                db_log_user_activity(
                    current_user['user_id'], 
                    "SIGNATURE_DELETED", 
                    f"Email signature '{current_signature['signature_name']}' deleted", 
                    {
                        "signature_id": signature_id,
                        "signature_name": current_signature['signature_name']
                    }
                )
                return create_response(True, "Signature deleted successfully")
            else:
                return create_response(False, "Failed to delete signature", None, 400)
                
        except Exception as e:
            logging.error(f"Delete signature error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def set_default_signature(current_user, signature_id):
        """Set a signature as default"""
        try:
            # Get current signature to verify ownership
            current_signature = get_signature_by_id(signature_id, current_user['user_id'])
            
            if not current_signature:
                return create_response(False, "Signature not found", None, 404)
            
            # Set as default
            success = set_default_signature(signature_id, current_user['user_id'])
            
            if success:
                db_log_user_activity(
                    current_user['user_id'], 
                    "SIGNATURE_DEFAULT_SET", 
                    f"Email signature '{current_signature['signature_name']}' set as default", 
                    {
                        "signature_id": signature_id,
                        "signature_name": current_signature['signature_name']
                    }
                )
                return create_response(True, "Default signature updated successfully")
            else:
                return create_response(False, "Failed to set default signature", None, 400)
                
        except Exception as e:
            logging.error(f"Set default signature error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_default_signature(current_user):
        """Get the default signature for the current user"""
        try:
            signature = get_default_signature(current_user['user_id'])
            
            if not signature:
                return create_response(False, "No default signature found", None, 404)
            
            return create_response(True, "Default signature retrieved successfully", signature)
            
        except Exception as e:
            logging.error(f"Get default signature error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def _sanitize_signature_html(html_content):
        """Sanitize HTML content for signatures"""
        import re
        
        # Basic HTML sanitization - allow common formatting tags and attributes
        allowed_tags = [
            'p', 'div', 'span', 'br', 'strong', 'b', 'em', 'i', 'u', 
            'a', 'img', 'table', 'tr', 'td', 'th', 'tbody', 'thead',
            'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'ul', 'ol', 'li',
            'font', 'style'
        ]
        
        allowed_attributes = [
            'href', 'src', 'alt', 'title', 'width', 'height', 'border',
            'cellpadding', 'cellspacing', 'style', 'class', 'id',
            'color', 'size', 'face', 'target'
        ]
        
        # Remove potentially dangerous content
        # Remove script tags and their content
        html_content = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
        
        # Remove javascript: URLs
        html_content = re.sub(r'javascript:', '', html_content, flags=re.IGNORECASE)
        
        # Remove on* event handlers
        html_content = re.sub(r'\s*on\w+\s*=\s*["\'][^"\']*["\']', '', html_content, flags=re.IGNORECASE)
        
        # Basic validation - ensure it's not empty after cleaning
        if not html_content.strip():
            return None
        
        return html_content.strip()
    
    @staticmethod
    def preview_signature(current_user):
        """Preview signature HTML content"""
        try:
            data = request.get_json()
            
            if 'signature_html' not in data:
                return create_response(False, "Signature HTML is required", None, 400)
            
            # Sanitize the HTML
            cleaned_html = SignatureController._sanitize_signature_html(data['signature_html'])
            
            if not cleaned_html:
                return create_response(False, "Invalid HTML content", None, 400)
            
            return create_response(True, "Signature preview generated", {
                'cleaned_html': cleaned_html,
                'original_html': data['signature_html']
            })
            
        except Exception as e:
            logging.error(f"Preview signature error: {e}")
            return create_response(False, "Internal server error", None, 500)

class ReminderController:
    @staticmethod
    def process_24hr_reminders():
        """Process and send 24-hour reminders for pending reviews"""
        try:
            pending_tickets = get_pending_review_reminders()
            
            sent_count = 0
            failed_count = 0
            results = []
            
            for ticket in pending_tickets:
                try:
                    email_sent, message = send_24hr_review_reminder(ticket)
                    
                    if email_sent:
                        # Update reminder timestamp
                        update_24hr_reminder_sent(ticket['ticket_id'])
                        sent_count += 1
                        
                        # Log activity
                        db_log_user_activity(
                            ticket['recruiter_id'],
                            "24HR_REMINDER_SENT",
                            f"24-hour reminder sent for ticket {ticket['ticket_number']}",
                            {
                                "ticket_id": ticket['ticket_id'],
                                "candidate_name": f"{ticket['cfirstname']} {ticket['clastname']}",
                                "days_since_request": (datetime.now().date() - ticket['review_request_date']).days if ticket['review_request_date'] else 0
                            }
                        )
                        
                        results.append({
                            "ticket_id": ticket['ticket_id'],
                            "candidate_name": f"{ticket['cfirstname']} {ticket['clastname']}",
                            "recruiter_email": ticket['recruiter_email'],
                            "status": "sent"
                        })
                    else:
                        failed_count += 1
                        results.append({
                            "ticket_id": ticket['ticket_id'],
                            "candidate_name": f"{ticket['cfirstname']} {ticket['clastname']}",
                            "recruiter_email": ticket['recruiter_email'],
                            "status": "failed",
                            "error": message
                        })
                        
                except Exception as e:
                    failed_count += 1
                    logging.error(f"Failed to send 24hr reminder for ticket {ticket['ticket_id']}: {e}")
            
            summary = {
                "total_processed": len(pending_tickets),
                "sent_successfully": sent_count,
                "failed": failed_count,
                "results": results
            }
            
            return create_response(True, f"24-hour reminders processed: {sent_count} sent, {failed_count} failed", summary)
            
        except Exception as e:
            logging.error(f"Error processing 24hr reminders: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def process_unrequested_candidates_reminders():
        """Process and send reminders for unrequested candidates"""
        try:
            unrequested_candidates = get_unrequested_candidates()
            
            if not unrequested_candidates:
                return create_response(True, "No unrequested candidates found", {"total_processed": 0})
            
            # Group candidates by recruiter
            candidates_by_recruiter = {}
            for candidate in unrequested_candidates:
                recruiter_id = candidate['recruiter_user_id']
                if recruiter_id not in candidates_by_recruiter:
                    candidates_by_recruiter[recruiter_id] = {
                        'recruiter_info': {
                            'user_id': candidate['recruiter_user_id'],
                            'user_name': candidate['recruiter_full_name'],
                            'user_email': candidate['recruiter_email']
                        },
                        'candidates': []
                    }
                candidates_by_recruiter[recruiter_id]['candidates'].append(candidate)
            
            sent_count = 0
            failed_count = 0
            results = []
            
            for recruiter_id, data in candidates_by_recruiter.items():
                try:
                    recruiter_info = data['recruiter_info']
                    candidates = data['candidates']
                    
                    email_sent, message = send_unrequested_candidates_reminder(
                        recruiter_info, 
                        candidates
                    )
                    
                    if email_sent:
                        # Log the reminder
                        candidate_ids = [c['candidate_id'] for c in candidates]
                        reminder_data = {
                            "candidate_count": len(candidates),
                            "candidate_names": [f"{c['cfirstname']} {c['clastname']}" for c in candidates],
                            "email_sent_to": recruiter_info['user_email']
                        }
                        
                        create_unrequested_reminder_log(
                            recruiter_id, 
                            candidate_ids, 
                            reminder_data
                        )
                        
                        # Log activity
                        db_log_user_activity(
                            recruiter_id,
                            "UNREQUESTED_REMINDER_SENT",
                            f"Unrequested candidates reminder sent for {len(candidates)} candidates",
                            {
                                "candidate_count": len(candidates),
                                "candidate_ids": candidate_ids,
                                "oldest_start_date": min(c['start_date'] for c in candidates if c['start_date'])
                            }
                        )
                        
                        sent_count += 1
                        results.append({
                            "recruiter_id": recruiter_id,
                            "recruiter_name": recruiter_info['user_name'],
                            "recruiter_email": recruiter_info['user_email'],
                            "candidate_count": len(candidates),
                            "status": "sent"
                        })
                    else:
                        failed_count += 1
                        results.append({
                            "recruiter_id": recruiter_id,
                            "recruiter_name": recruiter_info['user_name'],
                            "recruiter_email": recruiter_info['user_email'],
                            "candidate_count": len(candidates),
                            "status": "failed",
                            "error": message
                        })
                        
                except Exception as e:
                    failed_count += 1
                    logging.error(f"Failed to send unrequested reminder for recruiter {recruiter_id}: {e}")
            
            summary = {
                "total_recruiters_processed": len(candidates_by_recruiter),
                "total_candidates": len(unrequested_candidates),
                "sent_successfully": sent_count,
                "failed": failed_count,
                "results": results
            }
            
            return create_response(True, f"Unrequested reminders processed: {sent_count} sent, {failed_count} failed", summary)
            
        except Exception as e:
            logging.error(f"Error processing unrequested candidates reminders: {e}")
            return create_response(False, "Internal server error", None, 500)

class CommentController:
    @staticmethod
    def add_candidate_comment(current_user):
        """Add a comment for a candidate"""
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = ['candidate_id', 'comment_text', 'comment_reason']
            missing_fields = validate_required_fields(data, required_fields)
            if missing_fields:
                return create_response(False, f"Missing required fields: {', '.join(missing_fields)}", None, 400)
            
            # Prepare comment data
            comment_data = {
                'candidate_id': data['candidate_id'],
                'recruiter_id': current_user['user_id'],
                'comment_text': data['comment_text'].strip(),
                'comment_reason': data['comment_reason'],
                'comment_type': data.get('comment_type', 'general'),
                'related_ticket_id': data.get('related_ticket_id'),
                'is_active': True
            }
            
            # Create comment in database
            comment_id = create_candidate_comment(comment_data)
            
            # Log activity
            db_log_user_activity(
                current_user['user_id'],
                "CANDIDATE_COMMENT_ADDED",
                f"Comment added for candidate {data['candidate_id']}",
                {
                    "comment_id": comment_id,
                    "candidate_id": data['candidate_id'],
                    "comment_reason": data['comment_reason'],
                    "comment_type": data.get('comment_type', 'general')
                }
            )
            
            # Return the created comment
            comment_data['comment_id'] = comment_id
            comment_data['created_at'] = datetime.now().isoformat()
            comment_data['recruiter_name'] = current_user['user_name']
            
            return create_response(True, "Comment added successfully", comment_data)
            
        except Exception as e:
            logging.error(f"Add candidate comment error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def get_candidate_comments(current_user, candidate_id):
        """Get all comments for a candidate"""
        try:
            comments = get_candidate_comments(candidate_id, current_user['user_id'])
            
            return create_response(True, "Comments retrieved successfully", comments)
            
        except Exception as e:
            logging.error(f"Get candidate comments error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def update_candidate_comment(current_user, comment_id):
        """Update a candidate comment"""
        try:
            data = request.get_json()
            
            success = update_candidate_comment(comment_id, current_user['user_id'], data)
            
            if success:
                # Log activity
                db_log_user_activity(
                    current_user['user_id'],
                    "CANDIDATE_COMMENT_UPDATED",
                    f"Comment {comment_id} updated",
                    {
                        "comment_id": comment_id,
                        "updated_fields": list(data.keys())
                    }
                )
                
                return create_response(True, "Comment updated successfully")
            else:
                return create_response(False, "Comment not found or access denied", None, 404)
                
        except Exception as e:
            logging.error(f"Update candidate comment error: {e}")
            return create_response(False, "Internal server error", None, 500)
    
    @staticmethod
    def delete_candidate_comment(current_user, comment_id):
        """Delete a candidate comment"""
        try:
            success = delete_candidate_comment(comment_id, current_user['user_id'])
            
            if success:
                # Log activity
                db_log_user_activity(
                    current_user['user_id'],
                    "CANDIDATE_COMMENT_DELETED",
                    f"Comment {comment_id} deleted",
                    {"comment_id": comment_id}
                )
                
                return create_response(True, "Comment deleted successfully")
            else:
                return create_response(False, "Comment not found or access denied", None, 404)
                
        except Exception as e:
            logging.error(f"Delete candidate comment error: {e}")
            return create_response(False, "Internal server error", None, 500)
        

# controller.py - Add this class to your existing file

from flask import request, send_file
import logging
from datetime import datetime, timedelta
from database import (
    get_user_review_incentives,
    get_user_incentive_summary,
    get_user_incentive_history
)
from helper import create_response
import io
import csv

class UserIncentiveController:
    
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
        elif filter_type == 'current_month':
            start_date = datetime(today.year, today.month, 1).date()
            # Get last day of current month
            if today.month == 12:
                end_date = datetime(today.year, 12, 31).date()
            else:
                end_date = datetime(today.year, today.month + 1, 1).date() - timedelta(days=1)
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
    def get_my_incentives(current_user):
        """
        Get incentive details for the logged-in recruiter
        Query params:
        - filter_type: 7days, 30days, 90days, current_quarter, current_month, custom
        - date_from: start date for custom range (YYYY-MM-DD)
        - date_to: end date for custom range (YYYY-MM-DD)
        - page: pagination page number
        - per_page: items per page (default 20)
        """
        try:
            # Get filter parameters
            filter_type = request.args.get('filter_type', '30days')
            date_from = request.args.get('date_from')
            date_to = request.args.get('date_to')
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 20, type=int)
            
            # Get date range
            start_date, end_date = UserIncentiveController.get_date_range(
                filter_type, date_from, date_to
            )
            
            # Get user's incentive data
            incentive_data = get_user_review_incentives(
                user_id=current_user['user_id'],
                start_date=start_date,
                end_date=end_date,
                page=page,
                per_page=per_page
            )
            
            # Process data to add week numbers and format
            processed_records = []
            total_amount = 0
            
            for record in incentive_data['records']:
                # Calculate week number
                review_date = record['review_date']
                week_num = UserIncentiveController.calculate_week_number(review_date) if review_date else None
                
                # Fixed amount per review
                amount = 1000
                
                processed_record = {
                    'week_no': week_num,
                    'review_date': record['review_date'].isoformat() if record['review_date'] else None,
                    'candidate_name': f"{record['candidate_first_name']} {record['candidate_last_name']}",
                    'candidate_email': record['candidate_email'],
                    'client_name': record['client_name'],
                    'end_client': record['end_client'],
                    'job_title': record['job_title'],
                    'rating': record['review_stars'],
                    'feedback': record['review_message'],
                    'amount': amount,
                    'ticket_number': record['ticket_number'],
                    'project_location': record['project_location']
                }
                
                processed_records.append(processed_record)
                total_amount += amount
            
            # Get summary for the period
            summary = get_user_incentive_summary(
                user_id=current_user['user_id'],
                start_date=start_date,
                end_date=end_date
            )
            
            response_data = {
                'date_range': {
                    'from': start_date.isoformat(),
                    'to': end_date.isoformat(),
                    'filter_type': filter_type
                },
                'records': processed_records,
                'summary': {
                    'total_reviews': incentive_data['total_count'],
                    'total_amount': total_amount,
                    'avg_rating': summary['avg_rating'] if summary else 0,
                    'five_star_count': summary['five_star_count'] if summary else 0,
                    'four_star_count': summary['four_star_count'] if summary else 0,
                    'unique_candidates': summary['unique_candidates'] if summary else 0,
                    'unique_clients': summary['unique_clients'] if summary else 0
                },
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total_records': incentive_data['total_count'],
                    'total_pages': (incentive_data['total_count'] + per_page - 1) // per_page
                },
                'user_info': {
                    'employee_id': current_user['employee_id'],
                    'user_name': current_user['user_name'],
                    'team_name': current_user.get('team_name'),
                    'bu_name': current_user.get('bu_name')
                }
            }
            
            return create_response(
                True,
                "Incentive data retrieved successfully",
                response_data
            )
            
        except Exception as e:
            logging.error(f"Error getting user incentives: {e}")
            return create_response(False, "Failed to retrieve incentive data", None, 500)
    
    @staticmethod
    def get_incentive_history(current_user):
        """
        Get historical incentive data grouped by month
        """
        try:
            months = request.args.get('months', 6, type=int)
            
            history = get_user_incentive_history(
                user_id=current_user['user_id'],
                months=months
            )
            
            return create_response(
                True,
                "Incentive history retrieved successfully",
                {
                    'months': months,
                    'history': history
                }
            )
            
        except Exception as e:
            logging.error(f"Error getting incentive history: {e}")
            return create_response(False, "Failed to retrieve history", None, 500)
    
    @staticmethod
    def export_my_incentives(current_user):
        """
        Export user's incentive data to CSV
        """
        try:
            # Get filter parameters
            filter_type = request.args.get('filter_type', '30days')
            date_from = request.args.get('date_from')
            date_to = request.args.get('date_to')
            
            # Get date range
            start_date, end_date = UserIncentiveController.get_date_range(
                filter_type, date_from, date_to
            )
            
            # Get all data for export (no pagination)
            incentive_data = get_user_review_incentives(
                user_id=current_user['user_id'],
                start_date=start_date,
                end_date=end_date,
                page=1,
                per_page=10000  # Get all records
            )
            
            # Create CSV
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write headers
            headers = [
                'Week No', 'Date', 'Candidate Name', 'Client Name', 
                'End Client', 'Job Title', 'Project Location',
                'Rating', 'Feedback', 'Amount (INR)'
            ]
            writer.writerow(headers)
            
            # Write data
            total_amount = 0
            for record in incentive_data['records']:
                week_num = UserIncentiveController.calculate_week_number(
                    record['review_date']
                ) if record['review_date'] else ''
                
                amount = 1000
                total_amount += amount
                
                writer.writerow([
                    week_num,
                    record['review_date'].isoformat() if record['review_date'] else '',
                    f"{record['candidate_first_name']} {record['candidate_last_name']}",
                    record['client_name'] or '',
                    record['end_client'] or '',
                    record['job_title'] or '',
                    record['project_location'] or '',
                    record['review_stars'],
                    record['review_message'][:200] if record['review_message'] else '',
                    amount
                ])
            
            # Add summary
            writer.writerow([])
            writer.writerow(['SUMMARY'])
            writer.writerow(['Employee ID:', current_user['employee_id']])
            writer.writerow(['Employee Name:', current_user['user_name']])
            writer.writerow(['Date Range:', f"{start_date} to {end_date}"])
            writer.writerow(['Total Reviews:', incentive_data['total_count']])
            writer.writerow(['Total Amount (INR):', total_amount])
            
            # Prepare file for download
            output.seek(0)
            output_bytes = io.BytesIO(output.getvalue().encode())
            output_bytes.seek(0)
            
            filename = f"my_incentives_{current_user['employee_id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            
            return send_file(
                output_bytes,
                mimetype='text/csv',
                as_attachment=True,
                download_name=filename
            )
            
        except Exception as e:
            logging.error(f"Error exporting user incentives: {e}")
            return create_response(False, "Failed to export data", None, 500)
    
    @staticmethod
    def get_incentive_dashboard(current_user):
        """
        Get incentive dashboard for user with key metrics
        """
        try:
            # Current month stats
            today = datetime.now().date()
            month_start = datetime(today.year, today.month, 1).date()
            
            # Previous month stats
            if today.month == 1:
                prev_month_start = datetime(today.year - 1, 12, 1).date()
                prev_month_end = datetime(today.year - 1, 12, 31).date()
            else:
                prev_month_start = datetime(today.year, today.month - 1, 1).date()
                prev_month_end = datetime(today.year, today.month, 1).date() - timedelta(days=1)
            
            # Get current month data
            current_month = get_user_incentive_summary(
                user_id=current_user['user_id'],
                start_date=month_start,
                end_date=today
            )
            
            # Get previous month data
            previous_month = get_user_incentive_summary(
                user_id=current_user['user_id'],
                start_date=prev_month_start,
                end_date=prev_month_end
            )
            
            # Get quarter data
            quarter = (today.month - 1) // 3
            quarter_start = datetime(today.year, quarter * 3 + 1, 1).date()
            
            quarter_data = get_user_incentive_summary(
                user_id=current_user['user_id'],
                start_date=quarter_start,
                end_date=today
            )
            
            # Get year data
            year_start = datetime(today.year, 1, 1).date()
            
            year_data = get_user_incentive_summary(
                user_id=current_user['user_id'],
                start_date=year_start,
                end_date=today
            )
            
            dashboard_data = {
                'current_month': {
                    'month': today.strftime('%B %Y'),
                    'total_reviews': current_month['total_reviews'] if current_month else 0,
                    'total_amount': current_month['total_amount'] if current_month else 0,
                    'avg_rating': current_month['avg_rating'] if current_month else 0
                },
                'previous_month': {
                    'month': prev_month_start.strftime('%B %Y'),
                    'total_reviews': previous_month['total_reviews'] if previous_month else 0,
                    'total_amount': previous_month['total_amount'] if previous_month else 0,
                    'avg_rating': previous_month['avg_rating'] if previous_month else 0
                },
                'current_quarter': {
                    'quarter': f"Q{quarter + 1} {today.year}",
                    'total_reviews': quarter_data['total_reviews'] if quarter_data else 0,
                    'total_amount': quarter_data['total_amount'] if quarter_data else 0,
                    'avg_rating': quarter_data['avg_rating'] if quarter_data else 0
                },
                'current_year': {
                    'year': today.year,
                    'total_reviews': year_data['total_reviews'] if year_data else 0,
                    'total_amount': year_data['total_amount'] if year_data else 0,
                    'avg_rating': year_data['avg_rating'] if year_data else 0
                },
                'trends': {
                    'month_over_month_change': (
                        ((current_month['total_reviews'] if current_month else 0) - 
                         (previous_month['total_reviews'] if previous_month else 0))
                        if previous_month and previous_month['total_reviews'] > 0 else 0
                    )
                }
            }
            
            return create_response(
                True,
                "Incentive dashboard retrieved successfully",
                dashboard_data
            )
            
        except Exception as e:
            logging.error(f"Error getting incentive dashboard: {e}")
            return create_response(False, "Failed to retrieve dashboard", None, 500)