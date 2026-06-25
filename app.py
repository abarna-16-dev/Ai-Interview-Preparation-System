import os

from flask import Flask
from dotenv import load_dotenv

from extensions import bcrypt, db, login_manager


def create_app():
    load_dotenv()

    app = Flask(__name__, instance_relative_config=False)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", "sqlite:///ai_interview.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)

    from models import User  # noqa: F401
    from blueprints.auth import auth_bp
    from blueprints.main import main_bp
    from blueprints.practice import practice_bp
    from blueprints.resume import resume_bp
    from blueprints.score import score_bp

    login_manager.login_view = "auth.login"

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(main_bp)
    app.register_blueprint(resume_bp)
    app.register_blueprint(practice_bp)
    app.register_blueprint(score_bp)

    with app.app_context():
        db.create_all()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
