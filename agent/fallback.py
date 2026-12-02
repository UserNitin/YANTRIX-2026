"""Deterministic SQL planner used when no LLM API key is configured."""

from __future__ import annotations

import re
from typing import Any


def plan_from_heuristics(question: str) -> dict[str, Any]:
    q = question.lower().strip()

    # Student lookup by id
    sid = re.search(r"\bu0\d{3}\b", q, re.I)
    if sid:
        student_id = sid.group(0).upper()
        if any(k in q for k in ("fee", "payment", "due", "outstanding")):
            return _plan(
                f"Fee status for {student_id}",
                f"""
                SELECT s.student_id, s.full_name, s.department, f.total_fees, f.amount_paid,
                       (f.total_fees - f.amount_paid) AS outstanding, f.due_date, f.payment_status
                FROM fee_payments f
                JOIN students s ON s.student_id = f.student_id
                WHERE s.student_id = '{student_id}'
                """,
                "table",
            )
        if any(k in q for k in ("attend", "absent")):
            return _plan(
                f"Attendance for {student_id}",
                f"""
                SELECT s.full_name, c.course_name,
                       a.classes_attended, a.total_classes,
                       ROUND(100.0 * a.classes_attended / a.total_classes, 1) AS attendance_pct
                FROM attendance a
                JOIN students s ON s.student_id = a.student_id
                JOIN courses c ON c.course_id = a.course_id
                WHERE s.student_id = '{student_id}'
                ORDER BY attendance_pct
                """,
                "bar",
                "course_name",
                "attendance_pct",
            )
        if any(k in q for k in ("mark", "score", "assess", "exam", "perform")):
            return _plan(
                f"Assessment scores for {student_id}",
                f"""
                SELECT s.full_name, c.course_name, a.internal_marks, a.exam_marks,
                       a.assignment_score,
                       ROUND(a.internal_marks + a.exam_marks + a.assignment_score, 1) AS total_score
                FROM assessments a
                JOIN students s ON s.student_id = a.student_id
                JOIN courses c ON c.course_id = a.course_id
                WHERE s.student_id = '{student_id}'
                ORDER BY total_score DESC
                """,
                "bar",
                "course_name",
                "total_score",
            )
        return _plan(
            f"Profile for {student_id}",
            f"""
            SELECT student_id, full_name, department, semester, email, admission_year
            FROM students WHERE student_id = '{student_id}'
            """,
            "table",
        )

    if any(k in q for k in ("department", "dept")) and any(
        k in q for k in ("count", "how many", "distribution", "breakdown", "students")
    ):
        return _plan(
            "Student count by department",
            """
            SELECT department, COUNT(*) AS student_count
            FROM students GROUP BY department ORDER BY student_count DESC
            """,
            "pie",
            "department",
            "student_count",
        )

    if "semester" in q and any(k in q for k in ("count", "how many", "distribution", "breakdown")):
        return _plan(
            "Student count by semester",
            """
            SELECT semester, COUNT(*) AS student_count
            FROM students GROUP BY semester ORDER BY semester
            """,
            "bar",
            "semester",
            "student_count",
        )

    if any(k in q for k in ("attendance", "attend")) and any(
        k in q for k in ("course", "average", "avg", "low", "below", "poor")
    ):
        if any(k in q for k in ("low", "below", "poor", "defaulter", "short")):
            return _plan(
                "Students with attendance below 50%",
                """
                SELECT s.student_id, s.full_name, c.course_name,
                       ROUND(100.0 * a.classes_attended / a.total_classes, 1) AS attendance_pct
                FROM attendance a
                JOIN students s ON s.student_id = a.student_id
                JOIN courses c ON c.course_id = a.course_id
                WHERE 100.0 * a.classes_attended / a.total_classes < 50
                ORDER BY attendance_pct ASC
                LIMIT 25
                """,
                "bar",
                "full_name",
                "attendance_pct",
            )
        return _plan(
            "Average attendance by course",
            """
            SELECT c.course_name,
                   ROUND(AVG(100.0 * a.classes_attended / a.total_classes), 1) AS avg_attendance
            FROM attendance a
            JOIN courses c ON c.course_id = a.course_id
            GROUP BY c.course_id, c.course_name
            ORDER BY avg_attendance
            """,
            "bar",
            "course_name",
            "avg_attendance",
        )

    if any(k in q for k in ("fee", "payment", "outstanding", "dues", "partial", "unpaid")):
        if any(k in q for k in ("outstanding", "due", "balance", "partial", "unpaid")):
            return _plan(
                "Students with outstanding fees",
                """
                SELECT s.student_id, s.full_name, s.department, f.total_fees, f.amount_paid,
                       ROUND(f.total_fees - f.amount_paid, 0) AS outstanding, f.payment_status
                FROM fee_payments f
                JOIN students s ON s.student_id = f.student_id
                WHERE f.payment_status = 'Partial'
                ORDER BY outstanding DESC
                LIMIT 30
                """,
                "bar",
                "full_name",
                "outstanding",
            )
        return _plan(
            "Fee payment status summary",
            """
            SELECT payment_status, COUNT(*) AS students,
                   ROUND(SUM(total_fees - amount_paid), 0) AS total_outstanding
            FROM fee_payments
            GROUP BY payment_status
            """,
            "pie",
            "payment_status",
            "students",
        )

    if any(k in q for k in ("top", "best", "highest", "performer", "rank")):
        return _plan(
            "Top performing students by average total score",
            """
            SELECT s.student_id, s.full_name, s.department,
                   ROUND(AVG(a.internal_marks + a.exam_marks + a.assignment_score), 1) AS avg_score
            FROM assessments a
            JOIN students s ON s.student_id = a.student_id
            GROUP BY s.student_id, s.full_name, s.department
            ORDER BY avg_score DESC
            LIMIT 15
            """,
            "bar",
            "full_name",
            "avg_score",
        )

    if any(k in q for k in ("faculty", "professor", "teacher", "course list", "catalog", "courses")):
        return _plan(
            "Course catalog with faculty",
            """
            SELECT course_id, course_name, faculty_name, department
            FROM courses ORDER BY department, course_id
            """,
            "table",
        )

    if "mca" in q and any(k in q for k in ("student", "how many", "count", "list")):
        if "list" in q or "name" in q:
            return _plan(
                "MCA students",
                """
                SELECT student_id, full_name, semester, email, admission_year
                FROM students WHERE department = 'MCA'
                ORDER BY semester, full_name LIMIT 50
                """,
                "table",
            )
        return _plan(
            "MCA student count",
            "SELECT COUNT(*) AS mca_students FROM students WHERE department = 'MCA'",
            "table",
        )

    if "bca" in q and any(k in q for k in ("student", "how many", "count", "list")):
        return _plan(
            "BCA student count by semester",
            """
            SELECT semester, COUNT(*) AS students
            FROM students WHERE department = 'BCA'
            GROUP BY semester ORDER BY semester
            """,
            "bar",
            "semester",
            "students",
        )

    if any(k in q for k in ("admission", "admitted", "intake", "year")):
        return _plan(
            "Admissions by year",
            """
            SELECT admission_year AS year, COUNT(*) AS admissions
            FROM students GROUP BY admission_year ORDER BY admission_year
            """,
            "line",
            "year",
            "admissions",
        )

    if any(k in q for k in ("mark", "score", "assess", "exam")) and "department" in q:
        return _plan(
            "Average assessment scores by department",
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
            """,
            "bar",
            "department",
            "avg_total",
        )

    if any(k in q for k in ("enroll", "registration")):
        return _plan(
            "Enrollments per course",
            """
            SELECT c.course_name, c.department, COUNT(*) AS enrollments
            FROM enrollments e
            JOIN courses c ON c.course_id = e.course_id
            GROUP BY c.course_id, c.course_name, c.department
            ORDER BY enrollments DESC
            """,
            "bar",
            "course_name",
            "enrollments",
        )

    # Default overview
    return _plan(
        "University overview metrics",
        """
        SELECT
          (SELECT COUNT(*) FROM students) AS total_students,
          (SELECT COUNT(*) FROM courses) AS total_courses,
          (SELECT COUNT(*) FROM enrollments) AS total_enrollments,
          (SELECT ROUND(AVG(100.0 * classes_attended / total_classes), 1) FROM attendance) AS avg_attendance_pct,
          (SELECT COUNT(*) FROM fee_payments WHERE payment_status = 'Paid') AS fees_fully_paid,
          (SELECT COUNT(*) FROM fee_payments WHERE payment_status = 'Partial') AS fees_partial
        """,
        "table",
    )


def _plan(
    intent: str,
    sql: str,
    chart: str,
    x: str | None = None,
    y: str | None = None,
) -> dict[str, Any]:
    return {
        "intent": intent,
        "sql": " ".join(sql.split()),
        "chart_type": chart,
        "chart_x": x,
        "chart_y": y,
        "needs_clarification": False,
        "clarification": None,
        "source": "heuristic",
    }
