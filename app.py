from flask import Flask
from config import Config
from extensions import mongo, mail


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    mongo.init_app(app)
    mail.init_app(app)

    # Ensure indexes on startup
    with app.app_context():
        try:
            mongo.db.users.create_index("email", unique=True)
            mongo.db.users.create_index("username", unique=True)
        except Exception:
            pass

    # Register blueprints
    from auth.routes import auth_bp
    from admin.routes import admin_bp
    from main.routes import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
