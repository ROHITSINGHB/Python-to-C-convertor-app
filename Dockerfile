# Start from a slim Python base image
FROM python:3.9-slim

# Install system dependencies: Flex for the lexer and GCC for compiling it
RUN apt-get update && apt-get install -y flex gcc

# Set the working directory inside the container
WORKDIR /app

# Copy the requirements file and install Python packages
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy your entire project's code into the container
COPY . .

# Compile the lexer into an executable inside the container
RUN flex -o lexer/lex.yy.c lexer/python_lexer.l
RUN gcc lexer/lex.yy.c -o lexer/lexer.exe

# Expose the port the app will run on
EXPOSE 8080

# The command to start the Gunicorn web server when the container launches
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "app:app"]