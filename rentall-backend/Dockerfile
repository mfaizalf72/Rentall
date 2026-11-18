# 1. Start with a lightweight Python Linux environment
FROM python:3.12-slim

# 2. Set the working directory inside the container
WORKDIR /app

# 3. Copy only the requirements file first (this makes future rebuilds faster)
COPY requirements.txt .

# 4. Install the exact dependencies inside the container
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy the rest of your Rentall code into the container
COPY . .

# 6. Expose the port FastAPI uses
EXPOSE 8000

# 7. The command to start the server when the container runs
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]