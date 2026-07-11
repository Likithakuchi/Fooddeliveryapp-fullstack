import os
import json
import uuid
from bson import ObjectId
from pymongo import MongoClient


# ============================================================
# Fallback JSON-based DB (mirrors PyMongo API when Mongo is down)
# ============================================================

class FallbackCollection:
    def __init__(self, db, name):
        self.db = db
        self.name = name

    def _get_data(self):
        return self.db._load_data().get(self.name, [])

    def _save_data(self, data):
        all_data = self.db._load_data()
        all_data[self.name] = data
        self.db._write_data(all_data)

    def _matches(self, doc, query):
        if not query:
            return True
        for k, v in query.items():
            if k == '_id' and isinstance(v, dict) and '$in' in v:
                allowed_ids = [str(x) for x in v['$in']]
                if str(doc.get('_id')) not in allowed_ids:
                    return False
                continue

            if isinstance(v, dict):
                if '$regex' in v:
                    import re
                    pattern = v['$regex']
                    options = v.get('$options', '')
                    val = str(doc.get(k, ''))
                    flags = re.IGNORECASE if 'i' in options else 0
                    if not re.search(pattern, val, flags):
                        return False
                    continue
                if '$ne' in v:
                    doc_val = doc.get(k)
                    val = v['$ne']
                    if str(doc_val) == str(val):
                        return False
                    continue

            doc_val = doc.get(k)
            if isinstance(doc_val, ObjectId):
                doc_val = str(doc_val)
            if isinstance(v, ObjectId):
                v = str(v)
            if str(doc_val) != str(v):
                return False
        return True

    def find(self, query=None):
        query = query or {}
        docs = self._get_data()
        return [doc for doc in docs if self._matches(doc, query)]

    def find_one(self, query=None):
        query = query or {}
        docs = self._get_data()
        for doc in docs:
            if self._matches(doc, query):
                return doc
        return None

    def insert_one(self, document):
        doc = dict(document)
        if '_id' not in doc:
            doc['_id'] = str(uuid.uuid4())
        elif isinstance(doc['_id'], ObjectId):
            doc['_id'] = str(doc['_id'])

        for k, v in doc.items():
            if isinstance(v, ObjectId):
                doc[k] = str(v)
            elif isinstance(v, list):
                doc[k] = [str(x) if isinstance(x, ObjectId) else x for x in v]

        data = self._get_data()
        data.append(doc)
        self._save_data(data)

        class InsertOneResult:
            def __init__(self, inserted_id):
                self.inserted_id = inserted_id
        return InsertOneResult(doc['_id'])

    def update_one(self, query, update):
        query = query or {}
        data = self._get_data()
        matched = False
        for doc in data:
            if self._matches(doc, query):
                if '$set' in update:
                    for uk, uv in update['$set'].items():
                        if isinstance(uv, ObjectId):
                            uv = str(uv)
                        elif isinstance(uv, list):
                            uv = [str(x) if isinstance(x, ObjectId) else x for x in uv]
                        doc[uk] = uv
                else:
                    for uk, uv in update.items():
                        if isinstance(uv, ObjectId):
                            uv = str(uv)
                        elif isinstance(uv, list):
                            uv = [str(x) if isinstance(x, ObjectId) else x for x in uv]
                        doc[uk] = uv
                matched = True
                break

        if matched:
            self._save_data(data)

        class UpdateResult:
            def __init__(self, matched_count, modified_count):
                self.matched_count = matched_count
                self.modified_count = modified_count
        return UpdateResult(1 if matched else 0, 1 if matched else 0)

    def delete_one(self, query):
        query = query or {}
        data = self._get_data()
        deleted = False
        for idx, doc in enumerate(data):
            if self._matches(doc, query):
                data.pop(idx)
                deleted = True
                break
        if deleted:
            self._save_data(data)

        class DeleteResult:
            def __init__(self, deleted_count):
                self.deleted_count = deleted_count
        return DeleteResult(1 if deleted else 0)

    def count_documents(self, query=None):
        query = query or {}
        return len(self.find(query))


class FallbackDB:
    def __init__(self, filepath):
        self.filepath = filepath
        self._init_file()

    def _init_file(self):
        if not os.path.exists(self.filepath):
            with open(self.filepath, 'w') as f:
                json.dump({}, f)

    def _load_data(self):
        self._init_file()
        try:
            with open(self.filepath, 'r') as f:
                return json.load(f)
        except Exception:
            return {}

    def _write_data(self, data):
        with open(self.filepath, 'w') as f:
            json.dump(data, f, indent=4)

    def __getattr__(self, name):
        return FallbackCollection(self, name)

    def __getitem__(self, name):
        return FallbackCollection(self, name)


# ============================================================
# Initialize DB Connection
# ============================================================

client = None
db = None
use_fallback = False

mongo_uri = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
db_name = os.environ.get("MONGO_DB_NAME", "food_delivery_db")

try:
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2000)
    client.admin.command('ping')
    db = client[db_name]
    print("Database: Connected to MongoDB at", mongo_uri)
except Exception as e:
    print(f"Database: MongoDB connection failed ({e}). Falling back to JSON-based DB.")
    fallback_filepath = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "db.json")
    db = FallbackDB(fallback_filepath)
    use_fallback = True


# ============================================================
# Seed Database with Sample Data
# ============================================================

def seed_database():
    if db.customers.count_documents({}) > 0:
        print("Database already seeded. Skipping.")
        return

    print("Database is empty. Seeding sample data...")

    # ─── Customers ───
    customers = [
        {
            "_id": "101",
            "full_name": "Rahul Sharma",
            "email": "rahul@gmail.com",
            "phone": "9876543210",
            "address": "KPHB Colony",
            "city": "Hyderabad",
            "password": "rahul123"
        },
        {
            "_id": "102",
            "full_name": "Priya Singh",
            "email": "priya@gmail.com",
            "phone": "9876543211",
            "address": "Koramangala 5th Block",
            "city": "Bangalore",
            "password": "priya123"
        },
        {
            "_id": "103",
            "full_name": "Amit Patel",
            "email": "amit@gmail.com",
            "phone": "9876543212",
            "address": "Andheri West",
            "city": "Mumbai",
            "password": "amit123"
        },
        {
            "_id": "104",
            "full_name": "Sneha Reddy",
            "email": "sneha@gmail.com",
            "phone": "9876543213",
            "address": "Banjara Hills",
            "city": "Hyderabad",
            "password": "sneha123"
        },
        {
            "_id": "105",
            "full_name": "Vikram Das",
            "email": "vikram@gmail.com",
            "phone": "9876543214",
            "address": "Connaught Place",
            "city": "Delhi",
            "password": "vikram123"
        },
    ]
    for c in customers:
        db.customers.insert_one(c)

    # ─── Restaurants ───
    restaurants = [
        {
            "_id": "201",
            "restaurant_name": "Spicy Kitchen",
            "owner_name": "Kiran Kumar",
            "location": "Hyderabad",
            "cuisine": "South Indian",
            "rating": 4.6,
            "image_url": "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?w=800&h=500&fit=crop"
        },
        {
            "_id": "202",
            "restaurant_name": "Biryani House",
            "owner_name": "Ahmed Khan",
            "location": "Hyderabad",
            "cuisine": "Mughlai",
            "rating": 4.8,
            "image_url": "https://images.unsplash.com/photo-1552566626-52f8b828add9?w=800&h=500&fit=crop"
        },
        {
            "_id": "203",
            "restaurant_name": "Pizza Palace",
            "owner_name": "Marco Rossi",
            "location": "Mumbai",
            "cuisine": "Italian",
            "rating": 4.3,
            "image_url": "https://images.unsplash.com/photo-1555396273-367ea4eb4db5?w=800&h=500&fit=crop"
        },
        {
            "_id": "204",
            "restaurant_name": "Dragon Wok",
            "owner_name": "Li Wei",
            "location": "Bangalore",
            "cuisine": "Chinese",
            "rating": 4.5,
            "image_url": "https://images.unsplash.com/photo-1514933651103-005eec06c04b?w=800&h=500&fit=crop"
        },
        {
            "_id": "205",
            "restaurant_name": "Tandoori Flames",
            "owner_name": "Rajesh Kapoor",
            "location": "Delhi",
            "cuisine": "North Indian",
            "rating": 4.7,
            "image_url": "https://images.unsplash.com/photo-1466978913421-dad2ebd01d17?w=800&h=500&fit=crop"
        },
        {
            "_id": "206",
            "restaurant_name": "Sushi Express",
            "owner_name": "Takeshi Yamamoto",
            "location": "Mumbai",
            "cuisine": "Japanese",
            "rating": 4.4,
            "image_url": "https://images.unsplash.com/photo-1579027989536-b7b1f875659b?w=800&h=500&fit=crop"
        },
        {
            "_id": "207",
            "restaurant_name": "Burger Barn",
            "owner_name": "John Smith",
            "location": "Bangalore",
            "cuisine": "American",
            "rating": 4.2,
            "image_url": "https://images.unsplash.com/photo-1537047902294-62a40c20a6ae?w=800&h=500&fit=crop"
        },
        {
            "_id": "208",
            "restaurant_name": "Dosa Corner",
            "owner_name": "Lakshmi Iyer",
            "location": "Chennai",
            "cuisine": "South Indian",
            "rating": 4.6,
            "image_url": "https://images.unsplash.com/photo-1505253758473-96b7015fcd40?w=800&h=500&fit=crop"
        },
        {
            "_id": "209",
            "restaurant_name": "Pasta La Vista",
            "owner_name": "Sofia Conti",
            "location": "Delhi",
            "cuisine": "Italian",
            "rating": 4.1,
            "image_url": "https://images.unsplash.com/photo-1550966871-3ed3cdb51f3a?w=800&h=500&fit=crop"
        },
        {
            "_id": "210",
            "restaurant_name": "Curry Leaf",
            "owner_name": "Anita Nair",
            "location": "Hyderabad",
            "cuisine": "Kerala",
            "rating": 4.5,
            "image_url": "https://images.unsplash.com/photo-1559329007-40df8a9345d8?w=800&h=500&fit=crop"
        },
        {
            "_id": "211",
            "restaurant_name": "Wok & Roll",
            "owner_name": "Chen Ming",
            "location": "Chennai",
            "cuisine": "Chinese",
            "rating": 4.3,
            "image_url": "https://images.unsplash.com/photo-1526234362653-3b75a0c07438?w=800&h=500&fit=crop"
        },
        {
            "_id": "212",
            "restaurant_name": "The Cake Studio",
            "owner_name": "Priya Mehta",
            "location": "Mumbai",
            "cuisine": "Bakery & Desserts",
            "rating": 4.9,
            "image_url": "https://images.unsplash.com/photo-1441986300917-64674bd600d8?w=800&h=500&fit=crop"
        },
    ]
    for r in restaurants:
        db.restaurants.insert_one(r)

    # ─── Food Items (65 items) ───
    foods = [
        # --- Spicy Kitchen (South Indian) ---
        {"_id": "301", "restaurant_name": "Spicy Kitchen", "food_name": "Chicken Biryani", "category": "Main Course", "price": 299, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=400&h=300&fit=crop"},
        {"_id": "302", "restaurant_name": "Spicy Kitchen", "food_name": "Masala Dosa", "category": "Breakfast", "price": 149, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1630383249896-424e482df921?w=400&h=300&fit=crop"},
        {"_id": "303", "restaurant_name": "Spicy Kitchen", "food_name": "Idli Sambar", "category": "Breakfast", "price": 99, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?w=400&h=300&fit=crop"},
        {"_id": "304", "restaurant_name": "Spicy Kitchen", "food_name": "Chettinad Chicken", "category": "Main Course", "price": 349, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1610057099443-fde6c99db9e1?w=400&h=300&fit=crop"},
        {"_id": "305", "restaurant_name": "Spicy Kitchen", "food_name": "Filter Coffee", "category": "Beverages", "price": 49, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1509042239860-f550ce710b93?w=400&h=300&fit=crop"},
        {"_id": "361", "restaurant_name": "Spicy Kitchen", "food_name": "Veg Biryani", "category": "Main Course", "price": 249, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1589302168068-964664d93dc0?w=400&h=300&fit=crop"},

        # --- Biryani House (Mughlai) ---
        {"_id": "306", "restaurant_name": "Biryani House", "food_name": "Hyderabadi Dum Biryani", "category": "Main Course", "price": 399, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1589302168068-964664d93dc0?w=400&h=300&fit=crop"},
        {"_id": "307", "restaurant_name": "Biryani House", "food_name": "Mutton Biryani", "category": "Main Course", "price": 449, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=400&h=300&fit=crop"},
        {"_id": "308", "restaurant_name": "Biryani House", "food_name": "Chicken 65", "category": "Starters", "price": 249, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1610057099443-fde6c99db9e1?w=400&h=300&fit=crop"},
        {"_id": "309", "restaurant_name": "Biryani House", "food_name": "Double Ka Meetha", "category": "Desserts", "price": 149, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1551024506-0bccd828d307?w=400&h=300&fit=crop"},
        {"_id": "310", "restaurant_name": "Biryani House", "food_name": "Phirni", "category": "Desserts", "price": 129, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=400&h=300&fit=crop"},
        {"_id": "362", "restaurant_name": "Biryani House", "food_name": "Egg Biryani", "category": "Main Course", "price": 279, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=400&h=300&fit=crop"},

        # --- Pizza Palace (Italian) ---
        {"_id": "311", "restaurant_name": "Pizza Palace", "food_name": "Margherita Pizza", "category": "Pizza", "price": 299, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1574071318508-1cdbab80d002?w=400&h=300&fit=crop"},
        {"_id": "312", "restaurant_name": "Pizza Palace", "food_name": "Pepperoni Pizza", "category": "Pizza", "price": 399, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1628840042765-356cda07504e?w=400&h=300&fit=crop"},
        {"_id": "313", "restaurant_name": "Pizza Palace", "food_name": "Pasta Alfredo", "category": "Pasta", "price": 279, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1621996346565-e3dbc646d9a9?w=400&h=300&fit=crop"},
        {"_id": "314", "restaurant_name": "Pizza Palace", "food_name": "Garlic Bread", "category": "Sides", "price": 149, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1619535860434-ba1d8fa12536?w=400&h=300&fit=crop"},
        {"_id": "315", "restaurant_name": "Pizza Palace", "food_name": "Tiramisu", "category": "Desserts", "price": 249, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1571877227200-a0d98ea607e9?w=400&h=300&fit=crop"},
        {"_id": "363", "restaurant_name": "Pizza Palace", "food_name": "BBQ Chicken Pizza", "category": "Pizza", "price": 449, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?w=400&h=300&fit=crop"},

        # --- Dragon Wok (Chinese) ---
        {"_id": "316", "restaurant_name": "Dragon Wok", "food_name": "Kung Pao Chicken", "category": "Main Course", "price": 329, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1525755662778-989d0524087e?w=400&h=300&fit=crop"},
        {"_id": "317", "restaurant_name": "Dragon Wok", "food_name": "Veg Fried Rice", "category": "Rice", "price": 199, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1603133872878-684f208fb84b?w=400&h=300&fit=crop"},
        {"_id": "318", "restaurant_name": "Dragon Wok", "food_name": "Hakka Noodles", "category": "Noodles", "price": 219, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=400&h=300&fit=crop"},
        {"_id": "319", "restaurant_name": "Dragon Wok", "food_name": "Spring Rolls", "category": "Starters", "price": 179, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1544025162-d76694265947?w=400&h=300&fit=crop"},
        {"_id": "320", "restaurant_name": "Dragon Wok", "food_name": "Manchurian", "category": "Starters", "price": 229, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1645177628172-a94c1f96e6db?w=400&h=300&fit=crop"},
        {"_id": "364", "restaurant_name": "Dragon Wok", "food_name": "Momos", "category": "Starters", "price": 149, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1534422298391-e4f8c172dddb?w=400&h=300&fit=crop"},

        # --- Tandoori Flames (North Indian) ---
        {"_id": "321", "restaurant_name": "Tandoori Flames", "food_name": "Butter Chicken", "category": "Main Course", "price": 349, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1603894584373-5ac82b2ae328?w=400&h=300&fit=crop"},
        {"_id": "322", "restaurant_name": "Tandoori Flames", "food_name": "Paneer Butter Masala", "category": "Main Course", "price": 299, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1631452180519-c014fe946bc7?w=400&h=300&fit=crop"},
        {"_id": "323", "restaurant_name": "Tandoori Flames", "food_name": "Dal Makhani", "category": "Main Course", "price": 249, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=400&h=300&fit=crop"},
        {"_id": "324", "restaurant_name": "Tandoori Flames", "food_name": "Tandoori Chicken", "category": "Starters", "price": 399, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1599487488170-d11ec9c172f0?w=400&h=300&fit=crop"},
        {"_id": "325", "restaurant_name": "Tandoori Flames", "food_name": "Naan Basket", "category": "Breads", "price": 99, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1565557623262-b51c2513a641?w=400&h=300&fit=crop"},
        {"_id": "365", "restaurant_name": "Tandoori Flames", "food_name": "Chole Bhature", "category": "Main Course", "price": 199, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1626132647523-66f5bf380027?w=400&h=300&fit=crop"},

        # --- Sushi Express (Japanese) ---
        {"_id": "326", "restaurant_name": "Sushi Express", "food_name": "California Roll", "category": "Sushi", "price": 449, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1579871494447-9811cf80d66c?w=400&h=300&fit=crop"},
        {"_id": "327", "restaurant_name": "Sushi Express", "food_name": "Salmon Nigiri", "category": "Sushi", "price": 499, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1553621042-f6e147245754?w=400&h=300&fit=crop"},
        {"_id": "328", "restaurant_name": "Sushi Express", "food_name": "Miso Soup", "category": "Soups", "price": 149, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1547592166-23ac45744acd?w=400&h=300&fit=crop"},
        {"_id": "329", "restaurant_name": "Sushi Express", "food_name": "Tempura Prawns", "category": "Starters", "price": 399, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1615361200141-f45040f367be?w=400&h=300&fit=crop"},
        {"_id": "330", "restaurant_name": "Sushi Express", "food_name": "Matcha Ice Cream", "category": "Desserts", "price": 199, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1497034825429-c343d7c6a68f?w=400&h=300&fit=crop"},

        # --- Burger Barn (American) ---
        {"_id": "331", "restaurant_name": "Burger Barn", "food_name": "Classic Cheeseburger", "category": "Burgers", "price": 249, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=400&h=300&fit=crop"},
        {"_id": "332", "restaurant_name": "Burger Barn", "food_name": "BBQ Bacon Burger", "category": "Burgers", "price": 349, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1553979459-d2229ba7433b?w=400&h=300&fit=crop"},
        {"_id": "333", "restaurant_name": "Burger Barn", "food_name": "Loaded Fries", "category": "Sides", "price": 179, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1573080496219-bb080dd4f877?w=400&h=300&fit=crop"},
        {"_id": "334", "restaurant_name": "Burger Barn", "food_name": "Chicken Wings", "category": "Starters", "price": 299, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1527477396000-e27163b481c2?w=400&h=300&fit=crop"},
        {"_id": "335", "restaurant_name": "Burger Barn", "food_name": "Chocolate Milkshake", "category": "Beverages", "price": 149, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1572490122747-3968b75cc699?w=400&h=300&fit=crop"},

        # --- Dosa Corner (South Indian) ---
        {"_id": "336", "restaurant_name": "Dosa Corner", "food_name": "Ghee Roast Dosa", "category": "Dosa", "price": 169, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1630383249896-424e482df921?w=400&h=300&fit=crop"},
        {"_id": "337", "restaurant_name": "Dosa Corner", "food_name": "Mysore Masala Dosa", "category": "Dosa", "price": 149, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=400&h=300&fit=crop"},
        {"_id": "338", "restaurant_name": "Dosa Corner", "food_name": "Rava Dosa", "category": "Dosa", "price": 129, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1645177628172-a94c1f96e6db?w=400&h=300&fit=crop"},
        {"_id": "339", "restaurant_name": "Dosa Corner", "food_name": "Uttapam", "category": "Breakfast", "price": 139, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1567337710282-00832b415979?w=400&h=300&fit=crop"},
        {"_id": "340", "restaurant_name": "Dosa Corner", "food_name": "Pongal", "category": "Breakfast", "price": 119, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?w=400&h=300&fit=crop"},

        # --- Pasta La Vista (Italian) ---
        {"_id": "341", "restaurant_name": "Pasta La Vista", "food_name": "Spaghetti Bolognese", "category": "Pasta", "price": 349, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1622973536968-3ead9e780960?w=400&h=300&fit=crop"},
        {"_id": "342", "restaurant_name": "Pasta La Vista", "food_name": "Penne Arrabbiata", "category": "Pasta", "price": 299, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1621996346565-e3dbc646d9a9?w=400&h=300&fit=crop"},
        {"_id": "343", "restaurant_name": "Pasta La Vista", "food_name": "Caesar Salad", "category": "Salads", "price": 199, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=400&h=300&fit=crop"},
        {"_id": "344", "restaurant_name": "Pasta La Vista", "food_name": "Bruschetta", "category": "Starters", "price": 179, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1572695157366-5e585ab2b69f?w=400&h=300&fit=crop"},
        {"_id": "345", "restaurant_name": "Pasta La Vista", "food_name": "Panna Cotta", "category": "Desserts", "price": 229, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=400&h=300&fit=crop"},

        # --- Curry Leaf (Kerala) ---
        {"_id": "346", "restaurant_name": "Curry Leaf", "food_name": "Kerala Fish Curry", "category": "Main Course", "price": 349, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1585937421612-70a008356fbe?w=400&h=300&fit=crop"},
        {"_id": "347", "restaurant_name": "Curry Leaf", "food_name": "Appam & Stew", "category": "Breakfast", "price": 199, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1567337710282-00832b415979?w=400&h=300&fit=crop"},
        {"_id": "348", "restaurant_name": "Curry Leaf", "food_name": "Malabar Parotta", "category": "Breads", "price": 79, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1565557623262-b51c2513a641?w=400&h=300&fit=crop"},
        {"_id": "349", "restaurant_name": "Curry Leaf", "food_name": "Banana Chips", "category": "Snacks", "price": 99, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1601050690597-df0568f70950?w=400&h=300&fit=crop"},
        {"_id": "350", "restaurant_name": "Curry Leaf", "food_name": "Payasam", "category": "Desserts", "price": 129, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=400&h=300&fit=crop"},

        # --- Wok & Roll (Chinese) ---
        {"_id": "351", "restaurant_name": "Wok & Roll", "food_name": "Schezwan Chicken", "category": "Main Course", "price": 299, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1525755662778-989d0524087e?w=400&h=300&fit=crop"},
        {"_id": "352", "restaurant_name": "Wok & Roll", "food_name": "Veg Manchow Soup", "category": "Soups", "price": 149, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1547592166-23ac45744acd?w=400&h=300&fit=crop"},
        {"_id": "353", "restaurant_name": "Wok & Roll", "food_name": "Chilli Paneer", "category": "Starters", "price": 229, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1631452180519-c014fe946bc7?w=400&h=300&fit=crop"},
        {"_id": "354", "restaurant_name": "Wok & Roll", "food_name": "Dragon Chicken", "category": "Main Course", "price": 329, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1610057099443-fde6c99db9e1?w=400&h=300&fit=crop"},
        {"_id": "355", "restaurant_name": "Wok & Roll", "food_name": "Honey Noodles", "category": "Desserts", "price": 179, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=400&h=300&fit=crop"},

        # --- The Cake Studio (Bakery & Desserts) ---
        {"_id": "356", "restaurant_name": "The Cake Studio", "food_name": "Red Velvet Cake", "category": "Cakes", "price": 599, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1616541823729-00fe0aacd32c?w=400&h=300&fit=crop"},
        {"_id": "357", "restaurant_name": "The Cake Studio", "food_name": "Chocolate Truffle Cake", "category": "Cakes", "price": 549, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=400&h=300&fit=crop"},
        {"_id": "358", "restaurant_name": "The Cake Studio", "food_name": "Blueberry Cheesecake", "category": "Cakes", "price": 499, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1533134242443-d4fd215305ad?w=400&h=300&fit=crop"},
        {"_id": "359", "restaurant_name": "The Cake Studio", "food_name": "Croissant", "category": "Pastries", "price": 149, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1555507036-ab1f4038024a?w=400&h=300&fit=crop"},
        {"_id": "360", "restaurant_name": "The Cake Studio", "food_name": "Cold Coffee", "category": "Beverages", "price": 179, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1509042239860-f550ce710b93?w=400&h=300&fit=crop"},

        # --- Additional Food Items (15 items) ---
        {"_id": "366", "restaurant_name": "Spicy Kitchen", "food_name": "Onion Uttapam", "category": "Breakfast", "price": 129, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1567337710282-00832b415979?w=400&h=300&fit=crop"},
        {"_id": "367", "restaurant_name": "Biryani House", "food_name": "Chicken Tikka Biryani", "category": "Main Course", "price": 379, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1633945274405-b6c8069047b0?w=400&h=300&fit=crop"},
        {"_id": "368", "restaurant_name": "Pizza Palace", "food_name": "Paneer Tikka Pizza", "category": "Pizza", "price": 349, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=400&h=300&fit=crop"},
        {"_id": "369", "restaurant_name": "Dragon Wok", "food_name": "Veg Chow Mein", "category": "Noodles", "price": 189, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1585032226651-759b368d7246?w=400&h=300&fit=crop"},
        {"_id": "370", "restaurant_name": "Tandoori Flames", "food_name": "Kadhai Paneer", "category": "Main Course", "price": 289, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1601050690597-df0568f70950?w=400&h=300&fit=crop"},
        {"_id": "371", "restaurant_name": "Sushi Express", "food_name": "Spicy Tuna Roll", "category": "Sushi", "price": 479, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1611143669185-af224c5e3252?w=400&h=300&fit=crop"},
        {"_id": "372", "restaurant_name": "Burger Barn", "food_name": "Crispy Chicken Burger", "category": "Burgers", "price": 219, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=400&h=300&fit=crop"},
        {"_id": "373", "restaurant_name": "Dosa Corner", "food_name": "Cheese Masala Dosa", "category": "Dosa", "price": 179, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=400&h=300&fit=crop"},
        {"_id": "374", "restaurant_name": "Pasta La Vista", "food_name": "Lasagna Bolognese", "category": "Pasta", "price": 389, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1574894709920-11b28e7367e3?w=400&h=300&fit=crop"},
        {"_id": "375", "restaurant_name": "Curry Leaf", "food_name": "Malabar Biryani", "category": "Main Course", "price": 299, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=400&h=300&fit=crop"},
        {"_id": "376", "restaurant_name": "Wok & Roll", "food_name": "Chicken Hakka Noodles", "category": "Noodles", "price": 229, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1552611052-33e04de081de?w=400&h=300&fit=crop"},
        {"_id": "377", "restaurant_name": "The Cake Studio", "food_name": "Black Forest Cake", "category": "Cakes", "price": 499, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=400&h=300&fit=crop"},
        {"_id": "378", "restaurant_name": "Spicy Kitchen", "food_name": "Rava Onion Dosa", "category": "Dosa", "price": 159, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1630383249896-424e482df921?w=400&h=300&fit=crop"},
        {"_id": "379", "restaurant_name": "Burger Barn", "food_name": "Onion Rings", "category": "Sides", "price": 129, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1639024471283-2bc7b3c6a267?w=400&h=300&fit=crop"},
        {"_id": "380", "restaurant_name": "The Cake Studio", "food_name": "Strawberry Pastry", "category": "Pastries", "price": 119, "availability": "Available", "image_url": "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=400&h=300&fit=crop"},
    ]
    for f in foods:
        db.foods.insert_one(f)

    # ─── Sample Cart ───
    cart_items = [
        {
            "_id": "401",
            "customer_name": "Rahul Sharma",
            "food_name": "Chicken Biryani",
            "quantity": 2,
            "price": 299,
            "total_price": 598,
            "image_url": "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=400&h=300&fit=crop",
            "restaurant_name": "Spicy Kitchen"
        },
        {
            "_id": "402",
            "customer_name": "Rahul Sharma",
            "food_name": "Filter Coffee",
            "quantity": 2,
            "price": 49,
            "total_price": 98,
            "image_url": "https://images.unsplash.com/photo-1509042239860-f550ce710b93?w=400&h=300&fit=crop",
            "restaurant_name": "Spicy Kitchen"
        },
    ]
    for c in cart_items:
        db.cart.insert_one(c)

    # ─── Sample Orders ───
    orders = [
        {
            "_id": "501",
            "customer_name": "Rahul Sharma",
            "restaurant_name": "Spicy Kitchen",
            "order_items": "Chicken Biryani x2, Filter Coffee x2",
            "total_amount": 696,
            "payment_status": "Paid",
            "delivery_status": "Delivered"
        },
        {
            "_id": "502",
            "customer_name": "Priya Singh",
            "restaurant_name": "Pizza Palace",
            "order_items": "Margherita Pizza x1, Pasta Alfredo x1",
            "total_amount": 578,
            "payment_status": "Paid",
            "delivery_status": "Preparing"
        },
        {
            "_id": "503",
            "customer_name": "Amit Patel",
            "restaurant_name": "Burger Barn",
            "order_items": "Classic Cheeseburger x2, Loaded Fries x1",
            "total_amount": 677,
            "payment_status": "Paid",
            "delivery_status": "Out for Delivery"
        },
    ]
    for o in orders:
        db.orders.insert_one(o)

    print("Database seeding completed successfully!")


# Seed on import
seed_database()
