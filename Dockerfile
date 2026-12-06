FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
COPY run_all.sh README.md ./
# Build model zoo and offline profile at image build time (deterministic seeds)
RUN python -m src.zoo.build && python -m src.zoo.profile
# Example: docker run --rm --cpus=4 --memory=4g -v $PWD/results:/app/results cpu-efficient python -m src.exp.suite E1 --reps 6
CMD ["python", "-m", "src.analysis.report"]
