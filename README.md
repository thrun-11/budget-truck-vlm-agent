# Budget Truck VLM Agent

A VLM (Vision Language Model) agent that automates searching for truck rentals on Budget Truck's website.

## Features

- HTML/CSS input form for search parameters
- AI-powered browser automation using GPT-4o vision
- No hard-coded CSS selectors - uses AI vision for navigation
- Self-healing agent that retries on failures
- Structured JSON output with Pydantic validation

## Tech Stack

- **Backend:** FastAPI
- **Validation:** Pydantic v2
- **Agent:** LangGraph
- **Browser:** Playwright + Browser-Use
- **AI Model:** GPT-4o

## Setup

### Prerequisites

- Python 3.11+
- OpenAI API key

### Installation

1. Clone the repository

2. Create virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Install Playwright browsers:
```bash
playwright install
```

5. Set up environment variables:
```bash
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### Running the Application

```bash
uvicorn app.main:app --reload
```

Open http://localhost:8000 in your browser.

### Running Tests

```bash
pytest tests/ -v
```

## API Endpoints

### POST /api/search

Search for available trucks.

**Request Body:**
```json
{
  "pick_up_location": "90210",
  "return_to_same_location": true,
  "drop_off_location": null,
  "pickup_date": "2024-12-01",
  "pickup_time": "10:00 AM",
  "email": "test@example.com"
}
```

**Response:**
```json
{
  "success": true,
  "listings": [
    {
      "provider_name": "Budget",
      "vehicle_class": "Cargo Van",
      "total_price": 280.00,
      "currency": "USD",
      "availability": true,
      "vendor_data": {
        "clearance": "8ft. 9in.",
        "interior_length": "11ft. 0in.",
        "interior_width": "4ft. 5in.",
        "interior_height": "6ft. 0in.",
        "has_ez_load_ramp": true
      }
    }
  ]
}
```

## Project Structure

```
budgetTruck/
├── app/
│   ├── main.py           # FastAPI application
│   ├── schemas.py        # Pydantic models
│   ├── routes/           # API routes
│   ├── agent/            # LangGraph agent
│   └── static/           # Static files
├── templates/            # HTML templates
├── tests/                # Test files
└── requirements.txt      # Dependencies
```

## License

MIT
