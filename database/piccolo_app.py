import os

from piccolo.conf.apps import AppConfig

from database.models.user import User

APP_CONFIG = AppConfig(
    app_name="template",
    migrations_folder_path=os.path.join(os.path.dirname(__file__), "migrations"),
    table_classes=[User],
    migration_dependencies=[],
    commands=[],
)
