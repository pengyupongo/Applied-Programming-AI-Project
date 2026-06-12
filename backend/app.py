from flask import Flask
from routes.workouts import workouts_bp

app = Flask(__name__)
app.register_blueprint(workouts_bp)

if __name__ == '__main__':
    app.run(debug=True)
