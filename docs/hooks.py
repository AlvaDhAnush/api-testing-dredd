from dredd_hooks import before_each, after_each, after_all, before_all
import os
import json
import logging
import urllib.parse
import random
import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    filename="hooks.log",
    filemode="a",
)

test_user_id = None
test_user_email = None

def get_user_data():
    random_number = random.randint(1000, 9999)
    return {
        "name": "Test User",
        "email": f"testuser{random_number}@example.com",
        "age": 25,
        "address": "123 Test Street",
        "dob": "1998-01-01"
    }

@before_all
def setup_test_data(transaction):
    global test_user_id, test_user_email

    create_endpoint = "http://localhost:3000/users"
    headers = {"Content-Type": "application/json"}
    payload = get_user_data()
    test_user_email = payload["email"]

    try:
        logging.info("Creating test user.")
        response = requests.post(create_endpoint, headers=headers, json=payload)
        response.raise_for_status()
        user = response.json()
        logging.info(f"Test User created: {user}")

        test_user_id = user['data']['_id']
        logging.info(f"Extracted user ID: {test_user_id}")
    except requests.exceptions.RequestException as e:
        logging.error(f"Error while creating test user: {e}")

@after_each
def skip_500_test_results(transaction):
    if transaction["expected"]["statusCode"] == "500":
        transaction["skip"] = True

@before_each
def set_authorization(transaction):
    global test_user_id
    
    transaction["request"]["uri"] = urllib.parse.unquote(transaction["request"]["uri"])
    
    # Replace placeholder ID with actual test user ID
    if "{id}" in transaction["request"]["uri"] and test_user_id:
        transaction["request"]["uri"] = transaction["request"]["uri"].replace("{id}", test_user_id)
        transaction["fullPath"] = transaction["fullPath"].replace("{id}", test_user_id)
    
    # For 404 tests, use invalid ID
    if transaction["expected"]["statusCode"] == "404":
        transaction["request"]["uri"] = transaction["request"]["uri"].replace(test_user_id or "{id}", "invalid-id")
        transaction["fullPath"] = transaction["fullPath"].replace(test_user_id or "{id}", "invalid-id")
    
    # For 400 tests on ID endpoints, use malformed ID
    if transaction["expected"]["statusCode"] == "400" and "/users/" in transaction["request"]["uri"]:
        transaction["request"]["uri"] = transaction["request"]["uri"].replace(test_user_id or "{id}", "invalid")
        transaction["fullPath"] = transaction["fullPath"].replace(test_user_id or "{id}", "invalid")
    
    logging.info(f"Request URI: {transaction['request']['uri']}")

@after_all
def delete_test_data(data):
    global test_user_id
    
    if not test_user_id:
        logging.warning("No test user ID available for cleanup.")
        return

    delete_endpoint = f"http://localhost:3000/users/{test_user_id}"
    headers = {"Content-Type": "application/json"}

    try:
        logging.info("Cleaning up test data")
        response = requests.delete(delete_endpoint, headers=headers)
        
        if response.status_code == 200:
            logging.info("Test data deleted successfully.")
        else:
            logging.error(f"Failed to delete test data. Status Code: {response.status_code}")
    except Exception as e:
        logging.error(f"Error while calling the delete API: {e}")