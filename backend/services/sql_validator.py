"""
SQL validation layer — multi-layered security gate.

Validates AI-generated SQL before direct execution.
Only safe, single-table SELECT queries against the "orders" table pass through.
Aggregations (COUNT, AVG), GROUP BY, ORDER BY, and DATE_TRUNC are allowed.
"""

import sqlparse
import re
from logging_config import get_logger

logger = get_logger(__name__)

# ─── Schema whitelist ─────────────────────────────────────────────────────
ALLOWED_TABLE = "orders"

ALLOWED_COLUMNS = frozenset({
    "order_id", "customer_id", "order_status",
    "order_purchase_timestamp", "order_approved_at",
    "order_delivered_carrier_date", "order_delivered_customer_date",
    "order_estimated_delivery_date",
})

# ─── Blocked SQL keywords ────────────────────────────────────────────────
BLOCKED_KEYWORDS = frozenset({
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER",
    "TRUNCATE", "CREATE", "GRANT", "REVOKE", "EXEC",
    "EXECUTE", "MERGE", "CALL", "COPY", "LOCK",
    "UNLOCK", "RENAME", "REPLACE", "LOAD", "VACUUM",
    "PG_SLEEP", "PG_READ_FILE",
})

# ─── Blocked structural clauses ──────────────────────────────────────────
BLOCKED_CLAUSES = frozenset({
    "UNION", "INTERSECT", "EXCEPT",
    "INTO", "RETURNING", "FOR UPDATE", "FOR SHARE",
    "WITH", "WINDOW",
})

# Maximum LIMIT value
MAX_LIMIT = 500


class SQLValidationError(Exception):
    """Raised when SQL fails security validation."""
    pass


def validate_sql(sql: str) -> str:
    """
    Validate that a SQL string is a safe, single SELECT query
    against the "orders" table.

    Returns the cleaned (and possibly LIMIT-appended) SQL if valid.
    Raises SQLValidationError if unsafe.
    """
    if not sql or not sql.strip():
        raise SQLValidationError("Empty SQL query.")

    cleaned = sql.strip().rstrip(";").strip()

    # ─── Allow NOT_ANSWERABLE pass-through ────────────────────────────
    if "NOT_ANSWERABLE" in cleaned.upper():
        return cleaned

    # ─── Block multiple statements ────────────────────────────────────
    parsed_statements = sqlparse.parse(cleaned)
    if len(parsed_statements) != 1:
        logger.warning("Blocked multi-statement SQL attempt.")
        raise SQLValidationError("Only single SQL statements are allowed.")

    statement = parsed_statements[0]

    # ─── Must be a SELECT statement ───────────────────────────────────
    stmt_type = statement.get_type()
    if stmt_type != "SELECT":
        logger.warning("Blocked non-SELECT SQL: type=%s", stmt_type)
        raise SQLValidationError("Only SELECT queries are permitted.")

    upper_sql = cleaned.upper()

    if "PG_" in upper_sql:
        logger.warning("Blocked query containing 'PG_'.")
        raise SQLValidationError("Query contains disallowed internal references.")

    # ─── Check for blocked keywords ───────────────────────────────────
    tokens = re.findall(r'\b[A-Z_]+\b', upper_sql)
    found_blocked = set(tokens) & BLOCKED_KEYWORDS
    if found_blocked:
        logger.warning("Blocked dangerous keywords: %s", found_blocked)
        raise SQLValidationError("Query contains disallowed operations.")

    # ─── Block unsupported clauses ────────────────────────────────────
    for clause in BLOCKED_CLAUSES:
        if re.search(r'\b' + clause.replace(' ', r'\s+') + r'\b', upper_sql):
            logger.warning("Blocked unsupported clause: %s", clause)
            raise SQLValidationError(
                f"'{clause}' is not supported. Please simplify your query."
            )

    # ─── Verify table name ────────────────────────────────────────────
    # Strip EXTRACT(...FROM...) patterns first to avoid false positives
    # e.g., EXTRACT(YEAR FROM order_purchase_timestamp) should NOT match as a table
    table_check_sql = re.sub(
        r'EXTRACT\s*\([^)]*\bFROM\b[^)]*\)',
        '',
        upper_sql,
        flags=re.IGNORECASE
    )
    table_pattern = r'(?:FROM|JOIN)\s+(?:\"?(\w+)\"?\.)?\"?(\w+)\"?'
    table_matches = re.findall(table_pattern, table_check_sql)

    if not table_matches:
        raise SQLValidationError("Could not identify target table in query.")

    for _schema, table_name in table_matches:
        if table_name.upper() != ALLOWED_TABLE.upper():
            logger.warning("Blocked query targeting unauthorized table: %s", table_name)
            raise SQLValidationError(
                f"Queries are only allowed on the '{ALLOWED_TABLE}' table."
            )

    # ─── Block JOINs ──────────────────────────────────────────────────
    if re.search(r'\bJOIN\b', upper_sql):
        logger.warning("Blocked JOIN in query.")
        raise SQLValidationError("JOIN operations are not allowed.")

    # ─── Validate column references ───────────────────────────────────
    _validate_column_references(cleaned)

    # ─── Block SQL comments ───────────────────────────────────────────
    if "--" in cleaned or "/*" in cleaned:
        logger.warning("Blocked SQL containing comments.")
        raise SQLValidationError("SQL comments are not allowed.")

    # ─── Block subqueries ─────────────────────────────────────────────
    if re.search(r'\(\s*SELECT\b', upper_sql):
        logger.warning("Blocked subquery in SQL.")
        raise SQLValidationError("Subqueries are not allowed.")

    # ─── Block dangerous content in parentheses ───────────────────────
    inner_parens = re.findall(r'\(([^)]+)\)', cleaned, re.IGNORECASE)
    for inner in inner_parens:
        inner_upper = inner.upper()
        inner_tokens = re.findall(r'\b[A-Z_]+\b', inner_upper)
        inner_blocked = set(inner_tokens) & BLOCKED_KEYWORDS
        if inner_blocked:
            logger.warning("Blocked dangerous keywords in parenthesis: %s", inner_blocked)
            raise SQLValidationError("Parenthesized content contains disallowed operations.")

    # ─── Enforce LIMIT ────────────────────────────────────────────────
    limit_match = re.search(r'\bLIMIT\s+(\d+)', upper_sql)
    if limit_match:
        limit_val = int(limit_match.group(1))
        if limit_val > MAX_LIMIT:
            logger.warning("LIMIT %d exceeds maximum of %d.", limit_val, MAX_LIMIT)
            raise SQLValidationError(
                f"LIMIT cannot exceed {MAX_LIMIT}."
            )
    else:
        # Auto-append LIMIT if missing
        cleaned = f"{cleaned} LIMIT {MAX_LIMIT}"
        logger.info("Auto-appended LIMIT %d to query.", MAX_LIMIT)

    logger.info("SQL validation passed.")
    return cleaned


def _validate_column_references(sql: str) -> None:
    """
    Validate that all column references in the SQL are whitelisted.

    Extracts identifiers that look like column names and checks them
    against the allowed columns set.
    """
    # Known SQL keywords and functions that are NOT column names
    sql_keywords = {
        "SELECT", "FROM", "WHERE", "AND", "OR", "NOT", "IN", "IS",
        "NULL", "BETWEEN", "LIKE", "ILIKE", "ORDER", "BY", "ASC",
        "DESC", "LIMIT", "OFFSET", "AS", "DISTINCT",
        "CASE", "WHEN", "THEN", "ELSE", "END", "TRUE", "FALSE",
        "CAST", "ON", "GROUP", "HAVING",
        # Aggregate functions
        "COUNT", "AVG", "SUM", "MIN", "MAX",
        # Date/time functions
        "DATE_TRUNC", "EXTRACT", "EPOCH", "YEAR", "MONTH", "DAY",
        # Table name
        "ORDERS",
        # Common SQL values/types
        "COALESCE", "NULLIF", "LOWER", "UPPER", "TRIM",
        "DATE", "RESULT", "T", "INTERVAL",
        # Allow NOT_ANSWERABLE
        "NOT_ANSWERABLE",
    }

    # Remove string literals to avoid false positives
    no_strings = re.sub(r"'[^']*'", "", sql)
    no_strings = re.sub(r'"[^"]*"', "", no_strings)

    # Find all word tokens
    word_tokens = re.findall(r'\b([a-zA-Z_]\w*)\b', no_strings)

    for token in word_tokens:
        upper_token = token.upper()
        # Skip SQL keywords and functions
        if upper_token in sql_keywords:
            continue
        # Skip known table name
        if upper_token == ALLOWED_TABLE.upper():
            continue
        # Skip if it's a whitelisted column
        if token.lower() in ALLOWED_COLUMNS:
            continue
        # Skip common aliases used in analytical queries
        if _is_safe_alias(token, no_strings):
            continue
        # This is an unrecognized identifier
        logger.warning("Blocked unrecognized identifier: %s", token)
        raise SQLValidationError(
            f"Unrecognized column or identifier: '{token}'."
        )


def _is_safe_alias(token: str, sql_no_strings: str) -> bool:
    """
    Check if a token appears to be a column alias (defined via AS keyword).
    Also allow common analytical aliases.
    """
    upper_sql = sql_no_strings.upper()
    upper_token = token.upper()

    # Check if this token appears after 'AS' keyword
    pattern = r'\bAS\s+' + re.escape(upper_token) + r'\b'
    if re.search(pattern, upper_sql):
        return True

    # Allow common analytical alias patterns
    safe_alias_patterns = {
        "TOTAL_ORDERS", "AVG_DELIVERY_DAYS", "UNIQUE_CUSTOMERS",
        "CANCELED_ORDERS", "DELIVERED_ORDERS", "SHIPPED_ORDERS",
        "MATCHING_ORDERS", "ORDER_COUNT", "DELIVERY_TIME_DAYS",
        "AVG_DELIVERY_TIME", "REPEAT_CUSTOMERS", "TOTAL_CUSTOMERS",
        "MONTH", "YEAR", "QUARTER", "WEEK",
    }
    if upper_token in safe_alias_patterns:
        return True

    return False
