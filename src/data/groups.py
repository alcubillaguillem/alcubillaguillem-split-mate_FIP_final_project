"""SQL for groups and memberships."""
from sqlalchemy import text

from src.data.database import engine


def for_user(user_id: int) -> list[dict]:
    """The groups a user belongs to, with their role and the number of members."""
    sql = """
        SELECT g.id, g.name, g.currency, g.kind, m.role,
               (SELECT count(*) FROM memberships x WHERE x.group_id = g.id) AS members
        FROM groups g JOIN memberships m ON m.group_id = g.id
        WHERE m.user_id = :u
        ORDER BY g.name
    """
    with engine().connect() as conn:
        return [dict(r) for r in conn.execute(text(sql), {"u": user_id}).mappings()]


def by_id(group_id: int) -> dict | None:
    with engine().connect() as conn:
        row = conn.execute(text("SELECT id, name, currency, kind FROM groups WHERE id = :id"), {"id": group_id}).mappings().first()
    return dict(row) if row else None


def create(name: str, currency: str, kind: str, owner_id: int) -> dict:
    with engine().begin() as conn:
        group = conn.execute(
            text("INSERT INTO groups (name, currency, kind) VALUES (:n, :c, :k) RETURNING id, name, currency, kind"),
            {"n": name, "c": currency, "k": kind},
        ).mappings().one()
        conn.execute(
            text("INSERT INTO memberships (user_id, group_id, role) VALUES (:u, :g, 'owner')"),
            {"u": owner_id, "g": group["id"]},
        )
    return dict(group)


def delete(group_id: int) -> None:
    with engine().begin() as conn:
        conn.execute(text("DELETE FROM groups WHERE id = :id"), {"id": group_id})


def role_of(user_id: int, group_id: int) -> str | None:
    """'owner', 'member', or None when the user is not in the group."""
    with engine().connect() as conn:
        return conn.execute(
            text("SELECT role FROM memberships WHERE user_id = :u AND group_id = :g"), {"u": user_id, "g": group_id}
        ).scalar_one_or_none()


def members(group_id: int) -> list[dict]:
    sql = """
        SELECT u.id, u.email, m.role
        FROM memberships m JOIN users u ON u.id = m.user_id
        WHERE m.group_id = :g
        ORDER BY m.role DESC, u.email
    """
    with engine().connect() as conn:
        return [dict(r) for r in conn.execute(text(sql), {"g": group_id}).mappings()]


def add_member(group_id: int, user_id: int) -> None:
    with engine().begin() as conn:
        conn.execute(
            text("INSERT INTO memberships (user_id, group_id, role) VALUES (:u, :g, 'member')"), {"u": user_id, "g": group_id}
        )


def remove_member(group_id: int, user_id: int) -> None:
    with engine().begin() as conn:
        conn.execute(text("DELETE FROM memberships WHERE user_id = :u AND group_id = :g"), {"u": user_id, "g": group_id})


def create_invite(token: str, group_id: int, user_id: int, expires_at) -> None:
    with engine().begin() as conn:
        conn.execute(
            text("INSERT INTO invites (token, group_id, created_by, expires_at) VALUES (:t, :g, :u, :x)"),
            {"t": token, "g": group_id, "u": user_id, "x": expires_at},
        )


def group_for_invite(token: str) -> dict | None:
    """The group a link that has not expired leads to, or None."""
    sql = """
        SELECT g.id, g.name, g.currency, g.kind,
               (SELECT count(*) FROM memberships x WHERE x.group_id = g.id) AS members
        FROM invites i JOIN groups g ON g.id = i.group_id
        WHERE i.token = :t AND i.expires_at > now()
    """
    with engine().connect() as conn:
        row = conn.execute(text(sql), {"t": token}).mappings().first()
    return dict(row) if row else None
