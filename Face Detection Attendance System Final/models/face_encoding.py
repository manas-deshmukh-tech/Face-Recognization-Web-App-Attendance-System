from datetime import datetime
from . import db


class FaceEncoding(db.Model):
    __tablename__ = "face_encodings"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    encoding_data = db.Column(db.Text, nullable=False)
    image_path = db.Column(db.String(256), nullable=True)
    confidence = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<FaceEncoding for student_id={self.student_id}>"
