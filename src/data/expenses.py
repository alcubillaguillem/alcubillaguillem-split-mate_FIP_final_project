"""SQL for expenses, their shares, and the balances computed from them."""
from datetime import date

from sqlalchemy import text

from src.data.database import engine

COLUMNS = """e.id, e.group_id, e.payer_id, u.email AS payer_email, e.description, e.amount_cents,
             e.spent_on, e.category, e.kind"""


def _insert_shares(conn, expense_id: int, shares: dict[int, int]) -> None:
    for user_id, cents in shares.items():
        conn.execute(
            text("INSERT INTO expense_shares (expense_id, user_id, amount_cents) VALUES (:e, :u, :c)"),
            {"e": expense_id, "u": user_id, "c": cents},
        )


def create(group_id: int, payer_id: int, description: str, amount_cents: int, spent_on: date,
           category: str, shares: dict[int, int], kind: str = "expense") -> int:
    """Insert the expense and all its shares in one transaction: either both are saved or neither is."""
    with engine().begin() as conn:
        expense_id = conn.execute(
            text("""INSERT INTO expenses (group_id, payer_id, description, amount_cents, spent_on, category, kind)
                    VALUES (:g, :p, :d, :a, :s, :c, :k) RETURNING id"""),
            {"g": group_id, "p": payer_id, "d": description, "a": amount_cents, "s": spent_on, "c": category, "k": kind},
        ).scalar_one()
        _insert_shares(conn, expense_id, shares)
    return expense_id


def update(expense_id: int, description: str, amount_cents: int, spent_on: date, category: str,
           shares: dict[int, int]) -> None:
    with engine().begin() as conn:
        conn.execute(
            text("""UPDATE expenses SET description = :d, amount_cents = :a, spent_on = :s, category = :c
                    WHERE id = :id"""),
            {"id": expense_id, "d": description, "a": amount_cents, "s": spent_on, "c": category},
        )
        conn.execute(text("DELETE FROM expense_shares WHERE expense_id = :e"), {"e": expense_id})
        _insert_shares(conn, expense_id, shares)


def delete(expense_id: int) -> None:
    with engine().begin() as conn:
        conn.execute(text("DELETE FROM expenses WHERE id = :id"), {"id": expense_id})


def by_id(expense_id: int) -> dict | None:
    with engine().connect() as conn:
        row = conn.execute(
            text(f"SELECT {COLUMNS} FROM expenses e JOIN users u ON u.id = e.payer_id WHERE e.id = :id"), {"id": expense_id}
        ).mappings().first()
    return dict(row) if row else None


def for_group(group_id: int) -> list[dict]:
    """Every expense of a group, newest first, each with its shares."""
    with engine().connect() as conn:
        rows = [dict(r) for r in conn.execute(
            text(f"""SELECT {COLUMNS} FROM expenses e JOIN users u ON u.id = e.payer_id
                     WHERE e.group_id = :g ORDER BY e.spent_on DESC, e.id DESC"""), {"g": group_id}).mappings()]
        shares = conn.execute(
            text("""SELECT s.expense_id, s.user_id, s.amount_cents FROM expense_shares s
                    JOIN expenses e ON e.id = s.expense_id WHERE e.group_id = :g"""), {"g": group_id}).mappings()
        by_expense: dict[int, dict[int, int]] = {}
        for s in shares:
            by_expense.setdefault(s["expense_id"], {})[s["user_id"]] = s["amount_cents"]
    for row in rows:
        row["shares"] = by_expense.get(row["id"], {})
    return rows


def balances(group_id: int) -> dict[int, int]:
    """For every member of the group: cents paid minus cents of their shares."""
    sql = """
        SELECT m.user_id,
               COALESCE((SELECT sum(e.amount_cents) FROM expenses e
                         WHERE e.group_id = m.group_id AND e.payer_id = m.user_id), 0)
             - COALESCE((SELECT sum(s.amount_cents) FROM expense_shares s JOIN expenses e ON e.id = s.expense_id
                         WHERE e.group_id = m.group_id AND s.user_id = m.user_id), 0) AS balance
        FROM memberships m WHERE m.group_id = :g
    """
    with engine().connect() as conn:
        return {r["user_id"]: int(r["balance"]) for r in conn.execute(text(sql), {"g": group_id}).mappings()}


def count() -> int:
    with engine().connect() as conn:
        return conn.execute(text("SELECT count(*) FROM expenses")).scalar_one()


def count_shares() -> int:
    with engine().connect() as conn:
        return conn.execute(text("SELECT count(*) FROM expense_shares")).scalar_one()
