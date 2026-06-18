from app import create_app

app = create_app()

# Vercel expects the app to be exposed at module level
if __name__ == "__main__":
    app.run()