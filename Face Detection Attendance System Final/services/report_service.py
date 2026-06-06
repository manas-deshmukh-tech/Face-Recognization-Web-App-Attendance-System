import csv
import io
from datetime import date, datetime
from models.attendance import AttendanceRecord
from models.student import Student
from models.schedule import Schedule


class ReportService:
    @staticmethod
    def get_attendance_records(student_id=None, date_from=None, date_to=None, class_name=None, status=None):
        query = AttendanceRecord.query

        if student_id:
            query = query.filter(AttendanceRecord.student_id == student_id)

        if date_from:
            query = query.filter(AttendanceRecord.date >= date_from)

        if date_to:
            query = query.filter(AttendanceRecord.date <= date_to)

        if status:
            query = query.filter(AttendanceRecord.status == status)

        records = query.order_by(AttendanceRecord.date.desc(), AttendanceRecord.check_in_time.desc()).all()

        if class_name:
            student_ids = [s.id for s in Student.query.filter_by(class_name=class_name, is_active=True).all()]
            records = [r for r in records if r.student_id in student_ids]

        return records

    @staticmethod
    def generate_csv(records):
        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow([
            "Student ID",
            "Student Name",
            "Email",
            "Course",
            "Class",
            "Date",
            "Check In Time",
            "Check Out Time",
            "Status",
            "Departure Status",
            "Confidence Score",
            "Subject",
        ])

        for r in records:
            student = Student.query.get(r.student_id)
            schedule = Schedule.query.get(r.schedule_id) if r.schedule_id else None

            writer.writerow([
                student.student_id if student else "N/A",
                student.full_name if student else "N/A",
                student.email if student else "N/A",
                student.course if student else "N/A",
                student.class_name if student else "N/A",
                r.date.isoformat() if r.date else "",
                r.check_in_time.strftime("%H:%M:%S") if r.check_in_time else "",
                r.check_out_time.strftime("%H:%M:%S") if r.check_out_time else "",
                r.status,
                r.departure_status or "",
                r.confidence_score,
                schedule.subject if schedule else "N/A",
            ])

        output.seek(0)
        return output

    @staticmethod
    def get_report_stats(records):
        total = len(records)
        present = sum(1 for r in records if r.status == "Present")
        late = sum(1 for r in records if r.status == "Late")
        absent_marks = sum(1 for r in records if r.status == "Absent")
        left_early = sum(1 for r in records if r.departure_status == "Left Early")

        return {
            "total": total,
            "present": present,
            "late": late,
            "absent": absent_marks,
            "left_early": left_early,
        }
