import { runQuery, type Row } from "./db";

export async function overviewMetrics() {
  const [[students], [courses], [enrollments], [avgAtt], [paid], [partial], [outstanding]] =
    await Promise.all([
      runQuery("SELECT COUNT(*) AS n FROM students"),
      runQuery("SELECT COUNT(*) AS n FROM courses"),
      runQuery("SELECT COUNT(*) AS n FROM enrollments"),
      runQuery(
        "SELECT ROUND(AVG(100.0 * classes_attended / NULLIF(total_classes, 0)), 1) AS pct FROM attendance",
      ),
      runQuery("SELECT COUNT(*) AS n FROM fee_payments WHERE payment_status = 'Paid'"),
      runQuery("SELECT COUNT(*) AS n FROM fee_payments WHERE payment_status = 'Partial'"),
      runQuery(
        "SELECT ROUND(SUM(total_fees - amount_paid), 0) AS amt FROM fee_payments WHERE payment_status != 'Paid'",
      ),
    ]);

  return {
    students: Number(students.n),
    courses: Number(courses.n),
    enrollments: Number(enrollments.n),
    avg_attendance: Number(avgAtt.pct),
    fees_paid: Number(paid.n),
    fees_partial: Number(partial.n),
    outstanding_fees: Number(outstanding.amt ?? 0),
  };
}

export async function dashboardPayload() {
  const [
    metrics,
    byDepartment,
    bySemester,
    attendanceByCourse,
    assessmentByDepartment,
    feeStatus,
    admissionTrend,
    topPerformers,
    lowAttendance,
    courseCatalog,
  ] = await Promise.all([
    overviewMetrics(),
    runQuery(
      "SELECT department, COUNT(*) AS students FROM students GROUP BY department ORDER BY students DESC",
    ),
    runQuery(
      "SELECT semester, COUNT(*) AS students FROM students GROUP BY semester ORDER BY semester",
    ),
    runQuery(
      `SELECT c.course_name AS course,
              ROUND(AVG(100.0 * a.classes_attended / NULLIF(a.total_classes, 0)), 1) AS avg_attendance
       FROM attendance a
       JOIN courses c ON c.course_id = a.course_id
       GROUP BY c.course_id, c.course_name
       ORDER BY avg_attendance`,
    ),
    runQuery(
      `SELECT s.department,
              ROUND(AVG(a.internal_marks), 1) AS avg_internal,
              ROUND(AVG(a.exam_marks), 1) AS avg_exam,
              ROUND(AVG(a.assignment_score), 1) AS avg_assignment,
              ROUND(AVG(a.internal_marks + a.exam_marks + a.assignment_score), 1) AS avg_total
       FROM assessments a
       JOIN students s ON s.student_id = a.student_id
       GROUP BY s.department
       ORDER BY avg_total DESC`,
    ),
    runQuery(
      `SELECT payment_status AS status, COUNT(*) AS students,
              ROUND(SUM(total_fees - amount_paid), 0) AS outstanding
       FROM fee_payments GROUP BY payment_status`,
    ),
    runQuery(
      "SELECT admission_year AS year, COUNT(*) AS admissions FROM students GROUP BY admission_year ORDER BY admission_year",
    ),
    runQuery(
      `SELECT s.student_id, s.full_name, s.department,
              ROUND(AVG(a.internal_marks + a.exam_marks + a.assignment_score), 1) AS avg_score
       FROM assessments a
       JOIN students s ON s.student_id = a.student_id
       GROUP BY s.student_id, s.full_name, s.department
       ORDER BY avg_score DESC LIMIT 10`,
    ),
    runQuery(
      `SELECT s.student_id, s.full_name, c.course_name,
              ROUND(100.0 * att.classes_attended / NULLIF(att.total_classes, 0), 1) AS attendance_pct
       FROM attendance att
       JOIN students s ON s.student_id = att.student_id
       JOIN courses c ON c.course_id = att.course_id
       WHERE 100.0 * att.classes_attended / NULLIF(att.total_classes, 0) < 50
       ORDER BY attendance_pct ASC LIMIT 15`,
    ),
    runQuery(
      "SELECT course_id, course_name, faculty_name, department FROM courses ORDER BY department, course_id",
    ),
  ]);

  return {
    metrics,
    byDepartment,
    bySemester,
    attendanceByCourse,
    assessmentByDepartment,
    feeStatus,
    admissionTrend,
    topPerformers,
    lowAttendance,
    courseCatalog,
  } satisfies Record<string, Row[] | object>;
}
