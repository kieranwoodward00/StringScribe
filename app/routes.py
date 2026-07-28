from flask import Blueprint, render_template
from flask import request, Response
import os
from .services.transcription import process_audio_to_xml

main = Blueprint("main", __name__)

@main.route("/")
def index():
    return render_template("index.html")

@main.route("/analyze", methods=["POST"])
def analyze():

    instrument = request.form["instrument"]
    audio = request.files["audio"]

    audio_path = os.path.join("uploads", "input.wav")
    audio.save(audio_path)

    print(f"Received {instrument} file!")

    return Response("Success!", mimetype="text/plain")