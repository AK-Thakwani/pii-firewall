FROM python:3.12-slim

WORKDIR /app

COPY . .

# The regex default needs only the web extra. Presidio, langdetect and the English
# model are included so the playground can also detect names and languages.
RUN pip install --no-cache-dir -e ".[web,presidio,langdetect]" \
    && python -m spacy download en_core_web_sm

EXPOSE 8080

# run_playground.py reads HOST/PORT from the environment.
CMD ["python", "run_playground.py"]
