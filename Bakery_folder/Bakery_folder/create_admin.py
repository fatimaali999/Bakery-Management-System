from pymongo import MongoClient
from werkzeug.security import generate_password_hash

# 1. Connect to your MongoDB
client = MongoClient("mongodb://localhost:27017/")
db = client["BakeryNoSQL"]
users = db["users"]

# 2. Check if she already exists to avoid duplicates
if users.find_one({"email": "fatimaali@gmail.com"}):
    print("Admin already exists in MongoDB!")
else:
    # 3. Create the Admin Data
    admin_user = {
        "name": "Fatima Ali",
        "email": "fatimaali@gmail.com",
        "password": generate_password_hash("12345"), # This hides the password
        "role": "admin"
    }

    # 4. Save to MongoDB
    users.insert_one(admin_user)
    print("Success! Admin Fatima created in MongoDB.")