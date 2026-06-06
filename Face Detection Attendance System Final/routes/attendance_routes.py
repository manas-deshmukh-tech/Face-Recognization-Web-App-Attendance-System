import json
import cv2
import numpy as np
import base64
import face_recognition
from datetime import datetime, date
from flask import Blueprint, render_template, request, jsonify, Response
from flask_login import login_required, current_user
from models import db, csrf
from models.attendance import AttendanceRecord
from models.student import Student
from models.schedule import Schedule
from models.unknown_face import UnknownFaceLog
from services.face_service import FaceService
from services.attendance_service import AttendanceService

attendance_bp = Blueprint("attendance", __name__, url_prefix="/attendance")


@attendance_bp.route("/live")
@login_required
def live():
    schedules = Schedule.query.filter(
        Schedule.schedule_date == date.today()
    ).order_by(Schedule.start_time).all()
    return render_template("attendance/live.html", schedules=schedules)


@attendance_bp.route("/api/recognize", methods=["POST"])
@login_required
@csrf.exempt
def api_recognize():
    data = request.get_json()
    image_data = data.get("image", "")
    schedule_id = data.get("schedule_id")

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
            return jsonify({
                "success": True,
                "faces_detected": 0,
                "results": [],
            })

        face_encodings = face_recognition.face_encodings(rgb, face_locations)

        known_encodings = FaceService.get_all_known_encodings()
        results = []

        for i, (encoding, loc) in enumerate(zip(face_encodings, face_locations)):
            match, confidence = FaceService.recognize_face(encoding.tolist(), known_encodings)

            if match:
                student = Student.query.get(match["student_id"])
                if not student or not student.is_active:
                    results.append({
                        "recognized": False,
                        "name": "Unknown",
                        "student_id": None,
                        "confidence": 0,
                        "location": loc,
                    })
                    continue

                record, is_new = AttendanceService.mark_attendance(
                    student_id=student.id,
                    schedule_id=schedule_id if schedule_id else None,
                    confidence=confidence,
                )

                results.append({
                    "recognized": True,
                    "name": student.full_name,
                    "student_id": student.student_id,
                    "confidence": confidence,
                    "status": record.status,
                    "is_new": is_new,
                    "location": loc,
                    "check_in_time": record.check_in_time.strftime("%H:%M:%S") if record.check_in_time else None,
                })
            else:
                unknown_log = UnknownFaceLog(
                    detected_at=datetime.utcnow(),
                )
                db.session.add(unknown_log)
                db.session.commit()

                results.append({
                    "recognized": False,
                    "name": "Unknown",
                    "student_id": None,
                    "confidence": 0,
                    "location": loc,
                })

        return jsonify({
            "success": True,
            "faces_detected": len(results),
            "results": results,
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@attendance_bp.route("/records")
@login_required
def records():
    date_str = request.args.get("date", "")
    if date_str:
        try:
            filter_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            filter_date = date.today()
    else:
        filter_date = date.today()

    records = AttendanceRecord.query.filter_by(date=filter_date).order_by(
        AttendanceRecord.check_in_time.desc()
    ).all()

    return render_template("attendance/records.html", records=records, filter_date=filter_date)


@attendance_bp.route("/api/checkout/<int:student_id>", methods=["POST"])
@login_required
@csrf.exempt
def api_checkout(student_id):
    data = request.get_json()
    schedule_id = data.get("schedule_id")
    record = AttendanceService.mark_checkout(student_id, schedule_id)

    if not record:
        return jsonify({"success": False, "error": "No check-in record found"}), 404

    return jsonify({
        "success": True,
        "check_out_time": record.check_out_time.strftime("%H:%M:%S"),
        "departure_status": record.departure_status,
    })
