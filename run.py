from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port = 6011,
        debug = True,
        threaded = True,
        use_reloader = True,
    )