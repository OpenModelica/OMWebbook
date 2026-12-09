# ---------------------------
# Base image
# ---------------------------
FROM ubuntu:24.04

LABEL maintainer="Arunkumar Palanisamy <arunkumar.palanisamy@liu.se>"

# ---------------------------
# Set locale for OpenModelica
# ---------------------------
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8
ENV HOME=/home/omuser
ENV MODELICAPATH=/home/omuser/.openmodelica/libraries
ENV PATH="/venv/bin:$PATH"

# ---------------------------
# Install all system packages needed
# ---------------------------
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        gnupg wget curl ca-certificates lsb-release \
        software-properties-common \
        python3 python3-venv python3-pip python3-dev \
        build-essential git supervisor &&\
    rm -rf /var/lib/apt/lists/*

# ---------------------------
# Add and install OpenModelica apt repository (latest method)
# ---------------------------
RUN wget -q https://build.openmodelica.org/apt/openmodelica.asc -O /usr/share/keyrings/openmodelica.asc && \
    echo "deb [signed-by=/usr/share/keyrings/openmodelica.asc] https://build.openmodelica.org/apt $(lsb_release -cs) release" \
    | tee /etc/apt/sources.list.d/openmodelica.list && \
    apt-get update && \
    # Install mininmal omc and omlibrary
    apt-get install -y --no-install-recommends omc omlibrary && \
    rm -rf /var/lib/apt/lists/*

# ---------------------------
# Python environment
# ---------------------------
RUN python3 -m venv /venv && \
    /venv/bin/pip install --no-cache-dir --upgrade pip && \
    /venv/bin/pip install --no-cache-dir \
        git+https://github.com/OpenModelica/OMPython.git \
        flask \
        gunicorn \
        futures

# ---------------------------
# Create non-root user for OpenModelica & gunicorn
# ---------------------------
RUN useradd -ms /bin/bash omuser && \
    mkdir -p /home/omuser/.openmodelica/libraries && \
    chown -R omuser:omuser /home/omuser

# ---------------------------
# Caddy web server: serves /static, proxies to gunicorn and, when
# SITE_ADDRESS is set, gets and renews the HTTPS certificate.
# Certificates are kept in /data; mount a volume there.
# ---------------------------
COPY --from=caddy:2 /usr/bin/caddy /usr/bin/caddy
COPY Caddyfile /etc/caddy/Caddyfile
RUN mkdir -p /data /config

# ---------------------------
# Supervisor configuration
# ---------------------------
COPY supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# ---------------------------
# Application code
# ---------------------------
WORKDIR /OMWebbook
COPY . /OMWebbook
# gunicorn runs as omuser; do not depend on the permissions in the build context
RUN chmod -R a+rX /OMWebbook

# ---------------------------
# Expose port
# ---------------------------
EXPOSE 80 443

# ---------------------------
# HEALTHCHECK
# ---------------------------
# HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
#   CMD curl -f http://localhost || exit 1

# ---------------------------
# Start supervisord
# ---------------------------
CMD ["supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]
