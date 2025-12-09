# SIH-Back-Server

Smart India Hackathon Backend Server for Facial Recognition Based Attendance System

## Features

- Student registration with facial recognition
- Live attendance marking using face detection
- RESTful API for integration with frontend applications

## Prerequisites

- Python 3.7+
- Required packages (install via `pip install -r requirements.txt`)

## Files

- `resister.py`: Command-line tool for registering students
- `attendance.py`: Command-line tool for live attendance marking
- `api.py`: RESTful API implementation
- `server.py`: Server startup script

## API Endpoints

### Health Check

- `GET /health` - Server health check

### Student Management

- `GET /api/students` - Get all registered students
- `POST /api/student` - Register a new student
  
  Request body:
  ```json
  {
    "class": "10",
    "section": "A",
    "roll": 1,
  }
  ```

### Attendance

- `GET /api/attendance/today` - Get today's attendance records
- `POST /api/attendance/mark` - Mark attendance using face recognition
  
  Request body:
  ```json
  {
    "image": "base64_encoded_image_data"
  }
  ```

## Running the Server

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the server:
   ```bash
   python server.py
   ```

   Or with custom settings:
   ```bash
   HOST=localhost PORT=8000 DEBUG=true python server.py
   ```

## Using Command-Line Tools

### Register a Student

```bash
python resister.py
```

### Mark Attendance (Live Camera)

```bash
python attendance.py
```