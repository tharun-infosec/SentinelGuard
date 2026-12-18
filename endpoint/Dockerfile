FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391

LABEL description="SentinelGuard monitored Linux endpoint"

RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    openssh-server \
    nginx \
    rsyslog \
    curl \
    ca-certificates \
    iproute2 \
    iputils-ping \
    procps \
    lsb-release \
    net-tools \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /etc/ssh/ssh_host_*

RUN mkdir -p /run/sshd /opt/sentinelguard/monitored

RUN sed -i '/^module(load="imklog"/s/^/# /' /etc/rsyslog.conf

# Download and verify Wazuh Agent
RUN curl -fsSL --max-time 120 \
    https://packages.wazuh.com/4.x/apt/pool/main/w/wazuh-agent/wazuh-agent_4.14.10-1_amd64.deb \
    -o /tmp/wazuh-agent.deb \
    && echo '873cfec3720a7d7a344afc2c646cf5895a04caa3e4dd7b5124987264f711db94  /tmp/wazuh-agent.deb' | sha256sum -c - \
    && DEBIAN_FRONTEND=noninteractive dpkg -i /tmp/wazuh-agent.deb \
    && rm -f /tmp/wazuh-agent.deb
# Configure Wazuh Agent
COPY ossec.conf /var/ossec/etc/ossec.conf

RUN chown root:wazuh /var/ossec/etc/ossec.conf && \
    chmod 640 /var/ossec/etc/ossec.conf

COPY start.sh /usr/local/bin/start.sh

RUN chmod 755 /usr/local/bin/start.sh

EXPOSE 22 80

CMD ["/usr/local/bin/start.sh"]
