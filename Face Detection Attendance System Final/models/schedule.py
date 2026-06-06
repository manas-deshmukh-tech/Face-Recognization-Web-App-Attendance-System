from datetime import datetime
from . import db


schedule_students = db.Table(
    "schedule_students",
    db.Column("schedule_id", db.Integer, db.ForeignKey("schedules.id", ondelete="CASCADE"), primary_key=True),
    db.Column("student_id", db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), primary_key=True),
)


class Schedule(db.Model):
    __tablename__ = "schedules"

    id = db.Column(db.Integer, primary_key=True)
    subject = db.Column(db.String(120), nullable=False)
    class_name = db.Column(db.String(80), nullable=True)
    schedule_date = db.Column(db.Date, nullable=False, index=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    late_threshold_minutes = db.Column(db.Integer, nullable=False, default=15)
    description = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    creator = db.relationship("User", backref="schedules")
    enrolled_students = db.relationship(
        "Student", secondary=schedule_students,
        backref=db.backref("schedules", lazy="dynamic"),
        lazy="subquery",
    )

    def __repr__(self):
        return f"<Schedule {self.subject} - {self.schedule_date} {self.start_time}-{self.end_time}>"
