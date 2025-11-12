from src import create_app
import os



app = create_app()
app.secret_key = os.getenv("SECRET_KEY", "dev_secret_key")
if __name__ == '__main__':
    app.run(debug = True)