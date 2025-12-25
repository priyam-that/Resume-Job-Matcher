#!/bin/bash

# Resume-Job Matcher - Complete Startup

echo "🎯 Resume-Job Matcher AI System"
echo "==============================="
echo ""

# Check if venv is activated
if [[ -z "$VIRTUAL_ENV" ]]; then
    echo "Activating virtual environment..."
    source /home/priyam-manna/Coding/.venv/bin/activate
fi

echo "✓ Environment activated"
echo ""

# Install dependencies
echo "📦 Installing dependencies..."
pip install -q -r requirements.txt

echo "✓ Dependencies ready"
echo ""

# Show options
echo "Choose what to run:"
echo "1) Start FastAPI server (backend)"
echo "2) Start Streamlit app (frontend)"
echo "3) Run tests"
echo "4) Start both (backend + frontend)"
echo ""

read -p "Enter choice (1-4): " choice

case $choice in
    1)
        echo "🚀 Starting FastAPI server..."
        python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
        ;;
    2)
        echo "🎨 Starting Streamlit frontend..."
        streamlit run frontend/app.py
        ;;
    3)
        echo "🧪 Running tests..."
        python test_phases.py
        ;;
    4)
        echo "🚀 Starting backend (terminal 1)..."
        echo "Then run: streamlit run frontend/app.py (terminal 2)"
        python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
        sleep 2
        echo "🎨 Starting Streamlit frontend..."
        streamlit run frontend/app.py
        ;;
    *)
        echo "Invalid choice"
        exit 1
        ;;
esac
