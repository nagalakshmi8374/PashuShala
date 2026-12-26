import os
from app import create_app
from app.extensions import db
from app.seed import seed_database

app = create_app(os.getenv("APP_ENV", "development"))

with app.app_context():
    db.create_all()
    if app.config.get("ALLOW_DEV_SEED") and app.config.get("APP_ENV") != "production":
        seed_database()


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=app.config.get("DEBUG", False))
