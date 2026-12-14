FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY bluffcheck ./bluffcheck
COPY examples ./examples
RUN pip install --no-cache-dir . && useradd --create-home runner && chown -R runner:runner /app
USER runner
# CLI sample only; not a sandbox or a publicly exposed web deployment.
CMD ["bluffcheck", "run", "examples/weak", "--trust-project"]
