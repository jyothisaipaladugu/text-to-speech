
import os
import sqlite3
import asyncio
import uuid
import edge_tts

from flask import (
    Flask, render_template, request,
    jsonify, send_from_directory, abort
)

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIO_DIR = os.path.join(BASE_DIR, "generated_audio")
DB_PATH = os.path.join(BASE_DIR, "vocalis.db")

os.makedirs(AUDIO_DIR, exist_ok=True)

# Supported voices
VOICES = {
    "en-US-AriaNeural": "English - Female (US)",
    "en-US-GuyNeural": "English - Male (US)",
    "en-US-JennyNeural": "English - Female (US)",
    "en-US-DavisNeural": "English - Male (US)",
    "en-GB-SoniaNeural": "English - Female (UK)",
    "en-GB-RyanNeural": "English - Male (UK)",
    "hi-IN-SwaraNeural": "Hindi - Female",
    "hi-IN-MadhurNeural": "Hindi - Male",
    "ta-IN-PallaviNeural": "Tamil - Female",
    "ta-IN-ValluvarNeural": "Tamil - Male",
    "te-IN-ShrutiNeural": "Telugu - Female",
    "te-IN-MohanNeural": "Telugu - Male"
}


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            voice TEXT NOT NULL,
            rate INTEGER NOT NULL,
            filename TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


init_db()


async def create_speech(text, voice, rate, filepath):
    communicate = edge_tts.Communicate(
        text,
        voice,
        rate=f"{rate:+d}%"
    )

    await communicate.save(filepath)


@app.route("/")
def home():
    return render_template("index.html", voices=VOICES)


@app.route("/generate", methods=["POST"])
def generate():
    data = request.get_json(silent=True) or {}

    text = data.get("text", "").strip()
    voice = data.get("voice", "")
    rate = data.get("rate", 0)

    if not text:
        return jsonify({"error": "Please enter some text."}), 400

    if len(text) > 5000:
        return jsonify({"error": "Maximum 5000 characters allowed."}), 400

    if voice not in VOICES:
        return jsonify({"error": "Invalid voice selected."}), 400

    try:
        rate = int(rate)
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid speech speed."}), 400

    if not -30 <= rate <= 30:
        return jsonify({"error": "Speech speed must be between -30 and +30."}), 400

    filename = f"{uuid.uuid4().hex}.mp3"
    filepath = os.path.join(AUDIO_DIR, filename)

    try:
        asyncio.run(create_speech(text, voice, rate, filepath))

        if not os.path.exists(filepath) or os.path.getsize(filepath) == 0:
            raise RuntimeError("Audio generation failed.")

        conn = get_db()

        conn.execute(
            """
            INSERT INTO history (text, voice, rate, filename)
            VALUES (?, ?, ?, ?)
            """,
            (text, voice, rate, filename)
        )

        conn.commit()
        conn.close()

        return jsonify({
            "message": "Audio generated successfully!",
            "audio_url": f"/audio/{filename}",
            "download_url": f"/download/{filename}"
        })

    except Exception as e:
        if os.path.exists(filepath):
            os.remove(filepath)

        return jsonify({
            "error": f"Audio generation failed: {str(e)}"
        }), 500


@app.route("/audio/<filename>")
def play_audio(filename):
    return send_from_directory(
        AUDIO_DIR,
        filename,
        mimetype="audio/mpeg"
    )


@app.route("/download/<filename>")
def download_audio(filename):
    return send_from_directory(
        AUDIO_DIR,
        filename,
        as_attachment=True,
        download_name="vocalis_audio.mp3"
    )


@app.route("/history")
def history():
    conn = get_db()

    rows = conn.execute(
        """
        SELECT * FROM history
        ORDER BY id DESC
        LIMIT 30
        """
    ).fetchall()

    conn.close()

    return jsonify([
        {
            "id": row["id"],
            "text": row["text"],
            "voice": VOICES.get(row["voice"], row["voice"]),
            "rate": row["rate"],
            "audio_url": f"/audio/{row['filename']}",
            "created_at": row["created_at"]
        }
        for row in rows
    ])


@app.route("/history/delete/<int:history_id>", methods=["DELETE"])
def delete_history(history_id):
    conn = get_db()

    row = conn.execute(
        "SELECT filename FROM history WHERE id = ?",
        (history_id,)
    ).fetchone()

    if row is None:
        conn.close()
        return jsonify({"error": "History item not found."}), 404

    filename = row["filename"]

    conn.execute(
        "DELETE FROM history WHERE id = ?",
        (history_id,)
    )

    conn.commit()
    conn.close()

    filepath = os.path.join(AUDIO_DIR, filename)

    if os.path.isfile(filepath):
        os.remove(filepath)

    return jsonify({"message": "History deleted successfully."})


if __name__ == "__main__":
    app.run(debug=False)
