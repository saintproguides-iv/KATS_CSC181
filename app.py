from src import create_app

app = create_app()
app.secret_key = "AlGregandFriends"

if __name__ == '__main__':
    app.run(debug = True)