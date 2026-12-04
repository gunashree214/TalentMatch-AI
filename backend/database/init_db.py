
import logging

from sqlalchemy import inspect, text

from database.connection import engine, Base, DB_DRIVER
from database import models  # noqa: F401

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("talentmatch.database")


def table_columns(connection, table_name: str) -> set[str]:
    return {
        column["name"]
        for column in inspect(connection).get_columns(table_name)
    }


def migrate_legacy_schema():
    """
    Upgrade the first-stage TalentMatch schema in place.
    Existing users and job data are preserved.
    """
    with engine.begin() as connection:
        tables = set(inspect(connection).get_table_names())

        if "users" in tables:
            columns = table_columns(connection, "users")
            statements = []
            if "role" in columns:
                statements.append(
                    "ALTER TABLE users MODIFY role VARCHAR(30) NOT NULL DEFAULT 'candidate'"
                )
            if "is_active" not in columns:
                statements.append(
                    "ALTER TABLE users ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT TRUE"
                )
            if "last_login_at" not in columns:
                statements.append(
                    "ALTER TABLE users ADD COLUMN last_login_at DATETIME NULL"
                )
            if "updated_at" not in columns:
                statements.append(
                    "ALTER TABLE users ADD COLUMN updated_at DATETIME NULL DEFAULT CURRENT_TIMESTAMP "
                    "ON UPDATE CURRENT_TIMESTAMP"
                )
            for statement in statements:
                connection.execute(text(statement))

        if "jobs" in tables:
            columns = table_columns(connection, "jobs")
            statements = []
            if "job_id" in columns and "id" not in columns:
                statements.append(
                    "ALTER TABLE jobs CHANGE COLUMN job_id id INTEGER NOT NULL AUTO_INCREMENT"
                )
            if "company_name" not in columns:
                statements.append(
                    "ALTER TABLE jobs ADD COLUMN company_name VARCHAR(200) NOT NULL "
                    "DEFAULT 'Independent Company'"
                )
            if "location" not in columns:
                statements.append(
                    "ALTER TABLE jobs ADD COLUMN location VARCHAR(200) NOT NULL DEFAULT 'Remote'"
                )
            if "status" not in columns:
                statements.append(
                    "ALTER TABLE jobs ADD COLUMN status VARCHAR(30) NOT NULL DEFAULT 'draft'"
                )
            if "employment_type" not in columns:
                statements.append("ALTER TABLE jobs ADD COLUMN employment_type VARCHAR(50) NULL")
            if "work_mode" not in columns:
                statements.append("ALTER TABLE jobs ADD COLUMN work_mode VARCHAR(30) NULL")
            if "salary_min" not in columns:
                statements.append("ALTER TABLE jobs ADD COLUMN salary_min FLOAT NULL")
            if "salary_max" not in columns:
                statements.append("ALTER TABLE jobs ADD COLUMN salary_max FLOAT NULL")
            if "view_count" not in columns:
                statements.append(
                    "ALTER TABLE jobs ADD COLUMN view_count INTEGER NOT NULL DEFAULT 0"
                )
            if "updated_at" not in columns:
                statements.append(
                    "ALTER TABLE jobs ADD COLUMN updated_at DATETIME NULL DEFAULT CURRENT_TIMESTAMP "
                    "ON UPDATE CURRENT_TIMESTAMP"
                )
            for statement in statements:
                connection.execute(text(statement))

        if "match_results" in tables:
            columns = table_columns(connection, "match_results")
            if "resume_id" not in columns:
                connection.execute(text(
                    "ALTER TABLE match_results ADD COLUMN resume_id INTEGER NULL"
                ))
            if "created_at" not in columns:
                connection.execute(text(
                    "ALTER TABLE match_results "
                    "ADD COLUMN created_at DATETIME NULL DEFAULT CURRENT_TIMESTAMP"
                ))


def migrate_matching_schema():
    with engine.begin() as connection:
        tables = set(inspect(connection).get_table_names())

        if "match_results" in tables:
            columns = table_columns(connection, "match_results")
            if "candidate_rank" not in columns:
                connection.execute(text(
                    "ALTER TABLE match_results ADD COLUMN candidate_rank INTEGER NULL"
                ))

        if "explanations" in tables:
            columns = table_columns(connection, "explanations")
            if "score_breakdown" not in columns:
                connection.execute(text(
                    "ALTER TABLE explanations ADD COLUMN score_breakdown JSON NULL"
                ))

        if "applications" in tables:
            indexes = {
                index["name"]
                for index in inspect(connection).get_indexes("applications")
            }
            if "ix_application_job_id" not in indexes:
                connection.execute(text(
                    "CREATE INDEX ix_application_job_id ON applications (job_id)"
                ))


def initialize_database():
    try:
        logger.info("Connecting to TalentMatch-AI database")
        if DB_DRIVER != "sqlite+pysqlite":
            migrate_legacy_schema()
        migrate_matching_schema()
        Base.metadata.create_all(bind=engine)
        tables = sorted(inspect(engine).get_table_names())
        logger.info("Database initialization completed")
        logger.info("Available tables: %s", ", ".join(tables))
    except Exception as error:
        logger.exception("Database initialization failed: %s", error)
        raise


if __name__ == "__main__":
    initialize_database()
