from database.models.user import User


class UserRepository:
    """Só fala com o banco: nenhuma regra de negócio aqui."""

    async def list(self):
        return await User.objects().order_by(User.created_at, User.id, ascending=False)

    async def get(self, user_id):
        return await User.objects().get(User.id == user_id)

    async def get_by_email(self, email):
        return await User.objects().get(User.email == email)

    async def add(self, name, email):
        return await User.objects().create(name=name, email=email)
