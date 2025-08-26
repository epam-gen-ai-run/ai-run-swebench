ARG PYTHON_VERSION=3.12.10

FROM python:${PYTHON_VERSION}-slim AS builder

# Set environment variables
ENV PYTHONPATH=/app/src \
    POETRY_VERSION=1.5.1 \
    POETRY_HOME="/opt/poetry" \
    POETRY_VIRTUALENVS_CREATE=false \
    VIRTUAL_ENV="/venv"

# Add Poetry and venv to PATH
ENV PATH="$POETRY_HOME/bin:$VIRTUAL_ENV/bin:$PATH"

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl=7.88.1-10+deb12u12 \
    gcc=4:12.2.0-3 \
    freetds-dev=1.3.17+ds-2 \
    freetds-bin=1.3.17+ds-2 \
    unixodbc=2.3.11-2+deb12u1 \
    unixodbc-dev=2.3.11-2+deb12u1 && \
    rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv $VIRTUAL_ENV

# Install Poetry - respects $POETRY_VERSION & $POETRY_HOME
# hadolint ignore=DL4006
RUN curl -sSL https://install.python-poetry.org | python -

# Set working directory
WORKDIR /app

# Copy dependency files
COPY ./pyproject.toml ./poetry.lock ./

# Install dependencies
RUN poetry install --no-root

# Copy source code and configuration
COPY ./src /app/src
COPY ./config /app/config
COPY ./google_credentials_sample.json /app/credentials.json
COPY ./README.md /app/README.md
COPY ./pytest.ini /app
COPY ./tests /app/tests

# Production stage
FROM python:${PYTHON_VERSION}-slim AS production

# Set working directory
WORKDIR /app

# Set environment variables for production
ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    POETRY_HOME="/opt/poetry" \
    POETRY_VIRTUALENVS_CREATE=false \
    VIRTUAL_ENV="/venv" \
    SUFFIX=/ \
    TIKTOKEN_CACHE_DIR="~/.cache/tiktoken"

# Add Poetry and venv to PATH
ENV PATH="$POETRY_HOME/bin:$VIRTUAL_ENV/bin:$PATH"

# Install only runtime dependencies
# procps is needed for kill command in "Code Interpreter"
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl=7.88.1-10+deb12u12 \
    freetds-bin=1.3.17+ds-2 \
    unixodbc=2.3.11-2+deb12u1 \
    git=1:2.39.5-0+deb12u2 \
    procps=2:4.0.2-3 && \
    rm -rf /var/lib/apt/lists/*

##########################
# SWE Bench specific stuff
# Install OS packages
RUN apt-get -y update && apt-get -y upgrade && DEBIAN_FRONTEND=noninteractive apt-get install -y wget imagemagick ffmpeg libfreetype6-dev pkg-config texlive texlive-latex-extra texlive-fonts-recommended texlive-xetex texlive-luatex cm-super dvipng libenchant-2-dev hunspell-en-us graphviz locales && echo 'en_US UTF-8' > /etc/locale.gen && locale-gen en_US.UTF-8

# Install miniconda
COPY swebench/init_conda/installconda.sh /tmp/installconda.sh
RUN chmod +x /tmp/installconda.sh
RUN /tmp/installconda.sh
RUN chmod +x ~/miniconda3/etc/profile.d/conda.sh
RUN echo ". ~/miniconda3/etc/profile.d/conda.sh" >> ~/.bashrc

RUN git config --global --add safe.directory '*'
##########################

# USER codemie

COPY --from=builder $POETRY_HOME $POETRY_HOME

# Copy virtual environment from builder
COPY --from=builder $VIRTUAL_ENV $VIRTUAL_ENV

# Copy application code
COPY --from=builder /app /app

# Download cl100k_base and o200k_base encodings
# hadolint ignore=SC2046
RUN mkdir -p "$TIKTOKEN_CACHE_DIR" && \
    curl -L https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken > \
    $TIKTOKEN_CACHE_DIR/$(python -c "import hashlib; print(hashlib.sha1('https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken'.encode()).hexdigest())") && \
    curl -L https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken > \
    $TIKTOKEN_CACHE_DIR/$(python -c "import hashlib; print(hashlib.sha1('https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken'.encode()).hexdigest())")

# Download NLTK packages
RUN poetry run download_nltk_packages

RUN pip install swebench==2.1.7

COPY ./swebench /app/swebench
# Expose port
EXPOSE 8080

# Start the application with Poetry
CMD ["sh", "-c", "poetry run uvicorn codemie.rest_api.main:app --host=0.0.0.0 --port=8080 --root-path $SUFFIX"]
