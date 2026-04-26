"""Unit tests for SQL validator — ensures only safe queries pass (orders table)."""

import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services.sql_validator import validate_sql, SQLValidationError


class TestValidSelectQueries:
    """Valid SELECT queries should pass validation."""

    def test_simple_select(self):
        sql = "SELECT * FROM orders"
        result = validate_sql(sql)
        assert "SELECT" in result.upper()
        assert "LIMIT" in result.upper()

    def test_select_with_where(self):
        sql = "SELECT order_id, order_status FROM orders WHERE order_status = 'delivered' LIMIT 10"
        result = validate_sql(sql)
        assert result is not None

    def test_select_with_count(self):
        sql = "SELECT COUNT(order_id) AS total_orders FROM orders LIMIT 100"
        result = validate_sql(sql)
        assert result is not None

    def test_select_with_count_distinct(self):
        sql = "SELECT COUNT(DISTINCT customer_id) AS unique_customers FROM orders LIMIT 100"
        result = validate_sql(sql)
        assert result is not None

    def test_select_with_avg(self):
        sql = "SELECT AVG(EXTRACT(EPOCH FROM (order_delivered_customer_date - order_purchase_timestamp)) / 86400) AS avg_delivery_days FROM orders WHERE order_status = 'delivered' LIMIT 100"
        result = validate_sql(sql)
        assert result is not None

    def test_select_with_group_by(self):
        sql = "SELECT order_status, COUNT(order_id) AS total_orders FROM orders GROUP BY order_status LIMIT 100"
        result = validate_sql(sql)
        assert result is not None

    def test_select_with_date_trunc(self):
        sql = "SELECT DATE_TRUNC('month', order_purchase_timestamp) AS month, COUNT(order_id) AS total_orders FROM orders GROUP BY month ORDER BY month LIMIT 100"
        result = validate_sql(sql)
        assert result is not None

    def test_select_with_order_limit(self):
        sql = "SELECT order_id, order_status FROM orders ORDER BY order_purchase_timestamp DESC LIMIT 10"
        result = validate_sql(sql)
        assert "LIMIT" in result.upper()

    def test_strips_trailing_semicolon(self):
        sql = "SELECT * FROM orders LIMIT 10;"
        result = validate_sql(sql)
        assert not result.endswith(";")

    def test_auto_appends_limit(self):
        sql = "SELECT * FROM orders WHERE order_status = 'delivered'"
        result = validate_sql(sql)
        assert "LIMIT 100" in result

    def test_not_answerable_passthrough(self):
        sql = "SELECT 'NOT_ANSWERABLE' AS result"
        result = validate_sql(sql)
        assert "NOT_ANSWERABLE" in result

    def test_monthly_orders_with_time_filter(self):
        sql = "SELECT DATE_TRUNC('month', order_purchase_timestamp) AS month, COUNT(order_id) AS total_orders FROM orders WHERE order_purchase_timestamp >= '2017-01-01' AND order_purchase_timestamp < '2018-01-01' GROUP BY month ORDER BY month LIMIT 100"
        result = validate_sql(sql)
        assert result is not None

    def test_having_clause_allowed(self):
        sql = "SELECT order_status, COUNT(order_id) AS total_orders FROM orders GROUP BY order_status HAVING COUNT(order_id) > 10 LIMIT 100"
        result = validate_sql(sql)
        assert result is not None


class TestBlockedOperations:
    """Dangerous SQL operations must be blocked."""

    def test_block_insert(self):
        with pytest.raises(SQLValidationError):
            validate_sql("INSERT INTO orders (order_id) VALUES ('hack')")

    def test_block_update(self):
        with pytest.raises(SQLValidationError):
            validate_sql("UPDATE orders SET order_status = 'hacked'")

    def test_block_delete(self):
        with pytest.raises(SQLValidationError):
            validate_sql("DELETE FROM orders")

    def test_block_drop(self):
        with pytest.raises(SQLValidationError):
            validate_sql("DROP TABLE orders")

    def test_block_alter(self):
        with pytest.raises(SQLValidationError):
            validate_sql("ALTER TABLE orders ADD COLUMN hacked TEXT")

    def test_block_truncate(self):
        with pytest.raises(SQLValidationError):
            validate_sql("TRUNCATE orders")


class TestBlockedClauses:
    """Unsupported clauses must be blocked."""

    def test_block_union(self):
        with pytest.raises(SQLValidationError):
            validate_sql("SELECT * FROM orders UNION SELECT * FROM orders")

    def test_block_join(self):
        with pytest.raises(SQLValidationError):
            validate_sql("SELECT * FROM orders JOIN other_table ON order_id = order_id")

    def test_block_subquery(self):
        with pytest.raises(SQLValidationError):
            validate_sql("SELECT * FROM orders WHERE order_id IN (SELECT 1)")

    def test_block_with_cte(self):
        with pytest.raises(SQLValidationError):
            validate_sql("WITH cte AS (SELECT * FROM orders) SELECT * FROM cte")


class TestColumnWhitelist:
    """Only whitelisted column names are allowed."""

    def test_valid_columns_pass(self):
        sql = "SELECT order_id, order_status, customer_id FROM orders LIMIT 10"
        result = validate_sql(sql)
        assert result is not None

    def test_block_unknown_column(self):
        with pytest.raises(SQLValidationError):
            validate_sql("SELECT hacked_column FROM orders LIMIT 10")

    def test_block_unknown_column_in_where(self):
        with pytest.raises(SQLValidationError):
            validate_sql("SELECT * FROM orders WHERE secret_col = 'x' LIMIT 10")


class TestLimitEnforcement:
    """LIMIT must be enforced."""

    def test_limit_over_100_blocked(self):
        with pytest.raises(SQLValidationError):
            validate_sql("SELECT * FROM orders LIMIT 500")

    def test_limit_100_passes(self):
        sql = "SELECT * FROM orders LIMIT 100"
        result = validate_sql(sql)
        assert "LIMIT 100" in result

    def test_limit_10_passes(self):
        sql = "SELECT * FROM orders LIMIT 10"
        result = validate_sql(sql)
        assert "LIMIT 10" in result


class TestMultiStatementBlocking:
    def test_block_multi_statement(self):
        with pytest.raises(SQLValidationError):
            validate_sql("SELECT * FROM orders; DROP TABLE orders")


class TestWrongTableBlocking:
    def test_block_wrong_table(self):
        with pytest.raises(SQLValidationError):
            validate_sql("SELECT * FROM users LIMIT 10")

    def test_block_another_wrong_table(self):
        with pytest.raises(SQLValidationError):
            validate_sql("SELECT * FROM secret_data LIMIT 10")


class TestCommentBlocking:
    def test_block_line_comment(self):
        with pytest.raises(SQLValidationError):
            validate_sql("SELECT * FROM orders -- drop everything")

    def test_block_block_comment(self):
        with pytest.raises(SQLValidationError):
            validate_sql("SELECT * FROM orders /* malicious */")


class TestEdgeCases:
    def test_empty_string(self):
        with pytest.raises(SQLValidationError):
            validate_sql("")

    def test_whitespace_only(self):
        with pytest.raises(SQLValidationError):
            validate_sql("   ")

    def test_none_input(self):
        with pytest.raises(SQLValidationError):
            validate_sql(None)
