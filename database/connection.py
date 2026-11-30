from piccolo.engine import engine_finder


async def connect():
    await engine_finder().start_connection_pool()


async def disconnect():
    await engine_finder().close_connection_pool()
