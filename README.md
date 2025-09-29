# Credit Approval System

A Django 4+ REST API system for credit approval and loan management with PostgreSQL, Celery, and Docker support.

## Features

- **Customer Management**: Register customers with automatic approved limit calculation
- **Credit Scoring**: Advanced credit scoring algorithm based on payment history and loan patterns
- **Loan Eligibility**: Check loan eligibility with automatic interest rate corrections
- **Loan Management**: Create and track loans with installment calculations
- **Background Processing**: Excel data ingestion using Celery
- **RESTful APIs**: Complete REST API with proper error handling
- **Docker Support**: Single command deployment with docker-compose

## Tech Stack

- **Backend**: Django 4.2.7, Django REST Framework 3.14.0
- **Database**: PostgreSQL 15
- **Cache/Queue**: Redis 7
- **Background Tasks**: Celery 5.3.4
- **Containerization**: Docker & Docker Compose
- **Data Processing**: pandas, openpyxl

## Quick Start

### Prerequisites

- Docker and Docker Compose installed
- Python 3.11+ (for local development)

### 1. Clone and Setup

```bash
# Clone the repository
git clone <repository-url>
cd credit-approval-system

# Copy environment file
cp .env.example .env
```

### 2. Start with Docker (Recommended)

```bash
# Start all services (PostgreSQL, Redis, Django, Celery)
docker-compose up --build

# The API will be available at http://localhost:8000
```

### 3. Initialize Database

```bash
# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser (optional)
docker-compose exec web python manage.py createsuperuser

# Ingest initial data from Excel files
docker-compose exec web python manage.py ingest_data
```

### 4. Alternative: Local Development Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment variables
export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/credit_system"
export REDIS_URL="redis://localhost:6379/0"

# Run migrations
python manage.py migrate

# Start development server
python manage.py runserver

# In another terminal, start Celery worker
celery -A credit_system worker --loglevel=info
```

## API Endpoints

### Base URL: `http://localhost:8000/api/`

### 1. Register Customer
```http
POST /api/register/
Content-Type: application/json

{
  "first_name": "John",
  "last_name": "Doe",
  "age": 30,
  "monthly_income": 50000,
  "phone_number": "1234567890"
}
```

**Response:**
```json
{
  "customer_id": 1,
  "name": "John Doe",
  "age": 30,
  "monthly_income": 50000,
  "approved_limit": 1800000,
  "phone_number": "1234567890"
}
```

### 2. Check Loan Eligibility
```http
POST /api/check-eligibility/
Content-Type: application/json

{
  "customer_id": 1,
  "loan_amount": 500000,
  "interest_rate": 10.0,
  "tenure": 36
}
```

**Response:**
```json
{
  "customer_id": 1,
  "approval": true,
  "interest_rate": 10.0,
  "corrected_interest_rate": 12.0,
  "tenure": 36,
  "monthly_installment": 16607.50
}
```

### 3. Create Loan
```http
POST /api/create-loan/
Content-Type: application/json

{
  "customer_id": 1,
  "loan_amount": 500000,
  "interest_rate": 10.0,
  "tenure": 36
}
```

**Response:**
```json
{
  "loan_id": 1,
  "customer_id": 1,
  "loan_approved": true,
  "message": "Loan approved and created successfully",
  "monthly_installment": 16607.50
}
```

### 4. View Loan Details
```http
GET /api/view-loan/1/
```

**Response:**
```json
{
  "loan_id": 1,
  "customer": {
    "customer_id": 1,
    "first_name": "John",
    "last_name": "Doe",
    "full_name": "John Doe",
    "age": 30,
    "phone_number": "1234567890",
    "monthly_salary": 50000,
    "approved_limit": 1800000,
    "current_debt": 500000.0
  },
  "loan_amount": 500000.0,
  "tenure": 36,
  "interest_rate": 12.0,
  "monthly_installment": 16607.50,
  "emis_paid_on_time": 0,
  "start_date": "2024-01-01",
  "end_date": "2026-12-01",
  "active": true,
  "repayments_left": 36
}
```

### 5. View Customer Loans
```http
GET /api/view-loans/1/
```

**Response:**
```json
[
  {
    "loan_id": 1,
    "loan_amount": 500000.0,
    "interest_rate": 12.0,
    "monthly_installment": 16607.50,
    "repayments_left": 36
  }
]
```

## Business Logic

### Credit Scoring Algorithm

The system calculates a credit score (0-100) based on:

1. **Payment History (40 points max)**: Ratio of EMIs paid on time
2. **Loan Count Penalty**: Deduction for having too many loans (>5)
3. **Current Year Activity**: Penalty for too many loans in current year (>3)
4. **Credit Utilization**: Penalty for high debt-to-limit ratio

### Loan Approval Rules

- **Score > 50**: Approve at given interest rate
- **Score 30-50**: Approve but minimum 12% interest rate
- **Score 10-30**: Approve but minimum 16% interest rate
- **Score < 10**: Reject loan
- **EMI > 50% of salary**: Reject regardless of score

### Approved Limit Calculation

```
approved_limit = round(36 × monthly_income / 100000) × 100000
```

## Data Ingestion

### Excel File Formats

#### Customer Data (`customer_data.xlsx`)
| Column | Type | Description |
|--------|------|-------------|
| First Name | String | Customer's first name |
| Last Name | String | Customer's last name |
| Age | Integer | Customer's age |
| Phone Number | String | Unique phone number |
| Monthly Salary | Integer | Monthly income |
| Approved Limit | Integer | Pre-approved credit limit |
| Current Debt | Float | Existing debt amount |

#### Loan Data (`loan_data.xlsx`)
| Column | Type | Description |
|--------|------|-------------|
| Customer ID | Integer | Reference to customer |
| Loan ID | Integer | Unique loan identifier |
| Principal | Float | Loan amount |
| Interest Rate | Float | Annual interest rate |
| Tenure | Integer | Loan duration in months |
| Monthly payment | Float | EMI amount |
| EMIs paid on Time | Integer | Number of on-time payments |
| Date of Approval | Date | Loan start date |
| End Date | Date | Loan end date |

### Ingestion Commands

```bash
# Ingest all data
docker-compose exec web python manage.py ingest_data

# Ingest only customer data
docker-compose exec web python manage.py ingest_data --customers-only

# Ingest only loan data
docker-compose exec web python manage.py ingest_data --loans-only

# Run as background task
docker-compose exec web python manage.py ingest_data --async
```

## Development

### Running Tests

```bash
# Run all tests
docker-compose exec web python manage.py test

# Run specific test module
docker-compose exec web python manage.py test loans.tests.CustomerModelTest

# Run with coverage
docker-compose exec web python -m pytest --cov=loans
```

### Database Operations

```bash
# Create migrations
docker-compose exec web python manage.py makemigrations

# Apply migrations
docker-compose exec web python manage.py migrate

# Access Django shell
docker-compose exec web python manage.py shell

# Access database shell
docker-compose exec web python manage.py dbshell
```

### Monitoring Celery

```bash
# View Celery logs
docker-compose logs -f celery

# Monitor Celery tasks
docker-compose exec celery celery -A credit_system inspect active
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DEBUG` | Django debug mode | `True` |
| `SECRET_KEY` | Django secret key | Auto-generated |
| `DB_NAME` | PostgreSQL database name | `credit_system` |
| `DB_USER` | PostgreSQL username | `postgres` |
| `DB_PASSWORD` | PostgreSQL password | `postgres` |
| `DB_HOST` | PostgreSQL host | `localhost` |
| `DB_PORT` | PostgreSQL port | `5432` |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` |

## Project Structure

```
credit-approval-system/
├── credit_system/          # Django project
│   ├── __init__.py
│   ├── settings.py         # Django settings
│   ├── urls.py            # Main URL configuration
│   ├── wsgi.py
│   └── celery.py          # Celery configuration
├── loans/                 # Main Django app
│   ├── models.py          # Customer and Loan models
│   ├── views.py           # API views
│   ├── serializers.py     # DRF serializers
│   ├── services.py        # Business logic
│   ├── tasks.py           # Celery tasks
│   ├── urls.py            # App URLs
│   ├── admin.py           # Django admin
│   ├── tests.py           # Unit tests
│   └── management/
│       └── commands/
│           └── ingest_data.py  # Data ingestion command
├── docker-compose.yml     # Docker services
├── Dockerfile            # Django container
├── requirements.txt      # Python dependencies
├── .env.example         # Environment template
└── README.md            # This file
```

## Error Handling

The API returns appropriate HTTP status codes:

- `200 OK`: Successful requests
- `201 Created`: Successful resource creation
- `400 Bad Request`: Invalid input data
- `404 Not Found`: Resource not found
- `500 Internal Server Error`: Server errors

Error responses include descriptive messages:

```json
{
  "error": "Customer with this phone number already exists."
}
```

## Logging

The application logs important events to:
- Console output (development)
- `credit_system.log` file (production)

Log levels:
- `INFO`: Business logic events
- `ERROR`: Error conditions
- `DEBUG`: Detailed debugging information

## Production Deployment

For production deployment:

1. Update environment variables in `.env`
2. Set `DEBUG=False`
3. Configure proper `SECRET_KEY`
4. Use production-grade PostgreSQL instance
5. Set up Redis cluster for high availability
6. Configure proper logging and monitoring
7. Use gunicorn or similar WSGI server
8. Set up reverse proxy (nginx)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Write tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

This project is licensed under the MIT License.
