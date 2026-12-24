from app import create_app

app = create_app()


if __name__ == "__main__":
    from waitress import serve

    print(f"Iwenna is running at http://localhost:{app.config['PORT']}")
    serve(app, host="127.0.0.1", port=app.config["PORT"], threads=8)
