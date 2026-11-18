from fastapi.testclient import TestClient
from main import app

# Create a robotic client that can talk to your FastAPI app
client = TestClient(app)

def test_get_items():
    # 1. The robot sends a GET request to the /items endpoint
    response = client.get("/items")
    
    # 2. We assert (demand) that the server responded with a 200 OK
    assert response.status_code == 200
    
    # 3. We assert that the response contains the "items" key we expect
    data = response.json()
    assert "items" in data
    assert type(data["items"]) == list

def test_create_item_unauthorized():
    # 2 & 3. Make the POST request with the required JSON payload
    response = client.post(
        "/items",
        json={
            "name": "Hacker Drill",
            "category": "Tool",
            "location": "Street",
            "daily_rate": 5.0
        }
    )
    
    # 4. Assert that the server blocks the request with a 401 Unauthorized
    assert response.status_code == 401