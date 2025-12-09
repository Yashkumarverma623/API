import cv2
import numpy as np
import sqlite3
import pickle
from datetime import datetime
import csv
from mtcnn import MTCNN
from keras_facenet import FaceNet
from numpy.linalg import norm
import base64
import io
from PIL import Image

from flask import Flask, request, jsonify
from flask_cors import CORS

# Initialize FaceNet and MTCNN
embedder = FaceNet()
detector = MTCNN()

app = Flask(__name__)
CORS(app)

def load_students():
    """Load all students from database"""
    connect = sqlite3.connect("students.db")
    cursor = connect.cursor()
    cursor.execute("SELECT class, section, roll, name, embedding FROM students")
    rows = cursor.fetchall()
    
    students = []
    for row in rows:
        class_name, section, roll, name, emb_blob = row
        embedding = pickle.loads(emb_blob)
        
        students.append({
            "class": class_name,
            "section": section,
            "roll": roll,
            "name": name,
            "embedding": embedding
        })
    
    connect.close()
    return students

def cosine_distance(a, b):
    """Calculate cosine distance between two embeddings"""
    return 1 - np.dot(a, b) / (norm(a) * norm(b))

def get_embedding(face_pixels):
    """Generate face embedding from image pixels"""
    face_pixels = cv2.resize(face_pixels, (160, 160))
    face_pixels = np.expand_dims(face_pixels, axis=0)
    embedding = embedder.embeddings(face_pixels)[0]
    return embedding

def mark_attendance(student):
    """Mark attendance for a student in CSV file"""
    date_str = datetime.now().strftime("%Y-%m-%d")
    filename = f"attendance_{date_str}.csv"
    
    # Create file with header if it doesn't exist
    try:
        with open(filename, "x", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Class", "Section", "Roll", "Name", "Time"])
    except FileExistsError:
        pass
    
    # Check if student already marked attendance today
    with open(filename, "r") as f:
        reader = csv.reader(f)
        next(reader, None)  # Skip header
        for row in reader:
            if (row[0] == student["class"] and
                row[1] == student["section"] and
                str(row[2]) == str(student["roll"])):
                return False  # Already marked
    
    # Mark attendance
    now = datetime.now().strftime("%H:%M:%S")
    with open(filename, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            student["class"],
            student["section"],
            student["roll"],
            student["name"],
            now
        ])
    
    return True

@app.route('/api/students', methods=['GET'])
def get_students():
    """Get all registered students"""
    try:
        students = load_students()
        # Remove embeddings for security and size reasons
        student_list = [
            {
                "class": s["class"],
                "section": s["section"],
                "roll": s["roll"],
                "name": s["name"]
            }
            for s in students
        ]
        return jsonify({"success": True, "students": student_list}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/student', methods=['POST'])
def register_student():
    """Register a new student with face data"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"success": False, "error": "No data provided"}), 400
            
        class_name = data.get('class')
        section = data.get('section')
        roll = data.get('roll')
        name = data.get('name')
        image_data = data.get('image')
        
        if not all([class_name, section, roll, name, image_data]):
            return jsonify({"success": False, "error": "Missing required fields"}), 400
        
        # Validate inputs
        if not (len(section) == 1 and section.isalpha()):
            return jsonify({"success": False, "error": "Section must be a single letter A-Z"}), 400
            
        if not str(roll).isdigit():
            return jsonify({"success": False, "error": "Roll number must be numeric"}), 400
            
        roll = int(roll)
        
        # Connect to database
        connect = sqlite3.connect("students.db")
        cursor = connect.cursor()
        
        # Check if student already exists
        cursor.execute(
            "SELECT * FROM students WHERE class=? AND section=? AND roll=?",
            (class_name, section, roll)
        )
        if cursor.fetchone():
            connect.close()
            return jsonify({"success": False, "error": "A student with this Class + Section + Roll already exists!"}), 400
        
        # Process image
        try:
            # Remove data URL prefix if present
            if image_data.startswith('data:image'):
                image_data = image_data.split(',')[1]
            
            # Decode base64 image
            image_bytes = base64.b64decode(image_data)
            image = Image.open(io.BytesIO(image_bytes))
            rgb_image = image.convert('RGB')
            open_cv_image = cv2.cvtColor(np.array(rgb_image), cv2.COLOR_RGB2BGR)
            
            # Detect face
            detections = detector.detect_faces(open_cv_image)
            if len(detections) == 0:
                connect.close()
                return jsonify({"success": False, "error": "No face detected in image"}), 400
                
            # Extract face and generate embedding
            x, y, w, h = detections[0]['box']
            x, y = abs(x), abs(y)
            face = open_cv_image[y:y+h, x:x+w]
            embedding = get_embedding(face)
            
        except Exception as e:
            connect.close()
            return jsonify({"success": False, "error": f"Error processing image: {str(e)}"}), 400
        
        # Save student to database
        cursor.execute("""
            INSERT INTO students (class, section, roll, name, embedding)
            VALUES (?, ?, ?, ?, ?)
        """, (
            class_name,
            section,
            roll,
            name,
            pickle.dumps(embedding)
        ))
        
        connect.commit()
        connect.close()
        
        return jsonify({
            "success": True,
            "message": "Student registered successfully",
            "student": {
                "class": class_name,
                "section": section,
                "roll": roll,
                "name": name
            }
        }), 201
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/attendance/mark', methods=['POST'])
def mark_attendance_api():
    """Mark attendance for a student using face recognition"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"success": False, "error": "No data provided"}), 400
            
        image_data = data.get('image')
        
        if not image_data:
            return jsonify({"success": False, "error": "Missing image data"}), 400
        
        # Load students
        students = load_students()
        if not students:
            return jsonify({"success": False, "error": "No students registered"}), 400
        
        # Process image
        try:
            # Remove data URL prefix if present
            if image_data.startswith('data:image'):
                image_data = image_data.split(',')[1]
            
            # Decode base64 image
            image_bytes = base64.b64decode(image_data)
            image = Image.open(io.BytesIO(image_bytes))
            rgb_image = image.convert('RGB')
            open_cv_image = cv2.cvtColor(np.array(rgb_image), cv2.COLOR_RGB2BGR)
            
            # Detect faces
            detections = detector.detect_faces(open_cv_image)
            if len(detections) == 0:
                return jsonify({"success": False, "error": "No face detected in image"}), 400
                
        except Exception as e:
            return jsonify({"success": False, "error": f"Error processing image: {str(e)}"}), 400
        
        # Recognize student
        best_matches = []
        
        for det in detections:
            x, y, w, h = det['box']
            x, y = abs(x), abs(y)
            face = open_cv_image[y:y+h, x:x+w]
            
            embedding = get_embedding(face)
            
            best_match = None
            best_distance = 1
            
            for student in students:
                dist = cosine_distance(embedding, student["embedding"])
                if dist < best_distance:
                    best_distance = dist
                    best_match = student
            
            THRESHOLD = 0.35
            
            if best_distance < THRESHOLD:
                # Check if already marked today
                if mark_attendance(best_match):
                    best_matches.append({
                        "recognized": True,
                        "student": {
                            "class": best_match['class'],
                            "section": best_match['section'],
                            "roll": best_match['roll'],
                            "name": best_match['name']
                        },
                        "distance": best_distance,
                        "marked": True
                    })
                else:
                    best_matches.append({
                        "recognized": True,
                        "student": {
                            "class": best_match['class'],
                            "section": best_match['section'],
                            "roll": best_match['roll'],
                            "name": best_match['name']
                        },
                        "distance": best_distance,
                        "marked": False,
                        "message": "Attendance already marked today"
                    })
            else:
                best_matches.append({
                    "recognized": False,
                    "distance": best_distance
                })
        
        return jsonify({
            "success": True,
            "matches": best_matches
        }), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/attendance/today', methods=['GET'])
def get_today_attendance():
    """Get attendance records for today"""
    try:
        date_str = datetime.now().strftime("%Y-%m-%d")
        filename = f"attendance_{date_str}.csv"
        
        attendance_records = []
        
        try:
            with open(filename, "r") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    attendance_records.append(row)
        except FileNotFoundError:
            # No attendance file for today, return empty list
            pass
        
        return jsonify({
            "success": True,
            "date": date_str,
            "records": attendance_records
        }), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "ok", "service": "SIH-Backend-API"}), 200

if __name__ == '__main__':
    app.run(debug=True)