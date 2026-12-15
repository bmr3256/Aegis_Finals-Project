
from flask import Flask, jsonify, request

app = Flask(__name__)

# Temporary in-memory storage for demonstration.
# Data resets whenever the API server restarts.
ITEMS = {}
NEXT_ID = 1


@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "message": "Social Coding REST API is running."
    }), 200


@app.get("/api/items")
def get_items():
    return jsonify(list(ITEMS.values())), 200


@app.post("/api/items")
def create_item():
    global NEXT_ID

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A JSON object is required."}), 400

    name = str(data.get("name", "")).strip()
    description = str(data.get("description", "")).strip()

    if not name:
        return jsonify({"error": "Item name is required."}), 400

    item = {
        "id": NEXT_ID,
        "name": name,
        "description": description
    }

    ITEMS[NEXT_ID] = item
    NEXT_ID += 1

    return jsonify(item), 201


@app.get("/api/items/<int:item_id>")
def get_item(item_id):
    item = ITEMS.get(item_id)

    if item is None:
        return jsonify({"error": "Item not found."}), 404

    return jsonify(item), 200


@app.put("/api/items/<int:item_id>")
def update_item(item_id):
    item = ITEMS.get(item_id)

    if item is None:
        return jsonify({"error": "Item not found."}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A JSON object is required."}), 400

    if "name" in data:
        name = str(data["name"]).strip()

        if not name:
            return jsonify({"error": "Item name cannot be empty."}), 400

        item["name"] = name

    if "description" in data:
        item["description"] = str(data["description"]).strip()

    return jsonify(item), 200


@app.delete("/api/items/<int:item_id>")
def delete_item(item_id):
    item = ITEMS.pop(item_id, None)

    if item is None:
        return jsonify({"error": "Item not found."}), 404

    return jsonify({
        "message": "Item deleted successfully."
    }), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=False)
