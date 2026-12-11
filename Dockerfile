FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
COPY autoanalyst ./autoanalyst
COPY demo_data ./demo_data
COPY .streamlit/config.toml ./.streamlit/config.toml
EXPOSE 8501
CMD ["sh", "-c", "python -m streamlit run app.py --server.address=0.0.0.0 --server.port=${PORT:-8501} --server.headless=true"]
