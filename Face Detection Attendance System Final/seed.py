from app import create_app
from models import db
from models.user import User
from models.student import Student
from models.schedule import Schedule
from datetime import date, time

def seed():
    app = create_app()
    with app.app_context():
        db.create_all()

        if not User.query.filter_by(username="admin").first():
            admin = User(
                username="admin",
                email="admin@attendance.com",
                full_name="System Administrator",
                is_admin=True,
            )
            admin.set_password("admin123")
            db.session.add(admin)

        sample_students = [
            {"student_id": "STU-001", "full_name": "Alice Johnson", "email": "alice@example.com", "course": "Computer Science", "class_name": "CS-2024-A"},
            {"student_id": "STU-002", "full_name": "Bob Smith", "email": "bob@example.com", "course": "Computer Science", "class_name": "CS-2024-A"},
            {"student_id": "STU-003", "full_name": "Carol Williams", "email": "carol@example.com", "course": "Mathematics", "class_name": "MA-2024-B"},
            {"student_id": "STU-004", "full_name": "David Brown", "email": "david@example.com", "course": "Physics", "class_name": "PH-2024-A"},
            {"student_id": "STU-005", "full_name": "Eva Martinez", "email": "eva@example.com", "course": "Computer Science", "class_name": "CS-2024-A"},
        ]

        import json
        for s_data in sample_students:
            if not Student.query.filter_by(student_id=s_data["student_id"]).first():
                student = Student(**s_data)
                db.session.add(student)

        if not Schedule.query.first():
            schedule = Schedule(
                subject="Introduction to Programming",
                class_name="CS-2024-A",
                schedule_date=date.today(),
                start_time=time(9, 0),
                end_time=time(10, 30),
                description="Weekly lecture",
                created_by=1,
            )
            db.session.add(schedule)

        db.session.commit()
        print("Database seeded successfully!")
        print("Admin login: admin / admin123")
        print(f"Added {len(sample_students)} sample students")
        print("Added 1 sample schedule")

if __name__ == "__main__":
    seed()
