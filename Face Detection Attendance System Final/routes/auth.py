from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from models.user import User
from models import db
from services.attendance_service import AttendanceService

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Please enter username and password.", "warning")
            return render_template("login.html")

        user = User.query.filter_by(username=username).first()

        if not user or not user.check_password(password):
            flash("Invalid username or password.", "danger")
            return render_template("login.html")

        if not user.is_active:
            flash("Account is deactivated.", "danger")
            return render_template("login.html")

        login_user(user, remember=True)
        AttendanceService.log_audit(
            user_id=user.id,
            student_id=None,
            action="LOGIN",
            details="Admin logged in",
            ip_address=request.remote_addr,
        )

        next_page = request.args.get("next")
        flash(f"Welcome back, {user.full_name}!", "success")
        return redirect(next_page or url_for("dashboard.index"))

    return render_template("login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    AttendanceService.log_audit(
        user_id=current_user.id,
        student_id=None,
        action="LOGOUT",
        details="Admin logged out",
        ip_address=request.remote_addr,
    )
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
