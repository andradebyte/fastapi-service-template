from piccolo.columns import Boolean, Serial, Timestamptz, Varchar
from piccolo.columns.defaults.timestamptz import TimestamptzNow
from piccolo.table import Table


class User(Table, tablename="users"):
    """Recurso de exemplo: troque pelo seu (e apague este quando não precisar)."""

    id = Serial(primary_key=True)
    name = Varchar(length=120)
    email = Varchar(length=254, unique=True)
    active = Boolean(default=True)
    created_at = Timestamptz(index=True)
    updated_at = Timestamptz(auto_update=TimestamptzNow().python)
