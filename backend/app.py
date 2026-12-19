
import os
from dotenv import load_dotenv
load_dotenv()
DB_HOST=os.getenv("DB_HOST")
DB_USER=os.getenv("DB_USER")
DB_PASSWORD=os.getenv("DB_PASSWORD")
DB_NAME=os.getenv("DB_NAME")
import mysql.connector
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename


# --------------------------------------------------
# ENVIRONMENT CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / ".env", override=True)

DB_PASSWORD = os.getenv("DB_PASSWORD")

app = Flask(__name__)

CORS(app, resources={
    r"/*": {
        "origins": ["http://127.0.0.1:5500"]
    }
})


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_db_connection():
    if not DB_PASSWORD:
        raise ValueError("DB_PASSWORD not found in .env file")

    return mysql.connector.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME
    )


def close_db(cursor, connection):
    if cursor:
        try:
            cursor.close()
        except mysql.connector.Error:
            pass

    if connection:
        try:
            if connection.is_connected():
                connection.close()
        except mysql.connector.Error:
            pass


# --------------------------------------------------
# HOME ROUTE
# --------------------------------------------------

@app.route("/")
def home():
    return "Campus Help Desk Backend is Running!"


# --------------------------------------------------
# SERVE COMPLAINT IMAGES
# --------------------------------------------------

@app.route("/uploads/<path:filename>", methods=["GET"])
def serve_complaint_image(filename):

    upload_folder = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "uploads"
    )

    return send_from_directory(upload_folder, filename)


# --------------------------------------------------
# TEST DATABASE CONNECTION
# --------------------------------------------------

@app.route("/test-db", methods=["GET"])
def test_db():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("SELECT 1")

        return jsonify({
            "message": "MySQL Database Connected Successfully!"
        }), 200

    except mysql.connector.Error as err:
        return jsonify({
            "message": str(err)
        }), 500

    finally:
        close_db(cursor, connection)


# --------------------------------------------------
# STUDENT REGISTRATION
# --------------------------------------------------

@app.route("/register", methods=["POST"])
def register():

    data = request.get_json(silent=True) or {}

    name = data.get("fullname", "").strip()
    usn = data.get("usn", "").strip()
    email = data.get("email", "").strip().lower()
    phone = data.get("phone", "").strip()
    password = data.get("password", "")

    if not all([name, usn, email, phone, password]):
        return jsonify({
            "message": "Please fill in all required fields."
        }), 400

    if not isinstance(password, str) or len(password) < 6:
        return jsonify({
            "message": "Password must contain at least 6 characters."
        }), 400

    hashed_password = generate_password_hash(password)

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        sql = """
            INSERT INTO users
            (name, usn, email, phone, password)
            VALUES (%s, %s, %s, %s, %s)
        """

        values = (
            name,
            usn,
            email,
            phone,
            hashed_password
        )

        cursor.execute(sql, values)
        connection.commit()

        return jsonify({
            "message": "Registration successful!"
        }), 201

    except mysql.connector.Error as err:

        if connection:
            connection.rollback()

        return jsonify({
            "message": str(err)
        }), 400

    finally:
        close_db(cursor, connection)


# --------------------------------------------------
# USER LOGIN
# --------------------------------------------------

@app.route("/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    role = data.get("role", "").strip().lower()

    if not email or not password or not role:
        return jsonify({
            "message": "Please enter email, password and role."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        sql = """
            SELECT user_id, name, email, password, role
            FROM users
            WHERE LOWER(TRIM(email)) = %s
            AND LOWER(TRIM(role)) = %s
        """

        cursor.execute(sql, (email, role))
        user = cursor.fetchone()

        if user and check_password_hash(user["password"], password):

            return jsonify({
                "message": "Login successful!",
                "role": user["role"],
                "name": user["name"],
                "user_id": user["user_id"]
            }), 200

        return jsonify({
            "message": "Invalid email, password or role."
        }), 401

    except mysql.connector.Error as err:
        return jsonify({
            "message": str(err)
        }), 500

    finally:
        close_db(cursor, connection)


# --------------------------------------------------
# STUDENT SUBMIT COMPLAINT
# --------------------------------------------------

@app.route("/complaints", methods=["POST"])
def add_complaint():

    data = request.form

    user_id = data.get("user_id", "").strip()
    title = data.get("title", "").strip()
    category = data.get("category", "").strip()
    priority = data.get("priority", "").strip()
    location = data.get("location", "").strip()
    description = data.get("description", "").strip()
    attachment = request.files.get("attachment")

    if not all([user_id, title, category, priority, location, description]):
        return jsonify({
            "message": "Please fill in all required fields."
        }), 400

    allowed_extensions = {"png", "jpg", "jpeg", "gif", "webp"}

    filename = None
    extension = None

    if attachment and attachment.filename:

        filename = secure_filename(attachment.filename)

        if not filename or "." not in filename:
            return jsonify({
                "message": "Please upload a valid image file."
            }), 400

        extension = filename.rsplit(".", 1)[1].lower()

        if extension not in allowed_extensions:
            return jsonify({
                "message": "Only PNG, JPG, JPEG, GIF, and WEBP images are allowed."
            }), 400

        # Maximum image size: 5 MB
        attachment.seek(0, os.SEEK_END)
        file_size = attachment.tell()
        attachment.seek(0)

        if file_size > 5 * 1024 * 1024:
            return jsonify({
                "message": "Image must be smaller than 5 MB."
            }), 400

    connection = None
    cursor = None
    saved_image_path = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        sql = """
            INSERT INTO complaints
            (user_id, title, category, priority,
             location, description, status, image_path)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            user_id,
            title,
            category,
            priority,
            location,
            description,
            "Pending",
            None
        )

        cursor.execute(sql, values)

        complaint_id = cursor.lastrowid

        if attachment and attachment.filename:

            unique_filename = f"complaint_{complaint_id}.{extension}"

            upload_folder = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "uploads"
            )

            os.makedirs(upload_folder, exist_ok=True)

            saved_image_path = os.path.join(
                upload_folder,
                unique_filename
            )

            attachment.save(saved_image_path)

            relative_image_path = f"uploads/{unique_filename}"

            cursor.execute(
                """
                UPDATE complaints
                SET image_path = %s
                WHERE complaint_id = %s
                """,
                (relative_image_path, complaint_id)
            )

        connection.commit()

        return jsonify({
            "message": "Complaint submitted successfully!",
            "complaint_id": complaint_id
        }), 201

    except Exception as err:

        if connection:
            connection.rollback()

        if saved_image_path and os.path.exists(saved_image_path):
            try:
                os.remove(saved_image_path)
            except OSError:
                pass

        print("Complaint submission error:", err)

        return jsonify({
            "message": "Unable to submit complaint. Please try again."
        }), 500

    finally:
        close_db(cursor, connection)


# --------------------------------------------------
# STUDENT VIEW MY COMPLAINTS
# --------------------------------------------------

@app.route("/my-complaints/<int:user_id>", methods=["GET"])
def get_my_complaints(user_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        sql = """
            SELECT
                complaint_id,
                title,
                category,
                priority,
                location,
                description,
                status,
                created_at
            FROM complaints
            WHERE user_id = %s
            ORDER BY created_at DESC
        """

        cursor.execute(sql, (user_id,))
        complaints = cursor.fetchall()

        return jsonify(complaints), 200

    except mysql.connector.Error as err:
        return jsonify({
            "message": str(err)
        }), 500

    finally:
        close_db(cursor, connection)


# --------------------------------------------------
# STUDENT VIEW COMPLAINT DETAILS
# --------------------------------------------------

@app.route(
    "/complaint-details/<int:complaint_id>/<int:user_id>",
    methods=["GET"]
)
def get_complaint_details(complaint_id, user_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        sql = """
            SELECT
                complaint_id,
                title,
                category,
                priority,
                location,
                description,
                status,
                created_at
            FROM complaints
            WHERE complaint_id = %s
            AND user_id = %s
        """

        cursor.execute(sql, (complaint_id, user_id))
        complaint = cursor.fetchone()

        if complaint:
            return jsonify(complaint), 200

        return jsonify({
            "message": "Complaint not found."
        }), 404

    except mysql.connector.Error as err:
        return jsonify({
            "message": str(err)
        }), 500

    finally:
        close_db(cursor, connection)


# --------------------------------------------------
# STUDENT DASHBOARD STATISTICS
# --------------------------------------------------

@app.route("/dashboard/<int:user_id>", methods=["GET"])
def get_dashboard(user_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        sql = """
            SELECT
                COUNT(*) AS total_complaints,

                COALESCE(SUM(
                    CASE
                        WHEN LOWER(TRIM(status)) = 'pending'
                        THEN 1 ELSE 0
                    END
                ), 0) AS pending_complaints,

                COALESCE(SUM(
                    CASE
                        WHEN LOWER(TRIM(status)) = 'in progress'
                        THEN 1 ELSE 0
                    END
                ), 0) AS in_progress_complaints,

                COALESCE(SUM(
                    CASE
                        WHEN LOWER(TRIM(status)) = 'resolved'
                        THEN 1 ELSE 0
                    END
                ), 0) AS resolved_complaints

            FROM complaints
            WHERE user_id = %s
        """

        cursor.execute(sql, (user_id,))
        result = cursor.fetchone()

        return jsonify(result), 200

    except mysql.connector.Error as err:
        return jsonify({
            "message": str(err)
        }), 500

    finally:
        close_db(cursor, connection)


# --------------------------------------------------
# STUDENT RECENT COMPLAINTS
# --------------------------------------------------

@app.route("/recent-complaints/<int:user_id>", methods=["GET"])
def get_recent_complaints(user_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        sql = """
            SELECT
                complaint_id,
                title,
                category,
                created_at,
                status
            FROM complaints
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 3
        """

        cursor.execute(sql, (user_id,))
        complaints = cursor.fetchall()

        return jsonify(complaints), 200

    except mysql.connector.Error as err:
        return jsonify({
            "message": str(err)
        }), 500

    finally:
        close_db(cursor, connection)


# ==================================================
# ADMIN DASHBOARD
# ==================================================


# --------------------------------------------------
# ADMIN DASHBOARD STATISTICS
# --------------------------------------------------

@app.route("/admin/dashboard/<int:admin_id>", methods=["GET"])
def admin_dashboard(admin_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT role
            FROM users
            WHERE user_id = %s
            """,
            (admin_id,)
        )

        admin = cursor.fetchone()

        if not admin or (admin["role"] or "").strip().lower() != "admin":
            return jsonify({
                "message": "Unauthorized access"
            }), 403

        sql = """
            SELECT
                COUNT(*) AS total_complaints,

                COALESCE(SUM(
                    CASE
                        WHEN LOWER(TRIM(status)) = 'pending'
                        THEN 1 ELSE 0
                    END
                ), 0) AS pending_complaints,

                COALESCE(SUM(
                    CASE
                        WHEN LOWER(TRIM(status)) = 'in progress'
                        THEN 1 ELSE 0
                    END
                ), 0) AS in_progress_complaints,

                COALESCE(SUM(
                    CASE
                        WHEN LOWER(TRIM(status)) = 'resolved'
                        THEN 1 ELSE 0
                    END
                ), 0) AS resolved_complaints

            FROM complaints
        """

        cursor.execute(sql)
        result = cursor.fetchone()

        return jsonify(result), 200

    except mysql.connector.Error as err:
        return jsonify({
            "message": str(err)
        }), 500

    finally:
        close_db(cursor, connection)


# --------------------------------------------------
# ADMIN VIEW ALL COMPLAINTS
# --------------------------------------------------

@app.route("/admin/complaints/<int:admin_id>", methods=["GET"])
def admin_get_all_complaints(admin_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT role
            FROM users
            WHERE user_id = %s
            """,
            (admin_id,)
        )

        admin = cursor.fetchone()

        if not admin or (admin["role"] or "").strip().lower() != "admin":
            return jsonify({
                "message": "Unauthorized access"
            }), 403

        sql = """
            SELECT
                c.complaint_id,
                c.user_id,
                u.name AS student_name,
                c.title,
                c.category,
                c.priority,
                c.location,
                c.description,
                c.status,
                c.image_path,
                c.created_at

            FROM complaints c

            LEFT JOIN users u
            ON c.user_id = u.user_id

            ORDER BY c.created_at DESC
        """

        cursor.execute(sql)
        complaints = cursor.fetchall()

        return jsonify(complaints), 200

    except mysql.connector.Error as err:

        print("Admin complaints error:", err)

        return jsonify({
            "message": str(err)
        }), 500

    finally:
        close_db(cursor, connection)


# --------------------------------------------------
# ADMIN UPDATE COMPLAINT STATUS
# --------------------------------------------------

@app.route(
    "/admin/update-status/<int:admin_id>/<int:complaint_id>",
    methods=["PUT"]
)
def update_complaint_status(admin_id, complaint_id):

    data = request.get_json(silent=True) or {}

    new_status = data.get("status", "")

    if not isinstance(new_status, str):
        return jsonify({
            "message": "Invalid complaint status."
        }), 400

    new_status = new_status.strip()

    allowed_statuses = [
        "Pending",
        "In Progress",
        "Resolved"
    ]

    if new_status not in allowed_statuses:
        return jsonify({
            "message": "Invalid complaint status."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT role
            FROM users
            WHERE user_id = %s
            """,
            (admin_id,)
        )

        admin = cursor.fetchone()

        if not admin or (admin["role"] or "").strip().lower() != "admin":
            return jsonify({
                "message": "Unauthorized access"
            }), 403

        cursor.execute(
            """
            SELECT complaint_id
            FROM complaints
            WHERE complaint_id = %s
            """,
            (complaint_id,)
        )

        complaint = cursor.fetchone()

        if not complaint:
            return jsonify({
                "message": "Complaint not found."
            }), 404

        cursor.execute(
            """
            UPDATE complaints
            SET status = %s
            WHERE complaint_id = %s
            """,
            (new_status, complaint_id)
        )
        cursor.execute(
            """
            INSERT INTO updates (complaint_id, status, remarks)
            VALUES (%s, %s, %s)
            """,
            (complaint_id, new_status, "Status updated by admin")
        )

        connection.commit()

        return jsonify({
            "message": "Complaint status updated successfully!",
            "status": new_status
        }), 200

    except mysql.connector.Error as err:

        if connection:
            connection.rollback()

        return jsonify({
            "message": str(err)
        }), 500

    finally:
        close_db(cursor, connection)


# --------------------------------------------------
# RUN FLASK SERVER
# --------------------------------------------------

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
