FROM python:3.13-slim

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN python -m pip install --no-cache-dir .

RUN useradd --create-home --uid 10001 mip
USER mip
WORKDIR /home/mip

ENV MIP_DATABASE_PATH=/data/evidence.db
ENV MIP_EXPORT_DIR=/exports
VOLUME ["/data", "/exports"]
ENTRYPOINT ["mip"]
CMD ["--help"]
