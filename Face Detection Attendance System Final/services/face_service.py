import json
import numpy as np
import face_recognition
from config import FACE_RECOGNITION_TOLERANCE


class FaceService:
    @staticmethod
    def recognize_face(encoding_to_check, all_known_encodings):
        if not all_known_encodings or not encoding_to_check:
            return None, 0.0

        encoding_array = np.array(encoding_to_check)
        if encoding_array.ndim != 1 or encoding_array.shape[0] != 128:
            return None, 0.0

        valid_encodings = []
        valid_items = []
        for item in all_known_encodings:
            enc = np.array(item["encoding"])
            if enc.ndim == 1 and enc.shape[0] == 128:
                valid_encodings.append(enc)
                valid_items.append(item)

        if not valid_encodings:
            return None, 0.0

        distances = face_recognition.face_distance(valid_encodings, encoding_array)

        if len(distances) == 0:
            return None, 0.0

        best_idx = int(np.argmin(distances))
        best_distance = float(distances[best_idx])

        if best_distance <= FACE_RECOGNITION_TOLERANCE:
            confidence = max(0, round((1 - best_distance / FACE_RECOGNITION_TOLERANCE) * 100, 2))
            return valid_items[best_idx], confidence

        return None, 0.0

    @staticmethod
    def get_all_known_encodings():
        from models.face_encoding import FaceEncoding
        from models.student import Student

        records = FaceEncoding.query.join(Student).filter(Student.is_active == True).all()
        result = []
        for rec in records:
            encoding_data = json.loads(rec.encoding_data) if isinstance(rec.encoding_data, str) else rec.encoding_data
            if not isinstance(encoding_data, list) or len(encoding_data) != 128:
                continue
            result.append({
                "student_id": rec.student.id,
                "student_name": rec.student.full_name,
                "student_student_id": rec.student.student_id,
                "encoding": encoding_data,
                "encoding_id": rec.id,
            })
        return result
