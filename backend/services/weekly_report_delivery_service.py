from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from uuid import uuid4

from flask import current_app
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from extensions import db
from services.email_service import EmailDeliveryError, send_email
from services.parent_report_token_service import (
    create_parent_unsubscribe_token,
)
from services.weekly_report_ai_service import (
    WeeklyReportGenerationError,
    generate_weekly_report,
)
from services.weekly_report_data_service import collect_weekly_report_data
from html import escape

def build_report_html(
    *,
    student_name,
    period_start,
    period_end,
    source,
    report_text,
    unsubscribe_link,
    is_demo,
):
    def safe(value):
        return escape(str(value), quote=True)

    def table(headers, rows):
        heading = "".join(
            '<th align="left" style="padding:12px;'
            'background:#eef2ff;color:#334155;'
            f'font-size:13px;">{safe(header)}</th>'
            for header in headers
        )

        content = "".join(
            "<tr>"
            + "".join(
                '<td style="padding:12px;border-bottom:1px solid #e2e8f0;'
                f'font-size:14px;color:#334155;">{safe(cell)}</td>'
                for cell in row
            )
            + "</tr>"
            for row in rows
        )

        return (
            '<table width="100%" cellpadding="0" cellspacing="0" '
            'style="border-collapse:collapse;">'
            f"<thead><tr>{heading}</tr></thead>"
            f"<tbody>{content}</tbody></table>"
        )

    quiz = source["quiz_activity"]
    assignments = source["learning_assignments"]
    percentage = quiz["overall_percentage"]

    quiz_rows = [
        ("Completed quiz attempts", quiz["completed_attempts"]),
        ("Topics practised", quiz["topics_practised"]),
        (
            "Correct answers",
            f'{quiz["correct_answers"]}/{quiz["total_questions"]}',
        ),
        (
            "Overall accuracy",
            f"{percentage}%" if percentage is not None else "Not available",
        ),
    ]

    weak_rows = [
        (
            item["title"],
            f'{item["latest_score"]}/{item["total_questions"]}',
            f'{item["latest_percentage"]}%',
        )
        for item in source["weak_topics"]
    ]

    weak_content = (
        table(("Topic", "Latest score", "Accuracy"), weak_rows)
        if weak_rows
        else '<p style="color:#475569;">No weak topics recorded.</p>'
    )

    assignment_rows = [
        ("Written submissions", assignments["written_submissions"]),
        ("Practical submissions", assignments["practical_submissions"]),
        ("Teacher reviews received", assignments["teacher_reviews_received"]),
        ("Tasks due this period", assignments["tasks_due_this_period"]),
    ]

    reviewed_rows = [
        (
            item["title"],
            f'{item["obtained_marks"]}/{item["total_marks"]}',
        )
        for item in assignments["reviewed_results"]
    ]

    reviewed_content = (
        table(("Reviewed assignment", "Teacher-awarded marks"), reviewed_rows)
        if reviewed_rows
        else '<p style="color:#475569;">No teacher-reviewed results '
        "recorded during this period.</p>"
    )

    due_rows = [
        (item["title"], item["task_type"])
        for item in assignments["due_tasks_without_submission"]
    ]

    due_content = (
        '<h3 style="font-size:15px;color:#92400e;">'
        "Due tasks without a submission</h3>"
        + table(("Task", "Type"), due_rows)
        if due_rows
        else ""
    )

    paragraphs = "".join(
        '<p style="margin:0 0 14px;line-height:1.75;color:#475569;">'
        + safe(paragraph).replace("\n", "<br>")
        + "</p>"
        for paragraph in report_text.split("\n\n")
        if paragraph.strip()
    )

    demo_notice = (
        '<div style="padding:12px;background:#fff7ed;color:#9a3412;'
        'border:1px solid #fed7aa;border-radius:8px;font-size:13px;">'
        "<strong>TEST MODE</strong> — delivery every 5 minutes. "
        "Each report still covers the last 7 days.</div>"
        if is_demo
        else ""
    )

    return f"""\
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Weekly Progress Report</title>
</head>
<body style="margin:0;padding:0;background:#f1f5f9;
font-family:Arial,Helvetica,sans-serif;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0">
<tr><td align="center" style="padding:24px 12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"
style="max-width:640px;background:#ffffff;border:1px solid #e2e8f0;
border-radius:14px;">

<tr><td style="padding:28px 24px;background:#1e3a8a;color:#ffffff;
border-radius:14px 14px 0 0;">
<p style="margin:0 0 10px;font-size:12px;letter-spacing:1px;
color:#bfdbfe;">ICT FOUNDATION COACH</p>
<h1 style="margin:0;font-size:26px;">Weekly Progress Report</h1>
<p style="margin:14px 0 6px;font-size:16px;">{safe(student_name)}</p>
<p style="margin:0;color:#dbeafe;font-size:13px;line-height:1.6;">
{period_start:%d %b %Y, %H:%M} – {period_end:%d %b %Y, %H:%M} UTC
</p>
</td></tr>

<tr><td style="padding:24px;">
{demo_notice}

<h2 style="margin:24px 0 12px;font-size:19px;color:#172554;">
1. This week's quiz activity</h2>
{table(("Measure", "Result"), quiz_rows)}
<p style="font-size:12px;line-height:1.6;color:#64748b;">
Combined reportable ICT quiz results completed during this period.
</p>

<h2 style="margin:28px 0 12px;font-size:19px;color:#172554;">
2. Topics needing practice</h2>
{weak_content}
<p style="font-size:12px;line-height:1.6;color:#64748b;">
Based on each topic's latest available score below 80%.
These attempts may be older than this reporting week.
</p>

<h2 style="margin:28px 0 12px;font-size:19px;color:#172554;">
3. Written &amp; practical assignments</h2>
{table(("Activity", "Count"), assignment_rows)}

<h3 style="margin:20px 0 12px;font-size:15px;color:#334155;">
Teacher-reviewed results</h3>
{reviewed_content}
{due_content}

<h2 style="margin:28px 0 12px;font-size:19px;color:#172554;">
4. AI learning summary &amp; advice</h2>
{paragraphs}
</td></tr>

<tr><td style="padding:20px 24px;background:#f8fafc;
border-top:1px solid #e2e8f0;border-radius:0 0 14px 14px;">
<p style="margin:0 0 12px;font-size:12px;line-height:1.7;color:#64748b;">
The tables show recorded application data. The AI summary may contain
suggestions; teacher-reviewed marks remain the assessment results.
</p>
<a href="{safe(unsubscribe_link)}"
style="font-size:13px;color:#2450db;text-decoration:underline;">
Manage parent report preferences
</a>
</td></tr>

</table>
</td></tr>
</table>
</body>
</html>
"""

def eligible_parent(student):
    return (
        student is not None
        and student["role"] == "student"
        and student["academic_level"] in {"ssc", "hsc"}
        and student["weekly_report_enabled"] is True
        and isinstance(student["parent_email"], str)
        and bool(student["parent_email"].strip())
        and student["parent_email_verified_at"] is not None
    )


def save_report_status(report_id, status, **values):
    reports = db.metadata.tables["weekly_progress_reports"]

    db.session.execute(
        reports.update()
        .where(reports.c.id == report_id)
        .values(
            status=status,
            updated_at=datetime.now(timezone.utc),
            **values,
        )
    )
    db.session.commit()


def deliver_weekly_report(
    *,
    student_id: int,
    delivery_key: str,
    period_end: datetime,
    is_demo: bool = False,
) -> str:
    if (
        period_end.tzinfo is None
        or period_end.utcoffset() is None
    ):
        raise ValueError("Report time must include a timezone.")

    if (
        not isinstance(delivery_key, str)
        or not delivery_key
        or len(delivery_key) > 100
    ):
        raise ValueError("Invalid report delivery key.")

    period_end = period_end.astimezone(timezone.utc)
    period_start = period_end - timedelta(days=7)

    users = db.metadata.tables["users"]
    reports = db.metadata.tables["weekly_progress_reports"]

    student = db.session.execute(
        select(users).where(users.c.id == student_id)
    ).mappings().one_or_none()

    if not eligible_parent(student):
        db.session.rollback()
        return "skipped"

    assert student is not None

    original_email = student["parent_email"]
    original_verified_at = student["parent_email_verified_at"]
    student_name = student["name"]
    report_id = str(uuid4())



  

    # The unique student/key constraint claims this scheduled delivery.
    try:
        db.session.execute(
            reports.insert().values(
                id=report_id,
                student_id=student_id,
                delivery_key=delivery_key,
                recipient_email=original_email,
                period_start=period_start,
                period_end=period_end,
                is_demo=is_demo,
                status="pending",
            )
        )
        db.session.commit()
    except IntegrityError:
        db.session.rollback()

        existing_id = db.session.execute(
            select(reports.c.id).where(
                reports.c.student_id == student_id,
                reports.c.delivery_key == delivery_key,
            )
        ).scalar_one_or_none()

        db.session.rollback()

        if existing_id is not None:
            return "duplicate"

        raise

    try:
        source = collect_weekly_report_data(
            student_id=student_id,
            period_start=period_start,
            period_end=period_end,
        )

        # Do not hold a database transaction during Maira generation.
        db.session.rollback()

        report_text = generate_weekly_report(
            source,
            response_language="banglish",
        )
    except (WeeklyReportGenerationError, ValueError) as error:
        current_app.logger.warning(
            "Weekly report generation failed for student %s: %s",
            student_id,
            str(error),
        )

    save_report_status(
        report_id,
        "ready",
        source_data=source,
        report_text=report_text,
        generated_at=datetime.now(timezone.utc),
    )

    # Commit before SMTP: a crash after this point must not cause a resend.
    save_report_status(
        report_id,
        "sending",
        sending_started_at=datetime.now(timezone.utc),
    )

    # Lock the preference row while sending so unsubscribe and sending
    # have a definite order. SMTP has the existing 15-second timeout.
    student = db.session.execute(
        select(users)
        .where(users.c.id == student_id)
        .with_for_update()
    ).mappings().one_or_none()

    if (
        not eligible_parent(student)
        or student is None
        or student["parent_email"] != original_email
        or student["parent_email_verified_at"] != original_verified_at
    ):
        db.session.rollback()
        save_report_status(
            report_id,
            "failed",
            error_message="Parent consent or email changed before delivery.",
        )
        return "skipped"

    unsubscribe_token = create_parent_unsubscribe_token(
        student_id=student_id,
        parent_email=original_email,
        verified_at=student["parent_email_verified_at"],
    )

    frontend_url = current_app.config["FRONTEND_URL"].rstrip("/")
    unsubscribe_link = (
        f"{frontend_url}/parent-reports/unsubscribe?"
        f"{urlencode({'token': unsubscribe_token})}"
    )

    mode_notice = (
        "TEST MODE: automatic delivery every 5 minutes.\n"
        "This report still covers the last 7 days.\n\n"
        if is_demo
        else ""
    )

    body = (
        "ICT Foundation Coach — Weekly Progress Report\n\n"
        f"Student: {student_name}\n"
        f"Period (UTC): {period_start:%Y-%m-%d %H:%M} "
        f"to {period_end:%Y-%m-%d %H:%M}\n\n"
        f"{mode_notice}"
        f"{report_text}\n\n"
        "This AI-generated summary uses recorded learning activity. "
        "Teacher-reviewed marks remain the assessment results.\n\n"
        "To stop these report emails, open this link and confirm:\n"
        f"{unsubscribe_link}\n"
    )
    html_body = build_report_html(
        student_name=student_name,
        period_start=period_start,
        period_end=period_end,
        source=source,
        report_text=report_text,
        unsubscribe_link=unsubscribe_link,
        is_demo=is_demo,
    )

    try:
        send_email(
            recipient=original_email,
            subject=(
                "[TEST] Weekly Progress Report"
                if is_demo
                else "Weekly Progress Report"
            ),
            body=body,
            html_body=html_body,
        )
    except EmailDeliveryError:
        db.session.rollback()

        # SMTP failures can occur after acceptance. Do not auto-resend.
        save_report_status(
            report_id,
            "uncertain",
            error_message=(
                "SMTP delivery could not be confirmed. "
                "Automatic resend is disabled."
            ),
        )
        return "uncertain"
    except Exception:
        db.session.rollback()
        save_report_status(
            report_id,
            "uncertain",
            error_message="Email delivery was interrupted.",
        )
        raise

    save_report_status(
        report_id,
        "sent",
        sent_at=datetime.now(timezone.utc),
        error_message=None,
    )

    return "sent"