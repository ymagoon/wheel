# Wheel Tracker

A personal options trading tracker for wheel strategy trades (CSPs and Covered Calls).

## Features

- Track wheel cycles from entry to exit
- Support for rolls with parent/child trade linking
- Aggregate statistics and monthly reports
- Schwab API integration (coming soon)
- Manual trade entry

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker (for PostgreSQL)

### 1. Start the Database

```bash
docker-compose up -d postgres
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Run migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload --port 8000
```

The API will be available at http://localhost:8000

- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

The frontend will be available at http://localhost:3000

## API Endpoints

### Wheels
- `GET /api/wheels` - List all wheel cycles
- `POST /api/wheels` - Create new wheel cycle
- `GET /api/wheels/{id}` - Get wheel with trades
- `PUT /api/wheels/{id}` - Update wheel
- `DELETE /api/wheels/{id}` - Delete wheel
- `POST /api/wheels/{id}/close` - Close wheel
- `POST /api/wheels/{id}/trades` - Add trade to wheel

### Trades
- `GET /api/trades` - List all trades
- `POST /api/trades` - Create trade (auto-creates wheel if needed)
- `GET /api/trades/{id}` - Get trade with transactions
- `PUT /api/trades/{id}` - Update trade
- `DELETE /api/trades/{id}` - Delete trade
- `POST /api/trades/{id}/close` - Close trade
- `POST /api/trades/{id}/roll` - Roll trade

### Aggregates
- `GET /api/aggregates/summary` - Overall statistics
- `GET /api/aggregates/monthly/{year}` - Monthly breakdown
- `GET /api/aggregates/by-ticker` - Stats by ticker

### Settings
- `GET /api/settings` - Get app settings
- `PUT /api/settings` - Update settings

## Project Structure

```
wheel-tracker/
├── backend/
│   ├── app/
│   │   ├── api/routes/      # API endpoints
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── services/        # Business logic
│   │   ├── connectors/      # Broker connectors
│   │   └── core/            # Database, config
│   ├── alembic/             # DB migrations
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── app/             # Next.js pages
│   │   ├── components/      # React components
│   │   ├── lib/             # Utilities
│   │   └── hooks/           # Custom hooks
└── docker-compose.yml
```

## Development

### Running Tests

```bash
cd backend
pytest
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## Next Steps

1. **Phase 2**: Frontend implementation with Next.js
2. **Phase 3**: Schwab API connector integration
3. **Phase 4**: Reports and charts