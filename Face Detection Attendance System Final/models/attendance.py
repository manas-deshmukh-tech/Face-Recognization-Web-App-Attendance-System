from datetime import datetime
from . import db


class AttendanceRecord(db.Model):
    __tablename__ = "attendance_records"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    schedule_id = db.Column(db.Integer, db.ForeignKey("schedules.id"), nullable=True)
    date = db.Column(db.Date, nullable=False, index=True)
    check_in_time = db.Column(db.Time, nullable=True)
    check_out_time = db.Column(db.Time, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="Present")
    departure_status = db.Column(db.String(20), nullable=True)
    confidence_score = db.Column(db.Float, nullable=True)
    face_image_capture = db.Column(db.String(256), nullable=True)
    marked_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    schedule = db.relationship("Schedule", backref="attendance_records")
    marker = db.relationship("User", backref="marked_attendance")

    __table_args__ = (
        db.UniqueConstraint("student_id", "date", "schedule_id", name="uq_student_date_schedule"),
    )

    def __repr__(self):
        return f"<Attendance {self.student_id} - {self.date} - {self.status}>"
