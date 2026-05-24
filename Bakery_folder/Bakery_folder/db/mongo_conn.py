from pymongo import MongoClient

# Connect to MongoDB running locally (default port 27017)
client = MongoClient("mongodb://localhost:27017/")

# Select the database
db = client["BakeryNoSQL"]

# Collections
users_collection = db["users"]
product_reviews_collection = db["ProductReviews"]
