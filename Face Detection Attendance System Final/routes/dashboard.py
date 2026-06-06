from flask import Blueprint, render_template
from flask_login import login_required
from services.attendance_service import AttendanceService

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
@login_required
def index():
    summary = AttendanceService.get_attendance_summary()
    daily_summaries = AttendanceService.get_daily_summaries(days=30)

    dates = [s["date"] for s in reversed(daily_summaries)]
    present_counts = [s["present"] for s in reversed(daily_summaries)]
    late_counts = [s["late"] for s in reversed(daily_summaries)]
    absent_counts = [s["absent"] for s in reversed(daily_summaries)]

    return render_template(
        "dashboard.html",
        summary=summary,
        chart_dates=dates,
        chart_present=present_counts,
        chart_late=late_counts,
        chart_absent=absent_counts,
    )
