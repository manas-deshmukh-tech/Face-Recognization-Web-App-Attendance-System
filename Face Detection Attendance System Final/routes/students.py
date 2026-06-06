import os
import json
import csv
import io
import cv2
import numpy as np
import base64
import face_recognition
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from models import db, csrf
from models.student import Student
from models.face_encoding import FaceEncoding
from models.attendance import AttendanceRecord
from services.face_service import FaceService
from services.attendance_service import AttendanceService
from config import UPLOAD_FOLDER

students_bp = Blueprint("students", __name__, url_prefix="/students")


@students_bp.route("/")
@login_required
def list_students():
    students = Student.query.filter_by(is_active=True).order_by(Student.full_name).all()
    return render_template("students/list.html", students=students)


@students_bp.route("/register", methods=["GET", "POST"])
@login_required
def register():
    if request.method == "POST":
        student_id = request.form.get("student_id", "").strip()
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        course = request.form.get("course", "").strip()
        class_name = request.form.get("class_name", "").strip()
        phone = request.form.get("phone", "").strip()

        errors = []
        if not student_id:
            errors.append("Student ID is required")
        if not full_name:
            errors.append("Full name is required")
        if not email:
            errors.append("Email is required")
        if not course:
            errors.append("Course is required")

        if Student.query.filter_by(student_id=student_id).first():
            errors.append("Student ID already exists")
        if Student.query.filter_by(email=email).first():
            errors.append("Email already exists")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("students/register.html")

        student = Student(
            student_id=student_id,
            full_name=full_name,
            email=email,
            course=course,
            class_name=class_name,
            phone=phone,
        )
        db.session.add(student)
        db.session.commit()

        AttendanceService.log_audit(
            user_id=current_user.id,
            student_id=student.id,
            action="STUDENT_REGISTERED",
            details=f"Registered {full_name} ({student_id})",
            ip_address=request.remote_addr,
        )

        flash(f"Student {full_name} registered successfully! Now capture face images.", "success")
        return redirect(url_for("students.capture_faces", student_id_param=student.id))

    return render_template("students/register.html")


@students_bp.route("/capture-faces/<int:student_id_param>", methods=["GET", "POST"])
@login_required
def capture_faces(student_id_param):
    student = Student.query.get_or_404(student_id_param)

    if request.method == "POST":
        encodings_data = request.form.get("encodings", "")
        if not encodings_data:
            flash("No face data received. Please capture images.", "danger")
            return render_template("students/capture_faces.html", student=student)

        try:
            encodings_list = json.loads(encodings_data)
        except json.JSONDecodeError:
            flash("Invalid encoding data.", "danger")
            return render_template("students/capture_faces.html", student=student)

        added = 0
        for i, enc_data in enumerate(encodings_list):
            enc = enc_data.get("encoding", [])
            if not isinstance(enc, list) or len(enc) != 128:
                flash(f"Capture {i+1}: Invalid encoding (length {len(enc) if isinstance(enc, list) else 'N/A'}, expected 128). Re-register face.", "warning")
                continue
            encoding_obj = FaceEncoding(
                student_id=student.id,
                encoding_data=json.dumps([float(v) for v in enc]),
                image_path=enc_data.get("image_path", ""),
                confidence=enc_data.get("confidence"),
            )
            db.session.add(encoding_obj)
            added += 1

        if added == 0:
            flash("No valid face encodings to save. Please re-capture.", "danger")
            return render_template("students/capture_faces.html", student=student)

        student.face_images_count = added
        db.session.commit()

        AttendanceService.log_audit(
            user_id=current_user.id,
            student_id=student.id,
            action="FACE_ENCODINGS_SAVED",
            details=f"Saved {len(encodings_list)} face encodings",
            ip_address=request.remote_addr,
        )

        flash(f"Successfully saved {len(encodings_list)} face encodings!", "success")
        return redirect(url_for("students.list_students"))

    return render_template("students/capture_faces.html", student=student)


@students_bp.route("/edit/<int:student_id_param>", methods=["GET", "POST"])
@login_required
def edit(student_id_param):
    student = Student.query.get_or_404(student_id_param)

    if request.method == "POST":
        student.full_name = request.form.get("full_name", student.full_name).strip()
        student.email = request.form.get("email", student.email).strip()
        student.course = request.form.get("course", student.course).strip()
        student.class_name = request.form.get("class_name", "").strip()
        student.phone = request.form.get("phone", "").strip()

        db.session.commit()

        AttendanceService.log_audit(
            user_id=current_user.id,
            student_id=student.id,
            action="STUDENT_UPDATED",
            details=f"Updated {student.full_name}",
            ip_address=request.remote_addr,
        )

        flash("Student updated successfully!", "success")
        return redirect(url_for("students.list_students"))

    return render_template("students/edit.html", student=student)


@students_bp.route("/delete/<int:student_id_param>")
@login_required
def delete(student_id_param):
    student = Student.query.get_or_404(student_id_param)
    name = student.full_name

    student.is_active = False
    db.session.commit()

    AttendanceService.log_audit(
        user_id=current_user.id,
        student_id=student.id,
        action="STUDENT_DELETED",
        details=f"Deleted {name}",
        ip_address=request.remote_addr,
    )

    flash(f"Student {name} has been deactivated.", "success")
    return redirect(url_for("students.list_students"))


@students_bp.route("/re-register-faces/<int:student_id_param>")
@login_required
def re_register_faces(student_id_param):
    student = Student.query.get_or_404(student_id_param)

    FaceEncoding.query.filter_by(student_id=student.id).delete()
    student.face_images_count = 0
    db.session.commit()

    flash("Face data cleared. Please re-capture face images.", "info")
    return redirect(url_for("students.capture_faces", student_id_param=student.id))


@students_bp.route("/api/extract-encoding", methods=["POST"])
@login_required
@csrf.exempt
def api_extract_encoding():
    data = request.get_json()
    image_data = data.get("image", "")

    if not image_data:
        return jsonify({"success": False, "error": "No image data"}), 400

    try:
        header, encoded = image_data.split(",", 1)
        img_bytes = base64.b64decode(encoded)
        nparr = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if frame is None:
            return jsonify({"success": False, "error": "Invalid image"}), 400

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb)

        if not face_locations:
            return jsonify({"success": False, "error": "No face detected. Ensure good lighting."}), 400

        if len(face_locations) > 1:
            return jsonify({"success": False, "error": "Multiple faces detected. Only one person."}), 400

        encodings = face_recognition.face_encodings(rgb, face_locations)

        if not encodings or len(encodings) == 0:
            return jsonify({"success": False, "error": "Could not extract face encoding"}), 400

        encoding_list = encodings[0].tolist()

        if len(encoding_list) != 128:
            return jsonify({"success": False, "error": f"Invalid encoding length: {len(encoding_list)}"}), 400

        encoding_list = [float(v) for v in encoding_list]

        return jsonify({
            "success": True,
            "encoding": encoding_list,
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@students_bp.route("/<int:student_id_param>/attendance")
@login_required
def attendance_log(student_id_param):
    student = Student.query.get_or_404(student_id_param)
    page = request.args.get("page", 1, type=int)
    records = AttendanceRecord.query.filter_by(
        student_id=student.id
    ).order_by(
        AttendanceRecord.date.desc(),
        AttendanceRecord.check_in_time.desc()
    ).paginate(page=page, per_page=25, error_out=False)
    return render_template("students/attendance_log.html", student=student, records=records)


@students_bp.route("/bulk-import", methods=["GET", "POST"])
@login_required
def bulk_import():
    if request.method == "POST":
        if "csv_file" not in request.files:
            flash("No file uploaded.", "danger")
            return render_template("students/bulk_import.html")

        file = request.files["csv_file"]
        if file.filename == "":
            flash("No file selected.", "danger")
            return render_template("students/bulk_import.html")

        if not file.filename.endswith(".csv"):
            flash("Please upload a CSV file.", "danger")
            return render_template("students/bulk_import.html")

        stream = io.StringIO(file.stream.read().decode("utf-8-sig"))
        reader = csv.DictReader(stream)

        imported = 0
        errors = []

        for row_num, row in enumerate(reader, start=2):
            student_id = row.get("Student ID", "").strip()
            full_name = row.get("Full Name", "").strip()
            email = row.get("Email", "").strip()
            course = row.get("Course", "").strip()

            if not student_id or not full_name or not email or not course:
                errors.append(f"Row {row_num}: Missing required fields")
                continue

            if Student.query.filter_by(student_id=student_id).first():
                errors.append(f"Row {row_num}: Student ID '{student_id}' already exists")
                continue

            if Student.query.filter_by(email=email).first():
                errors.append(f"Row {row_num}: Email '{email}' already exists")
                continue

            student = Student(
                student_id=student_id,
                full_name=full_name,
                email=email,
                course=course,
                class_name=row.get("Class", "").strip(),
                phone=row.get("Phone", "").strip(),
            )
            db.session.add(student)
            imported += 1

        db.session.commit()

        AttendanceService.log_audit(
            user_id=current_user.id,
            student_id=None,
            action="BULK_IMPORT",
            details=f"Imported {imported} students, {len(errors)} errors",
            ip_address=request.remote_addr,
        )

        flash(f"Successfully imported {imported} students.", "success")
        if errors:
            for e in errors:
                flash(e, "warning")

        return redirect(url_for("students.list_students"))

    return render_template("students/bulk_import.html")
