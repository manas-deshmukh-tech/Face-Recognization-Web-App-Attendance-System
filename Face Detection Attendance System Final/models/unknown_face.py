from datetime import datetime
from . import db


class UnknownFaceLog(db.Model):
    __tablename__ = "unknown_face_logs"

    id = db.Column(db.Integer, primary_key=True)
    image_path = db.Column(db.String(256), nullable=True)
    detected_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    camera_id = db.Column(db.String(50), nullable=True)
    confidence = db.Column(db.Float, nullable=True)

    def __repr__(self):
        return f"<UnknownFaceLog {self.detected_at}>"
