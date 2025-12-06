# Base Docker image for Python Actor
FROM apify/actor-python:3.12

# Copy requirements first for better caching
COPY --chown=myuser:myuser requirements.txt ./

# Install dependencies
RUN echo "Python version:" \
 && python --version \
 && echo "Pip version:" \
 && pip --version \
 && echo "Installing dependencies:" \
 && pip install -r requirements.txt \
 && echo "All installed Python packages:" \
 && pip freeze

# Copy source code
COPY --chown=myuser:myuser . ./

# Compile Python code
RUN python -m compileall -q ./src

# Launch the Actor
CMD ["python", "-m", "src"]

