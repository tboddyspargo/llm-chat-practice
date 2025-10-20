FROM python:3.11-slim

# Set working directory
WORKDIR /app/ui

# Install system dependencies
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked,id=llm-chat-core-apt \
    apt-get update && apt-get install -y \
    curl

# Install Python dependencies
RUN --mount=type=cache,target=/root/.cache/pip,sharing=locked,id=llm-chat-core-pip \
    --mount=type=bind,source=packages/llm-chat-core,target=/packages/llm-chat-core \
    --mount=type=bind,source=apps/ui/dev-requirements.txt,target=/app/ui/dev-requirements.txt \
    pip install --progress-bar=off --compile -r dev-requirements.txt

# Create non-root user
RUN useradd -m -u 1000 appuser
USER appuser

# Copy application code
COPY --chown=appuser:appuser apps/ui/* .
COPY --chown=appuser:appuser packages/llm-chat-core/ /packages/llm-chat-core/

# Expose port
EXPOSE 8501

# Set environment variables
ENV PYTHONUNBUFFERED=1

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

# Run the application
CMD ["streamlit", "run", "main.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
