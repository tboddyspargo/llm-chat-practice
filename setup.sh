#!/bin/bash

# LLM Chat Application Startup Script

set -e

echo "🚀 Starting LLM Chat Application Setup..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your OpenAI API key before running the services"
fi

# Install dependencies
echo "📦 Installing dependencies..."
make install

echo "✅ Setup complete!"
echo ""
echo "🔧 Next steps:"
echo "1. Edit .env file with your OpenAI API key"
echo "2. Run 'make run-api' in one terminal"
echo "3. Run 'make run-ui' in another terminal"
echo "4. Or use 'docker-compose up -d' to run with Docker"
echo ""
echo "📚 Access points:"
echo "   - API: http://localhost:8000"
echo "   - UI: http://localhost:8501"
echo "   - API Docs: http://localhost:8000/docs"
