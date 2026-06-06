from datetime import datetime
from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from models import db
from models.schedule import Schedule
from models.student import Student
from services.attendance_service import AttendanceService

schedules_bp = Blueprint("schedules", __name__, url_prefix="/schedules")


@schedules_bp.route("/")
@login_required
def manage():
    schedules = Schedule.query.order_by(Schedule.schedule_date.desc(), Schedule.start_time).all()
    today = datetime.now().date()
    return render_template("schedules/manage.html", schedules=schedules, today=today)


@schedules_bp.route("/create", methods=["GET", "POST"])
@login_required
def create():
    students = Student.query.filter_by(is_active=True).order_by(Student.full_name).all()

    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        class_name = request.form.get("class_name", "").strip()
        schedule_date = request.form.get("schedule_date", "").strip()
        start_time = request.form.get("start_time", "").strip()
        end_time = request.form.get("end_time", "").strip()
        late_str = request.form.get("late_threshold", "15").strip()
        description = request.form.get("description", "").strip()
        selected_student_ids = request.form.getlist("student_ids")

        errors = []
        if not subject:
            errors.append("Subject is required")
        if not schedule_date:
            errors.append("Date is required")
        if not start_time:
            errors.append("Start time is required")
        if not end_time:
            errors.append("End time is required")

        try:
            late_mins = int(late_str) if late_str else 15
            if late_mins < 0:
                errors.append("Late threshold must be 0 or more")
        except ValueError:
            errors.append("Late threshold must be a number")
            late_mins = 15

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("schedules/create.html", students=students)

        try:
            parsed_date = datetime.strptime(schedule_date, "%Y-%m-%d").date()
            parsed_start = datetime.strptime(start_time, "%H:%M").time()
            parsed_end = datetime.strptime(end_time, "%H:%M").time()
        except ValueError:
            flash("Invalid date or time format.", "danger")
            return render_template("schedules/create.html", students=students)

        if parsed_start >= parsed_end:
            flash("End time must be after start time.", "danger")
            return render_template("schedules/create.html", students=students)

        schedule = Schedule(
            subject=subject,
            class_name=class_name,
            schedule_date=parsed_date,
            start_time=parsed_start,
            end_time=parsed_end,
            late_threshold_minutes=late_mins,
            description=description,
            created_by=current_user.id,
        )

        if selected_student_ids:
            enrolled = Student.query.filter(
                Student.id.in_([int(sid) for sid in selected_student_ids])
            ).all()
            schedule.enrolled_students = enrolled

        db.session.add(schedule)
        db.session.commit()

        AttendanceService.log_audit(
            user_id=current_user.id,
            student_id=None,
            action="SCHEDULE_CREATED",
            details=f"Created schedule: {subject} on {schedule_date}, late={late_mins}min, students={len(selected_student_ids)}",
            ip_address=request.remote_addr,
        )

        flash("Schedule created successfully!", "success")
        return redirect(url_for("schedules.manage"))

    return render_template("schedules/create.html", students=students)


@schedules_bp.route("/delete/<int:schedule_id>")
@login_required
def delete(schedule_id):
    schedule = Schedule.query.get_or_404(schedule_id)
    db.session.delete(schedule)
    db.session.commit()

    AttendanceService.log_audit(
        user_id=current_user.id,
        student_id=None,
        action="SCHEDULE_DELETED",
        details=f"Deleted schedule: {schedule.subject}",
        ip_address=request.remote_addr,
    )

    flash("Schedule deleted.", "success")
    return redirect(url_for("schedules.manage"))
