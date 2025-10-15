# Candidate Review Tracker System - Version 2.0

## Overview

This is a comprehensive backend system for managing candidate review requests at VDart Inc. The system has been completely redesigned with a robust database schema, enhanced API endpoints, and improved data management capabilities.

## System Architecture

### Key Features
- **Database-Driven Dropdowns**: All form dropdowns are populated from database tables
- **Enhanced User Management**: Role-based access with detailed user profiles
- **Comprehensive Candidate Tracking**: Advanced search and filtering capabilities
- **Email Template Management**: Configurable templates based on geo/business function
- **Review Workflow**: Complete lifecycle from request to completion
- **Dashboard Analytics**: Real-time statistics and reporting
- **File Upload**: Secure document management
- **Activity Logging**: Comprehensive audit trail

## Database Schema

### Core Tables
- **users**: User profiles with role-based access
- **paperworkdetails**: Candidate information with enhanced structure
- **review_tickets**: Review request tracking with workflow states
- **review_details**: Review submissions and ratings
- **email_templates**: Configurable email templates

### Reference Tables
- **geo_locations**: Geographic locations with code mappings
- **business_units**: Organizational business units
- **business_functions**: Functional departments
- **teams**: Team structures linked to BU and BF
- **clients**: Client information with geographic mapping
- **job_titles**: Standardized job title catalog
- **skills**: Primary and secondary skills catalog
- **industries**: Industry classifications

## API Endpoints

### Authentication
- `POST /api/candidateReviews/auth/register` - User registration
- `POST /api/candidateReviews/auth/login` - User authentication

### User Management
- `GET /api/candidateReviews/user/profile` - Get user profile
- `PUT /api/candidateReviews/user/profile` - Update user profile

### Dropdown Data
- `GET /api/candidateReviews/lookups/dropdown-data` - Get all dropdown options
- `GET /api/candidateReviews/lookups/teams` - Get filtered teams
- `GET /api/candidateReviews/lookups/clients` - Get filtered clients

### Dashboard
- `GET /api/candidateReviews/dashboard` - Get dashboard statistics
- `GET /api/candidateReviews/dashboard/analytics` - Get detailed analytics

### Candidates
- `GET /api/candidateReviews/candidates` - List candidates (paginated)
- `GET /api/candidateReviews/candidates/details` - Get candidate details
- `GET /api/candidateReviews/candidates/upcoming` - Get upcoming candidates
- `GET /api/candidateReviews/candidates/search` - Advanced candidate search

### Review Management
- `POST /api/candidateReviews/reviews/create` - Create review request
- `GET /api/candidateReviews/reviews/tickets` - Get review tickets
- `PUT /api/candidateReviews/reviews/update` - Update ticket status
- `POST /api/candidateReviews/reviews/submit` - Submit review details
- `POST /api/candidateReviews/reviews/reminder` - Send reminder email

### Templates
- `GET /api/candidateReviews/templates` - Get email templates
- `POST /api/candidateReviews/templates` - Create email template

### File Management
- `POST /api/candidateReviews/upload` - Upload files
- `GET /api/candidateReviews/uploads/<filename>` - Serve uploaded files

### Admin Endpoints
- `GET /api/candidateReviews/admin/users` - Manage users (Admin only)
- `GET /api/candidateReviews/admin/tickets` - System-wide ticket overview
- `GET /api/candidateReviews/admin/reports` - Generate system reports
- `POST /api/candidateReviews/admin/cleanup` - Run cleanup jobs

## Installation & Setup

### Prerequisites
- Python 3.8+
- PostgreSQL 12+
- SMTP server access for email functionality

### Environment Variables
```bash
# Database Configuration
DB_HOST=localhost
DB_NAME=candidate_review_tracker
DB_USER=postgres
DB_PASSWORD=your_password
DB_PORT=5432

# Email Configuration
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
EMAIL_USERNAME=your_email@domain.com
EMAIL_PASSWORD=your_app_password
FROM_EMAIL=reviewTracker@vdartinc.com

# Security
SECRET_KEY=your-flask-secret-key
JWT_SECRET_KEY=your-jwt-secret-key

# Optional
FLASK_ENV=development
PORT=5000
CRON_API_KEY=your-cron-job-api-key
```

### Database Setup

1. **Create Database**
   ```sql
   CREATE DATABASE candidate_review_tracker;
   ```

2. **Run Schema Creation**
   Execute the complete database schema script to create all tables with proper relationships.

3. **Insert Sample Data**
   Run the sample data insertion script to populate reference tables and create test data.

### Application Setup

1. **Install Dependencies**
   ```bash
   pip install flask flask-cors psycopg2-binary python-jwt
   ```

2. **Initialize Database**
   The application will test database connectivity on startup.

3. **Run Application**
   ```bash
   python app.py
   ```

## Geographic Location Mapping

The system supports the following geographic locations:

| Code | Display Name | Country |
|------|-------------|---------|
| IND  | India | India |
| USA  | United States | United States of America |
| MEX  | Mexico | Mexico |
| CAN  | Canada | Canada |
| CR   | Costa Rica | Costa Rica |
| AUS  | Australia | Australia |
| JAP  | Japan | Japan |
| ESP  | Spain | Spain |
| UAE  | United Arab Emirates | UAE |
| UK   | United Kingdom | United Kingdom |
| PR   | Puerto Rico | Puerto Rico |
| BRA  | Brazil | Brazil |
| BEL  | Belgium | Belgium |

## Sample Data

The system includes sample data with:
- **3 Recruiters**: Sugil S (13024), Kirubalan V (13025), Saranraj S (13026)
- **1 Admin**: admin@vdartinc.com
- **5 Sample Candidates**: With realistic data and varying start dates
- **Email Templates**: For different geo locations and business functions
- **Complete Reference Data**: All dropdown options populated

### Test Credentials
All sample users use password: `password123`

## Workflow States

### Review Ticket States
- **email_sent**: Initial state after sending review request
- **in_progress**: Review is being worked on
- **reminder_sent**: Reminder email has been sent
- **review_received**: Review has been submitted
- **closed**: Ticket is completed
- **expired**: Ticket has expired (auto-marked after 30 days)

## Security Features

- **JWT Authentication**: Secure token-based authentication
- **Role-based Access**: Admin and recruiter roles with different permissions
- **Input Validation**: Comprehensive validation for all inputs
- **SQL Injection Prevention**: Parameterized queries throughout
- **File Upload Security**: File type validation and secure storage
- **Activity Logging**: Complete audit trail of user actions

## Monitoring & Maintenance

### Scheduled Jobs
- **Reminder Emails**: Automated reminders for overdue reviews
- **Cleanup Jobs**: Mark expired tickets and clean up old data
- **System Reports**: Generate periodic system health reports

### Health Check
- `GET /health` - Basic application health check

### Logging
- Application logs stored in `app.log`
- User activity logged to database
- Comprehensive error tracking

## API Response Format

All API responses follow a consistent format:

```json
{
  "success": true|false,
  "message": "Human readable message",
  "data": {}, // Optional data payload
  "timestamp": "2025-09-10T10:30:00.000Z"
}
```

## Error Handling

- **400**: Bad Request - Invalid input data
- **401**: Unauthorized - Invalid or missing authentication
- **403**: Forbidden - Insufficient permissions
- **404**: Not Found - Resource not found
- **413**: Payload Too Large - File upload size exceeded
- **500**: Internal Server Error - System error

## Development Notes

### Adding New Dropdowns
1. Create table in database schema
2. Add getter function in `database.py`
3. Include in `get_dropdown_data()` method
4. Update frontend to use new dropdown data

### Email Template Variables
Available placeholders for email templates:
- `{candidate_name}` - Full candidate name
- `{job_title}` - Candidate's job title
- `{start_date}` - Candidate's start date
- `{client_name}` - Client company name
- `{project_location}` - Work location
- `{recruiter_signature}` - Recruiter's signature
- `{google_review_link}` - Review platform link
- `{current_date}` - Current date
- `{company_name}` - VDart Inc.

### Database Relationships
The schema uses proper foreign key relationships:
- Users linked to geo_locations, business_units, business_functions, teams
- Paperwork details linked to all reference tables
- Review tickets linked to users, candidates, templates
- Complete referential integrity maintained

## Support & Maintenance

### Common Issues
1. **Email not sending**: Check SMTP configuration and credentials
2. **Database connection**: Verify PostgreSQL service and credentials
3. **Token expiration**: Tokens expire after 24 hours, require re-login
4. **File upload issues**: Check file size limits and allowed extensions

### Performance Considerations
- Database indexes on frequently queried columns
- Connection pooling for database connections
- File size limits to prevent storage issues
- Pagination for large data sets

## Version History

### Version 2.0 (Current)
- Complete database schema redesign
- Enhanced API structure
- Role-based access control
- Comprehensive logging and monitoring
- Improved security features

### Version 1.0
- Basic review request functionality
- Simple database structure
- Limited user management

---

For technical support or feature requests, contact the development team.