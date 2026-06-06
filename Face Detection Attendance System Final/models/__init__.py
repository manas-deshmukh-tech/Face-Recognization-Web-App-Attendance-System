from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "warning"
csrf = CSRFProtect()

from .user import User
from .student import Student
from .face_encoding import FaceEncoding
from .schedule import Schedule
from .attendance import AttendanceRecord
from .audit_log import AuditLog
from .unknown_face import UnknownFaceLog
