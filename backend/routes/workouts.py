import json
import os
from flask import Blueprint, jsonify, request

workouts_bp = Blueprint('workouts', __name__)

DATA_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'workouts.json')

def read_workouts():
    with open(DATA_FILE, 'r') as f:
        return json.load(f)

def write_workouts(workouts):
    with open(DATA_FILE, 'w') as f:
        json.dump(workouts, f)

@workouts_bp.route('/workouts', methods=['GET'])
def get_workouts():
    workouts = read_workouts()
    return jsonify(workouts)


