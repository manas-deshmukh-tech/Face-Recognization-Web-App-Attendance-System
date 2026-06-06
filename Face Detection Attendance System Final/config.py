import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

_secret = os.environ.get("SECRET_KEY")
if _secret is None:
    import warnings
    warnings.warn("SECRET_KEY not set in environment. Using insecure default. Set SECRET_KEY in production.")
    _secret = "face-attendance-secret-key-change-in-production"
SECRET_KEY = _secret
SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE_DIR, "database", "attendance.db")
SQLALCHEMY_TRACK_MODIFICATIONS = False

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads", "faces")
KNOWN_FACES_DIR = os.path.join(BASE_DIR, "known_faces")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}

FACE_RECOGNITION_TOLERANCE = 0.50
MAX_IMAGES_PER_STUDENT = 10

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "False").lower() == "true"
PERMANENT_SESSION_LIFETIME = 3600
