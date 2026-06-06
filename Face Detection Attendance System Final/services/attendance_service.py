from datetime import date, time, datetime, timedelta
from models import db
from models.attendance import AttendanceRecord
from models.schedule import Schedule
from models.student import Student
from models.audit_log import AuditLog


class AttendanceService:
    @staticmethod
    def determine_status(schedule, check_in_time_obj):
        if not schedule:
            return "Present", None

        start = schedule.start_time
        end = schedule.end_time
        late_mins = schedule.late_threshold_minutes or 15

        schedule_start_dt = datetime.combine(date.min, start)
        schedule_end_dt = datetime.combine(date.min, end)
        check_in_dt = datetime.combine(date.min, check_in_time_obj)

        grace_end_dt = schedule_start_dt + timedelta(minutes=late_mins)

        if check_in_dt < schedule_start_dt:
            return "Waiting", None
        elif check_in_dt <= grace_end_dt:
            return "Present", None
        elif check_in_dt < schedule_end_dt:
            return "Late", None
        else:
            return "Departed", None

    @staticmethod
    def determine_departure_status(schedule, check_in_time_obj, check_out_time_obj):
        if not schedule or not check_out_time_obj:
            return None

        end = schedule.end_time
        check_out_dt = datetime.combine(date.min, check_out_time_obj)
        end_dt = datetime.combine(date.min, end)

        if check_out_dt < end_dt:
            return "Left Early"

        return None

    @staticmethod
    def mark_attendance(student_id, schedule_id=None, confidence=None, check_in=None):
        today = date.today()
        now = datetime.now()
        check_in_time = check_in or now.time()

        if schedule_id is None:
            existing = AttendanceRecord.query.filter_by(
                student_id=student_id,
                date=today,
            ).first()
        else:
            existing = AttendanceRecord.query.filter_by(
                student_id=student_id,
                date=today,
                schedule_id=schedule_id,
            ).first()

        if existing:
            return existing, False

        schedule = None
        if schedule_id:
            schedule = Schedule.query.get(schedule_id)

        status, _ = AttendanceService.determine_status(schedule, check_in_time)

        record = AttendanceRecord(
            student_id=student_id,
            schedule_id=schedule_id,
            date=today,
            check_in_time=check_in_time,
            status=status,
            confidence_score=confidence,
        )
        db.session.add(record)
        db.session.commit()

        AttendanceService.log_audit(
            user_id=None,
            student_id=student_id,
            action="ATTENDANCE_MARKED",
            details=f"Marked as {status} with confidence {confidence}",
        )

        return record, True

    @staticmethod
    def mark_checkout(student_id, schedule_id=None):
        today = date.today()
        now = datetime.now()

        if schedule_id is None:
            record = AttendanceRecord.query.filter_by(
                student_id=student_id,
                date=today,
            ).first()
        else:
            record = AttendanceRecord.query.filter_by(
                student_id=student_id,
                date=today,
                schedule_id=schedule_id,
            ).first()

        if not record:
            return None

        record.check_out_time = now.time()
        schedule = None
        if schedule_id:
            schedule = Schedule.query.get(schedule_id)

        dep_status = AttendanceService.determine_departure_status(
            schedule, record.check_in_time, record.check_out_time
        )
        record.departure_status = dep_status
        db.session.commit()

        AttendanceService.log_audit(
            user_id=None,
            student_id=student_id,
            action="CHECKOUT_MARKED",
            details=f"Checked out at {now.time()} - {dep_status or 'On Time'}",
        )

        return record

    @staticmethod
    def get_attendance_summary(date_obj=None, schedule_id=None):
        if date_obj is None:
            date_obj = date.today()

        if schedule_id:
            schedule = Schedule.query.get(schedule_id)
            if schedule:
                enrolled_ids = [s.id for s in schedule.enrolled_students if s.is_active]
                total_students = len(enrolled_ids)
                records = AttendanceRecord.query.filter(
                    AttendanceRecord.date == date_obj,
                    AttendanceRecord.student_id.in_(enrolled_ids),
                    AttendanceRecord.schedule_id == schedule_id,
                ).all()
            else:
                total_students = 0
                records = []
        else:
            total_students = Student.query.filter_by(is_active=True).count()
            records = AttendanceRecord.query.filter_by(date=date_obj).all()

        present = sum(1 for r in records if r.status == "Present")
        late = sum(1 for r in records if r.status == "Late")
        left_early = sum(1 for r in records if r.departure_status == "Left Early")
        waiting = sum(1 for r in records if r.status == "Waiting")
        departed = sum(1 for r in records if r.status == "Departed")
        marked_total = len(records)
        absent = total_students - marked_total

        attendance_pct = 0
        if total_students > 0:
            attendance_pct = round((marked_total / total_students) * 100, 1)

        return {
            "total_students": total_students,
            "present": present,
            "late": late,
            "absent": max(0, absent),
            "left_early": left_early,
            "waiting": waiting,
            "departed": departed,
            "attendance_percentage": attendance_pct,
            "marked_total": marked_total,
            "date": date_obj.isoformat(),
        }

    @staticmethod
    def get_daily_summaries(days=30):
        summaries = []
        today = date.today()
        for i in range(days):
            d = today - timedelta(days=i)
            summary = AttendanceService.get_attendance_summary(d)
            summaries.append(summary)
        return summaries

    @staticmethod
    def log_audit(user_id, student_id, action, details=None, ip_address=None):
        log = AuditLog(
            user_id=user_id,
            student_id=student_id,
            action=action,
            details=details,
            ip_address=ip_address,
        )
        db.session.add(log)
        db.session.commit()
        return log
