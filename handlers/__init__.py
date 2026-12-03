from . import lobby, moderation, night, vote

# Tartib muhim: moderation (o'lganlar filtri) eng oxirida bo'lishi kerak.
routers = [lobby.router, night.router, vote.router, moderation.router]
