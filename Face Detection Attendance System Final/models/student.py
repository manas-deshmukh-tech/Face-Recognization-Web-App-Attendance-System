from datetime import datetime
from . import db


class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(50), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    course = db.Column(db.String(120), nullable=False)
    class_name = db.Column(db.String(80), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    face_images_count = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    face_encodings = db.relationship("FaceEncoding", backref="student", lazy="dynamic", cascade="all, delete-orphan")
    attendance_records = db.relationship("AttendanceRecord", backref="student", lazy="dynamic", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Student {self.student_id} - {self.full_name}>"
