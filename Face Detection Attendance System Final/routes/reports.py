from datetime import datetime, date
from flask import Blueprint, render_template, request, Response, flash
from flask_login import login_required
from models.attendance import AttendanceRecord
from models.student import Student
from models.schedule import Schedule
from models.audit_log import AuditLog
from services.report_service import ReportService


reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


def _filter_records():
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    student_search = request.args.get("student", "")
    class_name = request.args.get("class", "")
    status_filter = request.args.get("status", "")

    query = AttendanceRecord.query

    if date_from:
        try:
            d_from = datetime.strptime(date_from, "%Y-%m-%d").date()
            query = query.filter(AttendanceRecord.date >= d_from)
        except ValueError:
            pass

    if date_to:
        try:
            d_to = datetime.strptime(date_to, "%Y-%m-%d").date()
            query = query.filter(AttendanceRecord.date <= d_to)
        except ValueError:
            pass

    if status_filter:
        query = query.filter(AttendanceRecord.status == status_filter)

    if student_search:
        students_found = Student.query.filter(
            Student.student_id.contains(student_search) |
            Student.full_name.contains(student_search)
        ).all()
        student_ids = [s.id for s in students_found]
        query = query.filter(AttendanceRecord.student_id.in_(student_ids))

    records = query.order_by(AttendanceRecord.date.desc(), AttendanceRecord.check_in_time.desc()).all()

    if class_name:
        class_ids = [s.id for s in Student.query.filter_by(class_name=class_name, is_active=True).all()]
        records = [r for r in records if r.student_id in class_ids]

    return records, date_from, date_to, student_search, class_name, status_filter


@reports_bp.route("/")
@login_required
def index():
    students = Student.query.filter_by(is_active=True).order_by(Student.full_name).all()
    classes = sorted(set(s.class_name for s in students if s.class_name))
    schedules = Schedule.query.order_by(Schedule.schedule_date.desc()).all()

    records, date_from, date_to, student_search, class_name, status_filter = _filter_records()

    if date_from or date_to or student_search or class_name or status_filter:
        stats = ReportService.get_report_stats(records)
    else:
        stats = {"total": 0, "present": 0, "late": 0, "absent": 0, "left_early": 0}

    return render_template(
        "reports/index.html",
        students=students,
        classes=classes,
        schedules=schedules,
        records=records,
        stats=stats,
        date_from=date_from,
        date_to=date_to,
        student_search=student_search,
        class_name=class_name,
        status_filter=status_filter,
    )


@reports_bp.route("/download-csv")
@login_required
def download_csv():
    records, _, _, _, _, _ = _filter_records()
    csv_output = ReportService.generate_csv(records)
    filename = f"attendance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        csv_output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@reports_bp.route("/audit")
@login_required
def audit():
    page = request.args.get("page", 1, type=int)
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).paginate(
        page=page, per_page=50, error_out=False
    )
    return render_template("reports/audit.html", logs=logs)
