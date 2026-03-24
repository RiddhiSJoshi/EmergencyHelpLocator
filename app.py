from flask import Flask, request, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from bson import ObjectId
import math
import requests

app = Flask(__name__)
CORS(app)

# MongoDB connection
client = MongoClient("mongodb://localhost:27017/")
db = client["emergency_db"]
collection = db["services"]

import requests

def get_coordinates(address):
    url = "https://nominatim.openstreetmap.org/search"

    params = {
        "q": address,
        "format": "json"
    }

    headers = {
        "User-Agent": "emergency-app"  
    }

    response = requests.get(url, params=params, headers=headers)
    data = response.json()

    if data:
        return float(data[0]["lat"]), float(data[0]["lon"])

    return None, None

@app.route("/addservice", methods=["POST"])
def create_service():
    data = request.get_json()

    address = data.get("address")

    lat, lng = get_coordinates(address)

    if lat is None:
        return jsonify({"error": "Invalid address"}), 400
    service_data = {
        "name": data.get("name"),
        "type": data.get("type"),  # hospital / police / fire
        "address": address,
        "phone": data.get("phone"),
        "lat": lat,
        "lng": lng
    }

    collection.insert_one(service_data)
    return jsonify({"message": "Service created successfully"})

@app.route("/getservices", methods=["GET"])
def get_services():
    data = []
    for service in collection.find():
        service["_id"] = str(service["_id"])
        data.append(service)

    return jsonify(data)

@app.route("/getservices/<id>", methods=["GET"])
def get_service(id):
    service = collection.find_one({"_id": ObjectId(id)})

    if service:
        service["_id"] = str(service["_id"])
        return jsonify(service)

    return jsonify({"message": "Service not found"}), 404

@app.route("/services/<id>", methods=["PUT"])
def update_service(id):
    data = request.get_json()

    service_data = {
        "name": data.get("name"),
        "type": data.get("type"),
        "address": data.get("address"),
        "phone": data.get("phone"),
        "lat": data.get("lat"),
        "lng": data.get("lng")
    }

    collection.update_one(
        {"_id": ObjectId(id)},
        {"$set": service_data}
    )

    return jsonify({"message": "Service updated successfully"})

@app.route("/services/<id>", methods=["DELETE"])
def delete_service(id):
    collection.delete_one({"_id": ObjectId(id)})

    return jsonify({"message": "Service deleted successfully"})


def calculate_distance(lat1, lon1, lat2, lon2):
    R = 6371  # KM

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

    return R * c


@app.route("/nearbyservices", methods=["GET"])
def get_nearby_services():
    lat = request.args.get("lat")
    lng = request.args.get("lng")
    radius = request.args.get("radius", 5)

    if not lat or not lng:
        return jsonify({"error": "lat and lng required"}), 400

    lat = float(lat)
    lng = float(lng)
    radius = float(radius)

    result = []

    for service in collection.find():
        distance = calculate_distance(lat, lng, service["lat"], service["lng"])

        if distance <= radius:
            service["_id"] = str(service["_id"])
            service["distance"] = round(distance, 2)
            result.append(service)

    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True)