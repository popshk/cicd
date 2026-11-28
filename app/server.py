import os

from flask import Flask, jsonify

app = Flask(__name__)


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/")
def root():
    return jsonify(
        service="cicd",
        color=os.environ.get("COLOR", "blue"),
        version=os.environ.get("APP_VERSION", "dev"),
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
