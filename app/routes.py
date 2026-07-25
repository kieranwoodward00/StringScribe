from flask import Blueprint

main = Blueprint("main", __name__)

@main.route("/")
def index():
    return "<h1>MusicXML SaaS is running!</h1>"