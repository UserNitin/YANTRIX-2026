"""Dashboard metrics and chart-ready aggregates from the live database."""

from __future__ import annotations

from db.connection import run_query, run_query_dicts


def overview_metrics() -> dict:
    students = run_query_dicts("SELECT COUNT(*) AS n FROM students")[0]["n"]
    courses = run_query_dicts("SELECT COUNT(*) AS n FROM courses")[0]["n"]
    enrollments = run_query_dicts("SELECT COUNT(*) AS n FROM enrollments")[0]["n"]
    avg_att = run_query_dicts(
        """
        SELECT ROUND(AVG(100.0 * classes_attended / NULLIF(total_classes, 0)), 1) AS pct
        FROM attendance
        """
    )[0]["pct"]
    paid = run_query_dicts(
        "SELECT COUNT(*) AS n FROM fee_payments WHERE payment_status = 'Paid'"
    )[0]["n"]
    partial = run_query_dicts(
        "SELECT COUNT(*) AS n FROM fee_payments WHERE payment_status = 'Partial'"
    )[0]["n"]
    outstanding = run_query_dicts(
        """
        SELECT ROUND(SUM(total_fees - amount_paid), 0) AS amt
        FROM fee_payments
        WHERE payment_status != 'Paid'
        """
    )[0]["amt"]
    return {
        "students": students,
        "courses": courses,
        "enrollments": enrollments,
        "avg_attendance": avg_att,
        "fees_paid": paid,
        "fees_partial": partial,
        "outstanding_fees": outstanding or 0,
    }


def students_by_department():
    return run_query(
        """
        SELECT department, COUNT(*) AS students
        FROM students
        GROUP BY department
        ORDER BY students DESC
        """
    )


def students_by_semester():
    return run_query(
        """
        SELECT semester, COUNT(*) AS students
        FROM students
        GROUP BY semester
        ORDER BY semester
        """
    )


def attendance_by_course():
    return run_query(
        """
        SELECT c.course_name AS course,
               ROUND(AVG(100.0 * a.classes_attended / NULLIF(a.total_classes, 0)), 1) AS avg_attendance
        FROM attendance a
        JOIN courses c ON c.course_id = a.course_id
        GROUP BY c.course_id, c.course_name
        ORDER BY avg_attendance
        """
    )


def assessment_by_department():
    return run_query(
        """
        SELECT s.department,
               ROUND(AVG(a.internal_marks), 1) AS avg_internal,
               ROUND(AVG(a.exam_marks), 1) AS avg_exam,
               ROUND(AVG(a.assignment_score), 1) AS avg_assignment,
               ROUND(AVG(a.internal_marks + a.exam_marks + a.assignment_score), 1) AS avg_total
        FROM assessments a
        JOIN students s ON s.student_id = a.student_id
        GROUP BY s.department
        ORDER BY avg_total DESC
        """
    )


def fee_status_breakdown():
    return run_query(
        """
        SELECT payment_status AS status, COUNT(*) AS students,
               ROUND(SUM(total_fees - amount_paid), 0) AS outstanding
        FROM fee_payments
        GROUP BY payment_status
        """
    )


def admission_trend():
    return run_query(
        """
        SELECT admission_year AS year, COUNT(*) AS admissions
        FROM students
        GROUP BY admission_year
        ORDER BY admission_year
        """
    )


def top_performers(limit: int = 10):
    return run_query(
        f"""
        SELECT s.student_id, s.full_name, s.department,
               ROUND(AVG(a.internal_marks + a.exam_marks + a.assignment_score), 1) AS avg_score
        FROM assessments a
        JOIN students s ON s.student_id = a.student_id
        GROUP BY s.student_id, s.full_name, s.department
        ORDER BY avg_score DESC
        LIMIT {int(limit)}
        """
    )


def low_attendance(threshold: float = 50.0, limit: int = 15):
    return run_query(
        f"""
        SELECT s.student_id, s.full_name, c.course_name,
               ROUND(100.0 * att.classes_attended / NULLIF(att.total_classes, 0), 1) AS attendance_pct
        FROM attendance att
        JOIN students s ON s.student_id = att.student_id
        JOIN courses c ON c.course_id = att.course_id
        WHERE 100.0 * att.classes_attended / NULLIF(att.total_classes, 0) < {float(threshold)}
        ORDER BY attendance_pct ASC
        LIMIT {int(limit)}
        """
    )


def course_catalog():
    return run_query(
        """
        SELECT course_id, course_name, faculty_name, department
        FROM courses
        ORDER BY department, course_id
        """
    )
