
FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391

LABEL description="SentinelGuard passive network IDS sensor"

RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    curl ca-certificates && \
    rm -rf /var/lib/apt/lists/*

RUN curl -fsSL --max-time 120 \
    https://ppa.launchpadcontent.net/oisf/suricata-stable/ubuntu/pool/main/s/suricata/suricata_8.0.8-0ubuntu0_amd64.deb \
    -o /tmp/suricata.deb && \
    echo '05f95312d46e61f6e3c0dea5c94f16da037b72ecee3502b2d8436a5b804a6883  /tmp/suricata.deb' | sha256sum -c - && \
    apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends /tmp/suricata.deb && \
    rm -f /tmp/suricata.deb && \
    rm -rf /var/lib/apt/lists/*

RUN mkdir -p /var/log/suricata /etc/suricata/rules

ENTRYPOINT ["/usr/bin/suricata"]
